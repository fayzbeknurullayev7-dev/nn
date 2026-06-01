"""Planner agent — decomposes a task into ordered steps and routes them."""
from __future__ import annotations

import json

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.llm.base import LLMMessage


class PlannerAgent(BaseAgent):
    name = "planner"
    system_prompt = (
        "You are the Planner in a multi-agent system. Break the user's request "
        "into a short ordered list of concrete steps. For each step pick the best "
        "executor from: research (needs web/up-to-date info), coding (write/analyze "
        "code), memory (recall or store user facts), or answer (direct reply). "
        "Respond ONLY with compact JSON: "
        '{"reasoning": "...", "steps": [{"executor": "...", "task": "..."}]}'
    )

    async def run(self, ctx: AgentContext) -> AgentResult:
        messages = self._base_messages(ctx)
        messages.append(
            LLMMessage(role="user", content=f"User request:\n{ctx.user_message}")
        )
        raw = await self._ask(ctx, messages, temperature=0.2)
        plan = self._parse(raw)
        ctx.scratchpad["plan"] = plan
        thought = plan.get("reasoning", "")
        steps_desc = "; ".join(
            f"{s.get('executor')}: {s.get('task')}" for s in plan.get("steps", [])
        )
        return AgentResult(
            agent=self.name,
            output=json.dumps(plan),
            thought=thought or f"Planned steps: {steps_desc}",
        )

    @staticmethod
    def _parse(raw: str) -> dict:
        raw = raw.strip()
        # Strip markdown fences if the model wrapped the JSON
        if raw.startswith("```"):
            raw = raw.strip("`")
            raw = raw[raw.find("{") :]
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and "steps" in data:
                return data
        except json.JSONDecodeError:
            pass
        # Fallback: single direct-answer step
        return {"reasoning": "fallback", "steps": [{"executor": "answer", "task": ""}]}
