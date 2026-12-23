"""SSE 이벤트 6종 (API 명세 A3). 프론트 types/events.ts 와 1:1."""
import json
from typing import Literal

from pydantic import BaseModel

from app.schemas.blocks import ApprovalBlock, EventBlock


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
    block: EventBlock


class ApprovalRequest(BaseModel):
    """F6: 사람 승인이 필요한 도구 앞에서 멈춤. 이 뒤에 done(complete)이 오고, 승인/거절은 새 요청으로."""
    block_index: int
    block: ApprovalBlock


class BrowserProgress(BaseModel):
    """F10: 브라우저 에이전트가 한 단계 진행할 때마다. screenshot은 data URL(없으면 생략). 저장하지 않는 일회성 이벤트."""
    id: str  # tool_call id (진행 카드와 묶임)
    step: int
    kind: str
    description: str
    url: str | None = None
    screenshot: str | None = None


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
    ApprovalRequest: "approval_request",
    BrowserProgress: "browser_progress",
    Done: "done",
    ErrorEvent: "error",
}

AgentEvent = ToolStart | ToolResult | TextDelta | BlockEvent | ApprovalRequest | BrowserProgress | Done | ErrorEvent


def to_sse(evt: BaseModel) -> str:
    """event: 이름\\ndata: JSON\\n\\n  ← 프론트 lib/sse.ts 가 읽는 형식"""
    data = json.dumps(evt.model_dump(mode="json", exclude_none=True), ensure_ascii=False)
    return f"event: {EVENT_NAMES[type(evt)]}\ndata: {data}\n\n"
