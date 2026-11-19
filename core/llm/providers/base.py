from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from functools import lru_cache
from typing import Any, Protocol, Sequence
import math
import json

from ..contracts import ProviderCapabilities, Support
from .. import contracts as c

LUNA_EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
LUNA_DEFAULT_EFFORT = "medium"
CAPABILITY_CONTRACT = "ux3-2e-reasoning-effort-v1"
EVIDENCE_REVIEW_UNTIL = "2026-12-19"


@lru_cache(maxsize=1)
def installed_transport_versions():
    """Immutable local package metadata, without constructing providers."""
    values = []
    for name in ("openai", "groq", "google-genai", "httpx"):
        try:
            value = version(name)
        except PackageNotFoundError:
            value = None
        values.append((name, value))
    return tuple(values)


@dataclass(frozen=True)
class ModelList:
    """One bounded listing page; identifiers are not qualified capabilities."""
    models: tuple[str, ...]
    more_available: bool = False


def model_list(values, *, more_available=False):
    from ..profiles import model_identifier

    if not isinstance(values, (list, tuple)) or len(values) > 1000:
        raise ProviderDiagnostic("provider_invalid_response")
    try:
        names = tuple(dict.fromkeys(model_identifier(value) for value in values))
    except ValueError:
        raise ProviderDiagnostic("provider_invalid_response") from None
    return ModelList(names[:500], bool(more_available or len(names) > 500))


def listing_endpoint(route):
    """Actual listing transport; runtime type is explicit, never guessed by port."""
    base = route.runtime.endpoint.rstrip("/")
    adapter = route.provider.adapter
    if adapter in {"openai", "groq"}:
        return base + "/models"
    if adapter == "gemini":
        return base + "/v1beta/models"
    if adapter == "local":
        if route.runtime.runtime.lower() == "ollama":
            return (base[:-3] if base.endswith("/v1") else base) + "/api/tags"
        return base + ("/models" if base.endswith("/v1") else "/v1/models")
    raise ValueError("model_listing_unsupported")


def normalize_effort(value):
    """None is omission; an explicit 'none' is a transmitted choice."""
    if value is None:
        return None
    if not isinstance(value, str) or value.strip().lower() not in LUNA_EFFORTS:
        raise ValueError("invalid_reasoning_effort")
    return value.strip().lower()


def installed_openai_version():
    try:
        return version("openai")
    except PackageNotFoundError:
        return None


@lru_cache(maxsize=4)
def openai_serialization_compatible(sdk_version):
    """Exercise the installed SDK offline; no version-range or enum inference.

    The synthetic client cannot reach a socket and carries no user credential.
    This proves serialization only, separately from documented model support.
    """
    try:
        if sdk_version is None or sdk_version != version("openai"):
            return False
        import httpx
        from openai import OpenAI

        seen = []
        def respond(request):
            seen.append((str(request.url), json.loads(request.content)))
            return httpx.Response(200, json={"id": "offline", "object": "response",
                "created_at": 0, "status": "completed", "model": "gpt-6-luna", "output": []})
        with OpenAI(api_key="offline-serialization-fixture", base_url="https://api.openai.com/v1",
                max_retries=0, http_client=httpx.Client(transport=httpx.MockTransport(respond),
                trust_env=False, follow_redirects=False)) as client:
            for effort in (None, *LUNA_EFFORTS):
                options = {} if effort is None else {"reasoning": {"effort": effort}}
                client.responses.create(model="gpt-6-luna", input="offline", store=False,
                                        max_output_tokens=800, **options)
                endpoint, payload = seen[-1]
                if (endpoint != "https://api.openai.com/v1/responses" or payload.get("store") is not False
                        or payload.get("max_output_tokens") != 800
                        or ("reasoning" in payload if effort is None else payload.get("reasoning") != options["reasoning"])):
                    return False
        return len(seen) == 7
    except (ImportError, AttributeError, TypeError, ValueError, RuntimeError):
        return False


def transport_projections(route, cfg=None):
    """Enumerate actual configured transports, including LocalHTTP fallbacks."""
    if route.provider.adapter != "local":
        path = {"openai": "/responses", "groq": "/chat/completions",
                "gemini": "/v1beta/models"}.get(route.provider.adapter, "")
        if route.operation is c.Operation.EMBEDDING and route.provider.adapter == "openai":
            path = "/embeddings"
        flavor = "responses" if route.provider.adapter == "openai" and route.operation is c.Operation.GENERATION else route.provider.api_flavor
        return ((route.runtime.endpoint.rstrip("/") + path, flavor),)
    if cfg is None:
        return ((route.runtime.endpoint, route.provider.api_flavor),)
    if route.operation is c.Operation.EMBEDDING:
        choices = ((cfg.local_embeddings_path, "embeddings"),)
    else:
        flavors = ("responses" if cfg.local_use_responses else "chat", *cfg.local_endpoint_fallbacks)
        paths = {"responses": cfg.local_responses_path, "chat": cfg.local_chat_completions_path,
                 "completions": cfg.local_completions_path}
        if any(flavor not in paths for flavor in flavors):
            raise ValueError("unsupported_endpoint_flavor")
        choices = tuple((paths[flavor], flavor) for flavor in flavors)
    base = route.runtime.endpoint.rstrip("/")
    return tuple((base + (path[3:] if base.endswith("/v1") and path.startswith("/v1/") else path),
                  flavor) for path, flavor in choices)


def official_openai_responses(route, endpoint, flavor):
    """The declaration used by the accepted UX3-2 Responses transport."""
    runtime = route.runtime
    return (route.operation is c.Operation.GENERATION
            and route.provider == c.ProviderIdentity("openai", "l1-1", "responses")
            and flavor == "responses" and endpoint == "https://api.openai.com/v1/responses"
            and runtime.endpoint.rstrip("/") == "https://api.openai.com/v1"
            and runtime.runtime in {"openai", "openai-api"} and runtime.version is None
            and runtime.locality is c.Locality.REMOTE and runtime.remote_tls_verified)


def effective_capabilities(route, cfg=None):
    """Offline facts, distinct from real-provider/account qualification.

    Installed SDK serialization is checked offline. Unreviewed adapter/runtime/
    model revisions fail closed; stored declarations cannot establish support.
    """
    result = []
    for endpoint, flavor in transport_projections(route, cfg):
        adapter = route.provider.adapter
        known = adapter in {"openai", "local", "groq", "gemini"}
        adapter_support = (Support.SUPPORTED if adapter == "openai" else
                           Support.UNSUPPORTED if known else Support.UNKNOWN)
        reason = "adapter_effort_not_implemented" if adapter_support is Support.UNSUPPORTED else "model_route_not_verified"
        evidence = None
        documented = route_support = Support.UNKNOWN
        official = official_openai_responses(route, endpoint, flavor)
        compatible_runtime = route.runtime.runtime.lower() == "openai" or official
        checks = ((route.operation is c.Operation.GENERATION, "generation_operation_required"),
            (adapter == "openai", "official_openai_adapter_required"),
            (route.provider.version in (None, "1", "l1-1"), "adapter_contract_version_not_verified"),
            (route.provider.api_flavor.lower() == "responses", "profile_api_flavor_must_be_responses"),
            (endpoint == "https://api.openai.com/v1/responses", "official_openai_endpoint_required"),
            (compatible_runtime, "runtime_identity_not_verified"),
            (route.runtime.version in (None, "1"), "runtime_version_not_verified"),
            (route.model.requested == "gpt-6-luna", "model_effort_not_documented"),
            (route.model.resolved in (None, "gpt-6-luna") and route.model.revision is None,
             "model_revision_not_verified"))
        exact = all(valid for valid, _ in checks)
        if adapter_support is Support.SUPPORTED and not exact:
            reason = next(message for valid, message in checks if not valid)
        if exact:
            documented = Support.SUPPORTED
            sdk = installed_openai_version()
            if (sdk != "2.44.0" or dict(installed_transport_versions()).get("httpx") != "0.28.1"
                    or not openai_serialization_compatible(sdk)):
                reason = "sdk_serialization_not_verified"
            elif date.today().isoformat() > EVIDENCE_REVIEW_UNTIL:
                reason = "capability_evidence_review_expired"
            else:
                evidence = c.CapabilityEvidence(route, endpoint, flavor, CAPABILITY_CONTRACT, sdk,
                    ("https://developers.openai.com/api/docs/models/gpt-6-luna",
                     "https://developers.openai.com/api/docs/guides/deployment-checklist"),
                    "2026-11-19", EVIDENCE_REVIEW_UNTIL, "documented-and-offline-tested",
                    LUNA_EFFORTS, LUNA_DEFAULT_EFFORT, 1_050_000, 128_000,
                    historically_accepted_efforts=("none", "low") if official else ())
                route_support = route.capabilities.generation
                if route_support is not Support.SUPPORTED:
                    reason = "stored_route_restricts_support"
                elif official:
                    reason = "offline_tested_with_historical_acceptance"
                else:
                    reason = "offline_tested_not_provider_qualified"
        if adapter_support is Support.UNSUPPORTED:
            route_support = Support.UNSUPPORTED
        result.append(c.EffectiveCapabilities(route, endpoint, flavor, adapter_support,
            documented, route_support, Support.UNKNOWN, evidence, reason))
    return tuple(result)


class GenerationParameterError(ValueError):
    """Expected capability rejection, distinct from malformed caller arguments."""

    def __init__(self, code, capability):
        self.code = code
        self.capability_identity = capability.identity
        super().__init__(code)


def reasoning_effort_issue(item, effort, *, temperature, top_p, use_provider_default=True):
    if effort is not None:
        if (item.route_effort is not Support.SUPPORTED or item.evidence is None
                or effort not in item.evidence.effort_values):
            return "reasoning_effort_unavailable"
        if "reasoning_effort:unsupported" in item.route.capabilities.parameter_constraints:
            return "unsupported_model_parameter:reasoning_effort"
    elif use_provider_default and item.documented_effort is Support.SUPPORTED:
        effort = LUNA_DEFAULT_EFFORT if item.evidence is None else item.evidence.default_effort
    if effort not in (None, "none") and (temperature is not None or top_p is not None):
        return "reasoning_effort_sampling_conflict"
    return None


def explicit_effort_options(assessments, *, temperature=None, top_p=None):
    """Intersect evidenced, executable choices across all reviewed destinations."""
    if not assessments or assessments[0].evidence is None:
        return ()
    return tuple(effort for effort in assessments[0].evidence.effort_values
        if all(reasoning_effort_issue(item, effort, temperature=temperature, top_p=top_p) is None
               for item in assessments))


def assess_generation_parameters(routes, cfg, *, reasoning_effort, temperature, top_p,
                                 stop_sequences, use_provider_default=True):
    effort = normalize_effort(reasoning_effort)
    assessments = tuple(item for route in routes for item in effective_capabilities(route, cfg))
    for item in assessments:
        issue = reasoning_effort_issue(item, effort, temperature=temperature, top_p=top_p,
                                      use_provider_default=use_provider_default)
        if issue is not None:
            raise GenerationParameterError(issue, item)
        if stop_sequences is not None and (item.route.provider.adapter == "openai"
                or item.api_flavor == "responses"):
            raise GenerationParameterError("Responses stop_sequences unsupported", item)
        for name, value in (("temperature", temperature), ("top_p", top_p), ("stop_sequences", stop_sequences)):
            if value is not None and f"{name}:unsupported" in item.route.capabilities.parameter_constraints:
                raise GenerationParameterError("unsupported_model_parameter:" + name, item)
    return effort, assessments


class ProviderDiagnostic(RuntimeError):
    """Safe adapter diagnostic; vendor exception remains available only as cause."""
    CODES = {"provider_sdk_unavailable", "credential_missing", "provider_configuration_invalid",
             "provider_invalid_response", "provider_refusal"}

    def __init__(self, code):
        if code not in self.CODES:
            raise ValueError("unknown provider diagnostic")
        self.code = code
        super().__init__(code)


class IncompleteGeneration(ValueError):
    """Bounded visible output and usage; never raw bodies or hidden reasoning."""

    def __init__(self, *, reason, usage, visible_text):
        from ..profiles import reject_secrets

        reason = reason if reason in {"max_output_tokens", "content_filter"} else "unspecified"
        text = visible_text[:4096] if isinstance(visible_text, str) else ""
        text = "".join(ch for ch in text if ch in "\n\t" or ord(ch) >= 32)
        try:
            reject_secrets(text)
        except ValueError:
            text = ""
        self.diagnostic = c.IncompleteDiagnostic(reason, usage, text)
        super().__init__("incomplete_generation_response")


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
        streaming=Support.UNSUPPORTED, model_listing=Support.SUPPORTED,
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

    def list_models(self, *, timeout_s: float, runtime=None) -> ModelList:
        ...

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
        reasoning_effort: str | None = None,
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
