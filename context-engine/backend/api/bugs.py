from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.core.bug_manager import BugManager

router = APIRouter(prefix="/projects/{project_id}/bugs", tags=["bugs"])
mgr = BugManager()


class CreateBugRequest(BaseModel):
    title: str
    description: Optional[str] = None
    severity: str = "medium"
    linked_files: Optional[list[str]] = None


@router.post("")
def create_bug(project_id: str, req: CreateBugRequest):
    return mgr.create_bug(project_id, **req.model_dump())


@router.get("")
def list_bugs(project_id: str, status: Optional[str] = None, severity: Optional[str] = None):
    return mgr.list_bugs(project_id, status=status, severity=severity)


@router.post("/{bug_id}/resolve")
def resolve_bug(project_id: str, bug_id: int, status: str = "fixed"):
    return mgr.resolve_bug(bug_id, status=status)
