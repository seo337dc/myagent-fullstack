"""F9 스킬 (S2-7): CRUD, 중복 이름, 유사도 자동 로드(프롬프트 주입), 끄기, skill_save 도구."""
from tests.conftest import parse_sse

REVIEW = {"name": "코드 리뷰 방식", "description": "코드 리뷰를 부탁받았을 때",
          "content": "1) 버그 2) 가독성 3) 테스트 순서로 짧게 지적한다."}


async def _make(client, **kw):
    r = await client.post("/api/skills", json={**REVIEW, **kw})
    assert r.status_code == 201, r.text
    return r.json()


def _spy(client):
    """LLM에 실제로 넘어간 첫 system 프롬프트를 모아 둔다."""
    llm = client.app.state.chat_service.llm
    seen: list[str] = []
    orig = llm.complete

    async def spy(messages, tools):
        seen.append(messages[0]["content"])
        return await orig(messages, tools)

    llm.complete = spy
    return seen


async def test_crud_and_duplicate_name(client):
    s = await _make(client)
    assert s["enabled"] is True and s["score"] is None
    dup = await client.post("/api/skills", json={**REVIEW, "name": "코드 리뷰 방식"})
    assert dup.status_code == 409
    assert (await client.post("/api/skills", json={**REVIEW, "name": "  "})).status_code == 422
    p = await client.patch(f"/api/skills/{s['id']}", json={"content": "새 방법", "enabled": False})
    assert p.json()["content"] == "새 방법" and p.json()["enabled"] is False
    assert (await client.patch(f"/api/skills/{s['id']}", json={})).status_code == 422
    assert [x["id"] for x in (await client.get("/api/skills")).json()["items"]] == [s["id"]]
    assert (await client.delete(f"/api/skills/{s['id']}")).status_code == 204
    assert (await client.delete(f"/api/skills/{s['id']}")).status_code == 404
    assert (await client.patch("/api/skills/nope", json={"enabled": True})).status_code == 404


async def test_relevant_skill_is_injected_and_disabled_is_not(client):
    s = await _make(client)
    seen = _spy(client)
    await client.post("/api/chat/stream", json={"text": "코드 리뷰를 부탁받았을 때 어떻게 해?"})
    assert "코드 리뷰 방식" in seen[0] and "버그 2) 가독성" in seen[0]
    await client.patch(f"/api/skills/{s['id']}", json={"enabled": False})
    seen.clear()
    await client.post("/api/chat/stream", json={"text": "코드 리뷰를 부탁받았을 때 어떻게 해?"})
    assert "코드 리뷰 방식" not in seen[0]


async def test_unrelated_question_gets_no_skill(client):
    await _make(client)
    seen = _spy(client)
    await client.post("/api/chat/stream", json={"text": "zzqq xxww"})
    assert "스킬 \"" not in seen[0]


async def test_skill_save_tool_creates_then_overwrites(client):
    r = await client.post("/api/chat/stream", json={"text": "주간 보고 작성법 스킬로 저장해줘"})
    events = parse_sse(r.text)
    assert dict(events)["tool_result"]["status"] == "success"
    items = (await client.get("/api/skills")).json()["items"]
    assert len(items) == 1 and items[0]["name"] == "주간 보고 작성법"
    await client.post("/api/chat/stream", json={"text": "주간 보고 작성법 스킬로 저장해줘 다시"})
    assert len((await client.get("/api/skills")).json()["items"]) == 1  # 같은 이름이면 덮어쓰기
