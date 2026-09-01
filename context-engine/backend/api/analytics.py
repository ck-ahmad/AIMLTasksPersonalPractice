from fastapi import APIRouter
from backend.core.analytics import AnalyticsEngine

router = APIRouter(prefix="/projects/{project_id}/analytics", tags=["analytics"])
mgr = AnalyticsEngine()


@router.get("/summary")
def summary(project_id: str):
    return mgr.get_summary(project_id)


@router.get("/snapshots")
def snapshots(project_id: str, limit: int = 20):
    return mgr.recent_snapshots(project_id, limit=limit)
