"""Responses item semantics for the D1 adapter and Codex 0.167.1."""

from dataclasses import dataclass, field
import json
from math import isfinite
from re import compile, fullmatch
from unicodedata import normalize

from core.llm._codex_frames import ProtocolError


CONTRACT = "d1-responses/codex-0.167.1/v4"
DIRECT_NAMESPACES = (None, "", "functions")
_JSON_CONTAINER_LIMIT = 127
_PRIVATE_METADATA = "internal_chat_message_metadata_passthrough"
# Option fields that pinned Codex actually deserializes. Null is None and
# serializes as absent. Populated attribution, and warehouse fields the
# runtime skips on input, never acquire D1 authority.
_READABLE_METADATA = frozenset({
    "turn_id", "create_time", "content_item_kinds", "content_item_metadata",
})
_IDENTITY = {"type", "id", "status", _PRIVATE_METADATA}
_CALL_METADATA = {"namespace", "caller"}
# ResponseItem::FunctionCall in rust-v0.167.1. Responses caller and async
# are validated by D1 but are absent from this Serde variant.
_NATIVE_CALL_FIELDS = (
    "type", "id", "status", "name", "namespace", "arguments", "call_id",
    "encrypted_content", "encrypted_function_args", _PRIVATE_METADATA,
)
_FIELDS = {
    "function_call": frozenset(_NATIVE_CALL_FIELDS) | {"caller", "async"},
    "function_call_output": _IDENTITY | _CALL_METADATA | {"call_id", "name", "output"},
    "message": _IDENTITY | {"role", "phase", "content", "encrypted_content"},
    "reasoning": _IDENTITY | {"summary", "content", "encrypted_content"},
}
_OTHER_TOOLS = frozenset((
    "local_shell_call", "custom_tool_call", "tool_search_call", "tool_search_output", "mcp_call",
    "mcp_approval_request", "web_search_call", "file_search_call", "image_generation_call",
    "computer_call", "shell_call", "apply_patch_call", "code_interpreter_call", "programmatic_tool_call",
))
_CONTEXT_ITEMS = frozenset((
    "item_reference", "agent_message", "additional_tools", "compaction", "context_compaction",
    "configuration_update", "compaction_trigger",
))
# Discard open-ended extensions only when they carry no recognizable
# operational claims. This is a D1 restriction, independent of Serde.
_FIELD_WORDS = compile(r"[A-Z]+(?=[A-Z][a-z]|[^a-zA-Z]|$)|[A-Z]?[a-z]+|[0-9]+")
_OPERATION_WORDS = frozenset("""
    action approval args argument arguments argv async authority authorization caller capabilities capability
    command credential credentials cwd delegate delegation dispatch encrypted environment execute execution executor
    lease namespace permission permissions policy privilege privileges sandbox scope shell token
""".split())
_OPERATION_FIELDS = frozenset(
    name.replace("_", "") for name in (*_FIELDS["function_call"], "approval_request_id", "executed_tool_calls",
                                       "tool_calls_complete", "cell_id", "tool_choice", "tool_calls", "thread_id",
                                       "turn_id", "tool_name", "previous_response_id", "session_id", "parameters",
                                       "input", "tool")
)
_OPERATION_KINDS = frozenset(kind.replace("_", "") for kind in _OTHER_TOOLS | _CONTEXT_ITEMS | {
    "function_call", "function_call_output", "custom_tool_call_output", "computer_call_output",
    "shell_call_output", "apply_patch_call_output", "mcp_approval_response",
    # ToolSpec in the fixed Rust client also identifies declarations of capability.
    "function", "namespace", "tool_search", "web_search", "custom",
})
ITEM_FAMILIES = frozenset((*_FIELDS, "unsupported_tool", "context", "unknown_item", "stream", "request"))
FIELD_FAMILIES = frozenset(set().union(*_FIELDS.values()) | {
    "unknown_field", "annotations", "logprobs", "text", "output_index", "response", "event", "input",
    "model", "delta", "item_id", "response_id", "summary_index", "content_index", "usage", "end_turn", "headers",
})
STRUCTURAL_TYPES = {
    type(None): "null", bool: "boolean", str: "string", list: "array", dict: "object",
    int: "integer", float: "number",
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


def native_function_call(validated):
    """Project an already validated input item onto the fixed Serde fields."""
    return {name: validated[name] for name in _NATIVE_CALL_FIELDS if name in validated}


def _operational_extension(key, value):
    # Recognize protocol spellings in snake case, camel case and separated
    # form, including compatibility characters. Values are never reported.
    def words(name):
        return [word.casefold() for word in _FIELD_WORDS.findall(normalize("NFKC", name))]

    top = words(key)
    if _OPERATION_WORDS.intersection(top) or "".join(top) in _OPERATION_FIELDS:
        return True
    pending = [value]
    while pending:
        part = pending.pop()
        if type(part) is list:
            pending.extend(part)
        elif type(part) is dict:
            for nested, child in part.items():
                tokens = words(nested)
                label = "".join(tokens)
                if (_OPERATION_WORDS.intersection(tokens)
                        or label in _OPERATION_FIELDS and label not in ("type", "name", "id", "status")):
                    return True
                if label == "type" and type(child) is str and "".join(words(child)) in _OPERATION_KINDS:
                    return True
                pending.append(child)
    return False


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
        return result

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


def json_identity(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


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

    @property
    def call_id(self):
        return self.wire.get("call_id")

    def matches(self, echo):
        if self.kind != echo.kind:
            return False
        if self.reasoning_ciphertext is not None or echo.reasoning_ciphertext is not None:
            return (self.item_id == echo.item_id and self.reasoning_ciphertext == echo.reasoning_ciphertext
                    and self.wire == echo.wire)
        if self.item_id is not None and self.item_id != echo.item_id:
            prefix, _, suffix = self.item_id.partition("_")
            if echo.item_id is not None or (prefix and suffix):
                return False
        if self.kind == "function_call":
            return ((self.call_id, self.tool_name) == (echo.call_id, echo.tool_name)
                    and json_identity(self.arguments) == json_identity(echo.arguments))
        return self.wire == echo.wire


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
    for key in item.keys() - _FIELDS[kind]:
        if kind != "function_call" or origin != "provider_item" or _operational_extension(key, item[key]):
            rule = "tool_fields" if kind == "function_call" else "unknown_fields"
            raise error(rule, "unknown_field", item[key])

    item_id = item.get("id")
    if item_id is not None and (type(item_id) is not str or len(item_id) > 512):
        raise error("item_identity", "id", item_id)
    status = item.get("status")
    if status not in (None, "completed") and not (partial and kind == "function_call" and status == "in_progress"):
        raise error("item_status", "status", status)
    metadata = item.get(_PRIVATE_METADATA)
    null_metadata = (kind == "function_call" and type(metadata) is dict and metadata.keys() <= _READABLE_METADATA
                     and all(value is None for value in metadata.values()))
    if metadata not in (None, {}) and not null_metadata:
        raise error("tool_private_metadata", _PRIVATE_METADATA, metadata)

    if kind in ("function_call", "function_call_output"):
        return _decode_function(item, kind, item_id or None, origin, error, partial=partial)

    encrypted = item.get("encrypted_content")
    if encrypted is not None and (type(encrypted) is not str or not encrypted):
        raise error("opaque_shape", "encrypted_content", encrypted)
    if kind == "reasoning":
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
                            continuation_error=blocked, reasoning_ciphertext=encrypted)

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
        extras = sorted(set(block) - {"type", "text", "annotations", "logprobs"})
        if extras:
            name = extras[0] if extras[0] in FIELD_FAMILIES else "unknown_field"
            raise error("unknown_fields", name, block[extras[0]])
        for name in ("annotations", "logprobs"):
            value = block.get(name)
            if value is not None and type(value) is not list:
                raise error("model_output", name, value)
            if value and blocked is None:
                blocked = error("message_metadata_continuity", name, value)
        blocks.append({"type": "output_text", "text": block["text"]})
    wire = {"type": kind, "role": "assistant", "content": blocks}
    if phase is not None:
        wire["phase"] = phase
    return ResponseItem(kind, item_id or None, wire, continuation_error=blocked)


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
    return ResponseItem(kind, item_id, {"type": kind, "name": name, "arguments": raw, "call_id": call}, values, name)
