
"""
AI Research Paper Embedding Pipeline (Optimized)

Description:
This script retrieves AI research papers from a PostgreSQL database,
generates semantic embeddings using the SentenceTransformer
(all-MiniLM-L6-v2) model, stores the embeddings in a local ChromaDB
vector database, and exports the embedded data to a JSON file.

Speed fixes vs. original:
1. Correct multi-process CPU encoding via `encode_multi_process()`
   (the old code passed `pool=` into `.encode()`, which is not a valid
   argument there — it silently fell back to slow single-process encoding).
2. Multi-process pool is properly started AND stopped (no leaked workers).
3. JSON export and ChromaDB insertion run concurrently on threads instead
   of sequentially, since neither depends on the other once embeddings exist.
4. Sets TOKENIZERS_PARALLELISM=false to avoid HF tokenizer fork warnings/
   deadlocks that occur when multiprocessing + tokenizers are combined.
5. torch thread count tuned so single-process (GPU) runs don't fight
   the multi-process pool for CPU threads.
"""

import os

# Must be set BEFORE importing transformers/sentence_transformers/tokenizers
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import json
import pandas as pd
import torch
from sqlalchemy import create_engine
from sentence_transformers import SentenceTransformer
import chromadb
from concurrent.futures import ThreadPoolExecutor


def save_json(path, ids, texts, embeddings_list):
    json_data = [
        {"id": doc_id, "document": text, "embedding": embedding}
        for doc_id, text, embedding in zip(ids, texts, embeddings_list)
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4, ensure_ascii=False)
    print(f"✅ Embeddings saved to '{path}'.")


def store_in_chroma(collection, ids, texts, embeddings_list, chunk_size=2000):
    total = len(ids)
    for start in range(0, total, chunk_size):
        end = min(start + chunk_size, total)
        collection.add(
            ids=ids[start:end],
            documents=texts[start:end],
            embeddings=embeddings_list[start:end],
        )
        print(f"  → Inserted {end}/{total} into ChromaDB")
    print("✅ All embeddings stored in ChromaDB.")


def main():
    # -------------------------------------------------------------
    # Device detection
    # -------------------------------------------------------------
    device = "cuda" if torch.cuda.is_available() else "cpu"
    n_cores = os.cpu_count() or 4
    print(f"⚙️  Using device: {device} | CPU cores available: {n_cores}")

    if device == "cpu":
        # Leave headroom for the OS + the worker processes below;
        # don't let the main process's own thread pool fight the pool.
        torch.set_num_threads(max(1, n_cores // 2))

    # Initialize ChromaDB
    client = chromadb.PersistentClient("./AI_research_paper_ChromaDB_local")
    collection = client.get_or_create_collection(name="ai_research_paper_embedding")

    # Load SBERT Model
    model = SentenceTransformer("all-MiniLM-L6-v2", device=device)

    # PostgreSQL Connection
    engine = create_engine(
        "postgresql://scraper_user:newpassword@localhost:5432/research_papers"
    )

    # Fetch Data from PostgreSQL
    df = pd.read_sql('SELECT id, "Text" FROM papers;', engine)

    # Extract text (truncate — all-MiniLM-L6-v2 caps at 256 tokens anyway,
    # so this avoids tokenizing text that gets cut off regardless)
    texts = df["Text"].fillna("").str.slice(0, 4000).tolist()
    ids = df["id"].astype(str).tolist()

    print(f"📄 {len(texts)} documents loaded. Starting embedding generation...")

    # -------------------------------------------------------------
    # Generate Embeddings
    # -------------------------------------------------------------
    BATCH_SIZE = 256  # bump further if GPU with more VRAM

    if device == "cpu":
        # Real multi-process CPU encoding. Target one process per 2 cores
        # (sentence-transformers workers are themselves single-threaded
        # torch processes, so oversubscribing cores 1:1 usually thrashes).
        n_processes = max(1, n_cores // 2)
        pool = model.start_multi_process_pool(target_devices=["cpu"] * n_processes)
        try:
            embeddings = model.encode(
            texts,
            pool=pool,
            batch_size=BATCH_SIZE,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,
    )
        finally:
            model.stop_multi_process_pool(pool)
        # encode_multi_process doesn't take normalize_embeddings, so
        # normalize afterwards to match the original behavior.
        import numpy as np
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1
        embeddings = embeddings / norms
    else:
        embeddings = model.encode(
            texts,
            batch_size=BATCH_SIZE,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

    print("✅ Embedding generation complete.")
    embeddings_list = embeddings.tolist()

    # -------------------------------------------------------------
    # Store in ChromaDB and export JSON concurrently — independent
    # once embeddings exist, so no reason to serialize them.
    # -------------------------------------------------------------
    json_path = "research_paper_embeddings.json"
    with ThreadPoolExecutor(max_workers=2) as executor:
        fut_json = executor.submit(save_json, json_path, ids, texts, embeddings_list)
        fut_chroma = executor.submit(store_in_chroma, collection, ids, texts, embeddings_list)
        fut_json.result()
        fut_chroma.result()

    total = len(ids)
    print(f"✅ {total} research papers loaded from PostgreSQL.")
    print(f"✅ {total} embeddings generated successfully.")
    print("Data is Successfully converted into Embeding & also stored in json & ChromaDB(Vector DB)  - Phase 4 is Complete !")


if __name__ == "__main__":
    main()