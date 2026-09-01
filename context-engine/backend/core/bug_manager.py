import json
from backend.core.base_repo import BaseRepo, now_iso
from backend.core.timeline import TimelineManager


class BugManager(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.timeline = TimelineManager(db_path)

    def create_bug(self, project_id, title, description=None, severity="medium",
                    linked_files=None, source_conversation_id=None):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO bugs
                   (project_id, title, description, status, severity, linked_files,
                    source_conversation_id, created_at)
                   VALUES (?, ?, ?, 'open', ?, ?, ?, ?)""",
                (project_id, title, description, severity,
                 json.dumps(linked_files or []), source_conversation_id, now_iso()),
            )
            conn.commit()
            bug_id = cur.lastrowid
            self.timeline.log_event(project_id, "bug_found", title,
                                     related_id=bug_id, related_table="bugs")
            return self.get_bug(bug_id)
        finally:
            conn.close()

    def get_bug(self, bug_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM bugs WHERE id = ?", (bug_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["linked_files"] = json.loads(d["linked_files"] or "[]")
            return d
        finally:
            conn.close()

    def list_bugs(self, project_id, status=None, severity=None):
        conn = self._connect()
        try:
            q, params = "SELECT * FROM bugs WHERE project_id = ?", [project_id]
            if status:
                q += " AND status = ?"; params.append(status)
            if severity:
                q += " AND severity = ?"; params.append(severity)
            q += " ORDER BY created_at DESC"
            out = []
            for r in conn.execute(q, params).fetchall():
                d = dict(r)
                d["linked_files"] = json.loads(d["linked_files"] or "[]")
                out.append(d)
            return out
        finally:
            conn.close()

    def resolve_bug(self, bug_id, status="fixed"):
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE bugs SET status = ?, resolved_at = ? WHERE id = ?",
                (status, now_iso(), bug_id),
            )
            conn.commit()
            return self.get_bug(bug_id)
        finally:
            conn.close()
