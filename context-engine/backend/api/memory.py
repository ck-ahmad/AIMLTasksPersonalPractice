from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.core.memory_manager import MemoryManager

router = APIRouter(prefix="/projects/{project_id}/memories", tags=["memories"])
mgr = MemoryManager()


class CreateMemoryRequest(BaseModel):
    type: str
    content: str
    summary: Optional[str] = None
    importance: int = 3


@router.post("")
def create_memory(project_id: str, req: CreateMemoryRequest):
    return mgr.create_memory(project_id, **req.model_dump())


@router.get("")
def list_memories(project_id: str, type: Optional[str] = None):
    return mgr.list_memories(project_id, type=type)
