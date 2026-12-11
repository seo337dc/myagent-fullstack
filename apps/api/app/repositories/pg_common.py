"""단일 사용자 앱: 첫 사용자를 찾고 없으면 만든다 (메시지·기억 저장소가 같이 씀)."""
import uuid

from sqlalchemy import select

from app.db.models import User


async def ensure_user_id(session) -> uuid.UUID:
    user_id = await session.scalar(select(User.id).order_by(User.created_at).limit(1))
    if user_id is None:
        user = User(name="me")
        session.add(user)
        await session.flush()
        user_id = user.id
    return user_id
