"""Attest a Responses sample before releasing any of its tool calls to Codex."""

from .codex_d1_content import MAX_BYTES, MAX_ITEMS
from .codex_response_protocol import D1ProtocolError, json_identity, strict_json


_TERMINALS = {"response.completed", "response.failed", "response.incomplete", "error"}
_ITEM_EVENTS = {"response.output_item.added", "response.output_item.done"}
_STRING_FIELDS = ("item_id", "call_id", "delta", "text", "response_id")
_INDEX_FIELDS = ("summary_index", "content_index", "output_index")
_MODEL_HEADERS = ("openai-model", "x-openai-model")


def _error(rule, field, value=None):
    return D1ProtocolError(f"siwc_d1_stream_{rule}", "provider_item", "stream", field, value)


def _i64(value):
    return type(value) is int and -(2**63) <= value < 2**63


def _check_terminal_usage(response):
    usage = response.get("usage")
    if usage is not None:
        if type(usage) is not dict or any(not _i64(usage.get(key)) for key in (
            "input_tokens", "output_tokens", "total_tokens",
        )):
            raise _error("terminal_shape", "usage", usage)
        for name, key in (("input_tokens_details", "cached_tokens"), ("output_tokens_details", "reasoning_tokens")):
            detail = usage.get(name)
            if detail is not None and (type(detail) is not dict or not _i64(detail.get(key))):
                raise _error("terminal_shape", "usage", detail)
        details = usage.get("input_tokens_details") or {}
        if "cache_write_tokens" in details and not _i64(details["cache_write_tokens"]):
            raise _error("terminal_shape", "usage", details)
        units = usage.get("codex_rollout_budget_units")
        if units is not None and type(units) not in (int, float):
            raise _error("terminal_shape", "usage", units)
    metadata = response.get("usage_metadata")
    if metadata is not None and (
        type(metadata) is not dict or metadata.get("amount") is not None and type(metadata["amount"]) is not str
    ):
        raise _error("terminal_shape", "usage", metadata)


def _check_model_headers(headers, model):
    if type(headers) is not dict:
        return
    for key, value in headers.items():
        if key.lower() in _MODEL_HEADERS:
            observed = value
            while type(observed) is list and observed:
                observed = observed[0]
            if observed != model:
                raise _error("model_mismatch", "headers", value)


def require_http_model(headers, model):
    """Check the original HTTP model signal before the relay drops upstream headers."""
    for name in _MODEL_HEADERS:
        values = headers.get_all(name, [])
        if any(value != model for value in values):
            raise _error("model_mismatch", "headers", values)


def _replay_data(raw):
    # These values may be absent from the permitted wire projection. They
    # still distinguish two different observations of the same output item.
    if raw["type"] == "reasoning":
        return raw.get("encrypted_content"), raw.get("content") or []
    if raw["type"] == "message":
        return raw.get("encrypted_content"), [
            (block.get("annotations") or [], block.get("logprobs") or []) for block in raw["content"]
        ]
    return ()


class D1ResponseStream:
    """Separate protocol evidence from the diagnostic observer of its delivery."""

    def __init__(self, post, model):
        self.post = post
        self.model = model
        self.ready = []
        self.deferred = []
        self.deferred_bytes = 0
        self.hold_tools = False
        self.requested_tool = False
        self.response_id = None
        self.terminal = None
        self.observed_terminal = None
        self.continue_without_tools = False
        self.added = {}
        self.done = {}
        self.items = []
        self.inspection_limited = False

    def observe(self, data, event_name):
        if self.terminal is not None:
            return
        kind, event = self._decode_event(data, event_name)
        if kind in _TERMINALS:
            self.observed_terminal = kind
        for name in _STRING_FIELDS:
            if event.get(name) is not None and type(event[name]) is not str:
                raise _error("event_shape", name, event[name])
        for name in _INDEX_FIELDS:
            if event.get(name) is not None and (not _i64(event[name]) or event[name] < 0):
                raise _error("event_shape", name, event[name])
        response = event.get("response")
        if response is not None and type(response) is not dict:
            raise _error("event_shape", "response", response)
        response = response or {}
        for headers in (event.get("headers"), response.get("headers")):
            _check_model_headers(headers, self.model)
        if response.get("model") not in (None, self.model):
            raise _error("model_mismatch", "model", response.get("model"))
        if kind == "response.created":
            identity = response.get("id")
            if type(identity) is not str or not 0 < len(identity) <= 512 or self.response_id is not None:
                raise _error("identity", "response_id", identity)
            self.response_id = identity
        for identity in (event.get("response_id"), response.get("id")):
            if identity is not None and identity != self.response_id:
                raise _error("identity", "response_id", identity)

        if kind in _ITEM_EVENTS:
            self._item(kind, event)
        if kind in _TERMINALS:
            self._finish(kind, response)

        # Emit a complete SSE frame only after parsing its entire payload. The
        # data bytes are preserved, with canonical SSE line framing for Codex.
        if self.hold_tools:
            self.deferred_bytes += len(data) + 8
            if self.deferred_bytes > MAX_BYTES:
                raise _error("limit", "event")
            self.deferred.append((data, event_name))
        else:
            self.ready.append((data, event_name))

    @staticmethod
    def _decode_event(data, event_name):
        if data == b"[DONE]":
            raise _error("missing_terminal", "event")
        try:
            event = strict_json(data.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError):
            raise _error("json", "event", "") from None
        kind = event.get("type") if type(event) is dict else None
        if type(kind) is not str or event_name is not None and event_name != kind:
            raise _error("event_type", "type", kind)
        return kind, event

    def inspect_after_denial(self, data, event_name):
        """Classify a terminal in already-read bytes without granting authority."""
        if self.observed_terminal is not None:
            return
        try:
            kind, _ = self._decode_event(data, event_name)
        except D1ProtocolError:
            return
        if kind in _TERMINALS:
            self.observed_terminal = kind

    def _item(self, kind, event):
        raw = event.get("item")
        if self.response_id is None or type(raw) is not dict:
            raise _error("event_shape", "response", raw)
        index = event.get("output_index")
        if index is None:
            index = len(self.done)
        if index >= MAX_ITEMS or index in self.done:
            raise _error("item_index", "output_index", index)
        if kind == "response.output_item.added":
            # Added items can have incomplete arguments. They carry no grant.
            # Limit the progress channel to the D1 item families.
            if raw.get("type") not in ("message", "reasoning", "function_call"):
                self.post.content.provider_item(raw)
            if index in self.added or type(raw.get("type")) is not str:
                raise _error("item_index", "output_index", index)
            self.added[index] = raw
            return
        added = self.added.pop(index, {})
        for name in ("type", "call_id", "name", "role"):
            old = added.get(name)
            if old not in (None, "") and raw.get(name) != old:
                raise _error("item_identity", name, raw.get(name))
        added_id = added.get("id")
        if added_id not in (None, ""):
            if raw.get("id") in (None, ""):
                if raw.get("type") == "reasoning" and raw.get("encrypted_content") is not None:
                    raise _error("item_identity", "id", raw.get("id"))
                raw = {**raw, "id": added_id}
            elif raw["id"] != added_id:
                raise _error("item_identity", "id", raw.get("id"))
        item = self.post.content.provider_item(raw)
        if event.get("item_id") is not None and event["item_id"] != item.item_id:
            raise _error("item_identity", "item_id", event["item_id"])
        if event.get("call_id") is not None and event["call_id"] != item.call_id:
            raise _error("item_identity", "call_id", event["call_id"])
        self.done[index] = (item, _replay_data(raw))
        self.items.append(item)
        self.hold_tools |= item.kind == "function_call"
        self.requested_tool |= self.hold_tools

    def _finish(self, kind, response):
        if kind == "response.completed":
            if (self.response_id is None or response.get("id") != self.response_id
                    or response.get("model") != self.model or response.get("status") not in (None, "completed")
                    or self.added):
                raise _error("terminal_identity", "response", response)
            end_turn = response.get("end_turn")
            if end_turn is not None and type(end_turn) is not bool:
                raise _error("terminal_shape", "end_turn", end_turn)
            _check_terminal_usage(response)
            if set(self.done) != set(range(len(self.done))):
                raise _error("item_index", "output_index")
            if (any(item.reasoning_ciphertext is not None for item in self.items)
                    and tuple(self.done) != tuple(range(len(self.done)))):
                raise _error("item_index", "output_index")
            output = response.get("output")
            if "output" in response and not self._matches_output(output):
                raise _error("terminal_output", "output", output)
            self.continue_without_tools = end_turn is False
            self.ready.extend(self.deferred)
        self.deferred.clear()
        self.hold_tools = False
        self.terminal = kind

    def _matches_output(self, output):
        if type(output) is not list or len(output) != len(self.done):
            return False
        for index, raw in enumerate(output):
            source, replay_data = self.done[index]
            snapshot = self.post.content.provider_item(raw)
            if (source.item_id != snapshot.item_id or not source.matches(snapshot)
                    or json_identity(replay_data) != json_identity(_replay_data(raw))):
                return False
        return True

    def seal(self):
        if self.terminal == "response.completed":
            self.post.content.response_completed(
                tuple(self.items), ordinal=self.post.ordinal, continue_without_tools=self.continue_without_tools,
                post=self.post, response_id=self.response_id,
            )

    def drain(self):
        frames, self.ready = self.ready, []
        return frames

    def require_within_limit(self):
        if self.inspection_limited:
            raise _error("limit", "event")

    def require_terminal(self):
        if self.terminal is None:
            raise _error("missing_terminal", "event")
