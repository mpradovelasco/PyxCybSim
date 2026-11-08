"""Bounded OpenAI-compatible HTTP; endpoint fallback is explicit and observable."""
from __future__ import annotations

from dataclasses import dataclass, field
import time
from urllib.parse import urlsplit, unquote
from .base import IncompleteGeneration, LLMResponse, ProviderDiagnostic, capabilities, indexed_vectors, usage_metadata, validate_parameters
from .base import model_list
from ..contracts import Usage
from ..profiles import reject_secrets


@dataclass(frozen=True)
class LocalHTTPConfig:
    base_url: str
    api_key: str | None = field(default=None, repr=False)
    use_responses: bool = False
    chat_completions_path: str = "/v1/chat/completions"
    completions_path: str = "/v1/completions"
    responses_path: str = "/v1/responses"
    embeddings_path: str = "/v1/embeddings"
    endpoint_fallbacks: tuple[str, ...] = ()

    def __post_init__(self):
        url = urlsplit(self.base_url)
        if (url.scheme not in {"http", "https"} or not url.hostname or url.username
                or url.password or url.query or url.fragment):
            raise ValueError("sanitized HTTP(S) endpoint required")
        reject_secrets(self.base_url)
        if url.scheme != "https" and url.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("non-loopback HTTP requires HTTPS")
        for path in (self.chat_completions_path, self.completions_path, self.responses_path, self.embeddings_path):
            reject_secrets(path)
            decoded = unquote(path)
            if (not path.startswith("/") or path.startswith("//") or ".." in path
                    or ".." in decoded or decoded.startswith("//")
                    or any(ch in decoded for ch in ("?", "#", "\\", "\r", "\n")) or urlsplit(path).netloc):
                raise ValueError("endpoint path must remain inside configured origin")
        primary = "responses" if self.use_responses else "chat"
        if (any(x not in {"responses", "chat", "completions"} for x in self.endpoint_fallbacks)
                or primary in self.endpoint_fallbacks or len(set(self.endpoint_fallbacks)) != len(self.endpoint_fallbacks)):
            raise ValueError("invalid explicit endpoint fallback list")
        object.__setattr__(self, "endpoint_fallbacks", tuple(self.endpoint_fallbacks))


class LocalHTTPProvider:
    name = "local"
    capabilities = capabilities(name)

    def __init__(self, cfg: LocalHTTPConfig, *, client=None):
        self._cfg = cfg
        if client is not None:
            self._client = client
            return
        import httpx
        headers = {"Content-Type": "application/json"}
        if cfg.api_key:
            headers["Authorization"] = f"Bearer {cfg.api_key}"
        self._client = httpx.Client(headers=headers, trust_env=False, follow_redirects=False)

    def close(self):
        self._client.close()

    def default_embedding_model(self):
        raise ValueError("explicit local embedding model required; discovery is not implicit")

    def list_models(self, *, timeout_s, runtime=None):
        base = self._cfg.base_url.rstrip("/")
        ollama = runtime is not None and runtime.runtime.lower() == "ollama"
        url = ((base[:-3] if base.endswith("/v1") else base) + "/api/tags"
               if ollama else self._url("/v1/models"))
        # Stream a bounded page; never follow redirects or retry another endpoint.
        with self._client.stream("GET", url, timeout=timeout_s) as response:
            response.raise_for_status()
            raw = bytearray()
            for chunk in response.iter_bytes():
                if len(raw) + len(chunk) > 1_048_576:
                    raise ProviderDiagnostic("provider_invalid_response")
                raw.extend(chunk)
        import json
        try:
            data = json.loads(raw)
            entries = data["models" if ollama else "data"]
            if not isinstance(entries, list) or len(entries) > 1000:
                raise ValueError("invalid listing")
            return model_list([item["name" if ollama else "id"] for item in entries])
        except (KeyError, TypeError, ValueError):
            raise ProviderDiagnostic("provider_invalid_response") from None

    def _url(self, path):
        base = self._cfg.base_url.rstrip("/")
        # Accept configured API roots both with and without /v1.
        if base.endswith("/v1") and path.startswith("/v1/"):
            path = path[3:]
        return base + path

    def _post_json(self, path, payload, *, timeout_s):
        response = self._client.post(self._url(path), json=payload, timeout=timeout_s)
        response.raise_for_status()
        try:
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("JSON object required")
        except ValueError as exc:
            raise ProviderDiagnostic("provider_invalid_response") from exc
        return data

    @staticmethod
    def _responses_text(data):
        """Accept completed message output; empty/refusal conditions stay explicit."""
        if (data.get("error") is not None or data.get("status") != "completed"
                or data.get("object", "response") != "response" or not isinstance(data.get("output"), list)):
            raise ValueError("invalid Responses success envelope")
        texts, refusals = [], []
        for item in data["output"]:
            if (not isinstance(item, dict) or item.get("type") != "message"
                    or item.get("role") != "assistant" or not isinstance(item.get("content"), list)):
                raise ValueError("invalid Responses output item")
            for part in item["content"]:
                if not isinstance(part, dict):
                    raise ValueError("invalid Responses content")
                kind = part.get("type")
                if kind == "output_text" and isinstance(part.get("text"), str):
                    texts.append(part["text"])
                elif kind == "refusal" and isinstance(part.get("refusal"), str):
                    refusals.append(part["refusal"])
                else:
                    raise ValueError("invalid Responses content type")
        text = "".join(texts)
        if "output_text" in data and data["output_text"] != text:
            raise ValueError("inconsistent Responses output_text")
        return text, "refusal" if refusals else "text" if text else "empty"

    def generate(self, *, model, system, user, max_output_tokens, temperature,
                 top_p, stop_sequences, timeout_s, reasoning_effort=None):
        if reasoning_effort is not None:
            raise ValueError("reasoning_effort_unsupported_by_adapter")
        validate_parameters(max_output_tokens=max_output_tokens, temperature=temperature,
                            top_p=top_p, stop_sequences=stop_sequences, timeout_s=timeout_s)
        flavors = ("responses" if self._cfg.use_responses else "chat",) + self._cfg.endpoint_fallbacks
        if "responses" in flavors and stop_sequences is not None:
            raise ValueError("Responses stop_sequences unsupported")
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
        deadline = time.monotonic() + timeout_s
        attempts = []
        for flavor in flavors:
            left = deadline - time.monotonic()
            if left <= 0:
                error = TimeoutError("endpoint fallback deadline exhausted")
                error.endpoint_attempts = tuple(attempts)
                raise error
            path = {"responses": self._cfg.responses_path, "chat": self._cfg.chat_completions_path,
                    "completions": self._cfg.completions_path}[flavor]
            payload = {"model": model}
            if flavor == "responses":
                payload.update(input=messages, max_output_tokens=max_output_tokens, store=False)
            elif flavor == "chat":
                payload.update(messages=messages, max_tokens=max_output_tokens, stream=False)
            else:
                payload.update(prompt=(system + "\n\n" if system else "") + user,
                               max_tokens=max_output_tokens, echo=False, stream=False)
            for key, value in (("temperature", temperature), ("top_p", top_p), ("stop", stop_sequences)):
                if value is not None:
                    payload[key] = list(value) if key == "stop" else value
            attempts.append(flavor)
            try:
                data = self._post_json(path, payload, timeout_s=left)
            except Exception as exc:
                exc.endpoint_attempts = tuple(attempts)
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status in {404, 501} and flavor != flavors[-1]:
                    continue
                raise
            try:
                condition = "text"
                finish_reason = None
                if flavor == "responses":
                    text, condition = self._responses_text(data)
                else:
                    choices = data.get("choices")
                    if not isinstance(choices, list) or not choices:
                        raise ValueError("missing generation choices")
                    choice = choices[0]
                    finish_reason = choice.get("finish_reason")
                    if finish_reason not in (None, "stop", "length"):
                        raise ValueError("unexpected generation finish reason")
                    text = choice.get("message", {}).get("content") if flavor == "chat" else choice.get("text")
                if not isinstance(text, str):
                    raise ValueError("malformed generation text")
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                error = ProviderDiagnostic("provider_invalid_response")
                error.endpoint_attempts = tuple(attempts)
                raise error from exc
            meta = usage_metadata(data.get("usage"))
            if finish_reason == "length":
                # The provider returned a token-limited reply. Preserve usage
                # without publishing an unvalidated partial answer.
                error = IncompleteGeneration(reason="max_output_tokens",
                    usage=Usage(input_tokens=meta["input_tokens"], output_tokens=meta["output_tokens"]),
                    visible_text="")
                error.endpoint_attempts = tuple(attempts)
                raise error
            meta.update(endpoint_attempts=attempts, actual_endpoint=flavor, response_condition=condition)
            return LLMResponse(text, data.get("model") or model, meta)
        raise RuntimeError("no configured endpoint")

    def embed(self, *, model, texts, timeout_s, task_type=None):
        if task_type is not None:
            raise ValueError("generic embeddings task_type unsupported; use explicit prefix")
        try:
            data = self._post_json(self._cfg.embeddings_path, {"model": model, "input": list(texts)},
                                   timeout_s=timeout_s)
        except Exception as exc:
            if getattr(getattr(exc, "response", None), "status_code", None) in {404, 501}:
                raise NotImplementedError("configured endpoint does not support embeddings") from exc
            raise
        if data.get("model", model) != model:
            raise ValueError("embedding model identity mismatch")
        return indexed_vectors(data.get("data"), len(texts))
