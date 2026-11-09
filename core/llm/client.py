"""Lazy dual routing with bounded execution and preview-bound product requests."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import math
import queue
import threading
import time
import uuid
from typing import Any, Callable, Sequence

from . import contracts as c
from .cache import CacheRecord, DiskCache
from .config import LLMConfig
from .profiles import (bind_settings, digest, execution_settings, reject_secrets,
                       route_from_config, validate_profile_routes)
from .providers.base import (Provider, ProviderDiagnostic, endpoint_history, structured_error_code,
                             GenerationParameterError, IncompleteGeneration, assess_generation_parameters, normalize_effort,
                             validate_parameters, validate_vectors)


@dataclass(frozen=True)
class AskResult:
    text: str
    provider: str
    model: str
    cached: bool
    meta: dict[str, Any]
    provenance: c.RouteProvenance = c.RouteProvenance()
    usage: c.Usage = c.Usage()


class CancellationToken:
    def __init__(self):
        self._event = threading.Event()

    def cancel(self):
        self._event.set()

    @property
    def cancelled(self):
        return self._event.is_set()


class LLMExecutionError(RuntimeError):
    """Safe public diagnostic. Original exception retained as cause, never logged."""
    def __init__(self, code, provenance=c.RouteProvenance()):
        super().__init__(code)
        self.code, self.provenance = code, provenance
        self.meta = {}


def _error_code(exc):
    if isinstance(exc, ProviderDiagnostic):
        return exc.code
    structured = structured_error_code(exc)
    if structured is not None:
        return structured
    status = (getattr(exc, "status_code", None) or getattr(exc, "status", None)
              or getattr(exc, "code", None)
              or getattr(getattr(exc, "response", None), "status_code", None))
    # Inspect vendor error codes, but never expose messages or response bodies.
    message = str(exc).lower()
    if any(x in message for x in ("insufficient_quota", "quota exhausted", "billing", "resource quota")):
        return "quota_exhausted"
    if status in {401, 403}:
        return "authentication_or_permission"
    if status == 429:
        return "rate_limit"
    if status in {408, 409, 500, 502, 503, 504}:
        return "transient_http"
    if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
        return "timeout"
    if "connect" in type(exc).__name__.lower():
        return "connection_unavailable"
    if isinstance(exc, NotImplementedError):
        return "unsupported_capability"
    if isinstance(exc, (TypeError, ValueError)):
        return "invalid_request_or_response"
    return "provider_failure"


def _is_retryable_error(exc):
    return _error_code(exc) in {"rate_limit", "transient_http", "timeout", "connection_unavailable"}


def _retry_after(exc):
    headers = getattr(getattr(exc, "response", None), "headers", {})
    value = headers.get("retry-after") if headers else None
    if value is None:
        return None
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        try:
            seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return None
    return max(0.0, seconds) if math.isfinite(seconds) else None


def serialized_payload(operation, payload):
    """Canonical transport input for the L0 preview, without prompt assembly."""
    return json.dumps({"operation": operation.value, **payload}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class LLMClient:
    def __init__(self, cfg: LLMConfig, *, provider: Provider | None = None,
                 generate_provider: Provider | None = None, embed_provider: Provider | None = None,
                 route_factory=None, credential_resolver=None, state_locations=None):
        self.cfg = cfg
        self._generation = provider if provider is not None else generate_provider
        self._embedding = provider if provider is not None else embed_provider
        self._route_providers = {}
        self._injected_routes = {}
        self._injection_ids = {id(p): uuid.uuid4().hex for p in (self._generation, self._embedding) if p is not None}
        self._route_factory = route_factory
        self._credential_resolver = credential_resolver
        self._state_locations = state_locations
        self._cache = self._embed_cache = None
        self._lock = threading.Lock()
        self._closed = False
        self.last_embed_meta = {}
        if cfg.profile is not None:
            if not c.profile_policy(cfg.profile).allowed:
                raise ValueError("invalid product profile")
            validate_profile_routes(cfg.profile)
            if bind_settings(cfg.profile, cfg) != cfg.profile:
                raise ValueError("profile execution/retention settings must be bound before preview")

    def _primary(self, operation):
        if self.cfg.profile:
            route = self.cfg.profile.generation if operation is c.Operation.GENERATION else self.cfg.profile.embedding
            if route is None:
                raise ValueError("operation route not selected")
            return route
        injected = self._generation if operation is c.Operation.GENERATION else self._embedding
        if injected is None:
            return route_from_config(self.cfg, operation)
        if operation not in self._injected_routes:
            self._injected_routes[operation] = route_from_config(self.cfg, operation,
                injected=injected, injection_id=self._injection_ids[id(injected)])
        return self._injected_routes[operation]

    @property
    def generate_provider(self):
        return self._provider(self._primary(c.Operation.GENERATION))

    @property
    def embed_provider(self):
        return self._provider(self._primary(c.Operation.EMBEDDING))

    @property
    def cache(self):
        if self._cache is None:
            self._cache = self._new_cache(c.Operation.GENERATION)
        return self._cache

    def _new_cache(self, operation):
        if self.cfg.profile:
            from .state import StateLocations, StateStore
            locations = self._state_locations or StateLocations.resolve()
            owner = c.StateOwner.PROJECT if locations.project is not None else c.StateOwner.USER
            root = StateStore(locations).cache_root(owner)
        else:
            root = (self.cfg.embedding_cache_dir or self.cfg.cache_dir / "embeddings"
                    if operation is c.Operation.EMBEDDING else self.cfg.cache_dir)
        return DiskCache(root, scope=operation.value, ttl_s=self.cfg.cache_ttl_s,
                         quota_bytes=self.cfg.cache_quota_bytes)

    def cache_plan(self, operation, enabled):
        """Pure retention-plan identity for an L0 preview; creates no directory."""
        enabled = bool(enabled and (self.cfg.profile is None or self.cfg.profile.persistent_payloads))
        location = str(self._new_cache(operation).cache_dir) if enabled else None
        return digest({"enabled": enabled, "location": location, "plaintext": True,
                       "scope": operation.value, "schema": DiskCache.SCHEMA,
                       "ttl": self.cfg.cache_ttl_s, "quota": self.cfg.cache_quota_bytes})

    def _provider(self, route):
        key = c.contract_hash(route)
        if key in self._route_providers:
            return self._route_providers[key]
        primary = self._primary(route.operation)
        injected = self._generation if route.operation is c.Operation.GENERATION else self._embedding
        if injected is not None and (route == primary or self.cfg.profile is None):
            result = injected
        elif self._route_factory:
            result = self._route_factory(route)
        else:
            result = self._make_provider(route)
        if self.cfg.profile and (injected is not None and route == primary or self._route_factory):
            declared = getattr(result, "route_identity", None)
            declared = declared(route.operation) if callable(declared) else declared
            if declared != route:
                raise ProviderDiagnostic("provider_configuration_invalid")
        self._route_providers[key] = result
        return result

    def _make_provider(self, route):
        from . import providers
        key = None
        ref = route.credential
        if ref is not None:
            if self._credential_resolver:
                key = self._credential_resolver(ref)
            else:
                from .credentials import resolve_credential
                key = resolve_credential(ref)
            if not key:
                raise ProviderDiagnostic("credential_missing")
        name = route.provider.adapter
        if self.cfg.profile and name != "local" and ref is None:
            raise ProviderDiagnostic("credential_missing")
        if name == "local":
            config = providers.LocalHTTPConfig(
                base_url=route.runtime.endpoint,
                api_key=key if self.cfg.profile else self.cfg.local_api_key,
                use_responses=self.cfg.local_use_responses,
                chat_completions_path=self.cfg.local_chat_completions_path,
                completions_path=self.cfg.local_completions_path,
                responses_path=self.cfg.local_responses_path,
                embeddings_path=self.cfg.local_embeddings_path,
                endpoint_fallbacks=self.cfg.local_endpoint_fallbacks)
            return providers.LocalHTTPProvider(config)
        classes = {"openai": providers.OpenAIProvider, "gemini": providers.GeminiProvider, "groq": providers.GroqProvider}
        return classes[name](api_key=key)

    def _guard(self, operation, payload, preview, authorization, token):
        if self._closed:
            raise LLMExecutionError("client_closed")
        if token.cancelled:
            raise LLMExecutionError("cancelled")
        if self.cfg.profile is None:
            if preview is not None or authorization is not None:
                raise LLMExecutionError("product_profile_required")
            return (replace(self._primary(operation), model=c.ModelIdentity(payload["model"])),)
        if preview is None or preview.request.profile != self.cfg.profile:
            raise LLMExecutionError("stale_or_missing_preview")
        try:
            reject_secrets(payload)
        except ValueError:
            raise LLMExecutionError("possible_secret_in_payload") from None
        if bind_settings(self.cfg.profile, self.cfg) != self.cfg.profile:
            raise LLMExecutionError("stale_execution_settings")
        if preview.serialized_messages != serialized_payload(operation, payload):
            raise LLMExecutionError("preview_payload_mismatch")
        if preview.cache_plan_hash != self.cache_plan(operation, payload["cache"]):
            raise LLMExecutionError("stale_cache_plan")
        decision = c.authorization_policy(preview, authorization)
        if not decision.allowed:
            raise LLMExecutionError("authorization_rejected:" + ",".join(decision.diagnostics))
        expected = c.Operation.GENERATION if preview.action in {c.Action.SEND, c.Action.LIST_MODELS} else c.Operation.EMBEDDING
        if operation is not expected:
            raise LLMExecutionError("authorization_operation_mismatch")
        return preview.routes

    def list_models(self, *, preview, authorization, cancellation=None, consistency_check=None):
        """One authorized GET on the primary route; no generation/cache/retry."""
        from .providers.base import ModelList, listing_endpoint, model_list

        token = cancellation or CancellationToken()
        route = self._primary(c.Operation.GENERATION)
        payload = dict(purpose="list_models", method="GET", endpoint=listing_endpoint(route), cache=False)
        deadline = time.monotonic() + min(15.0, self.cfg.deadline_s)
        def guard():
            if preview.action is not c.Action.LIST_MODELS:
                raise LLMExecutionError("authorization_operation_mismatch")
            routes = self._guard(c.Operation.GENERATION, payload, preview, authorization, token)
            if routes != (route,):
                raise LLMExecutionError("listing_primary_only")
            if time.monotonic() >= deadline:
                raise LLMExecutionError("total_deadline_exceeded")
        def current():
            guard()
            if consistency_check is not None:
                consistency_check()
        def call(provider, timeout):
            method = getattr(provider, "list_models", None)
            if method is None:
                raise NotImplementedError("model listing unavailable")
            return method(timeout_s=timeout, runtime=route.runtime)
        current()
        try:
            result = self._bounded(route, call, min(self.cfg.timeout_s, deadline - time.monotonic()),
                                   token, guard, current)
            current()
            if not isinstance(result, ModelList):
                raise ProviderDiagnostic("provider_invalid_response")
            return model_list(result.models, more_available=result.more_available)
        except LLMExecutionError:
            raise
        except Exception as exc:
            status = (getattr(exc, "status_code", None)
                      or getattr(getattr(exc, "response", None), "status_code", None))
            if status in {404, 405, 501}:
                raise LLMExecutionError("listing_endpoint_unavailable") from None
            raise LLMExecutionError(_error_code(exc)) from exc

    def _bounded(self, route, call, timeout, token, guard, checkpoint):
        results = queue.Queue(maxsize=1)
        abandoned = threading.Event()
        def abandon():
            abandoned.set()
            self._closed = True
            # Close supported transports asynchronously; no UI wait on a stuck SDK.
            provider = self._route_providers.get(c.contract_hash(route))
            close = getattr(provider, "close", None)
            if close:
                def close_safely():
                    try:
                        close()
                    except Exception:
                        pass
                threading.Thread(target=close_safely, daemon=True).start()
        def worker():
            provider = None
            try:
                guard()
                provider = self._provider(route)
                if abandoned.is_set() or token.cancelled:
                    return
                checkpoint()
                value = call(provider, timeout)
                if not abandoned.is_set():
                    results.put((True, value))
            except Exception as exc:
                if not abandoned.is_set():
                    results.put((False, exc))
            finally:
                if abandoned.is_set() and provider is not None:
                    close = getattr(provider, "close", None)
                    if close:
                        try:
                            close()
                        except Exception:
                            pass
        thread = threading.Thread(target=worker, daemon=True, name="pyx-llm-attempt")
        thread.start()
        stop = time.monotonic() + timeout
        while True:
            try:
                guard()
                remaining = stop - time.monotonic()
                if remaining <= 0:
                    raise LLMExecutionError("attempt_deadline_exceeded")
                ok, value = results.get(timeout=min(0.02, remaining))
            except queue.Empty:
                continue
            except BaseException:
                abandon()
                raise
            try:
                guard()
            except BaseException:
                abandon()
                raise
            if time.monotonic() >= stop:
                abandon()
                raise LLMExecutionError("late_result_discarded")
            if ok:
                return value
            raise value

    def _execute(self, operation, payload, call, *, use_cache, preview, authorization, token,
                 dimension=None, task=None, preprocessing=None, normalization=None,
                 consistency_check=None, generation_preflight=None):
        token = token or CancellationToken()
        start = time.monotonic()
        deadline = start + self.cfg.deadline_s
        def guard():
            routes = self._guard(operation, payload, preview, authorization, token)
            if time.monotonic() >= deadline:
                raise LLMExecutionError("total_deadline_exceeded")
            return routes
        def consistent():
            # Optional caller-owned invariant. Never run this potentially costly
            # check in transport, retry-backoff or SQLite-lock polling loops.
            if consistency_check is not None:
                try:
                    consistency_check()
                except Exception:
                    raise LLMExecutionError("execution_consistency_failed") from None
        def checkpoint():
            guard()
            consistent()
            guard()
        def publication_budget():
            # DiskCache calls this before publication and inside its transaction
            # immediately before commit. Exceptions roll back the completed bit.
            # This is the terminal consistency checkpoint; no post-publication
            # cancellation check revokes L1's successful terminal decision.
            consistent()
            return deadline - time.monotonic()
        routes = guard()
        if not self._lock.acquire(blocking=False):
            raise LLMExecutionError("client_busy")
        attempted, attempt_times, endpoints = [], [], []
        lookup_s = 0.0
        actual = None
        cache_store = None
        try:
            checkpoint()
            generation_evidence = None
            if generation_preflight is not None:
                generation_evidence = generation_preflight()
                checkpoint()
            if self.cfg.profile:
                use_cache = bool(use_cache and self.cfg.profile.persistent_payloads)
            if use_cache:
                if operation is c.Operation.GENERATION:
                    cache_store = self.cache
                else:
                    if self._embed_cache is None:
                        self._embed_cache = self._new_cache(operation)
                    cache_store = self._embed_cache
            settings_values = execution_settings(self.cfg)
            if generation_evidence is not None:
                # Bind offline evidence even for legacy direct calls. Normalized
                # effective effort, not its spelling, belongs to the identity.
                settings_values["reasoning_effort"] = payload["parameters"].get("reasoning_effort")
                settings_values["capability_evidence"] = generation_evidence
            elif preview is not None and preview.budget_assessment is not None:
                settings_values["stage_budget"] = preview.budget_assessment.identity
            settings = digest(settings_values)
            identities = [c.SemanticCacheIdentity(
                operation, route, digest(payload), settings,
                "" if preview is None else c.contract_hash(preview.request.persona),
                () if preview is None else preview.prompt_hashes,
                "legacy" if preview is None else preview.config_hash,
                "" if preview is None else preview.context_hash,
                "" if preview is None else c.contract_hash(preview.request),
                None if preview is None else preview.context.retrieval_manifest_hash,
                task, preprocessing, dimension, normalization) for route in routes]
            key = digest([c.contract_hash(i) for i in identities])
            lookup_start = time.monotonic()
            hit = None if cache_store is None else cache_store.get(key)
            lookup_s = time.monotonic() - lookup_start
            checkpoint()
            if time.monotonic() >= deadline:
                raise LLMExecutionError("total_deadline_exceeded")
            if hit is not None:
                try:
                    actual_hash = hit.meta["actual_route"]
                    actual = next(r for r in routes if c.contract_hash(r) == actual_hash)
                    if hit.provider != actual.provider.adapter or hit.meta["semantic_key"] != key:
                        raise ValueError("cache identity mismatch")
                    reject_secrets(hit.meta)
                    reject_secrets(hit.model)
                    if set(hit.meta) - {"input_tokens", "output_tokens", "reasoning_tokens", "cost", "currency", "pricing_source_and_date",
                        "endpoint_attempts", "actual_endpoint", "response_condition", "cached", "wall_seconds", "attempt_seconds",
                        "attempt_count", "attempt_timings", "lookup_seconds", "actual_route", "attempted_routes",
                        "semantic_key", "created_at", "pre_store_seconds"}:
                        raise ValueError("unknown cache metadata")
                    if operation is c.Operation.EMBEDDING:
                        validate_vectors(json.loads(hit.text), len(payload["texts"]), dimension)
                    origin = hit.meta["created_at"]
                    if not isinstance(origin, (float, int)):
                        raise ValueError("invalid origin")
                    meta = {"cached": True, "cache_origin": origin, "origin_meta": hit.meta,
                            "lookup_seconds": lookup_s, "wall_seconds": time.monotonic() - start,
                            "attempt_seconds": 0.0, "attempt_count": 0,
                            "input_tokens": None, "output_tokens": None, "cost": None,
                            "currency": None, "pricing_source_and_date": None}
                    checkpoint()
                    if operation is c.Operation.GENERATION and not hit.text.strip():
                        # A validly identified historical hit is not a cache miss.
                        # Terminal failure: no deletion, retry or provider fallback.
                        raise LLMExecutionError("empty_cached_generation_response",
                            c.RouteProvenance((), actual, str(origin)))
                    return hit.text, hit.model, meta, c.RouteProvenance((), actual, str(origin))
                except (ValueError, TypeError, KeyError, StopIteration):
                    cache_store.diagnostics.append("cache_identity_or_payload_corrupt")
                    if operation is c.Operation.GENERATION and isinstance(hit.text, str) and not hit.text.strip():
                        checkpoint()
                        raise LLMExecutionError("empty_cached_generation_response") from None
            last_error = None
            for route_index, route in enumerate(routes):
                support = route.capabilities.generation if operation is c.Operation.GENERATION else route.capabilities.embeddings
                if support is not c.Support.SUPPORTED:
                    raise LLMExecutionError("unsupported_or_unknown_capability")
                if route.provider.adapter == "groq" and operation is c.Operation.EMBEDDING:
                    raise LLMExecutionError("unsupported_capability")
                for attempt in range(self.cfg.max_retries + 1):
                    checkpoint()
                    if len(attempted) >= self.cfg.max_retries + 1:
                        raise LLMExecutionError(_error_code(last_error), c.RouteProvenance(tuple(attempted))) from last_error
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise LLMExecutionError("total_deadline_exceeded")
                    attempted.append(route)
                    t0 = time.monotonic()
                    try:
                        result = self._bounded(route, lambda provider, timeout: call(provider, route, timeout),
                                               min(self.cfg.timeout_s, remaining), token, guard, checkpoint)
                        attempt_times.append(time.monotonic() - t0)
                        checkpoint()
                        if time.monotonic() >= deadline:
                            raise LLMExecutionError("late_result_discarded")
                        text, model, provider_meta = result
                        actual = route
                        endpoints.extend(endpoint_history(provider_meta.get("endpoint_attempts")))
                        # All metadata is allowlisted; raw vendor bodies/messages are excluded.
                        allowed = {"input_tokens", "output_tokens", "reasoning_tokens", "cost", "currency", "pricing_source_and_date",
                                   "endpoint_attempts", "actual_endpoint", "response_condition"}
                        meta = {k: v for k, v in provider_meta.items() if k in allowed}
                        meta["endpoint_attempts"] = list(endpoints)
                        reject_secrets(meta)
                        reject_secrets(model)
                        for name in ("input_tokens", "output_tokens"):
                            value = meta.get(name)
                            if value is not None and (type(value) is not int or value < 0):
                                raise ValueError("invalid usage metadata")
                        reasoning = meta.get("reasoning_tokens")
                        if reasoning is not None and (type(reasoning) is not int or reasoning < 0
                                or type(meta.get("output_tokens")) is not int or reasoning > meta["output_tokens"]):
                            raise ValueError("invalid reasoning usage subset")
                        # None unless an adapter supplies complete price evidence.
                        cost = meta.get("cost")
                        if not (type(cost) is float and math.isfinite(cost) and cost >= 0
                                and isinstance(meta.get("currency"), str)
                                and isinstance(meta.get("pricing_source_and_date"), str)):
                            meta.update(cost=None, currency=None, pricing_source_and_date=None)
                        for name in ("input_tokens", "output_tokens", "cost", "currency", "pricing_source_and_date"):
                            meta.setdefault(name, None)
                        meta.update(cached=False, wall_seconds=time.monotonic() - start,
                                    attempt_seconds=sum(attempt_times), attempt_count=len(attempted),
                                    attempt_timings=attempt_times, lookup_seconds=lookup_s,
                                    actual_route=c.contract_hash(route),
                                    attempted_routes=[c.contract_hash(r) for r in attempted],
                                    semantic_key=key, created_at=time.time())
                        if cache_store is not None:
                            checkpoint()
                            # A saved record cannot know its own full persistence
                            # latency. Label that snapshot instead of claiming a terminal wall time.
                            stored_meta = dict(meta)
                            stored_meta["pre_store_seconds"] = stored_meta.pop("wall_seconds")
                            record = CacheRecord(route.provider.adapter, model, text, stored_meta)
                            stored = False
                            try:
                                stored = cache_store.set(key, record,
                                                before_commit=guard, remaining_s=lambda: deadline - time.monotonic(),
                                                defer_completion=True)
                            finally:
                                try:
                                    checkpoint()
                                except LLMExecutionError:
                                    if stored:
                                        cache_store.discard_write(stored, remaining_s=lambda: deadline - time.monotonic())
                                    raise
                            # Cancellation/deadline success is decided above.
                            # Caller consistency must also hold at publication.
                            if stored:
                                try:
                                    published = cache_store.complete_write(stored, remaining_s=publication_budget)
                                    if not published:
                                        consistent()  # skipped persistence still needs terminal consistency
                                except LLMExecutionError:
                                    cache_store.discard_write(stored, remaining_s=lambda: deadline - time.monotonic())
                                    raise
                        else:
                            checkpoint()  # disabled persistence still has a terminal check
                        meta["wall_seconds"] = time.monotonic() - start
                        return text, model, meta, c.RouteProvenance(tuple(attempted), route)
                    except IncompleteGeneration as exc:
                        attempt_times.append(time.monotonic() - t0)
                        endpoints.extend(endpoint_history(getattr(exc, "endpoint_attempts", ())))
                        terminal = LLMExecutionError("incomplete_generation_response", c.RouteProvenance(tuple(attempted), route))
                        terminal.incomplete = exc.diagnostic
                        raise terminal from exc
                    except LLMExecutionError:
                        # An in-flight timeout/cancel never starts a duplicate attempt.
                        if len(attempt_times) < len(attempted):
                            attempt_times.append(time.monotonic() - t0)
                        raise
                    except Exception as exc:
                        if len(attempt_times) < len(attempted):
                            attempt_times.append(time.monotonic() - t0)
                        endpoints.extend(endpoint_history(getattr(exc, "endpoint_attempts", ())))
                        last_error = exc
                        if not _is_retryable_error(exc):
                            raise LLMExecutionError(_error_code(exc), c.RouteProvenance(tuple(attempted))) from exc
                        if route_index < len(routes) - 1:
                            break
                        if attempt == self.cfg.max_retries:
                            break
                        wait = max(self.cfg.backoff_base_s * 2 ** attempt, _retry_after(exc) or 0)
                        if wait >= deadline - time.monotonic():
                            raise LLMExecutionError("retry_budget_exhausted", c.RouteProvenance(tuple(attempted))) from exc
                        until = time.monotonic() + wait
                        while time.monotonic() < until:
                            guard()
                            token._event.wait(min(0.02, until - time.monotonic()))
                # Only explicitly previewed/configured routes may be attempted here.
            raise LLMExecutionError(_error_code(last_error), c.RouteProvenance(tuple(attempted))) from last_error
        except LLMExecutionError as exc:
            if attempted and not exc.provenance.attempted:
                exc.provenance = c.RouteProvenance(tuple(attempted), actual)
            exc.meta = {"endpoint_attempts": list(endpoints), "wall_seconds": time.monotonic() - start,
                        "attempt_seconds": sum(attempt_times, 0.0), "attempt_count": len(attempted),
                        "lookup_seconds": lookup_s, "terminal_code": exc.code}
            if isinstance(exc.__cause__, GenerationParameterError):
                exc.meta["parameter_diagnostic"] = exc.__cause__.code
                exc.meta["capability_identity"] = exc.__cause__.capability_identity
            if cache_store is not None:
                exc.meta["cache_diagnostics"] = list(cache_store.diagnostics)
            raise
        finally:
            self._lock.release()

    @staticmethod
    def _validate_user_prompt(user):
        if not isinstance(user, str):
            raise TypeError("user prompt must be a str")
        if not user.strip():
            raise ValueError("user prompt must be nonempty")

    @staticmethod
    def _validate_texts(texts):
        if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence) or not texts:
            raise TypeError("embedding input must be a nonempty sequence of strings")
        if any(not isinstance(t, str) or not t.strip() or "\x00" in t for t in texts):
            raise ValueError("embedding entries must be nonempty NUL-free strings")
        return list(texts)  # identity preprocessing; preserve whitespace and cardinality

    def ask(self, user, *, system=None, model=None, cache=None, max_output_tokens=None,
            temperature=None, top_p=None, stop_sequences=None, preview=None, authorization=None,
            cancellation=None, consistency_check: Callable[[], None] | None = None,
            reasoning_effort=None, message_plan=None, on_dispatch=None):
        """Generate with an optional caller invariant, checked at L1 transitions.

        The callback must be read-only and raise on inconsistency. L1 sanitizes
        its failure and stops attempts/cache acceptance/publication. It receives
        no provider data and is not a high-frequency cancellation callback.
        on_dispatch is a separate metadata-only observer of adapter invocation,
        not confirmation of network delivery or an accepted result.
        """
        self._validate_user_prompt(user)
        if preview is not None and preview.action is not c.Action.SEND:
            raise LLMExecutionError("authorization_operation_mismatch")
        primary = self._primary(c.Operation.GENERATION)
        model_ = model or primary.model.requested
        if self.cfg.profile and model_ != primary.model.requested:
            raise LLMExecutionError("model_override_requires_new_profile")
        params = dict(max_output_tokens=self.cfg.max_output_tokens if max_output_tokens is None else max_output_tokens,
                      temperature=self.cfg.temperature if temperature is None else temperature,
                      top_p=self.cfg.top_p if top_p is None else top_p,
                      stop_sequences=self.cfg.stop_sequences if stop_sequences is None else stop_sequences)
        validate_parameters(**params, timeout_s=self.cfg.timeout_s)
        routes = ((primary, *(r for r in self.cfg.profile.fallback_routes
                              if r.operation is c.Operation.GENERATION)) if self.cfg.profile else
                  (replace(primary, model=c.ModelIdentity(model_)),))
        effort = normalize_effort(self.cfg.reasoning_effort
                                  if preview is None and reasoning_effort is None else reasoning_effort)
        if effort is not None:
            params["reasoning_effort"] = effort
        system_ = self.cfg.system if system is None else system
        if not isinstance(system_, str):
            raise TypeError("system must be a string")
        caching = self.cfg.use_cache if cache is None else cache
        caching = bool(caching and (self.cfg.profile is None or self.cfg.profile.persistent_payloads))
        payload = {"system": system_, "user": user, "model": model_, "parameters": params, "cache": caching}
        output_format = c.TEXT_OUTPUT_FORMAT if preview is None else preview.output_format
        if output_format.mode is not c.OutputMode.TEXT:
            if message_plan is None or preview.request.intent is c.Intent.QUESTION:
                raise LLMExecutionError("structured_output_requires_workflow_contract")
            payload["output_format"] = asdict(output_format)
        message_rules = ()
        if message_plan is not None:
            from . import messages
            if (type(message_plan) is not messages.MessagePlan or preview is None
                    or message_plan.system != system_ or message_plan.legacy_user != user
                    or preview.message_plan_hash != message_plan.identity
                    or not preview.message_projections):
                raise LLMExecutionError("stale_message_plan")
            payload["transport"] = messages.transport_binding(message_plan, preview.message_projections)
        def generation_preflight():
            nonlocal message_rules
            # Lazy import avoids a preparation/execution import cycle.
            from .context import BudgetError, assess_budget, serialized_assessment
            try:
                _, assessments = assess_generation_parameters(routes, self.cfg,
                    reasoning_effort=effort, temperature=params["temperature"],
                    top_p=params["top_p"], stop_sequences=params["stop_sequences"])
            except GenerationParameterError as exc:
                # Only expected compatibility rejections cross this boundary.
                # Programming errors and malformed caller arguments retain type.
                raise LLMExecutionError("invalid_request_or_response") from exc
            if preview is not None and preview.effective_capabilities and preview.effective_capabilities != assessments:
                raise LLMExecutionError("stale_capability_evidence")
            prepared_budget = None if preview is None else preview.budget_assessment
            try:
                route_sizes = route_limits = None
                if message_plan is not None:
                    from .providers.base import installed_transport_versions
                    protocols = messages.factory_protocols(assessments, self._route_factory)
                    if self._generation is not None:
                        protocols = {} if protocols is None else dict(protocols)
                        protocols[c.contract_hash(primary)] = (
                            messages.PROTOCOL if getattr(self._generation, "message_transport_version", None)
                            == messages.PROTOCOL else None)
                    supports = messages.resolve_transports(assessments,
                        sdk_versions=dict(installed_transport_versions()), review_date=date.today().isoformat(),
                        adapter_protocols=protocols)
                    message_rules = messages.prepare_rules(supports, parameters=params,
                        ceiling=params["max_output_tokens"] if prepared_budget is None else prepared_budget.output_ceiling,
                        output_format=output_format)
                    projections = messages.project_plan(message_plan, message_rules,
                        effective_output=params["max_output_tokens"])
                    if projections != preview.message_projections:
                        raise LLMExecutionError("stale_message_transport")
                    from .context import input_limit, serialized_limit
                    resource_policy = c.BudgetPolicy() if prepared_budget is None else prepared_budget.policy
                    if any(item.wire_bytes > serialized_limit(resource_policy) for item in projections):
                        raise LLMExecutionError("canonical_serialized_request_limit")
                    if any(item.input_characters > input_limit(resource_policy) for item in projections):
                        raise LLMExecutionError("complete_prompt_exceeds_input_budget")
                    route_sizes = tuple(item.input_utf8_bytes for item in projections)
                    route_limits = tuple(item.documented_output_limit for item in projections)
                assessed = assess_budget(system_, user, assessments,
                    policy=c.BudgetPolicy() if prepared_budget is None else prepared_budget.policy,
                    ceiling=params["max_output_tokens"] if prepared_budget is None else prepared_budget.output_ceiling,
                    intent=c.Intent.QUESTION if preview is None else preview.request.intent,
                    fixed_output=params["max_output_tokens"], route_input_bytes=route_sizes,
                    route_output_limits=route_limits)
                assessed = serialized_assessment(assessed, serialized_payload(c.Operation.GENERATION, payload))
            except BudgetError as exc:
                raise LLMExecutionError(exc.code) from exc
            except ValueError as exc:
                # Only the shared, bounded transport diagnostic crosses this boundary.
                if message_plan is not None and isinstance(exc, messages.MessagePlanError):
                    raise LLMExecutionError(str(exc)) from exc
                raise
            if prepared_budget is not None:
                assessed = replace(assessed, selected_count=prepared_budget.selected_count,
                    selected_characters=prepared_budget.selected_characters,
                    selected_handles=prepared_budget.selected_handles, omissions=prepared_budget.omissions,
                    dialogue_count=prepared_budget.dialogue_count,
                    dialogue_characters=prepared_budget.dialogue_characters,
                    dialogue_handles=prepared_budget.dialogue_handles)
                if assessed != prepared_budget:
                    raise LLMExecutionError("stale_budget_assessment")
            result = {"capabilities": tuple(item.identity for item in assessments), "budget": assessed.identity}
            if message_plan is not None:
                result["transport"] = payload["transport"]
            return result
        def call(provider, route, timeout):
            for name in params:
                if params[name] is not None and f"{name}:unsupported" in route.capabilities.parameter_constraints:
                    raise ValueError("unsupported model parameter")
            extra = {}
            if message_plan is not None:
                guarded = [(projection, rule) for projection, rule in zip(
                    preview.message_projections, message_rules, strict=True)
                    if projection.route_hash == c.contract_hash(route)
                    and (projection.mode == "native_messages" or output_format.native)]
                if guarded:
                    if len(guarded) != 1 or getattr(provider, "message_transport_version", None) != messages.PROTOCOL:
                        raise LLMExecutionError("native_adapter_contract_mismatch")
                    projection, rule = guarded[0]
                    extra["message_transport"] = messages.MessageTransport(message_plan, projection, rule)
            generate = provider.generate
            # Invocation is now committed: no cancellation/freshness gate between
            # the notification and the adapter call. This does not prove wire egress.
            if on_dispatch is not None:
                on_dispatch(route)
            response = generate(model=route.model.requested if self.cfg.profile else model_,
                system=system_, user=user, **params, timeout_s=timeout, **extra)
            if not isinstance(response.text, str) or not isinstance(response.model, str):
                raise ValueError("invalid generation response")
            if not response.text.strip():
                raise LLMExecutionError("empty_generation_response")
            return response.text, response.model, response.meta or {}
        text, resolved, meta, provenance = self._execute(c.Operation.GENERATION, payload, call,
            use_cache=caching, preview=preview,
            authorization=authorization, token=cancellation, consistency_check=consistency_check,
            generation_preflight=generation_preflight)
        usage = c.Usage(**{key: meta.get(key) for key in
            ("wall_seconds", "attempt_seconds", "lookup_seconds", "input_tokens", "output_tokens", "cost", "currency", "pricing_source_and_date", "reasoning_tokens")})
        return AskResult(text, provenance.actual.provider.adapter, resolved, meta["cached"], meta, provenance, usage)

    def embed(self, texts, *, model=None, cache=None, task_type=None, prefix="", dimension=None,
              normalization="none", preview=None, authorization=None, cancellation=None,
              consistency_check=None):
        originals = self._validate_texts(texts)
        if not isinstance(prefix, str) or normalization != "none" or (dimension is not None and (type(dimension) is not int or dimension <= 0)):
            raise ValueError("unsupported embedding preprocessing/dimension")
        primary = self._primary(c.Operation.EMBEDDING)
        model_ = model or primary.model.requested
        if not model_:
            raise ValueError("explicit embedding model required")
        if self.cfg.profile and model_ != primary.model.requested:
            raise LLMExecutionError("model_override_requires_new_profile")
        transformed = [prefix + text for text in originals]
        caching = self.cfg.use_embed_cache if cache is None else cache
        caching = bool(caching and (self.cfg.profile is None or self.cfg.profile.persistent_payloads))
        payload = {"texts": transformed, "model": model_, "task_type": task_type, "prefix": prefix,
                   "dimension": dimension, "normalization": normalization, "preprocessing": "identity-v1", "cache": caching}
        def call(provider, route, timeout):
            kwargs = dict(model=route.model.requested if self.cfg.profile else model_, texts=transformed, timeout_s=timeout)
            if task_type is not None:
                kwargs["task_type"] = task_type
            vectors = validate_vectors(provider.embed(**kwargs), len(originals), dimension)
            return json.dumps(vectors, allow_nan=False), kwargs["model"], {}
        text, resolved, meta, provenance = self._execute(c.Operation.EMBEDDING, payload, call,
            use_cache=caching, preview=preview,
            authorization=authorization, token=cancellation, dimension=dimension,
            task=task_type or "default", preprocessing="identity-v1:" + digest(prefix), normalization=normalization,
            consistency_check=consistency_check)
        self.last_embed_meta = {**meta, "provenance": provenance, "model": resolved, "task_type": task_type}
        return validate_vectors(json.loads(text), len(originals), dimension)

    def clear_cache(self):
        self.cache.clear()

    def clear_embed_cache(self):
        if self._embed_cache is None:
            self._embed_cache = self._new_cache(c.Operation.EMBEDDING)
        self._embed_cache.clear()

    def close(self):
        self._closed = True
        for provider in {id(p): p for p in self._route_providers.values()}.values():
            close = getattr(provider, "close", None)
            if close:
                close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
