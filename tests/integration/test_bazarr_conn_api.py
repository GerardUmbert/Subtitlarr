import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app import state
from app.config import settings
from app.main import app

from tests.integration.conftest import log_in


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "test.db"))
    monkeypatch.setattr(settings, "bazarr_base_url", "")
    monkeypatch.setattr(settings, "bazarr_api_key", "")
    with TestClient(app) as c:
        log_in(c)
        yield c


@respx.mock
def test_test_connection_uses_unsaved_form_values_without_persisting(client):
    respx.get("http://form-entered.test:6767/api/system/status").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    resp = client.post(
        "/api/config/bazarr/test",
        json={"base_url": "http://form-entered.test:6767", "api_key": "unsaved-key"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}

    # crucially: nothing was persisted by testing
    cfg = client.get("/api/config/bazarr").json()
    assert cfg["base_url"] != "http://form-entered.test:6767"
    assert cfg["has_key"] is False


@respx.mock
def test_test_connection_falls_back_to_saved_values_when_field_blank(client):
    respx.get("http://saved.test:6767/api/system/status").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    save_resp = client.post(
        "/api/config/bazarr", json={"base_url": "http://saved.test:6767", "api_key": "savedkey"}
    )
    assert save_resp.status_code == 200

    resp = client.post("/api/config/bazarr/test", json={"base_url": None, "api_key": None})
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


def test_test_connection_no_url_configured_reports_clearly(client):
    resp = client.post("/api/config/bazarr/test", json={})
    assert resp.status_code == 200
    assert resp.json()["ok"] is False


def _save(client, base_url="http://saved.test:6767", api_key="savedkey"):
    return client.post("/api/config/bazarr", json={"base_url": base_url, "api_key": api_key})


@respx.mock
def test_saved_key_is_not_sent_to_a_different_url_when_testing(client):
    respx.get("http://saved.test:6767/api/system/status").mock(return_value=httpx.Response(200))
    other = respx.get("http://other.test:6767/api/system/status").mock(return_value=httpx.Response(200))
    _save(client)

    resp = client.post("/api/config/bazarr/test", json={"base_url": "http://other.test:6767"})

    assert resp.json()["ok"] is False
    assert "API key" in resp.json()["detail"]
    assert not other.called


@respx.mock
def test_changing_url_without_a_key_is_rejected(client):
    _save(client)
    resp = _save(client, base_url="http://other.test:6767", api_key=None)

    assert resp.status_code == 422
    assert client.get("/api/config/bazarr").json()["base_url"] == "http://saved.test:6767"


@respx.mock
def test_same_url_with_trailing_slash_keeps_the_saved_key(client):
    _save(client)
    resp = _save(client, base_url="http://saved.test:6767/", api_key=None)

    assert resp.status_code == 200
    assert client.get("/api/config/bazarr").json()["has_key"] is True
