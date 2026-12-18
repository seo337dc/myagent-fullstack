"""Postgres 메시지 저장소 (Step 4-3). InMemoryMessageRepository와 같은 메서드 → 서비스 코드는 그대로."""
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import Conversation, MessageRow, ToolCallRow
from app.repositories.pg_common import ensure_user_id
from app.repositories.message_repo import Cursor
from app.schemas.blocks import StoredBlockList, TextBlock
from app.schemas.messages import Message, ToolCallSummary


def _plain(msg: Message) -> str:
    return "\n".join(b.text for b in msg.blocks if isinstance(b, TextBlock))


class PostgresMessageRepository:
    def __init__(self, sessions: async_sessionmaker, seed: bool = False):
        self.sessions = sessions
        self.seed = seed
        self._conversation_id: str | None = None  # 한 번 찾으면 캐시

    async def get_main_conversation_id(self) -> str:
        if self._conversation_id:
            return self._conversation_id
        async with self.sessions() as s, s.begin():
            user_id = await ensure_user_id(s)  # 단일 사용자: 처음 실행 때 자동 생성
            conv_id = await s.scalar(
                select(Conversation.id).where(Conversation.user_id == user_id, Conversation.type == "main")
            )
            if conv_id is None:
                conv = Conversation(user_id=user_id, type="main")
                s.add(conv)
                await s.flush()
                conv_id = conv.id
            if self.seed:
                count = await s.scalar(select(func.count()).where(MessageRow.conversation_id == conv_id))
                if count == 0:
                    self._seed_rows(s, conv_id)
        self._conversation_id = str(conv_id)
        return self._conversation_id

    async def create_conversation(self, type: str, title: str | None = None) -> str:
        async with self.sessions() as s, s.begin():
            conv = Conversation(user_id=await ensure_user_id(s), type=type, title=title)
            s.add(conv)
            await s.flush()
            return str(conv.id)

    async def delete_conversation(self, conversation_id: str) -> None:
        async with self.sessions() as s, s.begin():  # messages·tool_calls·projects는 FK cascade로 함께 삭제
            await s.execute(delete(Conversation).where(Conversation.id == uuid.UUID(conversation_id)))

    @staticmethod
    def _seed_rows(s, conv_id) -> None:
        base = datetime.now(UTC) - timedelta(hours=1)
        for i in range(17):
            t = base + timedelta(minutes=i)
            for role, text, dt in (("user", f"예전 질문 {i + 1}", t),
                                   ("assistant", f"예전 답변 {i + 1}이에요.", t + timedelta(seconds=1))):
                s.add(MessageRow(conversation_id=conv_id, role=role, blocks=[{"type": "text", "text": text}],
                                 plain_text=text, status="complete", created_at=dt))

    async def add(self, conversation_id: str, msg: Message) -> None:
        async with self.sessions() as s, s.begin():
            s.add(MessageRow(
                id=uuid.UUID(msg.id), conversation_id=uuid.UUID(conversation_id), role=msg.role,
                blocks=[b.model_dump(exclude_none=True) for b in msg.blocks], plain_text=_plain(msg),
                status=msg.status, created_at=msg.created_at,
            ))

    async def update(self, msg: Message) -> None:
        mid = uuid.UUID(msg.id)
        async with self.sessions() as s, s.begin():
            await s.execute(update(MessageRow).where(MessageRow.id == mid).values(
                blocks=[b.model_dump(exclude_none=True) for b in msg.blocks],
                plain_text=_plain(msg), status=msg.status,
            ))
            # 도구 호출은 개수가 적어서 지우고 다시 쓰는 게 가장 단순
            await s.execute(delete(ToolCallRow).where(ToolCallRow.message_id == mid))
            for i, t in enumerate(msg.tool_calls):
                s.add(ToolCallRow(
                    message_id=mid, call_id=t.id, seq=i, name=t.name, summary=t.summary, status=t.status,
                    duration_ms=t.duration_ms,
                    finished_at=None if t.status == "running" else datetime.now(UTC),
                ))

    async def get(self, message_id: str) -> Message | None:
        try:
            mid = uuid.UUID(message_id)
        except ValueError:
            return None
        async with self.sessions() as s:
            row = await s.get(MessageRow, mid)
            if not row:
                return None
            return (await self._to_models(s, [row]))[0]

    async def list_before(self, conversation_id: str, before: Cursor | None, limit: int):
        async with self.sessions() as s:
            q = select(MessageRow).where(MessageRow.conversation_id == uuid.UUID(conversation_id))
            if before:
                t, mid = before
                try:
                    q = q.where(tuple_(MessageRow.created_at, MessageRow.id) < tuple_(t, uuid.UUID(mid)))
                except ValueError:
                    return [], False
            rows = (await s.scalars(
                q.order_by(MessageRow.created_at.desc(), MessageRow.id.desc()).limit(limit + 1)
            )).all()
            has_more = len(rows) > limit
            page = list(reversed(rows[:limit]))
            return await self._to_models(s, page), has_more

    async def mark_interrupted(self) -> int:
        """서버가 죽었다 켜졌을 때 'streaming'으로 남은 답변을 'error'로 정리."""
        async with self.sessions() as s, s.begin():
            res = await s.execute(update(MessageRow).where(MessageRow.status == "streaming").values(status="error"))
            return res.rowcount or 0

    @staticmethod
    async def _to_models(s, rows: list[MessageRow]) -> list[Message]:
        ids = [r.id for r in rows]
        calls: dict = {}
        if ids:
            for t in (await s.scalars(
                select(ToolCallRow).where(ToolCallRow.message_id.in_(ids)).order_by(ToolCallRow.seq)
            )).all():
                calls.setdefault(t.message_id, []).append(ToolCallSummary(
                    id=t.call_id, name=t.name, status=t.status, summary=t.summary or "", duration_ms=t.duration_ms,
                ))
        return [Message(
            id=str(r.id), role=r.role, blocks=StoredBlockList.validate_python(r.blocks), status=r.status,
            tool_calls=calls.get(r.id, []), created_at=r.created_at,
        ) for r in rows]
