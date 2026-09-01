from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.core.decision_manager import DecisionManager

router = APIRouter(prefix="/projects/{project_id}/decisions", tags=["decisions"])
mgr = DecisionManager()


class CreateDecisionRequest(BaseModel):
    decision: str
    reason: Optional[str] = None
    alternatives_considered: Optional[str] = None
    topic: Optional[str] = None


@router.post("")
def create_decision(project_id: str, req: CreateDecisionRequest):
    return mgr.create_decision(project_id, **req.model_dump())


@router.get("")
def list_decisions(project_id: str, status: Optional[str] = "active"):
    return mgr.list_decisions(project_id, status=status)
