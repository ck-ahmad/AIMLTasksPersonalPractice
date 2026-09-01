from backend.core.project_manager import ProjectManager
from backend.core.decision_manager import DecisionManager
from backend.core.task_manager import TaskManager
from backend.core.export_import import ExportImportManager


def test_export_then_import_roundtrip(db_path):
    pm = ProjectManager(db_path=db_path)
    p = pm.create_project("Export Test", description="roundtrip check")
    DecisionManager(db_path=db_path).create_decision(p.project_id, "Use PostgreSQL")
    TaskManager(db_path=db_path).create_task(p.project_id, "Set up CI")

    ei = ExportImportManager(db_path=db_path)
    bundle = ei.export_project(p.project_id)
    assert len(bundle["decisions"]) == 1
    assert len(bundle["tasks"]) == 1

    new_id = ei.import_project(bundle, new_project_id="PRJ-CLONE1")
    assert new_id == "PRJ-CLONE1"

    cloned_bundle = ei.export_project("PRJ-CLONE1")
    assert cloned_bundle["decisions"][0]["decision"] == "Use PostgreSQL"
    assert cloned_bundle["tasks"][0]["title"] == "Set up CI"


def test_export_markdown_summary(db_path):
    pm = ProjectManager(db_path=db_path)
    p = pm.create_project("MD Export Test")
    DecisionManager(db_path=db_path).create_decision(p.project_id, "Use Redis")

    ei = ExportImportManager(db_path=db_path)
    md = ei.export_markdown_summary(p.project_id)
    assert "Use Redis" in md
    assert p.name in md
