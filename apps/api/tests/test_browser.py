"""F10 브라우저 에이전트 골격 (S3-3): 진행 이벤트, 결제는 F6 승인, 드라이버 폴백."""
import pytest

from app.browser.driver import BrowserUnavailable
from app.browser.factory import build_browser
from app.browser.fake import FakeBrowserDriver
from app.browser.playwright_driver import PlaywrightBrowserDriver
from app.config import Settings
from tests.conftest import parse_sse


def _driver(client):
    return client.app.state.chat_service.tools.browser


async def test_browser_task_streams_progress(client):
    r = await client.post("/api/chat/stream", json={"text": "브라우저로 https://example.com 열어서 제목 확인해 줘"})
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    prog = [d for n, d in events if n == "browser_progress"]
    assert [p["step"] for p in prog] == [1, 2, 3, 4] and prog[-1]["kind"] == "done"
    tool_id = next(d["id"] for n, d in events if n == "tool_start")
    assert all(p["id"] == tool_id for p in prog)  # 진행 카드와 같은 id
    # 진행 이벤트는 결과보다 먼저, 승인 카드는 안 뜸
    assert names.index("browser_progress") < names.index("tool_result") and "approval_request" not in names
    assert names[-1] == "done"
    assert _driver(client).paid == []
    # 저장은 안 함: 새로고침 뒤에도 메시지는 정상
    assert (await client.get("/api/chat/messages")).status_code == 200


async def test_browser_payment_needs_approval(client):
    r = await client.post("/api/chat/stream", json={"text": "브라우저로 https://shop.example.com 에서 상품 결제해 줘"})
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    assert [d["kind"] for n, d in events if n == "browser_progress"][-1] == "payment"
    card = dict(events)["approval_request"]["block"]
    assert card["tool"] == "browser_pay" and card["details"]["amount"] == "12000"
    assert _driver(client).paid == []  # 승인 전에는 결제 안 됨

    r = await client.post(f"/api/approvals/{card['approval_id']}", json={"decision": "approve"})
    assert "결제까지 끝냈어요" in "".join(d["text"] for n, d in parse_sse(r.text) if n == "text_delta")
    assert _driver(client).paid == [("example.com", 12000)]


async def test_browser_payment_rejected(client):
    r = await client.post("/api/chat/stream", json={"text": "브라우저로 https://shop.example.com 상품 구매해 줘"})
    card = dict(parse_sse(r.text))["approval_request"]["block"]
    r = await client.post(f"/api/approvals/{card['approval_id']}", json={"decision": "reject"})
    assert "결제는 하지 않았어요" in "".join(d["text"] for n, d in parse_sse(r.text) if n == "text_delta")
    assert _driver(client).paid == []


async def test_browser_task_rejects_non_http(client):
    ok, out = await client.app.state.chat_service.tools.run("browser_task", {"goal": "x", "start_url": "file:///etc/passwd"})
    assert ok is False and "입력 오류" in out.content


def test_driver_fallback(monkeypatch):
    assert isinstance(build_browser(Settings()), FakeBrowserDriver)
    try:
        import playwright  # noqa: F401
        pytest.skip("playwright 설치됨")
    except ImportError:
        pass
    assert isinstance(build_browser(Settings(browser_driver="playwright")), FakeBrowserDriver)  # 미설치 → 가짜로 폴백
    with pytest.raises(BrowserUnavailable):
        PlaywrightBrowserDriver()
