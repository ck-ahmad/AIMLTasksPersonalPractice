from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.core.base_repo import BaseRepo, now_iso

router = APIRouter(prefix="/projects/{project_id}/tech-stack", tags=["tech-stack"])
repo = BaseRepo()


class AddTechRequest(BaseModel):
    category: str
    name: str
    version: Optional[str] = None
    notes: Optional[str] = None


@router.post("")
def add_tech(project_id: str, req: AddTechRequest):
    conn = repo._connect()
    try:
        cur = conn.execute(
            "INSERT INTO tech_stack (project_id, category, name, version, notes, created_at) VALUES (?,?,?,?,?,?)",
            (project_id, req.category, req.name, req.version, req.notes, now_iso()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tech_stack WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.get("")
def list_tech(project_id: str):
    conn = repo._connect()
    try:
        rows = conn.execute("SELECT * FROM tech_stack WHERE project_id = ?", (project_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
