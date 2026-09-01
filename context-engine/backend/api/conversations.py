"""Phase 2: ingest a transcript, which triggers extraction + conflict checking."""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from backend.core.conversation_manager import ConversationManager
from backend.core.extraction_engine import extract
from backend.core.conflict_checker import ConflictChecker

router = APIRouter(prefix="/projects/{project_id}/conversations", tags=["conversations"])
conv_mgr = ConversationManager()
checker = ConflictChecker()


class IngestRequest(BaseModel):
    raw_text: str
    provider: str = "other"
    title: Optional[str] = None
    api_key: Optional[str] = None  # optional: use caller's own LLM key for extraction


@router.post("")
def ingest(project_id: str, req: IngestRequest):
    conversation = conv_mgr.ingest_conversation(
        project_id, req.raw_text, provider=req.provider, title=req.title
    )
    extraction = extract(req.raw_text, api_key=req.api_key)
    result = checker.process_extraction(project_id, extraction, source_conversation_id=conversation["id"])
    return {
        "conversation": conversation,
        "extraction_method": extraction.get("method"),
        **result,
    }


@router.get("")
def list_conversations(project_id: str):
    return conv_mgr.list_conversations(project_id)
