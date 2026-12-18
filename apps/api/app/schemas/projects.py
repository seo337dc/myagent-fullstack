"""F2 프로젝트 API 모델. 프론트 types/api.ts 의 Project 와 1:1."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

NAME_MAX = 60
INSTRUCTIONS_MAX = 4000


def _clean_name(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip()
    if not v:
        raise ValueError("이름을 입력해 주세요.")
    return v


class Project(BaseModel):
    id: str
    name: str
    instructions: str
    archived: bool
    conversation_id: str
    created_at: datetime
    updated_at: datetime


class ProjectList(BaseModel):
    items: list[Project]  # updated_at 최신순


class ProjectCreate(BaseModel):
    name: str = Field(max_length=NAME_MAX)
    instructions: str = Field(default="", max_length=INSTRUCTIONS_MAX)

    _name = field_validator("name")(_clean_name)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=NAME_MAX)
    instructions: str | None = Field(default=None, max_length=INSTRUCTIONS_MAX)
    archived: bool | None = None

    _name = field_validator("name")(_clean_name)
