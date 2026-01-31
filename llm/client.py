from __future__ import annotations

import random
import time
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Sequence

from .cache import DiskCache, CacheRecord
from .config import LLMConfig, ProviderName
from .providers import (
    OpenAIProvider,
    GeminiProvider,
    GroqProvider,
    LocalHTTPProvider,
    LocalHTTPConfig,
    Provider,
)


@dataclass(frozen=True)
class AskResult:
    text: str
    provider: str
    model: str
    cached: bool
    meta: dict[str, Any]


def _is_retryable_error(e: Exception) -> bool:
    """Best-effort classification of transient errors across providers."""
    # Common fields used by several SDKs
    status = getattr(e, "status_code", None) or getattr(e, "status", None)
    if isinstance(status, int):
        return status in {408, 409, 429, 500, 502, 503, 504}
    msg = str(e).lower()
    if "insufficient_quota" in msg or "invalid_request" in msg:
        return False
    if "rate limit" in msg or "timeout" in msg or "temporarily" in msg or "overloaded" in msg:
        return True
    return False


class LLMClient:
    """
    Multi-provider client (OpenAI / Gemini / Groq), notebook + pipeline friendly.

    Supports *routing*:
      - ask(): uses `generate_provider` (or cfg.generate_provider / cfg.provider)
      - embed(): uses `embed_provider` (or cfg.embed_provider / cfg.provider)

    Features:
      - Disk cache for ask() keyed by (provider, model, system, user, decoding params)
      - Optional disk cache for embed() keyed by (provider, embedding model, text hash)
      - Retries with exponential backoff for transient failures
      - Provider-specific default embedding model (configurable)
      - Local provider can use separate base URLs for generation vs embeddings
    """

    def __init__(
        self,
        cfg: LLMConfig,
        *,
        provider: Provider | None = None,
        generate_provider: Provider | None = None,
        embed_provider: Provider | None = None,
    ) -> None:
        self.cfg = cfg
        self.cache = DiskCache(cfg.cache_dir)

        # Backward compatibility:
        # - if `provider` is provided, use it for both generation and embeddings
        # - otherwise route via cfg.generate_provider / cfg.embed_provider, falling back to cfg.provider
        if provider is not None:
            self.generate_provider = provider
            self.embed_provider = provider
        else:
            gen_name = cfg.generate_provider or cfg.provider
            emb_name = cfg.embed_provider or cfg.provider

            # For the local HTTP provider, allow separate base URLs for generation vs embeddings.
            if gen_name == "local":
                gen_local_url = cfg.local_generate_base_url or cfg.local_base_url
                self.generate_provider = generate_provider or self._make_provider(gen_name, local_base_url=gen_local_url)
            else:
                self.generate_provider = generate_provider or self._make_provider(gen_name)

            if emb_name == "local":
                emb_local_url = cfg.local_embed_base_url or cfg.local_base_url
                self.embed_provider = embed_provider or self._make_provider(emb_name, local_base_url=emb_local_url)
            else:
                self.embed_provider = embed_provider or self._make_provider(emb_name)

        emb_dir = cfg.embedding_cache_dir or (cfg.cache_dir / "embeddings")
        self._embed_cache = DiskCache(emb_dir)

    def _make_provider(self, name: ProviderName, *, local_base_url: str | None = None) -> Provider:
        if name == "openai":
            return OpenAIProvider()
        if name == "gemini":
            return GeminiProvider()
        if name == "groq":
            return GroqProvider()
        if name == "local":
            lcfg = LocalHTTPConfig(
                base_url=(local_base_url or self.cfg.local_base_url),
                api_key=self.cfg.local_api_key,
                use_responses=self.cfg.local_use_responses,
                chat_completions_path=self.cfg.local_chat_completions_path,
                completions_path=self.cfg.local_completions_path,
                responses_path=self.cfg.local_responses_path,
                embeddings_path=self.cfg.local_embeddings_path,
            )
            return LocalHTTPProvider(lcfg)
        raise ValueError(f"Unknown provider: {name}")

    def _retry_sleep(self, attempt: int) -> None:
        base = self.cfg.backoff_base_s * (2**attempt)
        time.sleep(base + random.uniform(0.0, 0.25))

    @staticmethod
    def _validate_user_prompt(user: str) -> None:
        if not isinstance(user, str):
            raise TypeError("user prompt must be a str")
        if not user.strip():
            raise ValueError("user prompt must be non-empty")

    @staticmethod
    def _validate_texts(texts: Sequence[str]) -> list[str]:
        out: list[str] = []
        for t in texts:
            if not isinstance(t, str):
                raise TypeError("embed texts must be a sequence of str")
            s = t.replace("\x00", "").strip()
            if not s:
                continue
            out.append(s)
        if not out:
            raise ValueError("embed texts must contain at least one non-empty string")
        return out

    def clear_cache(self) -> None:
        if self.cache is not None:
            self.cache.clear()
    
    def clear_embed_cache(self) -> None:
        if self._embed_cache is not None:
            self._embed_cache.clear()
    
    def ask(
        self,
        user: str,
        *,
        system: str | None = None,
        model: str | None = None,
        cache: bool | None = None,
        max_output_tokens: int | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        stop_sequences: Sequence[str] | None = None,
    ) -> AskResult:
        self._validate_user_prompt(user)

        system_ = self.cfg.system if system is None else system
        model_ = self.cfg.model if model is None else model
        use_cache = self.cfg.use_cache if cache is None else cache
        mot = self.cfg.max_output_tokens if max_output_tokens is None else max_output_tokens
        temp = self.cfg.temperature if temperature is None else temperature
        tp = self.cfg.top_p if top_p is None else top_p
        stop = self.cfg.stop_sequences if stop_sequences is None else stop_sequences

        key_payload = {
            "cache_schema": 2,  # bump this when provider/parsing logic changes
            "provider_schema": 1, # bump when provider changes
            "provider": self.generate_provider.name,
            "model": model_,
            "system": system_,
            "user": user,
            "gen_params": {
                "max_output_tokens": mot,
                "temperature": temp,
                "top_p": tp,
                "stop_sequences": list(stop) if stop is not None else None,
            },
        }
        key = self.cache.make_key(key_payload)

        if use_cache:
            hit = self.cache.get(key)
            if hit is not None:
                return AskResult(
                    text=hit.text,
                    provider=hit.provider,
                    model=hit.model,
                    cached=True,
                    meta=hit.meta,
                )

        last_err: Exception | None = None
        for attempt in range(self.cfg.max_retries + 1):
            try:
                t0 = time.perf_counter()
                r = self.generate_provider.generate(
                    model=model_,
                    system=system_,
                    user=user,
                    max_output_tokens=mot,
                    temperature=temp,
                    top_p=tp,
                    stop_sequences=stop,
                    timeout_s=self.cfg.timeout_s,
                )
                latency_s = time.perf_counter() - t0

                meta = dict(r.meta or {})
                meta.setdefault("latency_s", latency_s)
                meta.setdefault("provider", self.generate_provider.name)

                rec = CacheRecord(provider=self.generate_provider.name, model=r.model, text=r.text, meta=meta)
                if use_cache:
                    self.cache.set(key, rec)
                return AskResult(
                    text=r.text,
                    provider=self.generate_provider.name,
                    model=r.model,
                    cached=False,
                    meta=meta,
                )
            except Exception as e:
                last_err = e
                if attempt >= self.cfg.max_retries or not _is_retryable_error(e):
                    break
                self._retry_sleep(attempt)

        assert last_err is not None
        raise last_err

    def embed(self, texts: Sequence[str], *, model: str | None = None, cache: bool | None = None) -> list[list[float]]:
        texts_s = self._validate_texts(texts)
        use_cache = self.cfg.use_embed_cache if cache is None else cache

        emb_model = model or self.cfg.embedding_model or self.embed_provider.default_embedding_model()

        # Per-text caching (important for RAG): store vectors keyed by (provider, emb_model, sha256(text))
        out: list[list[float]] = []
        to_embed: list[str] = []
        to_embed_idx: list[int] = []
        for i, t in enumerate(texts_s):
            # Fast path: when embedding cache is disabled, directly call provider.
# Avoid placeholder/index bookkeeping used only for per-text caching.
            if not use_cache:
                return self.embed_provider.embed(model=emb_model, texts=texts_s, timeout_s=self.cfg.timeout_s)
            payload = {
                "kind": "embed",
                "provider": self.embed_provider.name,
                "model": emb_model,
                "text_sha256": hashlib.sha256(t.encode("utf-8")).hexdigest(),
            }
            k = self._embed_cache.make_key(payload)
            hit = self._embed_cache.get(k)
            if hit is not None:
                try:
                    vec = json.loads(hit.text)  # stored as JSON list
                    if isinstance(vec, list) and vec:
                        out.append([float(x) for x in vec])
                        continue
                except Exception:
                    pass
            # miss
            out.append([])  # placeholder
            to_embed.append(t)
            to_embed_idx.append(i)

        if to_embed:
            vecs = self.embed_provider.embed(model=emb_model, texts=to_embed, timeout_s=self.cfg.timeout_s)
            # fill outputs and cache
            vi = 0
            for i in to_embed_idx:
                v = vecs[vi]
                vi += 1
                out[i] = v
                if use_cache:
                    payload = {
                        "kind": "embed",
                        "provider": self.embed_provider.name,
                        "model": emb_model,
                        "text_sha256": hashlib.sha256(texts_s[i].encode("utf-8")).hexdigest(),
                    }
                    k = self._embed_cache.make_key(payload)
                    rec = CacheRecord(provider=self.embed_provider.name, model=emb_model, text=json.dumps(v), meta={})
                    self._embed_cache.set(k, rec)

        # remove placeholders (should be none)
        return out
