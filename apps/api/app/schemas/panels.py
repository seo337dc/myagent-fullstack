"""F11 Home 패널 API 모델 (S3-2). 프론트 types/api.ts 의 Panel 과 1:1.

패널 = "이 질문(prompt)을 refresh_minutes마다 에이전트에게 물어 짧은 답(blocks)을 홈 카드로 보여 준다".
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.blocks import Block

PanelStatus = Literal["pending", "ok", "error"]  # pending=아직 값 없음(첫 갱신 대기)
MIN_REFRESH, MAX_REFRESH = 15, 60 * 24  # 15분~하루. 에이전트 호출 비용 때문에 15분 미만은 막는다


class Panel(BaseModel):
    id: str
    title: str
    prompt: str  # 갱신 때 에이전트에게 줄 질문
    refresh_minutes: int | None = None  # None = 자동 갱신 안 함 (수동 새로고침만)
    blocks: list[Block] = []  # 마지막 성공 값 (text/table/summary/links)
    status: PanelStatus = "pending"
    error: str | None = None  # 마지막 갱신 실패 이유 (blocks는 이전 값 유지)
    last_refreshed_at: datetime | None = None
    next_refresh_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class PanelList(BaseModel):
    items: list[Panel]  # 만든 순서 (홈 그리드 순서)


def _strip(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip()
    if not v:
        raise ValueError("비워 둘 수 없어요.")
    return v


class PanelCreate(BaseModel):
    title: str = Field(min_length=1, max_length=60)
    prompt: str = Field(min_length=1, max_length=1000)
    refresh_minutes: int | None = Field(default=60, ge=MIN_REFRESH, le=MAX_REFRESH)

    @field_validator("title", "prompt")
    @classmethod
    def _s(cls, v):
        return _strip(v)


class PanelUpdate(BaseModel):
    """보낸 필드만 바꾼다. refresh_minutes를 null로 보내면 자동 갱신 끄기."""
    title: str | None = Field(default=None, min_length=1, max_length=60)
    prompt: str | None = Field(default=None, min_length=1, max_length=1000)
    refresh_minutes: int | None = Field(default=None, ge=MIN_REFRESH, le=MAX_REFRESH)

    @field_validator("title", "prompt")
    @classmethod
    def _s(cls, v):
        return _strip(v)
