"""프로젝트 저장소 (F2). MessageRepository처럼 interface(Protocol) + InMemory 구현."""
import uuid
from typing import Protocol

from app.repositories.clock import utcnow_monotonic
from app.schemas.projects import Project


class ProjectRepository(Protocol):
    async def add(self, name: str, instructions: str, conversation_id: str) -> Project: ...
    async def get(self, project_id: str) -> Project | None: ...
    async def list(self, include_archived: bool) -> list[Project]: ...
    async def update(self, project_id: str, *, name: str | None = None, instructions: str | None = None,
                     archived: bool | None = None) -> Project | None: ...
    async def touch(self, project_id: str) -> None:
        """새 메시지가 오면 updated_at 갱신 (사이드바 최신순 정렬)."""
        ...

    async def delete(self, project_id: str) -> bool: ...


class InMemoryProjectRepository:
    def __init__(self):
        self._items: dict[str, Project] = {}

    async def add(self, name: str, instructions: str, conversation_id: str) -> Project:
        now = utcnow_monotonic()
        p = Project(id=str(uuid.uuid4()), name=name, instructions=instructions, archived=False,
                    conversation_id=conversation_id, created_at=now, updated_at=now)
        self._items[p.id] = p
        return p.model_copy()

    async def get(self, project_id: str) -> Project | None:
        p = self._items.get(project_id)
        return p.model_copy() if p else None

    async def list(self, include_archived: bool) -> list[Project]:
        rows = [p for p in self._items.values() if include_archived or not p.archived]
        return [p.model_copy() for p in sorted(rows, key=lambda p: p.updated_at, reverse=True)]

    async def update(self, project_id: str, *, name=None, instructions=None, archived=None) -> Project | None:
        p = self._items.get(project_id)
        if not p:
            return None
        if name is not None:
            p.name = name
        if instructions is not None:
            p.instructions = instructions
        if archived is not None:
            p.archived = archived
        p.updated_at = utcnow_monotonic()
        return p.model_copy()

    async def touch(self, project_id: str) -> None:
        if p := self._items.get(project_id):
            p.updated_at = utcnow_monotonic()

    async def delete(self, project_id: str) -> bool:
        return self._items.pop(project_id, None) is not None
