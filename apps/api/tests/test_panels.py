"""F11 Home 패널 (S3-2): CRUD·검증, 스케줄러 tick으로 첫 값·주기 갱신, 실패 시 이전 값 유지, panel_create 도구."""
from datetime import UTC, datetime, timedelta

from app.services.task_service import IN_TASK, Scheduler
from tests.conftest import parse_sse


class Clock:
    def __init__(self):
        self.now = datetime.now(UTC).replace(microsecond=0)

    def __call__(self):
        return self.now


def _use_clock(client) -> Clock:
    clock = Clock()
    client.app.state.panel_service.clock = clock
    return clock


async def _create(client, **kw):
    r = await client.post("/api/panels", json={"title": "서울 날씨", "prompt": "서울 날씨", "refresh_minutes": 30, **kw})
    assert r.status_code == 201, r.text
    return r.json()


async def test_create_validate_update_delete(client):
    clock = _use_clock(client)
    p = await _create(client)
    assert p["status"] == "pending" and p["blocks"] == [] and p["refresh_minutes"] == 30
    assert datetime.fromisoformat(p["next_refresh_at"]) == clock.now  # 첫 값은 바로 다음 tick
    for bad in ({"title": "a", "prompt": "b", "refresh_minutes": 5}, {"title": " ", "prompt": "b"},
                {"title": "a", "prompt": "b", "refresh_minutes": 2000}):
        assert (await client.post("/api/panels", json=bad)).status_code == 422
    r = await client.patch(f"/api/panels/{p['id']}", json={"title": "날씨", "refresh_minutes": None})
    assert r.status_code == 200 and r.json()["title"] == "날씨" and r.json()["refresh_minutes"] is None
    assert [x["id"] for x in (await client.get("/api/panels")).json()["items"]] == [p["id"]]
    assert (await client.delete(f"/api/panels/{p['id']}")).status_code == 204
    assert (await client.get(f"/api/panels/{p['id']}")).status_code == 404
    assert (await client.delete(f"/api/panels/{p['id']}")).status_code == 404
    assert (await client.get("/api/panels/not-a-uuid")).status_code == 404


async def test_scheduler_fills_then_refreshes_on_interval(client):
    svc = client.app.state.panel_service
    clock = _use_clock(client)
    p = await _create(client)
    sched = Scheduler(client.app.state.task_service, extra=[svc.refresh_due])  # 2단계 스케줄러 재사용
    await sched.tick_once()
    got = (await client.get(f"/api/panels/{p['id']}")).json()
    assert got["status"] == "ok" and got["error"] is None
    assert [b["type"] for b in got["blocks"]] == ["text", "table"]  # 가짜 LLM 날씨 → 글 + 표
    assert datetime.fromisoformat(got["next_refresh_at"]) == clock.now + timedelta(minutes=30)
    first = got["last_refreshed_at"]

    assert await svc.refresh_due() == []  # 아직 시각 전
    clock.now += timedelta(minutes=31)
    assert [x.id for x in await svc.refresh_due()] == [p["id"]]
    got = (await client.get(f"/api/panels/{p['id']}")).json()
    assert got["last_refreshed_at"] != first
    # 대화에는 아무것도 남지 않는다 (예약 작업과 다른 점)
    msgs = (await client.get("/api/chat/messages")).json()["messages"]
    assert not any("서울 주말 날씨" in str(m["blocks"]) for m in msgs)


async def test_manual_refresh_and_error_keeps_last_value(client):
    _use_clock(client)
    p = await _create(client, refresh_minutes=None)
    r = await client.post(f"/api/panels/{p['id']}/refresh")
    assert r.status_code == 200 and r.json()["status"] == "ok" and r.json()["next_refresh_at"] is None
    ok_blocks = r.json()["blocks"]
    # 질문을 LLM 오류가 나는 것으로 바꾸면 → error, 이전 값 유지
    await client.patch(f"/api/panels/{p['id']}", json={"prompt": "에러 나는 질문"})
    r = await client.post(f"/api/panels/{p['id']}/refresh")
    body = r.json()
    assert body["status"] == "error" and body["error"] and body["blocks"] == ok_blocks
    assert (await client.post("/api/panels/00000000-0000-0000-0000-000000000000/refresh")).status_code == 404


async def test_approval_tool_not_run_in_panel(client):
    _use_clock(client)
    p = await _create(client, prompt="test@example.com 에게 메일 보내 줘", refresh_minutes=None)
    body = (await client.post(f"/api/panels/{p['id']}/refresh")).json()
    assert body["status"] == "error" and "승인" in body["error"]
    assert client.app.state.chat_service.tools.outbox == []


async def test_panel_create_tool_from_chat(client):
    r = await client.post("/api/chat/stream", json={"text": "홈에 서울 날씨 패널 30분마다 만들어 줘"})
    events = parse_sse(r.text)
    assert ("tool_start", "panel_create") in [(n, d.get("name")) for n, d in events]
    assert next(d for n, d in events if n == "tool_result")["status"] == "success"
    items = (await client.get("/api/panels")).json()["items"]
    assert len(items) == 1 and items[0]["title"] == "서울 날씨" and items[0]["refresh_minutes"] == 30

    # 패널 갱신·예약 실행 안에서는 새 패널을 못 만든다 (무한 증식 방지)
    token = IN_TASK.set(True)
    try:
        ok, out = await client.app.state.chat_service.tools.run(
            "panel_create", {"title": "x", "prompt": "y", "refresh_minutes": None})
    finally:
        IN_TASK.reset(token)
    assert ok is False and "만들 수 없" in out.content


async def test_panel_limit(client):
    for i in range(12):
        await _create(client, title=f"p{i}")
    r = await client.post("/api/panels", json={"title": "13", "prompt": "x"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "PANEL_LIMIT"
