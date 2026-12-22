"""같은 테스트를 저장소 2종(memory, postgres)으로 각각 실행한다.
postgres는 TEST_DATABASE_URL이 있을 때만 (없으면 skip).
  TEST_DATABASE_URL=postgresql+asyncpg://myagent:myagent@localhost:5432/myagent_test uv run pytest
"""
import json
import os

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.config import Settings, settings
from app.db.session import make_engine
from app.deps import attach, build_services
from app.main import create_app

TEST_DB = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(params=["memory", "postgres"])
async def client(request, monkeypatch):
    monkeypatch.setattr(settings, "fake_tool_delay", 0)
    engine = None
    if request.param == "postgres":
        if not TEST_DB:
            pytest.skip("TEST_DATABASE_URL 없음")
        engine = make_engine(TEST_DB)
        async with engine.begin() as conn:  # 매 테스트 깨끗하게
            await conn.execute(text("TRUNCATE users, conversations, projects, messages, tool_calls, memories, approvals, scheduled_tasks, task_runs, skills, pages, panels CASCADE"))
    app = create_app()
    attach(app, build_services(Settings(fake_stream_delay=0, seed_messages=True, openai_api_key=None, gemini_api_key=None,
                                        embedding_provider="fake",
                                        llm_provider="fake"), engine), engine)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.app = app  # type: ignore[attr-defined]
        yield c
    if engine is not None:
        await engine.dispose()


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for chunk in body.strip().split("\n\n"):
        lines = [l for l in chunk.split("\n") if not l.startswith(":")]
        if not lines:
            continue
        name = next(l[7:] for l in lines if l.startswith("event: "))
        data = json.loads(next(l[6:] for l in lines if l.startswith("data: ")))
        events.append((name, data))
    return events
