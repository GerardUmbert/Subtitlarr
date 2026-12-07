"""A saved API key is only ever sent to the server URL it was saved with.
Keys are write-only over the API (reads return them masked), which means
nothing if a caller can point the URL somewhere else and have the saved key
delivered there."""


def same_server(url: str | None, saved_url: str | None) -> bool:
    """Deliberately strict: only surrounding whitespace and a trailing slash
    are ignored. A false mismatch costs retyping a key; a false match leaks
    one."""
    return (url or "").strip().rstrip("/") == (saved_url or "").strip().rstrip("/")
