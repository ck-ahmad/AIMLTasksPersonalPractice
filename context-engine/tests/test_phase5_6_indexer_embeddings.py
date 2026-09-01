import textwrap
from pathlib import Path

from backend.core.project_manager import ProjectManager
from backend.core.codebase_indexer import CodebaseIndexer
from backend.core.embeddings import HashingTfidfBackend, cosine_similarity, EmbeddingStore


def _project(db_path):
    return ProjectManager(db_path=db_path).create_project("Indexer Test")


def test_codebase_indexer_extracts_python_symbols(db_path, tmp_path):
    p = _project(db_path)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "auth.py").write_text(textwrap.dedent('''
        """Auth service."""
        import os
        from typing import Optional

        class AuthService:
            def login(self, username, password):
                pass

        def refresh_token(token):
            pass
    '''))

    indexer = CodebaseIndexer(db_path=db_path)
    result = indexer.index_repo(p.project_id, str(repo))
    assert result["indexed_files"] == 1

    files = indexer.list_files(p.project_id)
    assert len(files) == 1
    assert files[0]["language"] == "python"

    entities = indexer.get_file_entities(files[0]["id"])
    names = {e["name"] for e in entities}
    assert "AuthService" in names
    assert "refresh_token" in names


def test_embedding_backend_similarity():
    backend = HashingTfidfBackend()
    v1 = backend.embed("fix the login authentication bug")
    v2 = backend.embed("resolve the login auth error")
    v3 = backend.embed("bake a chocolate cake recipe")
    assert cosine_similarity(v1, v2) > cosine_similarity(v1, v3)


def test_embedding_store_caches_vector(db_path):
    store = EmbeddingStore(db_path=db_path)
    v1 = store.get_or_create("decisions", 1, "Use PostgreSQL")
    v2 = store.get_or_create("decisions", 1, "Use PostgreSQL")
    assert v1 == v2
