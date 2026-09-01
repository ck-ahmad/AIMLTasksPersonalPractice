from backend.core.providers.claude_adapter import ClaudeAdapter
from backend.core.providers.chatgpt_adapter import ChatGPTAdapter
from backend.core.providers.gemini_adapter import GeminiAdapter
from backend.core.providers.generic_adapter import GenericAdapter

_ADAPTERS = {
    "claude": ClaudeAdapter(),
    "chatgpt": ChatGPTAdapter(),
    "gemini": GeminiAdapter(),
    "generic": GenericAdapter(),
}


def get_adapter(provider: str):
    return _ADAPTERS.get(provider, _ADAPTERS["generic"])
