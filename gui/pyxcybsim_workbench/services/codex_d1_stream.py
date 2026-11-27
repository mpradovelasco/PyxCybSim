"""Attest a Responses sample before releasing any of its tool calls to Codex."""

from decimal import Decimal

from .codex_d1_content import MAX_BYTES, MAX_ITEMS
from .codex_response_protocol import (
    CONTRACT, INTERNAL_ATTRIBUTION, D1ProtocolError, decode_item, json_identity, protocol_json, strict_json,
)


_TERMINALS = {"response.completed", "response.failed", "response.incomplete", "error"}
_ITEM_EVENTS = {"response.output_item.added", "response.output_item.done"}
_TEXT_EVENTS = {"response.output_text.delta", "response.output_text.done"}
_ARGUMENT_EVENTS = {
    "response.function_call_arguments.delta": "delta",
    "response.function_call_arguments.done": "arguments",
}
_UNSUPPORTED_TOOL_EVENTS = {"response.custom_tool_call_input.delta", "response.custom_tool_call_input.done"}
_STRING_FIELDS = ("item_id", "call_id", "delta", "text", "response_id")
_INDEX_FIELDS = ("summary_index", "content_index", "output_index", "sequence_number")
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
        if units is not None and type(units) not in (int, float, Decimal):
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


def _replay_data(item):
    # These values may be absent from the permitted wire projection. They
    # still distinguish two different observations of the same output item.
    view = item.codex_item
    if item.kind == "reasoning":
        return view.get("encrypted_content"), view.get("content") or []
    if item.kind == "function_call":
        return view["arguments"], view.get("encrypted_content")
    return (view.get("encrypted_content"),)


def _is_function_call(item):
    return type(item) is dict and item.get("type") == "function_call"


class D1ResponseStream:
    """Separate protocol evidence from the diagnostic observer of its delivery."""

    def __init__(self, post, model, *, report=None):
        self.post = post
        self.model = model
        self.report = report
        self.ready = []
        self.deferred = []
        self.retained_from = None
        self.hold_tools = False
        self.hold_text = False
        self.requested_tool = False
        self.response_id = None
        self.terminal = None
        self.observed_terminal = None
        self.continue_without_tools = False
        self.added = {}
        self.done = {}
        self.argument_updates = {}
        self.text_updates = {}
        self.active_index = None
        self.items = []
        self.inspection_limited = False

    def observe(self, data, event_name, start, end):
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

        changed = False
        if kind in _ITEM_EVENTS:
            replacement = self._item(kind, event)
            if json_identity(replacement) != json_identity(event["item"]):
                event["item"] = replacement
                changed = True
        elif _is_function_call(event.get("item")):
            raise _error("event_shape", "response", event["item"])
        elif kind in _ARGUMENT_EVENTS:
            self._arguments(kind, event)
        elif kind in _TEXT_EVENTS:
            self._text(kind, event)
        elif kind in _UNSUPPORTED_TOOL_EVENTS:
            self.requested_tool = True
            raise D1ProtocolError("siwc_d1_content_tool_unsupported", "provider_item", "unsupported_tool", "type", kind)
        snapshot = response.get("output")
        if kind != "response.completed" and snapshot is not None:
            # Codex can include incomplete output in its error. Only inert
            # item families can appear in a snapshot without a seal.
            if type(snapshot) is not list:
                raise _error("event_shape", "output", snapshot)
            visible = [decode_item(item, origin="provider_item", partial=True).codex_item
                       for item in snapshot if type(item) is dict and item.get("type") in ("message", "reasoning")]
            if json_identity(visible) != json_identity(snapshot):
                response["output"] = visible
                changed = True
        if self.retained_from is None and (self.hold_tools or self.hold_text or kind == "response.completed"):
            self.retained_from = start
        self.require_within_limit(end)
        if kind in _TERMINALS:
            changed |= self._finish(kind, response)

        hold = self.hold_tools or self.hold_text or kind == "response.completed"
        if changed:
            data = protocol_json(event, ensure_ascii=False).encode("utf-8")
        (self.deferred if hold else self.ready).append((data, event_name))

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

    def _interpret_item(self, raw, index, phase):
        decoded = operation_validated = False
        try:
            item = decode_item(raw, origin="provider_item", partial=phase == "added")
            decoded = True
            if phase != "added":
                self.post.content.authorize_provider_item(item)
                operation_validated = True
            return item
        finally:
            if self.report is not None and _is_function_call(raw):
                metadata_present = INTERNAL_ATTRIBUTION in raw
                self.report("d1-function-item", contract=CONTRACT, direction="provider_in",
                            item_family="function_call", item_position=index, item_phase=phase,
                            decoded=decoded, operation_validated=operation_validated,
                            metadata_present=metadata_present, metadata_projected=decoded and metadata_present)

    def _item(self, kind, event):
        raw = event.get("item")
        if self.response_id is None or type(raw) is not dict:
            raise _error("event_shape", "response", raw)
        index = event.get("output_index")
        if index is None:
            index = len(self.done)
        if index >= MAX_ITEMS or index in self.done:
            raise _error("item_index", "output_index", index)
        function = _is_function_call(raw)
        if function:
            self.hold_tools = self.requested_tool = True
        if kind == "response.output_item.added":
            if index in self.added or type(raw.get("type")) is not str:
                raise _error("item_index", "output_index", index)
            item = self._interpret_item(raw, index, "added")
            if item.kind == "function_call_output":
                self.post.content.authorize_provider_item(item)
            self._item_reference(event, item)
            self.added[index] = item.codex_item
            if not function:
                self.active_index = index
            return item.codex_item
        added = self.added.pop(index, {})
        for name in ("type", "call_id", "name", "role", "phase"):
            old = added.get(name)
            if old not in (None, "") and raw.get(name) != old:
                raise _error("item_identity", name, raw.get(name))
        added_id = added.get("id")
        if added_id not in (None, ""):
            if raw.get("id") in (None, ""):
                if function or raw.get("type") == "reasoning" and raw.get("encrypted_content") is not None:
                    raise _error("item_identity", "id", raw.get("id"))
                raw = {**raw, "id": added_id}
            elif raw["id"] != added_id:
                raise _error("item_identity", "id", raw.get("id"))
        item = self._interpret_item(raw, index, "done")
        self._item_reference(event, item)
        self.active_index = None
        if item.kind == "message":
            self._match_text(added.get("content", []), item.wire["content"], self.text_updates.pop(index, {}))
        if function and added:
            prefix, final = self.argument_updates.pop(index, (added["arguments"], None))
            arguments = item.wire["arguments"]
            if not arguments.startswith(prefix) or final is not None and final != arguments:
                raise _error("item_arguments", "arguments", arguments)
        self.done[index] = item
        self.items.append(item)
        return item.codex_item

    @staticmethod
    def _item_reference(event, item):
        if event.get("item_id") is not None and event["item_id"] != item.item_id:
            raise _error("item_identity", "item_id", event["item_id"])
        if event.get("call_id") is not None and event["call_id"] != item.call_id:
            raise _error("item_identity", "call_id", event["call_id"])

    def _arguments(self, kind, event):
        index = event.get("output_index")
        added = self.added.get(index)
        if (not _is_function_call(added) or not added.get("id") or added["id"] != event.get("item_id")
                or event.get("call_id") not in (None, added["call_id"])):
            raise _error("item_identity", "item_id", event.get("item_id"))
        if event.get("name") not in (None, added["name"]):
            raise _error("item_identity", "name", event.get("name"))
        field = _ARGUMENT_EVENTS[kind]
        value = event.get(field)
        prefix, final = self.argument_updates.get(index, (added["arguments"], None))
        if type(value) is not str or len(value) > 8192 or final is not None:
            raise _error("item_arguments", field, value)
        if field == "delta":
            prefix += value
            if len(prefix) > 8192:
                raise _error("item_arguments", field, value)
        else:
            if not value.startswith(prefix):
                raise _error("item_arguments", field, value)
            final = value
        self.argument_updates[index] = (prefix, final)

    def _text(self, kind, event):
        index = event.get("output_index")
        if index is None:
            index = self.active_index
        added = self.added.get(index)
        part = event.get("content_index")
        if part is None:
            part = 0
        if (index != self.active_index or added is None or added["type"] != "message"
                or event.get("item_id") not in (None, added.get("id")) or type(part) is not int or part >= MAX_ITEMS):
            raise _error("item_text", "item_id")
        parts = self.text_updates.setdefault(index, {})
        if parts and part < next(reversed(parts)):
            raise _error("item_text", "content_index")
        blocks = added["content"]
        seed = blocks[part]["text"] if part < len(blocks) else ""
        chunks, finished = parts.get(part, ([seed], None))
        if kind == "response.output_text.delta":
            delta = event.get("delta")
            if type(delta) is not str or finished is not None:
                raise _error("item_text", "delta")
            chunks.append(delta)
        else:
            finished_text = event.get("text")
            if (type(finished_text) is not str or finished is not None
                    or part in parts and finished_text != "".join(chunks) or not finished_text.startswith(seed)):
                raise _error("item_text", "text")
            finished = finished_text
        parts[part] = chunks, finished
        self.hold_text = True

    @staticmethod
    def _match_text(before, after, parts):
        if len(before) > len(after) or any(
            not finished["text"].startswith(part["text"]) for part, finished in zip(before, after)
        ):
            raise _error("item_text", "text")
        for part, (chunks, finished) in parts.items():
            if part >= len(after) or after[part]["text"] != (finished if finished is not None else "".join(chunks)):
                raise _error("item_text", "text")
        # Codex renders a flat stream, with all added text seeded first.
        deltas = [text for chunks, _ in parts.values() for text in chunks[1:]]
        if deltas:
            streamed = "".join(part["text"] for part in before) + "".join(deltas)
            if streamed != "".join(part["text"] for part in after):
                raise _error("item_text", "text")

    def _finish(self, kind, response):
        changed = False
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
            if "output" in response:
                changed = self._check_output(response["output"])
            self.continue_without_tools = end_turn is False
        else:
            self.deferred.clear()
            self.hold_tools = False
            self.hold_text = False
        self.terminal = kind
        return changed

    def _check_output(self, output):
        if type(output) is not list or len(output) != len(self.done):
            raise _error("terminal_output", "output", output)
        changed = False
        for index, raw in enumerate(output):
            source = self.done[index]
            snapshot = self._interpret_item(raw, index, "terminal")
            if (source.item_id != snapshot.item_id or not source.matches(snapshot)
                    or json_identity(_replay_data(source)) != json_identity(_replay_data(snapshot))):
                raise _error("terminal_output", "output", output)
            if json_identity(snapshot.codex_item) != json_identity(raw):
                output[index] = snapshot.codex_item
                changed = True
        return changed

    def seal(self):
        if self.terminal == "response.completed":
            self.post.content.response_completed(
                tuple(self.items), ordinal=self.post.ordinal, continue_without_tools=self.continue_without_tools,
                post=self.post, response_id=self.response_id,
            )
            self.ready.extend(self.deferred)
            self.deferred.clear()

    def drain(self):
        frames, self.ready = self.ready, []
        return frames

    def require_within_limit(self, position=None):
        if (self.inspection_limited or
                position is not None and self.retained_from is not None and position - self.retained_from > MAX_BYTES):
            raise _error("limit", "event")

    def require_terminal(self):
        if self.terminal is None:
            raise _error("missing_terminal", "event")
