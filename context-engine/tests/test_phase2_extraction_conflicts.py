from backend.core.project_manager import ProjectManager
from backend.core.conversation_manager import ConversationManager
from backend.core.extraction_engine import extract, _rule_based_extract
from backend.core.conflict_checker import ConflictChecker
from backend.core.decision_manager import DecisionManager


def _project(db_path):
    return ProjectManager(db_path=db_path).create_project("Phase 2 Test")


def test_rule_based_extraction_finds_decision_and_bug():
    transcript = (
        "We decided to use PostgreSQL instead of MongoDB for better transactions.\n"
        "There's a bug: login fails with a 500 error on empty password.\n"
        "TODO: add rate limiting to the login endpoint.\n"
    )
    result = _rule_based_extract(transcript)
    assert any("postgres" in d["decision"].lower() for d in result["decisions"])
    assert len(result["bugs"]) >= 1
    assert len(result["tasks"]) >= 1


def test_extract_falls_back_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = extract("We decided to use Redis for caching.")
    assert result["method"] == "rule_based"


def test_conversation_ingest_and_conflict_flow(db_path):
    p = _project(db_path)
    conv_mgr = ConversationManager(db_path=db_path)
    checker = ConflictChecker(db_path=db_path)
    dm = DecisionManager(db_path=db_path)

    conv1 = conv_mgr.ingest_conversation(p.project_id, "We decided to use MongoDB.")
    extraction1 = extract(conv1["raw_text"])
    result1 = checker.process_extraction(p.project_id, extraction1, source_conversation_id=conv1["id"])
    assert len(result1["committed"]["decisions"]) == 1
    assert result1["conflicts_raised"] == []

    conv2 = conv_mgr.ingest_conversation(p.project_id, "We decided to use PostgreSQL for storage.")
    extraction2 = extract(conv2["raw_text"])
    # Force same topic to simulate a real semantic conflict regardless of wording heuristics
    extraction2["decisions"] = [{"decision": "Use MongoDB", "reason": "reconsidered", "alternatives_considered": None}]
    result2 = checker.process_extraction(p.project_id, extraction2, source_conversation_id=conv2["id"])
    assert len(result2["conflicts_raised"]) == 1

    conflicts = checker.list_conflicts(p.project_id)
    assert len(conflicts) == 1

    resolution = checker.resolve_conflict(conflicts[0]["id"], "confirm")
    assert resolution["resolution"] == "confirm"

    active_decisions = dm.list_decisions(p.project_id, status="active")
    assert len(active_decisions) == 1  # old one superseded, new one active
