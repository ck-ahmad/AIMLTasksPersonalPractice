"""Phase 3/4: generate + preview context, and fetch a past snapshot."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.core.context_engine.engine import ContextEngine, DEFAULT_TOKEN_BUDGET
from backend.core.providers.registry import get_adapter

router = APIRouter(prefix="/projects/{project_id}/context", tags=["context"])
engine = ContextEngine()


class GenerateContextRequest(BaseModel):
    request_text: str
    provider: str = "generic"
    token_budget: int = DEFAULT_TOKEN_BUDGET
    current_task_id: Optional[int] = None
    mentioned_files: Optional[list[str]] = None


@router.post("/generate")
def generate_context(project_id: str, req: GenerateContextRequest):
    """
    Always a *preview* — per the doc's Section 17 transparency requirement,
    nothing is auto-sent anywhere. The response includes the full token
    breakdown and exactly which items were included, for the user to approve.
    """
    try:
        result = engine.generate(
            project_id, req.request_text, provider=req.provider,
            token_budget=req.token_budget, current_task_id=req.current_task_id,
            mentioned_files=req.mentioned_files, preview_only=True,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    adapter = get_adapter(req.provider)
    result["context_markdown"] = adapter.format_context(result["context_markdown"])
    return result


@router.get("/snapshots/{snapshot_id}")
def get_snapshot(project_id: str, snapshot_id: int):
    snapshot = engine.get_snapshot(snapshot_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return snapshot
