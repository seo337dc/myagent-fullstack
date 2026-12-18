"""Postgres 스킬 저장소. 관련 스킬 검색은 기억처럼 pgvector 코사인 거리."""
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import SkillRow
from app.repositories.pg_common import ensure_user_id
from app.schemas.skills import Skill


def _to_model(r: SkillRow, score: float | None = None) -> Skill:
    return Skill(id=str(r.id), name=r.name, description=r.description, content=r.content, enabled=r.enabled,
                 score=None if score is None else round(score, 4), created_at=r.created_at, updated_at=r.updated_at)


def _uuid(s: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(s)
    except ValueError:
        return None


class PostgresSkillRepository:
    def __init__(self, sessions: async_sessionmaker):
        self.sessions = sessions
        self._user_id: uuid.UUID | None = None

    async def _uid(self, s) -> uuid.UUID:
        if self._user_id is None:
            self._user_id = await ensure_user_id(s)
        return self._user_id

    async def list_all(self):
        async with self.sessions() as s, s.begin():
            rows = (await s.scalars(select(SkillRow).where(SkillRow.user_id == await self._uid(s))
                                    .order_by(SkillRow.created_at.desc(), SkillRow.id.desc()))).all()
            return [_to_model(r) for r in rows]

    async def get(self, skill_id):
        sid = _uuid(skill_id)
        if sid is None:
            return None
        async with self.sessions() as s:
            r = await s.get(SkillRow, sid)
            return _to_model(r) if r else None

    async def find_by_name(self, name):
        async with self.sessions() as s, s.begin():
            r = await s.scalar(select(SkillRow).where(SkillRow.user_id == await self._uid(s),
                                                      func.lower(SkillRow.name) == name.lower()))
            return _to_model(r) if r else None

    async def add(self, name, description, content, vector):
        async with self.sessions() as s, s.begin():
            row = SkillRow(user_id=await self._uid(s), name=name, description=description,
                           content=content, embedding=vector)
            s.add(row)
            await s.flush()
            await s.refresh(row)
            return _to_model(row)

    async def update(self, skill_id, *, name=None, description=None, content=None, enabled=None, vector=None):
        sid = _uuid(skill_id)
        if sid is None:
            return None
        values = {k: v for k, v in (("name", name), ("description", description), ("content", content),
                                    ("enabled", enabled), ("embedding", vector)) if v is not None}
        values["updated_at"] = datetime.now(UTC)
        async with self.sessions() as s, s.begin():
            res = await s.execute(update(SkillRow).where(SkillRow.id == sid).values(**values).returning(SkillRow))
            r = res.scalar_one_or_none()
            return _to_model(r) if r else None

    async def delete(self, skill_id):
        sid = _uuid(skill_id)
        if sid is None:
            return False
        async with self.sessions() as s, s.begin():
            res = await s.execute(delete(SkillRow).where(SkillRow.id == sid))
            return (res.rowcount or 0) > 0

    async def search(self, vector, k, min_score):
        async with self.sessions() as s, s.begin():
            dist = SkillRow.embedding.cosine_distance(vector)
            q = select(SkillRow, dist).where(SkillRow.user_id == await self._uid(s), SkillRow.enabled.is_(True),
                                             SkillRow.embedding.is_not(None))
            rows = (await s.execute(q.order_by(dist).limit(k))).all()
            return [_to_model(r, 1 - d) for r, d in rows if 1 - d >= min_score]
