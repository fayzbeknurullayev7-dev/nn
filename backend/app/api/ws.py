"""WebSocket endpoint for real-time chat with streamed reasoning + tokens.

Client protocol (JSON):
  connect:   ws://host/ws/chat?token=<ACCESS_JWT>
  send:      {"message": "...", "conversation_id": "...", "provider": "...",
              "model": "...", "use_rag": true, "use_agents": true}
  receive:   {"type": "step",  "data": {agent, thought, action, observation}}
             {"type": "token", "data": "partial text"}
             {"type": "done",  "data": {conversation_id, message_id, content}}
             {"type": "error", "data": "message"}
"""
from __future__ import annotations

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import user_from_token
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.services.chat_service import build_orchestrator

router = APIRouter()
logger = get_logger(__name__)


@router.websocket("/ws/chat")
async def ws_chat(websocket: WebSocket) -> None:
    await websocket.accept()
    token = websocket.query_params.get("token", "")

    session: AsyncSession = SessionLocal()
    try:
        user = await user_from_token(token, session)
        if user is None:
            await websocket.send_json({"type": "error", "data": "unauthorized"})
            await websocket.close(code=4401)
            return

        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "data": "invalid json"})
                continue

            message = payload.get("message", "").strip()
            if not message:
                await websocket.send_json({"type": "error", "data": "empty message"})
                continue

            orchestrator, provider, model = await build_orchestrator(
                session, user.id, payload.get("provider"), payload.get("model")
            )
            memory = orchestrator.memory
            conv = await memory.get_or_create_conversation(
                user.id, payload.get("conversation_id"), provider, model
            )
            await memory.append_message(conv.id, "user", message)
            await session.commit()

            answer, reasoning, tool_calls = await orchestrator.handle(
                user_id=user.id,
                conversation_id=conv.id,
                user_message=message,
                use_rag=payload.get("use_rag", True),
                use_agents=payload.get("use_agents", True),
                image_urls=payload.get("image_urls", []),
            )

            # Stream reasoning steps as they would have happened.
            for step in reasoning:
                await websocket.send_json({"type": "step", "data": step.model_dump()})

            # Stream the final answer in word chunks for a live typing effect.
            buffer: list[str] = []
            for word in answer.split(" "):
                buffer.append(word)
                await websocket.send_json({"type": "token", "data": word + " "})

            meta = json.dumps(
                {
                    "reasoning": [r.model_dump() for r in reasoning],
                    "tool_calls": tool_calls,
                }
            )
            assistant_msg = await memory.append_message(
                conv.id, "assistant", answer, meta
            )
            if conv.title == "New chat":
                conv.title = message[:60]
            await session.commit()

            await websocket.send_json(
                {
                    "type": "done",
                    "data": {
                        "conversation_id": conv.id,
                        "message_id": assistant_msg.id,
                        "content": answer,
                        "provider": provider,
                        "model": model,
                    },
                }
            )
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("WebSocket error")
        try:
            await websocket.send_json({"type": "error", "data": str(exc)})
        except Exception:
            pass
    finally:
        await session.close()
