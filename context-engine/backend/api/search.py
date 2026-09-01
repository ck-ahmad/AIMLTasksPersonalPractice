"""Cross-entity natural-language search, reusing the context engine's retriever."""

from fastapi import APIRouter
from backend.core.context_engine.retrieval import Retriever

router = APIRouter(tags=["search"])
retriever = Retriever()


@router.get("/search")
def search(q: str, project_id: str):
    items = retriever.retrieve(project_id, q)
    items.sort(key=lambda i: max(i.keyword_score, i.semantic_score), reverse=True)
    return [
        {"table": i.table, "id": i.entity_id, "label": i.label, "text": i.text}
        for i in items[:25]
    ]
