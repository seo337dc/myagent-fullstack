"""의존성 주입(DI). 서버 시작 때 한 번 만든 객체를 app.state에 두고, 라우터는 Depends로 꺼내 쓴다.
프론트로 치면 Context Provider + useContext. 테스트에선 다른 구현으로 바꿔 끼운다.

  DATABASE_URL 있음 → Postgres 저장소 / 없음 → 메모리 저장소
  LLM_PROVIDER + 키 → 실제 LLM / 없음 → 가짜 LLM (+ 규칙 기반 기억 추출)
  OPENAI_API_KEY → 실제 임베딩 / 없음 → 가짜 임베딩
  TAVILY_API_KEY → 실제 웹 검색 / 없음 → 가짜 검색 결과
  프로젝트(F2) 저장소도 DATABASE_URL을 따른다
"""
from dataclasses import dataclass

from fastapi import FastAPI, Request
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.db.session import make_engine, make_sessionmaker
from app.llm.factory import build_llm
from app.llm.fake import FakeLLM
from app.memory.embedder import build_embedder
from app.memory.extractor import LLMExtractor, RuleExtractor
from app.repositories.approval_repo import InMemoryApprovalRepository
from app.repositories.memory_repo import InMemoryMemoryRepository
from app.repositories.message_repo import InMemoryMessageRepository
from app.repositories.pg_approval_repo import PostgresApprovalRepository
from app.repositories.pg_memory_repo import PostgresMemoryRepository
from app.repositories.pg_message_repo import PostgresMessageRepository
from app.repositories.pg_project_repo import PostgresProjectRepository
from app.repositories.project_repo import InMemoryProjectRepository
from app.services.chat_service import ChatService
from app.services.memory_service import MemoryService
from app.services.project_service import ProjectService
from app.services.stream_registry import StreamRegistry
from app.tools.builtin import build_registry
from app.web.search import build_searcher


@dataclass
class Services:
    chat: ChatService
    memory: MemoryService
    projects: ProjectService


def build_services(settings: Settings, engine: AsyncEngine | None = None) -> Services:
    if engine is not None:
        sessions = make_sessionmaker(engine)
        msg_repo = PostgresMessageRepository(sessions, seed=settings.seed_messages)
        mem_repo = PostgresMemoryRepository(sessions)
        proj_repo = PostgresProjectRepository(sessions)
        appr_repo = PostgresApprovalRepository(sessions)
    else:
        msg_repo = InMemoryMessageRepository(seed=settings.seed_messages)
        mem_repo = InMemoryMemoryRepository()
        proj_repo = InMemoryProjectRepository()
        appr_repo = InMemoryApprovalRepository()
    projects = ProjectService(proj_repo, msg_repo)
    llm = build_llm(settings)
    extractor = RuleExtractor() if isinstance(llm, FakeLLM) else LLMExtractor(llm)
    memory = MemoryService(mem_repo, build_embedder(settings), extractor, settings)
    chat = ChatService(repo=msg_repo, llm=llm, tools=build_registry(memory, build_searcher(settings)), streams=StreamRegistry(),
                       settings=settings, memory=memory, projects=projects, approvals=appr_repo)
    return Services(chat=chat, memory=memory, projects=projects)


def build_chat_service(settings: Settings, engine: AsyncEngine | None = None) -> ChatService:
    return build_services(settings, engine).chat


def attach(app: FastAPI, services: Services, engine: AsyncEngine | None) -> None:
    app.state.engine = engine
    app.state.chat_service = services.chat
    app.state.memory_service = services.memory
    app.state.project_service = services.projects


async def init_state(app: FastAPI, settings: Settings) -> None:
    engine = make_engine(settings.database_url) if settings.database_url else None
    attach(app, build_services(settings, engine), engine)
    if engine is not None:
        try:
            await app.state.chat_service.repo.mark_interrupted()
        except Exception:
            pass  # DB가 아직 안 떠 있어도 서버는 켜지게 (/health가 503으로 알려줌)


async def close_state(app: FastAPI) -> None:
    if getattr(app.state, "engine", None) is not None:
        await app.state.engine.dispose()


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


def get_memory_service(request: Request) -> MemoryService:
    return request.app.state.memory_service


def get_project_service(request: Request) -> ProjectService:
    return request.app.state.project_service
