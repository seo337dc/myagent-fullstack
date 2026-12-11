"""웹 검색. TAVILY_API_KEY가 있으면 Tavily, 없으면 가짜 결과(예시 도메인)."""
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass
class SearchHit:
    title: str
    url: str
    snippet: str


class SearchError(Exception):
    pass


class WebSearcher(Protocol):
    async def search(self, query: str, max_results: int = 5) -> list[SearchHit]: ...


class TavilySearcher:
    URL = "https://api.tavily.com/search"

    def __init__(self, api_key: str, client: httpx.AsyncClient | None = None):
        self.api_key = api_key
        self.client = client or httpx.AsyncClient(timeout=15)

    async def search(self, query: str, max_results: int = 5) -> list[SearchHit]:
        try:
            r = await self.client.post(self.URL, headers={"Authorization": f"Bearer {self.api_key}"},
                                       json={"query": query, "max_results": max_results, "search_depth": "basic"})
        except httpx.HTTPError as e:
            raise SearchError(f"검색 서버 연결 실패 ({type(e).__name__})") from e
        if r.status_code != 200:
            raise SearchError(f"검색 실패 (HTTP {r.status_code})")
        return [SearchHit(h.get("title", ""), h["url"], (h.get("content") or "")[:500])
                for h in r.json().get("results", []) if h.get("url")]


class FakeSearcher:
    async def search(self, query: str, max_results: int = 5) -> list[SearchHit]:
        if "실패" in query:
            raise SearchError("검색 서버 응답 없음")
        if "날씨" in query:
            return [SearchHit("서울 주말 예보", "https://weather.example.com/seoul",
                              "토 맑음 3~11도 / 일 흐리고 비 5~9도 (가짜 결과)")]
        return [SearchHit(f"{query} 소개 (가짜 결과 {i})", f"https://example.com/search/{i}",
                          f"'{query}'에 대한 가짜 검색 결과 {i}") for i in range(1, min(max_results, 3) + 1)]


def build_searcher(settings) -> WebSearcher:
    return TavilySearcher(settings.tavily_api_key) if settings.tavily_api_key else FakeSearcher()
