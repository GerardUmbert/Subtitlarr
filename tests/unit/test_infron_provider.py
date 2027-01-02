import json

import httpx
import pytest
import respx

from app.providers.base import ProviderAuthError, ProviderRateLimitedError
from app.providers.registry import build_provider

_URL = "https://llm.onerouter.pro/v1/chat/completions"


@pytest.mark.asyncio
@respx.mock
async def test_infron_sends_numbered_dialogue_to_the_fixed_chat_endpoint():
    route = respx.post(_URL).respond(
        200, json={"choices": [{"message": {"content": "1\nHola.\n\n2\nAdiós."}}]}
    )
    provider = build_provider(
        "infron",
        {
            "api_key": "test-key",
            "model": "qwen/qwen3.6-plus",
            "base_url": "https://ignored.example",
            "temperature": 0.3,
        },
        instance_name="Spanish subtitles",
    )
    try:
        translated = await provider.translate("1\nHello.\n\n2\nBye.", "en", "es")
    finally:
        await provider.aclose()

    assert provider.provider_type == "infron"
    assert provider.name == "Spanish subtitles"
    assert translated == "1\nHola.\n\n2\nAdiós."
    assert route.call_count == 1
    request = route.calls[0].request
    assert request.headers["Authorization"] == "Bearer test-key"
    body = json.loads(request.content)
    assert body["model"] == "qwen/qwen3.6-plus"
    assert body["temperature"] == 0.3
    assert "professional subtitle translator" in body["messages"][0]["content"]
    assert body["messages"][1] == {"role": "user", "content": "1\nHello.\n\n2\nBye."}


@pytest.mark.asyncio
@respx.mock
async def test_infron_connection_test_uses_a_short_chat_request():
    route = respx.post(_URL).respond(401, json={"error": {"message": "Invalid key"}})
    provider = build_provider("infron", {"api_key": "invalid"})
    try:
        status = await provider.test_connection()
    finally:
        await provider.aclose()
    assert not status.ok
    assert "401" in status.detail
    body = json.loads(route.calls[0].request.content)
    assert body["model"] == "openai/gpt-4o-mini"
    assert body["max_tokens"] == 8


@pytest.mark.asyncio
@respx.mock
async def test_infron_distinguishes_credentials_from_a_retryable_limit():
    respx.post(_URL).mock(side_effect=[
        httpx.Response(401, json={"error": {"message": "Invalid key"}}),
        httpx.Response(429, headers={"Retry-After": "12"}),
    ])
    provider = build_provider("infron", {"api_key": "test-key"})
    try:
        with pytest.raises(ProviderAuthError, match="Infron"):
            await provider.ask("Which language?")
        with pytest.raises(ProviderRateLimitedError) as exc:
            await provider.ask("Which language?")
        assert exc.value.retry_after_seconds == 12
    finally:
        await provider.aclose()
