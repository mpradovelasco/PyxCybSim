from __future__ import annotations

import os
from .base import LLMResponse, ProviderDiagnostic, capabilities, usage_metadata, validate_parameters, validate_vectors
from .base import model_list


class GeminiProvider:
    name = "gemini"
    capabilities = capabilities(name)

    def __init__(self, api_key=None, *, client=None):
        if client is not None:
            self._client = client
            return
        key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
        if not key:
            raise ProviderDiagnostic("credential_missing")
        try:
            from google import genai
        except ImportError as exc:
            raise ProviderDiagnostic("provider_sdk_unavailable") from exc
        try:
            self._client = genai.Client(api_key=key, vertexai=False, http_options={
                "base_url": "https://generativelanguage.googleapis.com", "api_version": "v1beta",
                "retry_options": {"attempts": 1},
                "client_args": {"trust_env": False, "follow_redirects": False},
                "async_client_args": {"trust_env": False, "follow_redirects": False}})
        except (TypeError, ValueError) as exc:
            raise ProviderDiagnostic("provider_configuration_invalid") from exc

    def close(self):
        self._client.close()

    def default_embedding_model(self):
        return "gemini-embedding-001"

    def list_models(self, *, timeout_s, runtime=None):
        page = self._client.models.list(config={"page_size": 500, "http_options": self._http(timeout_s)})
        # Iterating the Pager would silently request further pages.
        return model_list([item.name for item in page.page], more_available=bool(page.config.get("page_token")))

    @staticmethod
    def _http(timeout_s):
        return {"timeout": max(1, int(timeout_s * 1000)), "retry_options": {"attempts": 1}}

    def generate(self, *, model, system, user, max_output_tokens, temperature,
                 top_p, stop_sequences, timeout_s, reasoning_effort=None):
        if reasoning_effort is not None:
            raise ValueError("reasoning_effort_unsupported_by_adapter")
        validate_parameters(max_output_tokens=max_output_tokens, temperature=temperature,
                            top_p=top_p, stop_sequences=stop_sequences, timeout_s=timeout_s)
        config = {"system_instruction": system, "max_output_tokens": max_output_tokens,
                  "http_options": self._http(timeout_s),
                  "automatic_function_calling": {"disable": True}}
        for key, value in (("temperature", temperature), ("top_p", top_p), ("stop_sequences", stop_sequences)):
            if value is not None:
                config[key] = list(value) if key == "stop_sequences" else value
        response = self._client.models.generate_content(model=model, contents=user, config=config)
        candidates = getattr(response, "candidates", None)
        if candidates and str(getattr(candidates[0], "finish_reason", "STOP")).split(".")[-1] != "STOP":
            raise ValueError("provider returned incomplete generation")
        if not isinstance(response.text, str):
            raise ValueError("provider returned malformed generation")
        return LLMResponse(response.text, getattr(response, "model_version", None) or model,
                           usage_metadata(getattr(response, "usage_metadata", None)))

    def embed(self, *, model, texts, timeout_s, task_type=None):
        config = {"http_options": self._http(timeout_s)}
        if task_type is not None:
            if task_type not in {"RETRIEVAL_QUERY", "RETRIEVAL_DOCUMENT", "SEMANTIC_SIMILARITY", "CLASSIFICATION", "CLUSTERING"}:
                raise ValueError("unsupported embedding task")
            config["task_type"] = task_type
        response = self._client.models.embed_content(model=model, contents=list(texts), config=config)
        return validate_vectors([item.values for item in response.embeddings or []], len(texts))
