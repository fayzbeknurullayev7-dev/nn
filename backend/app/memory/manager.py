"""Unified memory manager.

Three tiers:
  * short-term  : the last N messages of the active conversation (recency window)
  * long-term   : durable semantic facts/summaries stored in the vector store and
                  mirrored in the `memory_items` table
  * preferences : structured key/value user settings (`user_preferences` table)
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.models import Conversation, MemoryItem, Message, UserPreference
from app.llm.base import LLMMessage
from app.llm.embeddings import embed_text
from app.rag.vector_store import vector_store

logger = get_logger(__name__)

SHORT_TERM_WINDOW = 20
_MEMORY_NS = lambda uid: f"mem::{uid}"  # noqa: E731


class MemoryManager:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---------- short term ----------
    async def short_term(self, conversation_id: str) -> list[LLMMessage]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(SHORT_TERM_WINDOW)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        rows = list(reversed(rows))
        return [LLMMessage(role=r.role, content=r.content) for r in rows]  # type: ignore[arg-type]

    # ---------- long term ----------
    async def remember(
        self, user_id: str, content: str, kind: str = "fact", importance: float = 0.5
    ) -> str:
        item = MemoryItem(
            user_id=user_id, kind=kind, content=content, importance=importance
        )
        self.session.add(item)
        await self.session.flush()
        vec = await embed_text(content)
        vector_store.add(
            _MEMORY_NS(user_id),
            [vec],
            [content],
            [{"memory_id": item.id, "kind": kind, "importance": importance}],
        )
        await self.session.commit()
        logger.info("Stored long-term memory for user %s", user_id)
        return item.id

    async def recall(self, user_id: str, query: str, top_k: int = 4) -> list[str]:
        vec = await embed_text(query)
        results = vector_store.search(_MEMORY_NS(user_id), vec, top_k=top_k)
        return [rec.text for rec, score in results if score > 0.1]

    # ---------- preferences ----------
    async def set_preference(self, user_id: str, key: str, value: str) -> None:
        stmt = select(UserPreference).where(
            UserPreference.user_id == user_id, UserPreference.key == key
        )
        existing = (await self.session.execute(stmt)).scalar_one_or_none()
        if existing:
            existing.value = value
        else:
            self.session.add(UserPreference(user_id=user_id, key=key, value=value))
        await self.session.commit()

    async def get_preferences(self, user_id: str) -> dict[str, str]:
        stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        rows = (await self.session.execute(stmt)).scalars().all()
        return {r.key: r.value for r in rows}

    # ---------- conversation lifecycle ----------
    async def get_or_create_conversation(
        self, user_id: str, conversation_id: str | None, provider: str, model: str
    ) -> Conversation:
        if conversation_id:
            conv = await self.session.get(Conversation, conversation_id)
            if conv and conv.user_id == user_id:
                return conv
        conv = Conversation(user_id=user_id, provider=provider, model=model)
        self.session.add(conv)
        await self.session.flush()
        return conv

    async def append_message(
        self, conversation_id: str, role: str, content: str, meta_json: str = ""
    ) -> Message:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            meta_json=meta_json,
        )
        self.session.add(msg)
        await self.session.flush()
        return msg
