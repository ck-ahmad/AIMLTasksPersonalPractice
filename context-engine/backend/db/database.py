"""
Database connection helper.

Keeps a single place responsible for:
- knowing where the SQLite file lives
- opening connections with sane defaults (row factory, foreign keys on)
- applying schema.sql on first run

Every other module should import `get_connection()` from here rather than
opening sqlite3 connections directly, so we have one place to change if the
storage layer ever moves (e.g. per-project db files instead of one shared db).
"""

import sqlite3
from pathlib import Path

# Default DB location: storage/context_engine.db at the project root.
# Phase 0 uses a single shared database; later phases may switch to
# one .db file per project under storage/projects/<PRJ-ID>/project.db —
# that's a storage-layer decision we can defer.
DB_DIR = Path(__file__).resolve().parent.parent.parent / "storage"
DB_PATH = DB_DIR / "context_engine.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a connection with foreign keys enabled and dict-like rows."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH) -> None:
    """Apply schema.sql. Safe to call repeatedly (schema uses IF NOT EXISTS)."""
    conn = get_connection(db_path)
    try:
        with open(schema_path, "r") as f:
            conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()
