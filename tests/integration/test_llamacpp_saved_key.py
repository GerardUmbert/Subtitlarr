import httpx
import pytest
import respx
from fastapi.testclient import TestClient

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


def _create(client) -> str:
    resp = client.post("/api/config/engine-instances", json={
        "name": "llama", "provider_type": "llamacpp",
        "config": {"base_url": "http://saved.test:8080", "api_key": "savedkey"},
    })
    return f"/api/config/engine-instances/{resp.json()['id']}"


@respx.mock
def test_saved_key_is_not_sent_to_a_different_url_when_testing(client):
    url = _create(client)
    other = respx.route(host="other.test").mock(return_value=httpx.Response(200, json={"data": []}))

    client.post(f"{url}/test", json={"config": {"base_url": "http://other.test:8080"}})

    assert other.called
    assert all("authorization" not in call.request.headers for call in other.calls)


def test_changing_url_without_a_key_clears_it(client):
    resp = client.put(_create(client), json={"config": {"base_url": "http://other.test:8080"}})
    assert resp.json()["config"]["has_api_key"] is False


def test_changing_url_with_a_new_key_keeps_the_new_one(client):
    resp = client.put(_create(client), json={
        "config": {"base_url": "http://other.test:8080", "api_key": "newkey"},
    })
    assert resp.json()["config"]["has_api_key"] is True


def test_unchanged_url_keeps_the_saved_key(client):
    resp = client.put(_create(client), json={"config": {"base_url": "http://saved.test:8080"}})
    assert resp.json()["config"]["has_api_key"] is True
