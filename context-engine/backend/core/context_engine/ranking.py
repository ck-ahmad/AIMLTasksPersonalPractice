"""4.4 Ranking — intent-weighted weighted-sum score, per the architecture doc's formula."""

from backend.core.context_engine.items import ContextItem
from backend.core.context_engine.intent import get_weights


def rank(items: list[ContextItem], intent: str) -> list[ContextItem]:
    w = get_weights(intent)
    for item in items:
        link_bonus = 1.0 if item.linked else 0.0
        item.final_score = (
            w["semantic"] * item.semantic_score
            + w["keyword"] * item.keyword_score
            + w["recency"] * item.recency_score
            + w["importance"] * item.importance
            + w["link"] * link_bonus
        )
        if item.pinned:
            item.final_score = max(item.final_score, 0.99)
    return sorted(items, key=lambda i: i.final_score, reverse=True)
