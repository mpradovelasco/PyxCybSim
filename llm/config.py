from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ProviderName = Literal["openai", "gemini", "groq"]


@dataclass(frozen=True)
class LLMConfig:
    # Backward-compatible single-provider setting (used if generate_provider/embed_provider are None)
    provider: ProviderName = "openai"

    # Two-provider routing (recommended):
    # - generate_provider: used by ask()
    # - embed_provider: used by embed() / RAG
    generate_provider: ProviderName | None = None
    embed_provider: ProviderName | None = None

    # Generation (chat) model
    model: str = "gpt-4.1-mini"
    system: str = "You are a rigorous scientific assistant. Be correct and concise."
    timeout_s: float = 60.0
    max_output_tokens: int = 800
    temperature: float | None = None

    # Embedding model (provider-specific default if None)
    embedding_model: str | None = None

    # Cache (for generation)
    cache_dir: Path = Path(".pkmetrics_llm_cache")
    use_cache: bool = True

    # Retry (for generation)
    max_retries: int = 4
    backoff_base_s: float = 0.8
