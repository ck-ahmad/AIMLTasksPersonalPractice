"""
4.5/4.6 Compression + semantic dedup.

- Items over a per-item token cap get summarized (extractive: first
  sentence + truncation — a real system could call the extraction LLM's
  summarization endpoint here; kept dependency-free for the default path).
- Pinned items (current task, most recent decision) are never compressed —
  they stay verbatim per the doc.
- Near-duplicate items (cosine sim > 0.92 between their cached embeddings)
  are deduped, keeping only the higher-scored one.
"""

from backend.core.context_engine.items import ContextItem
from backend.core.embeddings import EmbeddingStore, cosine_similarity

PER_ITEM_TOKEN_CAP = 200
DEDUP_SIM_THRESHOLD = 0.92


def _summarize(text: str, max_chars: int = 600) -> str:
    if len(text) <= max_chars:
        return text
    first_sentence_end = text.find(". ")
    head = text[:first_sentence_end + 1] if 0 < first_sentence_end < max_chars else text[:max_chars]
    return head.rstrip() + " […]"


def compress(items: list[ContextItem]) -> list[ContextItem]:
    for item in items:
        if item.pinned:
            continue
        if item.token_cost > PER_ITEM_TOKEN_CAP:
            item.text = _summarize(item.text, max_chars=PER_ITEM_TOKEN_CAP * 4)
            item.token_cost = max(10, len(item.text) // 4)
    return items


def dedup_semantic(items: list[ContextItem], embedding_store: EmbeddingStore) -> list[ContextItem]:
    vectors = [embedding_store.embed_query(i.text) for i in items]
    keep = [True] * len(items)
    for i in range(len(items)):
        if not keep[i]:
            continue
        for j in range(i + 1, len(items)):
            if not keep[j]:
                continue
            if cosine_similarity(vectors[i], vectors[j]) > DEDUP_SIM_THRESHOLD:
                # keep the higher-scored, drop the other (never drop a pinned item)
                loser = j if items[i].final_score >= items[j].final_score else i
                if items[loser].pinned:
                    loser = j if loser == i else i
                keep[loser] = False
    return [item for item, k in zip(items, keep) if k]
