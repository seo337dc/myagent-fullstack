"""A5~A7 기억 API."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.deps import get_memory_service
from app.schemas.memories import MemoriesPage, Memory, MemoryCategory, MemoryUpdate
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/api/memories", tags=["memories"])
Service = Annotated[MemoryService, Depends(get_memory_service)]


@router.get("", response_model=MemoriesPage)
async def list_memories(svc: Service, category: MemoryCategory | None = None, q: str | None = None,
                        before: str | None = None,
                        limit: Annotated[int, Query(ge=1, le=100)] = 50) -> MemoriesPage:
    return await svc.list_page(category, q, before, limit)


@router.patch("/{memory_id}", response_model=Memory)
async def update_memory(memory_id: str, body: MemoryUpdate, svc: Service) -> Memory:
    return await svc.update(memory_id, body)


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, svc: Service) -> Response:
    await svc.delete(memory_id)
    return Response(status_code=204)
