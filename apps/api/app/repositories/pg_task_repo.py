"""Postgres 예약 작업 저장소 (F8). InMemoryTaskRepository와 같은 메서드."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import ScheduledTaskRow, TaskRunRow
from app.repositories.pg_common import ensure_user_id
from app.schemas.tasks import RunStatus, ScheduledTask, TaskRun

_FIELDS = ("name", "prompt", "schedule_type", "run_at", "interval_minutes", "daily_time", "status",
           "next_run_at", "last_run_at")


def _uuid(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


def _to_task(r: ScheduledTaskRow) -> ScheduledTask:
    return ScheduledTask(id=str(r.id), conversation_id=str(r.conversation_id),
                         project_id=str(r.project_id) if r.project_id else None, created_at=r.created_at,
                         updated_at=r.updated_at, **{f: getattr(r, f) for f in _FIELDS})


def _to_run(r: TaskRunRow) -> TaskRun:
    return TaskRun(id=str(r.id), task_id=str(r.task_id), status=r.status, started_at=r.started_at,
                   finished_at=r.finished_at, message_id=str(r.message_id) if r.message_id else None, summary=r.summary)


class PostgresTaskRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions

    async def add(self, task: ScheduledTask) -> ScheduledTask:
        async with self.sessions() as s, s.begin():
            row = ScheduledTaskRow(
                id=uuid.UUID(task.id), user_id=await ensure_user_id(s), conversation_id=uuid.UUID(task.conversation_id),
                project_id=uuid.UUID(task.project_id) if task.project_id else None,
                created_at=task.created_at, updated_at=task.updated_at, **{f: getattr(task, f) for f in _FIELDS})
            s.add(row)
            await s.flush()
            return _to_task(row)

    async def get(self, task_id: str) -> ScheduledTask | None:
        tid = _uuid(task_id)
        if tid is None:
            return None
        async with self.sessions() as s:
            row = await s.get(ScheduledTaskRow, tid)
            return _to_task(row) if row else None

    async def list(self) -> list[ScheduledTask]:
        async with self.sessions() as s:
            rows = (await s.scalars(select(ScheduledTaskRow).order_by(ScheduledTaskRow.created_at.desc()))).all()
            return [_to_task(r) for r in rows]

    async def save(self, task: ScheduledTask) -> ScheduledTask | None:
        tid = _uuid(task.id)
        if tid is None:
            return None
        async with self.sessions() as s, s.begin():
            row = await s.get(ScheduledTaskRow, tid)
            if not row:
                return None
            for f in _FIELDS:
                setattr(row, f, getattr(task, f))
            row.updated_at = datetime.now(UTC)
            await s.flush()
            return _to_task(row)

    async def delete(self, task_id: str) -> bool:
        tid = _uuid(task_id)
        if tid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(ScheduledTaskRow).where(ScheduledTaskRow.id == tid))
            return (res.rowcount or 0) > 0

    async def delete_by_project(self, project_id: str) -> None:
        pid = _uuid(project_id)
        if pid is None:
            return
        async with self.sessions() as s, s.begin():
            await s.execute(delete(ScheduledTaskRow).where(ScheduledTaskRow.project_id == pid))

    async def due(self, now: datetime) -> list[ScheduledTask]:
        q = (select(ScheduledTaskRow).where(ScheduledTaskRow.status == "active", ScheduledTaskRow.next_run_at <= now)
             .order_by(ScheduledTaskRow.next_run_at))
        async with self.sessions() as s:
            return [_to_task(r) for r in (await s.scalars(q)).all()]

    async def add_run(self, task_id: str, status: RunStatus, started_at: datetime, finished_at: datetime,
                      message_id: str | None, summary: str) -> TaskRun:
        async with self.sessions() as s, s.begin():
            row = TaskRunRow(task_id=uuid.UUID(task_id), status=status, started_at=started_at, finished_at=finished_at,
                             message_id=uuid.UUID(message_id) if message_id else None, summary=summary)
            s.add(row)
            await s.flush()
            return _to_run(row)

    async def list_runs(self, task_id: str, limit: int) -> list[TaskRun]:
        tid = _uuid(task_id)
        if tid is None:
            return []
        q = select(TaskRunRow).where(TaskRunRow.task_id == tid).order_by(TaskRunRow.started_at.desc()).limit(limit)
        async with self.sessions() as s:
            return [_to_run(r) for r in (await s.scalars(q)).all()]
