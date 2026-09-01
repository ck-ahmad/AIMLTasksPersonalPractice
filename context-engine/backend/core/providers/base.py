"""
Provider Adapter interface. Per the doc: for MVP, every adapter can just be
"format + copy to clipboard" — no API keys required. Direct API sending is
opt-in (only used if the caller supplies a key), never required.
"""

from backend.core.token_estimator import estimate_tokens


class ProviderAdapter:
    name = "generic"

    def format_context(self, markdown: str) -> str:
        """Provider-specific formatting quirks. Default: pass through unchanged."""
        return markdown

    def estimate_tokens(self, text: str) -> int:
        return estimate_tokens(text)

    def send(self, text: str, api_key: str = None):
        """Optional direct send. Returns None unless a real API key is supplied."""
        return None
