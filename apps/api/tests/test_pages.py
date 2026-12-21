"""F12 페이지 (S3-1): HTML 정리, page_create 도구 → page 블록 카드, /api/pages 목록·조회·HTML·삭제."""
from app.pages.sanitize import sanitize_html
from tests.conftest import parse_sse


def test_sanitize_removes_dangerous_parts():
    raw = ("<h1 onclick=\"x()\">제목</h1><script>alert(1)</script><iframe src='https://e.com'>x</iframe>"
           "<a href='javascript:alert(1)'>나쁜 링크</a><a href='https://ok.com'>좋은 링크</a>"
           "<img src='data:image/png;base64,AAAA' onerror='x()'><img src='data:text/html,<b>'>"
           "<form action='https://evil'><input name='pw'>폼 글</form><meta http-equiv='refresh' content='0;url=x'>"
           "<div style='width:expression(alert(1))'>s</div><style>@import url(x); p{color:red}</style><!-- c -->")
    html, removed = sanitize_html(raw)
    for bad in ("<script", "alert(1)</", "<iframe", "javascript:", "onclick", "onerror", "<form", "<input",
                "<meta", "expression(", "@import", "data:text", "<!--"):
        assert bad not in html, bad
    for good in ("<h1>제목</h1>", "https://ok.com", "data:image/png", "폼 글", "p{color:red}"):
        assert good in html, good
    assert removed >= 10


async def test_page_create_tool_adds_page_block(client):
    r = await client.post("/api/chat/stream", json={"text": "제주 여행 계획 페이지 만들어 줘"})
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    assert ("tool_start", "page_create") in [(n, d.get("name")) for n, d in events]
    block = next(d["block"] for n, d in events if n == "block" and d["block"]["type"] == "page")
    assert block["url"] == f"/p/{block['page_id']}" and "제주 여행 계획" in block["title"]
    assert names[-1] == "done"

    # 저장된 메시지에도 카드가 남는다
    msgs = (await client.get("/api/chat/messages")).json()["messages"]
    assert any(b["type"] == "page" for b in msgs[-1]["blocks"])

    # 목록(HTML 제외) → 한 개(정리된 HTML) → HTML 응답(CSP)
    items = (await client.get("/api/pages")).json()["items"]
    assert [p["id"] for p in items] == [block["page_id"]] and "html" not in items[0]
    page = (await client.get(f"/api/pages/{block['page_id']}")).json()
    assert "<h1>" in page["html"] and "<script" not in page["html"] and "<meta" not in page["html"]
    assert page["is_public"] is False
    assert (await client.get(f"/api/pages/{block['page_id']}/html")).status_code == 404  # 기본 비공개
    up = await client.patch(f"/api/pages/{block['page_id']}", json={"is_public": True})
    assert up.status_code == 200 and up.json()["is_public"] is True
    raw = await client.get(f"/api/pages/{block['page_id']}/html")
    assert raw.status_code == 200 and raw.headers["content-type"].startswith("text/html")
    assert "sandbox" in raw.headers["content-security-policy"]

    off = await client.patch(f"/api/pages/{block['page_id']}", json={"is_public": False})
    assert off.json()["is_public"] is False
    assert (await client.get(f"/api/pages/{block['page_id']}/html")).status_code == 404
    assert (await client.patch("/api/pages/not-a-uuid", json={"is_public": True})).status_code == 404
    assert (await client.patch(f"/api/pages/{block['page_id']}", json={})).status_code == 422
    assert (await client.delete(f"/api/pages/{block['page_id']}")).status_code == 204
    assert (await client.get(f"/api/pages/{block['page_id']}")).status_code == 404
    assert (await client.delete(f"/api/pages/{block['page_id']}")).status_code == 404
    assert (await client.get("/api/pages/not-a-uuid")).status_code == 404


async def test_page_tool_rejects_empty_after_sanitize(client):
    reg = client.app.state.chat_service.tools
    ok, out = await reg.run("page_create", {"title": "빈 페이지", "html": "<script>x()</script>"})
    assert ok is False and "비었" in out.content
    ok, out = await reg.run("page_create", {"title": "정상", "html": "<p>안녕<script>x()</script></p>"})
    assert ok is True and "1개 정리" in out.summary and out.blocks[0].type == "page"
