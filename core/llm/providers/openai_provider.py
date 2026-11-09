from __future__ import annotations

import os
from contextvars import ContextVar
from datetime import date
from threading import Lock
from typing import Sequence
from weakref import WeakKeyDictionary
from .base import LLMResponse, ProviderDiagnostic, capabilities, indexed_vectors, usage_metadata, validate_parameters
from .base import IncompleteGeneration, assess_generation_parameters, model_list
from .. import contracts as c

_MESSAGE_REQUEST = ContextVar("openai_message_request", default=None)
_HTTP_LOCKS = WeakKeyDictionary()
_HTTP_LOCKS_GUARD = Lock()


def _message_http_lock(client):
    with _HTTP_LOCKS_GUARD:
        return _HTTP_LOCKS.setdefault(client, Lock())


class OpenAIProvider:
    name = "openai"
    capabilities = capabilities(name)
    message_transport_version = "c2-a2-messages-v1"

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

    def list_models(self, *, timeout_s, runtime=None):
        page = self._client.models.list(timeout=timeout_s)
        return model_list([item.id for item in page.data])

    def generate(self, *, model: str, system: str, user: str, max_output_tokens: int,
                 temperature: float | None, top_p: float | None,
                 stop_sequences: Sequence[str] | None, timeout_s: float,
                 reasoning_effort: str | None = None, message_transport=None) -> LLMResponse:
        validate_parameters(max_output_tokens=max_output_tokens, temperature=temperature,
                            top_p=top_p, stop_sequences=stop_sequences, timeout_s=timeout_s)
        if stop_sequences is not None:
            raise ValueError("Responses API does not support stop_sequences")
        route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("openai", "l1-1", "responses"),
            c.RuntimeIdentity("openai", None, "https://api.openai.com/v1", c.Locality.UNKNOWN),
            c.ModelIdentity(model), self.capabilities)
        reasoning_effort, _ = assess_generation_parameters((route,), None,
            reasoning_effort=reasoning_effort, temperature=temperature, top_p=top_p,
            stop_sequences=stop_sequences)
        if reasoning_effort is not None and str(getattr(self._client, "base_url",
                "https://api.openai.com/v1")).rstrip("/") != "https://api.openai.com/v1":
            raise ValueError("reasoning_effort_endpoint_not_verified")
        kwargs = dict(model=model, input=[{"role": "system", "content": system},
                                         {"role": "user", "content": user}],
                      max_output_tokens=max_output_tokens, store=False)
        if reasoning_effort is not None:
            kwargs["reasoning"] = {"effort": reasoning_effort}
        if temperature is not None:
            kwargs["temperature"] = temperature
        if top_p is not None:
            kwargs["top_p"] = top_p
        structured = False
        if message_transport is None:
            response = self._client.responses.create(**kwargs, timeout=timeout_s)
        else:
            from ..messages import MessageTransport, native_messages, provider_format_options
            if (not isinstance(message_transport, MessageTransport)
                    or message_transport.plan.system != system
                    or message_transport.plan.legacy_user != user
                    or message_transport.rule.support.route.model.requested != model):
                raise ValueError("native_message_binding_mismatch")
            output_format = message_transport.rule.output_format
            structured = output_format.native
            if message_transport.projection.mode == "native_messages":
                kwargs["input"] = native_messages(message_transport.plan)
            elif not structured:
                raise ValueError("native_message_binding_mismatch")
            kwargs.update(provider_format_options(self.name, output_format))
            response = self._native_create(kwargs, timeout_s, message_transport)
        status = getattr(response, "status", None if structured else "completed")
        if structured and (status not in ("completed", "incomplete")
                           or getattr(response, "error", None) is not None
                           or (status == "completed"
                               and getattr(response, "incomplete_details", None) is not None)):
            raise ProviderDiagnostic("provider_invalid_response")
        usage = usage_metadata(getattr(response, "usage", None))
        details = getattr(getattr(response, "usage", None), "output_tokens_details", None)
        reasoning = getattr(details, "reasoning_tokens", None)
        if (type(reasoning) is int and reasoning >= 0 and type(usage["output_tokens"]) is int
                and reasoning <= usage["output_tokens"]):
            usage["reasoning_tokens"] = reasoning
        if status != "completed":
            reason = getattr(getattr(response, "incomplete_details", None), "reason", None)
            if structured and not isinstance(reason, str):
                reason = None
            raise IncompleteGeneration(reason=reason,
                usage=c.Usage(input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"],
                              reasoning_tokens=usage.get("reasoning_tokens")),
                visible_text="" if structured else getattr(response, "output_text", ""))
        if structured:
            try:
                output = response.output
                if not isinstance(output, list) or any(
                        item.type == "message" and item.status != "completed" for item in output):
                    raise ProviderDiagnostic("provider_invalid_response")
                if any(part.type == "refusal" for item in output if item.type == "message" for part in item.content):
                    raise ProviderDiagnostic("provider_refusal")
                text = response.output_text
            except (AttributeError, TypeError):
                raise ProviderDiagnostic("provider_invalid_response") from None
        else:
            text = response.output_text
        if not isinstance(text, str):
            raise ValueError("provider returned malformed generation")
        return LLMResponse(text, getattr(response, "model", None) or model, usage)

    def _native_create(self, kwargs, timeout_s, transport):
        """Check the installed SDK's final request before its transport runs."""
        import httpx
        import openai

        from ..messages import resolve_transports, structured_format_evidence, validate_format_schema

        client = self._client
        http = getattr(client, "_client", None)
        if (openai.__version__ != "2.44.0" or httpx.__version__ != "0.28.1"
                or not isinstance(client, openai.OpenAI) or not isinstance(http, httpx.Client)
                or str(client.base_url).rstrip("/") != "https://api.openai.com/v1"
                or client.max_retries != 0 or http.follow_redirects or http.trust_env):
            raise ValueError("native_sdk_transport_unverified")
        support = transport.rule.support
        current = resolve_transports((c.EffectiveCapabilities(support.route, support.declared_endpoint,
            support.api_flavor),), sdk_versions={"openai": openai.__version__, "httpx": httpx.__version__},
            review_date=date.today().isoformat())[0]
        rule = transport.rule
        validate_format_schema(rule.output_format)
        if (current != support
                or (transport.projection.mode == "native_messages" and current.support is not c.Support.SUPPORTED)
                or structured_format_evidence(current, rule.output_format) != rule.format_evidence):
            raise ValueError("native_route_evidence_changed")
        expected = transport.body()
        marker, count, rejected = object(), 0, False

        def guard(request):
            nonlocal count, rejected
            if _MESSAGE_REQUEST.get() is not marker:
                return
            count += 1
            if (count != 1 or request.method != "POST"
                    or str(request.url) != transport.projection.endpoint
                    or request.content != expected
                    or request.headers.get("content-type") != "application/json"
                    or request.headers.get("content-length") != str(len(expected))
                    or request.headers.get("host") != "api.openai.com"
                    or request.headers.get("transfer-encoding") is not None
                    or request.headers.get("content-encoding") is not None):
                rejected = True
                raise ValueError("native_wire_projection_mismatch")

        hooks = http.event_hooks["request"]
        lock = _message_http_lock(http)
        if not lock.acquire(blocking=False):
            raise ValueError("native_sdk_transport_busy")
        token = None
        try:
            if hooks:
                raise ValueError("native_http_hooks_unverified")
            hooks.append(guard)
            token = _MESSAGE_REQUEST.set(marker)
            response = client.responses.create(**kwargs, timeout=timeout_s)
            if count != 1:
                raise ValueError("native_wire_projection_not_observed")
            return response
        except Exception:
            # The SDK wraps hook failures as connection errors; preserve the
            # bounded, nonretryable pre-I/O disposition at our boundary.
            if rejected:
                raise ValueError("native_wire_projection_mismatch") from None
            raise
        finally:
            if token is not None:
                _MESSAGE_REQUEST.reset(token)
                hooks.remove(guard)
            lock.release()

    def embed(self, *, model: str, texts: Sequence[str], timeout_s: float,
              task_type=None) -> list[list[float]]:
        if task_type is not None:
            raise ValueError("OpenAI embeddings do not accept task_type; use explicit text prefix")
        response = self._client.embeddings.create(model=model, input=list(texts),
                                                  encoding_format="float", timeout=timeout_s)
        if getattr(response, "model", model) != model:
            raise ValueError("embedding model identity mismatch")
        return indexed_vectors(response.data, len(texts))
