"""F3 기억: A5~A7, 자동 추출(FC2), memory_write/search 도구, 대화에 기억 주입."""
import asyncio

from tests.conftest import parse_sse


async def _chat(client, text):
    r = await client.post("/api/chat/stream", json={"text": text})
    await asyncio.gather(*client.app.state.chat_service.background)  # 뒤에서 도는 기억 추출 기다리기
    return parse_sse(r.text)


async def test_empty_list(client):
    body = (await client.get("/api/memories")).json()
    assert body["items"] == [] and body["counts"] == {"profile": 0, "preference": 0, "person": 0, "ongoing": 0}


async def test_auto_extract_after_reply(client):
    await _chat(client, "내 이름은 동찬이야")
    await _chat(client, "민트초코를 좋아해")
    await _chat(client, "오늘 날씨 어때?")  # 질문은 저장 안 함
    body = (await client.get("/api/memories")).json()
    assert [m["content"] for m in body["items"]] == ["좋아하는 것: 민트초코", "이름은 동찬"]  # 최신순
    assert body["counts"]["profile"] == 1 and body["counts"]["preference"] == 1
    assert all(m["source"] == "auto" for m in body["items"])


async def test_dedupe_updates_instead_of_duplicate(client):
    await _chat(client, "민트초코를 좋아해")
    await _chat(client, "민트초코를 좋아해요")
    body = (await client.get("/api/memories")).json()
    assert len(body["items"]) == 1


async def test_memory_write_tool_and_search_tool(client):
    events = await _chat(client, "기억해줘 회의는 오전보다 오후가 좋아")
    assert [d["name"] for n, d in events if n == "tool_start"] == ["memory_write"]
    items = (await client.get("/api/memories")).json()["items"]
    assert items[0]["source"] == "tool" and "오후" in items[0]["content"]

    events = await _chat(client, "회의는 오후가 좋다고 한 기억 있어?")
    text = "".join(d["text"] for n, d in events if n == "text_delta")
    assert "오후" in text


async def test_filter_search_patch_delete(client):
    await _chat(client, "내 이름은 동찬이야")
    await _chat(client, "땅콩 알레르기 있어")
    await _chat(client, "오이 싫어")

    prefs = (await client.get("/api/memories", params={"category": "preference"})).json()["items"]
    assert [m["content"] for m in prefs] == ["싫어하는 것: 오이"]

    found = (await client.get("/api/memories", params={"q": "땅콩 알레르기"})).json()["items"]
    assert found[0]["content"] == "땅콩 알레르기가 있음" and 0 < found[0]["score"] <= 1

    mid = prefs[0]["id"]
    r = await client.patch(f"/api/memories/{mid}", json={"content": "싫어하는 것: 오이, 당근"})
    assert r.status_code == 200 and r.json()["source"] == "manual"
    assert r.json()["updated_at"] >= r.json()["created_at"]
    assert (await client.patch(f"/api/memories/{mid}", json={"content": "  "})).status_code == 422
    assert (await client.patch(f"/api/memories/{mid}", json={})).status_code == 422

    assert (await client.delete(f"/api/memories/{mid}")).status_code == 204
    assert (await client.delete(f"/api/memories/{mid}")).status_code == 404
    assert (await client.patch("/api/memories/nope", json={"category": "person"})).status_code == 404


async def test_pagination(client):
    svc = client.app.state.memory_service
    for i in range(5):
        await svc.write("ongoing", f"진행 중인 일 번호 {i} " + "가나다라마바사"[i] * 5, "manual")
    p1 = (await client.get("/api/memories", params={"limit": 3})).json()
    assert len(p1["items"]) == 3 and p1["next_cursor"]
    p2 = (await client.get("/api/memories", params={"limit": 3, "before": p1["next_cursor"]})).json()
    assert len(p2["items"]) == 2 and p2["next_cursor"] is None


async def test_memories_injected_into_prompt(client):
    await _chat(client, "땅콩 알레르기 있어")
    seen = {}
    svc = client.app.state.chat_service
    real = svc.llm.complete

    async def spy(messages, tools):
        seen.setdefault("system", messages[0]["content"])
        return await real(messages, tools)

    svc.llm.complete = spy
    await _chat(client, "땅콩 알레르기 있어도 먹을 간식 추천해줘?")
    assert "땅콩 알레르기가 있음" in seen["system"]
