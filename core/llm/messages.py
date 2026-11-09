"""Pure, immutable text transport planning; no SDK, state or network access."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from . import contracts as c
from .prompts import SuppliedContext, context_value

PROTOCOL = "c2-a2-messages-v1"
MODEL = "gpt-4.1-2025-04-14"
REVIEW_UNTIL = "2026-11-17"
EVIDENCE_ID = "c2-a2-openai-responses-gpt41-20250414-sdk2440-v1"
_OFFICIAL = {"openai": "https://api.openai.com/v1", "groq": "https://api.groq.com/openai/v1",
             "gemini": "https://generativelanguage.googleapis.com"}
_PACKAGES = {"openai": "openai", "groq": "groq", "gemini": "google-genai", "local": "httpx"}
_VERSIONS = {"openai": "2.44.0", "groq": "1.5.0", "gemini": "2.10.0", "local": "0.28.1"}
OLLAMA_PHI4_DIGEST = "ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba"


class MessagePlanError(ValueError):
    """Bounded diagnostic, never source content or provider exception text."""


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _sha(value):
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True, slots=True)
class MessageSegment:
    item: SuppliedContext
    role: str
    position: object | None = None

    def __post_init__(self):
        from .context import ConversationPosition
        if (type(self.item) is not SuppliedContext
                or any(type(getattr(self.item, name)) is not str for name in ("handle", "text", "locator", "role"))
                or type(self.item.truncated) is not bool
                or (self.position is not None and type(self.position) is not ConversationPosition)):
            raise MessagePlanError("invalid_message_segment")
        expected_role = (self.position.role if self.position is not None
                         and self.position.native_eligible else "user")
        if self.role not in {"user", "assistant"} or self.role != expected_role:
            raise MessagePlanError("invalid_message_role")


@dataclass(frozen=True, slots=True)
class MessagePlan:
    system: str
    legacy_user: str
    segments: tuple[MessageSegment, ...]
    task_json: str
    question: str | None
    conversation_id: str | None
    project_id: str | None
    native_eligible: bool
    identity: str = field(init=False)

    def __post_init__(self):
        if (any(type(getattr(self, name)) is not str for name in ("system", "legacy_user", "task_json"))
                or (self.question is not None and type(self.question) is not str)
                or any(value is not None and type(value) is not str
                       for value in (self.conversation_id, self.project_id))
                or type(self.segments) is not tuple
                or any(type(item) is not MessageSegment for item in self.segments)
                or type(self.native_eligible) is not bool
                or (self.native_eligible and self.question is None)):
            raise MessagePlanError("invalid_message_plan")
        ordered, turns, ranges = [], {}, {}
        for segment in self.segments:
            item, position = segment.item, segment.position
            if position is not None:
                prefix = f"{self.conversation_id}:{position.turn_id}"
                if (self.conversation_id is None or item.handle != position.handle
                        or len(item.text) != position.end - position.start
                        or (item.role == "untrusted_history" and item.handle !=
                            f"history:{prefix}:{position.start}:{position.end}")
                        or (item.role != "untrusted_history" and (item.role != position.role
                            or position.start != 0 or item.handle != f"conversation:{prefix}"))):
                    raise MessagePlanError("conversation_source_binding_mismatch")
                ordered.append((position.ordinal, position.start, position.end))
                identity = (position.turn_id, position.role)
                if (turns.setdefault(position.ordinal, identity) != identity
                        or any(position.start < end and start < position.end
                               for start, end in ranges.get(position.ordinal, ()))):
                    raise MessagePlanError("message_order_or_identity_mismatch")
                ranges.setdefault(position.ordinal, []).append((position.start, position.end))
        if (ordered != sorted(ordered)
                or len({s.item.handle for s in self.segments}) != len(self.segments)
                or len({identity[0] for identity in turns.values()}) != len(turns)):
            raise MessagePlanError("message_order_or_identity_mismatch")
        if self.question is not None:
            try:
                task = json.loads(self.task_json)
                valid_task = type(task) is dict and _json(task) == self.task_json
            except (ValueError, TypeError):
                valid_task = False
            if not valid_task:
                raise MessagePlanError("invalid_message_task")
            reconstructed = ('{"context":[' + ",".join(_json(context_value(s.item)) for s in self.segments)
                + '],"task":' + self.task_json + ',"question":' + _json(self.question) + "}")
            if reconstructed != self.legacy_user:
                raise MessagePlanError("composition_typed_facts_mismatch")
        value = dict(version=PROTOCOL, system=self.system, legacy_user=self.legacy_user,
            segments=[dict(handle=s.item.handle, role=s.role,
                position=None if s.position is None else dict(handle=s.position.handle,
                    turn_id=s.position.turn_id, ordinal=s.position.ordinal, start=s.position.start,
                    end=s.position.end, role=s.position.role, native_eligible=s.position.native_eligible))
                for s in self.segments],
            conversation_id=self.conversation_id, project_id=self.project_id,
            native_eligible=self.native_eligible)
        object.__setattr__(self, "identity", _sha(_json(value).encode("utf-8")))


def build_plan(composition, *, conversation=None, project_id=None):
    """Use typed, validated facts only; apparent roles in source text are data."""
    positions = {} if conversation is None else {p.handle: p for p in conversation.positions}
    automatic = {} if conversation is None else {
        item.handle: item for pair in conversation.pairs for item in pair}
    eligible = composition.question is not None
    segments = []
    for item in composition.entries:
        position = positions.get(item.handle)
        role = "user"
        if item.handle in automatic:
            if item != automatic[item.handle]:
                raise MessagePlanError("conversation_source_binding_mismatch")
            eligible = eligible and position is not None and position.native_eligible
        if position is not None:
            role = position.role if position.native_eligible else "user"
        segments.append(MessageSegment(item, role, position))
    conversation_id = None if conversation is None else conversation.conversation_id
    return MessagePlan(composition.system, composition.user, tuple(segments), composition.task_json,
                       composition.question, conversation_id, project_id, eligible)


def native_messages(plan):
    if not plan.native_eligible:
        raise MessagePlanError("native_plan_not_verified")
    return [{"role": "system", "content": plan.system},
            *({"role": s.role, "content": _json(context_value(s.item))} for s in plan.segments),
            {"role": "user", "content": '{"task":' + plan.task_json
             + ',"question":' + _json(plan.question) + "}"}]


@dataclass(frozen=True, slots=True)
class TransportSupport:
    route: c.RouteIdentity
    declared_endpoint: str
    endpoint: str
    api_flavor: str
    support: c.Support
    reason: str
    sdk_version: str | None
    serializer_version: str
    wire_scope: str
    adapter_support: c.Support
    documented_support: c.Support
    route_support: c.Support
    evidence_id: str | None = None
    review_until: str | None = None
    output_limit: int | None = None


def factory_protocols(capabilities, factory):
    """Read explicit factory metadata without constructing a provider."""
    if factory is None:
        return None
    keys = {c.contract_hash(item.route) for item in capabilities}
    declared = getattr(factory, "message_transport_protocols", None)
    if declared is not None:
        declared = dict(declared)
        if (not set(declared) <= keys
                or any(value not in (None, PROTOCOL) for value in declared.values())):
            raise MessagePlanError("invalid_factory_message_protocols")
        return {key: declared.get(key) for key in keys}
    value = PROTOCOL if getattr(factory, "message_transport_version", None) == PROTOCOL else None
    return dict.fromkeys(keys, value)


def resolve_transports(capabilities, *, sdk_versions, review_date, adapter_protocols=None):
    """Resolve finite offline evidence from explicit facts, never SDK enums."""
    result = []
    for capability in capabilities:
        route = capability.route
        adapter = route.provider.adapter
        declared, endpoint, flavor = capability.endpoint, capability.endpoint, capability.api_flavor
        route_hash = c.contract_hash(route)
        injected_scalar = (adapter_protocols is not None and route_hash in adapter_protocols
                           and adapter_protocols[route_hash] is None)
        if (not injected_scalar and adapter in _OFFICIAL
                and route.runtime.endpoint.rstrip("/") != _OFFICIAL[adapter]):
            raise MessagePlanError("sdk_destination_origin_mismatch")
        sdk = sdk_versions.get(_PACKAGES.get(adapter, ""))
        known = adapter in _VERSIONS and sdk == _VERSIONS[adapter]
        if adapter in {"openai", "groq", "local"}:
            known = known and sdk_versions.get("httpx") == "0.28.1"
        if not injected_scalar and adapter in _VERSIONS and not known:
            raise MessagePlanError("message_serializer_unqualified")
        known = known and not injected_scalar
        scope = "http_body" if known else "adapter_input"
        serializer = (f"{adapter}-{sdk}-wire-v1" if known else "scalar-adapter-input-v1")
        reason = "native_route_not_verified" if known else "custom_scalar_adapter_input_only"
        if adapter == "openai" and known:
            endpoint = "https://api.openai.com/v1/responses"
        if adapter == "groq" and known:
            endpoint = "https://api.groq.com/openai/v1/openai/v1/chat/completions"
            reason = "legacy_groq_sdk_duplicated_path_unqualified"
        if adapter == "gemini" and known:
            model = route.model.requested
            if not re.fullmatch(r"(?:(?:models|tunedModels)/)?[A-Za-z0-9_.-]+", model) or ".." in model:
                raise MessagePlanError("invalid_model_destination")
            model_path = model if model.startswith(("models/", "tunedModels/")) else "models/" + model
            endpoint = "https://generativelanguage.googleapis.com/v1beta/" + model_path + ":generateContent"
        if (not injected_scalar and adapter in _OFFICIAL
                and urlsplit(endpoint).netloc != urlsplit(_OFFICIAL[adapter]).netloc):
            raise MessagePlanError("sdk_destination_origin_mismatch")
        protocol = PROTOCOL if adapter == "openai" else None
        if adapter_protocols is not None:
            protocol = adapter_protocols.get(route_hash, protocol)
        adapter_support = c.Support.SUPPORTED if protocol == PROTOCOL and adapter == "openai" else c.Support.UNKNOWN
        documented = (c.Support.SUPPORTED if adapter == "openai" and route.model.requested == MODEL
                      else c.Support.UNKNOWN)
        declared_generation = route.capabilities.generation
        checks = (
            (route.operation is c.Operation.GENERATION, "generation_operation_required"),
            (adapter_support is c.Support.SUPPORTED, reason),
            (route.provider.version == "l1-1", "native_adapter_contract_unverified"),
            (route.provider.api_flavor == "responses" and flavor == "responses", "native_api_unverified"),
            (endpoint == "https://api.openai.com/v1/responses", "native_endpoint_unverified"),
            (route.runtime.runtime == "openai" and route.runtime.version is None, "native_runtime_unverified"),
            (documented is c.Support.SUPPORTED, "native_model_unverified"),
            (route.model.resolved in (None, MODEL) and route.model.revision is None, "native_model_revision_unverified"),
            (known, "sdk_serializer_unverified"),
            ("2026-10-21" <= review_date <= REVIEW_UNTIL, "native_evidence_expired"),
            (declared_generation is c.Support.SUPPORTED, "stored_route_restricts_support"),
        )
        supported = all(ok for ok, _ in checks)
        route_support = (c.Support.SUPPORTED if supported else c.Support.UNSUPPORTED
                         if declared_generation is c.Support.UNSUPPORTED else c.Support.UNKNOWN)
        support = c.Support.SUPPORTED if supported else c.Support.UNKNOWN
        if adapter == "local" and flavor == "completions":
            support = c.Support.UNSUPPORTED
            route_support = c.Support.UNSUPPORTED
            reason = "completion_endpoint_has_no_native_roles"
        elif supported:
            reason = "documented_offline_text_only_not_provider_qualified"
        elif adapter == "openai":
            reason = next(message for ok, message in checks if not ok)
        result.append(TransportSupport(route, declared, endpoint, flavor, support, reason, sdk,
            serializer, scope, adapter_support, documented, route_support,
            EVIDENCE_ID if supported else None, REVIEW_UNTIL if supported else None,
            32768 if supported else None))
    return tuple(result)


@dataclass(frozen=True, slots=True)
class MessageRule:
    support: TransportSupport
    parameters_json: str
    ceiling: int
    empty_body_bytes: int
    system_body_bytes: int
    output_format: c.OutputFormat = c.OutputFormat()
    format_evidence: str | None = None

    def __post_init__(self):
        if (type(self.support) is not TransportSupport or type(self.parameters_json) is not str
                or type(self.output_format) is not c.OutputFormat
                or any(type(value) is not int or value < 0 for value in
                       (self.ceiling, self.empty_body_bytes, self.system_body_bytes)) or not self.ceiling):
            raise MessagePlanError("invalid_message_rule")

    @property
    def output_limit(self):
        return self.support.output_limit


def validate_format_schema(output_format):
    """Admit the closed, flat structural subset shared by the reviewed APIs."""
    if output_format.schema_json is None:
        return
    schema = json.loads(output_format.schema_json)
    fields = schema.get("properties")
    required = schema.get("required")
    if (set(schema) != {"type", "properties", "required", "additionalProperties"}
            or schema["type"] != "object" or schema["additionalProperties"] is not False
            or not isinstance(fields, dict) or not fields or not isinstance(required, list)
            or any(not isinstance(name, str) for name in required)
            or sorted(required) != sorted(fields)):
        raise MessagePlanError("structured_schema_not_supported")
    for field in fields.values():
        if field in ({"type": "string"}, {"type": "null"}):
            continue
        if (not isinstance(field, dict) or set(field) != {"type", "items", "maxItems"}
                or field["type"] != "array" or field["items"] != {"type": "string"}
                or type(field["maxItems"]) is not int or field["maxItems"] < 0):
            raise MessagePlanError("structured_schema_not_supported")


def structured_format_evidence(support, output_format):
    """Evidence is for the declared tuple and never probes a live runtime."""
    if not output_format.native:
        return None
    route = support.route
    adapter, runtime, model = route.provider, route.runtime, route.model
    if adapter.adapter not in {"openai", "local"}:
        raise MessagePlanError("structured_output_adapter_unsupported")
    if support.wire_scope != "http_body":
        raise MessagePlanError("structured_output_transport_unverified")
    if (route.operation is not c.Operation.GENERATION
            or route.capabilities.generation is not c.Support.SUPPORTED
            or "output_format:unsupported" in route.capabilities.parameter_constraints):
        raise MessagePlanError("structured_output_route_restricted")
    if (adapter.adapter == "openai" and adapter.version == "l1-1"
            and adapter.api_flavor == support.api_flavor == "responses"
            and support.endpoint == "https://api.openai.com/v1/responses"
            and runtime.runtime in {"openai", "openai-api"} and runtime.version is None
            and runtime.locality is c.Locality.REMOTE and support.sdk_version == "2.44.0"
            and model.requested == "gpt-6-luna" and model.resolved in {None, "gpt-6-luna"}
            and model.revision is None):
        return "ux3-2s-openai-responses-luna-sdk2440-v1"
    if (adapter.adapter == "local" and adapter.version == "ollama-smoke-1"
            and adapter.api_flavor == "chat/completions" and support.api_flavor == "chat"
            and support.endpoint == "http://127.0.0.1:11434/v1/chat/completions"
            and runtime.runtime == "ollama" and runtime.version in {None, "0.40.7"}
            and runtime.locality is c.Locality.LOCAL and runtime.no_cloud_forwarding
            and route.credential is None and support.sdk_version == "0.28.1"
            and model.requested in {"phi4", "phi4:latest"} and model.resolved in {None, "phi4", "phi4:latest"}
            and model.revision in {None, OLLAMA_PHI4_DIGEST}):
        return "ux3-2s-ollama0407-chat-phi4-httpx0281-v1"
    raise MessagePlanError("structured_output_route_unqualified")


def provider_format_options(adapter, output_format):
    if not output_format.native:
        return {}
    mode = output_format.mode.value
    schema = (None if output_format.schema_json is None else
        dict(name=output_format.schema_name, schema=json.loads(output_format.schema_json), strict=True))
    if adapter == "openai":
        return {"text": {"format": {"type": mode, **(schema or {})}}}
    if adapter == "local":
        return {"response_format": {"type": mode, **({} if schema is None else {"json_schema": schema})}}
    raise MessagePlanError("structured_output_adapter_unsupported")


def _payload(rule, system, user, output, messages=None):
    support = rule.support
    adapter, model = support.route.provider.adapter, support.route.model.requested
    parameters = json.loads(rule.parameters_json)
    parameters["max_output_tokens"] = output
    if support.wire_scope == "adapter_input":
        return dict(system=system, user=user, model=model, parameters=parameters)
    scalar_messages = ([{"role": "system", "content": system}] if system or adapter != "local" else [])
    scalar_messages += [{"role": "user", "content": user}]
    if adapter == "openai":
        payload = dict(input=scalar_messages if messages is None else messages,
                       max_output_tokens=output, model=model)
        if parameters.get("reasoning_effort") is not None:
            payload["reasoning"] = {"effort": parameters["reasoning_effort"]}
        payload["store"] = False
        if parameters.get("temperature") is not None:
            payload["temperature"] = parameters["temperature"]
        payload.update(provider_format_options(adapter, rule.output_format))
        if parameters.get("top_p") is not None:
            payload["top_p"] = parameters["top_p"]
        return payload
    elif adapter == "groq":
        payload = dict(messages=scalar_messages, model=model, max_tokens=output)
        if parameters.get("stop_sequences") is not None:
            payload["stop"] = parameters["stop_sequences"]
    elif adapter == "gemini":
        generation = {}
        for source, target in (("temperature", "temperature"), ("top_p", "topP")):
            if parameters.get(source) is not None:
                generation[target] = parameters[source]
        generation["maxOutputTokens"] = output
        if parameters.get("stop_sequences") is not None:
            generation["stopSequences"] = parameters["stop_sequences"]
        return dict(contents=[{"parts": [{"text": user}], "role": "user"}],
                    systemInstruction={"parts": [{"text": system}], "role": "user"},
                    generationConfig=generation)
    elif adapter == "local":
        payload = {"model": model}
        if support.api_flavor == "responses":
            payload.update(input=scalar_messages, max_output_tokens=output, store=False)
        elif support.api_flavor == "chat":
            payload.update(messages=scalar_messages, max_tokens=output, stream=False)
        elif support.api_flavor == "completions":
            payload.update(prompt=(system + "\n\n" if system else "") + user,
                           max_tokens=output, echo=False, stream=False)
        else:
            raise MessagePlanError("unsupported_endpoint_flavor")
    else:
        raise MessagePlanError("serializer_binding_invalid")
    for name in ("temperature", "top_p"):
        if parameters.get(name) is not None:
            payload[name] = parameters[name]
    if adapter == "local" and parameters.get("stop_sequences") is not None:
        payload["stop"] = parameters["stop_sequences"]
    payload.update(provider_format_options(adapter, rule.output_format))
    return payload


def _encode(rule, payload):
    if rule.support.wire_scope == "http_body" and rule.support.route.provider.adapter == "gemini":
        return json.dumps(payload, allow_nan=False).encode("utf-8")
    return _json(payload).encode("utf-8")


def prepare_rules(supports, *, parameters, ceiling, output_format=c.OutputFormat()):
    if type(ceiling) is not int or ceiling <= 0:
        raise MessagePlanError("invalid_message_output_ceiling")
    if not set(parameters) <= {"max_output_tokens", "temperature", "top_p", "stop_sequences", "reasoning_effort"}:
        raise MessagePlanError("invalid_message_parameters")
    result = []
    parameter_json = _json(parameters)
    validate_format_schema(output_format)
    if output_format.native and parameters.get("stop_sequences") is not None:
        raise MessagePlanError("structured_output_stop_sequences_incompatible")
    for support in supports:
        if support.support is c.Support.SUPPORTED and (parameters.get("reasoning_effort") is not None
                                                       or parameters.get("stop_sequences") is not None):
            raise MessagePlanError("native_text_only_parameters_required")
        evidence = structured_format_evidence(support, output_format)
        rule = MessageRule(support, parameter_json, ceiling, 0, 0, output_format, evidence)
        empty = len(_encode(rule, _payload(rule, "", "", ceiling)))
        # One sentinel preserves LocalHTTP's conditional system envelope.
        system = len(_encode(rule, _payload(rule, "x", "", ceiling))) - 1
        result.append(MessageRule(support, parameter_json, ceiling, empty, system, output_format, evidence))
    return tuple(result)


def rules_require_ascii(rules):
    return any(rule.support.wire_scope == "http_body" and rule.support.route.provider.adapter == "gemini"
               for rule in rules)


def _native(rule, eligible):
    return eligible and rule.support.support is c.Support.SUPPORTED


@dataclass(frozen=True, slots=True)
class RouteMessageCost:
    mode: str
    input_characters: int
    input_utf8_bytes: int
    body_bytes_at_ceiling: int
    ceiling: int

    def serialized_bytes(self, output):
        return self.body_bytes_at_ceiling + len(str(output)) - len(str(self.ceiling))


def numeric_costs(rules, *, input_cost):
    result = []
    for rule in rules:
        native = _native(rule, input_cost.native_eligible)
        escaped = input_cost.escaped_input_bytes
        if (rule.support.wire_scope == "http_body"
                and rule.support.route.provider.adapter == "gemini"):
            escaped = input_cost.escaped_ascii_input_bytes
        if escaped is None:
            raise MessagePlanError("message_size_facts_missing")
        fixed = rule.system_body_bytes if input_cost.system_present else rule.empty_body_bytes
        characters, input_bytes, body_bytes = (input_cost.input_characters,
            input_cost.input_utf8_bytes, fixed + escaped)
        if native:
            count, assistants = input_cost.context_count, input_cost.assistant_count
            commas = max(0, count - 1)
            extra = 28 * (count - assistants) + 33 * assistants
            characters -= 13 + commas
            input_bytes = escaped + 56 + count - commas + extra
            body_bytes += extra - 15 + count - commas
        schema = rule.output_format.schema_json or ""
        result.append(RouteMessageCost("native_messages" if native else "legacy_text",
            characters + len(schema), input_bytes + len(schema.encode("utf-8")), body_bytes, rule.ceiling))
    return tuple(result)


def _materialize(plan, rule, output):
    native = _native(rule, plan.native_eligible)
    messages = native_messages(plan) if native else None
    payload = _payload(rule, plan.system, plan.legacy_user, output, messages)
    raw = _encode(rule, payload)
    if native:
        characters = sum(len(item["content"]) for item in messages)
        input_bytes = len(_json({"input": messages}).encode("utf-8"))
    else:
        characters = len(plan.system) + len(plan.legacy_user)
        input_bytes = len(plan.system.encode("utf-8")) + len(plan.legacy_user.encode("utf-8"))
    schema = rule.output_format.schema_json or ""
    return raw, RouteMessageCost("native_messages" if native else "legacy_text", characters + len(schema),
                                input_bytes + len(schema.encode("utf-8")), len(raw), output)


def measure_plan(plan, rules):
    return tuple(_materialize(plan, rule, rule.ceiling)[1] for rule in rules)


def _projection(plan, rule, output):
    raw, cost = _materialize(plan, rule, output)
    support = rule.support
    reason = ("conversation_positions_unverified" if support.support is c.Support.SUPPORTED
              and not plan.native_eligible else support.reason)
    projection = c.RouteMessageProjection(c.contract_hash(support.route), support.declared_endpoint,
        support.endpoint, support.api_flavor, cost.mode,
        support.support if plan.native_eligible else c.Support.UNKNOWN, reason,
        PROTOCOL, support.sdk_version, support.serializer_version, support.evidence_id,
        support.review_until, plan.identity, output, cost.input_characters, cost.input_utf8_bytes,
        len(raw), _sha(raw), support.wire_scope, support.adapter_support, support.documented_support,
        support.route_support, c.Support.UNKNOWN, support.output_limit, rule.format_evidence)
    return projection, raw


def project_plan(plan, rules, *, effective_output):
    return tuple(_projection(plan, rule, effective_output)[0] for rule in rules)


def body(plan, projection, rule):
    if rule.output_limit is not None and projection.max_output_tokens > rule.output_limit:
        raise MessagePlanError("native_output_limit_exceeded")
    expected, raw = _projection(plan, rule, projection.max_output_tokens)
    if projection != expected:
        raise MessagePlanError("frozen_message_projection_mismatch")
    return raw


def transport_binding(plan, projections):
    return {"plan_hash": plan.identity, "projection_hashes": [c.contract_hash(p) for p in projections]}


@dataclass(frozen=True, slots=True)
class MessageTransport:
    plan: MessagePlan
    projection: c.RouteMessageProjection
    rule: MessageRule

    def __post_init__(self):
        if (type(self.plan) is not MessagePlan or type(self.projection) is not c.RouteMessageProjection
                or type(self.rule) is not MessageRule):
            raise MessagePlanError("invalid_message_transport")

    def body(self):
        return body(self.plan, self.projection, self.rule)
