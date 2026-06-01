"""Orchestrator — the conductor of the multi-agent system.

Pipeline per user turn:
  1. Memory recall + preferences  (context enrichment)
  2. RAG retrieval                (document grounding)
  3. Planner                      (decompose into steps)
  4. Route each step              -> Research / Coding / direct answer
  5. Synthesis                    (compose a single coherent reply)
  6. Memory agent                 (persist durable facts)

It returns the final answer plus a reasoning trace so the UI can show the
agentic "thinking" steps, Claude-style.
"""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult
from app.agents.coding import CodingAgent
from app.agents.memory_agent import MemoryAgent
from app.agents.planner import PlannerAgent
from app.agents.research import ResearchAgent
from app.core.logging import get_logger
from app.llm.base import LLMMessage, LLMProvider
from app.memory.manager import MemoryManager
from app.rag.retriever import build_context_block, retrieve
from app.schemas.chat import ReasoningStep

logger = get_logger(__name__)

_SYNTHESIS_PROMPT = (
    "You are Aether, a thoughtful AI assistant in the style of Claude: clear, "
    "honest, and well-structured. Using the sub-agent results below, write the "
    "final answer for the user. Use Markdown. Do not mention the internal agents."
)


class Orchestrator:
    def __init__(self, provider: LLMProvider, model: str, memory: MemoryManager) -> None:
        self.provider = provider
        self.model = model
        self.memory = memory
        self.planner = PlannerAgent()
        self.research = ResearchAgent()
        self.coding = CodingAgent()
        self.memory_agent = MemoryAgent(memory)

    async def handle(
        self,
        user_id: str,
        conversation_id: str,
        user_message: str,
        *,
        use_rag: bool = True,
        use_agents: bool = True,
        image_urls: list[str] | None = None,
    ) -> tuple[str, list[ReasoningStep], list[dict]]:
        history = await self.memory.short_term(conversation_id)
        memories = await self.memory.recall(user_id, user_message)
        preferences = await self.memory.get_preferences(user_id)

        rag_context = ""
        if use_rag:
            chunks = await retrieve(user_id, user_message)
            rag_context = build_context_block(chunks)

        ctx = AgentContext(
            user_id=user_id,
            provider=self.provider,
            model=self.model,
            user_message=user_message,
            history=history,
            rag_context=rag_context,
            memories=memories,
            preferences=preferences,
        )

        reasoning: list[ReasoningStep] = []
        tool_calls: list[dict] = []

        if not use_agents:
            answer = await self._direct(ctx, image_urls or [])
            await self.memory_agent.run(ctx)
            return answer, reasoning, tool_calls

        # 1. Plan
        plan_result = await self.planner.run(ctx)
        plan = ctx.scratchpad.get("plan", {"steps": []})
        reasoning.append(
            ReasoningStep(agent="planner", thought=plan_result.thought, action="plan")
        )

        # 2. Execute steps
        executor_outputs: list[str] = []
        for step in plan.get("steps", []):
            executor = (step.get("executor") or "answer").lower()
            task = step.get("task") or user_message
            step_ctx = AgentContext(
                user_id=ctx.user_id,
                provider=ctx.provider,
                model=ctx.model,
                user_message=task,
                history=ctx.history,
                rag_context=ctx.rag_context,
                memories=ctx.memories,
                preferences=ctx.preferences,
            )
            result = await self._route(executor, step_ctx)
            if result:
                executor_outputs.append(f"[{result.agent}] {result.output}")
                reasoning.append(
                    ReasoningStep(
                        agent=result.agent,
                        thought=result.thought,
                        action=executor,
                        observation=result.output[:400],
                    )
                )
                tool_calls.extend(result.tool_calls)

        # 3. Synthesize
        answer = await self._synthesize(ctx, executor_outputs, image_urls or [])

        # 4. Persist durable memory (best-effort)
        try:
            await self.memory_agent.run(ctx)
        except Exception as exc:  # pragma: no cover
            logger.warning("Memory agent failed: %s", exc)

        return answer, reasoning, tool_calls

    async def _route(self, executor: str, ctx: AgentContext) -> AgentResult | None:
        if executor == "research":
            return await self.research.run(ctx)
        if executor == "coding":
            return await self.coding.run(ctx)
        if executor == "memory":
            return await self.memory_agent.run(ctx)
        if executor == "answer":
            return AgentResult(agent="answer", output="", thought="defer to synthesis")
        return None

    async def _direct(self, ctx: AgentContext, images: list[str]) -> str:
        messages = [LLMMessage(role="system", content=_SYNTHESIS_PROMPT)]
        if ctx.rag_context:
            messages.append(LLMMessage(role="system", content=ctx.rag_context))
        messages.extend(ctx.history)
        messages.append(
            LLMMessage(role="user", content=ctx.user_message, images=images)
        )
        resp = await ctx.provider.complete(messages, ctx.model, temperature=0.6)
        return resp.content

    async def _synthesize(
        self, ctx: AgentContext, outputs: list[str], images: list[str]
    ) -> str:
        messages = [LLMMessage(role="system", content=_SYNTHESIS_PROMPT)]
        if ctx.memories:
            messages.append(
                LLMMessage(
                    role="system",
                    content="Long-term memory:\n" + "\n".join(ctx.memories),
                )
            )
        if ctx.rag_context:
            messages.append(LLMMessage(role="system", content=ctx.rag_context))
        messages.extend(ctx.history)
        agent_block = "\n\n".join(outputs) if outputs else "(no sub-agent output)"
        messages.append(
            LLMMessage(
                role="user",
                content=f"User message: {ctx.user_message}\n\n"
                f"Sub-agent results:\n{agent_block}",
                images=images,
            )
        )
        resp = await ctx.provider.complete(messages, ctx.model, temperature=0.6)
        return resp.content
