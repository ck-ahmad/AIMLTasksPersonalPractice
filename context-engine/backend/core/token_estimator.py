"""
Token estimation shared by budgeting and analytics. Uses tiktoken when
available (accurate for GPT-family models) and falls back to a char/4
heuristic otherwise — always labeled as an estimate per the doc's own
privacy/analytics requirement.
"""

try:
    import tiktoken
    _ENC = tiktoken.get_encoding("cl100k_base")
except Exception:
    _ENC = None


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    if _ENC is not None:
        try:
            return len(_ENC.encode(text))
        except Exception:
            pass
    return max(1, len(text) // 4)


def is_estimate_exact() -> bool:
    return _ENC is not None
