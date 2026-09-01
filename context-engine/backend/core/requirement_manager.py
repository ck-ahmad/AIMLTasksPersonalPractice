from backend.core.base_repo import BaseRepo, now_iso


class RequirementManager(BaseRepo):
    def create_requirement(self, project_id, content, kind="functional",
                            priority="medium", source_conversation_id=None):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO requirements
                   (project_id, kind, content, priority, status, source_conversation_id, created_at)
                   VALUES (?, ?, ?, ?, 'proposed', ?, ?)""",
                (project_id, kind, content, priority, source_conversation_id, now_iso()),
            )
            conn.commit()
            return self.get_requirement(cur.lastrowid)
        finally:
            conn.close()

    def get_requirement(self, req_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM requirements WHERE id = ?", (req_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_requirements(self, project_id, status=None):
        conn = self._connect()
        try:
            q, params = "SELECT * FROM requirements WHERE project_id = ?", [project_id]
            if status:
                q += " AND status = ?"
                params.append(status)
            q += " ORDER BY created_at DESC"
            return [dict(r) for r in conn.execute(q, params).fetchall()]
        finally:
            conn.close()

    def update_status(self, req_id, status):
        conn = self._connect()
        try:
            conn.execute("UPDATE requirements SET status = ? WHERE id = ?", (status, req_id))
            conn.commit()
            return self.get_requirement(req_id)
        finally:
            conn.close()
