"""Build the scoped D1 wire request from locally attributable inputs."""

from dataclasses import dataclass, field
from hashlib import sha256
from re import fullmatch
from threading import Lock

from core.llm._codex_frames import ProtocolError

from .codex_response_protocol import D1ProtocolError, decode_item, json_identity, project_item_fields, protocol_json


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
MAX_CALLS = 12
_CONTEXT = ("<skills_instructions>", "<permissions instructions>", "<collaboration_mode>")
_IDS = ("thread_id", "session_id", "root_turn_id", "turn_id")
_METADATA = frozenset((*_IDS, "x-codex-installation-id", "x-codex-turn-metadata", "x-codex-window-id"))


def schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def wire_tools():
    return [{"type": "function", "name": name, "description": text, "parameters": schema(properties)}
            for name, (_, text, properties) in OPERATIONS.items()]


def _authorize_arguments(name, values):
    if name not in OPERATIONS:
        raise D1ProtocolError("siwc_d1_content_tool_name", "provider_item", "function_call", "name", name)
    operation, _, properties = OPERATIONS[name]
    if values.keys() != properties.keys():
        raise D1ProtocolError("siwc_d1_content_tool_arguments", "provider_item", "function_call", "arguments", values)
    if operation == "read" and values["artifact"] not in ARTIFACTS:
        raise D1ProtocolError("siwc_d1_content_tool_artifact", "provider_item", "function_call", "arguments", values)
    if operation == "note":
        text = values["text"]
        if (not isinstance(text, str) or not 0 < len(text.strip()) <= len(text) <= 1000
                or not all(ch.isprintable() for ch in text)):
            raise D1ProtocolError("siwc_d1_content_tool_arguments", "provider_item", "function_call", "arguments", values)


def _message(role, text):
    return {"type": "message", "role": role, "content": [{"type": "input_text", "text": text}]}


def project_actor_input(items):
    """Project echoes before preflight and prefix matching. Keep local context strict."""
    def view(item):
        if type(item) is not dict:
            return item
        kind = item.get("type")
        if kind in ("function_call", "reasoning", "function_call_output") or (
            kind == "message" and item.get("role") == "assistant"
        ):
            return project_item_fields(item, origin="actor_echo")
        return item

    return tuple(view(item) for item in items)


@dataclass(frozen=True)
class D1Post:
    """Bytes constructed by the turn ledger and the authority to seal their response."""

    body: bytes = field(repr=False)
    digest: str
    ordinal: int
    content: "D1TurnContent" = field(repr=False)
    replayed_reasoning_items: int = 0


class D1TurnContent:
    """In-memory evidence for the current turn, with separate observed and outgoing contexts."""

    def __init__(self, *, replay_reasoning=False):
        self._lock = Lock()
        self._replay_reasoning = replay_reasoning
        self._closed = False
        self._identity = None
        self._submitted = ()
        self._wire_history = []
        self._provider_items = None
        self._continue_without_tools = False
        self._seen_calls = set()
        self._seen_items = set()
        self._seen_responses = set()
        self._tool_results = {}
        self._inflight_calls = {}
        self._worker_openings = set()
        self._pending_post = None
        self._tls_post = None
        self._replayed_reasoning_items = 0
        self.ordinal = 0

    def verify_post(self, post, *, dispatch=False, authenticated_tls=False):
        with self._lock:
            if self._closed or self._pending_post is not post:
                raise ProtocolError("siwc_post_body_not_approved")
            if dispatch:
                if self._replay_reasoning and not authenticated_tls:
                    raise D1ProtocolError("siwc_d1_replay_transport", "actor_echo", "request", "headers")
                self._pending_post = None
                if self._replay_reasoning:
                    self._tls_post = post

    def close(self):
        with self._lock:
            self._closed = True
            self._submitted = ()
            self._wire_history.clear()
            self._provider_items = self._pending_post = self._tls_post = None
            self._tool_results.clear()
            self._inflight_calls.clear()
            self._worker_openings.clear()

    def release_post(self, post):
        with self._lock:
            if self._tls_post is post:
                self._tls_post = None
            if self._pending_post is post:
                self._pending_post = None

    @staticmethod
    def provider_item(raw):
        item = decode_item(raw, origin="provider_item")
        D1TurnContent.authorize_provider_item(item)
        return item

    @staticmethod
    def authorize_provider_item(item):
        if item.kind == "function_call":
            _authorize_arguments(item.tool_name, item.arguments)
        elif item.kind == "function_call_output":
            raise D1ProtocolError("siwc_d1_content_tool_result", "provider_item", item.kind, "output")

    def response_completed(self, items, *, ordinal, continue_without_tools=False, post=None, response_id=None):
        calls = [item.call_id for item in items if item.kind == "function_call"]
        item_ids = [item.item_id for item in items if item.item_id is not None]
        with self._lock:
            if self._closed or not self.ordinal or ordinal != self.ordinal or self._provider_items is not None:
                raise D1ProtocolError("siwc_d1_content_response_ordinal", "provider_item", "stream", "response")
            if response_id in self._seen_responses:
                raise D1ProtocolError("siwc_d1_content_response_reuse", "provider_item", "stream", "response_id", "")
            if (len(set(calls)) != len(calls) or self._seen_calls.intersection(calls)
                    or len(self._seen_calls) + len(calls) > MAX_CALLS):
                raise D1ProtocolError("siwc_d1_content_call_reuse", "provider_item", "function_call", "call_id", "")
            if len(set(item_ids)) != len(item_ids) or self._seen_items.intersection(item_ids):
                raise D1ProtocolError("siwc_d1_content_item_reuse", "provider_item", "stream", "id", "")
            if calls or continue_without_tools:
                for item in items:
                    if item.continuation_error is not None:
                        raise item.continuation_error
                    if item.reasoning_ciphertext is not None:
                        if not self._replay_reasoning:
                            raise D1ProtocolError("siwc_d1_content_reasoning_opaque_continuity", "provider_item",
                                                  "reasoning", "encrypted_content", item.reasoning_ciphertext)
                        if post is None or self._tls_post is not post or not response_id:
                            raise D1ProtocolError("siwc_d1_content_reasoning_provenance", "provider_item",
                                                  "reasoning", "encrypted_content", item.reasoning_ciphertext)
            self._seen_calls.update(calls)
            self._seen_items.update(item_ids)
            if response_id is not None:
                self._seen_responses.add(response_id)
            self._tls_post = None
            self._provider_items = items if calls or continue_without_tools else ()
            self._continue_without_tools = continue_without_tools

    def tool_started(self, name, call, values):
        with self._lock:
            if call in self._inflight_calls or call in self._tool_results or self._provider_items is None:
                return False
            for item in self._provider_items:
                if (item.kind == "function_call" and (item.tool_name, item.call_id) == (name, call)
                        and item.arguments == values):
                    self._inflight_calls[call] = name, None
                    return True
            return False

    def tool_finished(self, call, response):
        with self._lock:
            if not self._closed:
                del self._inflight_calls[call]
                self._worker_openings.discard(call)
                self._tool_results[call] = response

    def claim_worker(self, name, call):
        with self._lock:
            if self._inflight_calls.get(call) != (name, None):
                raise ProtocolError("siwc_d1_scientific_no_authority")
            permit = object()
            self._inflight_calls[call] = name, permit
            return permit

    def worker_current(self, name, call, permit):
        with self._lock:
            return permit is not None and self._inflight_calls.get(call) == (name, permit)

    def open_worker(self, name, call, permit):
        with self._lock:
            if (permit is None or self._inflight_calls.get(call) != (name, permit)
                    or call in self._worker_openings):
                raise ProtocolError("siwc_d1_scientific_no_authority")
            self._worker_openings.add(call)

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
        calls = {item.call_id: item.tool_name for item in self._provider_items if item.kind == "function_call"}
        if (not calls and not self._continue_without_tools) or self._tool_results.keys() != calls.keys():
            raise ProtocolError("siwc_d1_content_tool_result")
        echoes = [decode_item(item, origin="actor_echo") for item in items]
        for echo in echoes:
            if echo.continuation_error is not None:
                raise echo.continuation_error
            if echo.reasoning_ciphertext is not None and not self._replay_reasoning:
                raise D1ProtocolError("siwc_d1_content_reasoning_opaque_continuity", "actor_echo", "reasoning",
                                      "encrypted_content", echo.reasoning_ciphertext)
        output_count = len(self._provider_items)
        if len(echoes) != output_count + len(calls):
            raise ProtocolError("siwc_d1_content_provider_history")
        for source, echo in zip(self._provider_items, echoes[:output_count]):
            if not source.matches(echo):
                if source.reasoning_ciphertext is not None or echo.reasoning_ciphertext is not None:
                    raise D1ProtocolError("siwc_d1_content_reasoning_provenance", "actor_echo", "reasoning",
                                          "encrypted_content", echo.reasoning_ciphertext)
                raise ProtocolError("siwc_d1_content_provider_history")
        results = []
        for (call, name), echo in zip(calls.items(), echoes[output_count:]):
            result = {"type": "function_call_output", "call_id": call, "output": self._tool_results[call]}
            if echo.wire != result or echo.tool_name not in (None, name):
                raise ProtocolError("siwc_d1_content_provider_history")
            results.append(result)
        # The fixed client drops legacy unprefixed IDs. Keep the provider's
        # prefixed message identity and the provenance ID of each reasoning item.
        observed = []
        for item in self._provider_items:
            wire = item.wire
            if item.kind == "reasoning":
                wire = dict(wire, id=item.item_id)
                if item.reasoning_ciphertext is not None:
                    wire["encrypted_content"] = item.reasoning_ciphertext
            elif item.kind == "message":
                prefix, _, suffix = (item.item_id or "").partition("_")
                if prefix and suffix:
                    wire = dict(wire, id=item.item_id)
            observed.append(wire)
        return [*observed, *results]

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
                or json_identity({key: request.get(key) for key in expected_fields}) != json_identity(expected_fields)
                or request.get("model") != model
                or request.get("include") not in ([], ["reasoning.encrypted_content"])
                or request.get("prompt_cache_key") != thread):
            raise ProtocolError("siwc_d1_content_request_fields")
        items = project_actor_input(request["input"])
        with self._lock:
            identity = thread, turn, model, effort
            if self._closed or (self._identity is not None and self._identity != identity):
                raise ProtocolError("siwc_d1_content_identity")
            snapshot = tuple(json_identity(item) for item in items)
            if len(items) > MAX_ITEMS or snapshot[:len(self._submitted)] != self._submitted:
                raise ProtocolError("siwc_d1_content_changed_history")
            if self._submitted:
                addition = self._continuation(items[len(self._submitted):])
            else:
                addition = self._first_input(items, guide, question)
            catalog = {"type": "additional_tools", "role": "developer", "tools": [{
                "type": "namespace", "name": "functions", "description": "PyxCybSim Workbench project tools.",
                "tools": wire_tools(),
            }]}
            output = {**expected_fields, "model": model, "input": [catalog, *self._wire_history, *addition],
                      "client_metadata": {key: meta[key] for key in _IDS}, "prompt_cache_key": thread}
            wire = protocol_json(output).encode("ascii")
            if len(wire) > MAX_BYTES or len(output["input"]) > MAX_ITEMS:
                raise ProtocolError("siwc_d1_content_size")
            self._identity = identity
            self._submitted = snapshot
            self._wire_history.extend(addition)
            self._provider_items = None
            self._tool_results.clear()
            self.ordinal += 1
            self._replayed_reasoning_items += sum(item.get("encrypted_content") is not None for item in addition)
            self._pending_post = D1Post(wire, sha256(wire).hexdigest(), self.ordinal, self,
                                        self._replayed_reasoning_items)
            return self._pending_post
