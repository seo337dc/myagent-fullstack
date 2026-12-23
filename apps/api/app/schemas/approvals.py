"""F6 승인 (S2-3). 프론트 types/api.ts 와 1:1."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.llm.base import ChatMessage, ToolCall

ApprovalStatus = Literal["pending", "approved", "rejected", "expired"]


class Approval(BaseModel):
    id: str
    conversation_id: str
    message_id: str  # 승인 카드가 들어 있는 답변
    tool_call_id: str
    tool: str
    input: dict[str, Any]
    summary: str
    status: ApprovalStatus = "pending"
    context: list[dict[str, Any]] = []  # 멈춘 시점의 LLM 대화 (재개용, API 응답엔 안 나감)
    created_at: datetime
    decided_at: datetime | None = None


class ApprovalPublic(BaseModel):
    id: str
    message_id: str
    tool: str
    summary: str
    input: dict[str, Any]
    status: ApprovalStatus
    created_at: datetime
    decided_at: datetime | None = None


class ApprovalList(BaseModel):
    items: list[ApprovalPublic]


class ApprovalDecision(BaseModel):
    decision: Literal["approve", "reject"]


def public(a: Approval) -> ApprovalPublic:
    return ApprovalPublic(**a.model_dump(exclude={"context", "conversation_id", "tool_call_id"}))


def dump_context(messages: list[ChatMessage]) -> list[dict[str, Any]]:
    out = []
    for m in messages:
        d = dict(m)
        if "tool_calls" in d:
            d["tool_calls"] = [{"id": c.id, "name": c.name, "input": c.input,
                                **({"extra": c.extra} if c.extra else {})} for c in d["tool_calls"]]
        out.append(d)
    return out


def load_context(raw: list[dict[str, Any]]) -> list[ChatMessage]:
    out: list[ChatMessage] = []
    for d in raw:
        d = dict(d)
        if "tool_calls" in d:
            d["tool_calls"] = [ToolCall(**c) for c in d["tool_calls"]]
        out.append(d)  # type: ignore[arg-type]
    return out
