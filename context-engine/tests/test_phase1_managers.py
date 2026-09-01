from backend.core.project_manager import ProjectManager
from backend.core.decision_manager import DecisionManager, normalize_topic
from backend.core.task_manager import TaskManager
from backend.core.bug_manager import BugManager
from backend.core.requirement_manager import RequirementManager
from backend.core.timeline import TimelineManager


def _project(db_path):
    return ProjectManager(db_path=db_path).create_project("Phase 1 Test")


def test_decision_topic_normalization():
    assert normalize_topic("Use PostgreSQL") == normalize_topic("Switch to Postgresql")


def test_decision_create_and_list(db_path):
    p = _project(db_path)
    dm = DecisionManager(db_path=db_path)
    dm.create_decision(p.project_id, "Use PostgreSQL", reason="ACID needs")
    decisions = dm.list_decisions(p.project_id)
    assert len(decisions) == 1
    assert decisions[0]["topic"] == normalize_topic("Use PostgreSQL")


def test_decision_supersede_preserves_history(db_path):
    p = _project(db_path)
    dm = DecisionManager(db_path=db_path)
    old = dm.create_decision(p.project_id, "Use MongoDB")
    new = dm.create_decision(p.project_id, "Use PostgreSQL")
    dm.supersede_decision(old["id"], new["id"])
    old_after = dm.get_decision(old["id"])
    assert old_after["status"] == "superseded"
    assert old_after["superseded_by"] == new["id"]


def test_task_lifecycle_and_timeline(db_path):
    p = _project(db_path)
    tm = TaskManager(db_path=db_path)
    task = tm.create_task(p.project_id, "Fix login bug")
    assert task["status"] == "pending"
    tm.set_status(task["id"], "done")
    updated = tm.get_task(task["id"])
    assert updated["status"] == "done"
    assert updated["completed_at"] is not None

    tl = TimelineManager(db_path=db_path)
    events = tl.get_timeline(p.project_id)
    assert any(e["event_type"] == "task_completed" for e in events)


def test_bug_lifecycle(db_path):
    p = _project(db_path)
    bm = BugManager(db_path=db_path)
    bug = bm.create_bug(p.project_id, "Crash on startup", severity="critical")
    assert bug["status"] == "open"
    resolved = bm.resolve_bug(bug["id"])
    assert resolved["status"] == "fixed"
    assert resolved["resolved_at"] is not None


def test_requirement_status_update(db_path):
    p = _project(db_path)
    rm = RequirementManager(db_path=db_path)
    req = rm.create_requirement(p.project_id, "Must support offline mode")
    assert req["status"] == "proposed"
    updated = rm.update_status(req["id"], "accepted")
    assert updated["status"] == "accepted"
