"""Infron chat completions with provider-qualified model IDs."""
from app.providers.openai_compatible_provider import OpenAICompatibleProvider


class InfronProvider(OpenAICompatibleProvider):
    name = "infron"
    provider_type = "infron"
    api_base = "https://llm.onerouter.pro/v1"
    provider_label = "Infron"
