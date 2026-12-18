"""스킬 비즈니스 로직 (F9).
저장: 이름+설명을 임베딩 → 저장. 대화: 질문과 설명이 비슷한 스킬 상위 N개를 프롬프트에 주입."""
from app.config import Settings
from app.errors import ApiError
from app.memory.embedder import Embedder
from app.repositories.skill_repo import SkillRepository
from app.schemas.skills import Skill, SkillCreate, SkillList, SkillUpdate


class SkillService:
    def __init__(self, repo: SkillRepository, embedder: Embedder, settings: Settings):
        self.repo, self.embedder, self.settings = repo, embedder, settings

    async def _vec(self, name: str, description: str) -> list[float]:
        return (await self.embedder.embed([f"{name}. {description}"]))[0]

    async def list_all(self) -> SkillList:
        return SkillList(items=await self.repo.list_all())

    async def get(self, skill_id: str) -> Skill:
        s = await self.repo.get(skill_id)
        if not s:
            raise ApiError(404, "NOT_FOUND", "스킬을 찾을 수 없어요.")
        return s

    async def create(self, body: SkillCreate) -> Skill:
        if await self.repo.find_by_name(body.name):
            raise ApiError(409, "CONFLICT", "같은 이름의 스킬이 이미 있어요.")
        return await self.repo.add(body.name, body.description, body.content, await self._vec(body.name, body.description))

    async def save(self, body: SkillCreate) -> tuple[Skill, bool]:
        """도구용: 같은 이름이 있으면 덮어쓰기. (스킬, 새로 만들었는지)"""
        old = await self.repo.find_by_name(body.name)
        if not old:
            return await self.create(body), True
        s = await self.repo.update(old.id, description=body.description, content=body.content,
                                   vector=await self._vec(old.name, body.description))
        return s, False  # type: ignore[return-value]

    async def update(self, skill_id: str, body: SkillUpdate) -> Skill:
        cur = await self.get(skill_id)
        if all(v is None for v in body.model_dump().values()):
            raise ApiError(422, "VALIDATION_ERROR", "바꿀 값을 하나 이상 보내 주세요.")
        if body.name and body.name.lower() != cur.name.lower() and await self.repo.find_by_name(body.name):
            raise ApiError(409, "CONFLICT", "같은 이름의 스킬이 이미 있어요.")
        vector = None
        if body.name or body.description:
            vector = await self._vec(body.name or cur.name, body.description or cur.description)
        s = await self.repo.update(skill_id, name=body.name, description=body.description,
                                   content=body.content, enabled=body.enabled, vector=vector)
        if not s:
            raise ApiError(404, "NOT_FOUND", "스킬을 찾을 수 없어요.")
        return s

    async def delete(self, skill_id: str) -> None:
        if not await self.repo.delete(skill_id):
            raise ApiError(404, "NOT_FOUND", "스킬을 찾을 수 없어요.")

    async def relevant(self, text: str) -> list[Skill]:
        """질문과 관련 있는 켜진 스킬 (상위 skill_max개, 유사도 ≥ skill_min_score)."""
        vec = (await self.embedder.embed([text]))[0]
        return await self.repo.search(vec, self.settings.skill_max, self.settings.skill_min_score)
