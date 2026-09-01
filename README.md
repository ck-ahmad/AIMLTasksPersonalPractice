<div align="center">

# AI & ML Project Portfolio

*A collection of AI/ML projects — each self-contained, with its own stack, pipeline, and progress tracker.*

![Projects](https://img.shields.io/badge/projects-1-black?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-black?style=flat-square)

</div>

<br/>

## Index

| # | Project | Status |
|:-:|---|:-:|
| 1 | **[AI Research Paper Search Engine](#project-1--ai-research-paper-search-engine)** | ✅ In development |

New projects are added below as their own section over time.

<br/>

---

<br/>

## Project 1 — AI Research Paper Search Engine

<div align="center">

*A semantic search engine over a large arXiv corpus — built on embeddings, served through a vector database, headed toward a full-stack product.*

![Status](https://img.shields.io/badge/status-in%20development-e0a531?style=flat-square)
![Embeddings](https://img.shields.io/badge/embeddings-SBERT-black?style=flat-square)
![Vector DB](https://img.shields.io/badge/vector%20db-Qdrant-black?style=flat-square)

</div>

<br/>

### Overview

This project takes earlier embeddings work and extends it into a **production-grade semantic search system** for research papers. Given an arXiv corpus of paper IDs, titles, and abstracts, the pipeline cleans the data, generates dense vector embeddings with SBERT, indexes them in **Qdrant**, and supports nearest-neighbor semantic retrieval — with a topic classifier, REST API, and frontend planned to complete the product.

> Instead of keyword matching, the engine understands *meaning* — so a query like `"efficient transformers for long sequences"` surfaces relevant papers even when they never use those exact words.

<br/>

### Features

| | |
|---|---|
| **Semantic search** | Query → nearest-neighbor retrieval over paper embeddings, not just keyword overlap |
| **Clean, unified corpus** | Deduplicated, normalized arXiv metadata with a merged `title + abstract` column purpose-built for embedding |
| **SBERT embeddings** | Dense sentence-level vector representation of every paper |
| **Vector database backend** | Persistent Qdrant collection for scalable similarity search, replacing local file-based lookup |
| **Topic classification** | SBERT-based classifier for automatic category/topic tagging |
| **API-first design** *(planned)* | FastAPI service layer for programmatic access |
| **Web frontend** *(planned)* | A usable interface for searching and browsing results |

<br/>

### Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Data processing | `pandas` | Corpus cleaning & text-column construction |
| Embeddings | `sentence-transformers` (SBERT) | Dense semantic vector generation |
| Vector store | `Qdrant` | Persistent, production-grade similarity search |
| Classification | `transformers` | SBERT/BERT-based topic classifier |
| API layer | `FastAPI` *(planned)* | Serving search & classification endpoints |
| Frontend | TBD *(planned)* | User-facing search interface |

<br/>

### Pipeline

```mermaid
flowchart TD
    A[Raw arXiv Corpus] --> B[Clean Data<br/><sub>deduplicate, normalize fields</sub>]
    B --> C[Merge Text Column<br/><sub>title + abstract → one field</sub>]
    C --> D[Generate SBERT Embeddings<br/><sub>dense vector per paper</sub>]
    D --> E[Save Embeddings Locally<br/><sub>.npy / .pkl checkpoint</sub>]
    E --> F[Upload to Qdrant<br/><sub>persistent vector collection</sub>]
    F --> G[Semantic Search<br/><sub>query embedding → k-NN retrieval</sub>]
    G --> H[Topic Classifier<br/><sub>SBERT-based category tagging</sub>]
    H --> I[FastAPI Service<br/><sub>REST endpoints — next</sub>]
    I --> J[Frontend<br/><sub>end-user search experience — last</sub>]

    style A fill:#171b24,stroke:#5d6478,color:#e7e9ee
    style F fill:#1e2330,stroke:#e0a531,color:#e7e9ee
    style G fill:#1e2330,stroke:#5fb3a3,color:#e7e9ee
    style I fill:#171b24,stroke:#5d6478,color:#9aa3b5,stroke-dasharray: 4 3
    style J fill:#171b24,stroke:#5d6478,color:#9aa3b5,stroke-dasharray: 4 3
```

<sub>Solid nodes are built and working; dashed nodes are planned.</sub>

<br/>

### Progress

| Stage | Status |
|---|:---:|
| Clean data | ✅ Done |
| Create text column (title + abstract merge) | ✅ Done |
| Generate SBERT embeddings | ✅ Done |
| Save embeddings locally | ✅ Done |
| Upload embeddings to Qdrant | ✅ Done |
| Build semantic search (query → k-NN retrieval) | ✅ Done |
| Train SBERT/BERT classifier (topic/category) | ✅ Done — via SBERT & BERT |
| Serve through FastAPI | ⬜ Planned |
| Web frontend | ⬜ Planned |

**Current focus:** standing up a persistent Qdrant collection to move off local embedding files and support live semantic search queries, followed by the API layer and frontend.

<br/>

### Project Structure

```
ai-research-paper-search/
├── data/
│   ├── raw/                  # Original arXiv corpus
│   └── processed/            # Cleaned data + merged text column
├── embeddings/
│   ├── generate_embeddings.py
│   └── local_store/          # Locally saved embeddings (pre-Qdrant)
├── vector_db/
│   └── qdrant_upload.py      # Upload pipeline to Qdrant
├── search/
│   └── semantic_search.py    # Query → nearest-neighbor retrieval
├── classifier/
│   └── train_classifier.py   # SBERT-based topic classifier
├── api/                      # FastAPI service (planned)
├── frontend/                 # Web UI (planned)
├── requirements.txt
└── README.md
```

<br/>

### Getting Started

**Prerequisites**
- Python 3.10+
- A running Qdrant instance (local Docker or Qdrant Cloud)

**Installation**

```bash
git clone https://github.com/ck-ahmad/ai-research-paper-search.git
cd ai-research-paper-search
pip install -r requirements.txt
```

**Run the pipeline**

```bash
# 1. Clean the corpus
python data/clean_data.py

# 2. Generate SBERT embeddings
python embeddings/generate_embeddings.py

# 3. Upload embeddings to Qdrant
python vector_db/qdrant_upload.py

# 4. Run a semantic search query
python search/semantic_search.py --query "efficient attention mechanisms"
```

<br/>

### Roadmap

- [ ] Serve search + classification through a **FastAPI** backend
- [ ] Add authentication & rate limiting for the API
- [ ] Build a lightweight **frontend** (search bar, results list, filters by topic)
- [ ] Add re-ranking (e.g. cross-encoder) for higher-precision top results
- [ ] Deploy end-to-end (API + Qdrant + frontend) to a cloud host

<br/>

---

<br/>

## Contributing

Contributions, issues, and feature suggestions are welcome — open a PR or file an issue.

## License

This project is licensed under the MIT License.<div align="center">

# AI & ML Project Portfolio

*A collection of AI/ML projects — each self-contained, with its own stack, pipeline, and progress tracker.*

![Projects](https://img.shields.io/badge/projects-2-black?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-black?style=flat-square)

</div>

<br/>

## Index

| # | Project | Status |
|:-:|---|:-:|
| 1 | **[AI Research Paper Search Engine](#project-1--ai-research-paper-search-engine)** | ✅ In development |
| 2 | **[Local AI Context Optimization & Project Memory System](#project-2--local-ai-context-optimization--project-memory-system)** | ✅ Done |

New projects are added below as their own section over time.

<br/>

---

<br/>

## Project 1 — AI Research Paper Search Engine

<div align="center">

*A semantic search engine over a large arXiv corpus — built on embeddings, served through a vector database, headed toward a full-stack product.*

![Status](https://img.shields.io/badge/status-in%20development-e0a531?style=flat-square)
![Embeddings](https://img.shields.io/badge/embeddings-SBERT-black?style=flat-square)
![Vector DB](https://img.shields.io/badge/vector%20db-Qdrant-black?style=flat-square)

</div>

<br/>

### Overview

This project takes earlier embeddings work and extends it into a **production-grade semantic search system** for research papers. Given an arXiv corpus of paper IDs, titles, and abstracts, the pipeline cleans the data, generates dense vector embeddings with SBERT, indexes them in **Qdrant**, and supports nearest-neighbor semantic retrieval — with a topic classifier, REST API, and frontend planned to complete the product.

> Instead of keyword matching, the engine understands *meaning* — so a query like `"efficient transformers for long sequences"` surfaces relevant papers even when they never use those exact words.

<br/>

### Features

| | |
|---|---|
| **Semantic search** | Query → nearest-neighbor retrieval over paper embeddings, not just keyword overlap |
| **Clean, unified corpus** | Deduplicated, normalized arXiv metadata with a merged `title + abstract` column purpose-built for embedding |
| **SBERT embeddings** | Dense sentence-level vector representation of every paper |
| **Vector database backend** | Persistent Qdrant collection for scalable similarity search, replacing local file-based lookup |
| **Topic classification** | SBERT-based classifier for automatic category/topic tagging |
| **API-first design** *(planned)* | FastAPI service layer for programmatic access |
| **Web frontend** *(planned)* | A usable interface for searching and browsing results |

<br/>

### Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Data processing | `pandas` | Corpus cleaning & text-column construction |
| Embeddings | `sentence-transformers` (SBERT) | Dense semantic vector generation |
| Vector store | `Qdrant` | Persistent, production-grade similarity search |
| Classification | `transformers` | SBERT/BERT-based topic classifier |
| API layer | `FastAPI` *(planned)* | Serving search & classification endpoints |
| Frontend | TBD *(planned)* | User-facing search interface |

<br/>

### Pipeline

```mermaid
flowchart TD
    A[Raw arXiv Corpus] --> B[Clean Data<br/><sub>deduplicate, normalize fields</sub>]
    B --> C[Merge Text Column<br/><sub>title + abstract → one field</sub>]
    C --> D[Generate SBERT Embeddings<br/><sub>dense vector per paper</sub>]
    D --> E[Save Embeddings Locally<br/><sub>.npy / .pkl checkpoint</sub>]
    E --> F[Upload to Qdrant<br/><sub>persistent vector collection</sub>]
    F --> G[Semantic Search<br/><sub>query embedding → k-NN retrieval</sub>]
    G --> H[Topic Classifier<br/><sub>SBERT-based category tagging</sub>]
    H --> I[FastAPI Service<br/><sub>REST endpoints — next</sub>]
    I --> J[Frontend<br/><sub>end-user search experience — last</sub>]

    style A fill:#171b24,stroke:#5d6478,color:#e7e9ee
    style F fill:#1e2330,stroke:#e0a531,color:#e7e9ee
    style G fill:#1e2330,stroke:#5fb3a3,color:#e7e9ee
    style I fill:#171b24,stroke:#5d6478,color:#9aa3b5,stroke-dasharray: 4 3
    style J fill:#171b24,stroke:#5d6478,color:#9aa3b5,stroke-dasharray: 4 3
```

<sub>Solid nodes are built and working; dashed nodes are planned.</sub>

<br/>

### Progress

| Stage | Status |
|---|:---:|
| Clean data | ✅ Done |
| Create text column (title + abstract merge) | ✅ Done |
| Generate SBERT embeddings | ✅ Done |
| Save embeddings locally | ✅ Done |
| Upload embeddings to Qdrant | ✅ Done |
| Build semantic search (query → k-NN retrieval) | ✅ Done |
| Train SBERT/BERT classifier (topic/category) | ✅ Done — via SBERT & BERT |
| Serve through FastAPI | ⬜ Planned |
| Web frontend | ⬜ Planned |

**Current focus:** standing up a persistent Qdrant collection to move off local embedding files and support live semantic search queries, followed by the API layer and frontend.

<br/>

### Project Structure

```
ai-research-paper-search/
├── data/
│   ├── raw/                  # Original arXiv corpus
│   └── processed/            # Cleaned data + merged text column
├── embeddings/
│   ├── generate_embeddings.py
│   └── local_store/          # Locally saved embeddings (pre-Qdrant)
├── vector_db/
│   └── qdrant_upload.py      # Upload pipeline to Qdrant
├── search/
│   └── semantic_search.py    # Query → nearest-neighbor retrieval
├── classifier/
│   └── train_classifier.py   # SBERT-based topic classifier
├── api/                      # FastAPI service (planned)
├── frontend/                 # Web UI (planned)
├── requirements.txt
└── README.md
```

<br/>

### Getting Started

**Prerequisites**
- Python 3.10+
- A running Qdrant instance (local Docker or Qdrant Cloud)

**Installation**

```bash
git clone https://github.com/ck-ahmad/ai-research-paper-search.git
cd ai-research-paper-search
pip install -r requirements.txt
```

**Run the pipeline**

```bash
# 1. Clean the corpus
python data/clean_data.py

# 2. Generate SBERT embeddings
python embeddings/generate_embeddings.py

# 3. Upload embeddings to Qdrant
python vector_db/qdrant_upload.py

# 4. Run a semantic search query
python search/semantic_search.py --query "efficient attention mechanisms"
```

<br/>

### Roadmap

- [ ] Serve search + classification through a **FastAPI** backend
- [ ] Add authentication & rate limiting for the API
- [ ] Build a lightweight **frontend** (search bar, results list, filters by topic)
- [ ] Add re-ranking (e.g. cross-encoder) for higher-precision top results
- [ ] Deploy end-to-end (API + Qdrant + frontend) to a cloud host

<br/>

---

<br/>

## Project 2 — Local AI Context Optimization & Project Memory System

<div align="center">

*A local-first "project brain" for AI-assisted development — captures decisions, tasks, and bugs from your conversations, then re-assembles only what's relevant into a ranked, token-budgeted brief for your next AI session.*

![Status](https://img.shields.io/badge/status-done-5fb3a3?style=flat-square)
![Backend](https://img.shields.io/badge/backend-FastAPI-black?style=flat-square)
![Storage](https://img.shields.io/badge/storage-SQLite-black?style=flat-square)

</div>

<br/>

### Overview

Every new AI conversation about an existing project starts from zero — you re-paste context, or the AI re-derives it by reading files, burning tokens and losing decisions that never made it back into one place. This project moves that source of truth out of chat history and into a structure you own, then retrieves only what's relevant per request instead of dumping everything, every time.

Built in eight phases: project management, structured memory (decisions/tasks/bugs/requirements), conversation ingestion with LLM-assisted extraction and conflict detection, a full context engine (intent detection → retrieval → ranking → compression → token budgeting), analytics, a codebase indexer, local semantic search, and import/export — plus a zero-build dashboard tying it all together.

<br/>

### Features

| | |
|---|---|
| **Structured memory** | Decisions, tasks, bugs, and requirements — each with status, priority, and a timeline entry, not just freeform notes |
| **Conflict detection** | A new decision that contradicts an existing one (e.g. Postgres vs. MongoDB) is queued for human confirm/reject/merge instead of silently overwriting history |
| **Context Engine** | Given a request, ranks and token-budgets the most relevant facts — intent detection, keyword + semantic + metadata retrieval, greedy-knapsack budgeting |
| **Transparency preview** | Nothing is sent anywhere automatically — every context package shows exactly what's included and the token math before it's copied out |
| **Local semantic search** | A dependency-free hashed-TF-IDF embedder — no GPU, no model download — swappable for a real local model later |
| **Codebase indexer** | Walks a linked repo and extracts file-level + lightweight symbol data (Python, JS/TS) |
| **Provider adapters** | Claude / ChatGPT / Gemini / generic — format-only for MVP, no API keys required |
| **Export / import** | Portable JSON bundle + Markdown summary for backup or migration |

<br/>

### Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Backend | `FastAPI` | REST API across all eight phases |
| Storage | `SQLite` + `FTS5` | Relational store + full-text search, zero external services |
| Embeddings | Dependency-free hashed TF-IDF | Local semantic search without a GPU or model download |
| Extraction | Anthropic API *(optional)* / regex fallback | LLM-assisted extraction when a key is supplied, heuristic fallback otherwise |
| Frontend | Vanilla HTML/CSS/JS | Zero-build operator dashboard served by FastAPI |
| Testing | `pytest` | 28 tests, one file per phase |

<br/>

### Pipeline

```mermaid
flowchart LR
    subgraph capture ["Capture"]
        A[Conversation<br/>transcript] --> B[Extraction Engine<br/>LLM or rule-based]
        B --> C{Conflict<br/>Checker}
        C -->|new fact| D[(Knowledge Store)]
        C -->|contradicts existing| E[Pending conflict<br/>→ human review]
        E -->|confirmed| D
    end

    subgraph retrieve ["Retrieve, on your next request"]
        F[Your request] --> G[Intent Detection]
        G --> H[Retrieval<br/>keyword + semantic + metadata]
        D --> H
        H --> I[Ranking]
        I --> J[Compression + dedup]
        J --> K[Token Budgeting]
        K --> L[/PROJECT_CONTEXT.md/]
    end

    L --> M[Review + copy into<br/>Claude / ChatGPT / Cursor]

    style D fill:#1e2330,stroke:#e0a531,color:#e7e9ee
    style L fill:#1e2330,stroke:#5fb3a3,color:#e7e9ee
    style E fill:#1e2330,stroke:#d9695f,color:#e7e9ee
```

<br/>

### Progress

| Phase | Capability | Status |
|:-:|---|:-:|
| 0 | Project CRUD, ID generation | ✅ Done |
| 1 | Decisions · Tasks · Bugs · Requirements · Timeline | ✅ Done |
| 2 | Conversation ingestion → extraction → conflict detection | ✅ Done |
| 3 | Context Engine (intent → retrieval → ranking → budgeting) | ✅ Done |
| 4 | Token analytics + transparency preview | ✅ Done |
| 5 | Codebase indexer (files, symbols, dependencies) | ✅ Done |
| 6 | Local semantic search | ✅ Done |
| 7 | Import/export, dashboard | ✅ Done |

**Current focus:** none — all planned phases complete; next candidate work is a real local embedding model behind the existing `EmbeddingBackend` interface, and a tree-sitter pass for deeper codebase indexing.

<br/>

### Project Structure

```
context-engine/
├── backend/
│   ├── api/                  FastAPI routes — one file per resource
│   ├── core/
│   │   ├── *_manager.py      decisions · tasks · bugs · requirements · timeline
│   │   ├── extraction_engine.py
│   │   ├── conflict_checker.py
│   │   ├── codebase_indexer.py
│   │   ├── embeddings.py
│   │   ├── analytics.py
│   │   ├── export_import.py
│   │   ├── providers/        Claude / ChatGPT / Gemini / generic adapters
│   │   └── context_engine/   intent → retrieval → ranking → compression → budgeting
│   ├── db/schema.sql
│   └── main.py
├── frontend/                 zero-build dashboard (HTML/CSS/vanilla JS)
└── tests/                    28 tests, one file per phase
```

<br/>

### Getting Started

**Prerequisites**
- Python 3.10+

**Installation & run**

```bash
git clone https://github.com/ck-ahmad/context-engine.git
cd context-engine
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

| | |
|---|---|
| API + interactive docs | `http://localhost:8000/docs` |
| Dashboard | `http://localhost:8000/app` |

```bash
# run the test suite
PYTHONPATH=. pytest tests/ -v
```

<br/>

### Roadmap

- [ ] Swap in a real local embedding model behind the existing `EmbeddingBackend` interface
- [ ] Tree-sitter-based codebase indexing for deeper symbol/relationship extraction
- [ ] Direct provider `send()` integration (optional, keyed) instead of copy/paste only
- [ ] Multi-project cross-search

<br/>

---

<br/>

## Contributing

Contributions, issues, and feature suggestions are welcome — open a PR or file an issue.

## License

This project is licensed under the MIT License.
