from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

ProviderName = Literal["openai", "gemini", "groq", "local"]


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

    # Local OpenAI-compatible HTTP server (used when provider == "local")
    local_base_url: str = "http://127.0.0.1:8000"
    # Optional split endpoints: use different servers/ports for generation vs embeddings.
    # If set, these override `local_base_url` for the respective operation.
    local_generate_base_url: str | None = None
    local_embed_base_url: str | None = None

    local_api_key: str | None = None

    # Many OpenAI-compatible servers implement /v1/chat/completions but not /v1/responses.
    # If your local server supports /v1/responses, set this to True.
    local_use_responses: bool = False

    # Path overrides (rarely needed). Defaults target common OpenAI-compatible servers.
    local_chat_completions_path: str = "/v1/chat/completions"
    local_responses_path: str = "/v1/responses"
    local_embeddings_path: str = "/v1/embeddings"

    # Legacy prompt-based completions endpoint (optional). Used as a fallback for
    # models/servers that do not accept chat-style messages.
    local_completions_path: str = "/v1/completions"