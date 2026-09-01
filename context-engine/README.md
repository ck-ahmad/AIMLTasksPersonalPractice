# Local AI Context Optimization & Project Memory System

A local-first "project brain" independent of any AI vendor: it captures
decisions, tasks, bugs, and requirements from your AI conversations, then
builds a token-budgeted, ranked context package for your *next* AI session —
instead of you re-pasting the whole project history every time.

Implements all phases from the architecture doc (v1.0):

| Phase | What it is | Where |
|---|---|---|
| 0 | Project Manager (CRUD, ID generation) | `backend/core/project_manager.py` |
| 1 | Decisions / Tasks / Bugs / Requirements + Timeline | `backend/core/{decision,task,bug,requirement}_manager.py`, `timeline.py` |
| 2 | Conversation ingestion + Extraction Engine + Conflict Checker | `conversation_manager.py`, `extraction_engine.py`, `conflict_checker.py` |
| 3 | Context Engine v0 (intent → retrieval → ranking → budgeting) | `backend/core/context_engine/` |
| 4 | Token Analytics + transparency preview | `analytics.py`, `context_engine/engine.py` |
| 5 | Codebase Indexer (file + symbol level) | `codebase_indexer.py` |
| 6 | Semantic search (local embeddings) | `embeddings.py` |
| 7 | Import/Export, dashboard | `export_import.py`, `frontend/` |

## Run it

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

- API root: http://localhost:8000/  (docs at `/docs`)
- Dashboard: http://localhost:8000/app

## Test it

```bash
PYTHONPATH=. pytest tests/ -v
```

28 tests cover every phase (project CRUD, decision conflict detection,
extraction fallback, context ranking/budgeting, codebase indexing,
embedding similarity, export/import round-trips).

## Design notes / where I deviated from the doc, and why

- **Extraction Engine** calls the real Anthropic API when an
  `ANTHROPIC_API_KEY` is supplied (env var or per-request), and falls back to
  a regex/keyword extractor otherwise. The fallback is intentionally lower
  recall — it's the "works with zero setup" path, not the recommended one.
- **Semantic search (Phase 6)** ships a dependency-free local TF-IDF-over-
  hashed-terms embedder (`HashingTfidfBackend`) instead of downloading a
  sentence-transformers model. It matches the doc's own caution against
  requiring a beefy local model, and is behind a small `EmbeddingBackend`
  interface — swap in a real local model later without touching any caller.
  Semantic search is also skipped entirely below a 20-item corpus, per the
  doc's "keyword + recency + importance will carry most value early on"
  guidance.
- **Codebase Indexer** uses regex-based symbol extraction for Python/JS/TS
  (functions, classes, imports) rather than a full AST/tree-sitter pass —
  matches the doc's explicit MVP scoping.
- **Frontend** is a single static HTML/CSS/JS dashboard (no build step),
  served by FastAPI at `/app`. It covers every phase's CRUD + the context
  generation preview + analytics, without the overhead of a separate
  React/Vite toolchain — matches the doc's "a CLI-only v0 is also viable"
  allowance, just with a browser instead of a terminal.
- **Provider Adapters** are all "format markdown, no API key required" for
  MVP, exactly as the doc specifies — direct `send()` is a no-op stub unless
  a caller supplies a key.

## What's still genuinely hard (per the doc's own honesty section)

Extraction quality and conflict topic-matching are heuristic in the
fallback path — expect false positives/negatives until you wire up the LLM
extraction path with a real API key. The conflict checker's `normalize_topic`
is a simple word-set normalizer, not semantic matching — two decisions about
"database choice" phrased very differently may not be detected as the same
topic. A production version would use an LLM tagging call here, as the doc
notes.
