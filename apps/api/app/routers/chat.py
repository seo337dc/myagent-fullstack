"""A2·A3·A4. 라우터는 HTTP 입출력만: 요청 검증(Pydantic) → 서비스 호출 → 응답 모양 만들기."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, StreamingResponse

from app.deps import get_chat_service
from app.schemas.messages import MessagesPage, StopRequest, StopResponse, StreamRequest
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/chat", tags=["chat"])
Service = Annotated[ChatService, Depends(get_chat_service)]


@router.get("/messages", response_model=MessagesPage)
async def get_messages(svc: Service, before: str | None = None,
                       limit: Annotated[int, Query(ge=1, le=50)] = 30,
                       project_id: str | None = None) -> MessagesPage:
    return await svc.list_messages(before, limit, project_id)


@router.post("/stream", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}, "description": "SSE 6종 이벤트"}})
async def stream(body: StreamRequest, svc: Service) -> StreamingResponse:
    return await sse_response(svc, body.text, body.project_id)


async def sse_response(svc: ChatService, text: str, project_id: str | None) -> StreamingResponse:
    """메인 대화와 프로젝트 대화(/api/projects/{id}/stream)가 같이 쓰는 SSE 응답."""
    started = await svc.start_stream(text, project_id)
    return StreamingResponse(
        started.events,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # nginx 버퍼링 끄기 (배포 대비)
            "X-User-Message-Id": started.user_message_id,
            "X-Message-Id": started.message_id,
        },
    )


@router.post("/stop", response_model=StopResponse, responses={202: {"model": StopResponse}})
async def stop(body: StopRequest, svc: Service) -> JSONResponse:
    status, res = await svc.stop(body.message_id)
    return JSONResponse(res.model_dump(), status_code=status)
