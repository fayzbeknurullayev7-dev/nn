"""Coding agent — writes, explains, refactors, and reviews code."""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.llm.base import LLMMessage


class CodingAgent(BaseAgent):
    name = "coding"
    system_prompt = (
        "You are the Coding agent, an expert software engineer. Write correct, "
        "idiomatic, production-quality code. Prefer clarity, include brief "
        "explanations, and always use fenced code blocks with a language tag "
        "(e.g. ```python). When reviewing code, point out bugs, complexity, and "
        "security issues with concrete fixes."
    )

    async def run(self, ctx: AgentContext) -> AgentResult:
        messages = self._base_messages(ctx)
        # Provide recent history so the agent can reference earlier code/context.
        messages.extend(ctx.history[-6:])
        messages.append(LLMMessage(role="user", content=ctx.user_message))
        answer = await self._ask(ctx, messages, temperature=0.2)
        return AgentResult(agent=self.name, output=answer, thought="generated/analyzed code")
