from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.core.export_import import ExportImportManager

router = APIRouter(prefix="/projects/{project_id}", tags=["export-import"])
mgr = ExportImportManager()


@router.get("/export")
def export_project(project_id: str):
    try:
        return mgr.export_project(project_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/export/markdown")
def export_markdown(project_id: str):
    try:
        return {"markdown": mgr.export_markdown_summary(project_id)}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


class ImportRequest(BaseModel):
    bundle: dict
    new_project_id: Optional[str] = None


@router.post("/import")
def import_project(project_id: str, req: ImportRequest):
    # project_id in the path is unused (bundle carries its own / new_project_id),
    # kept only so the route reads naturally as "/projects/{id}/import".
    try:
        new_id = mgr.import_project(req.bundle, new_project_id=req.new_project_id)
        return {"imported_project_id": new_id}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
