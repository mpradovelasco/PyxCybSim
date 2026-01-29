from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

ProviderName = Literal["openai", "gemini", "groq"]


@dataclass(frozen=True)
class LLMConfig:
    # Backward-compatible default provider (used when generate_provider/embed_provider are None)
    provider: ProviderName = "openai"

    # Optional routing (dual provider)
    generate_provider: ProviderName | None = None
    embed_provider: ProviderName | None = None

    # Chat / generation model
    model: str = "gpt-4.1-mini"
    system: str = "You are a rigorous scientific assistant. Be correct and concise."
    timeout_s: float = 60.0
    max_output_tokens: int = 800
    temperature: float | None = None
    top_p: float | None = None
    stop_sequences: Sequence[str] | None = None

    # Embedding model (provider-specific default)
    embedding_model: str | None = None  # if None -> provider default

    # Cache
    cache_dir: Path = Path(".pkmetrics_llm_cache")
    use_cache: bool = True
    use_embed_cache: bool = True
    embedding_cache_dir: Path | None = None  # if None -> cache_dir / "embeddings"

    # Retry
    max_retries: int = 4
    backoff_base_s: float = 0.8
