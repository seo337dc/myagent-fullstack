"""다음 실행 시각 계산 (순수 함수 → 시간을 넣어 테스트). 매일 작업은 한국 시각(Asia/Seoul) 기준."""
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.schemas.tasks import ScheduledTask

KST = ZoneInfo("Asia/Seoul")


def next_after(t: ScheduledTask, after: datetime) -> datetime | None:
    """after 이후의 다음 실행 시각. 더 없으면(once가 이미 지남) None."""
    if t.schedule_type == "once":
        return t.run_at if t.run_at and t.run_at > after else None
    if t.schedule_type == "interval":
        return after + timedelta(minutes=t.interval_minutes or 1)
    hh, mm = (int(x) for x in (t.daily_time or "09:00").split(":"))
    local = after.astimezone(KST)
    cand = local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if cand <= local:
        cand += timedelta(days=1)
    return cand.astimezone(UTC)


def first_run(t: ScheduledTask, now: datetime) -> datetime | None:
    """만들 때(또는 재개할 때) 첫 실행 시각. once는 이미 지났으면 바로 실행(now)."""
    if t.schedule_type == "once":
        return t.run_at
    return next_after(t, now)
