"""예약 작업 저장소 (F8). interface(Protocol) + InMemory 구현."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Protocol

from app.schemas.tasks import RunStatus, ScheduledTask, TaskRun


class TaskRepository(Protocol):
    async def add(self, task: ScheduledTask) -> ScheduledTask: ...
    async def get(self, task_id: str) -> ScheduledTask | None: ...
    async def list(self) -> list[ScheduledTask]: ...
    async def save(self, task: ScheduledTask) -> ScheduledTask | None: ...
    async def delete(self, task_id: str) -> bool: ...
    async def delete_by_project(self, project_id: str) -> None: ...
    async def due(self, now: datetime) -> list[ScheduledTask]:
        """status=active 이고 next_run_at <= now 인 작업 (오래된 순)."""
        ...

    async def add_run(self, task_id: str, status: RunStatus, started_at: datetime, finished_at: datetime,
                      message_id: str | None, summary: str) -> TaskRun: ...
    async def list_runs(self, task_id: str, limit: int) -> list[TaskRun]: ...


class InMemoryTaskRepository:
    def __init__(self):
        self._tasks: dict[str, ScheduledTask] = {}
        self._runs: list[TaskRun] = []

    async def add(self, task: ScheduledTask) -> ScheduledTask:
        self._tasks[task.id] = task.model_copy()
        return task.model_copy()

    async def get(self, task_id: str) -> ScheduledTask | None:
        t = self._tasks.get(task_id)
        return t.model_copy() if t else None

    async def list(self) -> list[ScheduledTask]:
        return [t.model_copy() for t in sorted(self._tasks.values(), key=lambda t: t.created_at, reverse=True)]

    async def save(self, task: ScheduledTask) -> ScheduledTask | None:
        if task.id not in self._tasks:
            return None
        task.updated_at = datetime.now(UTC)
        self._tasks[task.id] = task.model_copy()
        return task.model_copy()

    async def delete(self, task_id: str) -> bool:
        self._runs = [r for r in self._runs if r.task_id != task_id]
        return self._tasks.pop(task_id, None) is not None

    async def delete_by_project(self, project_id: str) -> None:
        for t in [t for t in self._tasks.values() if t.project_id == project_id]:
            await self.delete(t.id)

    async def due(self, now: datetime) -> list[ScheduledTask]:
        rows = [t for t in self._tasks.values() if t.status == "active" and t.next_run_at and t.next_run_at <= now]
        return [t.model_copy() for t in sorted(rows, key=lambda t: t.next_run_at)]

    async def add_run(self, task_id, status, started_at, finished_at, message_id, summary) -> TaskRun:
        r = TaskRun(id=str(uuid.uuid4()), task_id=task_id, status=status, started_at=started_at,
                    finished_at=finished_at, message_id=message_id, summary=summary)
        self._runs.append(r)
        return r.model_copy()

    async def list_runs(self, task_id: str, limit: int) -> list[TaskRun]:
        rows = [r for r in self._runs if r.task_id == task_id]
        return [r.model_copy() for r in sorted(rows, key=lambda r: r.started_at, reverse=True)[:limit]]
