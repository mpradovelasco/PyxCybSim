"""Bounded JSONL transport for a single app-server controller."""

from __future__ import annotations

import json
import time
from collections import deque
from queue import Empty, Full, Queue
from threading import Thread
from typing import BinaryIO

from ._codex_frames import (
    MAX_FRAME, Disconnected, ProtocolError, Reply, ResponseError, ServerRequest, decode_frame,
)

MAX_BUFFERED = 64
MAX_PENDING = 16


class StdioRpc:
    """One host controller, with I/O threads so response deadlines stay bounded."""

    def __init__(self, reader: BinaryIO, writer: BinaryIO, *, on_server_request=None):
        self._reader, self._writer = reader, writer
        self._on_server_request = on_server_request
        self._incoming = Queue(maxsize=MAX_BUFFERED)
        self._outgoing = Queue(maxsize=MAX_PENDING)
        self._pending = set()
        self._replies = {}
        self._notices = deque()
        self._finished_turns = set()
        self._next_id = 1
        self._failure = None
        self._closed = False
        self.late_replies = 0
        self._threads = (Thread(target=self._read, name="a1-codex-read", daemon=True),
                         Thread(target=self._write, name="a1-codex-write", daemon=True))
        for thread in self._threads:
            thread.start()

    def _read(self):
        try:
            while not self._closed:
                raw = self._reader.readline(MAX_FRAME + 1)
                if not raw:
                    self._incoming.put_nowait(Disconnected("stdio_eof"))
                    return
                self._incoming.put_nowait(decode_frame(raw, allow_requests=self._on_server_request is not None))
        except (OSError, ValueError):
            self._failure = Disconnected("stdio_read_failed")
        except ProtocolError as exc:
            self._failure = exc
        except Full:
            self._failure = ProtocolError("stdio_incoming_overflow")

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
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise TimeoutError("stdio_response_deadline")
            try:
                message = self._incoming.get(timeout=min(timeout, 0.05))
            except Empty:
                if on_poll is not None:
                    on_poll()
                continue
            if isinstance(message, Disconnected):
                self._failure = message
                raise message
            if isinstance(message, Reply):
                if message.request_id not in self._pending:
                    self.late_replies += 1
                elif message.request_id in self._replies:
                    self._failure = ProtocolError("duplicate_pending_response")
                    raise self._failure
                else:
                    self._replies[message.request_id] = message
            elif isinstance(message, ServerRequest):
                result = self._on_server_request(message)
                if result is None:
                    payload = {"error": {"code": -32601, "message": "Unsupported server request"}}
                else:
                    payload = {"result": result}
                self._enqueue({"id": message.request_id, **payload})
            else:
                if len(self._notices) >= MAX_BUFFERED:
                    self._failure = ProtocolError("stdio_notification_overflow")
                    raise self._failure
                self._notices.append(message)
            return
        raise Disconnected("stdio_closed")

    def response(self, request_id, timeout, *, on_notice=None, on_poll=None):
        if request_id not in self._pending:
            raise ProtocolError("response_not_pending")
        deadline = time.monotonic() + timeout
        try:
            while request_id not in self._replies:
                if on_notice is not None:
                    while self._notices:
                        on_notice(self._notices.popleft())
                if on_poll is not None:
                    on_poll()
                self._receive(deadline, on_poll=on_poll)
            reply = self._replies.pop(request_id)
            if reply.error is not None:
                raise ResponseError(reply.error, reply.detail)
            return reply.result
        finally:
            self._pending.discard(request_id)
            self._replies.pop(request_id, None)

    def event(self, timeout):
        deadline = time.monotonic() + timeout
        while not self._notices:
            self._receive(deadline)
        return self._notices.popleft()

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
            while self._notices:
                notice = self._notices.popleft()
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
        for thread in self._threads:
            thread.join(timeout=2)
        if any(thread.is_alive() for thread in self._threads):
            raise ProtocolError("stdio_workers_not_stopped")
