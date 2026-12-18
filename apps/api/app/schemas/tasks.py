"""F8 예약 작업 API 모델 (S2-5). 프론트 types/api.ts 와 1:1."""
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ScheduleType = Literal["once", "interval", "daily"]
TaskStatus = Literal["active", "paused", "done"]
RunStatus = Literal["success", "error", "needs_approval"]
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class ScheduledTask(BaseModel):
    id: str
    name: str
    prompt: str
    schedule_type: ScheduleType
    run_at: datetime | None = None  # once
    interval_minutes: int | None = None  # interval
    daily_time: str | None = None  # daily, "HH:MM" (Asia/Seoul)
    status: TaskStatus
    next_run_at: datetime | None = None
    last_run_at: datetime | None = None
    conversation_id: str  # 결과가 저장될 대화
    project_id: str | None = None
    created_at: datetime
    updated_at: datetime


class TaskList(BaseModel):
    items: list[ScheduledTask]


class TaskRun(BaseModel):
    id: str
    task_id: str
    status: RunStatus
    started_at: datetime
    finished_at: datetime
    message_id: str | None = None  # 결과 메시지
    summary: str


class TaskRunList(BaseModel):
    items: list[TaskRun]  # 최신순


class TaskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    prompt: str = Field(min_length=1, max_length=2000)
    schedule_type: ScheduleType
    run_at: datetime | None = None
    interval_minutes: int | None = Field(default=None, ge=1, le=60 * 24 * 30)
    daily_time: str | None = None
    project_id: str | None = None

    @field_validator("name", "prompt")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("비워 둘 수 없어요.")
        return v

    @model_validator(mode="after")
    def _schedule_fields(self):
        if self.schedule_type == "once" and (self.run_at is None or self.run_at.tzinfo is None):
            raise ValueError("once는 시간대가 있는 run_at이 필요해요.")
        if self.schedule_type == "interval" and self.interval_minutes is None:
            raise ValueError("interval은 interval_minutes가 필요해요.")
        if self.schedule_type == "daily" and not (self.daily_time and _HHMM.match(self.daily_time)):
            raise ValueError("daily는 daily_time(HH:MM)이 필요해요.")
        return self


class TaskUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    prompt: str | None = Field(default=None, min_length=1, max_length=2000)
    status: Literal["active", "paused"] | None = None
