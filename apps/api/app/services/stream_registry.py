"""지금 스트리밍 중인 답변 목록 + 멈춤 신호. (단일 사용자·단일 서버 프로세스 가정)

프론트로 치면 AbortController 모음: message_id → asyncio.Event(=abort 신호).
"""
import asyncio


class StreamRegistry:
    def __init__(self) -> None:
        self._active: dict[str, asyncio.Event] = {}

    def busy(self) -> bool:
        return bool(self._active)

    def start(self, message_id: str) -> asyncio.Event:
        ev = asyncio.Event()
        self._active[message_id] = ev
        return ev

    def stop(self, message_id: str) -> bool:
        ev = self._active.get(message_id)
        if ev is None:
            return False
        ev.set()
        return True

    def finish(self, message_id: str) -> None:
        self._active.pop(message_id, None)
