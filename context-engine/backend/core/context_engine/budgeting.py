"""
4.7 Token Budgeting — greedy knapsack by score/token_cost ratio, with
guaranteed slots for pinned items (current task, most recent decision,
critical bugs), bumping them ahead of the queue and evicting the
lowest-score generic item if needed to make room.
"""

from backend.core.context_engine.items import ContextItem

TIER0_RESERVED_TOKENS = 150  # project identity/goal/tech-stack header, always included


def budget(items: list[ContextItem], token_budget: int) -> tuple[list[ContextItem], list[ContextItem]]:
    """Returns (included, excluded), both sorted by final_score desc."""
    remaining = max(0, token_budget - TIER0_RESERVED_TOKENS)
    pinned = [i for i in items if i.pinned]
    rest = sorted((i for i in items if not i.pinned), key=lambda i: i.final_score, reverse=True)

    included: list[ContextItem] = []
    for item in pinned:
        included.append(item)
        remaining -= item.token_cost  # pinned items are guaranteed even if it dips below 0

    # If pinned items alone blew the budget, still return them (guarantee wins over budget)
    # but stop adding non-pinned items.
    rest_sorted_by_value_density = sorted(
        rest, key=lambda i: (i.final_score / max(1, i.token_cost)), reverse=True
    )
    excluded = []
    for item in rest_sorted_by_value_density:
        if item.token_cost <= remaining:
            included.append(item)
            remaining -= item.token_cost
        else:
            excluded.append(item)

    included.sort(key=lambda i: i.final_score, reverse=True)
    return included, excluded
