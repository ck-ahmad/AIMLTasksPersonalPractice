"""
Conflict Checker (Phase 2).

Diffs extraction proposals against the existing Knowledge Store. Only
`decisions` carry real conflict risk (two contradictory decisions actively
mislead future sessions), so:
  - decisions: matched by normalized `topic`. Same topic + different wording
    -> queued as a pending conflict for human confirm/reject/merge.
    No existing decision with that topic -> auto-committed (low risk: it's
    additive, not contradictory).
  - tasks/bugs/requirements: always auto-committed (low-risk types per the
    doc's data-flow diagram) with a naive dedup on exact title/content match.
"""

from backend.core.base_repo import BaseRepo, now_iso
from backend.core.decision_manager import DecisionManager, normalize_topic
from backend.core.task_manager import TaskManager
from backend.core.bug_manager import BugManager
from backend.core.requirement_manager import RequirementManager


class ConflictChecker(BaseRepo):
    def __init__(self, db_path=None):
        super().__init__(db_path)
        self.decisions = DecisionManager(db_path)
        self.tasks = TaskManager(db_path)
        self.bugs = BugManager(db_path)
        self.requirements = RequirementManager(db_path)

    def process_extraction(self, project_id, extraction: dict, source_conversation_id=None):
        """
        Returns a summary: {"committed": {...}, "conflicts_raised": [...]}
        """
        committed = {"decisions": [], "tasks": [], "bugs": [], "requirements": []}
        conflicts_raised = []

        for d in extraction.get("decisions", []):
            topic = normalize_topic(d["decision"])
            existing = self.decisions.list_decisions(project_id, status="active", topic=topic)
            if existing:
                conflict_id = self._raise_conflict(
                    project_id, "decisions", existing[0]["id"], d, source_conversation_id
                )
                conflicts_raised.append(conflict_id)
            else:
                committed["decisions"].append(
                    self.decisions.create_decision(
                        project_id, d["decision"], reason=d.get("reason"),
                        alternatives_considered=d.get("alternatives_considered"),
                        topic=topic, source_conversation_id=source_conversation_id,
                    )
                )

        existing_task_titles = {t["title"].lower() for t in self.tasks.list_tasks(project_id)}
        for t in extraction.get("tasks", []):
            if t["title"].lower() not in existing_task_titles:
                committed["tasks"].append(
                    self.tasks.create_task(
                        project_id, t["title"], description=t.get("description"),
                        source_conversation_id=source_conversation_id,
                    )
                )

        existing_bug_titles = {b["title"].lower() for b in self.bugs.list_bugs(project_id)}
        for b in extraction.get("bugs", []):
            if b["title"].lower() not in existing_bug_titles:
                committed["bugs"].append(
                    self.bugs.create_bug(
                        project_id, b["title"], description=b.get("description"),
                        severity=b.get("severity", "medium"),
                        source_conversation_id=source_conversation_id,
                    )
                )

        existing_reqs = {r["content"].lower() for r in self.requirements.list_requirements(project_id)}
        for r in extraction.get("requirements", []):
            if r["content"].lower() not in existing_reqs:
                committed["requirements"].append(
                    self.requirements.create_requirement(
                        project_id, r["content"], kind=r.get("kind", "functional"),
                        priority=r.get("priority", "medium"),
                        source_conversation_id=source_conversation_id,
                    )
                )

        return {"committed": committed, "conflicts_raised": conflicts_raised}

    def _raise_conflict(self, project_id, entity_table, existing_id, proposed: dict, source_conversation_id):
        import json
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO conflicts
                   (project_id, entity_table, existing_id, proposed_content,
                    proposed_source_conversation_id, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'pending', ?)""",
                (project_id, entity_table, existing_id, json.dumps(proposed),
                 source_conversation_id, now_iso()),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def list_conflicts(self, project_id, status="pending"):
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM conflicts WHERE project_id = ? AND status = ? ORDER BY created_at DESC",
                (project_id, status),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def resolve_conflict(self, conflict_id, resolution: str):
        """
        resolution: "confirm" (proposed replaces existing, old superseded),
                    "reject" (drop the proposal),
                    "merge" (both kept active — rare, mostly for judgment calls)
        """
        import json
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM conflicts WHERE id = ?", (conflict_id,)).fetchone()
            if not row:
                raise ValueError(f"No conflict with id {conflict_id}")
            conflict = dict(row)
            proposed = json.loads(conflict["proposed_content"])

            if resolution == "confirm" and conflict["entity_table"] == "decisions":
                new_decision = self.decisions.create_decision(
                    conflict["project_id"], proposed["decision"],
                    reason=proposed.get("reason"),
                    alternatives_considered=proposed.get("alternatives_considered"),
                    source_conversation_id=conflict["proposed_source_conversation_id"],
                )
                self.decisions.supersede_decision(conflict["existing_id"], new_decision["id"])

            conn.execute(
                "UPDATE conflicts SET status = ?, resolved_at = ? WHERE id = ?",
                ("confirmed" if resolution == "confirm" else resolution, now_iso(), conflict_id),
            )
            conn.commit()
            return {"conflict_id": conflict_id, "resolution": resolution}
        finally:
            conn.close()
