from backend.core.project_manager import ProjectManager
from backend.core.decision_manager import DecisionManager
from backend.core.task_manager import TaskManager
from backend.core.bug_manager import BugManager
from backend.core.context_engine.engine import ContextEngine
from backend.core.context_engine.intent import detect_intent


def _project(db_path):
    return ProjectManager(db_path=db_path).create_project(
        "Context Engine Test", description="A test project", goals="ship phase 3"
    )


def test_intent_detection():
    assert detect_intent("Fix the login bug that crashes on startup") == "bugfix"
    assert detect_intent("Implement a new user settings page") == "feature"
    assert detect_intent("Why did we choose Postgres?") == "question"
    assert detect_intent("Let's resume where we left off") == "resume"


def test_context_generation_includes_pinned_items_and_respects_budget(db_path):
    p = _project(db_path)
    dm = DecisionManager(db_path=db_path)
    tm = TaskManager(db_path=db_path)
    bm = BugManager(db_path=db_path)

    dm.create_decision(p.project_id, "Use PostgreSQL", reason="need transactions")
    task = tm.create_task(p.project_id, "Implement JWT refresh", description="refresh token rotation")
    bm.create_bug(p.project_id, "JWT refresh throws 500", severity="critical", description="fails after 15 min")

    engine = ContextEngine(db_path=db_path)
    result = engine.generate(
        p.project_id, "Fix the JWT refresh bug", token_budget=3000, current_task_id=task["id"],
    )

    assert result["intent"] == "bugfix"
    assert "PostgreSQL" in result["context_markdown"]
    assert "JWT refresh" in result["context_markdown"]
    assert result["optimized_token_est"] <= result["full_memory_token_est"]
    assert result["snapshot_id"] is not None

    snapshot = engine.get_snapshot(result["snapshot_id"])
    assert snapshot["project_id"] == p.project_id


def test_tiny_token_budget_still_includes_pinned_critical_bug(db_path):
    p = _project(db_path)
    bm = BugManager(db_path=db_path)
    bm.create_bug(p.project_id, "Data loss on crash", severity="critical", description="x" * 50)

    engine = ContextEngine(db_path=db_path)
    result = engine.generate(p.project_id, "what's broken", token_budget=50)
    assert "Data loss on crash" in result["context_markdown"]
