"""Google Gemini provider."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.llm.base import LLMMessage, LLMProvider, LLMResponse, ProviderError


class GeminiProvider(LLMProvider):
    name = "gemini"

    def _model(self, model: str, system: str | None):
        try:
            import google.generativeai as genai
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("google-generativeai not installed") from exc
        if not self.api_key:
            raise ProviderError("Gemini API key missing")
        genai.configure(api_key=self.api_key)
        return genai.GenerativeModel(model, system_instruction=system or None)

    @staticmethod
    def _split(messages: list[LLMMessage]) -> tuple[str, list[dict[str, Any]]]:
        system_parts: list[str] = []
        contents: list[dict[str, Any]] = []
        for m in messages:
            if m.role == "system":
                system_parts.append(m.content)
                continue
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [m.content]})
        return "\n".join(system_parts), contents

    async def complete(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        system, contents = self._split(messages)
        gen_model = self._model(model, system)
        resp = await gen_model.generate_content_async(
            contents,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens or 2048,
            },
        )
        return LLMResponse(
            content=resp.text or "", model=model, provider=self.name, raw=resp
        )

    async def stream(
        self,
        messages: list[LLMMessage],
        model: str,
        *,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        system, contents = self._split(messages)
        gen_model = self._model(model, system)
        resp = await gen_model.generate_content_async(
            contents,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens or 2048,
            },
            stream=True,
        )
        async for chunk in resp:
            if chunk.text:
                yield chunk.text
