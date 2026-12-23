"""F11 Home 패널 API (S3-2).

  GET    /api/panels               목록 (만든 순서 = 홈 그리드 순서)
  POST   /api/panels               만들기 → status=pending, 첫 값은 다음 스케줄러 tick에 채움
  PATCH  /api/panels/{id}          제목·질문·갱신 주기 (refresh_minutes: null = 자동 갱신 끄기)
  DELETE /api/panels/{id}
  POST   /api/panels/{id}/refresh  지금 갱신 (에이전트 실행이 끝날 때까지 기다렸다가 패널 반환)
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.deps import get_panel_service
from app.schemas.panels import Panel, PanelCreate, PanelList, PanelUpdate
from app.services.panel_service import PanelService

router = APIRouter(prefix="/api/panels", tags=["panels"])
Service = Annotated[PanelService, Depends(get_panel_service)]


@router.get("", response_model=PanelList)
async def list_panels(svc: Service) -> PanelList:
    return await svc.list()


@router.post("", response_model=Panel, status_code=201)
async def create_panel(body: PanelCreate, svc: Service) -> Panel:
    return await svc.create(body)


@router.get("/{panel_id}", response_model=Panel)
async def get_panel(panel_id: str, svc: Service) -> Panel:
    return await svc.get(panel_id)


@router.patch("/{panel_id}", response_model=Panel)
async def update_panel(panel_id: str, body: PanelUpdate, svc: Service) -> Panel:
    return await svc.update(panel_id, body)


@router.delete("/{panel_id}", status_code=204)
async def delete_panel(panel_id: str, svc: Service) -> Response:
    await svc.delete(panel_id)
    return Response(status_code=204)


@router.post("/{panel_id}/refresh", response_model=Panel)
async def refresh_panel(panel_id: str, svc: Service) -> Panel:
    return await svc.refresh_now(panel_id)
