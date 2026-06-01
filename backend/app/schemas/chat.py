"""Chat-related request/response schemas."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str
    provider: str | None = None
    model: str | None = None
    use_rag: bool = True
    use_agents: bool = True
    # Optional base64 data URLs for image analysis (multimodal)
    image_urls: list[str] = Field(default_factory=list)


class ReasoningStep(BaseModel):
    agent: str
    thought: str
    action: str | None = None
    observation: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    role: Literal["assistant"] = "assistant"
    content: str
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    provider: str
    model: str


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: str


class ConversationResponse(BaseModel):
    id: str
    title: str
    provider: str
    model: str
    created_at: str
    updated_at: str


class WSEvent(BaseModel):
    """Envelope for WebSocket streaming events."""

    type: Literal["token", "step", "tool", "done", "error"]
    data: Any
