"""
Generic Memory Manager: for freeform extracted memory that doesn't fit the
more structured decisions/tasks/bugs/requirements tables (type=solution,
explanation, architecture_change, question, todo).
"""

from backend.core.base_repo import BaseRepo, now_iso


class MemoryManager(BaseRepo):
    def create_memory(self, project_id, type, content, summary=None,
                       importance=3, source_conversation_id=None):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO memories
                   (project_id, type, content, summary, importance,
                    source_conversation_id, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
                (project_id, type, content, summary, importance,
                 source_conversation_id, now_iso(), now_iso()),
            )
            conn.commit()
            return self.get_memory(cur.lastrowid)
        finally:
            conn.close()

    def get_memory(self, memory_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_memories(self, project_id, type=None, status="active"):
        conn = self._connect()
        try:
            q, params = "SELECT * FROM memories WHERE project_id = ?", [project_id]
            if type:
                q += " AND type = ?"; params.append(type)
            if status:
                q += " AND status = ?"; params.append(status)
            q += " ORDER BY created_at DESC"
            return [dict(r) for r in conn.execute(q, params).fetchall()]
        finally:
            conn.close()
