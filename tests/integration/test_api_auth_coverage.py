"""Every /api/* route must reject an anonymous caller. Walks the app's real
route table rather than a hand-kept list, so a new router that forgets its
auth dependency fails here."""
import re

import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient

from app import state
from app.api import external_translate
from app.api.mcp import get_or_create_token
from app.config import settings
from app.main import app

from tests.integration.conftest import log_in

# The only routes meant to be callable with no credentials at all.
PUBLIC_ROUTES = {("POST", "/api/auth/login"), ("POST", "/api/auth/logout")}

# These check auth inside the handler, so FastAPI validates the body first:
# without a valid one they'd answer 422 and prove nothing about auth.
BODIES = {
    "/api/queue/{item_id}/manual-translation": {"translated_text": "x"},
    "/api/auth/change-password": {"current_password": "x", "new_password": "y"},
    "/api/auth/account": {"current_password": "x", "new_username": "y"},
}

TOKEN_ROUTES = [
    ("GET", "/api/mcp/status"),
    ("POST", "/api/mcp/regenerate-token"),
    ("GET", "/api/external-translate/status"),
    ("POST", "/api/external-translate/regenerate-token"),
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "test.db"))
    monkeypatch.setattr(settings, "bazarr_base_url", "http://bazarr.test:6767")
    monkeypatch.setattr(settings, "bazarr_api_key", "testkey")
    with TestClient(app) as c:
        yield c


def test_every_api_route_rejects_anonymous_requests(client):
    checked = 0
    exposed = []
    # app.routes holds included routers as single entries; this expands them.
    for route in iter_route_contexts(app.routes):
        if not isinstance(route.original_route, APIRoute) or not route.path.startswith("/api/"):
            continue
        for method in route.methods:
            if (method, route.path) in PUBLIC_ROUTES:
                continue
            url = re.sub(r"\{[^}]+\}", "1", route.path)
            resp = client.request(method, url, json=BODIES.get(route.path))
            checked += 1
            if resp.status_code not in (401, 403):
                exposed.append(f"{method} {route.path} -> {resp.status_code}")
    assert checked > 50
    assert exposed == []


@pytest.mark.parametrize("method,path", TOKEN_ROUTES)
def test_token_routes_work_with_a_logged_in_session(client, method, path):
    log_in(client)
    resp = client.request(method, path)
    assert resp.status_code == 200
    assert resp.json()["token"]


@pytest.mark.parametrize("method,path", TOKEN_ROUTES)
def test_token_routes_reject_the_mcp_token(client, method, path):
    """A leaked MCP token must not be able to read or replace either token."""
    headers = {"Authorization": f"Bearer {get_or_create_token(state.get_conn())}"}
    # Proves the token itself is good, so the 401 below means something.
    assert client.get("/api/stats", headers=headers).status_code == 200
    assert client.request(method, path, headers=headers).status_code == 401


def test_external_translate_token_still_reaches_its_own_routes(client):
    token = external_translate.get_or_create_token(state.get_conn())
    headers = {"Authorization": f"Bearer {token}"}
    # Past auth: an unknown job is 404, an empty body fails validation.
    assert client.get("/api/external-translate/1", headers=headers).status_code == 404
    assert client.post("/api/external-translate", headers=headers, json={}).status_code == 422
