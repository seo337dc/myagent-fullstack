"""MVP 기본 도구. 시간, 기억 검색·저장(4-5), 웹 검색·페이지 읽기(4-7)."""
import asyncio
from collections.abc import Awaitable, Callable
from urllib.parse import urlparse
from datetime import datetime
from zoneinfo import ZoneInfo

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

from app.config import settings
from app.tools.registry import ToolFailed, ToolOutput, ToolRegistry
from app.web.fetch import FetchError, fetch_page
from app.web.search import FakeSearcher, SearchError, WebSearcher

if TYPE_CHECKING:
    from app.services.memory_service import MemoryService
    from app.services.skill_service import SkillService
    from app.services.page_service import PageService
    from app.services.task_service import TaskService
    from app.services.panel_service import PanelService
    from app.browser.driver import BrowserDriver


class NoInput(BaseModel):
    pass


class SearchInput(BaseModel):
    query: str = Field(min_length=1, description="검색어")


class FetchInput(BaseModel):
    url: str = Field(pattern=r"^https?://", description="열어 볼 페이지 주소 (http/https)")


class SendEmailInput(BaseModel):
    to: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", description="받는 사람 이메일")
    subject: str = Field(min_length=1, max_length=200, description="제목")
    body: str = Field(min_length=1, max_length=5000, description="본문")


class MemoryWriteInput(BaseModel):
    category: Literal["profile", "preference", "person", "ongoing"] = Field(
        description="profile=사용자 정보, preference=취향, person=주변 사람, ongoing=진행 중인 일")
    content: str = Field(min_length=1, max_length=1000, description="3인칭 한 문장")


class SkillSaveInput(BaseModel):
    name: str = Field(min_length=1, max_length=60, description="스킬 이름 (같은 이름이면 덮어씀)")
    description: str = Field(min_length=1, max_length=300, description="언제 쓰는 스킬인지 한 문장")
    content: str = Field(min_length=1, max_length=4000, description="따라야 할 방법 (단계·규칙)")


class ScheduleCreateInput(BaseModel):
    name: str = Field(min_length=1, max_length=60, description="작업 이름")
    prompt: str = Field(min_length=1, max_length=2000, description="그 시각에 에이전트가 수행할 지시문")
    schedule_type: Literal["once", "interval", "daily"] = Field(description="once=한 번, interval=N분마다, daily=매일")
    run_at: str | None = Field(default=None, description="once일 때 실행 시각 (ISO 8601, 예: 2026-12-19T09:00:00+09:00)")
    interval_minutes: int | None = Field(default=None, ge=1, description="interval일 때 분 간격")
    daily_time: str | None = Field(default=None, description="daily일 때 한국 시각 HH:MM")


class PageCreateInput(BaseModel):
    title: str = Field(min_length=1, max_length=200, description="페이지 제목")
    html: str = Field(min_length=1, max_length=200_000,
                      description="완성된 HTML 문서 (<style>로 꾸미기 가능, 스크립트는 지워짐). 여행 계획·정리 문서 등")


def register_page_tool(reg: ToolRegistry, pages: "PageService") -> None:
    """페이지 생성 도구 (F12). 성공하면 답변 끝에 페이지 카드(PageBlock)가 자동으로 붙는다."""
    from app.errors import ApiError
    from app.schemas.blocks import PageBlock
    from app.schemas.pages import PageCreate

    @reg.tool("page_create", "여행 계획·비교표·정리 문서처럼 길고 보기 좋게 만들 내용을 웹페이지로 만든다. "
              "제목과 완성된 HTML을 넘기면 저장하고 링크를 돌려준다. 답변에 페이지 카드가 자동으로 붙는다.",
              PageCreateInput, lambda a: f"페이지 만들기: {a.title}")
    async def page_create(a: PageCreateInput) -> ToolOutput:
        try:
            p, removed = await pages.create(PageCreate(title=a.title, html=a.html))
        except ApiError as e:
            raise ToolFailed(e.message) from e
        note = f" (위험한 태그·속성 {removed}개 정리)" if removed else ""
        return ToolOutput(f"페이지를 만들었다: {p.title} → {p.url}{note}", f"페이지 생성됨{note}",
                          blocks=[PageBlock(page_id=p.id, title=p.title, url=p.url)])


class PanelCreateInput(BaseModel):
    title: str = Field(min_length=1, max_length=60, description="카드 제목 (예: 서울 날씨)")
    prompt: str = Field(min_length=1, max_length=1000, description="갱신 때마다 에이전트가 답할 질문 (예: 서울 지금 날씨와 기온)")
    refresh_minutes: int | None = Field(default=60, ge=15, le=1440,
                                        description="자동 갱신 간격(분, 15~1440). 자동 갱신이 필요 없으면 null")


def register_panel_tool(reg: ToolRegistry, panels: "PanelService") -> None:
    """Home 패널 도구 (F11). 사용자가 '홈에 ~ 패널/위젯 만들어 줘'라고 할 때."""
    from app.errors import ApiError
    from app.schemas.panels import PanelCreate
    from app.services.task_service import IN_TASK

    @reg.tool("panel_create", "홈 화면에 계속 바뀌는 값(날씨·환율·일정 등)을 보여 주는 패널을 만든다. "
              "정한 주기마다 질문을 다시 실행해 값을 갱신한다. 첫 값은 잠시 뒤 채워진다.",
              PanelCreateInput, lambda a: f"홈 패널 만들기: {a.title}")
    async def panel_create(a: PanelCreateInput) -> ToolOutput:
        if IN_TASK.get():
            raise ToolFailed("예약 작업·패널 갱신 안에서는 새 패널을 만들 수 없어요.")
        try:
            p = await panels.create(PanelCreate(title=a.title, prompt=a.prompt, refresh_minutes=a.refresh_minutes))
        except ApiError as e:
            raise ToolFailed(e.message) from e
        every = f"{p.refresh_minutes}분마다 갱신" if p.refresh_minutes else "자동 갱신 없음"
        return ToolOutput(f"홈에 패널을 만들었다: {p.title} ({every}). 첫 값은 잠시 뒤 홈(/home)에 보인다.",
                          f"패널 만듦 · {every}")


class BrowserTaskInput(BaseModel):
    goal: str = Field(min_length=1, max_length=500, description="브라우저로 할 일 (예: 이 상품 가격 확인해 줘)")
    start_url: str = Field(pattern=r"^https?://", description="시작할 사이트 주소 (http/https)")


class BrowserPayInput(BaseModel):
    merchant: str = Field(min_length=1, max_length=100, description="결제할 곳 (사이트 도메인)")
    amount: int = Field(gt=0, le=10_000_000, description="결제 금액 (원)")


def register_browser_tools(reg: ToolRegistry, driver: "BrowserDriver") -> None:
    """브라우저 에이전트 도구 (F10). 조작은 browser_task, 결제는 반드시 browser_pay (F6 승인 필요)."""
    from app.browser.driver import BrowserUnavailable
    from app.browser.fake import FakeBrowserDriver
    from app.schemas.events import BrowserProgress
    from app.web.fetch import _check_public

    reg.browser = driver  # type: ignore[attr-defined]  # 테스트에서 가짜 드라이버 기록을 확인

    @reg.tool("browser_task", "실제 브라우저로 사이트를 열어 목표를 수행한다(조회·탐색). 단계마다 진행 상황이 화면에 보인다. "
              "결제 단계에 닿으면 멈추고 알려 준다 — 그때는 browser_pay를 호출해 사용자 승인을 받는다. "
              "로그인이 필요하면 비밀번호를 대화에서 묻지 말고 사용자에게 보안 폼이 필요하다고 안내한다.",
              BrowserTaskInput, lambda a: f"브라우저: {a.goal[:30]}")
    async def browser_task(a: BrowserTaskInput) -> ToolOutput:
        if not isinstance(driver, FakeBrowserDriver):
            try:
                await _check_public(a.start_url)  # 사설망 차단 (SSRF)
            except FetchError as e:
                raise ToolFailed(str(e)) from e
        events: list = []
        lines: list[str] = []
        pay = None
        try:
            async for st in driver.run(a.goal, a.start_url):
                events.append(BrowserProgress(id="", step=len(events) + 1, kind=st.kind, description=st.description,
                                              url=st.url, screenshot=st.screenshot))
                lines.append(f"{len(events)}. {st.description}")
                if st.kind == "payment":
                    pay = st
                if len(events) >= 30:
                    break
        except BrowserUnavailable as e:
            raise ToolFailed(str(e)) from e
        body = "\n".join(lines)
        if pay:
            return ToolOutput(f"{body}\n\n결제 단계에서 멈췄다: {pay.merchant}, {pay.amount:,}원. "
                              "사용자 승인 후 browser_pay(merchant, amount)로 결제한다.",
                              f"{len(events)}단계 · 결제 대기", events=events)
        return ToolOutput(body, f"{len(events)}단계 진행", events=events)

    @reg.tool("browser_pay", "브라우저 결제를 실행한다. 돈이 나가므로 사용자가 승인 카드에서 승인해야만 실행된다.",
              BrowserPayInput, lambda a: f"{a.merchant}에 {a.amount:,}원 결제", requires_approval=True)
    async def browser_pay(a: BrowserPayInput) -> ToolOutput:
        try:
            msg = await driver.pay(a.merchant, a.amount)
        except BrowserUnavailable as e:
            raise ToolFailed(str(e)) from e
        return ToolOutput(msg, f"{a.amount:,}원 결제됨")


def register_skill_tool(reg: ToolRegistry, skills: "SkillService") -> None:
    """스킬 저장 도구 (F9). 사용자가 '이 방법을 기억해/스킬로 저장해'라고 할 때."""
    from pydantic import ValidationError

    from app.errors import ApiError
    from app.schemas.skills import SkillCreate

    @reg.tool("skill_save", "사용자가 가르친 작업 방법을 스킬로 저장한다. 비슷한 질문에서 자동으로 불러온다.",
              SkillSaveInput, lambda a: f"스킬 저장: {a.name}")
    async def skill_save(a: SkillSaveInput) -> ToolOutput:
        try:
            sk, created = await skills.save(SkillCreate(name=a.name, description=a.description, content=a.content))
        except (ValidationError, ApiError) as e:
            raise ToolFailed(f"스킬 저장 실패: {getattr(e, 'message', None) or e.errors()[0]['msg']}") from e
        return ToolOutput(f"스킬 {'만들었다' if created else '갱신했다'}: {sk.name}",
                          "스킬 저장됨" if created else "스킬 갱신됨")


def register_schedule_tool(reg: ToolRegistry, tasks: "TaskService") -> None:
    """예약 작업 도구 (F8). TaskService가 도구 등록소를 필요로 해서, 서비스를 만든 뒤 따로 등록한다."""
    from pydantic import ValidationError

    from app.errors import ApiError
    from app.schemas.tasks import TaskCreate
    from app.services.task_service import IN_TASK

    @reg.tool("schedule_create", "나중에 또는 반복해서 할 일을 예약한다. 결과는 대화에 메시지로 남는다.",
              ScheduleCreateInput, lambda a: f"예약: {a.name}")
    async def schedule_create(a: ScheduleCreateInput) -> ToolOutput:
        if IN_TASK.get():
            raise ToolFailed("예약 작업 안에서는 새 예약을 만들 수 없어요.")
        try:
            body = TaskCreate(name=a.name, prompt=a.prompt, schedule_type=a.schedule_type, run_at=a.run_at,
                              interval_minutes=a.interval_minutes, daily_time=a.daily_time)
            t = await tasks.create(body)
        except ValidationError as e:
            raise ToolFailed(f"예약 입력 오류: {e.errors()[0]['msg']}") from e
        except ApiError as e:
            raise ToolFailed(e.message) from e
        when = t.next_run_at.astimezone(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M") if t.next_run_at else "-"
        return ToolOutput(f"예약했다: {t.name} (다음 실행 {when} KST)", f"예약됨 · 다음 {when}")


def build_registry(memory: "MemoryService | None" = None, searcher: WebSearcher | None = None,
                   fetcher: Callable[[str], Awaitable[tuple[str, str]]] = fetch_page) -> ToolRegistry:
    reg = ToolRegistry()
    reg.outbox = []  # type: ignore[attr-defined]  # 가짜 발송함 (실제 메일 연동은 F7, OAuth 키 필요)
    searcher = searcher or FakeSearcher()

    @reg.tool("get_current_time", "현재 한국 시각을 알려준다.", NoInput, lambda _: "현재 시각 확인")
    async def get_current_time(_: NoInput) -> ToolOutput:
        now = datetime.now(ZoneInfo("Asia/Seoul"))
        return ToolOutput(now.strftime("%Y-%m-%d %H:%M"), now.strftime("%H:%M"))

    @reg.tool("web_search", "웹을 검색한다. 결과의 제목·URL·요약을 돌려준다.", SearchInput, lambda a: f"'{a.query}' 검색")
    async def web_search(a: SearchInput) -> ToolOutput:
        if isinstance(searcher, FakeSearcher):
            await asyncio.sleep(settings.fake_tool_delay)
        try:
            hits = await searcher.search(a.query, 5)
        except SearchError as e:
            raise ToolFailed(str(e)) from e
        if not hits:
            return ToolOutput("검색 결과 없음", "0건")
        body = "\n\n".join(f"[{i}] {h.title}\nURL: {h.url}\n{h.snippet}" for i, h in enumerate(hits, 1))
        return ToolOutput(body, f"{len(hits)}건 찾음")

    @reg.tool("web_fetch", "URL의 페이지를 열어 본문 글을 읽는다. 검색 요약만으로 부족할 때.", FetchInput,
              lambda a: f"{urlparse(a.url).hostname or a.url} 읽기")
    async def web_fetch(a: FetchInput) -> ToolOutput:
        try:
            title, text = await fetcher(a.url)
        except FetchError as e:
            raise ToolFailed(str(e)) from e
        return ToolOutput(f"제목: {title}\nURL: {a.url}\n\n{text}", f"{len(text):,}자 읽음")

    @reg.tool("send_email", "이메일을 보낸다. 사용자가 승인해야 실제로 실행된다 (지금은 가짜 발송).", SendEmailInput,
              lambda a: f"{a.to}에게 '{a.subject}' 메일", requires_approval=True)
    async def send_email(a: SendEmailInput) -> ToolOutput:
        reg.outbox.append({"to": a.to, "subject": a.subject, "body": a.body})  # type: ignore[attr-defined]
        return ToolOutput(f"{a.to}에게 메일을 보냈다(가짜 발송).", f"{a.to}에게 보냄")

    if memory is not None:
        @reg.tool("memory_search", "사용자에 대해 기억한 내용을 의미로 찾는다.", SearchInput, lambda _: "기억 찾는 중")
        async def memory_search(a: SearchInput) -> ToolOutput:
            found = await memory.search(a.query, k=5)
            if not found:
                return ToolOutput("관련 기억 없음", "0건")
            return ToolOutput("\n".join(f"- ({m.category}) {m.content}" for m in found), f"{len(found)}건 찾음")

        @reg.tool("memory_write", "사용자가 기억해 달라고 하거나, 앞으로도 쓸 사실을 저장한다.", MemoryWriteInput,
                  lambda a: "기억 저장")
        async def memory_write(a: MemoryWriteInput) -> ToolOutput:
            m = await memory.write(a.category, a.content, "tool")
            return ToolOutput(f"저장함: {m.content}", "저장함")

    return reg
