"""F2 프로젝트 (S2-1): CRUD, 대화 분리, 지침 주입, 보관/삭제."""
from tests.conftest import parse_sse


async def _create(client, name="여행 계획", instructions=""):
    r = await client.post("/api/projects", json={"name": name, "instructions": instructions})
    assert r.status_code == 201, r.text
    return r.json()


async def test_crud(client):
    assert (await client.get("/api/projects")).json() == {"items": []}
    p = await _create(client, "  여행 계획  ", "항상 표로 정리")
    assert p["name"] == "여행 계획" and p["instructions"] == "항상 표로 정리" and p["archived"] is False
    assert (await client.get(f"/api/projects/{p['id']}")).json()["id"] == p["id"]

    r = await client.patch(f"/api/projects/{p['id']}", json={"name": "도쿄 여행"})
    assert r.status_code == 200 and r.json()["name"] == "도쿄 여행" and r.json()["instructions"] == "항상 표로 정리"
    assert [x["name"] for x in (await client.get("/api/projects")).json()["items"]] == ["도쿄 여행"]


async def test_validation_and_not_found(client):
    for body in ({"name": "   "}, {"name": "가" * 61}, {"name": "a", "instructions": "x" * 4001}, {}):
        r = await client.post("/api/projects", json=body)
        assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    for bad in ("nope", "00000000-0000-0000-0000-000000000000"):
        r = await client.get(f"/api/projects/{bad}")
        assert r.status_code == 404 and r.json()["error"]["code"] == "PROJECT_NOT_FOUND"
        assert (await client.patch(f"/api/projects/{bad}", json={"name": "x"})).status_code == 404
        assert (await client.delete(f"/api/projects/{bad}")).status_code == 404
        assert (await client.get(f"/api/projects/{bad}/messages")).status_code == 404
        assert (await client.post(f"/api/projects/{bad}/stream", json={"text": "hi"})).status_code == 404
    r = await client.get("/api/chat/messages", params={"project_id": "nope"})
    assert r.status_code == 404


async def test_threads_are_separate(client):
    p = await _create(client)
    assert (await client.get(f"/api/projects/{p['id']}/messages")).json()["messages"] == []
    r = await client.post(f"/api/projects/{p['id']}/stream", json={"text": "안녕 프로젝트"})
    assert r.status_code == 200 and parse_sse(r.text)[-1][0] == "done"

    page = (await client.get(f"/api/projects/{p['id']}/messages")).json()
    assert page["conversation_id"] == p["conversation_id"]
    assert [m["role"] for m in page["messages"]] == ["user", "assistant"]
    # 같은 내용을 chat API + project_id로도 볼 수 있다
    same = (await client.get("/api/chat/messages", params={"project_id": p["id"]})).json()
    assert [m["id"] for m in same["messages"]] == [m["id"] for m in page["messages"]]
    # 메인 대화에는 섞이지 않는다 (시드 34개 그대로)
    main = (await client.get("/api/chat/messages", params={"limit": 50})).json()
    assert main["conversation_id"] != p["conversation_id"] and len(main["messages"]) == 34
    assert all("프로젝트" not in (m["blocks"][0].get("text") or "") for m in main["messages"])


async def test_chat_stream_with_project_id(client):
    p = await _create(client)
    r = await client.post("/api/chat/stream", json={"text": "body로 보낸 질문", "project_id": p["id"]})
    assert r.status_code == 200
    msgs = (await client.get(f"/api/projects/{p['id']}/messages")).json()["messages"]
    assert msgs[0]["blocks"][0]["text"] == "body로 보낸 질문"


async def test_instructions_injected(client):
    llm = client.app.state.chat_service.llm
    seen: list = []
    original = llm.complete

    async def spy(messages, tools):
        seen.append(messages[0]["content"])
        return await original(messages, tools)

    llm.complete = spy
    p = await _create(client, "영어 공부", "답은 항상 영어 예문 하나를 포함")
    await client.post(f"/api/projects/{p['id']}/stream", json={"text": "hello"})
    assert "영어 공부" in seen[-1] and "답은 항상 영어 예문 하나를 포함" in seen[-1]
    await client.post("/api/chat/stream", json={"text": "hello main"})
    assert "영어 예문" not in seen[-1] and "프로젝트" not in seen[-1]


async def test_archive(client):
    p = await _create(client)
    await client.post(f"/api/projects/{p['id']}/stream", json={"text": "보관 전 질문"})
    r = await client.patch(f"/api/projects/{p['id']}", json={"archived": True})
    assert r.json()["archived"] is True
    assert (await client.get("/api/projects")).json()["items"] == []
    assert len((await client.get("/api/projects", params={"include_archived": True})).json()["items"]) == 1
    # 읽기는 되고 새 질문은 409
    assert len((await client.get(f"/api/projects/{p['id']}/messages")).json()["messages"]) == 2
    r = await client.post(f"/api/projects/{p['id']}/stream", json={"text": "보관 후 질문"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "PROJECT_ARCHIVED"
    r = await client.patch(f"/api/projects/{p['id']}", json={"archived": False})
    assert r.json()["archived"] is False
    assert (await client.post(f"/api/projects/{p['id']}/stream", json={"text": "복원 후"})).status_code == 200


async def test_list_order_by_recent_message(client):
    a = await _create(client, "A")
    b = await _create(client, "B")
    assert [x["name"] for x in (await client.get("/api/projects")).json()["items"]] == ["B", "A"]
    await client.post(f"/api/projects/{a['id']}/stream", json={"text": "A에 질문"})
    assert [x["name"] for x in (await client.get("/api/projects")).json()["items"]] == ["A", "B"]


async def test_delete_removes_thread(client):
    p = await _create(client)
    await client.post(f"/api/projects/{p['id']}/stream", json={"text": "지울 질문"})
    assert (await client.delete(f"/api/projects/{p['id']}")).status_code == 204
    assert (await client.get(f"/api/projects/{p['id']}")).status_code == 404
    assert (await client.get("/api/projects", params={"include_archived": True})).json()["items"] == []
    main = (await client.get("/api/chat/messages", params={"limit": 50})).json()
    assert len(main["messages"]) == 34
