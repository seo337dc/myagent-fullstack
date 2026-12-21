"""F6 승인 카드 (S2-3): 멈춤 → 카드 저장 → 승인/거절 → 도구 실행 여부 → 이어지는 답변."""
from tests.conftest import parse_sse


async def _ask(client, text="friend@example.com 에게 메일 보내줘"):
    r = await client.post("/api/chat/stream", json={"text": text})
    assert r.status_code == 200
    return parse_sse(r.text)


def _outbox(client):
    return client.app.state.chat_service.tools.outbox


async def test_pause_with_approval_card(client):
    events = await _ask(client)
    names = [n for n, _ in events]
    assert "approval_request" in names and names[-1] == "done"
    assert "tool_start" not in names  # 승인 전엔 도구가 실행되지 않음
    assert _outbox(client) == []
    block = dict(events)["approval_request"]["block"]
    assert block["type"] == "approval" and block["status"] == "pending" and block["tool"] == "send_email"
    assert block["details"]["to"] == "friend@example.com"

    # 새로고침해도 카드가 남아 있고, 승인 목록에 pending 1건
    msgs = (await client.get("/api/chat/messages")).json()["messages"]
    assert msgs[-1]["blocks"][-1]["approval_id"] == block["approval_id"]
    pending = (await client.get("/api/approvals", params={"status": "pending"})).json()["items"]
    assert [p["id"] for p in pending] == [block["approval_id"]]
    assert "context" not in pending[0]


async def test_approve_runs_tool_and_continues(client):
    block = dict(await _ask(client))["approval_request"]["block"]
    r = await client.post(f"/api/approvals/{block['approval_id']}", json={"decision": "approve"})
    assert r.status_code == 200 and r.headers["x-message-id"]
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    assert names[:2] == ["tool_start", "tool_result"] and names[-1] == "done"
    assert dict(events)["tool_result"]["status"] == "success"
    assert "메일을 보냈어요" in "".join(d["text"] for n, d in events if n == "text_delta")
    assert _outbox(client) == [{"to": "friend@example.com", "subject": "안녕하세요",
                                "body": "MyAgent가 대신 보낸 인사 메일이에요."}]
    a = (await client.get(f"/api/approvals/{block['approval_id']}")).json()
    assert a["status"] == "approved" and a["decided_at"]
    msgs = (await client.get("/api/chat/messages")).json()["messages"]
    card = next(b for m in msgs for b in m["blocks"] if b["type"] == "approval")
    assert card["status"] == "approved"  # 카드 상태도 저장됨


async def test_reject_skips_tool(client):
    block = dict(await _ask(client))["approval_request"]["block"]
    r = await client.post(f"/api/approvals/{block['approval_id']}", json={"decision": "reject"})
    events = parse_sse(r.text)
    assert "tool_start" not in [n for n, _ in events]
    assert "보내지 않았어요" in "".join(d["text"] for n, d in events if n == "text_delta")
    assert _outbox(client) == []
    assert (await client.get(f"/api/approvals/{block['approval_id']}")).json()["status"] == "rejected"


async def test_double_decision_and_errors(client):
    block = dict(await _ask(client))["approval_request"]["block"]
    url = f"/api/approvals/{block['approval_id']}"
    assert (await client.post(url, json={"decision": "approve"})).status_code == 200
    r = await client.post(url, json={"decision": "approve"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "APPROVAL_ALREADY_DECIDED"
    assert len(_outbox(client)) == 1  # 두 번 보내지 않음
    for bad in ("nope", "00000000-0000-0000-0000-000000000000"):
        r = await client.post(f"/api/approvals/{bad}", json={"decision": "approve"})
        assert r.status_code == 404 and r.json()["error"]["code"] == "APPROVAL_NOT_FOUND"
        assert (await client.get(f"/api/approvals/{bad}")).status_code == 404
    r = await client.post(url, json={"decision": "maybe"})
    assert r.status_code == 422


async def test_approval_in_project_thread(client):
    p = (await client.post("/api/projects", json={"name": "메일"})).json()
    r = await client.post(f"/api/projects/{p['id']}/stream", json={"text": "a@b.co 메일 보내줘"})
    block = dict(parse_sse(r.text))["approval_request"]["block"]
    r = await client.post(f"/api/approvals/{block['approval_id']}", json={"decision": "approve"})
    assert parse_sse(r.text)[-1][0] == "done"
    msgs = (await client.get(f"/api/projects/{p['id']}/messages")).json()["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "assistant"]  # 승인 뒤 답변은 같은 프로젝트 대화에
    assert _outbox(client)[0]["to"] == "a@b.co"


async def test_expired_approval_cannot_be_decided(client, monkeypatch):
    """F6: 24시간(approval_ttl_hours) 지난 요청은 expired — 승인해도 도구가 실행되지 않는다."""
    block = dict(await _ask(client))["approval_request"]["block"]
    aid = block["approval_id"]
    monkeypatch.setattr(client.app.state.chat_service.settings, "approval_ttl_hours", 0)
    r = await client.post(f"/api/approvals/{aid}", json={"decision": "approve"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "APPROVAL_EXPIRED"
    assert _outbox(client) == []
    assert (await client.get(f"/api/approvals/{aid}")).json()["status"] == "expired"
    msgs = (await client.get("/api/chat/messages")).json()["messages"]
    assert next(b for m in msgs for b in m["blocks"] if b["type"] == "approval")["status"] == "expired"
    assert (await client.get("/api/approvals", params={"status": "pending"})).json()["items"] == []


async def test_fresh_approval_not_expired(client):
    block = dict(await _ask(client))["approval_request"]["block"]
    assert (await client.get(f"/api/approvals/{block['approval_id']}")).json()["status"] == "pending"
