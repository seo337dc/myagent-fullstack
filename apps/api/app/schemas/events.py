"""SSE 이벤트 6종 (API 명세 A3). 프론트 types/events.ts 와 1:1."""
import json
from typing import Literal

from pydantic import BaseModel

from app.schemas.blocks import Block


class ToolStart(BaseModel):
    id: str
    name: str
    input_summary: str


class ToolResult(BaseModel):
    id: str
    status: Literal["success", "error"]
    summary: str


class TextDelta(BaseModel):
    block_index: int
    text: str


class BlockEvent(BaseModel):
    block_index: int
    block: Block


class Done(BaseModel):
    message_id: str
    status: Literal["complete", "stopped", "partial"]


class ErrorEvent(BaseModel):
    code: str
    message: str
    retryable: bool


EVENT_NAMES: dict[type[BaseModel], str] = {
    ToolStart: "tool_start",
    ToolResult: "tool_result",
    TextDelta: "text_delta",
    BlockEvent: "block",
    Done: "done",
    ErrorEvent: "error",
}

AgentEvent = ToolStart | ToolResult | TextDelta | BlockEvent | Done | ErrorEvent


def to_sse(evt: BaseModel) -> str:
    """event: 이름\\ndata: JSON\\n\\n  ← 프론트 lib/sse.ts 가 읽는 형식"""
    data = json.dumps(evt.model_dump(mode="json", exclude_none=True), ensure_ascii=False)
    return f"event: {EVENT_NAMES[type(evt)]}\ndata: {data}\n\n"
