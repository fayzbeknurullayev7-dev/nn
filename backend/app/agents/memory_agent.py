"""Memory agent — decides what is worth remembering and recalls it.

It wraps the MemoryManager: it can store durable facts/preferences extracted
from the conversation and recall relevant memories for the current turn.
"""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.llm.base import LLMMessage
from app.memory.manager import MemoryManager


class MemoryAgent(BaseAgent):
    name = "memory"
    system_prompt = (
        "You are the Memory agent. Decide whether the user's message contains a "
        "durable fact or preference worth remembering long-term (e.g. their name, "
        "stack, goals, recurring constraints). If yes, reply with a single concise "
        "sentence capturing the fact prefixed with 'REMEMBER: '. If nothing is worth "
        "storing, reply exactly 'SKIP'."
    )

    def __init__(self, memory: MemoryManager) -> None:
        self.memory = memory

    async def run(self, ctx: AgentContext) -> AgentResult:
        messages = self._base_messages(ctx)
        messages.append(LLMMessage(role="user", content=ctx.user_message))
        decision = (await self._ask(ctx, messages, temperature=0.0)).strip()

        stored = ""
        if decision.upper().startswith("REMEMBER:"):
            fact = decision.split(":", 1)[1].strip()
            if fact:
                await self.memory.remember(ctx.user_id, fact, kind="fact", importance=0.7)
                stored = fact
        return AgentResult(
            agent=self.name,
            output=stored,
            thought=f"stored memory: {stored}" if stored else "nothing to store",
        )
