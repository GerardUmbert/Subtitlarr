import json

import httpx
import pytest
import respx

from app.providers.base import (
    ProviderAuthError,
    ProviderError,
    ProviderRateLimitedError,
)
from app.providers.nanogpt_provider import NanoGPTProvider

_URL = "https://api.nano-gpt.com/api/v1/chat/completions"


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_translate_uses_real_system_prompt_and_auth_header():
    route = respx.post(_URL).mock(
        return_value=httpx.Response(
            200, json={"choices": [{"message": {"content": "1\nHola."}}]}
        )
    )
    provider = NanoGPTProvider(api_key="testkey", temperature=0.2)
    result = await provider.translate("1\nHello.", "en", "es")

    assert result == "1\nHola."
    request = route.calls[0].request
    assert request.headers["Authorization"] == "Bearer testkey"
    sent_body = json.loads(request.content)
    assert sent_body["model"] == "openai/gpt-4o-mini"
    assert sent_body["temperature"] == 0.2
    assert "professional subtitle translator" in sent_body["messages"][0]["content"]
    assert sent_body["messages"][1]["content"] == "1\nHello."
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_ask_sends_no_system_prompt():
    route = respx.post(_URL).mock(
        return_value=httpx.Response(
            200, json={"choices": [{"message": {"content": "ok"}}]}
        )
    )
    provider = NanoGPTProvider(api_key="testkey")
    assert await provider.ask("Say ok") == "ok"

    sent_body = json.loads(route.calls[0].request.content)
    assert sent_body["messages"] == [{"role": "user", "content": "Say ok"}]
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_rate_limit_uses_retry_after_and_is_retryable():
    respx.post(_URL).mock(
        return_value=httpx.Response(429, headers={"Retry-After": "12"})
    )
    provider = NanoGPTProvider(api_key="testkey")
    with pytest.raises(ProviderRateLimitedError) as excinfo:
        await provider.translate("1\nHello.", "en", "es")
    assert excinfo.value.retry_after_seconds == 12.0
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_daily_usage_limit_is_not_retried():
    respx.post(_URL).mock(
        return_value=httpx.Response(
            429,
            headers={"Retry-After": "3600"},
            json={"error": {"code": "api_key_rpd_limit", "message": "Daily limit"}},
        )
    )
    provider = NanoGPTProvider(api_key="testkey")
    with pytest.raises(ProviderError) as excinfo:
        await provider.translate("1\nHello.", "en", "es")
    assert not isinstance(excinfo.value, ProviderRateLimitedError)
    assert "api_key_rpd_limit" in str(excinfo.value)
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("status_code", [401, 403])
async def test_nanogpt_auth_failures_are_not_retried(status_code):
    respx.post(_URL).mock(return_value=httpx.Response(status_code, text="bad key"))
    provider = NanoGPTProvider(api_key="badkey")
    with pytest.raises(ProviderAuthError):
        await provider.translate("1\nHello.", "en", "es")
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("status_code", [500, 502, 503, 504, 529])
async def test_nanogpt_5xx_is_retryable(status_code):
    respx.post(_URL).mock(return_value=httpx.Response(status_code, text="server error"))
    provider = NanoGPTProvider(api_key="testkey")
    with pytest.raises(ProviderRateLimitedError):
        await provider.translate("1\nHello.", "en", "es")
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_unexpected_response_shape_is_clean_error():
    respx.post(_URL).mock(return_value=httpx.Response(200, json={"unexpected": True}))
    provider = NanoGPTProvider(api_key="testkey")
    with pytest.raises(ProviderError):
        await provider.translate("1\nHello.", "en", "es")
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_test_connection_reports_ok():
    respx.post(_URL).mock(
        return_value=httpx.Response(
            200, json={"choices": [{"message": {"content": "ok"}}]}
        )
    )
    provider = NanoGPTProvider(api_key="testkey")
    status = await provider.test_connection()
    assert status.ok is True
    await provider.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_nanogpt_test_connection_reports_error_detail():
    respx.post(_URL).mock(return_value=httpx.Response(401, text="unauthorized"))
    provider = NanoGPTProvider(api_key="badkey")
    status = await provider.test_connection()
    assert status.ok is False
    assert "401" in status.detail
    await provider.aclose()


def test_nanogpt_defaults_to_gpt_4o_mini():
    provider = NanoGPTProvider(api_key="testkey")
    assert provider._model == "openai/gpt-4o-mini"
    assert provider.provider_type == "nanogpt"