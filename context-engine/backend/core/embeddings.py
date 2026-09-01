"""
Semantic search layer (Phase 6).

Per the architecture doc's own caution: "you don't want to require a beefy
local model" and "semantic search over a small corpus can underperform
keyword search". So this module:

  1. Defines a small `EmbeddingBackend` interface so a real local model
     (e.g. sentence-transformers/all-MiniLM-L6-v2 via ONNX/CPU) can be
     dropped in later without touching any caller.
  2. Ships a default `HashingTfidfBackend` — a pure-Python, dependency-free
     TF-IDF-over-hashed-terms vectorizer. It's not as good as a trained
     sentence embedding model, but it's instant, needs no download, no GPU,
     and no torch — a genuinely local-first MVP default per the doc's own
     "keyword + recency + importance will carry most of the value until the
     corpus is large" guidance. Swap in a real model by implementing the
     same `embed(text) -> list[float]` interface.

Vectors are cached in the `embeddings` sidecar table (entity_table,
entity_id, model_name) so re-embedding only happens when text changes.
"""

import hashlib
import json
import math
import re
from collections import Counter

from backend.core.base_repo import BaseRepo

VECTOR_DIM = 256


class EmbeddingBackend:
    name = "base"

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class HashingTfidfBackend(EmbeddingBackend):
    """
    Default local-first backend: hash each token into one of VECTOR_DIM
    buckets, weight by log-scaled term frequency, L2-normalize. Cosine
    similarity between two such vectors behaves like a crude but genuinely
    useful "shares similar vocabulary" signal — enough to rank candidates
    once the keyword/metadata pass has already narrowed the field.
    """
    name = "hashing_tfidf_v1"

    _word_re = re.compile(r"[a-z0-9]+")

    def _tokenize(self, text: str) -> list[str]:
        return self._word_re.findall(text.lower())

    def embed(self, text: str) -> list[float]:
        tokens = self._tokenize(text)
        vec = [0.0] * VECTOR_DIM
        if not tokens:
            return vec
        counts = Counter(tokens)
        for term, count in counts.items():
            bucket = int(hashlib.md5(term.encode("utf-8")).hexdigest(), 16) % VECTOR_DIM
            vec[bucket] += 1.0 + math.log(count)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class EmbeddingStore(BaseRepo):
    """Caches and retrieves vectors in the sidecar `embeddings` table."""

    def __init__(self, db_path=None, backend: EmbeddingBackend = None):
        super().__init__(db_path)
        self.backend = backend or HashingTfidfBackend()

    def get_or_create(self, entity_table: str, entity_id: int, text: str) -> list[float]:
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        conn = self._connect()
        try:
            row = conn.execute(
                """SELECT vector, text_hash FROM embeddings
                   WHERE entity_table = ? AND entity_id = ? AND model_name = ?""",
                (entity_table, entity_id, self.backend.name),
            ).fetchone()
            if row and row["text_hash"] == text_hash:
                return json.loads(row["vector"])

            vector = self.backend.embed(text)
            conn.execute(
                """INSERT INTO embeddings (entity_table, entity_id, model_name, vector, text_hash, created_at)
                   VALUES (?, ?, ?, ?, ?, datetime('now'))
                   ON CONFLICT(entity_table, entity_id, model_name)
                   DO UPDATE SET vector = excluded.vector, text_hash = excluded.text_hash""",
                (entity_table, entity_id, self.backend.name, json.dumps(vector), text_hash),
            )
            conn.commit()
            return vector
        finally:
            conn.close()

    def embed_query(self, text: str) -> list[float]:
        return self.backend.embed(text)
