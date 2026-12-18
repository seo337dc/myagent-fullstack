"""스킬 저장소: Protocol + 메모리 구현. Postgres 구현은 pg_skill_repo.py."""
import uuid
from datetime import UTC, datetime
from typing import Protocol

from app.memory.embedder import cosine
from app.schemas.skills import Skill


class SkillRepository(Protocol):
    async def list_all(self) -> list[Skill]: ...
    async def get(self, skill_id: str) -> Skill | None: ...
    async def add(self, name: str, description: str, content: str, vector: list[float]) -> Skill: ...
    async def update(self, skill_id: str, *, name: str | None = None, description: str | None = None,
                     content: str | None = None, enabled: bool | None = None,
                     vector: list[float] | None = None) -> Skill | None: ...
    async def delete(self, skill_id: str) -> bool: ...
    async def search(self, vector: list[float], k: int, min_score: float) -> list[Skill]: ...
    async def find_by_name(self, name: str) -> Skill | None: ...


class InMemorySkillRepository:
    def __init__(self) -> None:
        self._rows: dict[str, tuple[Skill, list[float]]] = {}

    async def list_all(self):
        return sorted((s for s, _ in self._rows.values()), key=lambda s: (s.created_at, s.id), reverse=True)

    async def get(self, skill_id):
        row = self._rows.get(skill_id)
        return row[0] if row else None

    async def find_by_name(self, name):
        return next((s for s, _ in self._rows.values() if s.name.lower() == name.lower()), None)

    async def add(self, name, description, content, vector):
        now = datetime.now(UTC)
        s = Skill(id=str(uuid.uuid4()), name=name, description=description, content=content,
                  created_at=now, updated_at=now)
        self._rows[s.id] = (s, vector)
        return s

    async def update(self, skill_id, *, name=None, description=None, content=None, enabled=None, vector=None):
        row = self._rows.get(skill_id)
        if not row:
            return None
        s, v = row
        changes = {k: val for k, val in (("name", name), ("description", description),
                                         ("content", content), ("enabled", enabled)) if val is not None}
        s = s.model_copy(update={**changes, "updated_at": datetime.now(UTC)})
        self._rows[skill_id] = (s, vector or v)
        return s

    async def delete(self, skill_id):
        return self._rows.pop(skill_id, None) is not None

    async def search(self, vector, k, min_score):
        scored = []
        for s, v in self._rows.values():
            sc = cosine(vector, v)
            if s.enabled and sc >= min_score:
                scored.append(s.model_copy(update={"score": round(sc, 4)}))
        scored.sort(key=lambda s: s.score or 0, reverse=True)
        return scored[:k]
