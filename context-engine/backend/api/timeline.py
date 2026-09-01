from fastapi import APIRouter
from backend.core.timeline import TimelineManager

router = APIRouter(prefix="/projects/{project_id}/timeline", tags=["timeline"])
mgr = TimelineManager()


@router.get("")
def get_timeline(project_id: str, limit: int = 50):
    return mgr.get_timeline(project_id, limit=limit)
