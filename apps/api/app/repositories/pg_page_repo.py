"""Postgres 페이지 저장소 (Alembic 0006)."""
import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import PageRow
from app.repositories.pg_common import ensure_user_id
from app.schemas.pages import Page


def _to_model(r: PageRow) -> Page:
    return Page(id=str(r.id), title=r.title, html=r.html, url=f"/p/{r.id}", is_public=r.is_public,
                                created_at=r.created_at, updated_at=r.updated_at)


def _uuid(s: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(s)
    except ValueError:
        return None


class PostgresPageRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions
        self._user_id: uuid.UUID | None = None

    async def _uid(self, s) -> uuid.UUID:
        if self._user_id is None:
            self._user_id = await ensure_user_id(s)
        return self._user_id

    async def list_all(self):
        async with self.sessions() as s, s.begin():
            rows = (await s.scalars(select(PageRow).where(PageRow.user_id == await self._uid(s))
                                    .order_by(PageRow.created_at.desc(), PageRow.id.desc()))).all()
            return [_to_model(r) for r in rows]

    async def get(self, page_id):
        pid = _uuid(page_id)
        if pid is None:
            return None
        async with self.sessions() as s:
            r = await s.get(PageRow, pid)
            return _to_model(r) if r else None

    async def add(self, title, html):
        async with self.sessions() as s, s.begin():
            row = PageRow(user_id=await self._uid(s), title=title, html=html)
            s.add(row)
            await s.flush()
            await s.refresh(row)
            return _to_model(row)

    async def set_public(self, page_id, is_public):
        pid = _uuid(page_id)
        if pid is None:
            return None
        async with self.sessions() as s, s.begin():
            r = await s.get(PageRow, pid)
            if not r:
                return None
            r.is_public = is_public
            r.updated_at = func.now()
            await s.flush()
            await s.refresh(r)
            return _to_model(r)

    async def delete(self, page_id):
        pid = _uuid(page_id)
        if pid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(PageRow).where(PageRow.id == pid))
            return (res.rowcount or 0) > 0
