"""채팅 비즈니스 로직 (A2·A3·A4). router는 HTTP만, 저장은 repository에 맡긴다.

프론트로 치면 custom hook 안의 로직: 검증 → 낙관적 저장 → 스트림 이벤트를 상태에 반영.
"""
import asyncio

import anyio
import base64
import binascii
import time
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.agent.context import build_messages
from app.agent.summary import compress_history
from app.agent.loop import PendingApproval, run_agent
from app.config import Settings
from app.errors import ApiError
from app.llm.base import ChatMessage, LLMClient
from app.repositories.message_repo import Cursor, MessageRepository
from app.repositories.approval_repo import ApprovalRepository
from app.schemas.approvals import Approval, ApprovalStatus, dump_context, load_context
from app.schemas.blocks import ApprovalBlock, PageBlock, TableBlock, TextBlock
from app.schemas.events import AgentEvent, ApprovalRequest, BlockEvent, Done, ErrorEvent, TextDelta, ToolResult, ToolStart, to_sse
from app.schemas.messages import Message, MessagesPage, StopResponse, ToolCallSummary
from app.services.memory_service import MemoryService
from app.services.skill_service import SkillService
from app.services.project_service import ProjectService, Thread
from app.services.stream_registry import StreamRegistry
from app.tools.registry import ToolRegistry

HISTORY_LIMIT = 200  # 요약 대상까지 읽어 올 최대 메시지 수 (넘길 양은 history_char_budget이 정함)


# ---------- 커서: base64("created_at|id") ----------
def encode_cursor(m: Message) -> str:
    return base64.urlsafe_b64encode(f"{m.created_at.isoformat()}|{m.id}".encode()).decode()


def decode_cursor(raw: str) -> Cursor:
    try:
        ts, mid = base64.urlsafe_b64decode(raw.encode()).decode().split("|", 1)
        return datetime.fromisoformat(ts), mid
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise ApiError(422, "VALIDATION_ERROR", "before 커서가 올바르지 않아요.")


@dataclass
class StartedStream:
    user_message_id: str
    message_id: str
    events: AsyncIterator[str]  # SSE 문자열


class ChatService:
    def __init__(self, repo: MessageRepository, llm: LLMClient, tools: ToolRegistry,
                 streams: StreamRegistry, settings: Settings, memory: MemoryService | None = None,
                 projects: ProjectService | None = None, approvals: ApprovalRepository | None = None,
                 skills: SkillService | None = None):
        self.repo, self.llm, self.tools, self.streams, self.settings = repo, llm, tools, streams, settings
        self.memory = memory
        self.projects = projects
        self.approvals = approvals
        self.skills = skills
        self.background: set[asyncio.Task] = set()  # 답변 뒤 기억 추출 작업 (테스트에서 기다릴 수 있게)

    # ---------- A2 ----------
    async def _thread(self, project_id: str | None, for_write: bool = False) -> Thread:
        if self.projects:
            return await self.projects.thread(project_id, for_write)
        if project_id:
            raise ApiError(404, "PROJECT_NOT_FOUND", "프로젝트를 찾을 수 없어요.")
        return Thread(await self.repo.get_main_conversation_id())

    async def list_messages(self, before: str | None, limit: int, project_id: str | None = None) -> MessagesPage:
        conv = (await self._thread(project_id)).conversation_id
        cursor = decode_cursor(before) if before else None
        msgs, has_more = await self.repo.list_before(conv, cursor, limit)
        return MessagesPage(
            conversation_id=conv,
            messages=msgs,
            next_cursor=encode_cursor(msgs[0]) if has_more and msgs else None,
        )

    # ---------- A3 ----------
    async def start_stream(self, text: str, project_id: str | None = None) -> StartedStream:
        text = text.strip()
        if not text:
            raise ApiError(400, "MESSAGE_EMPTY", "메시지를 입력해 주세요.")
        if len(text) > self.settings.max_message_length:
            raise ApiError(400, "MESSAGE_TOO_LONG", f"{self.settings.max_message_length:,}자까지 보낼 수 있어요.")
        if self.streams.busy():
            raise ApiError(409, "STREAM_IN_PROGRESS", "답변이 끝난 뒤 보내 주세요.")

        thread = await self._thread(project_id, for_write=True)
        conv = thread.conversation_id
        history, _ = await self.repo.list_before(conv, None, HISTORY_LIMIT)

        now = datetime.now(UTC)
        user = Message(id=str(uuid.uuid4()), role="user", blocks=[TextBlock(text=text)],
                       status="complete", created_at=now)
        # 같은 시각이면 순서가 꼬일 수 있어 답변은 1µs 뒤로
        bot = Message(id=str(uuid.uuid4()), role="assistant", blocks=[], status="streaming",
                      created_at=now + timedelta(microseconds=1))
        await self.repo.add(conv, user)
        await self.repo.add(conv, bot)
        stop = self.streams.start(bot.id)
        if thread.project and self.projects:
            await self.projects.repo.touch(thread.project.id)  # 사이드바 최신순

        memories = []
        if self.memory:
            try:
                memories = await self.memory.search(text, k=5)
            except Exception:
                memories = []  # 기억 검색이 실패해도 대화는 계속
        skills = []
        if self.skills:
            try:
                skills = await self.skills.relevant(text)
            except Exception:
                skills = []  # 스킬 검색이 실패해도 대화는 계속
        summary, recent = compress_history(_to_llm(history), self.settings.history_char_budget)
        llm_history = build_messages([*recent, {"role": "user", "content": text}], memories,
                                     project=thread.project, skills=skills, summary=summary)
        return StartedStream(user.id, bot.id, self._events(bot, llm_history, stop, text, user.id, conv))

    async def _events(self, bot: Message, history: list[ChatMessage], stop: asyncio.Event,
                      user_text: str = "", user_id: str | None = None, conv: str = "",
                      pre: list[AgentEvent] | None = None) -> AsyncIterator[str]:
        tool_started: dict[str, float] = {}
        failed = False
        try:
            yield ": ping\n\n"  # 프록시가 연결을 바로 열도록 주석 한 줄
            for evt in pre or []:  # 승인 뒤 재개: 방금 실행한 도구의 진행 이벤트를 먼저 보낸다
                _apply(bot, evt, tool_started)
                await self.repo.update(bot)
                yield to_sse(evt)
            async for evt in run_agent(
                history, self.llm, self.tools, stop,
                max_iterations=self.settings.max_agent_iterations,
                stream_delay=self.settings.fake_stream_delay,
            ):
                if isinstance(evt, PendingApproval):  # F6: 승인 카드를 보내고 이 스트림은 정상 종료
                    evt = await self._request_approval(bot, conv, evt)
                else:
                    _apply(bot, evt, tool_started)
                if isinstance(evt, ErrorEvent):
                    failed = True
                    bot.status = "error"
                if not isinstance(evt, TextDelta):  # 글자 하나하나마다 DB에 쓰지 않기
                    await self.repo.update(bot)
                yield to_sse(evt)
                if failed:
                    return
            bot.status = "stopped" if stop.is_set() else "complete"
            await self.repo.update(bot)
            if bot.status == "complete":
                self._extract_later(user_text, user_id)
            yield to_sse(Done(message_id=bot.id, status=bot.status))
        except (asyncio.CancelledError, GeneratorExit):
            # 클라이언트가 연결을 끊음 (탭 닫기 등) → 멈춤과 같게 저장.
            # 이미 취소된 상태라 그냥 await하면 저장도 취소됨 → shield로 보호
            bot.status = "stopped"
            with anyio.CancelScope(shield=True):
                await self.repo.update(bot)
            raise
        except Exception:
            bot.status = "error"
            await self.repo.update(bot)
            yield to_sse(ErrorEvent(code="INTERNAL_ERROR", message="서버 오류가 발생했어요.", retryable=True))
        finally:
            self.streams.finish(bot.id)

    # ---------- F6 승인 ----------
    async def _request_approval(self, bot: Message, conv: str, p: PendingApproval) -> ApprovalRequest:
        if self.approvals is None:
            raise RuntimeError("approvals repository not configured")
        a = await self.approvals.add(conversation_id=conv, message_id=bot.id, tool_call_id=p.call.id,
                                     tool=p.call.name, input=p.call.input, summary=p.input_summary,
                                     context=dump_context(p.context))
        details = {k: str(v) for k, v in p.call.input.items()}
        block = ApprovalBlock(approval_id=a.id, tool=a.tool, summary=a.summary, details=details)
        bot.blocks.append(block)
        return ApprovalRequest(block_index=len(bot.blocks) - 1, block=block)

    async def _expire_if_stale(self, a: Approval) -> Approval:
        """F6: 승인 요청은 approval_ttl_hours 뒤 만료(expired). 읽을 때 게으르게(lazy) 처리 — 별도 스케줄러 불필요."""
        ttl = timedelta(hours=self.settings.approval_ttl_hours)
        if a.status != "pending" or datetime.now(UTC) - a.created_at <= ttl:
            return a
        done = await self.approvals.decide(a.id, "expired")
        if done:  # 카드 상태도 expired로 (새로고침해도 만료로 보이게)
            orig = await self.repo.get(a.message_id)
            if orig:
                for b in orig.blocks:
                    if isinstance(b, ApprovalBlock) and b.approval_id == a.id:
                        b.status = "expired"
                await self.repo.update(orig)
        return done or await self.approvals.get(a.id) or a

    async def list_approvals(self, status: ApprovalStatus | None = None) -> list[Approval]:
        if not self.approvals:
            return []
        if status in (None, "pending", "expired"):  # 만료 대상이 섞여 있을 수 있으니 전체를 훑어 정리
            for a in await self.approvals.list("pending"):
                await self._expire_if_stale(a)
        return await self.approvals.list(status)

    async def get_approval(self, approval_id: str) -> Approval:
        a = await self.approvals.get(approval_id) if self.approvals else None
        if not a:
            raise ApiError(404, "APPROVAL_NOT_FOUND", "승인 요청을 찾을 수 없어요.")
        return await self._expire_if_stale(a)

    async def decide_approval(self, approval_id: str, decision: str) -> StartedStream:
        """승인/거절 → 승인이면 도구 실행 → 결과(또는 거절)를 LLM에게 알리고 새 답변 스트림으로 이어간다."""
        a = await self.get_approval(approval_id)
        if a.status == "expired":
            raise ApiError(409, "APPROVAL_EXPIRED", "승인 요청이 만료됐어요. 다시 요청해 주세요.")
        if a.status != "pending":
            raise ApiError(409, "APPROVAL_ALREADY_DECIDED", "이미 처리된 요청이에요.")
        if self.streams.busy():
            raise ApiError(409, "STREAM_IN_PROGRESS", "답변이 끝난 뒤 처리해 주세요.")
        status: ApprovalStatus = "approved" if decision == "approve" else "rejected"
        if not await self.approvals.decide(a.id, status):
            raise ApiError(409, "APPROVAL_ALREADY_DECIDED", "이미 처리된 요청이에요.")

        orig = await self.repo.get(a.message_id)  # 카드 상태 갱신 (새로고침해도 처리됨으로 보이게)
        if orig:
            for b in orig.blocks:
                if isinstance(b, ApprovalBlock) and b.approval_id == a.id:
                    b.status = status
            await self.repo.update(orig)

        pre: list[AgentEvent] = []
        context = load_context(a.context)
        if status == "approved":
            pre.append(ToolStart(id=a.tool_call_id, name=a.tool, input_summary=a.summary))
            ok, out = await self.tools.run(a.tool, a.input)
            pre.extend(ev.model_copy(update={"id": a.tool_call_id}) for ev in out.events)
            pre.append(ToolResult(id=a.tool_call_id, status="success" if ok else "error", summary=out.summary))
            content, is_error = out.content, not ok
        else:
            content, is_error = "사용자가 거절했어요. 실행하지 않았어요.", False
        context.append({"role": "tool", "tool_call_id": a.tool_call_id, "name": a.tool,
                        "content": content, "is_error": is_error})

        bot = Message(id=str(uuid.uuid4()), role="assistant", blocks=[], status="streaming",
                      created_at=datetime.now(UTC))
        await self.repo.add(a.conversation_id, bot)
        stop = self.streams.start(bot.id)
        return StartedStream(a.message_id, bot.id, self._events(bot, context, stop, conv=a.conversation_id, pre=pre))

    def _extract_later(self, user_text: str, user_id: str | None) -> None:
        """FC2: 답변이 끝난 뒤 뒤에서(background) 기억 추출. 사용자는 기다리지 않는다."""
        if not (self.memory and self.settings.memory_auto_extract and user_text):
            return

        async def job():
            try:
                await self.memory.extract_and_save(user_text, user_id)
            except Exception:
                pass  # 추출 실패는 조용히 (대화에 영향 없음)

        task = asyncio.create_task(job())
        self.background.add(task)
        task.add_done_callback(self.background.discard)

    # ---------- A4 ----------
    async def stop(self, message_id: str) -> tuple[int, StopResponse]:
        if self.streams.stop(message_id):
            return 202, StopResponse(message_id=message_id, status="stopped")
        msg = await self.repo.get(message_id)
        if not msg:
            raise ApiError(404, "NOT_FOUND", "메시지를 찾을 수 없어요.")
        return 200, StopResponse(message_id=message_id, status=msg.status)  # 이미 끝남 → 멱등


def _apply(bot: Message, evt, tool_started: dict[str, float]) -> None:
    """SSE 이벤트를 저장용 메시지에 반영 (프론트 useChatStream의 applyEvent와 같은 일)."""
    if isinstance(evt, ToolStart):
        tool_started[evt.id] = time.monotonic()
        bot.tool_calls.append(ToolCallSummary(id=evt.id, name=evt.name, status="running", summary=evt.input_summary))
    elif isinstance(evt, ToolResult):
        for t in bot.tool_calls:
            if t.id == evt.id:
                t.status, t.summary = evt.status, evt.summary
                t.duration_ms = int((time.monotonic() - tool_started.pop(evt.id, time.monotonic())) * 1000)
    elif isinstance(evt, TextDelta):
        while len(bot.blocks) <= evt.block_index:
            bot.blocks.append(TextBlock(text=""))
        block = bot.blocks[evt.block_index]
        if isinstance(block, TextBlock):
            block.text += evt.text
    elif isinstance(evt, BlockEvent):
        while len(bot.blocks) <= evt.block_index:
            bot.blocks.append(TextBlock(text=""))
        bot.blocks[evt.block_index] = evt.block


def _to_llm(history: list[Message]) -> list[ChatMessage]:
    """저장된 메시지 → LLM 입력. 블록은 글로 펼친다 (표는 '제목: 열…' 정도로)."""
    out: list[ChatMessage] = []
    for m in history:
        if m.status == "streaming":
            continue
        parts: list[str] = []
        for b in m.blocks:
            if isinstance(b, TextBlock):
                parts.append(b.text)
            elif isinstance(b, TableBlock):
                parts.append(f"[표: {b.title}]")
            elif isinstance(b, PageBlock):
                parts.append(f"[페이지: {b.title} {b.url}]")
            else:
                parts.append(f"[{b.type}]")
        if parts:
            out.append({"role": m.role, "content": "\n".join(parts)})
    return out
