from __future__ import annotations

import os
from typing import Sequence

from .base import LLMResponse


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str | None = None) -> None:
        if api_key is None:
            api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY for GeminiProvider.")

        try:
            import google.generativeai as genai  # type: ignore
        except Exception as e:
            raise RuntimeError(
                "GeminiProvider requires `google-generativeai`.\n"
                "Install: pip install google-generativeai"
            ) from e

        genai.configure(api_key=api_key)
        self._genai = genai

    def default_embedding_model(self) -> str:
        return "text-embedding-004"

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
        genai = self._genai
        cfg = {"max_output_tokens": max_output_tokens}
        if temperature is not None:
            cfg["temperature"] = temperature
        if top_p is not None:
            cfg["top_p"] = top_p
        if stop_sequences is not None:
            # google-generativeai uses stop_sequences
            cfg["stop_sequences"] = list(stop_sequences)

        m = genai.GenerativeModel(model_name=model, system_instruction=system)
        r = m.generate_content(user, generation_config=cfg)
        text = getattr(r, "text", "") or ""
        meta = {
            "finish_reason": getattr(getattr(r, "candidates", [None])[0], "finish_reason", None)
        }
        return LLMResponse(text=text, model=model, meta=meta)

    def embed(
        self,
        *,
        model: str,
        texts: Sequence[str],
        timeout_s: float,
    ) -> list[list[float]]:
        genai = self._genai
        out: list[list[float]] = []
        for t in texts:
            r = genai.embed_content(model=model, content=t)
            emb = r.get("embedding") if isinstance(r, dict) else getattr(r, "embedding", None)
            if emb is None:
                raise RuntimeError("Gemini embed response missing embedding.")
            out.append(list(emb))
        return out
