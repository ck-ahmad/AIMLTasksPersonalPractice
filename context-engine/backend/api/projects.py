"""
Phase 0 API surface: just enough to create/read/list/update/archive/delete
a project. No memory, tasks, or context-engine endpoints yet — those come
in their own phases.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.core.project_manager import (
    ProjectManager,
    ProjectNotFoundError,
    InvalidStatusError,
)

router = APIRouter(prefix="/projects", tags=["projects"])
pm = ProjectManager()


class CreateProjectRequest(BaseModel):
    name: str
    description: Optional[str] = None
    goals: Optional[str] = None
    current_phase: Optional[str] = None
    repo_path: Optional[str] = None


class UpdateProjectRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    goals: Optional[str] = None
    current_phase: Optional[str] = None
    repo_path: Optional[str] = None


class SetStatusRequest(BaseModel):
    status: str


@router.post("")
def create_project(req: CreateProjectRequest):
    project = pm.create_project(**req.model_dump())
    return project


@router.get("")
def list_projects(status: Optional[str] = None):
    return pm.list_projects(status=status)


@router.get("/{project_id}")
def get_project(project_id: str):
    try:
        return pm.get_project(project_id)
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{project_id}")
def update_project(project_id: str, req: UpdateProjectRequest):
    try:
        updates = {k: v for k, v in req.model_dump().items() if v is not None}
        return pm.update_project(project_id, **updates)
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{project_id}/status")
def set_status(project_id: str, req: SetStatusRequest):
    try:
        return pm.set_status(project_id, req.status)
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStatusError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{project_id}")
def delete_project(project_id: str):
    try:
        pm.delete_project(project_id)
        return {"deleted": project_id}
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
