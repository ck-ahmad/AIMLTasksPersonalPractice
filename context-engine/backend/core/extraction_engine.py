"""
Extraction Engine (Phase 2).

Given a conversation transcript, proposes {decisions, tasks, bugs, requirements}
items. Per the architecture doc, this is genuinely an LLM classification
problem — regex alone under/over-fires — so the primary path calls an LLM.

Two backends, chosen automatically:
  1. LLM backend — used when an API key is available (ANTHROPIC_API_KEY env
     var, or one passed explicitly). Calls the Anthropic Messages API and
     asks for strict JSON.
  2. Rule-based fallback — used when no key is configured. Keyword/pattern
     heuristics (per the doc's own "v0 fallback" allowance). Clearly lower
     recall/precision than the LLM path — surfaced as `"method": "rule_based"`
     on the result so callers (and the conflict checker) know to weight it
     accordingly.

Either way, nothing is written to the Knowledge Store here — extraction only
*proposes*. Committing (via ConflictChecker) is a separate, confirmable step.
"""

import json
import os
import re
import urllib.request
import urllib.error

EXTRACTION_PROMPT = """You are extracting structured project memory from a raw \
conversation transcript between a developer and an AI coding assistant.

Return ONLY a JSON object (no markdown fences, no preamble) with this shape:
{{
  "decisions": [{{"decision": "...", "reason": "...", "alternatives_considered": "..."}}],
  "tasks": [{{"title": "...", "description": "..."}}],
  "bugs": [{{"title": "...", "description": "...", "severity": "low|medium|high|critical"}}],
  "requirements": [{{"content": "...", "kind": "functional|non_functional", "priority": "low|medium|high|critical"}}]
}}

Only include an item if the transcript actually states it — do not invent items.
If a category has nothing, return an empty list for it.

Transcript:
---
{transcript}
---
"""


def _call_anthropic(transcript: str, api_key: str, model: str = "claude-sonnet-4-6") -> dict:
    body = json.dumps({
        "model": model,
        "max_tokens": 1500,
        "messages": [{"role": "user", "content": EXTRACTION_PROMPT.format(transcript=transcript[:12000])}],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = "".join(block.get("text", "") for block in data.get("content", []))
    text = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(text)


# ---------- rule-based fallback ----------

_DECISION_PATTERNS = [
    r"(?:we(?:'ll| will)?|i(?:'ll| will)?|let's|decided to|going with|switch(?:ed|ing)? to)\s+use\s+([A-Za-z0-9_\-\. ]+?)(?:\s+instead of\s+([A-Za-z0-9_\-\. ]+))?[\.\n]",
    r"decided to\s+([^\.\n]+)[\.\n]",
]
_BUG_PATTERNS = [r"(?:bug|error|exception|traceback|fails?|crash(?:es|ing)?)[:\-]?\s*([^\.\n]{5,120})"]
_TASK_PATTERNS = [r"(?:TODO|need to|have to|should|must)\s*[:\-]?\s*([^\.\n]{5,120})"]


def _rule_based_extract(transcript: str) -> dict:
    decisions, bugs, tasks = [], [], []

    for pat in _DECISION_PATTERNS:
        for m in re.finditer(pat, transcript, flags=re.IGNORECASE):
            choice = m.group(1).strip() if m.group(1) else m.group(0).strip()
            alt = m.group(2).strip() if m.lastindex and m.lastindex >= 2 and m.group(2) else None
            decisions.append({
                "decision": f"Use {choice}" if not choice.lower().startswith("use") else choice,
                "reason": None,
                "alternatives_considered": alt,
            })

    for pat in _BUG_PATTERNS:
        for m in re.finditer(pat, transcript, flags=re.IGNORECASE):
            bugs.append({"title": m.group(1).strip(), "description": None, "severity": "medium"})

    for pat in _TASK_PATTERNS:
        for m in re.finditer(pat, transcript, flags=re.IGNORECASE):
            tasks.append({"title": m.group(1).strip(), "description": None})

    def _dedup(items, key):
        seen, out = set(), []
        for it in items:
            k = it[key].lower()
            if k not in seen:
                seen.add(k)
                out.append(it)
        return out

    return {
        "decisions": _dedup(decisions, "decision")[:10],
        "tasks": _dedup(tasks, "title")[:10],
        "bugs": _dedup(bugs, "title")[:10],
        "requirements": [],
    }


def extract(transcript: str, api_key: str = None) -> dict:
    """
    Returns:
        {"method": "llm"|"rule_based", "decisions": [...], "tasks": [...],
         "bugs": [...], "requirements": [...]}
    """
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if key:
        try:
            result = _call_anthropic(transcript, key)
            result["method"] = "llm"
            for k in ("decisions", "tasks", "bugs", "requirements"):
                result.setdefault(k, [])
            return result
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            # Fall through to rule-based rather than failing the whole ingest.
            result = _rule_based_extract(transcript)
            result["method"] = "rule_based"
            result["llm_error"] = str(e)
            return result

    result = _rule_based_extract(transcript)
    result["method"] = "rule_based"
    return result
