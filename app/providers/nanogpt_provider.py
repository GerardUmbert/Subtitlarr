"""NanoGPT provider (https://nano-gpt.com), via its OpenAI-compatible
https://api.nano-gpt.com/api/v1/chat/completions endpoint.
"""
from app.providers.openai_compatible_provider import OpenAICompatibleProvider

_API_BASE = "https://api.nano-gpt.com/api/v1"
DEFAULT_NANOGPT_TIMEOUT_SECONDS = 600.0


class NanoGPTProvider(OpenAICompatibleProvider):
    name = "nanogpt"
    provider_type = "nanogpt"
    api_base = _API_BASE
    provider_label = "NanoGPT"
    # NanoGPT documents 429 + Retry-After. When absent, use a short wait:
    # limits vary by endpoint/account and are not one global per-minute cap.
    rate_limit_fallback_seconds = 5.0
    # https://docs.nano-gpt.com/api-reference/miscellaneous/rate-limits
    # These are calendar-window or spend limits, not transient throttles.
    quota_error_codes = frozenset({
        "api_key_rpd_limit",
        "api_key_weekly_request_limit",
        "api_key_monthly_request_limit",
        "api_key_usd_limit",
        "api_key_weekly_usd_limit",
        "api_key_monthly_usd_limit",
        "api_key_input_token_limit",
        "api_key_weekly_input_token_limit",
        "api_key_monthly_input_token_limit",
        "api_key_daily_subscription_token_limit",
        "api_key_weekly_subscription_token_limit",
        "api_key_monthly_subscription_token_limit",
        "api_account_monthly_usd_limit",
    })

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-4o-mini",
        timeout: float = DEFAULT_NANOGPT_TIMEOUT_SECONDS,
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