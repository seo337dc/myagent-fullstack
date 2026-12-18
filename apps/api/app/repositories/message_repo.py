"""메시지 저장소. 지금은 메모리(dict)에 저장 → Step 4-3에서 같은 인터페이스의 Postgres 구현으로 교체.

프론트로 치면: MessageRepository(Protocol) = TS interface,
InMemoryMessageRepository = 테스트용 mock 구현. 서비스는 interface만 알기 때문에 구현을 바꿔 끼워도 안 깨진다.
"""
import uuid
from datetime import UTC, datetime, timedelta
from typing import Protocol

from app.schemas.blocks import TextBlock
from app.schemas.messages import Message

Cursor = tuple[datetime, str]  # (created_at, id) — 같은 시각이면 id로 순서 고정


class MessageRepository(Protocol):
    async def get_main_conversation_id(self) -> str: ...
    async def create_conversation(self, type: str, title: str | None = None) -> str:
        """새 대화(스레드) 만들기. F2 프로젝트가 type="project"로 사용."""
        ...

    async def delete_conversation(self, conversation_id: str) -> None:
        """대화와 그 메시지를 모두 삭제."""
        ...
    async def add(self, conversation_id: str, msg: Message) -> None: ...
    async def update(self, msg: Message) -> None: ...
    async def get(self, message_id: str) -> Message | None: ...
    async def list_before(
        self, conversation_id: str, before: Cursor | None, limit: int
    ) -> tuple[list[Message], bool]:
        """최신부터 limit개를 고른 뒤 오래된→최신 순으로 반환. (목록, 더 있는지)"""
        ...

    async def mark_interrupted(self) -> int:
        """서버 재시작 때 streaming으로 남은 답변을 error로 정리. 바꾼 개수 반환."""
        ...


class InMemoryMessageRepository:
    def __init__(self, seed: bool = False):
        self._conversation_id = str(uuid.uuid4())  # 메인 대화 1개
        self._conversations: set[str] = {self._conversation_id}
        self._messages: dict[str, Message] = {}
        self._conv_of: dict[str, str] = {}  # message_id → conversation_id (대화별 분리, F2)
        if seed:
            self._seed()

    def _seed(self) -> None:
        base = datetime.now(UTC) - timedelta(hours=1)
        for i in range(17):
            t = base + timedelta(minutes=i)
            for role, text, dt in (
                ("user", f"예전 질문 {i + 1}", t),
                ("assistant", f"예전 답변 {i + 1}이에요.", t + timedelta(seconds=1)),
            ):
                m = Message(
                    id=str(uuid.uuid4()), role=role, blocks=[TextBlock(text=text)],
                    status="complete", tool_calls=[], created_at=dt,
                )
                self._messages[m.id] = m
                self._conv_of[m.id] = self._conversation_id

    async def get_main_conversation_id(self) -> str:
        return self._conversation_id

    async def create_conversation(self, type: str, title: str | None = None) -> str:
        cid = str(uuid.uuid4())
        self._conversations.add(cid)
        return cid

    async def delete_conversation(self, conversation_id: str) -> None:
        self._conversations.discard(conversation_id)
        for mid in [m for m, c in self._conv_of.items() if c == conversation_id]:
            self._messages.pop(mid, None)
            self._conv_of.pop(mid, None)

    async def add(self, conversation_id: str, msg: Message) -> None:
        self._messages[msg.id] = msg.model_copy(deep=True)
        self._conv_of[msg.id] = conversation_id

    async def update(self, msg: Message) -> None:
        self._messages[msg.id] = msg.model_copy(deep=True)

    async def get(self, message_id: str) -> Message | None:
        m = self._messages.get(message_id)
        return m.model_copy(deep=True) if m else None

    async def list_before(self, conversation_id: str, before: Cursor | None, limit: int):
        # SQL로 치면: WHERE (created_at, id) < (:t, :id) ORDER BY created_at DESC, id DESC LIMIT :limit+1
        rows = sorted((m for m in self._messages.values() if self._conv_of.get(m.id) == conversation_id), key=lambda m: (m.created_at, m.id), reverse=True)
        if before:
            rows = [m for m in rows if (m.created_at, m.id) < before]
        page = rows[: limit + 1]
        has_more = len(page) > limit
        return [m.model_copy(deep=True) for m in reversed(page[:limit])], has_more

    async def mark_interrupted(self) -> int:
        return 0  # 메모리 저장소는 재시작하면 비어 있음
