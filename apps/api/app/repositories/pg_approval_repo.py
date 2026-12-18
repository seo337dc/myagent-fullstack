"""Postgres 승인 저장소 (F6)."""
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import ApprovalRow
from app.schemas.approvals import Approval, ApprovalStatus


def _uuid(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


def _to_model(r: ApprovalRow) -> Approval:
    return Approval(id=str(r.id), conversation_id=str(r.conversation_id), message_id=str(r.message_id),
                    tool_call_id=r.tool_call_id, tool=r.tool, input=r.input, summary=r.summary, status=r.status,
                    context=r.context, created_at=r.created_at, decided_at=r.decided_at)


class PostgresApprovalRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions

    async def add(self, *, conversation_id: str, message_id: str, tool_call_id: str, tool: str,
                  input: dict[str, Any], summary: str, context: list[dict[str, Any]]) -> Approval:
        async with self.sessions() as s, s.begin():
            row = ApprovalRow(conversation_id=uuid.UUID(conversation_id), message_id=uuid.UUID(message_id),
                              tool_call_id=tool_call_id, tool=tool, input=input, summary=summary, context=context,
                              status="pending", created_at=datetime.now(UTC))
            s.add(row)
            await s.flush()
            return _to_model(row)

    async def get(self, approval_id: str) -> Approval | None:
        aid = _uuid(approval_id)
        if aid is None:
            return None
        async with self.sessions() as s:
            row = await s.get(ApprovalRow, aid)
            return _to_model(row) if row else None

    async def list(self, status: ApprovalStatus | None) -> list[Approval]:
        q = select(ApprovalRow)
        if status:
            q = q.where(ApprovalRow.status == status)
        async with self.sessions() as s:
            return [_to_model(r) for r in (await s.scalars(q.order_by(ApprovalRow.created_at.desc()))).all()]

    async def decide(self, approval_id: str, status: ApprovalStatus) -> Approval | None:
        aid = _uuid(approval_id)
        if aid is None:
            return None
        async with self.sessions() as s, s.begin():
            res = await s.execute(update(ApprovalRow).where(ApprovalRow.id == aid, ApprovalRow.status == "pending")
                                  .values(status=status, decided_at=datetime.now(UTC)))
            if not res.rowcount:
                return None
            return _to_model(await s.get(ApprovalRow, aid, populate_existing=True))
