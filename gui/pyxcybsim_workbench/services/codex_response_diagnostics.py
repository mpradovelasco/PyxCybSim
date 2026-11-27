"""Content-free diagnostics for one installed-pilot Responses request."""

from hashlib import sha256
from re import compile as compile_pattern, fullmatch
from secrets import token_hex
from time import monotonic

from .codex_response_protocol import strict_json


# Bound inspection independently of the streaming transport. Large nonterminal
# events are still delivered byte-for-byte to the runtime.
MAX_EVENT = 512 * 1024
MAX_STREAM = 64 * 1024 * 1024
MAX_SECONDS = 210
NEWLINE = compile_pattern(b"\r\n|[\r\n]")
TERMINALS = ("response.completed", "response.failed", "response.incomplete", "error")
OUTPUT_EVENTS = frozenset((
    "response.output_item.added", "response.output_item.done", "response.output_text.delta",
    "response.output_text.done", "response.content_part.added", "response.content_part.done",
    "response.function_call_arguments.delta", "response.function_call_arguments.done",
    "response.custom_tool_call_input.delta", "response.custom_tool_call_input.done",
    "response.reasoning_summary_text.delta", "response.reasoning_summary_text.done",
    "response.reasoning_summary_part.added", "response.reasoning_summary_part.done",
    "response.reasoning_text.delta", "response.reasoning_text.done",
    "response.refusal.delta", "response.refusal.done",
))
SSE_EVENT_TYPES = OUTPUT_EVENTS | frozenset((*TERMINALS, "response.created", "response.in_progress"))
ERROR_CODES = frozenset((
    "model_not_found", "invalid_model", "invalid_request_error", "invalid_api_key",
    "authentication_error", "permission_denied", "insufficient_scope", "insufficient_quota",
    "subscription_sharing_usage_limit_exceeded", "subscription_sharing_usage_unavailable",
    "rate_limit_exceeded", "server_error", "overloaded", "unsupported_parameter",
    "context_length_exceeded", "content_filter", "max_output_tokens",
))
PARAMS = frozenset((
    "model", "tools", "input", "reasoning", "store", "stream", "previous_response_id",
    "background", "conversation", "max_output_tokens", "max_tool_calls", "metadata", "moderation",
    "multi_agent", "prompt", "prompt_cache_retention", "safety_identifier", "temperature",
    "top_logprobs", "top_p", "truncation", "user", "client_metadata", "prompt_cache_key", "additional_tools",
))


def error_param(value):
    param = value.get("param") if isinstance(value, dict) else None
    if isinstance(param, str):
        field = param.split(".", 1)[0].split("[", 1)[0]
        if field in PARAMS:
            return field
    return None


def error_code(value):
    if isinstance(value, dict):
        for name in ("code", "type", "reason"):
            field = value.get(name)
            if isinstance(field, str) and field in ERROR_CODES:
                return field
    return "unclassified"


def response_headers(headers):
    types = headers.get_all("Content-Type") or []
    mime = types[0].split(";", 1)[0].strip().lower() if len(types) == 1 else ""
    if mime not in ("text/event-stream", "application/json", "text/html"):
        mime = "other" if types else "missing"
    encodings = headers.get_all("Content-Encoding") or []
    encoding = encodings[0].strip().lower() if len(encodings) == 1 else "other"
    if not encodings:
        encoding = "identity"
    elif encoding not in ("identity", "gzip", "deflate", "br", "zstd"):
        encoding = "other"
    return mime, encoding


class RequestTrace:
    def __init__(self, reporter):
        self.reporter = reporter
        self.started = monotonic()
        self.ref = token_hex(8)
        self.ordinal = None
        self.tool_intent = False
        self.stage = "admission"
        self.reason = "not_forwarded"
        self.status = None
        self.terminal = None
        self.provider_terminal = None
        self.accepted_terminal = None
        self.last_event = None
        self.model = None
        self.events = self.bytes = 0
        self.function_items_delivered = 0
        self.malformed = 0
        self.inspection_limited = False
        self.observed_created = self.observed_in_progress = self.observed_output = False
        self.unknown_events = 0
        self.upstream_connected = self.upstream_write_started = self.upstream_write_completed = self.upstream_headers = False
        self.upstream_tls_verified = False
        self.downstream_headers_written = False
        self.created_identity = None
        self.id_match = None

    def emit(self, check, **facts):
        if self.reporter is not None:
            if self.ordinal is not None:
                facts.update(request_ordinal=self.ordinal, turn_ordinal=1)
            self.reporter(check, request_ref=self.ref, elapsed_ms=int((monotonic() - self.started) * 1000),
                          **facts)

    def finish(self):
        self.emit("relay-finished", stage=self.stage, reason=self.reason, status=self.status,
                  terminal=self.terminal, provider_terminal=self.provider_terminal,
                  accepted_terminal=self.accepted_terminal, last_event=self.last_event,
                  sse_events=self.events, sse_bytes=self.bytes,
                  function_items_delivered=self.function_items_delivered,
                  malformed_events=self.malformed, inspection_limited=self.inspection_limited,
                  observed_created=self.observed_created, observed_in_progress=self.observed_in_progress,
                  observed_output=self.observed_output, unknown_events=self.unknown_events, id_match=self.id_match,
                  upstream_connected=self.upstream_connected,
                  upstream_tls_verified=self.upstream_tls_verified,
                  upstream_write_started=self.upstream_write_started,
                  upstream_write_completed=self.upstream_write_completed, upstream_headers=self.upstream_headers,
                  downstream_headers_written=self.downstream_headers_written)

    @staticmethod
    def response_identity(response):
        value = response.get("id")
        if isinstance(value, str) and 0 < len(value) <= 512:
            return sha256(value.encode("utf-8", errors="surrogatepass")).digest()
        return None

    def observe(self, data, event_name):
        self.events += 1
        try:
            if data == b"[DONE]":
                return
            event = strict_json(data.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError):
            self.malformed += 1
            return
        if not isinstance(event, dict):
            self.malformed += 1
            return
        kind = event.get("type")
        self.last_event = kind if isinstance(kind, str) and kind in SSE_EVENT_TYPES else "other"
        if not isinstance(kind, str) or (event_name is not None and kind != event_name):
            self.malformed += 1
            return
        response = event.get("response")
        if kind not in TERMINALS:
            if kind == "response.created" and isinstance(response, dict):
                self.observed_created = True
                identity = self.response_identity(response)
                if identity is not None:
                    if self.created_identity is not None and self.created_identity != identity:
                        self.id_match = False
                    self.created_identity = identity
            elif kind == "response.in_progress":
                self.observed_in_progress = True
            elif kind in OUTPUT_EVENTS:
                self.observed_output = True
                item = event.get("item")
                if kind == "response.output_item.done" and isinstance(item, dict) and item.get("type") == "function_call":
                    self.function_items_delivered += 1
            else:
                self.unknown_events += 1
            return
        if ((kind != "error" and not isinstance(response, dict))
                or self.terminal is not None):
            self.malformed += 1
            return
        response = response if isinstance(response, dict) else {}
        identity = self.response_identity(response)
        if kind == "response.completed" and identity is None:
            self.malformed += 1
            return
        if identity is not None and self.created_identity is not None and self.id_match is not False:
            self.id_match = identity == self.created_identity
        if self.id_match is False:
            self.malformed += 1
            return
        model = response.get("model")
        # Only a model explicitly requested by the host or its dated version
        # may enter an audit record. Do not preserve arbitrary wire strings.
        confirmed = None
        if isinstance(model, str) and self.model is not None:
            if model == self.model or (model.startswith(self.model + "-")
                                       and fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", model[len(self.model) + 1:])):
                confirmed = model
        self.terminal = kind
        facts = {"model": confirmed}
        if kind == "error":
            facts["code"] = error_code(event.get("error"))
            facts["param"] = error_param(event.get("error")) or error_param(event)
            if facts["code"] == "unclassified":
                facts["code"] = error_code(event)
        elif kind == "response.failed":
            facts["code"] = error_code(response.get("error"))
            facts["param"] = error_param(response.get("error"))
        elif kind == "response.incomplete":
            facts["code"] = error_code(response.get("incomplete_details"))
        self.emit(kind, **facts)


class StreamObserver:
    """Read SSE framing incrementally without delaying bytes destined for Codex."""

    def __init__(self, trace, *, observe=None, wire_positions=False):
        self.trace = trace
        self.observe = trace.observe if observe is None else observe
        self.wire_positions = wire_positions
        self.bytes_read = self.frame_start = 0
        self.line = bytearray()
        self.data = bytearray()
        self.event_name = None
        self.skip_line = self.skip_event = self.skip_lf = False
        self.first = True

    def feed(self, chunk):
        offset = self.bytes_read
        self.bytes_read += len(chunk)
        start = 0
        if self.skip_lf and chunk.startswith(b"\n"):
            start = 1
            if self.frame_start == offset:
                self.frame_start += 1
        self.skip_lf = False
        for match in NEWLINE.finditer(chunk, start):
            self.add_line_bytes(chunk[start:match.start()])
            self.end_line(offset + match.end())
            start = match.end()
            self.skip_lf = start == len(chunk) and chunk[-1] == 13
        self.add_line_bytes(chunk[start:])

    def add_line_bytes(self, part):
        if self.skip_line:
            return
        if len(self.line) + len(part) > MAX_EVENT:
            self.trace.inspection_limited = self.skip_line = self.skip_event = True
            self.line.clear()
        else:
            self.line.extend(part)

    def end_line(self, position):
        line, self.line = self.line, bytearray()
        if self.skip_line:
            self.skip_line = False
            return
        if self.first:
            self.first = False
            line = line.removeprefix(b"\xef\xbb\xbf")
        if not line:
            if not self.skip_event and self.data:
                if self.wire_positions:
                    self.observe(self.data[:-1], self.event_name, self.frame_start, position)
                else:
                    self.observe(self.data[:-1], self.event_name)
            self.frame_start = position
            self.data.clear()
            self.skip_event = False
            self.event_name = None
            return
        if self.skip_event:
            return
        field, _, value = line.partition(b":")
        if value.startswith(b" "):
            value = value[1:]
        if field == b"event":
            self.event_name = None
            if value and value != b"message":
                self.event_name = value.decode("utf-8", errors="replace")
        elif field == b"data":
            if len(self.data) + len(value) + 1 > MAX_EVENT:
                self.trace.inspection_limited = self.skip_event = True
                self.data.clear()
            else:
                self.data.extend(value)
                self.data.append(10)

    def incomplete(self):
        return bool(self.line or self.data or self.skip_line or self.skip_event or self.event_name)


class _FirstEvent:
    def __init__(self):
        self.accepted = None
        self.inspection_limited = False

    def observe(self, data, event_name):
        if self.accepted is None:
            candidate = RequestTrace(None)
            candidate.observe(data, event_name)
            self.accepted = not candidate.malformed and bool(candidate.created_identity or candidate.terminal)


def probe_sse_start(response):
    """Buffer a bounded prefix and require a recognized first SSE event."""
    first = _FirstEvent()
    observer = StreamObserver(first)
    prefix = bytearray()
    deadline = monotonic() + MAX_SECONDS
    while len(prefix) < MAX_EVENT and monotonic() < deadline:
        chunk = response.read1(min(16384, MAX_EVENT - len(prefix)))
        if not chunk:
            return bytes(prefix), "unrecognized" if prefix else "empty"
        prefix.extend(chunk)
        observer.feed(chunk)
        if first.accepted is not None:
            return bytes(prefix), "sse" if first.accepted else "unrecognized"
    return bytes(prefix), "limit"
