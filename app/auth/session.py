"""App-wide login: single admin account, bcrypt-hashed password, a signed
session cookie (Starlette's own SessionMiddleware, wired up in
app/main.py, which also sets the cookie's lifetime). A session is tied to
the password it was created under, so changing or resetting the password
ends every other session.

Login-rate-limiting and the actual /login, /change-password, /logout
ROUTES live in app/api/auth.py — this module is the underlying mechanism
(hashing, seeding, the require_session dependency) reused by them and by
main.py's page-route wiring."""
import hashlib
import secrets

import bcrypt
from fastapi import Depends, HTTPException, Request

from app import state
from app.db import repository


class NeedsLoginRedirect(Exception):
    """Raised by require_session_page (page routes only) instead of a
    plain HTTPException — a browser loading a page wants a redirect to
    /login or /change-password, not a JSON 401/403 body. Caught by a
    dedicated exception handler registered in main.py. API routes
    (app/api/*.py) use require_session instead, which raises a normal
    HTTPException — a script/fetch() call wants a real status code and
    JSON body to branch on, not a redirect it would have to follow and
    then fail to parse as JSON anyway."""
    def __init__(self, location: str):
        self.location = location

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin"

_SESSION_KEY = "admin_session"

# A fixed, valid-format bcrypt hash with no corresponding real password —
# compared against on every login attempt for a username that doesn't
# match, so a wrong-username attempt costs the same bcrypt.checkpw() work
# as a wrong-password attempt against a real hash. Without this, "unknown
# username" would return near-instantly (no hash to check against) while
# "wrong password for a real user" always pays bcrypt's cost, letting a
# timing difference distinguish the two outside of any error message
# difference.
_DUMMY_HASH = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def ensure_admin_seeded(conn) -> None:
    """Creates the single admin_credentials row on first-ever startup —
    username "admin", password "admin", must_change_password=True. Called
    from main.py's lifespan, AFTER migrations have run and BEFORE the app
    starts accepting requests — ordering matters: if enforcement (the
    require_session dependency) could ever run before this seed exists,
    the app would be permanently unreachable with no recovery path."""
    with state.db_lock:
        creds = repository.get_admin_credentials(conn)
    if creds is None:
        with state.db_lock:
            repository.create_admin_credentials(
                conn, DEFAULT_USERNAME, hash_password(DEFAULT_PASSWORD), must_change_password=True,
            )


def verify_login(conn, username: str, password: str) -> bool:
    """Timing-safe: always performs exactly one bcrypt.checkpw() call,
    against the real stored hash if the username matches, or against
    _DUMMY_HASH otherwise — so a wrong username and a wrong password for
    the real username take the same time and both simply return False,
    with no separate code path an attacker could distinguish."""
    with state.db_lock:
        creds = repository.get_admin_credentials(conn)
    if creds is not None and username == creds["username"]:
        return _verify(password, creds["password_hash"])
    _verify(password, _DUMMY_HASH.decode("utf-8"))
    return False


def _password_fingerprint(conn) -> str | None:
    with state.db_lock:
        creds = repository.get_admin_credentials(conn)
    if creds is None:
        return None
    return hashlib.sha256(creds["password_hash"].encode("utf-8")).hexdigest()


def log_in(request: Request, conn) -> None:
    """Regenerates the session (a fresh dict, not just setting a key on
    whatever session already existed) — session-fixation defense. The
    cookie encodes the session's contents directly (there's no separate
    server-side session id), so rebuilding the dict is what changes it.

    Also call this after changing the password, to keep the session that
    made the change alive."""
    request.session.clear()
    request.session[_SESSION_KEY] = _password_fingerprint(conn)


def log_out(request: Request) -> None:
    request.session.clear()


def is_logged_in(request: Request, conn) -> bool:
    fingerprint = request.session.get(_SESSION_KEY)
    return bool(fingerprint) and fingerprint == _password_fingerprint(conn)


def _check_session(request: Request, conn) -> str | None:
    """Returns None if the session is fully valid, or a redirect-target
    path ("/login" or "/change-password") describing what's missing —
    shared by both require_session (API: turns this into a JSON error)
    and require_session_page (pages: turns this into a real redirect)."""
    if not is_logged_in(request, conn):
        return "/login"
    with state.db_lock:
        creds = repository.get_admin_credentials(conn)
    if creds is not None and creds["must_change_password"]:
        return "/change-password"
    return None


_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def check_csrf(request: Request) -> str | None:
    """Returns an error string if this request looks CSRF-forged, else
    None. Only meaningful for SESSION-cookie auth — a cookie is attached
    automatically by the browser to a cross-site request, which is
    exactly what CSRF exploits; an explicit Authorization: Bearer header
    (MCP/external-translate) can't be forged the same way by a page on
    another origin, so bearer-authenticated requests never call this at
    all (see both call sites below).

    Only checked for mutating methods — a GET is not supposed to change
    state, so there's nothing for a forged GET to exploit here.

    Validates Origin (falling back to Referer's origin if Origin is
    absent, which some older/plain clients omit on same-origin requests)
    against the REQUEST'S OWN Host header — deliberately not a fixed
    configured hostname or allowlist. This app is commonly reached via a
    Tailscale IP (100.x.x.x) or a MagicDNS hostname that differs per
    device, or a plain LAN IP — a hardcoded expected-origin would break
    every one of those in favor of whichever single hostname happened to
    be configured. Comparing against the incoming request's own Host
    works correctly for all of them, since a genuine same-origin request
    always has Origin's host equal to Host, regardless of what that host
    actually is."""
    if request.method.upper() in _SAFE_METHODS:
        return None

    origin = request.headers.get("origin")
    if not origin:
        referer = request.headers.get("referer")
        if not referer:
            # No Origin AND no Referer at all on a mutating request — most
            # real browsers always send at least one on a same-origin
            # fetch/form POST; a request with neither is unusual enough
            # to treat as suspicious rather than silently allow. A bearer-
            # token caller never reaches this function in the first
            # place (see call sites), so this only ever runs for
            # session-cookie requests, where a real browser is the only
            # expected caller.
            return "Missing Origin/Referer header on a state-changing request."
        origin = referer

    from urllib.parse import urlsplit
    origin_host = urlsplit(origin).netloc
    request_host = request.headers.get("host", "")
    if origin_host != request_host:
        return f"Origin/Referer host {origin_host!r} does not match request Host {request_host!r}."
    return None


def require_session(request: Request, conn=Depends(state.get_conn)) -> None:
    """API-route dependency (app/api/*.py) — a plain HTTPException with a
    real status code and JSON body, for a fetch()/script caller to branch
    on. See require_session_page for the page-route equivalent."""
    target = _check_session(request, conn)
    if target == "/login":
        raise HTTPException(status_code=401, detail="Not logged in")
    if target == "/change-password":
        raise HTTPException(status_code=403, detail="Password change required")
    csrf_error = check_csrf(request)
    if csrf_error is not None:
        raise HTTPException(status_code=403, detail=csrf_error)


def require_session_page(request: Request, conn=Depends(state.get_conn)) -> None:
    """Page-route dependency (main.py's _page() routes) — raises
    NeedsLoginRedirect instead of a JSON error, since a browser loading an
    HTML page should be redirected to /login or /change-password, not
    shown a raw JSON error body. No CSRF check here — every page route is
    a GET (a safe method), never a state-changing request."""
    target = _check_session(request, conn)
    if target is not None:
        raise NeedsLoginRedirect(target)


def require_session_or_mcp_token(request: Request, conn=Depends(state.get_conn)) -> None:
    """Router-level dependency for most app/api/*.py routers — passes for
    EITHER a valid logged-in session (the browser's own page JS) OR the
    MCP server's bearer token (a script/webhook that isn't a logged-in
    browser). Deliberately does NOT also accept the external-translate
    token here — that token is scoped narrowly to its own
    /api/external-translate/* routes (which keep their existing separate
    _require_auth check, untouched by this dependency) and must not
    become a de facto skeleton key for the rest of the API, e.g.
    authenticating a POST to /api/run/now.

    A valid session still must not have must_change_password pending
    (same as require_session) — a bearer token bypasses that check
    entirely, since a script has no password to change. The CSRF check
    ONLY runs on the session path — a bearer-token request never reaches
    it, since Authorization headers aren't auto-attached cross-site the
    way cookies are, so there's nothing for CSRF to exploit there."""
    # Local import: app.api.mcp doesn't import this module, so there's no
    # real cycle, but keeping it local avoids coupling this module's
    # import-time behavior to app.api's internal structure.
    from app.api.mcp import get_or_create_token

    auth_header = request.headers.get("authorization", "")
    if auth_header == f"Bearer {get_or_create_token(conn)}":
        return

    target = _check_session(request, conn)
    if target == "/login":
        raise HTTPException(status_code=401, detail="Not logged in")
    if target == "/change-password":
        raise HTTPException(status_code=403, detail="Password change required")
    csrf_error = check_csrf(request)
    if csrf_error is not None:
        raise HTTPException(status_code=403, detail=csrf_error)
