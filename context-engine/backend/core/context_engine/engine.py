"""
The Context Engine — orchestrates Intent -> Retrieval -> Ranking ->
Compression/Dedup -> Budgeting -> Assembly, and logs a context_snapshot
row (Phase 4 transparency requirement: show exactly what's included and
the token math BEFORE it's copied/sent anywhere).
"""

import json
from dataclasses import asdict

from backend.core.base_repo import BaseRepo, now_iso
from backend.core.context_engine.intent import detect_intent
from backend.core.context_engine.retrieval import Retriever
from backend.core.context_engine.ranking import rank
from backend.core.context_engine.compression import compress, dedup_semantic
from backend.core.context_engine.budgeting import budget, TIER0_RESERVED_TOKENS
from backend.core.context_engine.assembly import assemble_markdown
from backend.core.embeddings import EmbeddingStore
from backend.core.token_estimator import estimate_tokens

DEFAULT_TOKEN_BUDGET = 3000


class ContextEngine(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.retriever = Retriever(db_path)
        self.embedding_store = EmbeddingStore(db_path)

    def _get_project(self, project_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
            if not row:
                raise ValueError(f"No project {project_id}")
            return dict(row)
        finally:
            conn.close()

    def _tech_stack(self, project_id):
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT name, version FROM tech_stack WHERE project_id = ?", (project_id,)
            ).fetchall()
            return [f"{r['name']} {r['version'] or ''}".strip() for r in rows]
        finally:
            conn.close()

    def generate(self, project_id: str, request_text: str, provider: str = "generic",
                  token_budget: int = DEFAULT_TOKEN_BUDGET, current_task_id: int = None,
                  mentioned_files: list[str] = None, preview_only: bool = True) -> dict:
        project = self._get_project(project_id)

        intent = detect_intent(request_text)
        candidates = self.retriever.retrieve(
            project_id, request_text, current_task_id=current_task_id,
            mentioned_files=mentioned_files,
        )
        full_memory_tokens = sum(c.token_cost for c in candidates) + TIER0_RESERVED_TOKENS

        ranked = rank(candidates, intent)
        ranked = compress(ranked)
        ranked = dedup_semantic(ranked, self.embedding_store)
        ranked = rank(ranked, intent)  # re-rank post-compression token costs before budgeting

        included, excluded = budget(ranked, token_budget)

        tier0_extra = {"tech_stack": self._tech_stack(project_id)}
        markdown = assemble_markdown(project, tier0_extra, included, request_text)

        optimized_tokens = estimate_tokens(markdown)
        reduction_pct = (
            round(100 * (1 - optimized_tokens / full_memory_tokens), 1)
            if full_memory_tokens else 0.0
        )

        included_item_ids = {}
        for item in included:
            included_item_ids.setdefault(item.table, []).append(item.entity_id)

        snapshot_id = self._log_snapshot(
            project_id, request_text, provider, markdown, included_item_ids,
            full_memory_tokens, optimized_tokens, reduction_pct,
        )

        return {
            "snapshot_id": snapshot_id,
            "intent": intent,
            "context_markdown": markdown,
            "included_item_ids": included_item_ids,
            "included_count": len(included),
            "excluded_count": len(excluded),
            "full_memory_token_est": full_memory_tokens,
            "optimized_token_est": optimized_tokens,
            "tokens_saved_est": full_memory_tokens - optimized_tokens,
            "reduction_pct": reduction_pct,
            "preview": preview_only,
        }

    def _log_snapshot(self, project_id, request_text, provider, markdown,
                       included_item_ids, full_tokens, optimized_tokens, reduction_pct):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO context_snapshots
                   (project_id, request_text, provider, generated_context, included_item_ids,
                    full_memory_token_est, optimized_token_est, tokens_saved_est, reduction_pct, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (project_id, request_text, provider, markdown, json.dumps(included_item_ids),
                 full_tokens, optimized_tokens, full_tokens - optimized_tokens, reduction_pct, now_iso()),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_snapshot(self, snapshot_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM context_snapshots WHERE id = ?", (snapshot_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
