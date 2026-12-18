"""F2 프로젝트 API. 대화 부분(messages, stream)은 채팅 서비스에 project_id만 넘겨 재사용."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse

from app.deps import get_chat_service, get_project_service
from app.routers.chat import sse_response
from app.schemas.messages import MessagesPage, StreamRequest
from app.schemas.projects import Project, ProjectCreate, ProjectList, ProjectUpdate
from app.services.chat_service import ChatService
from app.services.project_service import ProjectService

router = APIRouter(prefix="/api/projects", tags=["projects"])
Service = Annotated[ProjectService, Depends(get_project_service)]
Chat = Annotated[ChatService, Depends(get_chat_service)]


@router.get("", response_model=ProjectList)
async def list_projects(svc: Service, include_archived: bool = False) -> ProjectList:
    return await svc.list(include_archived)


@router.post("", response_model=Project, status_code=201)
async def create_project(body: ProjectCreate, svc: Service) -> Project:
    return await svc.create(body)


@router.get("/{project_id}", response_model=Project)
async def get_project(project_id: str, svc: Service) -> Project:
    return await svc.get(project_id)


@router.patch("/{project_id}", response_model=Project)
async def update_project(project_id: str, body: ProjectUpdate, svc: Service) -> Project:
    return await svc.update(project_id, body)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, svc: Service) -> Response:
    await svc.delete(project_id)
    return Response(status_code=204)


@router.get("/{project_id}/messages", response_model=MessagesPage)
async def project_messages(project_id: str, chat: Chat, before: str | None = None,
                           limit: Annotated[int, Query(ge=1, le=50)] = 30) -> MessagesPage:
    return await chat.list_messages(before, limit, project_id)


@router.post("/{project_id}/stream", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}, "description": "SSE 6종 이벤트"}})
async def project_stream(project_id: str, body: StreamRequest, chat: Chat) -> StreamingResponse:
    return await sse_response(chat, body.text, project_id)
