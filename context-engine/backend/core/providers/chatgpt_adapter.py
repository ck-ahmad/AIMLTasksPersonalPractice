from backend.core.providers.base import ProviderAdapter


class ChatGPTAdapter(ProviderAdapter):
    name = "chatgpt"

    def format_context(self, markdown: str) -> str:
        return markdown  # ChatGPT also handles Markdown headers well; no transform needed for MVP
