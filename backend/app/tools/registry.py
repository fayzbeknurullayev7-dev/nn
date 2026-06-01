"""A minimal but complete tool-calling system.

Tools register a JSON-schema describing their parameters (OpenAI/Anthropic
compatible) and an async callable. The orchestrator exposes the schemas to the
LLM and dispatches the model's chosen tool calls back to the callables.
"""
from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

ToolFn = Callable[..., Awaitable[str]]


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema
    fn: ToolFn

    def openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, t: Tool) -> None:
        self._tools[t.name] = t

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all(self) -> list[Tool]:
        return list(self._tools.values())

    def schemas(self) -> list[dict[str, Any]]:
        return [t.openai_schema() for t in self._tools.values()]

    async def dispatch(self, name: str, arguments: dict[str, Any]) -> str:
        t = self.get(name)
        if t is None:
            return f"[tool error] unknown tool '{name}'"
        try:
            result = t.fn(**arguments)
            if inspect.isawaitable(result):
                result = await result
            return str(result)
        except Exception as exc:  # pragma: no cover - defensive
            return f"[tool error] {name}: {exc}"


default_registry = ToolRegistry()


def tool(name: str, description: str, parameters: dict[str, Any]) -> Callable[[ToolFn], ToolFn]:
    """Decorator to register a function as a tool in the default registry."""

    def deco(fn: ToolFn) -> ToolFn:
        default_registry.register(
            Tool(name=name, description=description, parameters=parameters, fn=fn)
        )
        return fn

    return deco
