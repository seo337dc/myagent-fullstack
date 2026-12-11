import asyncio

from tests.conftest import parse_sse


async def test_messages_pagination(client):
    r1 = (await client.get("/api/chat/messages")).json()
    assert len(r1["messages"]) == 30 and r1["next_cursor"]
    times = [m["created_at"] for m in r1["messages"]]
    assert times == sorted(times)  # 오래된 → 최신
    r2 = (await client.get("/api/chat/messages", params={"before": r1["next_cursor"]})).json()
    assert len(r2["messages"]) == 4 and r2["next_cursor"] is None
    assert r2["messages"][-1]["created_at"] < r1["messages"][0]["created_at"]


async def test_bad_cursor_and_limit(client):
    r = await client.get("/api/chat/messages", params={"before": "!!!"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    r = await client.get("/api/chat/messages", params={"limit": 99})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_empty_and_too_long(client):
    r = await client.post("/api/chat/stream", json={"text": "   "})
    assert r.status_code == 400 and r.json()["error"]["code"] == "MESSAGE_EMPTY"
    r = await client.post("/api/chat/stream", json={"text": "가" * 8001})
    assert r.json()["error"]["code"] == "MESSAGE_TOO_LONG"


async def test_weather_stream_order_and_saved(client):
    r = await client.post("/api/chat/stream", json={"text": "이번 주말 날씨 어때?"})
    assert r.status_code == 200
    mid = r.headers["x-message-id"]
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    assert names[0] == "tool_start" and names[1] == "tool_result"
    assert "text_delta" in names and names[-2] == "block" and names[-1] == "done"
    assert events[-2][1]["block"]["type"] == "table"
    # 저장 확인: 마지막 메시지가 완료된 답변
    last = (await client.get("/api/chat/messages")).json()["messages"][-1]
    assert last["id"] == mid and last["status"] == "complete"
    assert [b["type"] for b in last["blocks"]] == ["text", "table"]
    assert last["tool_calls"][0]["status"] == "success"


async def test_tool_failure_still_answers(client):
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "실패 테스트"})).text)
    assert events[1] == ("tool_result", events[1][1]) and events[1][1]["status"] == "error"
    assert events[-1][0] == "done"


async def test_llm_error(client):
    r = await client.post("/api/chat/stream", json={"text": "에러 내줘"})
    events = parse_sse(r.text)
    assert events[-1][0] == "error" and events[-1][1]["retryable"] is True
    last = (await client.get("/api/chat/messages")).json()["messages"][-1]
    assert last["status"] == "error"


async def test_max_iterations(client):
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "반복"})).text)
    assert [n for n, _ in events].count("tool_start") == 10
    assert events[-1][1]["code"] == "MAX_ITERATIONS"


async def test_stop_unknown_and_idempotent(client):
    r = await client.post("/api/chat/stop", json={"message_id": "nope"})
    assert r.status_code == 404
    r = await client.post("/api/chat/stream", json={"text": "안녕"})
    mid = r.headers["x-message-id"]
    r = await client.post("/api/chat/stop", json={"message_id": mid})
    assert r.status_code == 200 and r.json()["status"] == "complete"


async def test_stop_while_streaming_and_409(client):
    svc = client.app.state.chat_service
    svc.settings.fake_stream_delay = 0.02  # 천천히 흘려 중간에 멈출 수 있게
    started = await svc.start_stream("요약해줘 " + "가" * 10)
    gen = started.events
    await gen.__anext__()  # ping
    await gen.__anext__()  # 첫 text_delta
    # 스트리밍 중 새 메시지 → 409
    r = await client.post("/api/chat/stream", json={"text": "또"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "STREAM_IN_PROGRESS"
    r = await client.post("/api/chat/stop", json={"message_id": started.message_id})
    assert r.status_code == 202
    rest = "".join([c async for c in gen])
    assert '"status": "stopped"' in rest
    msg = await svc.repo.get(started.message_id)
    assert msg.status == "stopped"


async def test_history_survives_new_service(client):
    """저장소에 진짜로 남는지: 서비스(=서버)를 새로 만들어도 보이는지 (postgres에서만 의미 있음)."""
    r = await client.post("/api/chat/stream", json={"text": "주말 날씨"})
    mid = r.headers["x-message-id"]
    engine = client.app.state.engine
    if engine is None:
        return
    from app.config import Settings
    from app.deps import build_chat_service
    fresh = build_chat_service(Settings(fake_stream_delay=0), engine)
    page = await fresh.list_messages(None, 5)
    last = page.messages[-1]
    assert last.id == mid and last.status == "complete"
    assert [b.type for b in last.blocks] == ["text", "table"]
    assert last.tool_calls[0].name == "web_search" and last.tool_calls[0].duration_ms is not None
