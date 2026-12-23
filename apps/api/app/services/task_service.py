"""F8 예약 작업 비즈니스 로직 (S2-5).

작업 = "이 시각에 이 프롬프트를 에이전트에게 시켜서 결과를 대화에 메시지로 남겨라".
프론트 비유: setInterval 콜백이 사용자 입력 대신 prompt로 채팅 파이프라인을 돌리는 것.
시간은 clock으로 주입(테스트에서 가짜 시계). 실행 중 승인이 필요한 도구가 나오면 실행하지 않고 안내만 남긴다.
"""
from __future__ import annotations

import asyncio
import contextvars
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from app.agent.context import build_messages
from app.agent.loop import PendingApproval, run_agent
from app.config import Settings
from app.errors import ApiError
from app.llm.base import LLMClient
from app.repositories.message_repo import MessageRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.blocks import TextBlock
from app.schemas.events import ErrorEvent, TextDelta
from app.schemas.messages import Message
from app.schemas.tasks import (RunStatus, ScheduledTask, TaskCreate, TaskList, TaskRun, TaskRunList, TaskUpdate)
from app.services.chat_service import _apply
from app.services.project_service import ProjectService
from app.services.schedule import first_run, next_after
from app.tools.registry import ToolRegistry

IN_TASK: contextvars.ContextVar[bool] = contextvars.ContextVar("in_scheduled_task", default=False)
MAX_ACTIVE_TASKS = 50


class TaskService:
    def __init__(self, repo: TaskRepository, messages: MessageRepository, projects: ProjectService, llm: LLMClient,
                 tools: ToolRegistry, settings: Settings, memory=None,
                 clock: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self.repo, self.messages, self.projects, self.llm, self.tools = repo, messages, projects, llm, tools
        self.settings, self.memory, self.clock = settings, memory, clock
        self._running: set[str] = set()

    # ---------- CRUD ----------
    async def list(self) -> TaskList:
        return TaskList(items=await self.repo.list())

    async def get(self, task_id: str) -> ScheduledTask:
        t = await self.repo.get(task_id)
        if not t:
            raise ApiError(404, "TASK_NOT_FOUND", "예약 작업을 찾을 수 없어요.")
        return t

    async def create(self, body: TaskCreate) -> ScheduledTask:
        if len(await self.repo.list()) >= MAX_ACTIVE_TASKS:
            raise ApiError(409, "TASK_LIMIT", f"예약 작업은 {MAX_ACTIVE_TASKS}개까지 만들 수 있어요.")
        now = self.clock()
        if body.schedule_type == "once" and body.run_at <= now:
            raise ApiError(422, "VALIDATION_ERROR", "한 번 실행은 지금보다 뒤 시각이어야 해요.")
        thread = await self.projects.thread(body.project_id, for_write=True)
        t = ScheduledTask(
            id=str(uuid.uuid4()), name=body.name, prompt=body.prompt, schedule_type=body.schedule_type,
            run_at=body.run_at if body.schedule_type == "once" else None,
            interval_minutes=body.interval_minutes if body.schedule_type == "interval" else None,
            daily_time=body.daily_time if body.schedule_type == "daily" else None,
            status="active", conversation_id=thread.conversation_id,
            project_id=thread.project.id if thread.project else None, created_at=now, updated_at=now)
        t.next_run_at = first_run(t, now)
        return await self.repo.add(t)

    async def update(self, task_id: str, body: TaskUpdate) -> ScheduledTask:
        t = await self.get(task_id)
        if body.name is not None:
            t.name = body.name.strip()
        if body.prompt is not None:
            t.prompt = body.prompt.strip()
        if body.status is not None and t.status != "done":
            if body.status == "paused":
                t.status, t.next_run_at = "paused", None
            elif t.status == "paused":  # 재개: 지난 시각은 건너뛰고 다음 시각부터
                t.status, t.next_run_at = "active", first_run(t, self.clock())
                if t.next_run_at is None or (t.schedule_type == "once" and t.next_run_at <= self.clock()):
                    t.next_run_at = None
                    t.status = "done"
        saved = await self.repo.save(t)
        if not saved:
            raise ApiError(404, "TASK_NOT_FOUND", "예약 작업을 찾을 수 없어요.")
        return saved

    async def delete(self, task_id: str) -> None:
        await self.get(task_id)
        await self.repo.delete(task_id)

    async def runs(self, task_id: str, limit: int = 20) -> TaskRunList:
        await self.get(task_id)
        return TaskRunList(items=await self.repo.list_runs(task_id, limit))

    # ---------- 실행 ----------
    async def run_due(self) -> list[TaskRun]:
        """스케줄러가 주기적으로 호출. 시각이 된 작업을 하나씩 실행."""
        now = self.clock()
        out: list[TaskRun] = []
        for t in await self.repo.due(now):
            if t.id in self._running:
                continue
            # 먼저 다음 시각으로 넘겨 두기(claim): 실행이 오래 걸려도 중복 실행 안 됨. 밀린 횟수는 한 번만 실행.
            nxt = next_after(t, now) if t.schedule_type != "once" else None
            t.next_run_at, t.status = nxt, ("active" if nxt else "done")
            await self.repo.save(t)
            out.append(await self.execute(t))
        return out

    async def run_now(self, task_id: str) -> TaskRun:
        """사용자가 "지금 실행" 누름. 일정(next_run_at)은 그대로 둔다."""
        t = await self.get(task_id)
        if t.id in self._running:
            raise ApiError(409, "TASK_RUNNING", "이미 실행 중이에요.")
        return await self.execute(t)

    async def execute(self, t: ScheduledTask) -> TaskRun:
        self._running.add(t.id)
        started = self.clock()
        bot = Message(id=str(uuid.uuid4()), role="assistant", blocks=[], status="streaming", created_at=started)
        status: RunStatus = "success"
        token = IN_TASK.set(True)
        try:
            await self.messages.add(t.conversation_id, bot)
            memories = []
            if self.memory:
                try:
                    memories = await self.memory.search(t.prompt, k=5)
                except Exception:
                    memories = []
            project = (await self.projects.get(t.project_id)) if t.project_id else None
            history = build_messages([{"role": "user", "content": t.prompt}], memories, project=project)
            started_tools: dict[str, float] = {}
            try:
                async for evt in run_agent(history, self.llm, self.tools, asyncio.Event(),
                                           max_iterations=self.settings.max_agent_iterations):
                    if isinstance(evt, PendingApproval):
                        bot.blocks.append(TextBlock(text=f"'{evt.input_summary}' 작업은 승인이 필요해서 예약 실행에서는 하지 않았어요. "
                                                         "직접 대화에서 요청해 주세요."))
                        status = "needs_approval"
                        break
                    _apply(bot, evt, started_tools)
                    if isinstance(evt, ErrorEvent):
                        status = "error"
                        bot.blocks.append(TextBlock(text=f"실행하지 못했어요: {evt.message}"))
                        break
            except Exception:
                status = "error"
                bot.blocks.append(TextBlock(text="실행 중 오류가 났어요."))
            bot.blocks.insert(0, TextBlock(text=f"⏰ 예약 작업 “{t.name}” 결과"))
            bot.status = "error" if status == "error" else "complete"
            await self.messages.update(bot)
        finally:
            IN_TASK.reset(token)
            self._running.discard(t.id)
        finished = self.clock()
        summary = _summary(bot)
        run = await self.repo.add_run(t.id, status, started, finished, bot.id, summary)
        fresh = await self.repo.get(t.id)  # 실행 중 삭제됐을 수 있음
        if fresh:
            fresh.last_run_at = finished
            await self.repo.save(fresh)
        return run


def _summary(m: Message) -> str:
    for b in m.blocks[1:]:
        if isinstance(b, TextBlock) and b.text.strip():
            return b.text.strip().replace("\n", " ")[:120]
    return "(결과 없음)"


class Scheduler:
    """서버가 켜져 있는 동안 주기적으로 run_due를 부르는 asyncio 루프. 프론트의 setInterval.
    extra: 같은 tick에 함께 돌릴 작업 (S3-2: F11 패널 갱신 PanelService.refresh_due)."""
    def __init__(self, service: TaskService, tick_seconds: float = 20.0,
                 extra: list[Callable[[], Awaitable[object]]] | None = None):
        self.service, self.tick = service, tick_seconds
        self.jobs: list[Callable[[], Awaitable[object]]] = [service.run_due, *(extra or [])]
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self) -> None:
        while True:
            await self.tick_once()
            await asyncio.sleep(self.tick)

    async def tick_once(self) -> None:
        for job in self.jobs:  # 하나가 실패해도 나머지·다음 tick은 계속
            try:
                await job()
            except asyncio.CancelledError:
                raise
            except Exception:
                pass
