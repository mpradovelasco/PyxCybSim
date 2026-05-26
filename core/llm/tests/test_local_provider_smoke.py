import os
import pytest

pytestmark = [
    pytest.mark.llm,
    pytest.mark.integration,
]

from core.llm import LLMClient, LLMConfig


def _bool_env(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "y"}


def _discover_model_id(base_url: str, *, kind: str) -> str | None:
    """Best-effort discovery of a model id from an OpenAI-compatible /v1/models.

    Parameters
    ----------
    base_url:
        Server base URL, e.g. "http://127.0.0.1:8000".
    kind:
        "chat" for generation models, "embed" for embedding models.

    Returns
    -------
    str | None
        A model id if found, otherwise None.
    """
    import httpx

    r = httpx.get(base_url.rstrip("/") + "/v1/models", timeout=5.0)
    r.raise_for_status()
    data = r.json()
    ids = [
        m.get("id")
        for m in data.get("data", [])
        if isinstance(m, dict) and isinstance(m.get("id"), str)
    ]

    if kind == "embed":
        # Prefer common embedding model identifiers (including your Nomic gguf path).
        for pat in ("nomic-embed", "nomic", "embed-text", "embedding"):
            for mid in ids:
                if pat.lower() in mid.lower():
                    return mid
        return ids[0] if ids else None

    if kind == "chat":
        # Prefer non-embedding ids. If server only serves one model, pick it.
        for mid in ids:
            low = mid.lower()
            if ("embed" not in low) and ("embedding" not in low):
                return mid
        return ids[0] if ids else None

    raise ValueError(f"Unknown kind={kind!r}")


# Base URLs:
# - Prefer per-operation URLs; fall back to LOCAL_BASE_URL for backward compatibility.
LOCAL_CHAT_BASE_URL = os.getenv("LOCAL_CHAT_BASE_URL") or os.getenv("LOCAL_BASE_URL")
LOCAL_EMBED_BASE_URL = os.getenv("LOCAL_EMBED_BASE_URL") or os.getenv("LOCAL_BASE_URL")

if not (LOCAL_CHAT_BASE_URL and LOCAL_EMBED_BASE_URL):
    pytest.skip(
        "Set LOCAL_CHAT_BASE_URL and LOCAL_EMBED_BASE_URL (or at least LOCAL_BASE_URL)",
        allow_module_level=True,
    )


def test_local_generate_smoke() -> None:
    # Model: explicit env override, else discover from the chat server.
    model = os.getenv("LOCAL_MODEL")
    if not model:
        model = _discover_model_id(LOCAL_CHAT_BASE_URL, kind="chat")
    if not model:
        pytest.skip("No generation model configured or discoverable (set LOCAL_MODEL to force)")

    cfg = LLMConfig(
        generate_provider="local",
        embed_provider="local",
        model=model,
        # Dual base URLs (this is the important part for your 8000 vs 8080 setup)
        local_generate_base_url=LOCAL_CHAT_BASE_URL,
        local_embed_base_url=LOCAL_EMBED_BASE_URL,
        # Keep legacy field too (not required, but harmless)
        local_base_url=LOCAL_CHAT_BASE_URL,
        local_api_key=os.getenv("LOCAL_API_KEY"),
        local_use_responses=_bool_env("LOCAL_USE_RESPONSES", False),
        timeout_s=float(os.getenv("LOCAL_TIMEOUT_S", "60")),
        use_cache=False,
        use_embed_cache=False,
        max_output_tokens=16,
    )
    llm = LLMClient(cfg)
    r = llm.ask("Reply with exactly: OK")
    assert isinstance(r.text, str) and r.text.strip()


def test_local_embed_optional() -> None:
    # Embedding model: explicit env override, else discover from the embeddings server.
    embed_model = os.getenv("LOCAL_EMBED_MODEL")
    if not embed_model:
        try:
            embed_model = _discover_model_id(LOCAL_EMBED_BASE_URL, kind="embed")
        except Exception:
            embed_model = None

    if not embed_model:
        pytest.skip("No embedding model configured or discoverable (set LOCAL_EMBED_MODEL to force)")

    # Generation model is not needed for this test, but LLMConfig requires `model`.
    # Provide an explicit one if available, else discover a chat model.
    model = os.getenv("LOCAL_MODEL")
    if not model:
        try:
            model = _discover_model_id(LOCAL_CHAT_BASE_URL, kind="chat") or "local-model"
        except Exception:
            model = "local-model"

    cfg = LLMConfig(
        generate_provider="local",
        embed_provider="local",
        model=model,
        embedding_model=embed_model,
        # Dual base URLs: embed() must hit the embeddings server/port
        local_generate_base_url=LOCAL_CHAT_BASE_URL,
        local_embed_base_url=LOCAL_EMBED_BASE_URL,
        local_base_url=LOCAL_CHAT_BASE_URL,
        local_api_key=os.getenv("LOCAL_API_KEY"),
        local_use_responses=_bool_env("LOCAL_USE_RESPONSES", False),
        timeout_s=float(os.getenv("LOCAL_TIMEOUT_S", "60")),
        use_cache=False,
        use_embed_cache=False,
    )
    llm = LLMClient(cfg)

    try:
        vecs = llm.embed(["test"])
    except NotImplementedError:
        pytest.skip("Local server does not implement /v1/embeddings")

    assert isinstance(vecs, list) and len(vecs) == 1
    v0 = vecs[0]
    assert isinstance(v0, list) and len(v0) > 0
    assert all((x == x) and (abs(float(x)) < 1e100) for x in v0)

