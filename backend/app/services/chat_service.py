"""Glue between the API layer and the multi-agent orchestrator."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import Orchestrator
from app.core.config import settings
from app.core.encryption import decrypt
from app.db.models import ProviderKey
from app.llm.factory import get_provider
from app.memory.manager import MemoryManager


async def _resolve_user_key(
    session: AsyncSession, user_id: str, provider: str
) -> str | None:
    row = (
        await session.execute(
            select(ProviderKey).where(
                ProviderKey.user_id == user_id, ProviderKey.provider == provider
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    try:
        return decrypt(row.encrypted_key)
    except ValueError:
        return None


async def build_orchestrator(
    session: AsyncSession,
    user_id: str,
    provider: str | None,
    model: str | None,
) -> tuple[Orchestrator, str, str]:
    provider_name = (provider or settings.default_provider).lower()
    model_name = model or settings.default_model
    user_key = await _resolve_user_key(session, user_id, provider_name)
    llm = get_provider(provider_name, user_key=user_key)
    memory = MemoryManager(session)
    return Orchestrator(llm, model_name, memory), provider_name, model_name
