"""Factory that resolves a provider name + key into a concrete LLMProvider.

Resolution order for the API key:
  1. explicit per-user key (decrypted, passed in)
  2. server-wide key from settings/.env
"""
from __future__ import annotations

from app.core.config import settings
from app.llm.base import LLMProvider, ProviderError
from app.llm.providers.anthropic_provider import AnthropicProvider
from app.llm.providers.gemini_provider import GeminiProvider
from app.llm.providers.ollama_provider import OllamaProvider
from app.llm.providers.openai_provider import OpenAIProvider

_REGISTRY: dict[str, type[LLMProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "ollama": OllamaProvider,
}


def _default_key(provider: str) -> str | None:
    return {
        "openai": settings.openai_api_key,
        "anthropic": settings.anthropic_api_key,
        "gemini": settings.gemini_api_key,
        "ollama": None,
    }.get(provider)


def get_provider(provider: str | None = None, user_key: str | None = None) -> LLMProvider:
    name = (provider or settings.default_provider).lower()
    cls = _REGISTRY.get(name)
    if cls is None:
        raise ProviderError(f"Unknown provider '{name}'")
    key = user_key or _default_key(name)
    if name == "ollama":
        return cls(api_key=None, base_url=settings.ollama_base_url)
    return cls(api_key=key)


def available_providers() -> list[str]:
    return list(_REGISTRY)
