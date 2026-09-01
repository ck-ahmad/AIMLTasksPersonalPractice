"""
Codebase Indexer (Phase 5).

Per the architecture doc's own scoping: "MVP should scope this to file-level
+ lightweight symbol extraction (regex/tree-sitter for common languages),
not a full compiler-grade analyzer." This is exactly that — a walk over a
linked repo that records files, a best-effort symbol table (functions/
classes via regex, currently Python + JS/TS), and import-style dependencies.
"""

import os
import re
from pathlib import Path

from backend.core.base_repo import BaseRepo, now_iso

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".pytest_cache"}
LANGUAGE_BY_EXT = {
    ".py": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".java": "java",
    ".go": "go", ".rb": "ruby", ".md": "markdown", ".json": "json",
    ".html": "html", ".css": "css", ".sql": "sql",
}

_PY_DEF_RE = re.compile(r"^[ \t]*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)", re.MULTILINE)
_PY_CLASS_RE = re.compile(r"^[ \t]*class\s+(\w+)", re.MULTILINE)
_PY_IMPORT_RE = re.compile(r"^[ \t]*(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))", re.MULTILINE)

_JS_FUNC_RE = re.compile(
    r"(?:function\s+(\w+)\s*\(|const\s+(\w+)\s*=\s*(?:async\s*)?\(?[^=]*=>|(\w+)\s*\([^)]*\)\s*{)"
)
_JS_IMPORT_RE = re.compile(r"""import.*?from\s+['"]([^'"]+)['"]|require\(['"]([^'"]+)['"]\)""")


def _extract_python_symbols(text: str):
    entities = []
    for m in _PY_DEF_RE.finditer(text):
        start_line = text[:m.start()].count("\n") + 1
        entities.append({
            "entity_type": "function", "name": m.group(1),
            "signature": f"def {m.group(1)}({m.group(2)})",
            "start_line": start_line, "end_line": None, "docstring": None,
        })
    for m in _PY_CLASS_RE.finditer(text):
        start_line = text[:m.start()].count("\n") + 1
        entities.append({
            "entity_type": "class", "name": m.group(1),
            "signature": f"class {m.group(1)}",
            "start_line": start_line, "end_line": None, "docstring": None,
        })
    deps = []
    for m in _PY_IMPORT_RE.finditer(text):
        deps.append(m.group(1) or m.group(2))
    return entities, deps


def _extract_js_symbols(text: str):
    entities = []
    for m in _JS_FUNC_RE.finditer(text):
        name = m.group(1) or m.group(2) or m.group(3)
        if not name:
            continue
        start_line = text[:m.start()].count("\n") + 1
        entities.append({
            "entity_type": "function", "name": name, "signature": None,
            "start_line": start_line, "end_line": None, "docstring": None,
        })
    deps = [m.group(1) or m.group(2) for m in _JS_IMPORT_RE.finditer(text)]
    return entities, deps


def _summarize_file(relative_path: str, text: str, language: str) -> str:
    """Cheap heuristic summary: first docstring/comment, else first non-blank line."""
    if language == "python":
        m = re.search(r'"""(.*?)"""', text, re.DOTALL)
        if m:
            return m.group(1).strip().split("\n")[0][:200]
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "//", "/*", "*")):
            return line[:200]
    return f"{relative_path} ({language})"


class CodebaseIndexer(BaseRepo):
    def index_repo(self, project_id: str, repo_path: str, max_file_bytes: int = 500_000):
        repo = Path(repo_path)
        if not repo.exists() or not repo.is_dir():
            raise FileNotFoundError(f"repo_path does not exist or is not a directory: {repo_path}")

        conn = self._connect()
        indexed_files = 0
        try:
            for dirpath, dirnames, filenames in os.walk(repo):
                dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
                for fname in filenames:
                    ext = Path(fname).suffix.lower()
                    if ext not in LANGUAGE_BY_EXT:
                        continue
                    full_path = Path(dirpath) / fname
                    try:
                        size = full_path.stat().st_size
                        if size > max_file_bytes:
                            continue
                        text = full_path.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue

                    relative_path = str(full_path.relative_to(repo))
                    language = LANGUAGE_BY_EXT[ext]
                    summary = _summarize_file(relative_path, text, language)

                    cur = conn.execute(
                        """INSERT INTO files (project_id, relative_path, language, last_indexed_at,
                                               last_modified_at, size_bytes, summary)
                           VALUES (?, ?, ?, ?, ?, ?, ?)
                           ON CONFLICT(project_id, relative_path) DO UPDATE SET
                               language=excluded.language, last_indexed_at=excluded.last_indexed_at,
                               size_bytes=excluded.size_bytes, summary=excluded.summary
                           """,
                        (project_id, relative_path, language, now_iso(), now_iso(), size, summary),
                    )
                    file_row = conn.execute(
                        "SELECT id FROM files WHERE project_id = ? AND relative_path = ?",
                        (project_id, relative_path),
                    ).fetchone()
                    file_id = file_row["id"]

                    conn.execute("DELETE FROM code_entities WHERE file_id = ?", (file_id,))
                    conn.execute("DELETE FROM file_dependencies WHERE file_id = ?", (file_id,))

                    if language == "python":
                        entities, deps = _extract_python_symbols(text)
                    elif language in ("javascript", "typescript"):
                        entities, deps = _extract_js_symbols(text)
                    else:
                        entities, deps = [], []

                    for e in entities:
                        conn.execute(
                            """INSERT INTO code_entities
                               (file_id, entity_type, name, signature, start_line, end_line, docstring)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (file_id, e["entity_type"], e["name"], e["signature"],
                             e["start_line"], e["end_line"], e["docstring"]),
                        )
                    for dep in deps:
                        if dep:
                            conn.execute(
                                "INSERT INTO file_dependencies (file_id, depends_on_path) VALUES (?, ?)",
                                (file_id, dep),
                            )
                    indexed_files += 1
            conn.commit()
            return {"indexed_files": indexed_files}
        finally:
            conn.close()

    def list_files(self, project_id, language=None):
        conn = self._connect()
        try:
            q, params = "SELECT * FROM files WHERE project_id = ?", [project_id]
            if language:
                q += " AND language = ?"; params.append(language)
            q += " ORDER BY relative_path"
            return [dict(r) for r in conn.execute(q, params).fetchall()]
        finally:
            conn.close()

    def get_file_entities(self, file_id):
        conn = self._connect()
        try:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM code_entities WHERE file_id = ?", (file_id,)
            ).fetchall()]
        finally:
            conn.close()
