"""F11 패널 저장소: Protocol + 메모리 구현. Postgres 구현은 pg_panel_repo.py."""
from datetime import datetime
from typing import Protocol

from app.schemas.panels import Panel


class PanelRepository(Protocol):
    async def list_all(self) -> list[Panel]: ...
    async def get(self, panel_id: str) -> Panel | None: ...
    async def add(self, p: Panel) -> Panel: ...
    async def save(self, p: Panel) -> Panel | None: ...
    async def delete(self, panel_id: str) -> bool: ...
    async def due(self, now: datetime) -> list[Panel]: ...


class InMemoryPanelRepository:
    def __init__(self) -> None:
        self._rows: dict[str, Panel] = {}

    async def list_all(self):
        return sorted(self._rows.values(), key=lambda p: (p.created_at, p.id))

    async def get(self, panel_id):
        p = self._rows.get(panel_id)
        return p.model_copy(deep=True) if p else None

    async def add(self, p):
        self._rows[p.id] = p.model_copy(deep=True)
        return p

    async def save(self, p):
        if p.id not in self._rows:
            return None
        self._rows[p.id] = p.model_copy(deep=True)
        return p

    async def delete(self, panel_id):
        return self._rows.pop(panel_id, None) is not None

    async def due(self, now):
        return [p.model_copy(deep=True) for p in await self.list_all()
                if p.next_refresh_at is not None and p.next_refresh_at <= now]
