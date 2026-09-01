"""Shared candidate-item shape used across retrieval/ranking/compression/budgeting."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ContextItem:
    table: str                      # 'decisions' | 'tasks' | 'bugs' | 'requirements' | 'memories' | 'files'
    entity_id: int
    text: str                       # the renderable content
    label: str                      # short human label, e.g. "Decision" / "Open bug"
    created_at: Optional[str] = None
    importance: float = 0.6         # normalized 0-1
    linked: bool = False            # explicitly linked to current task / mentioned file
    keyword_score: float = 0.0
    semantic_score: float = 0.0
    recency_score: float = 0.0
    final_score: float = 0.0
    token_cost: int = 0
    pinned: bool = False            # guaranteed inclusion (Tier 0 / must-include)

    def key(self):
        return (self.table, self.entity_id)
