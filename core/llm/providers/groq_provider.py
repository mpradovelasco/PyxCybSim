from __future__ import annotations

import os
from .base import LLMResponse, ProviderDiagnostic, capabilities, usage_metadata, validate_parameters, model_list


class GroqProvider:
    name = "groq"
    capabilities = capabilities(name)

    def __init__(self, api_key=None, *, client=None):
        if client is not None:
            self._client = client
            return
        key = api_key if api_key is not None else os.getenv("GROQ_API_KEY")
        if not key:
            raise ProviderDiagnostic("credential_missing")
        try:
            from groq import Groq
            import httpx
        except ImportError as exc:
            raise ProviderDiagnostic("provider_sdk_unavailable") from exc
        try:
            self._client = Groq(api_key=key, base_url="https://api.groq.com/openai/v1",
                                max_retries=0, http_client=httpx.Client(trust_env=False, follow_redirects=False))
        except (TypeError, ValueError) as exc:
            raise ProviderDiagnostic("provider_configuration_invalid") from exc

    def close(self):
        self._client.close()

    def default_embedding_model(self):
        raise NotImplementedError("Groq does not support embeddings")

    def list_models(self, *, timeout_s, runtime=None):
        page = self._client.models.list(timeout=timeout_s)
        return model_list([item.id for item in page.data])

    def embed(self, **kwargs):
        raise NotImplementedError("Groq does not support embeddings")

    def generate(self, *, model, system, user, max_output_tokens, temperature,
                 top_p, stop_sequences, timeout_s, reasoning_effort=None):
        if reasoning_effort is not None:
            raise ValueError("reasoning_effort_unsupported_by_adapter")
        validate_parameters(max_output_tokens=max_output_tokens, temperature=temperature,
                            top_p=top_p, stop_sequences=stop_sequences, timeout_s=timeout_s)
        kwargs = dict(model=model, messages=[{"role": "system", "content": system},
                                            {"role": "user", "content": user}],
                      max_tokens=max_output_tokens)
        for key, value in (("temperature", temperature), ("top_p", top_p), ("stop", stop_sequences)):
            if value is not None:
                kwargs[key] = list(value) if key == "stop" else value
        response = self._client.chat.completions.create(**kwargs, timeout=timeout_s)
        if not response.choices or response.choices[0].finish_reason not in ("stop", None):
            raise ValueError("provider returned incomplete generation")
        text = response.choices[0].message.content
        if not isinstance(text, str):
            raise ValueError("provider returned malformed generation")
        return LLMResponse(text, getattr(response, "model", None) or model,
                           usage_metadata(getattr(response, "usage", None)))
