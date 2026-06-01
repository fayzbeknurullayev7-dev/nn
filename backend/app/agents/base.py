"""Base class shared by all specialized agents."""
from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any

from app.llm.base import LLMMessage, LLMProvider


@dataclass
class AgentContext:
    """Everything an agent needs to do its job in one request."""

    user_id: str
    provider: LLMProvider
    model: str
    user_message: str
    history: list[LLMMessage] = field(default_factory=list)
    rag_context: str = ""
    memories: list[str] = field(default_factory=list)
    preferences: dict[str, str] = field(default_factory=dict)
    scratchpad: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent: str
    output: str
    thought: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


class BaseAgent(abc.ABC):
    name: str = "agent"
    system_prompt: str = "You are a helpful assistant."

    async def _ask(
        self, ctx: AgentContext, messages: list[LLMMessage], *, temperature: float = 0.5
    ) -> str:
        resp = await ctx.provider.complete(messages, ctx.model, temperature=temperature)
        return resp.content

    def _base_messages(self, ctx: AgentContext) -> list[LLMMessage]:
        msgs: list[LLMMessage] = [LLMMessage(role="system", content=self.system_prompt)]
        if ctx.preferences:
            prefs = "; ".join(f"{k}={v}" for k, v in ctx.preferences.items())
            msgs.append(LLMMessage(role="system", content=f"User preferences: {prefs}"))
        if ctx.memories:
            mem = "\n".join(f"- {m}" for m in ctx.memories)
            msgs.append(
                LLMMessage(role="system", content=f"Relevant long-term memory:\n{mem}")
            )
        if ctx.rag_context:
            msgs.append(LLMMessage(role="system", content=ctx.rag_context))
        return msgs

    @abc.abstractmethod
    async def run(self, ctx: AgentContext) -> AgentResult: ...
