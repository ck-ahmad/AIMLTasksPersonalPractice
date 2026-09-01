"""
Conversation Manager: archives raw transcripts and their messages.
This is the "front door" for Phase 2 — every extraction run starts from
a conversation row created here.
"""

from backend.core.base_repo import BaseRepo, now_iso


def estimate_tokens_char_heuristic(text: str) -> int:
    """Fallback estimator: ~4 chars/token, labeled clearly as an estimate."""
    return max(1, len(text) // 4)


class ConversationManager(BaseRepo):
    def ingest_conversation(self, project_id, raw_text, provider="other",
                             title=None, messages=None):
        """
        messages: optional list of {"role": "user"|"assistant", "content": str}
        in order. If not given, the whole raw_text is stored as a single
        blob (still fine for extraction, which reads raw_text).
        """
        conn = self._connect()
        try:
            token_est = estimate_tokens_char_heuristic(raw_text)
            cur = conn.execute(
                """INSERT INTO conversations
                   (project_id, provider, title, raw_text, token_count_est, started_at, ended_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (project_id, provider, title, raw_text, token_est, now_iso(), now_iso(), now_iso()),
            )
            conv_id = cur.lastrowid
            for i, m in enumerate(messages or []):
                conn.execute(
                    "INSERT INTO messages (conversation_id, role, content, seq, created_at) VALUES (?, ?, ?, ?, ?)",
                    (conv_id, m["role"], m["content"], i, now_iso()),
                )
            conn.commit()
            return self.get_conversation(conv_id)
        finally:
            conn.close()

    def get_conversation(self, conversation_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_conversations(self, project_id):
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM conversations WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
