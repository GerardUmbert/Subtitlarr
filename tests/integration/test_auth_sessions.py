import pytest
from fastapi.testclient import TestClient

from app import cli
from app.config import settings
from app.main import app

from tests.integration.conftest import log_in

PASSWORD = "test-password-123"  # what conftest.log_in leaves behind


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "test.db"))
    monkeypatch.setattr(settings, "bazarr_base_url", "")
    monkeypatch.setattr(settings, "bazarr_api_key", "")
    with TestClient(app) as c:
        log_in(c)
        yield c


def _second_session() -> TestClient:
    other = TestClient(app)
    other.headers["Origin"] = "http://testserver"
    other.post("/api/auth/login", json={"username": "admin", "password": PASSWORD})
    assert other.get("/api/auth/account").status_code == 200
    return other


@pytest.mark.parametrize("url,body", [
    ("/api/auth/change-password", {"current_password": PASSWORD, "new_password": "another-one"}),
    ("/api/auth/account",
     {"current_password": PASSWORD, "new_username": "admin", "new_password": "another-one"}),
])
def test_password_change_ends_other_sessions_only(client, url, body):
    other = _second_session()

    assert client.post(url, json=body).status_code == 200

    assert other.get("/api/auth/account").status_code == 401
    assert other.get("/api/mcp/status").status_code == 401
    assert client.get("/api/mcp/status").status_code == 200


def test_username_change_keeps_sessions(client):
    other = _second_session()
    client.post("/api/auth/account", json={"current_password": PASSWORD, "new_username": "someone"})
    assert other.get("/api/auth/account").status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_reference_pages_are_not_served(client, path):
    assert client.get(path).status_code in (401, 404)
