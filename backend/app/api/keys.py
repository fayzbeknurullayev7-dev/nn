"""Per-user provider API key management (stored encrypted)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.encryption import encrypt
from app.db.models import ProviderKey, User
from app.db.session import get_session
from app.llm.factory import available_providers

router = APIRouter(prefix="/keys", tags=["keys"])


class SetKeyRequest(BaseModel):
    provider: str
    api_key: str


@router.get("/providers")
async def providers() -> dict:
    return {"providers": available_providers()}


@router.put("")
async def set_key(
    body: SetKeyRequest,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    existing = (
        await session.execute(
            select(ProviderKey).where(
                ProviderKey.user_id == current.id,
                ProviderKey.provider == body.provider.lower(),
            )
        )
    ).scalar_one_or_none()
    encrypted = encrypt(body.api_key)
    if existing:
        existing.encrypted_key = encrypted
    else:
        session.add(
            ProviderKey(
                user_id=current.id,
                provider=body.provider.lower(),
                encrypted_key=encrypted,
            )
        )
    await session.commit()
    return {"status": "ok", "provider": body.provider.lower()}


@router.get("")
async def list_keys(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    rows = (
        await session.execute(
            select(ProviderKey).where(ProviderKey.user_id == current.id)
        )
    ).scalars().all()
    # Never return the secret itself — only which providers are configured.
    return [{"provider": r.provider, "configured": True} for r in rows]
