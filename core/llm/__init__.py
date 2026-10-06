from .config import LLMConfig, ProviderName
from .client import LLMClient, AskResult


def __getattr__(name):
    """Keep legacy exports without importing notebook or numerical frontends."""
    from importlib import import_module

    if name in {"Chunk", "RAGIndex", "build_rag_index_from_paths"}:
        return getattr(import_module(".rag", __name__), name)
    if name in {"AINavigator", "get_ai_instance", "switch_model", "chat_widget", "chat_widget_resizable"}:
        return getattr(import_module(".ai_helper", __name__), name)
    if name in {"AssistanceService", "PreparedQuestion", "AssistanceOutcome", "AssistanceError"}:
        return getattr(import_module(".assistance", __name__), name)
    raise AttributeError(name)

__all__ = [
    "AssistanceService", "PreparedQuestion", "AssistanceOutcome", "AssistanceError",
    "LLMConfig",
    "ProviderName",
    "LLMClient",
    "AskResult",
    "Chunk",
    "RAGIndex",
    "build_rag_index_from_paths",
    "AINavigator",
    "get_ai_instance", 
    "switch_model",
    "chat_widget", 
    "chat_widget_resizable",
]
