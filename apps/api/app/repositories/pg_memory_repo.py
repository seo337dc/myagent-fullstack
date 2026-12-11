"""Postgres 기억 저장소. 의미 검색은 pgvector의 코사인 거리(<=>) + HNSW 인덱스."""
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import MemoryRow
from app.repositories.pg_common import ensure_user_id
from app.schemas.memories import CATEGORIES, Memory


def _to_model(r: MemoryRow, score: float | None = None) -> Memory:
    return Memory(id=str(r.id), category=r.category, content=r.content, source=r.source,
                  score=None if score is None else round(score, 4),
                  created_at=r.created_at, updated_at=r.updated_at)


def _uuid(s: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(s)
    except ValueError:
        return None


class PostgresMemoryRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions
        self._user_id: uuid.UUID | None = None

    async def _uid(self, s) -> uuid.UUID:
        if self._user_id is None:
            self._user_id = await ensure_user_id(s)
        return self._user_id

    async def list_page(self, category, before, limit):
        async with self.sessions() as s, s.begin():
            q = select(MemoryRow).where(MemoryRow.user_id == await self._uid(s))
            if category:
                q = q.where(MemoryRow.category == category)
            if before:
                bid = _uuid(before[1])
                if bid is None:
                    return [], False
                q = q.where(tuple_(MemoryRow.created_at, MemoryRow.id) < tuple_(before[0], bid))
            rows = (await s.scalars(q.order_by(MemoryRow.created_at.desc(), MemoryRow.id.desc())
                                    .limit(limit + 1))).all()
            return [_to_model(r) for r in rows[:limit]], len(rows) > limit

    async def counts(self):
        async with self.sessions() as s, s.begin():
            res = await s.execute(select(MemoryRow.category, func.count())
                                  .where(MemoryRow.user_id == await self._uid(s)).group_by(MemoryRow.category))
            c = dict.fromkeys(CATEGORIES, 0)
            c.update({cat: n for cat, n in res.all()})
            return c

    async def search(self, vector, k, min_score, category=None):
        async with self.sessions() as s, s.begin():
            dist = MemoryRow.embedding.cosine_distance(vector)
            q = select(MemoryRow, dist).where(MemoryRow.user_id == await self._uid(s),
                                              MemoryRow.embedding.is_not(None))
            if category:
                q = q.where(MemoryRow.category == category)
            rows = (await s.execute(q.order_by(dist).limit(k))).all()
            return [_to_model(r, 1 - d) for r, d in rows if 1 - d >= min_score]

    async def get(self, memory_id):
        mid = _uuid(memory_id)
        if mid is None:
            return None
        async with self.sessions() as s:
            r = await s.get(MemoryRow, mid)
            return _to_model(r) if r else None

    async def add(self, category, content, vector, source, source_message_id=None):
        async with self.sessions() as s, s.begin():
            row = MemoryRow(user_id=await self._uid(s), category=category, content=content, embedding=vector,
                            source=source, source_message_id=_uuid(source_message_id) if source_message_id else None)
            s.add(row)
            await s.flush()
            await s.refresh(row)
            return _to_model(row)

    async def update(self, memory_id, *, content=None, category=None, vector=None, source=None):
        mid = _uuid(memory_id)
        if mid is None:
            return None
        values = {k: v for k, v in (("content", content), ("category", category),
                                    ("embedding", vector), ("source", source)) if v is not None}
        values["updated_at"] = datetime.now(UTC)
        async with self.sessions() as s, s.begin():
            res = await s.execute(update(MemoryRow).where(MemoryRow.id == mid).values(**values)
                                  .returning(MemoryRow))
            r = res.scalar_one_or_none()
            return _to_model(r) if r else None

    async def delete(self, memory_id):
        mid = _uuid(memory_id)
        if mid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(MemoryRow).where(MemoryRow.id == mid))
            return (res.rowcount or 0) > 0
