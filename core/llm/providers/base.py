from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Sequence
import math
import json

from ..contracts import ProviderCapabilities, Support


class ProviderDiagnostic(RuntimeError):
    """Safe adapter diagnostic; vendor exception remains available only as cause."""
    CODES = {"provider_sdk_unavailable", "credential_missing", "provider_configuration_invalid",
             "provider_invalid_response"}

    def __init__(self, code):
        if code not in self.CODES:
            raise ValueError("unknown provider diagnostic")
        self.code = code
        super().__init__(code)


def structured_error_code(exc):
    """Read bounded, already-buffered SDK/HTTP errors; return only known codes."""
    known = {"insufficient_quota": "quota_exhausted", "quota_exhausted": "quota_exhausted",
             "exhausted_quota": "quota_exhausted", "billing_hard_limit_reached": "quota_exhausted",
             "rate_limit_exceeded": "rate_limit", "rate_limit": "rate_limit",
             "invalid_api_key": "authentication_or_permission", "authentication_error": "authentication_or_permission",
             "invalid_request_error": "provider_configuration_invalid", "model_not_found": "provider_configuration_invalid"}
    candidates = [getattr(exc, "code", None)]
    body = getattr(exc, "body", None)
    response = getattr(exc, "response", None)
    if body is None and response is not None:
        try:
            raw = response.content  # never read a stream or issue another request
            if isinstance(raw, bytes) and len(raw) <= 16384:
                body = json.loads(raw)
        except (ValueError, RuntimeError, AttributeError):
            pass
    if isinstance(body, dict):
        error = body.get("error", body)
        if isinstance(error, dict):
            candidates.extend((error.get("code"), error.get("type"), error.get("status")))
    return next((known[value] for value in candidates
                 if isinstance(value, str) and len(value) <= 64 and value in known), None)


def endpoint_history(value):
    """Only protocol labels, never URLs, vendor bodies or arbitrary metadata."""
    return tuple(x for x in value[:64] if isinstance(x, str) and x in {"responses", "chat", "completions", "embeddings"}) if isinstance(value, (list, tuple)) else ()


def capabilities(name: str) -> ProviderCapabilities:
    """Adapter protocol evidence, not live endpoint/model qualification."""
    if name not in {"openai", "gemini", "groq", "local"}:
        return ProviderCapabilities()
    return ProviderCapabilities(
        generation=Support.SUPPORTED,
        embeddings=Support.UNSUPPORTED if name == "groq" else Support.SUPPORTED,
        streaming=Support.UNSUPPORTED, model_listing=Support.UNSUPPORTED,
        usage_metadata=Support.UNKNOWN if name == "local" else Support.SUPPORTED,
        evidence="adapter protocol / offline fixtures; model qualification separate",
        parameter_constraints=("no tools or streaming", "model-specific sampling support requires evidence")
        + (("stop_sequences unsupported by Responses",) if name == "openai" else ()),
    )


def validate_parameters(*, max_output_tokens, temperature, top_p, stop_sequences, timeout_s):
    if type(max_output_tokens) is not int or max_output_tokens <= 0:
        raise ValueError("positive integer output limit required")
    for value, upper in ((temperature, 2), (top_p, 1)):
        if value is not None and (type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= upper):
            raise ValueError("sampling parameter outside supported range")
    if stop_sequences is not None and (isinstance(stop_sequences, str) or
            any(not isinstance(s, str) or not s for s in stop_sequences)):
        raise ValueError("invalid stop sequences")
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError("positive finite timeout required")


def validate_vectors(vectors, count: int, dimension: int | None = None) -> list[list[float]]:
    if not isinstance(vectors, (list, tuple)) or len(vectors) != count:
        raise ValueError("embedding cardinality mismatch")
    out = []
    for vector in vectors:
        if not isinstance(vector, (list, tuple)) or not vector:
            raise ValueError("empty or malformed embedding")
        if dimension is None:
            dimension = len(vector)
        if len(vector) != dimension:
            raise ValueError("embedding dimension mismatch")
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in vector):
            raise ValueError("embedding values must be finite numbers")
        out.append([float(x) for x in vector])
    return out


def indexed_vectors(items, count: int) -> list[list[float]]:
    """Require a complete permutation; restore input order, never drop items."""
    if not isinstance(items, list) or len(items) != count:
        raise ValueError("embedding cardinality mismatch")
    by_index = {}
    for item in items:
        index = item.get("index") if isinstance(item, dict) else getattr(item, "index", None)
        vector = item.get("embedding") if isinstance(item, dict) else getattr(item, "embedding", None)
        if type(index) is not int or not 0 <= index < count or index in by_index:
            raise ValueError("invalid or duplicate embedding index")
        by_index[index] = vector
    return validate_vectors([by_index[i] for i in range(count)], count)


def usage_metadata(usage) -> dict:
    def number(*names):
        for name in names:
            value = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
            if type(value) is int and value >= 0:
                return value
        return None
    return {"input_tokens": number("input_tokens", "prompt_tokens", "prompt_token_count"),
            "output_tokens": number("output_tokens", "completion_tokens", "candidates_token_count"),
            "cost": None, "currency": None, "pricing_source_and_date": None}


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    meta: dict[str, Any]


class Provider(Protocol):
    name: str

    def default_embedding_model(self) -> str:
        ...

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
        ...

    def embed(
        self,
        *,
        model: str,
        texts: Sequence[str],
        timeout_s: float,
    ) -> list[list[float]]:
        ...
