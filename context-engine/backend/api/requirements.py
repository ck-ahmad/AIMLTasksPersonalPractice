from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.core.requirement_manager import RequirementManager

router = APIRouter(prefix="/projects/{project_id}/requirements", tags=["requirements"])
mgr = RequirementManager()


class CreateRequirementRequest(BaseModel):
    content: str
    kind: str = "functional"
    priority: str = "medium"


@router.post("")
def create_requirement(project_id: str, req: CreateRequirementRequest):
    return mgr.create_requirement(project_id, **req.model_dump())


@router.get("")
def list_requirements(project_id: str, status: Optional[str] = None):
    return mgr.list_requirements(project_id, status=status)


@router.post("/{req_id}/status")
def update_status(project_id: str, req_id: int, status: str):
    return mgr.update_status(req_id, status)
