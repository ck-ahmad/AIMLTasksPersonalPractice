from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.core.codebase_indexer import CodebaseIndexer

router = APIRouter(prefix="/projects/{project_id}", tags=["codebase"])
indexer = CodebaseIndexer()


class IndexRepoRequest(BaseModel):
    repo_path: str


@router.post("/index-repo")
def index_repo(project_id: str, req: IndexRepoRequest):
    try:
        return indexer.index_repo(project_id, req.repo_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/files")
def list_files(project_id: str, language: Optional[str] = None):
    return indexer.list_files(project_id, language=language)


@router.get("/files/{file_id}/entities")
def file_entities(project_id: str, file_id: int):
    return indexer.get_file_entities(file_id)
