"""
Task Manager: tracks tasks/status, links tasks to decisions/files.
"""

import json
from backend.core.base_repo import BaseRepo, now_iso
from backend.core.timeline import TimelineManager

VALID_TASK_STATUSES = {"pending", "in_progress", "blocked", "done"}


class TaskManager(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.timeline = TimelineManager(db_path)

    def create_task(self, project_id, title, description=None, priority=3,
                     linked_files=None, linked_decision_id=None,
                     source_conversation_id=None):
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO tasks
                   (project_id, title, description, status, priority, linked_files,
                    linked_decision_id, source_conversation_id, created_at, updated_at)
                   VALUES (?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?)""",
                (project_id, title, description, priority,
                 json.dumps(linked_files or []), linked_decision_id,
                 source_conversation_id, now_iso(), now_iso()),
            )
            conn.commit()
            return self.get_task(cur.lastrowid)
        finally:
            conn.close()

    def get_task(self, task_id):
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["linked_files"] = json.loads(d["linked_files"] or "[]")
            return d
        finally:
            conn.close()

    def list_tasks(self, project_id, status=None):
        conn = self._connect()
        try:
            q, params = "SELECT * FROM tasks WHERE project_id = ?", [project_id]
            if status:
                q += " AND status = ?"
                params.append(status)
            q += " ORDER BY priority ASC, updated_at DESC"
            rows = conn.execute(q, params).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["linked_files"] = json.loads(d["linked_files"] or "[]")
                out.append(d)
            return out
        finally:
            conn.close()

    def set_status(self, task_id, status, blocked_reason=None):
        if status not in VALID_TASK_STATUSES:
            raise ValueError(f"Invalid task status: {status}")
        conn = self._connect()
        try:
            completed_at = now_iso() if status == "done" else None
            conn.execute(
                """UPDATE tasks SET status = ?, blocked_reason = ?, updated_at = ?,
                   completed_at = COALESCE(?, completed_at) WHERE id = ?""",
                (status, blocked_reason, now_iso(), completed_at, task_id),
            )
            conn.commit()
            task = self.get_task(task_id)
            if status == "done":
                self.timeline.log_event(task["project_id"], "task_completed", task["title"],
                                         related_id=task_id, related_table="tasks")
            return task
        finally:
            conn.close()
