# AI & ML Project Portfolio

![Projects](https://img.shields.io/badge/projects-1-black)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-black)

A collection of AI/ML projects — each one self-contained with its own stack, pipeline, and progress tracker. New projects are added below as separate sections over time.

## Projects Index

| # | Project | Status |
|---|---|---|
| 1 | [AI Research Paper Search Engine](#-project-1-ai-research-paper-search-engine) | 🚧 In Progress |

---

## 🔎 Project 1: AI Research Paper Search Engine

> A semantic search engine over a large arXiv corpus — built on embeddings, served through a vector database, and headed toward a full-stack search product.

![Status](https://img.shields.io/badge/status-in%20development-yellow)

### 📖 Overview

This project takes the embeddings work from earlier experiments and extends it into a **production-grade semantic search system** for research papers. Given an arXiv corpus of paper IDs, titles, and abstracts, the pipeline cleans the data, generates dense vector embeddings with SBERT, indexes them in **Qdrant**, and supports nearest-neighbor semantic retrieval — with a topic classifier, REST API, and frontend planned to complete the product.

Instead of keyword matching, the engine understands *meaning* — so a query like `"efficient transformers for long sequences"` surfaces relevant papers even if they never use those exact words.

---

### ✨ Features

- **Semantic search** — query → nearest-neighbor retrieval over paper embeddings, not just keyword overlap
- **Clean, unified corpus** — deduplicated and normalized arXiv metadata with a merged `title + abstract` text column purpose-built for embedding
- **SBERT embeddings** — dense sentence-level vector representations of every paper
- **Vector database backend** — Qdrant collection for scalable, persistent similarity search (replacing local file-based lookup)
- **Topic classification** — SBERT-based classifier for automatic category/topic tagging
- **API-first design** *(planned)* — FastAPI service layer for programmatic access
- **Web frontend** *(planned)* — a usable interface for searching and browsing results

---

### 🛠️ Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Data processing | `pandas` | Corpus cleaning & text-column construction |
| Embeddings | `sentence-transformers` (SBERT) | Dense semantic vector generation |
| Vector store | `Qdrant` | Persistent, production-grade similarity search |
| Classification | `transformers` | SBERT/BERT-based topic classifier |
| API layer | `FastAPI` | Serving search & classification endpoints *(planned)* |
| Frontend | TBD | User-facing search interface *(planned)* |

---

### 🧩 Pipeline

```
Raw arXiv Corpus
      │
      ▼
 Clean Data ──────────────► Deduplicate, normalize fields
      │
      ▼
 Merge Text Column ───────► title + abstract → single "text" field
      │
      ▼
 Generate SBERT Embeddings ► Dense vector per paper
      │
      ▼
 Save Embeddings Locally ──► Interim checkpoint (.npy / .pkl)
      │
      ▼
 Upload to Qdrant ─────────► Persistent vector collection
      │
      ▼
 Semantic Search ──────────► Query embedding → k-NN retrieval
      │
      ▼
 Topic Classifier ─────────► SBERT-based category tagging
      │
      ▼
 FastAPI Service (next) ───► REST endpoints for search & classification
      │
      ▼
 Frontend (last) ──────────► End-user search experience
```

---

### 📊 Progress

| Stage | Status |
|---|:---:|
| Clean data | ✅ Done |
| Create text column (title + abstract merge) | ✅ Done |
| Generate SBERT embeddings | ✅ Done |
| Save embeddings locally | ✅ Done |
| Upload embeddings to Qdrant | ✅ Done |
| Build semantic search (query → k-NN retrieval) | ✅ Done |
| Train SBERT/BERT classifier (topic/category) | ✅ Done (via SBERT) |
| Serve via FastAPI | ⏳ Later |
| Build frontend | ⏳ Last |

**Current focus:** standing up a persistent Qdrant collection to move off local embedding files and support live semantic search queries, followed by the API layer and frontend.

---

### 📁 Project Structure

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
├── api/                       # FastAPI service (planned)
├── frontend/                  # Web UI (planned)
├── requirements.txt
└── README.md
```

---

### 🚀 Getting Started

### Prerequisites
- Python 3.10+
- A running Qdrant instance (local Docker or Qdrant Cloud)

### Installation

```bash
git clone https://github.com/ck-ahmad/ai-research-paper-search.git
cd ai-research-paper-search
pip install -r requirements.txt
```

### Run the pipeline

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

---

### 🗺️ Roadmap

- [ ] Serve search + classification through a **FastAPI** backend
- [ ] Add authentication & rate limiting for the API
- [ ] Build a lightweight **frontend** (search bar, results list, filters by topic)
- [ ] Add re-ranking (e.g. cross-encoder) for higher-precision top results
- [ ] Deploy end-to-end (API + Qdrant + frontend) to a cloud host

---

## 🤝 Contributing

Contributions, issues, and feature suggestions are welcome. Feel free to open a PR or file an issue.

---

## 📄 License

This project is licensed under the MIT License.
