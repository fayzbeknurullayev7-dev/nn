"""Chat + conversation REST routes."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Conversation, Message, User
from app.db.session import get_session
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    MessageResponse,
)
from app.services.chat_service import build_orchestrator

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ChatResponse:
    orchestrator, provider, model = await build_orchestrator(
        session, current.id, body.provider, body.model
    )
    memory = orchestrator.memory

    conv = await memory.get_or_create_conversation(
        current.id, body.conversation_id, provider, model
    )
    await memory.append_message(conv.id, "user", body.message)
    await session.commit()

    answer, reasoning, tool_calls = await orchestrator.handle(
        user_id=current.id,
        conversation_id=conv.id,
        user_message=body.message,
        use_rag=body.use_rag,
        use_agents=body.use_agents,
        image_urls=body.image_urls,
    )

    meta = json.dumps(
        {"reasoning": [r.model_dump() for r in reasoning], "tool_calls": tool_calls}
    )
    assistant_msg = await memory.append_message(conv.id, "assistant", answer, meta)
    # Title the conversation from the first user message
    if conv.title == "New chat":
        conv.title = body.message[:60]
    await session.commit()

    return ChatResponse(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        content=answer,
        reasoning=reasoning,
        tool_calls=tool_calls,
        provider=provider,
        model=model,
    )


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[ConversationResponse]:
    rows = (
        await session.execute(
            select(Conversation)
            .where(Conversation.user_id == current.id)
            .order_by(Conversation.updated_at.desc())
        )
    ).scalars().all()
    return [
        ConversationResponse(
            id=c.id,
            title=c.title,
            provider=c.provider,
            model=c.model,
            created_at=c.created_at.isoformat(),
            updated_at=c.updated_at.isoformat(),
        )
        for c in rows
    ]


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def list_messages(
    conversation_id: str,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[MessageResponse]:
    conv = await session.get(Conversation, conversation_id)
    if conv is None or conv.user_id != current.id:
        raise HTTPException(404, "Conversation not found")
    rows = (
        await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
    ).scalars().all()
    return [
        MessageResponse(
            id=m.id, role=m.role, content=m.content, created_at=m.created_at.isoformat()
        )
        for m in rows
    ]


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    conv = await session.get(Conversation, conversation_id)
    if conv is None or conv.user_id != current.id:
        raise HTTPException(404, "Conversation not found")
    await session.delete(conv)
    await session.commit()
