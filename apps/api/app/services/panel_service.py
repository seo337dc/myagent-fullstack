"""F11 Home 패널 비즈니스 로직 (S3-2).

패널 하나 = 질문(prompt) + 갱신 주기. 시각이 되면 2단계 Scheduler가 refresh_due()를 불러
에이전트 루프(run_agent)를 대화 없이 돌리고, 최종 블록(text/table/…)만 패널에 저장한다.
프론트 비유: React Query의 refetchInterval인데, fetch 대신 "에이전트에게 물어보기"를 서버가 돌리는 것.
- 갱신 실패 → status=error + 이전 값(blocks) 유지 (stale-while-error)
- 승인이 필요한 도구(F6)는 패널 갱신에서 실행하지 않는다 (사람이 없으니)
- 갱신 중에는 IN_TASK를 켜서 schedule_create·panel_create 같은 "새로 만들기" 도구를 막는다 (무한 증식 방지)
"""
from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.agent.context import build_messages
from app.agent.loop import PendingApproval, run_agent
from app.config import Settings
from app.errors import ApiError
from app.llm.base import LLMClient
from app.repositories.panel_repo import PanelRepository
from app.schemas.blocks import TextBlock
from app.schemas.events import BlockEvent, ErrorEvent, TextDelta
from app.schemas.panels import Panel, PanelCreate, PanelList, PanelUpdate
from app.services.task_service import IN_TASK
from app.tools.registry import ToolRegistry

MAX_PANELS = 12
PANEL_INSTRUCTION = ("\n\n지금은 대화가 아니라 사용자 홈 화면 카드의 값을 채우는 중이에요. 사용자 메시지(질문)에 대해 "
                     "지금 시점의 값을 짧게(한두 문장, 필요하면 작은 표 하나) respond로 답하고, 인사·되묻기 없이 값만 보여 주세요.")


class PanelService:
    def __init__(self, repo: PanelRepository, llm: LLMClient, tools: ToolRegistry, settings: Settings,
                 clock: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self.repo, self.llm, self.tools, self.settings, self.clock = repo, llm, tools, settings, clock
        self._running: set[str] = set()

    # ---------- CRUD ----------
    async def list(self) -> PanelList:
        return PanelList(items=await self.repo.list_all())

    async def get(self, panel_id: str) -> Panel:
        p = await self.repo.get(panel_id)
        if not p:
            raise ApiError(404, "PANEL_NOT_FOUND", "패널을 찾을 수 없어요.")
        return p

    async def create(self, body: PanelCreate) -> Panel:
        if len(await self.repo.list_all()) >= MAX_PANELS:
            raise ApiError(409, "PANEL_LIMIT", f"패널은 {MAX_PANELS}개까지 만들 수 있어요.")
        now = self.clock()
        # 첫 값은 바로(다음 스케줄러 tick, 최대 20초) 채운다. 자동 갱신이 꺼져 있어도 첫 값은 필요.
        p = Panel(id=str(uuid.uuid4()), title=body.title, prompt=body.prompt, refresh_minutes=body.refresh_minutes,
                  next_refresh_at=now, created_at=now, updated_at=now)
        return await self.repo.add(p)

    async def update(self, panel_id: str, body: PanelUpdate) -> Panel:
        p = await self.get(panel_id)
        sent = body.model_fields_set
        if "title" in sent and body.title is not None:
            p.title = body.title
        if "prompt" in sent and body.prompt is not None and body.prompt != p.prompt:
            p.prompt, p.next_refresh_at = body.prompt, self.clock()  # 질문이 바뀌면 곧바로 다시 채움
        if "refresh_minutes" in sent:
            p.refresh_minutes = body.refresh_minutes
            if p.status != "pending":  # 값이 있으면 다음 시각을 새 주기로 다시 계산
                p.next_refresh_at = self._next(p, p.last_refreshed_at or self.clock())
        p.updated_at = self.clock()
        saved = await self.repo.save(p)
        if not saved:
            raise ApiError(404, "PANEL_NOT_FOUND", "패널을 찾을 수 없어요.")
        return saved

    async def delete(self, panel_id: str) -> None:
        if not await self.repo.delete(panel_id):
            raise ApiError(404, "PANEL_NOT_FOUND", "패널을 찾을 수 없어요.")

    # ---------- 갱신 ----------
    def _next(self, p: Panel, after: datetime) -> datetime | None:
        return after + timedelta(minutes=p.refresh_minutes) if p.refresh_minutes else None

    async def refresh_due(self) -> list[Panel]:
        """스케줄러가 tick마다 부른다. 시각이 된 패널을 하나씩 갱신."""
        now = self.clock()
        out: list[Panel] = []
        for p in await self.repo.due(now):
            if p.id in self._running:
                continue
            p.next_refresh_at = self._next(p, now)  # claim 먼저 (오래 걸려도 중복 실행 안 됨)
            await self.repo.save(p)
            out.append(await self._refresh(p))
        return out

    async def refresh_now(self, panel_id: str) -> Panel:
        """사용자가 카드의 ↻를 누름. 다음 자동 시각도 지금부터 다시 센다."""
        p = await self.get(panel_id)
        if p.id in self._running:
            raise ApiError(409, "PANEL_REFRESHING", "이미 갱신 중이에요.")
        return await self._refresh(p)

    async def _refresh(self, p: Panel) -> Panel:
        self._running.add(p.id)
        token = IN_TASK.set(True)
        blocks: list = []
        error: str | None = None
        try:
            history = build_messages([{"role": "user", "content": p.prompt}])
            history[0] = {**history[0], "content": history[0]["content"] + PANEL_INSTRUCTION}  # 시스템 규칙 뒤에 덧붙임
            try:
                async for evt in run_agent(history, self.llm, self.tools, asyncio.Event(),
                                           max_iterations=self.settings.max_agent_iterations):
                    if isinstance(evt, PendingApproval):
                        error = f"'{evt.input_summary}'은(는) 승인이 필요해서 패널에서는 할 수 없어요."
                        break
                    if isinstance(evt, ErrorEvent):
                        error = evt.message
                        break
                    if isinstance(evt, TextDelta):
                        while len(blocks) <= evt.block_index:
                            blocks.append(TextBlock(text=""))
                        if isinstance(blocks[evt.block_index], TextBlock):
                            blocks[evt.block_index].text += evt.text
                    elif isinstance(evt, BlockEvent):
                        while len(blocks) <= evt.block_index:
                            blocks.append(TextBlock(text=""))
                        blocks[evt.block_index] = evt.block
            except Exception:
                error = "갱신 중 오류가 났어요."
        finally:
            IN_TASK.reset(token)
            self._running.discard(p.id)
        # 패널에는 LLM이 쓸 수 있는 블록만 (페이지 카드 등 서버 카드는 뺀다), 빈 글은 버림
        blocks = [b for b in blocks if b.type in ("text", "table", "summary", "links")
                  and not (isinstance(b, TextBlock) and not b.text.strip())]
        if not error and not blocks:
            error = "값을 만들지 못했어요."
        fresh = await self.repo.get(p.id)  # 갱신 중 삭제·수정됐을 수 있음
        if not fresh:
            return p
        now = self.clock()
        if error:
            fresh.status, fresh.error = "error", error  # 이전 blocks는 그대로 (마지막 성공 값)
        else:
            fresh.status, fresh.error, fresh.blocks, fresh.last_refreshed_at = "ok", None, blocks, now
        if fresh.prompt == p.prompt:
            fresh.next_refresh_at = self._next(fresh, now)
        fresh.updated_at = now
        return await self.repo.save(fresh) or fresh

