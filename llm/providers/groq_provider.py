from __future__ import annotations

import os
from typing import Sequence

from .base import LLMResponse


class GroqProvider:
    """
    Groq Cloud provider.
    - Supports text generation (chat)
    - DOES NOT support embeddings
    """

    name = "groq"

    def __init__(self, api_key: str | None = None) -> None:
        if api_key is None:
            api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GROQ_API_KEY for GroqProvider.")

        try:
            from groq import Groq  # type: ignore
        except Exception as e:
            raise RuntimeError(
                "GroqProvider requires `groq`.\n"
                "Install: pip install groq"
            ) from e

        self._client = Groq(api_key=api_key)

    # ---- Embeddings ----
    def default_embedding_model(self) -> str:
        raise NotImplementedError(
            "Groq does not provide embeddings. "
            "Use OpenAI or Gemini for embedding_model."
        )

    def embed(self, *, model: str, texts: Sequence[str], timeout_s: float):
        raise NotImplementedError(
            "Groq does not support embeddings."
        )

    # ---- Generation ----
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
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

        kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": max_output_tokens,
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        if top_p is not None:
            kwargs["top_p"] = top_p
        if stop_sequences is not None:
            kwargs["stop"] = list(stop_sequences)

        chat = self._client.chat.completions.create(**kwargs)
        text = chat.choices[0].message.content or ""

        meta = {
            "id": getattr(chat, "id", None),
            "model": model,
        }
        return LLMResponse(text=text, model=model, meta=meta)
