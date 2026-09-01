import os
import tempfile
from pathlib import Path
import pytest


@pytest.fixture
def db_path():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    p = Path(path)
    p.unlink()
    yield p
    if p.exists():
        p.unlink()
