"""기억 비즈니스 로직 (A5~A7 + 도구 + 자동 추출).

저장 흐름:  글 → 임베딩 → 비슷한 기억이 이미 있으면(유사도 ≥ dedupe) 내용 갱신, 없으면 새로 저장
"""
import base64
import binascii
from datetime import datetime

from app.config import Settings
from app.errors import ApiError
from app.memory.embedder import Embedder
from app.memory.extractor import Extractor
from app.repositories.memory_repo import Cursor, MemoryRepository
from app.schemas.memories import MemoriesPage, Memory, MemoryUpdate


def _enc(m: Memory) -> str:
    return base64.urlsafe_b64encode(f"{m.created_at.isoformat()}|{m.id}".encode()).decode()


def _dec(raw: str) -> Cursor:
    try:
        ts, mid = base64.urlsafe_b64decode(raw.encode()).decode().split("|", 1)
        return datetime.fromisoformat(ts), mid
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise ApiError(422, "VALIDATION_ERROR", "before 커서가 올바르지 않아요.")


class MemoryService:
    def __init__(self, repo: MemoryRepository, embedder: Embedder, extractor: Extractor, settings: Settings):
        self.repo, self.embedder, self.extractor, self.settings = repo, embedder, extractor, settings

    async def _vec(self, text: str) -> list[float]:
        return (await self.embedder.embed([text]))[0]

    # ---------- A5 ----------
    async def list_page(self, category: str | None, q: str | None, before: str | None, limit: int) -> MemoriesPage:
        counts = await self.repo.counts()
        if q and q.strip():
            items = await self.repo.search(await self._vec(q.strip()), limit, self.settings.memory_min_score, category)
            return MemoriesPage(items=items, counts=counts, next_cursor=None)
        items, more = await self.repo.list_page(category, _dec(before) if before else None, limit)
        return MemoriesPage(items=items, counts=counts, next_cursor=_enc(items[-1]) if more and items else None)

    # ---------- A6 ----------
    async def update(self, memory_id: str, body: MemoryUpdate) -> Memory:
        if body.content is None and body.category is None:
            raise ApiError(422, "VALIDATION_ERROR", "content나 category 중 하나는 보내 주세요.")
        vector = await self._vec(body.content) if body.content else None
        m = await self.repo.update(memory_id, content=body.content, category=body.category,
                                   vector=vector, source="manual")
        if not m:
            raise ApiError(404, "NOT_FOUND", "기억을 찾을 수 없어요.")
        return m

    # ---------- A7 ----------
    async def delete(self, memory_id: str) -> None:
        if not await self.repo.delete(memory_id):
            raise ApiError(404, "NOT_FOUND", "기억을 찾을 수 없어요.")

    # ---------- 저장 (도구·자동 추출 공통) ----------
    async def write(self, category: str, content: str, source: str, source_message_id: str | None = None) -> Memory:
        vector = await self._vec(content)
        similar = await self.repo.search(vector, 1, self.settings.memory_dedupe_score, category)
        if similar:  # 거의 같은 기억이 있으면 새로 만들지 않고 내용만 최신으로
            updated = await self.repo.update(similar[0].id, content=content, vector=vector)
            if updated:
                return updated
        return await self.repo.add(category, content, vector, source, source_message_id)

    async def search(self, query: str, k: int = 5) -> list[Memory]:
        return await self.repo.search(await self._vec(query), k, self.settings.memory_min_score)

    async def extract_and_save(self, user_text: str, source_message_id: str | None) -> list[Memory]:
        saved = []
        for d in await self.extractor.extract(user_text):
            saved.append(await self.write(d.category, d.content, "auto", source_message_id))
        return saved
