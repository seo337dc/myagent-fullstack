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
