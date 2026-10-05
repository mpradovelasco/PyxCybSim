from __future__ import annotations

import os
from typing import Sequence
from .base import LLMResponse, ProviderDiagnostic, capabilities, indexed_vectors, usage_metadata, validate_parameters


class OpenAIProvider:
    name = "openai"
    capabilities = capabilities(name)

    def __init__(self, api_key: str | None = None, *, client=None) -> None:
        if client is not None:
            self._client = client
            return
        key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY")
        if not key:
            raise ProviderDiagnostic("credential_missing")
        try:
            from openai import OpenAI
            import httpx
        except ImportError as exc:
            raise ProviderDiagnostic("provider_sdk_unavailable") from exc
        try:
            self._client = OpenAI(api_key=key, base_url="https://api.openai.com/v1",
                                  max_retries=0, http_client=httpx.Client(trust_env=False, follow_redirects=False))
        except (TypeError, ValueError) as exc:
            raise ProviderDiagnostic("provider_configuration_invalid") from exc

    def close(self):
        self._client.close()

    def default_embedding_model(self) -> str:
        return "text-embedding-3-small"

    def generate(self, *, model: str, system: str, user: str, max_output_tokens: int,
                 temperature: float | None, top_p: float | None,
                 stop_sequences: Sequence[str] | None, timeout_s: float) -> LLMResponse:
        validate_parameters(max_output_tokens=max_output_tokens, temperature=temperature,
                            top_p=top_p, stop_sequences=stop_sequences, timeout_s=timeout_s)
        if stop_sequences is not None:
            raise ValueError("Responses API does not support stop_sequences")
        kwargs = dict(model=model, input=[{"role": "system", "content": system},
                                         {"role": "user", "content": user}],
                      max_output_tokens=max_output_tokens, store=False)
        if temperature is not None:
            kwargs["temperature"] = temperature
        if top_p is not None:
            kwargs["top_p"] = top_p
        response = self._client.responses.create(**kwargs, timeout=timeout_s)
        if getattr(response, "status", "completed") != "completed":
            raise ValueError("provider returned incomplete generation")
        text = response.output_text
        if not isinstance(text, str):
            raise ValueError("provider returned malformed generation")
        return LLMResponse(text, getattr(response, "model", None) or model,
                           usage_metadata(getattr(response, "usage", None)))

    def embed(self, *, model: str, texts: Sequence[str], timeout_s: float,
              task_type=None) -> list[list[float]]:
        if task_type is not None:
            raise ValueError("OpenAI embeddings do not accept task_type; use explicit text prefix")
        response = self._client.embeddings.create(model=model, input=list(texts),
                                                  encoding_format="float", timeout=timeout_s)
        if getattr(response, "model", model) != model:
            raise ValueError("embedding model identity mismatch")
        return indexed_vectors(response.data, len(texts))
