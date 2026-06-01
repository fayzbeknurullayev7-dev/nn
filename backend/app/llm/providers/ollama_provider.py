"""Local LLM provider via Ollama (http://localhost:11434)."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.llm.base import LLMMessage, LLMProvider, LLMResponse, ProviderError


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(api_key, **kwargs)
        self.base_url = kwargs.get("base_url", "http://localhost:11434").rstrip("/")

    @staticmethod
    def _to_payload(messages: list[LLMMessage]) -> list[dict[str, Any]]:
        payload = []
        for m in messages:
            entry: dict[str, Any] = {"role": m.role, "content": m.content}
            if m.images:
                # Ollama expects raw base64 (no data: prefix)
                entry["images"] = [
                    u.split(",", 1)[-1] if u.startswith("data:") else u
                    for u in m.images
                ]
            payload.append(entry)
        return payload

    async def complete(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": model,
                        "messages": self._to_payload(messages),
                        "stream": False,
                        "options": {"temperature": temperature},
                    },
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Ollama request failed: {exc}") from exc
        return LLMResponse(
            content=data.get("message", {}).get("content", ""),
            model=model,
            provider=self.name,
            raw=data,
        )

    async def stream(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": model,
                    "messages": self._to_payload(messages),
                    "stream": True,
                    "options": {"temperature": temperature},
                },
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    token = chunk.get("message", {}).get("content")
                    if token:
                        yield token
