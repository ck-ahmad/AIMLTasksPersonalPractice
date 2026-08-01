"""
AI Research Paper Embedding Pipeline

Description:
This script retrieves AI research papers from a PostgreSQL database,
generates semantic embeddings using the SentenceTransformer
(all-MiniLM-L6-v2) model, stores the embeddings in a local ChromaDB
vector database, and exports the embedded data to a JSON file.

Workflow:
1. Connect to PostgreSQL.
2. Fetch research paper IDs and text.
3. Generate sentence embeddings.
4. Save embeddings, IDs, and documents to a JSON file.
5. Store the same data in ChromaDB for semantic search.
"""
"""
AI Research Paper Embedding Pipeline (Overnight-safe, resumable)

Key difference from the earlier version: instead of encoding all 287k
documents in one giant call and only saving at the very end, this
processes in chunks and checkpoints after each chunk. If the process
is killed (crash, power loss, laptop sleep, etc.), rerunning the script
picks up where it left off instead of starting over.
"""

import os
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import json
import time
import pandas as pd
import torch
from sqlalchemy import create_engine
from sentence_transformers import SentenceTransformer
import chromadb

CHECKPOINT_FILE = "embedding_checkpoint.json"
JSONL_OUTPUT = "research_paper_embeddings.jsonl"  # one JSON object per line
CHUNK_SIZE = 5000  # docs per chunk — tune smaller if you want more frequent checkpoints


def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r") as f:
            return json.load(f)
    return {"processed_ids": []}


def save_checkpoint(checkpoint):
    # Write to a temp file then rename — atomic, so a crash mid-write
    # can't corrupt the checkpoint file itself.
    tmp = CHECKPOINT_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(checkpoint, f)
    os.replace(tmp, CHECKPOINT_FILE)


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    n_cores = os.cpu_count() or 4
    print(f"⚙️  Using device: {device} | CPU cores available: {n_cores}", flush=True)

    if device == "cpu":
        torch.set_num_threads(max(1, n_cores // 2))

    client = chromadb.PersistentClient("./AI_research_paper_ChromaDB_local")
    collection = client.get_or_create_collection(name="ai_research_paper_embedding")

    model = SentenceTransformer("all-MiniLM-L6-v2", device=device)

    engine = create_engine(
        "postgresql://scraper_user:newpassword@localhost:5432/research_papers"
    )
    df = pd.read_sql('SELECT id, "Text" FROM papers;', engine)
    df["id"] = df["id"].astype(str)
    df["Text"] = df["Text"].fillna("").str.slice(0, 4000)

    checkpoint = load_checkpoint()
    done_ids = set(checkpoint["processed_ids"])
    remaining = df[~df["id"].isin(done_ids)]

    print(f"📄 {len(df)} total documents | {len(done_ids)} already done | {len(remaining)} remaining", flush=True)

    if len(remaining) == 0:
        print("✅ Nothing left to process — already complete.")
        return

    n_processes = max(1, 8 // 2) if device == "cpu" else None
    pool = model.start_multi_process_pool(target_devices=["cpu"] * 4) if device == "cpu" else None

    total_chunks = (len(remaining) + CHUNK_SIZE - 1) // CHUNK_SIZE
    start_time = time.time()

    try:
        for chunk_idx, start in enumerate(range(0, len(remaining), CHUNK_SIZE), 1):
            chunk_df = remaining.iloc[start:start + CHUNK_SIZE]
            ids = chunk_df["id"].tolist()
            texts = chunk_df["Text"].tolist()

            if device == "cpu":
                embeddings = model.encode(
                    texts, pool=pool, batch_size=128,
                    convert_to_numpy=True, normalize_embeddings=True,
                )
            else:
                embeddings = model.encode(
                    texts, batch_size=128, convert_to_numpy=True,
                    normalize_embeddings=True,
                )
            embeddings_list = embeddings.tolist()

            # Store in Chroma immediately
            collection.add(ids=ids, documents=texts, embeddings=embeddings_list)

            # Append to JSONL (append mode — never rewrites the whole file)
            with open(JSONL_OUTPUT, "a", encoding="utf-8") as f:
                for doc_id, text, emb in zip(ids, texts, embeddings_list):
                    f.write(json.dumps({"id": doc_id, "document": text, "embedding": emb}, ensure_ascii=False) + "\n")

            # Update checkpoint
            checkpoint["processed_ids"].extend(ids)
            save_checkpoint(checkpoint)

            elapsed = time.time() - start_time
            rate = (chunk_idx * CHUNK_SIZE) / elapsed
            eta_min = (len(remaining) - chunk_idx * CHUNK_SIZE) / rate / 60 if rate > 0 else float("nan")
            print(f"  → chunk {chunk_idx}/{total_chunks} done | {len(checkpoint['processed_ids'])} total processed | ETA {eta_min:.1f} min", flush=True)

    finally:
        if pool is not None:
            model.stop_multi_process_pool(pool)

    print("✅ All documents processed, stored in ChromaDB, and saved to JSONL.")


if __name__ == "__main__":
    main()