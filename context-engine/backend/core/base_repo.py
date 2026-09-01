"""
Small shared helpers so decision/task/bug/requirement/memory managers
don't each reimplement "connect, run, fetch, close".
"""

from datetime import datetime, timezone
from backend.db.database import get_connection, init_db


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class BaseRepo:
    def __init__(self, db_path=None):
        self.db_path = db_path
        init_db(db_path) if db_path else init_db()

    def _connect(self):
        return get_connection(self.db_path) if self.db_path else get_connection()
