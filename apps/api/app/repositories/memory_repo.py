"""기억 저장소: Protocol(=TS interface) + 메모리 구현. Postgres 구현은 pg_memory_repo.py."""
import uuid
from datetime import UTC, datetime
from typing import Protocol

from app.memory.embedder import cosine
from app.schemas.memories import CATEGORIES, Memory

Cursor = tuple[datetime, str]


class MemoryRepository(Protocol):
    async def list_page(self, category: str | None, before: Cursor | None, limit: int) -> tuple[list[Memory], bool]: ...
    async def counts(self) -> dict[str, int]: ...
    async def search(self, vector: list[float], k: int, min_score: float,
                     category: str | None = None) -> list[Memory]: ...
    async def get(self, memory_id: str) -> Memory | None: ...
    async def add(self, category: str, content: str, vector: list[float], source: str,
                  source_message_id: str | None = None) -> Memory: ...
    async def update(self, memory_id: str, *, content: str | None = None, category: str | None = None,
                     vector: list[float] | None = None, source: str | None = None) -> Memory | None: ...
    async def delete(self, memory_id: str) -> bool: ...


class InMemoryMemoryRepository:
    def __init__(self) -> None:
        self._rows: dict[str, tuple[Memory, list[float]]] = {}

    async def list_page(self, category, before, limit):
        rows = [m for m, _ in self._rows.values() if not category or m.category == category]
        rows.sort(key=lambda m: (m.created_at, m.id), reverse=True)
        if before:
            rows = [m for m in rows if (m.created_at, m.id) < before]
        return rows[:limit], len(rows) > limit

    async def counts(self):
        c = dict.fromkeys(CATEGORIES, 0)
        for m, _ in self._rows.values():
            c[m.category] += 1
        return c

    async def search(self, vector, k, min_score, category=None):
        scored = []
        for m, v in self._rows.values():
            if category and m.category != category:
                continue
            s = cosine(vector, v)
            if s >= min_score:
                scored.append(m.model_copy(update={"score": round(s, 4)}))
        scored.sort(key=lambda m: m.score or 0, reverse=True)
        return scored[:k]

    async def get(self, memory_id):
        row = self._rows.get(memory_id)
        return row[0] if row else None

    async def add(self, category, content, vector, source, source_message_id=None):
        now = datetime.now(UTC)
        m = Memory(id=str(uuid.uuid4()), category=category, content=content, source=source,
                   created_at=now, updated_at=now)
        self._rows[m.id] = (m, vector)
        return m

    async def update(self, memory_id, *, content=None, category=None, vector=None, source=None):
        row = self._rows.get(memory_id)
        if not row:
            return None
        m, v = row
        changes = {k: val for k, val in (("content", content), ("category", category), ("source", source)) if val}
        m = m.model_copy(update={**changes, "updated_at": datetime.now(UTC)})
        self._rows[memory_id] = (m, vector or v)
        return m

    async def delete(self, memory_id):
        return self._rows.pop(memory_id, None) is not None
