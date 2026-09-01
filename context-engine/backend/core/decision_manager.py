"""
Decisions: the highest-stakes memory type, since conflicting decisions
(e.g. 'use Postgres' vs a later 'use MongoDB') actively mislead an AI
session if both are shown as current. `topic` is the normalization key
conflict_checker.py uses to detect that two decisions are "about the
same thing".
"""

import re
from backend.core.base_repo import BaseRepo, now_iso
from backend.core.timeline import TimelineManager


def normalize_topic(text: str) -> str:
    """
    Very small heuristic normalizer for MVP (per architecture doc §Notes):
    lowercase, strip punctuation, collapse whitespace, drop filler words.
    A real system would call an LLM tagging pass; this is the free,
    zero-latency v0 fallback and is deliberately swappable.
    """
    filler = {"the", "a", "an", "to", "for", "of", "use", "using", "switch", "switching"}
    text = re.sub(r"[^\w\s]", "", text.lower())
    words = [w for w in text.split() if w not in filler]
    return "_".join(sorted(set(words))) or "general"


class DecisionManager(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.timeline = TimelineManager(db_path)

    def create_decision(self, project_id, decision, reason=None,
                         alternatives_considered=None, topic=None,
                         source_conversation_id=None):
        topic = topic or normalize_topic(decision)
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO decisions
                   (project_id, decision, reason, alternatives_considered, topic,
                    source_conversation_id, status, decided_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
                (project_id, decision, reason, alternatives_considered, topic,
                 source_conversation_id, now_iso(), now_iso()),
            )
            conn.commit()
            new_id = cur.lastrowid
            self.timeline.log_event(project_id, "decision_made", decision,
                                     description=reason, related_id=new_id,
                                     related_table="decisions")
            return self.get_decision(new_id)
        finally:
            conn.close()

    def get_decision(self, decision_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_decisions(self, project_id, status="active", topic=None):
        conn = self._connect()
        try:
            q = "SELECT * FROM decisions WHERE project_id = ?"
            params = [project_id]
            if status:
                q += " AND status = ?"
                params.append(status)
            if topic:
                q += " AND topic = ?"
                params.append(topic)
            q += " ORDER BY decided_at DESC"
            rows = conn.execute(q, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def supersede_decision(self, old_id, new_decision_id):
        """Mark old_id as superseded by new_decision_id, preserving history."""
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE decisions SET status = 'superseded', superseded_by = ? WHERE id = ?",
                (new_decision_id, old_id),
            )
            conn.commit()
        finally:
            conn.close()
