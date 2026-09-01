"""
Timeline logging. Every other manager calls log_event() after a meaningful
state change (decision made, task completed, bug found, ...) so the project
has one chronological narrative, independent of which table the fact lives in.
"""

from backend.core.base_repo import BaseRepo, now_iso


class TimelineManager(BaseRepo):
    def log_event(self, project_id, event_type, title, description=None,
                   related_id=None, related_table=None):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO timeline_events
                   (project_id, event_type, title, description, related_id, related_table, occurred_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (project_id, event_type, title, description, related_id, related_table, now_iso()),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_timeline(self, project_id, limit=50):
        conn = self._connect()
        try:
            rows = conn.execute(
                """SELECT * FROM timeline_events WHERE project_id = ?
                   ORDER BY occurred_at DESC LIMIT ?""",
                (project_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
