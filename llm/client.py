from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Any, Sequence

from .cache import DiskCache, CacheRecord
from .config import LLMConfig, ProviderName
from .providers import (
    OpenAIProvider,
    GeminiProvider,
    GroqProvider,
    Provider,
)


@dataclass(frozen=True)
class AskResult:
    text: str
    provider: str
    model: str
    cached: bool
    meta: dict[str, Any]


class LLMClient:
    """
    Multi-provider client (OpenAI / Gemini / Groq), notebook + pipeline friendly.

    Supports *routing*:
      - ask(): uses `generate_provider`
      - embed(): uses `embed_provider`
    If either is None, falls back to `provider` for backward compatibility.

    Notes:
      - Groq does not support embeddings. If `embed_provider` resolves to "groq",
        embed() will raise NotImplementedError from the provider implementation.
    """

    def __init__(
        self,
        cfg: LLMConfig,
        *,
        generate_provider: Provider | None = None,
        embed_provider: Provider | None = None,
    ) -> None:
        self.cfg = cfg
        self.cache = DiskCache(cfg.cache_dir)

        gen_name = cfg.generate_provider or cfg.provider
        emb_name = cfg.embed_provider or cfg.provider

        self.generate_provider: Provider = generate_provider or self._make_provider(gen_name)
        self.embed_provider: Provider = embed_provider or self._make_provider(emb_name)

    @staticmethod
    def _make_provider(name: ProviderName) -> Provider:
        if name == "openai":
            return OpenAIProvider()
        if name == "gemini":
            return GeminiProvider()
        if name == "groq":
            return GroqProvider()
        raise ValueError(f"Unknown provider: {name}")

    def _retry_sleep(self, attempt: int) -> None:
        base = self.cfg.backoff_base_s * (2**attempt)
        time.sleep(base + random.uniform(0.0, 0.25))

    def ask(
        self,
        user: str,
        *,
        system: str | None = None,
        model: str | None = None,
        cache: bool | None = None,
        max_output_tokens: int | None = None,
        temperature: float | None = None,
    ) -> AskResult:
        system_ = self.cfg.system if system is None else system
        model_ = self.cfg.model if model is None else model
        use_cache = self.cfg.use_cache if cache is None else cache
        mot = self.cfg.max_output_tokens if max_output_tokens is None else max_output_tokens
        temp = self.cfg.temperature if temperature is None else temperature

        key_payload = {
            "provider": self.generate_provider.name,
            "model": model_,
            "system": system_,
            "user": user,
            "max_output_tokens": mot,
            "temperature": temp,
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
                r = self.generate_provider.generate(
                    model=model_,
                    system=system_,
                    user=user,
                    max_output_tokens=mot,
                    temperature=temp,
                    timeout_s=self.cfg.timeout_s,
                )
                rec = CacheRecord(provider=self.generate_provider.name, model=r.model, text=r.text, meta=r.meta)
                if use_cache:
                    self.cache.set(key, rec)
                return AskResult(
                    text=r.text,
                    provider=self.generate_provider.name,
                    model=r.model,
                    cached=False,
                    meta=r.meta,
                )
            except Exception as e:
                last_err = e
                if attempt >= self.cfg.max_retries:
                    break
                self._retry_sleep(attempt)

        assert last_err is not None
        raise last_err

    def embed(self, texts: Sequence[str], *, model: str | None = None) -> list[list[float]]:
        emb_model = model or self.cfg.embedding_model or self.embed_provider.default_embedding_model()
        return self.embed_provider.embed(model=emb_model, texts=texts, timeout_s=self.cfg.timeout_s)
