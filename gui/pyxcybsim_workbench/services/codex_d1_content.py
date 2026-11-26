"""Build the scoped D1 wire request from locally attributable inputs."""

from hashlib import sha256
import json
from re import fullmatch
from threading import Event, Lock
from time import monotonic

from core.llm._codex_frames import ProtocolError


BASE = ("You are the PyxCybSim Workbench agent for this project. Use the declared tools to inspect the "
        "working copy, validate and run its experiment, and review the results. Describe only observed "
        "operations. Preserve the scientific sources. Ask through Workbench for any additional permission.")

ARTIFACTS = ("model", "experiment", "generated")
OPERATIONS = {
    "pyxcybsim_read": ("read", "Read one of the measured scientific artifacts in this working copy.",
                      {"artifact": {"type": "string", "enum": list(ARTIFACTS)}}),
    "pyxcybsim_bind": ("bind", "Validate, bind and lower the designated LTI experiment.", {}),
    "pyxcybsim_run": ("run", "Run the designated LTI experiment and return structured scientific results.", {}),
    "pyxcybsim_note": ("note", "Append a short plain-text note to README.md if permitted.",
                      {"text": {"type": "string", "maxLength": 1000}}),
    "pyxcybsim_check": ("check", "Run the fixed isolated Python and local Git checks for the working copy.", {}),
}
MAX_ITEMS = 32
MAX_BYTES = 512 * 1024
_CONTEXT = ("<skills_instructions>", "<permissions instructions>", "<collaboration_mode>")
_IDS = ("thread_id", "session_id", "root_turn_id", "turn_id")
_METADATA = frozenset((*_IDS, "x-codex-installation-id", "x-codex-turn-metadata", "x-codex-window-id"))


class D1ToolWireError(ProtocolError):
    def __init__(self, reason, origin):
        super().__init__(reason)
        self.origin = origin


def schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def wire_tools():
    return [{"type": "function", "name": name, "description": text, "parameters": schema(properties)}
            for name, (_, text, properties) in OPERATIONS.items()]


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate_json_key")
    return obj


def arguments(name, raw):
    if not isinstance(name, str) or name not in OPERATIONS:
        raise ProtocolError("siwc_d1_content_tool_name")
    if not isinstance(raw, str) or len(raw) > 8192:
        raise ProtocolError("siwc_d1_content_tool_arguments")
    try:
        values = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise ProtocolError("siwc_d1_content_tool_arguments") from None
    operation, _, properties = OPERATIONS[name]
    if type(values) is not dict or values.keys() != properties.keys():
        raise ProtocolError("siwc_d1_content_tool_arguments")
    if operation == "read" and values["artifact"] not in ARTIFACTS:
        raise ProtocolError("siwc_d1_content_tool_artifact")
    if operation == "note":
        text = values["text"]
        if (not isinstance(text, str) or not 0 < len(text.strip()) <= len(text) <= 1000
                or not all(ch.isprintable() for ch in text)):
            raise ProtocolError("siwc_d1_content_tool_arguments")
    return operation, values


def _message(role, text):
    return {"type": "message", "role": role, "content": [{"type": "input_text", "text": text}]}


def _conversation_item(item, *, origin):
    """Allow model output wire fields whose values can be compared exactly."""
    kind = item.get("type")
    if kind == "function_call":
        if (set(item) - {"type", "name", "arguments", "call_id", "id", "status", "namespace", "encrypted_content",
                         "caller", "async", "encrypted_function_args", "internal_chat_message_metadata_passthrough"}):
            raise D1ToolWireError("siwc_d1_content_tool_fields", origin)
        # The relay has already attributed the provider item to a completed
        # response. The runtime can remove its envelope before echoing the
        # call. Use only the clear operation and arguments for authority.
        encrypted = item.get("encrypted_content")
        if encrypted is not None and (origin != "provider_item" or type(encrypted) is not str or not encrypted):
            raise D1ToolWireError("siwc_d1_content_tool_encrypted_item", origin)
        # Codex can retain the empty forms of these transport fields.
        # Neither field is authority for an operation or part of its wire projection.
        if item.get("encrypted_function_args") not in (None, []):
            raise D1ToolWireError("siwc_d1_content_tool_encrypted_arguments", origin)
        if item.get("internal_chat_message_metadata_passthrough") not in (None, {}):
            raise D1ToolWireError("siwc_d1_content_tool_private_metadata", origin)
        if item.get("namespace") not in (None, ""):
            raise D1ToolWireError("siwc_d1_content_tool_namespace", origin)
        # Responses can annotate the direct, synchronous call. The pinned
        # Codex runtime omits these defaults when it echoes the call.
        if item.get("caller") not in (None, {"type": "direct"}):
            raise D1ToolWireError("siwc_d1_content_tool_caller", origin)
        async_call = item.get("async")
        if async_call is not None and async_call is not False:
            raise D1ToolWireError("siwc_d1_content_tool_async", origin)
        call = item.get("call_id")
        if not isinstance(call, str) or not fullmatch(r"[A-Za-z0-9_-]{1,128}", call):
            raise D1ToolWireError("siwc_d1_content_tool_call_id", origin)
        try:
            arguments(item.get("name"), item.get("arguments"))
        except ProtocolError as exc:
            raise D1ToolWireError(str(exc), origin) from None
        return {key: item[key] for key in ("type", "name", "arguments", "call_id")}
    if kind == "message" and item.get("role") == "assistant":
        content = item.get("content")
        phase = item.get("phase")
        if (set(item) - {"type", "role", "content", "phase", "id", "status", "encrypted_content"}
                or item.get("encrypted_content") is not None
                or phase not in (None, "commentary", "partial_answer", "final_answer") or type(content) is not list
                or any(type(block) is not dict or set(block) - {"type", "text", "annotations", "logprobs"}
                       or block.get("type") != "output_text" or type(block.get("text")) is not str
                       or block.get("annotations") not in (None, []) or block.get("logprobs") not in (None, [])
                       for block in content)):
            raise ProtocolError("siwc_d1_content_model_output")
        message = {"type": kind, "role": "assistant", "content": [
            {"type": "output_text", "text": block["text"]} for block in content
        ]}
        if phase is not None:
            message["phase"] = phase
        return message
    if kind == "reasoning":
        summary = item.get("summary")
        encrypted = item.get("encrypted_content")
        if (set(item) - {"type", "summary", "id", "status", "content", "encrypted_content"}
                or item.get("content") not in (None, [])
                or encrypted is not None and (type(encrypted) is not str or not encrypted)
                or type(summary) is not list
                or any(type(block) is not dict or set(block) != {"type", "text"}
                       or block["type"] != "summary_text" or type(block["text"]) is not str for block in summary)):
            raise ProtocolError("siwc_d1_content_model_output")
        return {"type": kind, "summary": summary}
    if kind == "function_call_output" and set(item) <= {"type", "call_id", "output", "id"}:
        output = item.get("output")
        if type(output) is list and len(output) == 1:
            block = output[0]
            if type(block) is dict and block.keys() == {"type", "text"} and block["type"] == "input_text":
                output = block["text"]
        if not isinstance(output, str):
            raise ProtocolError("siwc_d1_content_tool_result")
        return {"type": kind, "call_id": item.get("call_id"), "output": output}
    raise ProtocolError("siwc_d1_content_unattributed")


class D1TurnContent:
    """In-memory evidence for the current turn, with separate observed and outgoing contexts."""

    def __init__(self):
        self._lock = Lock()
        self._submitted = ()
        self._wire_history = []
        self._provider_items = None
        self._provider_ready = Event()
        self._tool_results = {}
        self._inflight_calls = set()

    def response_completed(self, items):
        items = tuple(items)
        calls = [item.get("call_id") for item in items if item.get("type") == "function_call"]
        with self._lock:
            self._provider_items = (
                items if all(isinstance(call, str) for call in calls) and len(set(calls)) == len(calls) else None
            )
            self._provider_ready.set()

    def wait_for_response(self, cancelled, seconds=8):
        deadline = monotonic() + seconds
        while not cancelled() and monotonic() < deadline:
            if self._provider_ready.wait(0.05):
                return True
        return False

    def tool_started(self, name, call, values):
        with self._lock:
            if call in self._inflight_calls or call in self._tool_results or self._provider_items is None:
                return False
            for item in self._provider_items:
                if item.get("type") == "function_call" and (item.get("name"), item.get("call_id")) == (name, call):
                    item = _conversation_item(item, origin="provider_item")
                    if arguments(name, item["arguments"])[1] == values:
                        self._inflight_calls.add(call)
                        return True
            return False

    def tool_finished(self, call, response):
        with self._lock:
            self._inflight_calls.remove(call)
            self._tool_results[call] = response

    def _first_input(self, items, guide, question):
        # Native scaffolding belongs to the local runtime. It is never copied
        # into the wire context. Include only host instructions and the exact
        # text submitted in Workbench, with no tool definitions from the actor.
        developers, users, extra = [], [], 0
        for item in items:
            if item["type"] == "additional_tools" and item.get("role") == "developer":
                if set(item) - {"type", "role", "id", "tools"} or type(item.get("tools")) is not list:
                    raise ProtocolError("siwc_d1_content_context")
                extra += 1
            elif item["type"] == "message" and item.get("role") in ("developer", "user"):
                if set(item) - {"type", "role", "id", "content"} or any(
                        set(block) != {"type", "text"} or block["type"] != "input_text" for block in item["content"]
                ):
                    raise ProtocolError("siwc_d1_content_context")
                (developers if item["role"] == "developer" else users).extend(
                    block["text"] for block in item["content"])
            else:
                raise ProtocolError("siwc_d1_content_context")
        allowed = [BASE] + ([guide] if guide else [])
        generated = developers[len(allowed):]
        if (developers[:len(allowed)] != allowed or len(generated) > len(_CONTEXT) or extra > 1
                or any(sum(value.startswith(tag) for value in generated) > 1 for tag in _CONTEXT)
                or any(not value.startswith(_CONTEXT) for value in generated)
                or not users or users[-1] != question or len(users) not in (1, 2)):
            raise ProtocolError("siwc_d1_content_context")
        return [_message("developer", text) for text in allowed] + [_message("user", question)]

    def _continuation(self, items):
        if self._provider_items is None or not items:
            raise ProtocolError("siwc_d1_content_provider_history")
        expected = []
        reasoning_envelopes = {}
        for source in self._provider_items:
            if source.get("type") == "function_call_output":
                raise ProtocolError("siwc_d1_content_tool_result")
            item = _conversation_item(source, origin="provider_item")
            if item["type"] == "reasoning":
                reasoning_envelopes[len(expected)] = source.get("encrypted_content")
            expected.append(item)
            if item["type"] == "function_call":
                call = item["call_id"]
                if call not in self._tool_results:
                    raise ProtocolError("siwc_d1_content_tool_result")
                expected.append({"type": "function_call_output", "call_id": call, "output": self._tool_results[call]})
        if [_conversation_item(item, origin="actor_echo") for item in items] != expected:
            raise ProtocolError("siwc_d1_content_provider_history")
        # Ciphertext participates in local provenance only. The outgoing
        # context uses the clear summary, as required by the project scope.
        if any(items[index].get("encrypted_content") != envelope for index, envelope in reasoning_envelopes.items()):
            raise ProtocolError("siwc_d1_content_reasoning_provenance")
        return expected

    def project(self, request, *, thread, turn, effort, guide, question, model):
        meta = request.get("client_metadata")
        if (type(meta) is not dict or meta.keys() - _METADATA or meta.get("thread_id") != thread
                or (meta.get("root_turn_id"), meta.get("turn_id")) != (turn, turn)
                or meta.get("session_id") != thread
                or not all(fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", key)
                           for key in (thread, turn))):
            raise ProtocolError("siwc_d1_content_identity")
        expected_fields = {"store": False, "stream": True, "tool_choice": "auto", "parallel_tool_calls": False,
                           "reasoning": {"effort": effort, "context": "all_turns"}, "text": {"verbosity": "low"}}
        if (set(request) - {*expected_fields, "model", "input", "include", "client_metadata", "prompt_cache_key"}
                or any(request.get(key) != value for key, value in expected_fields.items())
                or request.get("include") not in ([], ["reasoning.encrypted_content"])
                or request.get("prompt_cache_key") != thread):
            raise ProtocolError("siwc_d1_content_request_fields")
        items = tuple(request["input"])
        with self._lock:
            if len(items) > MAX_ITEMS or items[:len(self._submitted)] != self._submitted:
                raise ProtocolError("siwc_d1_content_changed_history")
            if self._submitted:
                addition = self._continuation(items[len(self._submitted):])
            else:
                addition = self._first_input(items, guide, question)
            output = {**expected_fields, "model": model, "input": [*self._wire_history, *addition],
                      "client_metadata": {key: meta[key] for key in _IDS}, "prompt_cache_key": thread,
                      "tools": wire_tools()}
            wire = json.dumps(output, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")
            if len(wire) > MAX_BYTES:
                raise ProtocolError("siwc_d1_content_size")
            self._submitted = items
            self._wire_history.extend(addition)
            self._provider_items = None
            self._provider_ready.clear()
            self._tool_results.clear()
            return wire, sha256(wire).hexdigest()
