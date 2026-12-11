"""4-7: 웹 검색·페이지 읽기 도구 + links 블록 (지어낸 URL 거절)."""
import httpx
import pytest

from app.agent.respond import parse_blocks
from app.llm.base import LLMResponse, ToolCall
from app.web.fetch import FetchError, fetch_page, html_to_text
from app.web.search import TavilySearcher
from tests.conftest import parse_sse


async def test_links_scenario(client):
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "파이썬 비동기 링크 찾아줘"})).text)
    blocks = [d["block"] for n, d in events if n == "block"]
    assert blocks and blocks[0]["type"] == "links"
    assert all(i["url"].startswith("https://example.com/") for i in blocks[0]["items"])


def test_parse_blocks_rejects_made_up_url():
    links = [{"type": "links", "items": [{"url": "https://made-up.com/x", "label": "x"}]}]
    blocks, err = parse_blocks(links, allowed_urls={"https://real.com/a"})
    assert blocks is None and "made-up.com" in err
    ok, err = parse_blocks([{"type": "links", "items": [{"url": "https://real.com/a/", "label": "a"}]}],
                           allowed_urls={"https://real.com/a"})
    assert ok and err is None
    bad, err = parse_blocks([{"type": "links", "items": [{"url": "javascript:alert(1)", "label": "a"}]}])
    assert bad is None


async def test_loop_sends_made_up_link_back_to_llm(client):
    """LLM이 검색 결과에 없는 링크를 쓰면 되돌려 보내고, 고친 답만 화면에 나온다."""
    turns = iter([
        LLMResponse(tool_calls=[ToolCall("c1", "web_search", {"query": "fastapi"})]),
        LLMResponse(tool_calls=[ToolCall("c2", "respond", {"blocks": [
            {"type": "links", "items": [{"url": "https://made-up.com", "label": "가짜"}]}]})]),
        LLMResponse(tool_calls=[ToolCall("c3", "respond", {"blocks": [
            {"type": "links", "items": [{"url": "https://example.com/search/1", "label": "진짜"}]}]})]),
    ])
    calls = []

    class Scripted:
        async def complete(self, messages, tools):
            calls.append(messages)
            return next(turns)

    client.app.state.chat_service.llm = Scripted()
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "fastapi 문서"})).text)
    block = next(d["block"] for n, d in events if n == "block")
    assert block["items"][0]["label"] == "진짜"
    assert calls[2][-1]["is_error"] is True


def test_html_to_text():
    title, text = html_to_text("<html><head><title>제목</title><style>x{}</style></head>"
                               "<body><nav>메뉴</nav><h1>본문</h1><p>첫 줄</p><script>bad()</script></body></html>")
    assert title == "제목" and "본문" in text and "첫 줄" in text
    assert "메뉴" not in text and "bad" not in text


async def test_fetch_blocks_private_network():
    for url in ["http://localhost:8000/health", "http://127.0.0.1/", "http://192.168.0.1/", "file:///etc/passwd"]:
        with pytest.raises(FetchError):
            await fetch_page(url)


async def test_fetch_with_mock_transport():
    def handler(req):
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"},
                              text="<title>T</title><p>안녕</p>")
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    title, text = await fetch_page("https://example.com", client=client, check=False)
    assert (title, text) == ("T", "안녕")


async def test_tavily_request_and_parse():
    seen = {}

    def handler(req):
        seen["auth"] = req.headers["authorization"]
        return httpx.Response(200, json={"results": [{"title": "A", "url": "https://a.com", "content": "요약"}]})

    s = TavilySearcher("tvly-test", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    hits = await s.search("q")
    assert seen["auth"] == "Bearer tvly-test" and hits[0].url == "https://a.com"
