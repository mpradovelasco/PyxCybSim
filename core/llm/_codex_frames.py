"""Bounded JSONL app-server frame decoding without I/O."""

import json
import math
from dataclasses import dataclass

MAX_FRAME = 256 * 1024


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
        # The v2 notification schema permits extension fields. They carry no
        # authority and must not be confused with a response envelope.
        if (not ({"result", "error"} & message.keys()) and type(message["method"]) is str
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
