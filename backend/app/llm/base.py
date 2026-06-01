"""Provider-agnostic LLM interface.

Every concrete provider implements `complete` (single-shot) and `stream`
(async token generator). Providers are intentionally lazy about importing their
SDKs so the server boots even when an optional dependency is missing.
"""
from __future__ import annotations

import abc
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]


@dataclass
class LLMMessage:
    role: Role
    content: str
    # Optional multimodal image data URLs / tool metadata
    images: list[str] = field(default_factory=list)
    name: str | None = None


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    raw: Any = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


class LLMProvider(abc.ABC):
    """Abstract base for all chat-completion providers."""

    name: str = "base"

    def __init__(self, api_key: str | None = None, **kwargs: Any) -> None:
        self.api_key = api_key
        self.options = kwargs

    @abc.abstractmethod
    async def complete(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        """Return a single completion."""

    @abc.abstractmethod
    async def stream(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield response tokens as they arrive."""
        raise NotImplementedError
        yield ""  # pragma: no cover - makes this an async generator


class ProviderError(RuntimeError):
    """Raised when a provider call fails or a dependency is missing."""
