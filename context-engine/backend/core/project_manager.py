"""
Project Manager

Responsibility (per architecture doc, Component table):
    CRUD for projects, project ID generation, status/phase tracking.

This is deliberately the very first piece of code in the system: every
other component (Memory Manager, Task Manager, Context Engine, ...)
references a project_id issued here, so nothing else can be built on
top of a broken or half-designed Project Manager.
"""

import random
import string
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from backend.db.database import get_connection, init_db

VALID_STATUSES = {"active", "paused", "archived"}


class ProjectNotFoundError(Exception):
    pass


class InvalidStatusError(Exception):
    pass


@dataclass
class Project:
    project_id: str
    name: str
    description: Optional[str] = None
    goals: Optional[str] = None
    status: str = "active"
    current_phase: Optional[str] = None
    repo_path: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_row(cls, row) -> "Project":
        return cls(**{k: row[k] for k in row.keys()})


class ProjectManager:
    """
    Owns project_id generation and all CRUD against the `projects` table.

    Usage:
        pm = ProjectManager()
        p = pm.create_project("Context Engine", description="...")
        pm.get_project(p.project_id)
        pm.list_projects(status="active")
        pm.update_project(p.project_id, current_phase="Phase 1")
        pm.set_status(p.project_id, "archived")
        pm.delete_project(p.project_id)
    """

    def __init__(self, db_path=None):
        self.db_path = db_path
        # Ensure schema exists before any operation is attempted.
        if db_path:
            init_db(db_path)
        else:
            init_db()

    def _connect(self):
        return get_connection(self.db_path) if self.db_path else get_connection()

    # ---------- ID generation ----------

    @staticmethod
    def _generate_id() -> str:
        """PRJ- followed by 6 random uppercase alphanumeric chars, e.g. PRJ-7F3A92."""
        suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"PRJ-{suffix}"

    def _unique_id(self, conn) -> str:
        """Generate an ID and retry on the (very unlikely) collision."""
        for _ in range(10):
            candidate = self._generate_id()
            row = conn.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (candidate,)
            ).fetchone()
            if row is None:
                return candidate
        # If we somehow collide 10 times in a row, something's very wrong.
        raise RuntimeError("Could not generate a unique project_id after 10 attempts")

    # ---------- CRUD ----------

    def create_project(
        self,
        name: str,
        description: str = None,
        goals: str = None,
        current_phase: str = None,
        repo_path: str = None,
    ) -> Project:
        if not name or not name.strip():
            raise ValueError("Project name is required")

        conn = self._connect()
        try:
            project_id = self._unique_id(conn)
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO projects
                    (project_id, name, description, goals, status,
                     current_phase, repo_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'active', ?, ?, ?, ?)
                """,
                (project_id, name.strip(), description, goals, current_phase, repo_path, now, now),
            )
            conn.commit()
            return self.get_project(project_id, _conn=conn)
        finally:
            conn.close()

    def get_project(self, project_id: str, _conn=None) -> Project:
        conn = _conn or self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if row is None:
                raise ProjectNotFoundError(f"No project with id {project_id}")
            return Project.from_row(row)
        finally:
            if _conn is None:
                conn.close()

    def list_projects(self, status: str = None) -> list[Project]:
        conn = self._connect()
        try:
            if status:
                rows = conn.execute(
                    "SELECT * FROM projects WHERE status = ? ORDER BY updated_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM projects ORDER BY updated_at DESC"
                ).fetchall()
            return [Project.from_row(r) for r in rows]
        finally:
            conn.close()

    def update_project(self, project_id: str, **fields) -> Project:
        """
        Update any subset of: name, description, goals, current_phase, repo_path.
        Use set_status() for status changes (it validates the value).
        """
        allowed = {"name", "description", "goals", "current_phase", "repo_path"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_project(project_id)

        conn = self._connect()
        try:
            # Make sure it exists first, for a clean error.
            self.get_project(project_id, _conn=conn)

            set_clause = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values())
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                f"UPDATE projects SET {set_clause}, updated_at = ? WHERE project_id = ?",
                (*values, now, project_id),
            )
            conn.commit()
            return self.get_project(project_id, _conn=conn)
        finally:
            conn.close()

    def set_status(self, project_id: str, status: str) -> Project:
        if status not in VALID_STATUSES:
            raise InvalidStatusError(
                f"'{status}' is not valid. Must be one of {sorted(VALID_STATUSES)}"
            )
        conn = self._connect()
        try:
            self.get_project(project_id, _conn=conn)
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "UPDATE projects SET status = ?, updated_at = ? WHERE project_id = ?",
                (status, now, project_id),
            )
            conn.commit()
            return self.get_project(project_id, _conn=conn)
        finally:
            conn.close()

    def delete_project(self, project_id: str) -> None:
        conn = self._connect()
        try:
            self.get_project(project_id, _conn=conn)  # raises if missing
            conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
            conn.commit()
        finally:
            conn.close()
