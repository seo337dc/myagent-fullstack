"""의존성 주입(DI). 서버 시작 때 한 번 만든 객체를 app.state에 두고, 라우터는 Depends로 꺼내 쓴다.
프론트로 치면 Context Provider + useContext. 테스트에선 다른 구현으로 바꿔 끼운다.

  DATABASE_URL 있음 → Postgres 저장소 / 없음 → 메모리 저장소
  LLM_PROVIDER + 키 → 실제 LLM / 없음 → 가짜 LLM (+ 규칙 기반 기억 추출)
  OPENAI_API_KEY → 실제 임베딩 / 없음 → 가짜 임베딩
  TAVILY_API_KEY → 실제 웹 검색 / 없음 → 가짜 검색 결과
  프로젝트(F2)·승인(F6)·예약 작업(F8)·스킬(F9)·Home 패널(F11)·페이지(F12) 저장소도 DATABASE_URL을 따른다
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
from app.repositories.pg_task_repo import PostgresTaskRepository
from app.repositories.pg_skill_repo import PostgresSkillRepository
from app.repositories.skill_repo import InMemorySkillRepository
from app.repositories.page_repo import InMemoryPageRepository
from app.repositories.pg_page_repo import PostgresPageRepository
from app.services.page_service import PageService
from app.repositories.panel_repo import InMemoryPanelRepository
from app.repositories.pg_panel_repo import PostgresPanelRepository
from app.services.panel_service import PanelService
from app.repositories.task_repo import InMemoryTaskRepository
from app.repositories.project_repo import InMemoryProjectRepository
from app.services.chat_service import ChatService
from app.services.memory_service import MemoryService
from app.services.project_service import ProjectService
from app.services.skill_service import SkillService
from app.services.stream_registry import StreamRegistry
from app.services.task_service import Scheduler, TaskService
from app.browser.factory import build_browser
from app.tools.builtin import build_registry, register_browser_tools, register_page_tool, register_panel_tool, register_schedule_tool, register_skill_tool
from app.web.search import build_searcher


@dataclass
class Services:
    chat: ChatService
    memory: MemoryService
    projects: ProjectService
    tasks: TaskService
    skills: SkillService
    pages: PageService
    panels: PanelService


def build_services(settings: Settings, engine: AsyncEngine | None = None) -> Services:
    if engine is not None:
        sessions = make_sessionmaker(engine)
        msg_repo = PostgresMessageRepository(sessions, seed=settings.seed_messages)
        mem_repo = PostgresMemoryRepository(sessions)
        proj_repo = PostgresProjectRepository(sessions)
        appr_repo = PostgresApprovalRepository(sessions)
        task_repo = PostgresTaskRepository(sessions)
        skill_repo = PostgresSkillRepository(sessions)
        page_repo = PostgresPageRepository(sessions)
        panel_repo = PostgresPanelRepository(sessions)
    else:
        msg_repo = InMemoryMessageRepository(seed=settings.seed_messages)
        mem_repo = InMemoryMemoryRepository()
        proj_repo = InMemoryProjectRepository()
        appr_repo = InMemoryApprovalRepository()
        task_repo = InMemoryTaskRepository()
        skill_repo = InMemorySkillRepository()
        page_repo = InMemoryPageRepository()
        panel_repo = InMemoryPanelRepository()
    projects = ProjectService(proj_repo, msg_repo)
    projects.task_repo = task_repo
    llm = build_llm(settings)
    extractor = RuleExtractor() if isinstance(llm, FakeLLM) else LLMExtractor(llm)
    embedder = build_embedder(settings)
    memory = MemoryService(mem_repo, embedder, extractor, settings)
    skills = SkillService(skill_repo, embedder, settings)
    registry = build_registry(memory, build_searcher(settings))
    chat = ChatService(repo=msg_repo, llm=llm, tools=registry, streams=StreamRegistry(),
                       settings=settings, memory=memory, projects=projects, approvals=appr_repo, skills=skills)
    tasks = TaskService(task_repo, msg_repo, projects, llm, registry, settings, memory)
    pages = PageService(page_repo)
    panels = PanelService(panel_repo, llm, registry, settings)
    register_skill_tool(registry, skills)
    register_page_tool(registry, pages)
    register_panel_tool(registry, panels)
    register_browser_tools(registry, build_browser(settings))
    register_schedule_tool(registry, tasks)  # 도구 ↔ 서비스가 서로 필요해서 만든 뒤에 연결
    return Services(chat=chat, memory=memory, projects=projects, tasks=tasks, skills=skills, pages=pages, panels=panels)


def build_chat_service(settings: Settings, engine: AsyncEngine | None = None) -> ChatService:
    return build_services(settings, engine).chat


def attach(app: FastAPI, services: Services, engine: AsyncEngine | None) -> None:
    app.state.engine = engine
    app.state.chat_service = services.chat
    app.state.memory_service = services.memory
    app.state.project_service = services.projects
    app.state.task_service = services.tasks
    app.state.skill_service = services.skills
    app.state.page_service = services.pages
    app.state.panel_service = services.panels


async def init_state(app: FastAPI, settings: Settings) -> None:
    engine = make_engine(settings.database_url) if settings.database_url else None
    attach(app, build_services(settings, engine), engine)
    app.state.scheduler = None
    if settings.scheduler_enabled:  # 서버가 켜진 동안 예약 작업 확인 (테스트는 lifespan을 안 쓰므로 영향 없음)
        app.state.scheduler = Scheduler(app.state.task_service, settings.scheduler_tick_seconds,
                                        extra=[app.state.panel_service.refresh_due])  # F11 패널 갱신도 같은 tick
        app.state.scheduler.start()
    if engine is not None:
        try:
            await app.state.chat_service.repo.mark_interrupted()
        except Exception:
            pass  # DB가 아직 안 떠 있어도 서버는 켜지게 (/health가 503으로 알려줌)


async def close_state(app: FastAPI) -> None:
    if getattr(app.state, "scheduler", None) is not None:
        await app.state.scheduler.stop()
    if getattr(app.state, "engine", None) is not None:
        await app.state.engine.dispose()


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


def get_memory_service(request: Request) -> MemoryService:
    return request.app.state.memory_service


def get_project_service(request: Request) -> ProjectService:
    return request.app.state.project_service


def get_task_service(request: Request) -> TaskService:
    return request.app.state.task_service


def get_skill_service(request: Request) -> SkillService:
    return request.app.state.skill_service


def get_page_service(request: Request) -> PageService:
    return request.app.state.page_service


def get_panel_service(request: Request) -> PanelService:
    return request.app.state.panel_service
