"""A2·A3·A4 요청/응답 모델. 프론트 types/api.ts 와 1:1."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.blocks import StoredBlock

MessageStatus = Literal["streaming", "complete", "stopped", "error"]


class ToolCallSummary(BaseModel):
    id: str
    name: str
    status: Literal["running", "success", "error"]
    summary: str
    duration_ms: int | None = None


class Message(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    blocks: list[StoredBlock] = []
    status: MessageStatus
    tool_calls: list[ToolCallSummary] = []
    created_at: datetime


class MessagesPage(BaseModel):
    conversation_id: str
    messages: list[Message]  # 오래된 → 최신
    next_cursor: str | None


class StreamRequest(BaseModel):
    text: str
    client_id: str | None = None
    project_id: str | None = None  # F2: 없으면 메인 대화


class StopRequest(BaseModel):
    message_id: str = Field(min_length=1)


class StopResponse(BaseModel):
    message_id: str
    status: MessageStatus


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    db: Literal["ok", "error", "skipped"]
    version: str
