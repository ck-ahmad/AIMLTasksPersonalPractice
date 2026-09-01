"""
4.2 Retrieval — three strategies run over all relevant tables, per the doc:
  - Keyword (FTS5)
  - Semantic (embeddings, only worth it once corpus is non-trivial)
  - Metadata filters (always pull current/open/recent items regardless of match)
"""

from datetime import datetime, timezone
import math

from backend.core.base_repo import BaseRepo
from backend.core.embeddings import EmbeddingStore, cosine_similarity
from backend.core.context_engine.items import ContextItem

SEMANTIC_MIN_CORPUS = 20  # below this, skip semantic search per the doc's guidance

_TABLE_FTS = {
    "decisions": ("decisions_fts", "decision", "decisions", "decision"),
    "tasks": ("tasks_fts", "title", "tasks", "title"),
    "bugs": ("bugs_fts", "title", "bugs", "title"),
    "requirements": ("requirements_fts", "content", "requirements", "content"),
    "memories": ("memory_fts", "content", "memories", "content"),
    "files": ("files_fts", "relative_path", "files", "relative_path"),
}


def _recency_score(created_at: str) -> float:
    if not created_at:
        return 0.3
    try:
        ts = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        age_days = max(0.0, (datetime.now(timezone.utc) - ts).total_seconds() / 86400)
    except ValueError:
        return 0.3
    half_life = 14.0  # score halves every 2 weeks
    return math.exp(-age_days * math.log(2) / half_life)


def _row_text(table: str, row: dict) -> str:
    if table == "decisions":
        return f"{row['decision']}. {row.get('reason') or ''}"
    if table == "tasks":
        return f"{row['title']}. {row.get('description') or ''}"
    if table == "bugs":
        return f"{row['title']}. {row.get('description') or ''}"
    if table == "requirements":
        return row["content"]
    if table == "memories":
        return row.get("summary") or row["content"]
    if table == "files":
        return f"{row['relative_path']}: {row.get('summary') or ''}"
    return ""


def _row_label(table: str, row: dict) -> str:
    return {
        "decisions": "Decision",
        "tasks": f"Task ({row.get('status', 'pending')})",
        "bugs": f"Bug ({row.get('severity', 'medium')}, {row.get('status', 'open')})",
        "requirements": f"Requirement ({row.get('priority', 'medium')})",
        "memories": f"Memory ({row.get('type', 'note')})",
        "files": "File",
    }.get(table, table)


class Retriever(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.embedding_store = EmbeddingStore(db_path)

    def _corpus_size(self, conn, project_id) -> int:
        total = 0
        for table in ("decisions", "tasks", "bugs", "requirements", "memories"):
            row = conn.execute(
                f"SELECT COUNT(*) as c FROM {table} WHERE project_id = ?", (project_id,)
            ).fetchone()
            total += row["c"]
        return total

    def retrieve(self, project_id: str, request_text: str, current_task_id: int = None,
                  mentioned_files: list[str] = None) -> list[ContextItem]:
        conn = self._connect()
        mentioned_files = mentioned_files or []
        items: dict[tuple, ContextItem] = {}

        try:
            corpus_size = self._corpus_size(conn, project_id)
            use_semantic = corpus_size >= SEMANTIC_MIN_CORPUS
            query_vec = self.embedding_store.embed_query(request_text) if use_semantic else None

            # ---- Keyword (FTS5) ----
            fts_query = " OR ".join(f'"{w}"' for w in request_text.split() if len(w) > 2) or request_text
            for table, (fts_table, fts_col, base_table, _) in _TABLE_FTS.items():
                if base_table == "files":
                    continue  # file retrieval handled via mentioned_files below
                try:
                    rows = conn.execute(
                        f"""SELECT {base_table}.* FROM {fts_table}
                            JOIN {base_table} ON {base_table}.id = {fts_table}.rowid
                            WHERE {fts_table} MATCH ? AND {base_table}.project_id = ?
                            LIMIT 25""",
                        (fts_query, project_id),
                    ).fetchall()
                except Exception:
                    rows = []
                for r in rows:
                    row = dict(r)
                    if row.get("status") == "superseded" or row.get("status") == "rejected":
                        continue
                    item = self._make_item(table, row)
                    item.keyword_score = 1.0
                    items[item.key()] = item

            # ---- Semantic ----
            if use_semantic:
                for table in ("decisions", "tasks", "bugs", "requirements", "memories"):
                    rows = conn.execute(
                        f"SELECT * FROM {table} WHERE project_id = ?", (project_id,)
                    ).fetchall()
                    for r in rows:
                        row = dict(r)
                        if row.get("status") in ("superseded", "rejected"):
                            continue
                        text = _row_text(table, row)
                        vec = self.embedding_store.get_or_create(table, row["id"], text)
                        sim = cosine_similarity(query_vec, vec)
                        if sim <= 0.05:
                            continue
                        key = (table, row["id"])
                        if key in items:
                            items[key].semantic_score = max(items[key].semantic_score, sim)
                        else:
                            item = self._make_item(table, row)
                            item.semantic_score = sim
                            items[key] = item

            # ---- Metadata filters (always pulled regardless of match) ----
            open_bugs = conn.execute(
                "SELECT * FROM bugs WHERE project_id = ? AND status IN ('open','investigating') "
                "ORDER BY CASE severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1 "
                "WHEN 'medium' THEN 2 ELSE 3 END LIMIT 10",
                (project_id,),
            ).fetchall()
            for r in open_bugs:
                row = dict(r)
                key = ("bugs", row["id"])
                item = items.get(key) or self._make_item("bugs", row)
                if row.get("severity") == "critical":
                    item.pinned = True
                items[key] = item

            recent_decisions = conn.execute(
                "SELECT * FROM decisions WHERE project_id = ? AND status = 'active' "
                "ORDER BY decided_at DESC LIMIT 1",
                (project_id,),
            ).fetchall()
            for r in recent_decisions:
                row = dict(r)
                key = ("decisions", row["id"])
                item = items.get(key) or self._make_item("decisions", row)
                item.pinned = True
                items[key] = item

            if current_task_id:
                row = conn.execute(
                    "SELECT * FROM tasks WHERE id = ? AND project_id = ?",
                    (current_task_id, project_id),
                ).fetchone()
                if row:
                    row = dict(row)
                    key = ("tasks", row["id"])
                    item = items.get(key) or self._make_item("tasks", row)
                    item.pinned = True
                    item.linked = True
                    items[key] = item

            for path in mentioned_files:
                row = conn.execute(
                    "SELECT * FROM files WHERE project_id = ? AND relative_path LIKE ?",
                    (project_id, f"%{path}%"),
                ).fetchone()
                if row:
                    row = dict(row)
                    key = ("files", row["id"])
                    item = items.get(key) or self._make_item("files", row)
                    item.linked = True
                    items[key] = item

            # link bonus: tasks/bugs that mention one of the mentioned_files in linked_files
            if mentioned_files:
                for table in ("tasks", "bugs"):
                    for key, item in list(items.items()):
                        if key[0] != table:
                            continue
                        row = conn.execute(
                            f"SELECT linked_files FROM {table} WHERE id = ?", (item.entity_id,)
                        ).fetchone()
                        if row and row["linked_files"]:
                            if any(f in row["linked_files"] for f in mentioned_files):
                                item.linked = True

            return list(items.values())
        finally:
            conn.close()

    def _make_item(self, table: str, row: dict) -> ContextItem:
        importance_raw = row.get("importance")
        if importance_raw is not None:
            importance = min(1.0, max(0.0, importance_raw / 5.0))
        elif table == "bugs":
            importance = {"critical": 1.0, "high": 0.8, "medium": 0.5, "low": 0.3}.get(row.get("severity"), 0.5)
        elif table == "requirements":
            importance = {"critical": 1.0, "high": 0.8, "medium": 0.5, "low": 0.3}.get(row.get("priority"), 0.5)
        else:
            importance = 0.6

        text = _row_text(table, row)
        created_at = row.get("created_at") or row.get("decided_at")
        item = ContextItem(
            table=table, entity_id=row["id"], text=text,
            label=_row_label(table, row), created_at=created_at,
            importance=importance,
        )
        item.recency_score = _recency_score(created_at)
        item.token_cost = max(10, len(text) // 4)
        return item
