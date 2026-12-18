"""F8 예약 작업 (S2-5): CRUD, 시각 계산, 실행 결과가 대화에 남는지, 일시정지/재개, 예약 도구."""
from datetime import UTC, datetime, timedelta

from app.schemas.tasks import ScheduledTask
from app.services.schedule import next_after
from tests.conftest import parse_sse

T0 = datetime(2026, 12, 18, 3, 0, tzinfo=UTC)  # 12:00 KST


class Clock:
    def __init__(self):
        self.now = datetime.now(UTC).replace(microsecond=0)  # 실제 현재 기준 (고정 시각이면 시간이 지나 메시지 순서가 뒤집힘)

    def __call__(self):
        return self.now


def _use_clock(client) -> Clock:
    clock = Clock()
    client.app.state.task_service.clock = clock
    return clock


def _task(**kw) -> ScheduledTask:
    base = dict(id="x", name="n", prompt="p", schedule_type="daily", status="active", conversation_id="c",
                created_at=T0, updated_at=T0)
    return ScheduledTask(**{**base, **kw})


def test_next_after_daily_interval_once():
    d = _task(schedule_type="daily", daily_time="09:00")
    assert next_after(d, T0) == datetime(2026, 12, 19, 0, 0, tzinfo=UTC)  # 오늘 09:00 KST는 지남 → 내일
    assert next_after(_task(schedule_type="daily", daily_time="13:30"), T0) == datetime(2026, 12, 18, 4, 30, tzinfo=UTC)
    assert next_after(_task(schedule_type="interval", interval_minutes=30), T0) == T0 + timedelta(minutes=30)
    once = _task(schedule_type="once", run_at=T0 + timedelta(hours=1))
    assert next_after(once, T0) == T0 + timedelta(hours=1) and next_after(once, T0 + timedelta(hours=2)) is None


async def _create(client, **kw):
    body = {"name": "날씨 브리핑", "prompt": "서울 날씨 알려줘", "schedule_type": "interval", "interval_minutes": 30, **kw}
    r = await client.post("/api/tasks", json=body)
    assert r.status_code == 201, r.text
    return r.json()


async def test_create_validate_list_delete(client):
    clock = _use_clock(client)
    t = await _create(client)
    assert t["status"] == "active" and t["project_id"] is None
    assert datetime.fromisoformat(t["next_run_at"]) == clock.now + timedelta(minutes=30)
    bad = await client.post("/api/tasks", json={"name": "a", "prompt": "b", "schedule_type": "daily"})
    assert bad.status_code == 422
    past = await client.post("/api/tasks", json={"name": "a", "prompt": "b", "schedule_type": "once",
                                                  "run_at": (clock.now - timedelta(minutes=1)).isoformat()})
    assert past.status_code == 422
    assert [x["id"] for x in (await client.get("/api/tasks")).json()["items"]] == [t["id"]]
    assert (await client.delete(f"/api/tasks/{t['id']}")).status_code == 204
    assert (await client.get(f"/api/tasks/{t['id']}")).status_code == 404


async def test_run_due_saves_result_message_and_reschedules(client):
    clock = _use_clock(client)
    t = await _create(client)
    svc = client.app.state.task_service
    assert await svc.run_due() == []  # 아직 시각 전
    clock.now += timedelta(minutes=31)
    runs = await svc.run_due()
    assert len(runs) == 1 and runs[0].status == "success"
    msgs = (await client.get("/api/chat/messages", params={"limit": 50})).json()["messages"]
    last = msgs[-1]
    assert last["id"] == runs[0].message_id and last["role"] == "assistant"
    assert "예약 작업" in last["blocks"][0]["text"] and any(b["type"] == "table" for b in last["blocks"])
    after = (await client.get(f"/api/tasks/{t['id']}")).json()
    assert after["last_run_at"] and datetime.fromisoformat(after["next_run_at"]) == clock.now + timedelta(minutes=30)
    assert await svc.run_due() == []  # 같은 시각에 다시 실행되지 않음
    got = (await client.get(f"/api/tasks/{t['id']}/runs")).json()["items"]
    assert len(got) == 1 and got[0]["status"] == "success" and got[0]["summary"]


async def test_missed_runs_execute_once(client):
    clock = _use_clock(client)
    await _create(client, interval_minutes=10)
    clock.now += timedelta(hours=5)  # 서버가 꺼져 있던 시간
    assert len(await client.app.state.task_service.run_due()) == 1


async def test_once_finishes_as_done(client):
    clock = _use_clock(client)
    t = await _create(client, schedule_type="once", run_at=(clock.now + timedelta(minutes=5)).isoformat(),
                      interval_minutes=None)
    clock.now += timedelta(minutes=6)
    await client.app.state.task_service.run_due()
    after = (await client.get(f"/api/tasks/{t['id']}")).json()
    assert after["status"] == "done" and after["next_run_at"] is None
    assert await client.app.state.task_service.run_due() == []


async def test_pause_resume(client):
    clock = _use_clock(client)
    t = await _create(client)
    p = (await client.patch(f"/api/tasks/{t['id']}", json={"status": "paused"})).json()
    assert p["status"] == "paused" and p["next_run_at"] is None
    clock.now += timedelta(hours=2)
    assert await client.app.state.task_service.run_due() == []  # 정지 중엔 안 돎
    r = (await client.patch(f"/api/tasks/{t['id']}", json={"status": "active"})).json()
    assert datetime.fromisoformat(r["next_run_at"]) == clock.now + timedelta(minutes=30)  # 밀린 건 건너뜀


async def test_run_now_keeps_schedule(client):
    _use_clock(client)
    t = await _create(client)
    run = (await client.post(f"/api/tasks/{t['id']}/run")).json()
    assert run["status"] == "success"
    after = (await client.get(f"/api/tasks/{t['id']}")).json()
    assert after["next_run_at"] == t["next_run_at"] and after["last_run_at"]


async def test_project_target_and_cascade(client):
    clock = _use_clock(client)
    p = (await client.post("/api/projects", json={"name": "여행", "instructions": ""})).json()
    t = await _create(client, project_id=p["id"])
    assert t["project_id"] == p["id"] and t["conversation_id"] == p["conversation_id"]
    clock.now += timedelta(minutes=31)
    await client.app.state.task_service.run_due()
    msgs = (await client.get(f"/api/projects/{p['id']}/messages")).json()["messages"]
    assert len(msgs) == 1 and msgs[0]["role"] == "assistant"
    await client.delete(f"/api/projects/{p['id']}")
    assert (await client.get("/api/tasks")).json()["items"] == []


async def test_needs_approval_is_not_executed(client):
    _use_clock(client)
    t = await _create(client, prompt="friend@example.com 에게 메일 보내줘")
    run = (await client.post(f"/api/tasks/{t['id']}/run")).json()
    assert run["status"] == "needs_approval"
    assert client.app.state.chat_service.tools.outbox == []
    assert (await client.get("/api/approvals", params={"status": "pending"})).json()["items"] == []


async def test_schedule_create_tool_via_chat(client):
    _use_clock(client)
    r = await client.post("/api/chat/stream", json={"text": "매일 8시에 브리핑 해줘 예약"})
    events = parse_sse(r.text)
    assert [n for n, _ in events][:2] == ["tool_start", "tool_result"] and dict(events)["tool_result"]["status"] == "success"
    items = (await client.get("/api/tasks")).json()["items"]
    assert len(items) == 1 and items[0]["schedule_type"] == "daily" and items[0]["daily_time"] == "08:00"


async def test_no_nested_schedule_inside_task(client):
    _use_clock(client)
    t = await _create(client, prompt="30분마다 또 예약해줘")
    run = (await client.post(f"/api/tasks/{t['id']}/run")).json()
    assert run["status"] == "success"
    assert len((await client.get("/api/tasks")).json()["items"]) == 1
