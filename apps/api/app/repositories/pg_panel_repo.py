"""Postgres 패널 저장소 (Alembic 0007). blocks는 JSONB."""
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import PanelRow
from app.repositories.pg_common import ensure_user_id
from app.schemas.blocks import BlockList
from app.schemas.panels import Panel


def _to_model(r: PanelRow) -> Panel:
    return Panel(id=str(r.id), title=r.title, prompt=r.prompt, refresh_minutes=r.refresh_minutes,
                 blocks=BlockList.validate_python(r.blocks or []), status=r.status, error=r.error,
                 last_refreshed_at=r.last_refreshed_at, next_refresh_at=r.next_refresh_at,
                 created_at=r.created_at, updated_at=r.updated_at)


def _uuid(s: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(s)
    except ValueError:
        return None


def _fill(row: PanelRow, p: Panel) -> None:
    row.title, row.prompt, row.refresh_minutes = p.title, p.prompt, p.refresh_minutes
    row.blocks = [b.model_dump(mode="json") for b in p.blocks]
    row.status, row.error = p.status, p.error
    row.last_refreshed_at, row.next_refresh_at, row.updated_at = p.last_refreshed_at, p.next_refresh_at, p.updated_at


class PostgresPanelRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions
        self._user_id: uuid.UUID | None = None

    async def _uid(self, s) -> uuid.UUID:
        if self._user_id is None:
            self._user_id = await ensure_user_id(s)
        return self._user_id

    async def list_all(self):
        async with self.sessions() as s, s.begin():
            rows = (await s.scalars(select(PanelRow).where(PanelRow.user_id == await self._uid(s))
                                    .order_by(PanelRow.created_at, PanelRow.id))).all()
            return [_to_model(r) for r in rows]

    async def get(self, panel_id):
        pid = _uuid(panel_id)
        if pid is None:
            return None
        async with self.sessions() as s:
            r = await s.get(PanelRow, pid)
            return _to_model(r) if r else None

    async def add(self, p):
        async with self.sessions() as s, s.begin():
            row = PanelRow(id=uuid.UUID(p.id), user_id=await self._uid(s), created_at=p.created_at)
            _fill(row, p)
            s.add(row)
            await s.flush()
            await s.refresh(row)
            return _to_model(row)

    async def save(self, p):
        pid = _uuid(p.id)
        if pid is None:
            return None
        async with self.sessions() as s, s.begin():
            row = await s.get(PanelRow, pid)
            if row is None:
                return None
            _fill(row, p)
            await s.flush()
            return _to_model(row)

    async def delete(self, panel_id):
        pid = _uuid(panel_id)
        if pid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(PanelRow).where(PanelRow.id == pid))
            return (res.rowcount or 0) > 0

    async def due(self, now):
        async with self.sessions() as s:
            rows = (await s.scalars(select(PanelRow).where(PanelRow.next_refresh_at.is_not(None),
                                                           PanelRow.next_refresh_at <= now)
                                    .order_by(PanelRow.next_refresh_at))).all()
            return [_to_model(r) for r in rows]
