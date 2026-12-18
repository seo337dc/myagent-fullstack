"""F2 프로젝트 비즈니스 로직. 프로젝트 1개 = 대화 1개 + 지침(instructions).

프론트 비유: 같은 <ChatView>에 conversationId만 바꿔 넘기는 "방(room)" 관리자.
"""
from dataclasses import dataclass

from app.errors import ApiError
from app.repositories.message_repo import MessageRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.projects import Project, ProjectCreate, ProjectList, ProjectUpdate


@dataclass
class Thread:
    """채팅이 쓸 대화 정보. project가 None이면 메인 대화."""
    conversation_id: str
    project: Project | None = None


class ProjectService:
    def __init__(self, repo: ProjectRepository, messages: MessageRepository):
        self.repo, self.messages = repo, messages
        self.task_repo = None  # F8: 프로젝트를 지우면 그 안의 예약 작업도 지움 (deps에서 연결)

    async def list(self, include_archived: bool = False) -> ProjectList:
        return ProjectList(items=await self.repo.list(include_archived))

    async def create(self, body: ProjectCreate) -> Project:
        conv = await self.messages.create_conversation("project", body.name)
        return await self.repo.add(body.name, body.instructions.strip(), conv)

    async def get(self, project_id: str) -> Project:
        p = await self.repo.get(project_id)
        if not p:
            raise ApiError(404, "PROJECT_NOT_FOUND", "프로젝트를 찾을 수 없어요.")
        return p

    async def update(self, project_id: str, body: ProjectUpdate) -> Project:
        p = await self.repo.update(
            project_id, name=body.name,
            instructions=body.instructions.strip() if body.instructions is not None else None,
            archived=body.archived,
        )
        if not p:
            raise ApiError(404, "PROJECT_NOT_FOUND", "프로젝트를 찾을 수 없어요.")
        return p

    async def delete(self, project_id: str) -> None:
        p = await self.get(project_id)
        if self.task_repo:
            await self.task_repo.delete_by_project(project_id)
        await self.repo.delete(project_id)
        await self.messages.delete_conversation(p.conversation_id)  # 메시지까지 삭제, 기억은 공통이라 유지

    async def thread(self, project_id: str | None, for_write: bool = False) -> Thread:
        """채팅 API가 쓸 대화 고르기. for_write=True면 보관된 프로젝트는 409."""
        if not project_id:
            return Thread(await self.messages.get_main_conversation_id())
        p = await self.get(project_id)
        if for_write and p.archived:
            raise ApiError(409, "PROJECT_ARCHIVED", "보관된 프로젝트예요. 보관을 해제한 뒤 보내 주세요.")
        return Thread(p.conversation_id, p)
