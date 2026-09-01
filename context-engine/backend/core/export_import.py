"""
Export/Import (Phase 7): serializes a project to a portable JSON bundle
(everything needed to fully reconstruct it) plus a human-readable Markdown
summary, and can rebuild a project from that bundle (e.g. moving machines,
or backing up before a risky operation).
"""

import json
from backend.core.base_repo import BaseRepo, now_iso

EXPORT_TABLES = [
    "tech_stack", "conversations", "messages", "memories", "decisions",
    "requirements", "tasks", "bugs", "files", "code_entities",
    "file_dependencies", "timeline_events", "context_snapshots", "conflicts",
]


class ExportImportManager(BaseRepo):
    def export_project(self, project_id: str) -> dict:
        conn = self._connect()
        try:
            project_row = conn.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not project_row:
                raise ValueError(f"No project {project_id}")

            bundle = {"format_version": 1, "exported_at": now_iso(), "project": dict(project_row)}

            for table in EXPORT_TABLES:
                if table in ("code_entities", "file_dependencies"):
                    # joined through files.project_id since these tables have no project_id column
                    rows = conn.execute(
                        f"""SELECT t.* FROM {table} t
                            JOIN files f ON f.id = t.file_id
                            WHERE f.project_id = ?""",
                        (project_id,),
                    ).fetchall()
                elif table == "messages":
                    rows = conn.execute(
                        """SELECT m.* FROM messages m
                           JOIN conversations c ON c.id = m.conversation_id
                           WHERE c.project_id = ?""",
                        (project_id,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        f"SELECT * FROM {table} WHERE project_id = ?", (project_id,)
                    ).fetchall()
                bundle[table] = [dict(r) for r in rows]

            return bundle
        finally:
            conn.close()

    def export_markdown_summary(self, project_id: str) -> str:
        bundle = self.export_project(project_id)
        p = bundle["project"]
        lines = [f"# {p['name']} ({p['project_id']})", "", p.get("description") or "", ""]
        lines.append(f"Status: {p['status']} | Phase: {p.get('current_phase') or 'n/a'}")
        lines.append("")
        for table, title in [
            ("decisions", "## Decisions"), ("tasks", "## Tasks"),
            ("bugs", "## Bugs"), ("requirements", "## Requirements"),
        ]:
            items = bundle.get(table, [])
            if not items:
                continue
            lines.append(title)
            for it in items:
                key_field = {"decisions": "decision", "tasks": "title",
                             "bugs": "title", "requirements": "content"}[table]
                lines.append(f"- {it[key_field]} (status: {it.get('status')})")
            lines.append("")
        return "\n".join(lines)

    def import_project(self, bundle: dict, new_project_id: str = None) -> str:
        """
        Rebuilds a project from an export_project() bundle. If new_project_id
        is given, remaps all rows to that id (useful for cloning); otherwise
        reuses the original project_id (fails if it already exists).
        """
        conn = self._connect()
        try:
            p = dict(bundle["project"])
            project_id = new_project_id or p["project_id"]
            p["project_id"] = project_id

            existing = conn.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if existing:
                raise ValueError(f"Project {project_id} already exists; pass new_project_id to clone")

            conn.execute(
                """INSERT INTO projects (project_id, name, description, goals, status,
                                          current_phase, repo_path, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (project_id, p["name"], p.get("description"), p.get("goals"), p.get("status", "active"),
                 p.get("current_phase"), p.get("repo_path"), p.get("created_at", now_iso()), now_iso()),
            )

            id_remap = {}  # (table, old_id) -> new_id, needed for FK-bearing tables like conversations

            for row in bundle.get("tech_stack", []):
                conn.execute(
                    "INSERT INTO tech_stack (project_id, category, name, version, notes, created_at) VALUES (?,?,?,?,?,?)",
                    (project_id, row.get("category"), row.get("name"), row.get("version"), row.get("notes"), row.get("created_at")),
                )

            for row in bundle.get("conversations", []):
                cur = conn.execute(
                    """INSERT INTO conversations (project_id, provider, title, raw_text, token_count_est,
                                                   started_at, ended_at, created_at) VALUES (?,?,?,?,?,?,?,?)""",
                    (project_id, row.get("provider"), row.get("title"), row.get("raw_text"),
                     row.get("token_count_est"), row.get("started_at"), row.get("ended_at"), row.get("created_at")),
                )
                id_remap[("conversations", row["id"])] = cur.lastrowid

            for row in bundle.get("messages", []):
                new_conv_id = id_remap.get(("conversations", row["conversation_id"]))
                if new_conv_id:
                    conn.execute(
                        "INSERT INTO messages (conversation_id, role, content, seq, created_at) VALUES (?,?,?,?,?)",
                        (new_conv_id, row.get("role"), row.get("content"), row.get("seq"), row.get("created_at")),
                    )

            for row in bundle.get("decisions", []):
                cur = conn.execute(
                    """INSERT INTO decisions (project_id, decision, reason, alternatives_considered, topic,
                                               status, decided_at, created_at) VALUES (?,?,?,?,?,?,?,?)""",
                    (project_id, row["decision"], row.get("reason"), row.get("alternatives_considered"),
                     row.get("topic"), row.get("status", "active"), row.get("decided_at"), row.get("created_at")),
                )
                id_remap[("decisions", row["id"])] = cur.lastrowid

            for row in bundle.get("requirements", []):
                conn.execute(
                    """INSERT INTO requirements (project_id, kind, content, priority, status, created_at)
                       VALUES (?,?,?,?,?,?)""",
                    (project_id, row.get("kind"), row["content"], row.get("priority", "medium"),
                     row.get("status", "proposed"), row.get("created_at")),
                )

            for row in bundle.get("tasks", []):
                linked_decision_new = id_remap.get(("decisions", row.get("linked_decision_id")))
                conn.execute(
                    """INSERT INTO tasks (project_id, title, description, status, blocked_reason, priority,
                                           linked_files, linked_decision_id, created_at, updated_at, completed_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (project_id, row["title"], row.get("description"), row.get("status", "pending"),
                     row.get("blocked_reason"), row.get("priority", 3), row.get("linked_files", "[]"),
                     linked_decision_new, row.get("created_at"), row.get("updated_at"), row.get("completed_at")),
                )

            for row in bundle.get("bugs", []):
                conn.execute(
                    """INSERT INTO bugs (project_id, title, description, status, severity, linked_files,
                                          created_at, resolved_at) VALUES (?,?,?,?,?,?,?,?)""",
                    (project_id, row["title"], row.get("description"), row.get("status", "open"),
                     row.get("severity", "medium"), row.get("linked_files", "[]"),
                     row.get("created_at"), row.get("resolved_at")),
                )

            for row in bundle.get("memories", []):
                conn.execute(
                    """INSERT INTO memories (project_id, type, content, summary, importance, status,
                                              created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)""",
                    (project_id, row.get("type"), row["content"], row.get("summary"),
                     row.get("importance", 3), row.get("status", "active"), row.get("created_at"), row.get("updated_at")),
                )

            file_id_remap = {}
            for row in bundle.get("files", []):
                cur = conn.execute(
                    """INSERT INTO files (project_id, relative_path, language, last_indexed_at,
                                           last_modified_at, size_bytes, summary) VALUES (?,?,?,?,?,?,?)
                       ON CONFLICT(project_id, relative_path) DO UPDATE SET summary=excluded.summary""",
                    (project_id, row["relative_path"], row.get("language"), row.get("last_indexed_at"),
                     row.get("last_modified_at"), row.get("size_bytes"), row.get("summary")),
                )
                new_file_id = conn.execute(
                    "SELECT id FROM files WHERE project_id = ? AND relative_path = ?",
                    (project_id, row["relative_path"]),
                ).fetchone()["id"]
                file_id_remap[row["id"]] = new_file_id

            for row in bundle.get("code_entities", []):
                new_file_id = file_id_remap.get(row["file_id"])
                if new_file_id:
                    conn.execute(
                        """INSERT INTO code_entities (file_id, entity_type, name, signature,
                                                        start_line, end_line, docstring) VALUES (?,?,?,?,?,?,?)""",
                        (new_file_id, row.get("entity_type"), row.get("name"), row.get("signature"),
                         row.get("start_line"), row.get("end_line"), row.get("docstring")),
                    )

            for row in bundle.get("file_dependencies", []):
                new_file_id = file_id_remap.get(row["file_id"])
                if new_file_id:
                    conn.execute(
                        "INSERT INTO file_dependencies (file_id, depends_on_path) VALUES (?,?)",
                        (new_file_id, row.get("depends_on_path")),
                    )

            for row in bundle.get("timeline_events", []):
                conn.execute(
                    """INSERT INTO timeline_events (project_id, event_type, title, description,
                                                      related_id, related_table, occurred_at)
                       VALUES (?,?,?,?,?,?,?)""",
                    (project_id, row.get("event_type"), row["title"], row.get("description"),
                     row.get("related_id"), row.get("related_table"), row.get("occurred_at")),
                )

            conn.commit()
            return project_id
        finally:
            conn.close()
