"""
4.1 Intent Detection — cheap rule-based first pass. A real system falls back
to a small LLM classification call when rules don't match confidently; the
hook for that (`llm_classify`) is left as an explicit extension point rather
than wired to a network call by default, so this module works with zero
external dependencies out of the box.
"""

import re

INTENTS = ("bugfix", "feature", "question", "resume", "architecture", "general")

_PATTERNS = {
    "bugfix": re.compile(r"\b(fix|bug|error|crash|broken|fails?|failing|exception|traceback)\b", re.I),
    "feature": re.compile(r"\b(implement|add|build|create|new feature|support for)\b", re.I),
    "question": re.compile(r"\b(why|what|how|explain|does)\b", re.I),
    "resume": re.compile(r"\b(resume|continue|catch up|where (did |were )?we|what('s| is) next)\b", re.I),
    "architecture": re.compile(r"\b(architect|design|structure|refactor|schema|pattern)\b", re.I),
}

# Weight profiles consumed by ranking.py. Keys mirror the score() formula's terms.
INTENT_WEIGHTS = {
    "bugfix":       {"semantic": 0.25, "keyword": 0.25, "recency": 0.10, "importance": 0.10, "link": 0.30},
    "feature":      {"semantic": 0.30, "keyword": 0.25, "recency": 0.15, "importance": 0.15, "link": 0.15},
    "question":     {"semantic": 0.35, "keyword": 0.30, "recency": 0.10, "importance": 0.20, "link": 0.05},
    "resume":       {"semantic": 0.15, "keyword": 0.15, "recency": 0.40, "importance": 0.15, "link": 0.15},
    "architecture": {"semantic": 0.30, "keyword": 0.20, "recency": 0.10, "importance": 0.30, "link": 0.10},
    "general":      {"semantic": 0.35, "keyword": 0.25, "recency": 0.15, "importance": 0.15, "link": 0.10},
}


def detect_intent(request_text: str) -> str:
    scores = {intent: len(pat.findall(request_text)) for intent, pat in _PATTERNS.items()}
    best_intent = max(scores, key=scores.get)
    if scores[best_intent] == 0:
        return "general"
    return best_intent


def get_weights(intent: str) -> dict:
    return INTENT_WEIGHTS.get(intent, INTENT_WEIGHTS["general"])
