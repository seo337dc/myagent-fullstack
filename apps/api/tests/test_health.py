async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_health_db_mode(client):
    body = (await client.get("/health")).json()
    expected = "ok" if client.app.state.engine is not None else "skipped"
    assert body["db"] == expected
