from .base import Provider, LLMResponse


def __getattr__(name):
    from importlib import import_module

    modules = {"OpenAIProvider": "openai_provider", "GeminiProvider": "gemini_provider",
               "GroqProvider": "groq_provider", "LocalHTTPProvider": "local_http_provider",
               "LocalHTTPConfig": "local_http_provider"}
    if name not in modules:
        raise AttributeError(name)
    return getattr(import_module("." + modules[name], __name__), name)

__all__ = [
    "Provider",
    "LLMResponse",
    "OpenAIProvider",
    "GeminiProvider",
    "GroqProvider",
    "LocalHTTPProvider",
    "LocalHTTPConfig",
]
