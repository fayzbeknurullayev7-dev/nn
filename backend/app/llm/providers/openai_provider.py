"""OpenAI chat-completions provider (also serves OpenAI-compatible endpoints)."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.llm.base import LLMMessage, LLMProvider, LLMResponse, ProviderError


class OpenAIProvider(LLMProvider):
    name = "openai"

    def _client(self):
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("openai package not installed") from exc
        if not self.api_key:
            raise ProviderError("OpenAI API key missing")
        return AsyncOpenAI(api_key=self.api_key)

    @staticmethod
    def _to_payload(messages: list[LLMMessage]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for m in messages:
            if m.images:
                parts: list[dict[str, Any]] = [{"type": "text", "text": m.content}]
                for url in m.images:
                    parts.append({"type": "image_url", "image_url": {"url": url}})
                out.append({"role": m.role, "content": parts})
            else:
                out.append({"role": m.role, "content": m.content})
        return out

    async def complete(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        client = self._client()
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": self._to_payload(messages),
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        resp = await client.chat.completions.create(**kwargs)
        choice = resp.choices[0].message
        tool_calls = [
            {
                "id": tc.id,
                "name": tc.function.name,
                "arguments": tc.function.arguments,
            }
            for tc in (choice.tool_calls or [])
        ]
        return LLMResponse(
            content=choice.content or "",
            model=model,
            provider=self.name,
            raw=resp,
            tool_calls=tool_calls,
        )

    async def stream(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        client = self._client()
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": self._to_payload(messages),
            "temperature": temperature,
            "stream": True,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        stream = await client.chat.completions.create(**kwargs)
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
