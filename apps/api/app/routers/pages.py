"""F12 페이지 API (S3-1).

  GET    /api/pages            목록 (HTML 제외)
  GET    /api/pages/{id}       한 개 (정리된 HTML 포함) → FE /p/[id] 가 sandbox iframe(srcDoc)으로 표시
  GET    /api/pages/{id}/html  HTML 그대로 (공유 링크용, 공개일 때만 — 비공개는 404). CSP sandbox 헤더로 스크립트 실행 차단
  PATCH  /api/pages/{id}       {is_public} 공개/비공개 전환 (기본 비공개)
  DELETE /api/pages/{id}
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.responses import HTMLResponse

from app.errors import ApiError
from app.deps import get_page_service
from app.schemas.pages import Page, PageList, PageUpdate
from app.services.page_service import PageService

router = APIRouter(prefix="/api/pages", tags=["pages"])
Service = Annotated[PageService, Depends(get_page_service)]

PAGE_CSP = ("sandbox; default-src 'none'; img-src https: data:; style-src 'unsafe-inline' https:; "
            "font-src https: data:; base-uri 'none'; form-action 'none'")


@router.get("", response_model=PageList)
async def list_pages(svc: Service) -> PageList:
    return await svc.list_all()


@router.get("/{page_id}", response_model=Page)
async def get_page(page_id: str, svc: Service) -> Page:
    return await svc.get(page_id)


@router.get("/{page_id}/html", response_class=HTMLResponse)
async def get_page_html(page_id: str, svc: Service) -> HTMLResponse:
    p = await svc.get(page_id)
    if not p.is_public:  # 비공개는 존재 자체를 숨긴다 (404)
        raise ApiError(404, "NOT_FOUND", "페이지를 찾을 수 없어요.")
    return HTMLResponse(p.html, headers={"Content-Security-Policy": PAGE_CSP, "X-Content-Type-Options": "nosniff"})


@router.patch("/{page_id}", response_model=Page)
async def update_page(page_id: str, body: PageUpdate, svc: Service) -> Page:
    return await svc.set_public(page_id, body.is_public)


@router.delete("/{page_id}", status_code=204)
async def delete_page(page_id: str, svc: Service) -> Response:
    await svc.delete(page_id)
    return Response(status_code=204)
