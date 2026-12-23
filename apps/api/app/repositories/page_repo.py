"""F12 페이지 저장소: Protocol + 메모리 구현. Postgres 구현은 pg_page_repo.py."""
import uuid
from datetime import UTC, datetime
from typing import Protocol

from app.schemas.pages import Page


class PageRepository(Protocol):
    async def list_all(self) -> list[Page]: ...
    async def get(self, page_id: str) -> Page | None: ...
    async def add(self, title: str, html: str) -> Page: ...
    async def set_public(self, page_id: str, is_public: bool) -> Page | None: ...
    async def delete(self, page_id: str) -> bool: ...


class InMemoryPageRepository:
    def __init__(self) -> None:
        self._rows: dict[str, Page] = {}

    async def list_all(self):
        return sorted(self._rows.values(), key=lambda p: (p.created_at, p.id), reverse=True)

    async def get(self, page_id):
        return self._rows.get(page_id)

    async def add(self, title, html):
        now = datetime.now(UTC)
        pid = str(uuid.uuid4())
        p = Page(id=pid, title=title, html=html, url=f"/p/{pid}", created_at=now, updated_at=now)
        self._rows[pid] = p
        return p

    async def set_public(self, page_id, is_public):
        p = self._rows.get(page_id)
        if not p:
            return None
        p = p.model_copy(update={"is_public": is_public, "updated_at": datetime.now(UTC)})
        self._rows[page_id] = p
        return p

    async def delete(self, page_id):
        return self._rows.pop(page_id, None) is not None
