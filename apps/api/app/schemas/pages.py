"""F12 페이지 API 모델 (S3-1). 프론트 types/api.ts 의 Page 와 1:1."""
from datetime import datetime

from pydantic import BaseModel, Field


class PageSummary(BaseModel):
    id: str
    title: str
    url: str  # 화면 경로 /p/{id}
    is_public: bool = False  # True면 로그인 없이 /api/pages/{id}/html 공유 링크가 열린다
    created_at: datetime
    updated_at: datetime


class Page(PageSummary):
    html: str  # 정리(sanitize)가 끝난 HTML


class PageList(BaseModel):
    items: list[PageSummary]


class PageCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    html: str = Field(min_length=1, max_length=200_000)


class PageUpdate(BaseModel):
    is_public: bool
