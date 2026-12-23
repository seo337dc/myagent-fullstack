"""Postgres 프로젝트 저장소 (F2). InMemoryProjectRepository와 같은 메서드."""
import uuid

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import ProjectRow
from app.repositories.clock import utcnow_monotonic
from app.repositories.pg_common import ensure_user_id
from app.schemas.projects import Project


def _uuid(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


def _to_model(r: ProjectRow) -> Project:
    return Project(id=str(r.id), name=r.name, instructions=r.instructions, archived=r.archived_at is not None,
                   conversation_id=str(r.conversation_id), created_at=r.created_at, updated_at=r.updated_at)


class PostgresProjectRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions

    async def add(self, name: str, instructions: str, conversation_id: str) -> Project:
        now = utcnow_monotonic()
        async with self.sessions() as s, s.begin():
            row = ProjectRow(user_id=await ensure_user_id(s), conversation_id=uuid.UUID(conversation_id),
                             name=name, instructions=instructions, created_at=now, updated_at=now)
            s.add(row)
            await s.flush()
            return _to_model(row)

    async def get(self, project_id: str) -> Project | None:
        pid = _uuid(project_id)
        if pid is None:
            return None
        async with self.sessions() as s:
            row = await s.get(ProjectRow, pid)
            return _to_model(row) if row else None

    async def list(self, include_archived: bool) -> list[Project]:
        q = select(ProjectRow)
        if not include_archived:
            q = q.where(ProjectRow.archived_at.is_(None))
        async with self.sessions() as s:
            rows = (await s.scalars(q.order_by(ProjectRow.updated_at.desc()))).all()
            return [_to_model(r) for r in rows]

    async def update(self, project_id: str, *, name=None, instructions=None, archived=None) -> Project | None:
        pid = _uuid(project_id)
        if pid is None:
            return None
        async with self.sessions() as s, s.begin():
            row = await s.get(ProjectRow, pid)
            if not row:
                return None
            if name is not None:
                row.name = name
            if instructions is not None:
                row.instructions = instructions
            if archived is not None:
                row.archived_at = (row.archived_at or utcnow_monotonic()) if archived else None
            row.updated_at = utcnow_monotonic()
            await s.flush()
            return _to_model(row)

    async def touch(self, project_id: str) -> None:
        pid = _uuid(project_id)
        if pid is None:
            return
        async with self.sessions() as s, s.begin():
            await s.execute(update(ProjectRow).where(ProjectRow.id == pid).values(updated_at=utcnow_monotonic()))

    async def delete(self, project_id: str) -> bool:
        pid = _uuid(project_id)
        if pid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(ProjectRow).where(ProjectRow.id == pid))
            return (res.rowcount or 0) > 0
