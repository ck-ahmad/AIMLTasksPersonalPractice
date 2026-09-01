from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.core.conflict_checker import ConflictChecker

router = APIRouter(prefix="/projects/{project_id}/conflicts", tags=["conflicts"])
checker = ConflictChecker()


class ResolveRequest(BaseModel):
    resolution: str  # confirm | reject | merge


@router.get("")
def list_conflicts(project_id: str, status: str = "pending"):
    return checker.list_conflicts(project_id, status=status)


@router.post("/{conflict_id}/resolve")
def resolve_conflict(project_id: str, conflict_id: int, req: ResolveRequest):
    try:
        return checker.resolve_conflict(conflict_id, req.resolution)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
