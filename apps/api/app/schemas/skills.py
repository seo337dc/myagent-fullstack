"""F9 스킬 API 모델 (S2-7). 프론트 types/api.ts 의 Skill 과 1:1.
스킬 = 사용자가 가르친 '작업 방법 메모'. 질문과 비슷하면 자동으로 시스템 프롬프트에 붙는다."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class Skill(BaseModel):
    id: str
    name: str
    description: str  # 언제 쓰는 스킬인지 (임베딩 대상)
    content: str  # 따라야 할 방법 (프롬프트에 주입)
    enabled: bool = True
    score: float | None = None  # q 검색일 때만
    created_at: datetime
    updated_at: datetime


class SkillList(BaseModel):
    items: list[Skill]


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("name", "description", "content")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("빈 값은 안 돼요")
        return v


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    description: str | None = Field(default=None, min_length=1, max_length=300)
    content: str | None = Field(default=None, min_length=1, max_length=4000)
    enabled: bool | None = None
