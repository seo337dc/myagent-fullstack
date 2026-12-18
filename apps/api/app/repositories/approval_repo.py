"""승인 저장소 (F6). interface + InMemory."""
import uuid
from datetime import UTC, datetime
from typing import Any, Protocol

from app.schemas.approvals import Approval, ApprovalStatus


class ApprovalRepository(Protocol):
    async def add(self, *, conversation_id: str, message_id: str, tool_call_id: str, tool: str,
                  input: dict[str, Any], summary: str, context: list[dict[str, Any]]) -> Approval: ...
    async def get(self, approval_id: str) -> Approval | None: ...
    async def list(self, status: ApprovalStatus | None) -> list[Approval]: ...
    async def decide(self, approval_id: str, status: ApprovalStatus) -> Approval | None:
        """pending일 때만 바꾼다 (이미 결정됐으면 None → 이중 승인 방지)."""
        ...


class InMemoryApprovalRepository:
    def __init__(self):
        self._items: dict[str, Approval] = {}

    async def add(self, *, conversation_id, message_id, tool_call_id, tool, input, summary, context) -> Approval:
        a = Approval(id=str(uuid.uuid4()), conversation_id=conversation_id, message_id=message_id,
                     tool_call_id=tool_call_id, tool=tool, input=input, summary=summary, context=context,
                     created_at=datetime.now(UTC))
        self._items[a.id] = a
        return a.model_copy()

    async def get(self, approval_id: str) -> Approval | None:
        a = self._items.get(approval_id)
        return a.model_copy() if a else None

    async def list(self, status: ApprovalStatus | None) -> list[Approval]:
        rows = [a for a in self._items.values() if status is None or a.status == status]
        return [a.model_copy() for a in sorted(rows, key=lambda a: a.created_at, reverse=True)]

    async def decide(self, approval_id: str, status: ApprovalStatus) -> Approval | None:
        a = self._items.get(approval_id)
        if not a or a.status != "pending":
            return None
        a.status, a.decided_at = status, datetime.now(UTC)
        return a.model_copy()
