from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.core.task_manager import TaskManager

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])
mgr = TaskManager()


class CreateTaskRequest(BaseModel):
    title: str
    description: Optional[str] = None
    priority: int = 3
    linked_files: Optional[list[str]] = None
    linked_decision_id: Optional[int] = None


class SetStatusRequest(BaseModel):
    status: str
    blocked_reason: Optional[str] = None


@router.post("")
def create_task(project_id: str, req: CreateTaskRequest):
    return mgr.create_task(project_id, **req.model_dump())


@router.get("")
def list_tasks(project_id: str, status: Optional[str] = None):
    return mgr.list_tasks(project_id, status=status)


@router.post("/{task_id}/status")
def set_status(project_id: str, task_id: int, req: SetStatusRequest):
    try:
        return mgr.set_status(task_id, req.status, blocked_reason=req.blocked_reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
