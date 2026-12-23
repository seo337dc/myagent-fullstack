"""앱 진입점: 앱 생성 → CORS → 오류 형식 → 라우터 등록.

실행: uv run fastapi dev app/main.py  →  http://localhost:8000/docs (Swagger)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.deps import close_state, init_state
from app.errors import register_error_handlers
from app.routers import approvals, chat, health, memories, pages, panels, projects, skills, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_state(app, settings)  # DB 연결 풀 열기 (DATABASE_URL 있을 때)
    yield
    await close_state(app)  # 닫기


def create_app() -> FastAPI:
    app = FastAPI(title="MyAgent API", version=settings.app_version, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
        # 중요: 이게 없으면 브라우저 fetch가 다른 출처(3000→8000)의 커스텀 헤더를 못 읽는다
        expose_headers=["X-Message-Id", "X-User-Message-Id"],
    )
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(memories.router)
    app.include_router(projects.router)
    app.include_router(approvals.router)
    app.include_router(tasks.router)
    app.include_router(skills.router)
    app.include_router(pages.router)
    app.include_router(panels.router)
    return app


app = create_app()
