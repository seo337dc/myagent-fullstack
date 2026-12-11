"""A5~A7 기억 API 모델. 프론트 types/api.ts 의 Memory 와 1:1."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

MemoryCategory = Literal["profile", "preference", "person", "ongoing"]
MemorySource = Literal["auto", "tool", "manual"]
CATEGORIES: tuple[str, ...] = ("profile", "preference", "person", "ongoing")


class Memory(BaseModel):
    id: str
    category: MemoryCategory
    content: str
    source: MemorySource
    score: float | None = None  # q 검색일 때만
    created_at: datetime
    updated_at: datetime


class MemoriesPage(BaseModel):
    items: list[Memory]
    counts: dict[str, int]  # 필터 칩 숫자
    next_cursor: str | None


class MemoryUpdate(BaseModel):
    content: str | None = Field(default=None, max_length=1000)
    category: MemoryCategory | None = None

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("빈 내용은 저장할 수 없어요.")
        return v.strip() if v else v


class MemoryDraft(BaseModel):
    """추출기·도구가 만드는 저장 전 기억."""
    category: MemoryCategory
    content: str = Field(min_length=1, max_length=1000)
