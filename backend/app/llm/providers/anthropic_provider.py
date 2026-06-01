"""Anthropic Claude provider."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.llm.base import LLMMessage, LLMProvider, LLMResponse, ProviderError


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def _client(self):
        try:
            from anthropic import AsyncAnthropic
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("anthropic package not installed") from exc
        if not self.api_key:
            raise ProviderError("Anthropic API key missing")
        return AsyncAnthropic(api_key=self.api_key)

    @staticmethod
    def _split(messages: list[LLMMessage]) -> tuple[str, list[dict[str, Any]]]:
        """Claude takes system separately; merge system messages."""
        system_parts: list[str] = []
        convo: list[dict[str, Any]] = []
        for m in messages:
            if m.role == "system":
                system_parts.append(m.content)
                continue
            if m.images:
                blocks: list[dict[str, Any]] = [{"type": "text", "text": m.content}]
                for url in m.images:
                    # Expect data URLs: data:image/png;base64,xxxx
                    if url.startswith("data:"):
                        header, b64 = url.split(",", 1)
                        media_type = header.split(";")[0].removeprefix("data:")
                        blocks.append(
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": b64,
                                },
                            }
                        )
                convo.append({"role": m.role, "content": blocks})
            else:
                convo.append({"role": m.role, "content": m.content})
        return "\n".join(system_parts), convo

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
        system, convo = self._split(messages)
        resp = await client.messages.create(
            model=model,
            system=system or None,
            messages=convo,
            temperature=temperature,
            max_tokens=max_tokens or 2048,
        )
        text = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )
        return LLMResponse(content=text, model=model, provider=self.name, raw=resp)

    async def stream(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        client = self._client()
        system, convo = self._split(messages)
        async with client.messages.stream(
            model=model,
            system=system or None,
            messages=convo,
            temperature=temperature,
            max_tokens=max_tokens or 2048,
        ) as stream:
            async for text in stream.text_stream:
                yield text
