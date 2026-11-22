"""Bounded app-server stdio transport for the A1 offline qualification."""

from __future__ import annotations

import json
import math
import time
from collections import deque
from dataclasses import dataclass
from queue import Empty, Full, Queue
from threading import Thread
from typing import BinaryIO

MAX_FRAME = 256 * 1024
MAX_BUFFERED = 64
MAX_PENDING = 16


class ProtocolError(RuntimeError):
    pass


class Disconnected(ProtocolError):
    pass


class ResponseError(ProtocolError):
    def __init__(self, code: int):
        self.code = code
        super().__init__(f"app_server_error_{code}")


@dataclass(frozen=True)
class Reply:
    request_id: int
    result: object
    error: int | None = None


@dataclass(frozen=True)
class Notice:
    method: str
    params: dict | None


def _unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate_json_field")
        result[name] = value
    return result


def _unsupported_number(value):
    raise ValueError("unsupported_json_number")


def _finite_float(value):
    decoded = float(value)
    if not math.isfinite(decoded):
        _unsupported_number(value)
    return decoded


def decode_frame(frame: bytes) -> Reply | Notice:
    if len(frame) > MAX_FRAME or not frame.endswith(b"\n"):
        raise ProtocolError("invalid_stdio_frame_boundary")
    try:
        message = json.loads(frame.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_constant=_unsupported_number, parse_float=_finite_float)
    except (ValueError, RecursionError):
        raise ProtocolError("invalid_stdio_json") from None
    if not isinstance(message, dict) or message.pop("jsonrpc", "2.0") != "2.0":
        raise ProtocolError("invalid_rpc_envelope")
    if "method" in message:
        if "id" in message:
            # Offline qualification grants no server-request approval or tool dispatch.
            raise ProtocolError("unexpected_server_request")
        params = message.get("params")
        if (set(message) <= {"method", "params"} and type(message["method"]) is str
                and message["method"] and (params is None or isinstance(params, dict))):
            return Notice(message["method"], params)
        raise ProtocolError("invalid_rpc_notification")
    request_id = message.get("id")
    if type(request_id) is not int or request_id < 1:
        raise ProtocolError("invalid_rpc_response_id")
    if set(message) == {"id", "result"}:
        return Reply(request_id, message["result"])
    if set(message) == {"id", "error"}:
        error = message["error"]
        if (isinstance(error, dict) and set(error) <= {"code", "message", "data"}
                and type(error.get("code")) is int and isinstance(error.get("message"), str)):
            return Reply(request_id, None, error["code"])
    raise ProtocolError("invalid_rpc_response")


class StdioRpc:
    """One host controller, with I/O threads so response deadlines stay bounded."""

    def __init__(self, reader: BinaryIO, writer: BinaryIO):
        self._reader, self._writer = reader, writer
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
                self._incoming.put_nowait(decode_frame(raw))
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

    def _receive(self, deadline):
        while not self._closed:
            if self._failure is not None:
                raise self._failure
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise TimeoutError("stdio_response_deadline")
            try:
                message = self._incoming.get(timeout=min(timeout, 0.05))
            except Empty:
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
            else:
                if len(self._notices) >= MAX_BUFFERED:
                    self._failure = ProtocolError("stdio_notification_overflow")
                    raise self._failure
                self._notices.append(message)
            return
        raise Disconnected("stdio_closed")

    def response(self, request_id, timeout):
        if request_id not in self._pending:
            raise ProtocolError("response_not_pending")
        deadline = time.monotonic() + timeout
        try:
            while request_id not in self._replies:
                self._receive(deadline)
            reply = self._replies.pop(request_id)
            if reply.error is not None:
                raise ResponseError(reply.error)
            return reply.result
        finally:
            self._pending.discard(request_id)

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
