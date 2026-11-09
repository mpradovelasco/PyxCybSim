"""Versioned profile resolution and transport identity; no SDK or network I/O."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, fields, is_dataclass, replace
from enum import Enum
from types import UnionType
from typing import get_args, get_origin, get_type_hints
from urllib.parse import urlsplit

from . import contracts as c
from .providers.base import capabilities

API_ENDPOINTS = {"openai": "https://api.openai.com/v1", "groq": "https://api.groq.com/openai/v1",
                 "gemini": "https://generativelanguage.googleapis.com"}
SDK_PACKAGES = {"local": "httpx", "openai": "openai", "groq": "groq", "gemini": "google-genai"}


def model_identifier(value):
    """Bounded provider identifier, never a URL, secret, label or capability claim."""
    if (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/@+\-]{0,255}", value)
            or "://" in value or any(part in {".", ".."} for part in value.split("/"))):
        raise ValueError("invalid_model_identifier")
    reject_secrets(value)
    return value


def with_session_model(profile, model_id=None):
    if model_id is None:
        return profile
    if profile.generation is None:
        raise ValueError("generation_route_required")
    model_id = model_identifier(model_id)
    if model_id == profile.generation.model.requested:
        return profile
    return replace(profile, generation=replace(profile.generation, model=c.ModelIdentity(model_id)))


def generation_preference_key(route):
    """Exact destination/adapter/reference identity, independent of chosen model."""
    return digest({key: value for key, value in asdict(route).items()
        if key in {"operation", "provider", "runtime", "credential"}})


def favorite_models(profile):
    if profile.generation is None:
        return ()
    key = generation_preference_key(profile.generation)
    return next((item.models for item in profile.model_shortlists if item.route_key == key), ())


def with_favorite_models(profile, models):
    if profile.generation is None:
        raise ValueError("generation_route_required")
    key = generation_preference_key(profile.generation)
    entry = c.ModelShortlist(key, tuple(models))
    entries = tuple(item for item in profile.model_shortlists if item.route_key != key)
    return replace(profile, model_shortlists=(*entries, entry) if entry.models else entries)


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def execution_settings(cfg) -> dict:
    return {key: getattr(cfg, key) for key in (
        "timeout_s", "deadline_s", "max_retries", "backoff_base_s", "max_output_tokens", "use_cache", "use_embed_cache",
        "temperature", "top_p", "stop_sequences", "local_use_responses",
        "local_endpoint_fallbacks", "local_chat_completions_path", "local_responses_path",
        "local_completions_path", "local_embeddings_path", "reasoning_effort",
        "generation_plan_hash")}


def bind_settings(profile: c.ResolvedProfile, cfg) -> c.ResolvedProfile:
    return replace(profile, execution_settings_hash=digest(execution_settings(cfg)),
                   retention_policy_hash=digest({"ttl": cfg.cache_ttl_s, "quota": cfg.cache_quota_bytes}))


def profile_config(profile, cfg):
    """Apply declared defaults before execution settings are bound to Preview."""
    return cfg if profile.parameters is None else replace(cfg, **{key: value
        for key, value in asdict(profile.parameters).items() if key != "max_output_tokens" or value is not None})


def resolve_profile(*, shipped: c.ResolvedProfile, user=None, project=None, request=None,
                    project_selected=False, allow_remote=False, allow_persistence=False):
    """Select snapshot using L0 precedence; intersect trusted session permissions."""
    choices = {c.SelectionScope.SHIPPED: shipped, c.SelectionScope.USER: user,
               c.SelectionScope.PROJECT: project, c.SelectionScope.REQUEST: request}
    selected = c.resolve_selection(shipped=shipped.profile_id,
        user=None if user is None else user.profile_id,
        project=None if project is None else project.profile_id,
        request=None if request is None else request.profile_id, project_selected=project_selected)
    value = choices[selected.scope]
    value = replace(value, allow_remote_egress=value.allow_remote_egress and allow_remote,
                    persistent_payloads=value.persistent_payloads and allow_persistence)
    decision = c.profile_policy(value)
    if not decision.allowed:
        raise ValueError("profile rejected: " + ",".join(decision.diagnostics))
    validate_profile_routes(value)
    return value, selected.scope


def validate_profile_routes(profile):
    for route in (profile.generation, profile.embedding, *profile.fallback_routes):
        if route is None:
            continue
        adapter = route.provider.adapter
        if adapter not in SDK_PACKAGES:
            raise ValueError("unknown adapter")
        endpoint = route.runtime.endpoint.rstrip("/")
        reject_secrets(asdict(route))
        if adapter in API_ENDPOINTS and endpoint != API_ENDPOINTS[adapter]:
            raise ValueError("cloud adapter endpoint must match its declared service")
        if adapter in API_ENDPOINTS and route.runtime.locality is not c.Locality.REMOTE:
            raise ValueError("cloud adapter cannot claim local execution")
        if adapter == "groq" and route.operation is c.Operation.EMBEDDING:
            raise ValueError("Groq embeddings unsupported")
        if not route.model.requested.strip():
            raise ValueError("explicit model required")
        model_identifier(route.model.requested)
        if route.runtime.locality is c.Locality.LOCAL:
            host = urlsplit(endpoint).hostname
            # Local-only routes cannot silently resolve a public name/proxy.
            import ipaddress
            try:
                address = ipaddress.ip_address(host)
            except ValueError:
                if host != "localhost":
                    raise ValueError("local route needs loopback or an explicit private IP") from None
            else:
                if not (address.is_loopback or address.is_private) or address.is_unspecified:
                    raise ValueError("local route requires local/private destination")
    if profile.parameters is not None:
        from .config import LLMConfig
        from .providers.base import assess_generation_parameters

        cfg = profile_config(profile, LLMConfig())
        routes = tuple(r for r in (profile.generation, *profile.fallback_routes)
                       if r is not None and r.operation is c.Operation.GENERATION)
        if routes:
            # Saving sampling defaults does not select a request's effort.
            # Preparation still rejects an incompatible omission or choice.
            assess_generation_parameters(routes, cfg, reasoning_effort=None,
                temperature=cfg.temperature, top_p=cfg.top_p, stop_sequences=cfg.stop_sequences,
                use_provider_default=False)


def route_from_config(cfg, operation, *, injected=None, injection_id=None):
    """Legacy identity is explicitly unverified; never upgrades it to LOCAL trust."""
    generating = operation is c.Operation.GENERATION
    name = (cfg.generate_provider if generating else cfg.embed_provider) or cfg.provider
    if injected is not None:
        declared = getattr(injected, "route_identity", None)
        declared = declared(operation) if callable(declared) else declared
        if declared is not None:
            if not isinstance(declared, c.RouteIdentity) or declared.operation is not operation:
                raise ValueError("injected route identity mismatch")
            reject_secrets(asdict(declared))
            # Legacy injection never grants trusted locality, even with a descriptor.
            return replace(declared, runtime=replace(declared.runtime, locality=c.Locality.UNKNOWN,
                           trust_evidence=None, no_cloud_forwarding=False))
        name = getattr(injected, "name", None)
        if not isinstance(name, str) or not name or len(name) > 100:
            raise ValueError("injected provider requires a bounded name")
        reject_secrets(name)
        support = getattr(injected, "capabilities", None)
        if not isinstance(support, c.ProviderCapabilities):
            support = c.ProviderCapabilities(
                generation=c.Support.SUPPORTED if callable(getattr(injected, "generate", None)) else c.Support.UNSUPPORTED,
                embeddings=c.Support.SUPPORTED if callable(getattr(injected, "embed", None)) else c.Support.UNSUPPORTED,
                evidence="legacy injected callable contract; unverified runtime")
        model = cfg.model if generating else cfg.embedding_model
        if model is None:
            default = getattr(injected, "default_embedding_model", None)
            model = default() if callable(default) else ""
        return c.RouteIdentity(operation, c.ProviderIdentity(name, injection_id, "injected"),
            c.RuntimeIdentity("injected-unverified", None, "https://injected.invalid", c.Locality.UNKNOWN),
            c.ModelIdentity(model), support)
    endpoint = ((cfg.local_generate_base_url if generating else cfg.local_embed_base_url)
                or cfg.local_base_url) if name == "local" else API_ENDPOINTS[name]
    model = cfg.model if generating else cfg.embedding_model
    if model is None:
        model = {"openai": "text-embedding-3-small", "gemini": "gemini-embedding-001"}.get(name, "")
    return c.RouteIdentity(operation, c.ProviderIdentity(name, "l1-1", "responses" if name == "openai" else
        "generateContent" if name == "gemini" else "chat/completions"),
        c.RuntimeIdentity(name, None, endpoint, c.Locality.UNKNOWN), c.ModelIdentity(model), capabilities(name))


_SECRET = re.compile(r"(?i)(?:\b(?:sk-|gsk_|AIza)[A-Za-z0-9_-]{8,}|\bbearer\s+\S+|-----BEGIN [A-Z ]*PRIVATE KEY|(?:api[_-]?key|password|secret|token)\s*[=:]\s*[^\s,;]+)")
_SECRET_FIELDS = {"api_key", "password", "secret", "access_token", "authorization", "local_api_key"}


def reject_secrets(value, *, known_secrets=()):
    """Conservative scanner, not a de-identification guarantee. No environment scan."""
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in _SECRET_FIELDS:
                raise ValueError("secret field forbidden")
            reject_secrets(str(key), known_secrets=known_secrets)
            reject_secrets(item, known_secrets=known_secrets)
    elif isinstance(value, (list, tuple)):
        for item in value:
            reject_secrets(item, known_secrets=known_secrets)
    elif isinstance(value, str):
        if _SECRET.search(value) or any(s and s in value for s in known_secrets):
            raise ValueError("possible secret value forbidden")
        for url in re.findall(r"https?://[^\s\"<>]+", value):
            parts = urlsplit(url)
            if parts.username or parts.password or parts.query or parts.fragment:
                raise ValueError("credential-bearing URL forbidden")


def encode_contract(value, *, known_secrets=()):
    if not isinstance(value, (c.ResolvedProfile, c.Persona, c.CredentialReference)):
        raise TypeError("only profile/persona/reference state can be exported")
    data = asdict(value)
    reject_secrets(data, known_secrets=known_secrets)
    return json.loads(json.dumps(data))


def decode_contract(cls, value):
    """Strict typed reconstruction; no dynamic import or arbitrary class names."""
    def decode(annotation, data):
        origin, args = get_origin(annotation), get_args(annotation)
        if origin is UnionType:
            if data is None and type(None) in args:
                return None
            return decode(next(a for a in args if a is not type(None)), data)
        if origin is tuple:
            if not isinstance(data, list):
                raise TypeError("array required")
            return tuple(decode(args[0], item) for item in data)
        if isinstance(annotation, type) and issubclass(annotation, Enum):
            return annotation(data)
        if is_dataclass(annotation):
            if not isinstance(data, dict) or set(data) - {f.name for f in fields(annotation)}:
                raise ValueError("unknown state field")
            hints = get_type_hints(annotation)
            return annotation(**{key: decode(hints[key], item) for key, item in data.items()})
        return data
    if cls not in (c.ResolvedProfile, c.Persona, c.CredentialReference):
        raise TypeError("unsupported state type")
    reject_secrets(value)
    return decode(cls, value)
