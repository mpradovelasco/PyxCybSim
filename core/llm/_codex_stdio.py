"""Bounded JSONL transport for a single app-server controller."""

from __future__ import annotations

import json
import time
from collections import deque
from concurrent.futures import Future
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from queue import Empty, Full, Queue
from threading import Condition, Lock, Thread
from typing import BinaryIO

from ._codex_frames import (
    MAX_FRAME, Disconnected, Notice, ProtocolError, Reply, ResponseError, ServerRequest, decode_frame,
)

MAX_BUFFERED = 64
MAX_PENDING = 16
MAX_BUFFERED_BYTES = 8 * 1024 * 1024
MAX_BACKPRESSURE = 10
TOOL_CALLBACK_BUDGET = 90
_TEXT_METHOD = "item/agentMessage/delta"
_TEXT_IDS = ("threadId", "turnId", "itemId")
_METERED_METHODS = frozenset({
    _TEXT_METHOD, "item/started", "item/completed", "turn/started", "turn/completed",
    "error", "model/rerouted", "item/tool/call", "item/commandExecution/requestApproval",
    "item/fileChange/requestApproval", "command/exec/outputDelta", "item/commandExecution/outputDelta",
    "item/fileChange/outputDelta", "item/reasoning/summaryTextDelta", "item/reasoning/textDelta",
    "thread/tokenUsage/updated", "account/login/completed",
})
FLOW_FAILURES = frozenset({
    "stdio_backpressure_deadline", "stdio_notification_overflow", "stdio_eof", "stdio_closed",
    "duplicate_pending_response", "unclassified",
})


@dataclass
class _Frame:
    message: Reply | Notice | ServerRequest
    size: int
    at: float = field(default_factory=time.monotonic)
    pieces: list[str] | None = None

    def append(self, frame):
        first, next_message = self.message, frame.message
        if (self.size + frame.size > MAX_FRAME
                or not isinstance(first, Notice) or not isinstance(next_message, Notice)
                or first.method != _TEXT_METHOD or next_message.method != _TEXT_METHOD):
            return False
        a, b = first.params, next_message.params
        if not (type(a) is dict and type(b) is dict and a.keys() == b.keys() == {*_TEXT_IDS, "delta"}
                and type(a["delta"]) is str and type(b["delta"]) is str
                and all(type(a[key]) is str and a[key] and a[key] == b[key] for key in _TEXT_IDS)):
            return False
        if self.pieces is None:
            self.pieces = [a["delta"]]
        self.pieces.extend(frame.pieces if frame.pieces is not None else (b["delta"],))
        self.size += frame.size
        return True

    def unpack(self):
        if self.pieces is None:
            return self.message
        return Notice(_TEXT_METHOD, {**self.message.params, "delta": "".join(self.pieces)})


class _FrameBuffer:
    """FIFO for accepted frames with bounded batching and an out-of-band EOF."""

    def __init__(self):
        self._changed = Condition()
        self._frames = deque()
        self._bytes = 0
        self._ended = False
        self._closed = False
        self._merge = False
        self._consumer_ready_by = 0.0
        self._peak_depth = self._peak_bytes = self._merged = self._terminal_enqueued = 0
        self._waits = 0
        self._wait_seconds = self._max_delay = 0.0

    def put(self, frame, *, timeout):
        started = time.monotonic()
        waited = False
        try:
            with self._changed:
                while not (self._ended or self._closed):
                    within_bytes = self._bytes + frame.size <= MAX_BUFFERED_BYTES
                    if within_bytes:
                        if self._merge and self._frames and self._frames[-1].append(frame):
                            self._merged += 1
                            break
                        if len(self._frames) < MAX_BUFFERED:
                            self._frames.append(frame)
                            self._merge = True
                            break
                    remaining = max(started, self._consumer_ready_by) + timeout - time.monotonic()
                    if remaining <= 0:
                        raise Full
                    if not waited:
                        self._waits += 1
                        waited = True
                    self._changed.wait(remaining)
                else:
                    return False
                self._bytes += frame.size
                if isinstance(frame.message, Notice) and frame.message.method == "turn/completed":
                    self._terminal_enqueued += 1
                self._peak_depth = max(self._peak_depth, len(self._frames))
                self._peak_bytes = max(self._peak_bytes, self._bytes)
                self._changed.notify_all()
                return True
        finally:
            if waited:
                with self._changed:
                    self._wait_seconds += time.monotonic() - started

    def get(self, timeout):
        with self._changed:
            if not self._changed.wait_for(lambda: self._frames or self._ended or self._closed, timeout):
                raise Empty
            if self._closed or not self._frames:
                raise Disconnected("stdio_closed" if self._closed else "stdio_eof")
            frame = self._frames.popleft()
            self._bytes -= frame.size
            self._max_delay = max(self._max_delay, time.monotonic() - frame.at)
            self._changed.notify_all()
            return frame

    def barrier(self):
        with self._changed:
            self._merge = False

    @contextmanager
    def servicing_tool(self, started):
        # The serial controller services the tool independently of this pipe.
        # Preserve the queued traffic across its authorized service window.
        with self._changed:
            self._consumer_ready_by = started + TOOL_CALLBACK_BUDGET
            self._changed.notify_all()
        try:
            yield
        finally:
            with self._changed:
                self._consumer_ready_by = time.monotonic()
                self._changed.notify_all()

    def finish(self, *, close=False):
        with self._changed:
            self._ended = True
            if close:
                self._closed = True
                self._frames.clear()
                self._bytes = 0
            self._changed.notify_all()

    def qsize(self):
        with self._changed:
            return len(self._frames)

    def metrics(self):
        with self._changed:
            return {
                "depth": len(self._frames), "bytes": self._bytes, "peak_depth": self._peak_depth,
                "peak_bytes": self._peak_bytes, "merged": self._merged, "producer_waits": self._waits,
                "producer_wait_ms": round(self._wait_seconds * 1000), "max_age_ms": round(self._max_delay * 1000),
                "terminal_enqueued": self._terminal_enqueued,
            }


class StdioRpc:
    """One host controller, with I/O threads so response deadlines stay bounded."""

    def __init__(self, reader: BinaryIO, writer: BinaryIO, *, on_server_request=None, consume_notice=None):
        self._reader, self._writer = reader, writer
        self._on_server_request = on_server_request
        self._consume_notice = consume_notice
        self._incoming = _FrameBuffer()
        self._outgoing = Queue(maxsize=MAX_PENDING)
        self._pending = set()
        self._replies = {}
        self._server_replies = {}
        self._notices = _FrameBuffer()
        self._finished_turns = set()
        self._next_id = 1
        self._failure = None
        self._closed = False
        self.late_replies = 0
        self._meter = Lock()
        self._read_counts = {}
        self._read_bytes = self._terminal_taken = 0
        self._first_read = self._last_read = None
        self._server_ms = 0
        self._threads = (Thread(target=self._read, name="a1-codex-read", daemon=True),
                         Thread(target=self._write, name="a1-codex-write", daemon=True))
        for thread in self._threads:
            thread.start()

    def _read(self):
        try:
            while not self._closed:
                raw = self._reader.readline(MAX_FRAME + 1)
                if not raw:
                    return
                message = decode_frame(raw, allow_requests=self._on_server_request is not None)
                at = time.monotonic()
                category = ("rpc_reply" if isinstance(message, Reply) else
                            message.method if message.method in _METERED_METHODS else
                            "other_request" if isinstance(message, ServerRequest) else "other_notice")
                with self._meter:
                    self._read_counts[category] = self._read_counts.get(category, 0) + 1
                    self._read_bytes += len(raw)
                    if self._first_read is None:
                        self._first_read = at
                    self._last_read = at
                self._incoming.put(_Frame(message, len(raw), at), timeout=MAX_BACKPRESSURE)
        except (OSError, ValueError):
            self._failure = Disconnected("stdio_read_failed")
        except ProtocolError as exc:
            self._failure = exc
        except Full:
            self._failure = ProtocolError("stdio_backpressure_deadline")
        finally:
            self._incoming.finish()

    def _write(self):
        while not self._closed:
            try:
                frame = self._outgoing.get(timeout=0.05)
            except Empty:
                continue
            try:
                self._writer.write(frame)
                self._writer.flush()
            except (OSError, ValueError):
                self._failure = Disconnected("stdio_write_failed")
                return

    def _enqueue(self, message):
        if self._closed:
            raise Disconnected("stdio_closed")
        if self._failure is not None:
            raise self._failure
        frame = json.dumps(message, allow_nan=False, separators=(",", ":")).encode("ascii") + b"\n"
        if len(frame) > MAX_FRAME:
            raise ProtocolError("stdio_outgoing_frame_limit")
        try:
            self._outgoing.put_nowait(frame)
        except Full:
            raise ProtocolError("stdio_outgoing_overflow") from None

    def request(self, method: str, params: dict | None = None) -> int:
        if len(self._pending) >= MAX_PENDING:
            raise ProtocolError("stdio_pending_limit")
        request_id = self._next_id
        self._next_id += 1
        self._enqueue({"id": request_id, "method": method, **({} if params is None else {"params": params})})
        self._pending.add(request_id)
        return request_id

    def initialized(self):
        self._enqueue({"method": "initialized"})

    def _receive(self, deadline, *, on_poll=None):
        while not self._closed:
            if self._failure is not None:
                raise self._failure
            for request_id, (_, _, future) in tuple(self._server_replies.items()):
                if future.done():
                    del self._server_replies[request_id]
                    if not future.cancelled():
                        self._enqueue({"id": request_id, "result": future.result()})
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise TimeoutError("stdio_response_deadline")
            try:
                frame = self._incoming.get(timeout=min(timeout, 0.05))
            except Empty:
                if on_poll is not None:
                    on_poll()
                continue
            except Disconnected as exc:
                if self._failure is not None:
                    raise self._failure
                self._failure = exc
                raise
            message = frame.message
            if isinstance(message, Reply):
                self._notices.barrier()
                if message.request_id not in self._pending:
                    self.late_replies += 1
                elif message.request_id in self._replies:
                    self._failure = ProtocolError("duplicate_pending_response")
                    raise self._failure
                else:
                    self._replies[message.request_id] = message
            elif isinstance(message, ServerRequest):
                self._notices.barrier()
                if message.request_id in self._server_replies:
                    raise ProtocolError("duplicate_server_request")
                started = time.monotonic()
                service = (self._incoming.servicing_tool(started)
                           if message.method == "item/tool/call" else nullcontext())
                try:
                    with service:
                        result = self._on_server_request(message)
                finally:
                    with self._meter:
                        self._server_ms = max(self._server_ms, round((time.monotonic() - started) * 1000))
                if isinstance(result, Future):
                    if len(self._server_replies) >= MAX_PENDING:
                        result.cancel()
                        raise ProtocolError("stdio_server_request_overflow")
                    params = message.params or {}
                    self._server_replies[message.request_id] = params.get("threadId"), params.get("turnId"), result
                    return
                if result is None:
                    payload = {"error": {"code": -32601, "message": "Unsupported server request"}}
                else:
                    payload = {"result": result}
                self._enqueue({"id": message.request_id, **payload})
            else:
                self._expire_server_requests(message)
                if self._consume_notice is not None and self._consume_notice(message):
                    return
                try:
                    self._notices.put(frame, timeout=0)
                except Full:
                    self._failure = ProtocolError("stdio_notification_overflow")
                    raise self._failure from None
            return
        raise Disconnected("stdio_closed")

    def _expire_server_requests(self, notice):
        if not self._server_replies:
            return
        params = notice.params or {}
        if notice.method == "serverRequest/resolved":
            ids = (params.get("requestId"),)
        elif notice.method == "turn/completed" and isinstance(params.get("turn"), dict):
            identity = params.get("threadId"), params["turn"].get("id")
            ids = tuple(key for key, pending in self._server_replies.items() if pending[:2] == identity)
        else:
            return
        for key in ids:
            if type(key) not in (str, int):
                continue
            pending = self._server_replies.get(key)
            if pending is not None and pending[0] == params.get("threadId"):
                del self._server_replies[key]
                pending[2].cancel()

    def response(self, request_id, timeout, *, on_notice=None, on_poll=None):
        if request_id not in self._pending:
            raise ProtocolError("response_not_pending")
        deadline = time.monotonic() + timeout
        try:
            while request_id not in self._replies:
                if on_notice is not None:
                    while self._notices.qsize():
                        on_notice(self._pop_notice())
                if on_poll is not None:
                    on_poll()
                self._receive(deadline, on_poll=on_poll)
            reply = self._replies.pop(request_id)
            if reply.error is not None:
                raise ResponseError(reply.error, reply.detail)
            return reply.result
        finally:
            self.abandon_response(request_id)

    def abandon_response(self, request_id):
        self._pending.discard(request_id)
        self._replies.pop(request_id, None)

    def response_ready(self, request_id):
        return request_id in self._replies

    def event(self, timeout, *, until_response=None):
        deadline = time.monotonic() + timeout
        if self._failure is not None:
            raise self._failure
        while not self._notices.qsize():
            if until_response is not None and self.response_ready(until_response):
                return None
            self._receive(deadline)
        return self._pop_notice()

    def _pop_notice(self):
        notice = self._notices.get(0).unpack()
        if notice.method == "turn/completed":
            with self._meter:
                self._terminal_taken += 1
        return notice

    def flow_metrics(self):
        """Aggregate protocol categories and timings. Never include protocol payloads."""
        failure = self._failure
        if failure is not None:
            failure = str(failure) if str(failure) in FLOW_FAILURES else "unclassified"
        with self._meter:
            span = 0 if self._first_read is None else round((self._last_read - self._first_read) * 1000)
            metrics = dict(decoded=dict(self._read_counts), wire_bytes=self._read_bytes, read_span_ms=span,
                           terminal_taken=self._terminal_taken, server_callback_max_ms=self._server_ms,
                           flow_failure=failure)
        return {**metrics, "incoming": self._incoming.metrics(), "notifications": self._notices.metrics()}

    def turn_event(self, thread_id, turn_id, timeout):
        """Match both identifiers, including the nested ID in turn/completed."""
        identity = thread_id, turn_id
        if identity in self._finished_turns:
            raise ProtocolError("turn_already_terminal")
        if len(self._finished_turns) >= MAX_BUFFERED:
            raise ProtocolError("stdio_finished_turn_limit")
        deadline = time.monotonic() + timeout
        while True:
            if self._failure is not None:
                raise self._failure
            while self._notices.qsize():
                notice = self._pop_notice()
                params = notice.params or {}
                if notice.method == "turn/completed":
                    turn = params.get("turn")
                    observed = turn.get("id") if type(turn) is dict else None
                    status = turn.get("status") if type(turn) is dict else None
                    valid = type(status) is str and status in {"completed", "interrupted", "failed"}
                elif notice.method == "item/agentMessage/delta":
                    observed = params.get("turnId")
                    valid = type(params.get("delta")) is str and type(params.get("itemId")) is str
                else:
                    continue
                if not valid or type(params.get("threadId")) is not str or type(observed) is not str:
                    self._failure = ProtocolError("invalid_turn_notification")
                    raise self._failure
                if (params.get("threadId"), observed) == identity:
                    if notice.method == "turn/completed":
                        self._finished_turns.add(identity)
                    return notice
            self._receive(deadline)

    def wait_disconnect(self, timeout):
        deadline = time.monotonic() + timeout
        try:
            while True:
                self._receive(deadline)
        except Disconnected:
            return

    def close(self):
        """Call after the peer has stopped and closed its pipe ends."""
        self._closed = True
        for _, _, future in self._server_replies.values():
            future.cancel()
        self._server_replies.clear()
        self._incoming.finish(close=True)
        self._notices.finish(close=True)
        for thread in self._threads:
            thread.join(timeout=2)
        if any(thread.is_alive() for thread in self._threads):
            raise ProtocolError("stdio_workers_not_stopped")
