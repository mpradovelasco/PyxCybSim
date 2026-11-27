"""Responses item semantics for the D1 adapter and Codex 0.167.1."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import json
from math import isfinite
from re import fullmatch

from core.llm._codex_frames import ProtocolError


CONTRACT = "d1-responses/codex-0.167.1/v7"
DIRECT_NAMESPACES = (None, "", "functions")
_JSON_CONTAINER_LIMIT = 127
INTERNAL_ATTRIBUTION = "internal_chat_message_metadata_passthrough"
_IDENTITY = {"type", "id", INTERNAL_ATTRIBUTION}
_CALL_METADATA = {"namespace", "caller"}
# D1 projection of ResponseItem::FunctionCall in rust-v0.167.1. Rust
# does not read caller or async. Attribution is erased before Codex.
_NATIVE_CALL_FIELDS = (
    "type", "id", "status", "name", "namespace", "arguments", "call_id",
    "encrypted_content", "encrypted_function_args",
)
_FIELDS = {
    "function_call": frozenset(_NATIVE_CALL_FIELDS) | {"caller", "async", INTERNAL_ATTRIBUTION},
    "function_call_output": _IDENTITY | _CALL_METADATA | {"status", "call_id", "name", "output"},
    "message": _IDENTITY | {"status", "role", "phase", "content", "encrypted_content"},
    "reasoning": _IDENTITY | {"status", "summary", "content", "encrypted_content"},
}
_TEXT_FIELDS = {"type", "text"}
_OUTPUT_TEXT_FIELDS = _TEXT_FIELDS | {"annotations", "logprobs"}
OPAQUE_FIELDS = {"encrypted_content", "file_id", "file_data", "audio", "image_url", "url", "previous_response_id"}
OPAQUE_TYPES = ("input_image", "input_file", "input_audio", "item_reference")
_OTHER_TOOLS = frozenset((
    "local_shell_call", "custom_tool_call", "tool_search_call", "tool_search_output", "mcp_call",
    "mcp_approval_request", "web_search_call", "file_search_call", "image_generation_call",
    "computer_call", "shell_call", "apply_patch_call", "code_interpreter_call", "programmatic_tool_call",
))
_CONTEXT_ITEMS = frozenset((
    "item_reference", "agent_message", "additional_tools", "compaction", "context_compaction",
    "configuration_update", "compaction_trigger",
))
ITEM_FAMILIES = frozenset((*_FIELDS, "unsupported_tool", "context", "unknown_item", "stream", "request"))
FIELD_FAMILIES = frozenset(set().union(*_FIELDS.values()) | {
    "unknown_field", "annotations", "logprobs", "text", "output_index", "response", "event", "input",
    "model", "delta", "item_id", "response_id", "summary_index", "content_index", "usage", "end_turn", "headers",
})
STRUCTURAL_TYPES = {
    type(None): "null", bool: "boolean", str: "string", list: "array", dict: "object",
    int: "integer", float: "number", Decimal: "number",
}


class D1ProtocolError(ProtocolError):
    """Carry only application-defined classifiers across the audit boundary."""

    def __init__(self, rule, origin, family, field_name, value=None):
        super().__init__(rule)
        self.origin = origin
        self.family = family
        self.field = field_name
        self.shape = STRUCTURAL_TYPES.get(type(value), "other")

    def facts(self):
        return {
            "contract": CONTRACT, "origin": self.origin,
            "direction": "provider_in" if self.origin == "provider_item" else "post_out",
            "item_family": self.family, "field_family": self.field, "field_shape": self.shape,
            "rule": str(self), "tool_intent": self.family in ("function_call", "unsupported_tool"),
        }


def _attribution(metadata, *, origin, kind):
    """Read the options used by the pinned Serde struct."""
    # The derived struct accepts maps and up to four positional options. Only
    # turn_id and create_time have hard type errors. The content options use
    # DefaultOnError and the host-owned tool record fields skip deserialization.
    fields = ("turn_id", "create_time", "content_item_kinds", "content_item_metadata")
    if type(metadata) is dict:
        options = {name: metadata[name] for name in fields if metadata.get(name) is not None}
    elif type(metadata) is list and len(metadata) <= 4:
        options = {name: value for name, value in zip(fields, metadata) if value is not None}
    elif metadata is None:
        return None
    else:
        raise D1ProtocolError("siwc_d1_content_tool_metadata_shape", origin, kind,
                              INTERNAL_ATTRIBUTION, metadata)
    turn_id, create_time = options.get("turn_id"), options.get("create_time")
    if ((turn_id is not None and type(turn_id) is not str)
            or (create_time is not None and type(create_time) not in (int, float, Decimal))):
        raise D1ProtocolError("siwc_d1_content_tool_metadata_shape", origin, kind,
                              INTERNAL_ATTRIBUTION, metadata)
    # Leave nested content attribution to its Serde DefaultOnError and
    # legacy provenance decoder. Neither value is transmitted by D1.
    return options


def strip_attribution(item, *, origin):
    if INTERNAL_ATTRIBUTION not in item:
        return item
    _attribution(item[INTERNAL_ATTRIBUTION], origin=origin, kind=item["type"])
    return {name: value for name, value in item.items() if name != INTERNAL_ATTRIBUTION}


def _select(item, fields):
    return {name: value for name, value in item.items() if name in fields}


def project_item_fields(item, *, origin):
    """Project typed positions. Array elements typed as JSON Value stay intact."""
    kind = item["type"]
    if kind == "function_call" and origin == "actor_echo":
        return strip_attribution(item, origin=origin)
    view = _select(item, _FIELDS[kind])
    for key in ("content", "summary"):
        parts = view.get(key)
        if type(parts) is list:
            view[key] = [
                _select(part, _OUTPUT_TEXT_FIELDS if kind == "message" else _TEXT_FIELDS)
                if type(part) is dict else part for part in parts
            ]
    if kind == "function_call_output" and type(view.get("output")) is list:
        view["output"] = [
            _select(part, _TEXT_FIELDS) if type(part) is dict and part.get("type") == "input_text" else part
            for part in view["output"]
        ]
    if kind == "function_call" or origin == "actor_echo":
        return strip_attribution(view, origin=origin)
    attribution = _attribution(view.pop(INTERNAL_ATTRIBUTION, None), origin=origin, kind=kind)
    if attribution is not None:
        view[INTERNAL_ATTRIBUTION] = attribution
    return view


def strict_json(source):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate_json_key")
        return result

    def number(text):
        result = float(text)
        if not isfinite(result):
            raise ValueError("nonfinite_json_value")
        try:
            return Decimal(text)
        except InvalidOperation as exc:
            raise ValueError("json_number_limit") from exc

    result = json.loads(source, object_pairs_hook=unique, parse_float=number, parse_constant=number)
    # Match the fixed serde_json default container budget. Reject unpaired
    # surrogates even in fields that Codex parses through serde_json::Value.
    pending = [(result, 0)]
    while pending:
        value, depth = pending.pop()
        if type(value) is str:
            value.encode("utf-8")
        elif type(value) in (dict, list):
            if depth >= _JSON_CONTAINER_LIMIT:
                raise ValueError("json_container_limit")
            if type(value) is dict:
                for key in value:
                    key.encode("utf-8")
                value = value.values()
            pending.extend((child, depth + 1) for child in value)
        elif type(value) is int and value.bit_length() >= 1024:
            try:
                float(value)
            except OverflowError:
                raise ValueError("nonfinite_json_value") from None
    return result


def valid_call_id(value):
    return type(value) is str and fullmatch(r"[A-Za-z0-9_-]{1,128}", value) is not None


def protocol_json(value, *, sort_keys=False, ensure_ascii=True):
    """Write bounded protocol JSON without rounding Serde's decimal values."""
    primitive = json.JSONEncoder(ensure_ascii=ensure_ascii, allow_nan=False, separators=(",", ":")).encode

    def encode(node):
        if type(node) is Decimal:
            return str(node)
        if type(node) in (list, tuple):
            return "[" + ",".join(encode(child) for child in node) + "]"
        if type(node) is dict:
            keys = sorted(node) if sort_keys else node
            return "{" + ",".join(encode(key) + ":" + encode(node[key]) for key in keys) + "}"
        return primitive(node)

    return encode(value)


def json_identity(value):
    return protocol_json(value, sort_keys=True)


def reviewable_text(value):
    return all(ch.isprintable() or ch in "\r\n\t" for ch in value)


def _transmissible_metadata(value):
    # Only fields Serde retains as Vec<Value> reach this content gate.
    if type(value) is dict:
        return not value.keys() & OPAQUE_FIELDS and value.get("type") not in OPAQUE_TYPES and all(
            reviewable_text(key) and _transmissible_metadata(child) for key, child in value.items()
        )
    if type(value) is list:
        return all(_transmissible_metadata(child) for child in value)
    return type(value) is not str or reviewable_text(value)


def function_arguments(raw):
    """Decode the JSON object in the wire string independently of the tool catalog."""
    if type(raw) is not str or len(raw) > 8192:
        raise ProtocolError("siwc_d1_content_tool_arguments")
    try:
        values = strict_json(raw)
    except (ValueError, RecursionError):
        raise ProtocolError("siwc_d1_content_tool_arguments") from None
    if type(values) is not dict:
        raise ProtocolError("siwc_d1_content_tool_arguments")
    return values


@dataclass(frozen=True)
class ResponseItem:
    kind: str
    item_id: str | None
    wire: dict = field(repr=False)
    arguments: dict | None = field(default=None, repr=False)
    tool_name: str | None = field(default=None, repr=False)
    continuation_error: D1ProtocolError | None = field(default=None, repr=False, compare=False)
    reasoning_ciphertext: str | None = field(default=None, repr=False)
    codex_item: dict | None = field(default=None, repr=False)

    @property
    def call_id(self):
        return self.wire.get("call_id")

    def matches(self, echo):
        if self.kind != echo.kind:
            return False
        if self.reasoning_ciphertext is not None or echo.reasoning_ciphertext is not None:
            return (self.item_id == echo.item_id and self.reasoning_ciphertext == echo.reasoning_ciphertext
                    and json_identity(self.wire) == json_identity(echo.wire))
        if self.item_id is not None and self.item_id != echo.item_id:
            prefix, _, suffix = self.item_id.partition("_")
            if echo.item_id is not None or (prefix and suffix):
                return False
        if self.kind == "function_call":
            return ((self.call_id, self.tool_name) == (echo.call_id, echo.tool_name)
                    and json_identity(self.arguments) == json_identity(echo.arguments))
        return json_identity(self.wire) == json_identity(echo.wire)


def decode_item(item, *, origin, partial=False):
    """Interpret one finalized wire item. Capability and provenance checks follow separately."""
    kind = item.get("type") if type(item) is dict else None
    family = (kind if type(kind) is str and kind in _FIELDS else
              "unsupported_tool" if type(kind) is str and kind in _OTHER_TOOLS else
              "context" if type(kind) is str and kind in _CONTEXT_ITEMS else "unknown_item")

    def error(rule, name, value):
        return D1ProtocolError(f"siwc_d1_content_{rule}", origin, family, name, value)

    if family not in _FIELDS:
        rule = "tool_unsupported" if family == "unsupported_tool" else "unattributed"
        raise error(rule, "type", kind)
    # Actor-supplied call extras are outside the native writer contract.
    if kind == "function_call" and origin == "actor_echo" and item.keys() - _FIELDS[kind]:
        extra = min(item.keys() - _FIELDS[kind])
        raise error("tool_fields", "unknown_field", item[extra])
    item = project_item_fields(item, origin=origin)

    item_id = item.get("id")
    if item_id is not None and (type(item_id) is not str or len(item_id) > 512):
        raise error("item_identity", "id", item_id)
    status = item.get("status")
    partial_status = partial and (status == "in_progress" or kind != "function_call" and status == "incomplete")
    if status not in (None, "completed") and not partial_status:
        raise error("item_status", "status", status)

    if kind in ("function_call", "function_call_output"):
        return _decode_function(item, kind, item_id or None, origin, error, partial=partial)

    encrypted = item.get("encrypted_content")
    if encrypted is not None and (type(encrypted) is not str or not encrypted):
        raise error("opaque_shape", "encrypted_content", encrypted)
    if kind == "reasoning":
        # The Rust item ignores status, but Responses classifies incomplete
        # snapshots before typed deserialization and D1 uses it at the seal.
        summary = item.get("summary")
        if type(summary) is not list or any(
            type(part) is not dict or set(part) != {"type", "text"} or part["type"] != "summary_text"
            or type(part["text"]) is not str for part in summary
        ):
            raise error("model_output", "summary", summary)
        content = item.get("content")
        if content is not None and (
            type(content) is not list or any(
                type(part) is not dict or set(part) != {"type", "text"}
                or part["type"] not in ("reasoning_text", "text") or type(part["text"]) is not str for part in content
            )
        ):
            raise error("model_output", "content", content)
        prefix, _, suffix = (item_id or "").partition("_")
        blocked = None
        if content:
            blocked = error("reasoning_private_continuity", "content", content)
        elif (encrypted and not (prefix and suffix)) or origin == "provider_item" and not item_id:
            blocked = error("reasoning_identity_continuity", "id", item_id)
        return ResponseItem(kind, item_id or None, {"type": kind, "summary": summary},
                            continuation_error=blocked, reasoning_ciphertext=encrypted, codex_item=item)

    if item.get("role") != "assistant":
        raise error("model_output", "role", item.get("role"))
    phase = item.get("phase")
    if phase not in (None, "commentary", "partial_answer", "final_answer"):
        raise error("model_output", "phase", phase)
    content = item.get("content")
    if type(content) is not list:
        raise error("model_output", "content", content)
    blocks = []
    blocked = error("message_opaque_continuity", "encrypted_content", encrypted) if encrypted else None
    for block in content:
        if type(block) is not dict or block.get("type") != "output_text" or type(block.get("text")) is not str:
            raise error("model_output", "content", block)
        output = _select(block, _TEXT_FIELDS)
        for name in ("annotations", "logprobs"):
            value = block.get(name)
            if value is not None and type(value) is not list:
                raise error("model_output", name, value)
            if value is not None:
                output[name] = value
                if blocked is None and not _transmissible_metadata(value):
                    blocked = error("message_metadata_continuity", name, value)
        blocks.append(output)
    wire = {"type": kind, "role": "assistant", "content": blocks}
    if phase is not None:
        wire["phase"] = phase
    return ResponseItem(kind, item_id or None, wire, continuation_error=blocked,
                        codex_item={**item, "content": blocks})


def _decode_function(item, kind, item_id, origin, error, *, partial):
    caller = item.get("caller")
    if caller not in (None, {"type": "direct"}):
        raise error("tool_caller", "caller", caller)
    namespace = item.get("namespace")
    if namespace not in DIRECT_NAMESPACES:
        raise error("tool_namespace", "namespace", namespace)
    call = item.get("call_id")
    if not valid_call_id(call):
        raise error("tool_call_id", "call_id", call)
    name = item.get("name")
    if (kind == "function_call" or name is not None) and (
        type(name) is not str or not fullmatch(r"[A-Za-z0-9_-]{1,128}", name)
    ):
        raise error("tool_name", "name", name)
    if kind == "function_call_output":
        output = item.get("output")
        if type(output) is list and len(output) == 1:
            block = output[0]
            if type(block) is dict and set(block) == {"type", "text"} and block["type"] == "input_text":
                output = block["text"]
        if type(output) is not str:
            raise error("tool_result", "output", output)
        return ResponseItem(kind, item_id, {"type": kind, "call_id": call, "output": output}, tool_name=name)

    asynchronous = item.get("async")
    if asynchronous is not None and asynchronous is not False:
        raise error("tool_async", "async", asynchronous)
    encrypted = item.get("encrypted_content")
    if encrypted is not None and (origin != "provider_item" or type(encrypted) is not str or not encrypted):
        raise error("tool_encrypted_item", "encrypted_content", encrypted)
    args = item.get("encrypted_function_args")
    if args not in (None, []):
        raise error("tool_encrypted_arguments", "encrypted_function_args", args)
    raw = item.get("arguments")
    if type(raw) is not str or len(raw) > 8192:
        raise error("tool_arguments", "arguments", raw)
    values = None
    if not partial:
        try:
            values = function_arguments(raw)
        except ProtocolError:
            raise error("tool_arguments", "arguments", raw) from None
    codex_item = _select(item, _NATIVE_CALL_FIELDS) if origin == "provider_item" else None
    wire = {"type": kind, "name": name, "arguments": raw, "call_id": call}
    return ResponseItem(kind, item_id, wire, values, name, codex_item=codex_item)
