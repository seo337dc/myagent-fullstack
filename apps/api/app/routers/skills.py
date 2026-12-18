"""F9 스킬 API."""
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.deps import get_skill_service
from app.schemas.skills import Skill, SkillCreate, SkillList, SkillUpdate
from app.services.skill_service import SkillService

router = APIRouter(prefix="/api/skills", tags=["skills"])
Service = Annotated[SkillService, Depends(get_skill_service)]


@router.get("", response_model=SkillList)
async def list_skills(svc: Service) -> SkillList:
    return await svc.list_all()


@router.post("", response_model=Skill, status_code=201)
async def create_skill(body: SkillCreate, svc: Service) -> Skill:
    return await svc.create(body)


@router.patch("/{skill_id}", response_model=Skill)
async def update_skill(skill_id: str, body: SkillUpdate, svc: Service) -> Skill:
    return await svc.update(skill_id, body)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(skill_id: str, svc: Service) -> Response:
    await svc.delete(skill_id)
    return Response(status_code=204)
