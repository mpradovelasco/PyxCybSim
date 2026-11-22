"""A1 authoring adapter for in-memory, simulated app-server v2 notifications."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from uuid import uuid4

from ._codex_frames import MAX_FRAME, Notice, ProtocolError, decode_frame
from .authoring import (
    MAX_EVENTS,
    AuthoringEvent,
    BackendCapabilities,
    BackendSession,
    EventKind,
    PreparedAuthoring,
)
from .client import CancellationToken


@dataclass(frozen=True)
class _Replay:
    request: PreparedAuthoring
    thread_id: str
    turn_id: str
    frames: tuple[bytes, ...]


class CodexReplayBackend:
    """Expose one simulated turn through the host's existing review pipeline."""

    def __init__(self):
        self._session: BackendSession | None = None
        self._replay: _Replay | None = None

    def capabilities(self) -> BackendCapabilities:
        return BackendCapabilities("codex-v2-simulated-replay", "1", connected=True, remote=False)

    def open_session(self, project_id: str, profile_id: str) -> BackendSession:
        if self._session is not None:
            raise ProtocolError("replay_session_already_open")
        self._session = BackendSession(uuid4().hex, project_id, profile_id)
        return self._session

    def stage(self, request: PreparedAuthoring, *, thread_id: str, turn_id: str,
              frames: tuple[bytes, ...]) -> None:
        """Bind a finite fixture to the frozen host request and a simulated server turn."""
        if request.session is not self._session or self._replay is not None:
            raise ProtocolError("replay_session_or_stage_mismatch")
        if (type(thread_id) is not str or not thread_id or type(turn_id) is not str or not turn_id
                or type(frames) is not tuple or not 0 < len(frames) <= MAX_EVENTS
                or any(type(frame) is not bytes or len(frame) > MAX_FRAME for frame in frames)
                or sum(map(len, frames)) > 2 * MAX_FRAME):
            raise ProtocolError("replay_envelope_invalid")
        self._replay = _Replay(request, thread_id, turn_id, frames)

    def events(self, request: PreparedAuthoring, cancellation: CancellationToken) -> Iterator[AuthoringEvent]:
        replay, self._replay = self._replay, None
        if replay is None or replay.request is not request or request.session is not self._session:
            raise ProtocolError("replay_request_mismatch")
        identity = (request.session.session_id, request.turn_id, request.identity)
        if cancellation.cancelled:
            yield AuthoringEvent(*identity, EventKind.CANCELLED)
            return
        yield AuthoringEvent(*identity, EventKind.PROGRESS)
        completed_item = None
        terminal = None
        for frame in replay.frames:
            if cancellation.cancelled:
                yield AuthoringEvent(*identity, EventKind.CANCELLED)
                return
            if terminal is not None:
                raise ProtocolError("replay_after_terminal")
            notice = decode_frame(frame)
            if not isinstance(notice, Notice) or notice.params is None:
                raise ProtocolError("replay_notification_required")
            params = notice.params
            if params.get("threadId") != replay.thread_id:
                raise ProtocolError("replay_thread_mismatch")
            if notice.method == "item/completed":
                item = params.get("item")
                if (params.get("turnId") != replay.turn_id or completed_item is not None
                        or type(params.get("completedAtMs")) is not int or type(item) is not dict
                        or item.get("type") != "agentMessage" or item.get("phase") != "final_answer"
                        or type(item.get("id")) is not str or not item["id"]
                        or type(item.get("text")) is not str):
                    raise ProtocolError("replay_final_item_invalid")
                completed_item = item
            elif notice.method == "turn/completed":
                turn = params.get("turn")
                if type(turn) is not dict or turn.get("id") != replay.turn_id or type(turn.get("items")) is not list:
                    raise ProtocolError("replay_terminal_turn_invalid")
                terminal = turn
            else:
                raise ProtocolError("replay_method_out_of_scope")

        if cancellation.cancelled:
            yield AuthoringEvent(*identity, EventKind.CANCELLED)
            return
        if terminal is None:
            raise ProtocolError("replay_terminal_missing")
        status = terminal.get("status")
        if status == "interrupted":
            yield AuthoringEvent(*identity, EventKind.CANCELLED)
        elif status == "failed":
            yield AuthoringEvent(*identity, EventKind.FAILED)
        elif (status == "completed" and completed_item is not None and terminal.get("error") is None
              and terminal["items"] in ([], [completed_item])):
            yield AuthoringEvent(*identity, EventKind.PROPOSAL, completed_item["text"])
        else:
            raise ProtocolError("replay_completed_turn_invalid")

    def close_session(self, session: BackendSession) -> None:
        if session is self._session:
            self._session = None
            self._replay = None
