"""F12 페이지 서비스 (S3-1): 저장 전에 HTML 정리 → 저장소. 라우터와 page_create 도구가 같이 쓴다."""
from app.errors import ApiError
from app.pages.sanitize import sanitize_html
from app.repositories.page_repo import PageRepository
from app.schemas.pages import Page, PageCreate, PageList, PageSummary


class PageService:
    def __init__(self, repo: PageRepository):
        self.repo = repo

    async def create(self, body: PageCreate) -> tuple[Page, int]:
        html, removed = sanitize_html(body.html)
        if not html.strip():
            raise ApiError(422, "VALIDATION_ERROR", "정리하고 나니 페이지 내용이 비었어요.")
        return await self.repo.add(body.title.strip(), html), removed

    async def list_all(self) -> PageList:
        return PageList(items=[PageSummary(**p.model_dump(exclude={"html"})) for p in await self.repo.list_all()])

    async def get(self, page_id: str) -> Page:
        p = await self.repo.get(page_id)
        if not p:
            raise ApiError(404, "NOT_FOUND", "페이지를 찾을 수 없어요.")
        return p

    async def set_public(self, page_id: str, is_public: bool) -> Page:
        p = await self.repo.set_public(page_id, is_public)
        if not p:
            raise ApiError(404, "NOT_FOUND", "페이지를 찾을 수 없어요.")
        return p

    async def delete(self, page_id: str) -> None:
        if not await self.repo.delete(page_id):
            raise ApiError(404, "NOT_FOUND", "페이지를 찾을 수 없어요.")
