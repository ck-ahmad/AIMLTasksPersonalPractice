"""Claude responds well to XML/markdown-ish structure — our default assembly
output already fits, so this mostly just wraps the interface + tokenizer note."""

from backend.core.providers.base import ProviderAdapter


class ClaudeAdapter(ProviderAdapter):
    name = "claude"

    def format_context(self, markdown: str) -> str:
        return markdown  # already markdown-structured, Claude handles this well natively
