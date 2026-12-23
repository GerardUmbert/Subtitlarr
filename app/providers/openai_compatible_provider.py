"""Shared implementation for providers that expose an OpenAI-compatible
/chat/completions API. Subclasses supply only the endpoint/identity bits;
the prompt, batching, retry and error semantics stay identical across
providers so a cascade can mix them freely.
"""
import asyncio
import time

import httpx

from app.providers.base import (
    ProviderAuthError,
    ProviderError,
    ProviderRateLimitedError,
    ProviderStatus,
    TranslationProvider,
)
from app.providers.prompts import build_system_prompt, build_user_prompt


class OpenAICompatibleProvider(TranslationProvider):
    """Base for NanoGPT/Eden AI-style providers.

    `api_base` is the URL the SDK/OpenAI client would call `base_url`; the
    request itself is always POSTed to ``/chat/completions`` below it.
    """

    api_base: str = ""
    provider_label: str = "OpenAI-compatible"
    # Used only when the provider doesn't send Retry-After on a 429.
    rate_limit_fallback_seconds: float = 5.0
    # Provider-specific machine-readable error codes that mean a usage or
    # spending cap was hit. Those must not be retried within the same run.
    quota_error_codes: frozenset[str] = frozenset()

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 600.0,
        temperature: float | None = None,
        instance_name: str | None = None,
    ):
        if instance_name:
            self.name = instance_name
        self._model = model
        self.model = model
        self._temperature = temperature
        self._client = httpx.AsyncClient(
            base_url=self.api_base,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )
        # Shared across every call on this ONE provider instance so a 429
        # pauses other in-flight batches instead of letting them pile on.
        self._rate_limited_until: float = 0.0

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _wait_for_rate_limit_clear(self) -> None:
        remaining = self._rate_limited_until - time.monotonic()
        if remaining > 0:
            await asyncio.sleep(remaining)

    async def translate(
        self,
        dialogue_text: str,
        source_lang: str,
        target_lang: str,
        catalan_vegeta_insults: bool = False,
        language_variants: dict[str, str] | None = None,
    ) -> str:
        system_prompt = build_system_prompt(
            source_lang, target_lang, catalan_vegeta_insults, language_variants,
            extra_instructions=self.extra_instructions,
        )
        return await self._chat_completion([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_prompt(dialogue_text)},
        ])

    async def ask(self, prompt: str) -> str:
        """Generic single-prompt call used by language checks."""
        return await self._chat_completion([{"role": "user", "content": prompt}])

    def _retry_after_seconds(self, resp: httpx.Response) -> float:
        raw = resp.headers.get("Retry-After")
        if raw:
            try:
                return max(0.0, float(raw))
            except ValueError:
                pass
        return self.rate_limit_fallback_seconds

    def _error_code(self, resp: httpx.Response) -> str:
        try:
            body = resp.json()
        except ValueError:
            return ""
        error = body.get("error", {}) if isinstance(body, dict) else {}
        if not isinstance(error, dict):
            return ""
        return str(error.get("code") or "")

    async def _chat_completion(self, messages: list[dict]) -> str:
        await self._wait_for_rate_limit_clear()
        body = {"model": self._model, "messages": messages}
        if self._temperature is not None:
            body["temperature"] = self._temperature
        try:
            resp = await self._client.post("/chat/completions", json=body)
        except httpx.TimeoutException as exc:
            raise ProviderRateLimitedError(
                f"{self.provider_label} request timed out: {exc}"
            ) from exc
        except httpx.ConnectError as exc:
            raise ProviderRateLimitedError(
                f"{self.provider_label} connection failed: {exc}"
            ) from exc

        if resp.status_code == 429:
            wait_seconds = self._retry_after_seconds(resp)
            error_code = self._error_code(resp)
            if error_code in self.quota_error_codes:
                # Daily/weekly/monthly usage or spend caps won't clear by
                # waiting inside this run. Fail this item and let the cascade
                # try the next engine instead of sleeping until the reset.
                raise ProviderError(
                    f"{self.provider_label} quota/spending limit reached "
                    f"({error_code}); wait for the provider reset or adjust "
                    "the key's limits"
                )
            self._rate_limited_until = time.monotonic() + wait_seconds
            raise ProviderRateLimitedError(
                f"{self.provider_label} rate limit hit (429)",
                retry_after_seconds=wait_seconds,
            )
        if resp.status_code >= 500:
            raise ProviderRateLimitedError(
                f"{self.provider_label} server error ({resp.status_code}): {resp.text}"
            )
        if resp.status_code in (401, 403):
            raise ProviderAuthError(
                f"{self.provider_label} request failed "
                f"({resp.status_code}): {resp.text}"
            )
        if resp.status_code != 200:
            raise ProviderError(
                f"{self.provider_label} request failed "
                f"({resp.status_code}): {resp.text}"
            )

        try:
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"Unexpected {self.provider_label} response shape: {resp.text}"
            ) from exc

    async def test_connection(self) -> ProviderStatus:
        try:
            resp = await self._client.post(
                "/chat/completions",
                json={
                    "model": self._model,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": "Say 'ok'."},
                    ],
                    "max_tokens": 8,
                },
            )
        except httpx.HTTPError as exc:
            return ProviderStatus(ok=False, detail=str(exc))
        if resp.status_code != 200:
            return ProviderStatus(ok=False, detail=f"HTTP {resp.status_code}: {resp.text}")
        return ProviderStatus(ok=True, detail="API key valid")