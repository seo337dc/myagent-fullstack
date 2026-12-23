"""단조 증가 시각. Windows처럼 시계 해상도가 거친 환경에서 연달아 만든 행의 updated_at이 같아져
최신순 정렬이 흔들리는 것을 막는다 (최소 1µs씩 증가, Postgres timestamptz 해상도와 같음)."""
from datetime import UTC, datetime, timedelta
from threading import Lock

_lock = Lock()
_last = datetime.min.replace(tzinfo=UTC)


def utcnow_monotonic() -> datetime:
    global _last
    with _lock:
        now = datetime.now(UTC)
        if now <= _last:
            now = _last + timedelta(microseconds=1)
        _last = now
        return now
