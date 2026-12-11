from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.db.session import ping
from app.schemas.messages import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
async def health(request: Request):
    engine = getattr(request.app.state, "engine", None)
    if engine is None:  # DATABASE_URL 없음 → 메모리 저장소 모드
        return HealthResponse(status="ok", db="skipped", version=settings.app_version)
    if await ping(engine):
        return HealthResponse(status="ok", db="ok", version=settings.app_version)
    body = HealthResponse(status="error", db="error", version=settings.app_version)
    return JSONResponse(body.model_dump(), status_code=503)
