"""F8 예약 작업 API."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.deps import get_task_service
from app.schemas.tasks import ScheduledTask, TaskCreate, TaskList, TaskRun, TaskRunList, TaskUpdate
from app.services.task_service import TaskService

router = APIRouter(prefix="/api/tasks", tags=["tasks"])
Service = Annotated[TaskService, Depends(get_task_service)]


@router.get("", response_model=TaskList)
async def list_tasks(svc: Service) -> TaskList:
    return await svc.list()


@router.post("", response_model=ScheduledTask, status_code=201)
async def create_task(body: TaskCreate, svc: Service) -> ScheduledTask:
    return await svc.create(body)


@router.get("/{task_id}", response_model=ScheduledTask)
async def get_task(task_id: str, svc: Service) -> ScheduledTask:
    return await svc.get(task_id)


@router.patch("/{task_id}", response_model=ScheduledTask)
async def update_task(task_id: str, body: TaskUpdate, svc: Service) -> ScheduledTask:
    return await svc.update(task_id, body)


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str, svc: Service) -> Response:
    await svc.delete(task_id)
    return Response(status_code=204)


@router.post("/{task_id}/run", response_model=TaskRun)
async def run_task(task_id: str, svc: Service) -> TaskRun:
    return await svc.run_now(task_id)


@router.get("/{task_id}/runs", response_model=TaskRunList)
async def list_runs(task_id: str, svc: Service, limit: Annotated[int, Query(ge=1, le=50)] = 20) -> TaskRunList:
    return await svc.runs(task_id, limit)
