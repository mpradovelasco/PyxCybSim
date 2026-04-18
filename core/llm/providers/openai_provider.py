from __future__ import annotations

import os
from typing import Sequence

from .base import LLMResponse


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str | None = None) -> None:
        from openai import OpenAI  # type: ignore

        if api_key is None:
            api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing OPENAI_API_KEY for OpenAIProvider.")
        self._client = OpenAI(api_key=api_key)

    def default_embedding_model(self) -> str:
        return "text-embedding-3-small"

    def generate(
        self,
        *,
        model: str,
        system: str,
        user: str,
        max_output_tokens: int,
        temperature: float | None,
        top_p: float | None,
        stop_sequences: Sequence[str] | None,
        timeout_s: float,
    ) -> LLMResponse:
        kwargs = {
            "model": model,
            "input": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_output_tokens": max_output_tokens,
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        if top_p is not None:
            kwargs["top_p"] = top_p
        if stop_sequences is not None:
            # OpenAI Responses API uses `stop` for stop sequences
            kwargs["stop"] = list(stop_sequences)

        resp = self._client.responses.create(**kwargs, timeout=timeout_s)
        text = resp.output_text
        meta = {"id": getattr(resp, "id", None)}
        return LLMResponse(text=text, model=model, meta=meta)

    def embed(
        self,
        *,
        model: str,
        texts: Sequence[str],
        timeout_s: float,
    ) -> list[list[float]]:
        resp = self._client.embeddings.create(model=model, input=list(texts), timeout=timeout_s)
        return [d.embedding for d in resp.data]
