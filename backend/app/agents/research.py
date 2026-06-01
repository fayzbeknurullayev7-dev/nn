"""Research agent — gathers external information via tool calling."""
from __future__ import annotations

import json

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.llm.base import LLMMessage
from app.tools import default_registry


class ResearchAgent(BaseAgent):
    name = "research"
    system_prompt = (
        "You are the Research agent. Use the available tools (especially web_search) "
        "to gather accurate, current information. Never fabricate facts or URLs. "
        "If a tool reports it is unavailable, say so honestly and answer from "
        "general knowledge while flagging that it may be out of date."
    )

    async def run(self, ctx: AgentContext) -> AgentResult:
        messages = self._base_messages(ctx)
        messages.append(LLMMessage(role="user", content=ctx.user_message))

        tool_calls_made: list[dict] = []
        # One round of tool calling, then a grounded synthesis.
        try:
            first = await ctx.provider.complete(
                messages,
                ctx.model,
                temperature=0.3,
                tools=default_registry.schemas(),
            )
        except Exception:
            # Provider may not support tools; just answer directly.
            answer = await self._ask(ctx, messages, temperature=0.3)
            return AgentResult(agent=self.name, output=answer, thought="direct research")

        for call in first.tool_calls:
            args = call.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            observation = await default_registry.dispatch(call["name"], args)
            tool_calls_made.append({"name": call["name"], "arguments": args})
            messages.append(
                LLMMessage(role="tool", content=observation, name=call["name"])
            )

        if tool_calls_made:
            messages.append(
                LLMMessage(
                    role="user",
                    content="Synthesize a grounded answer from the tool results above.",
                )
            )
            answer = await self._ask(ctx, messages, temperature=0.3)
        else:
            answer = first.content

        return AgentResult(
            agent=self.name,
            output=answer,
            thought="researched with tools" if tool_calls_made else "answered directly",
            tool_calls=tool_calls_made,
        )
