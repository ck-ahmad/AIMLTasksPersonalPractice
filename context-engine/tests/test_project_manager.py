"""
Tests for Phase 0: ProjectManager.

Run with:
    pytest tests/test_project_manager.py -v
"""

import os
import tempfile
import pytest
from pathlib import Path

from backend.core.project_manager import (
    ProjectManager,
    ProjectNotFoundError,
    InvalidStatusError,
)


@pytest.fixture
def pm():
    """Fresh ProjectManager backed by a throwaway temp SQLite file per test."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_path = Path(path)
    db_path.unlink()  # let init_db create it fresh
    manager = ProjectManager(db_path=db_path)
    yield manager
    if db_path.exists():
        db_path.unlink()


def test_create_project_generates_id_with_prj_prefix(pm):
    project = pm.create_project("Context Engine")
    assert project.project_id.startswith("PRJ-")
    assert len(project.project_id) == len("PRJ-") + 6
    assert project.name == "Context Engine"
    assert project.status == "active"


def test_create_project_requires_name(pm):
    with pytest.raises(ValueError):
        pm.create_project("")
    with pytest.raises(ValueError):
        pm.create_project("   ")


def test_generated_ids_are_unique(pm):
    ids = {pm.create_project(f"Project {i}").project_id for i in range(25)}
    assert len(ids) == 25


def test_get_project_roundtrip(pm):
    created = pm.create_project("Test Project", description="desc", goals="goal A")
    fetched = pm.get_project(created.project_id)
    assert fetched.project_id == created.project_id
    assert fetched.description == "desc"
    assert fetched.goals == "goal A"


def test_get_missing_project_raises(pm):
    with pytest.raises(ProjectNotFoundError):
        pm.get_project("PRJ-DOESNT")


def test_list_projects_ordering_and_filter(pm):
    p1 = pm.create_project("First")
    p2 = pm.create_project("Second")
    pm.set_status(p2.project_id, "archived")

    all_projects = pm.list_projects()
    assert len(all_projects) == 2

    active_only = pm.list_projects(status="active")
    assert len(active_only) == 1
    assert active_only[0].project_id == p1.project_id

    archived_only = pm.list_projects(status="archived")
    assert len(archived_only) == 1
    assert archived_only[0].project_id == p2.project_id


def test_update_project_fields(pm):
    project = pm.create_project("Old Name")
    updated = pm.update_project(
        project.project_id, name="New Name", current_phase="Phase 1"
    )
    assert updated.name == "New Name"
    assert updated.current_phase == "Phase 1"
    assert updated.updated_at != project.updated_at or updated.updated_at is not None


def test_update_missing_project_raises(pm):
    with pytest.raises(ProjectNotFoundError):
        pm.update_project("PRJ-DOESNT", name="X")


def test_set_status_valid_and_invalid(pm):
    project = pm.create_project("Status Test")
    updated = pm.set_status(project.project_id, "paused")
    assert updated.status == "paused"

    with pytest.raises(InvalidStatusError):
        pm.set_status(project.project_id, "not_a_real_status")


def test_delete_project(pm):
    project = pm.create_project("To Delete")
    pm.delete_project(project.project_id)
    with pytest.raises(ProjectNotFoundError):
        pm.get_project(project.project_id)


def test_delete_missing_project_raises(pm):
    with pytest.raises(ProjectNotFoundError):
        pm.delete_project("PRJ-DOESNT")
