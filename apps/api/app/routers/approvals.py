"""F6 승인 API. 승인/거절은 POST 한 번에 '이어지는 답변 SSE'를 돌려준다 (메시지 보내기와 같은 스트림 형식)."""
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.deps import get_chat_service
from app.schemas.approvals import ApprovalDecision, ApprovalList, ApprovalPublic, ApprovalStatus, public
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/approvals", tags=["approvals"])
Service = Annotated[ChatService, Depends(get_chat_service)]


@router.get("", response_model=ApprovalList)
async def list_approvals(svc: Service, status: ApprovalStatus | None = None) -> ApprovalList:
    return ApprovalList(items=[public(a) for a in await svc.list_approvals(status)])


@router.get("/{approval_id}", response_model=ApprovalPublic)
async def get_approval(approval_id: str, svc: Service) -> ApprovalPublic:
    return public(await svc.get_approval(approval_id))


@router.post("/{approval_id}", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}, "description": "승인 뒤 이어지는 답변 SSE"}})
async def decide(approval_id: str, body: ApprovalDecision, svc: Service) -> StreamingResponse:
    started = await svc.decide_approval(approval_id, body.decision)
    return StreamingResponse(started.events, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                                      "X-Message-Id": started.message_id})
