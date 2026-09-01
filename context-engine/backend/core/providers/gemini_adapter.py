from backend.core.providers.base import ProviderAdapter


class GeminiAdapter(ProviderAdapter):
    name = "gemini"

    def format_context(self, markdown: str) -> str:
        return markdown
