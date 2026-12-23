"""Eden AI provider (https://www.edenai.co), via its OpenAI-compatible
https://api.edenai.run/v3/chat/completions endpoint.
"""
from app.providers.openai_compatible_provider import OpenAICompatibleProvider

_API_BASE = "https://api.edenai.run/v3"
DEFAULT_EDENAI_TIMEOUT_SECONDS = 600.0


class EdenAIProvider(OpenAICompatibleProvider):
    name = "edenai"
    provider_type = "edenai"
    api_base = _API_BASE
    provider_label = "Eden AI"
    # Eden AI documents a 10 requests/second account limit; a short wait
    # is enough when a 429 arrives without an explicit Retry-After.
    rate_limit_fallback_seconds = 1.0

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-4o-mini",
        timeout: float = DEFAULT_EDENAI_TIMEOUT_SECONDS,
        temperature: float | None = None,
        instance_name: str | None = None,
    ):
        super().__init__(
            api_key=api_key,
            model=model,
            timeout=timeout,
            temperature=temperature,
            instance_name=instance_name,
        )