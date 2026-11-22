"""A1 backend contract and inert LINEAR source review."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable, Protocol
from uuid import uuid4

from . import contracts as c
from .assistance import DEFAULT_PERSONA, AssistanceError
from .client import CancellationToken
from .prompts import Composition, PromptCatalog, SuppliedContext, compose, text_hash
from .workflows import MAX_RESPONSE_CHARS, StaticValidation, source_diff, validate_candidate

FAMILY = "modelspec_linear"
MAX_SOURCE_BYTES = MAX_RESPONSE_CHARS
MAX_EVENTS = 64
AUTHORING_POLICY = (
    "Propose one complete LINEAR v0.1 .modelspec as inert text. Use only the scientific "
    "structure, values, equations and units supplied by the user or retained from their "
    "original source. If information is missing, report that instead of inventing it. "
    "Preserve declaration order and K[destination, origin]. Do not emit paths, patches, "
    "tool actions or executable code. Only the host can validate and apply a proposal."
)
LIMITATIONS = (
    "Local declarative validation covers grammar, structure and dimensional consistency. "
    "Review scientific intent and all changes to the supplied assumptions. This stage "
    "provides no model import, lowering, code generation, simulation or scientific acceptance."
)


class EventKind(StrEnum):
    PROGRESS = "progress"
    PROPOSAL = "proposal"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class BackendCapabilities:
    route: str
    version: str
    connected: bool
    remote: bool
    family: str = FAMILY


@dataclass(frozen=True)
class BackendSession:
    session_id: str
    project_id: str
    profile_id: str


@dataclass(frozen=True)
class PreparedAuthoring:
    session: BackendSession
    turn_id: str
    target: c.ArtifactTarget
    intent: c.Intent
    revision: str | None
    original: str | None
    question: str
    composition: Composition
    identity: str


@dataclass(frozen=True)
class AuthoringEvent:
    session_id: str
    turn_id: str
    request_hash: str
    kind: EventKind
    candidate: str | None = None


class AuthoringBackend(Protocol):
    def capabilities(self) -> BackendCapabilities: ...

    def open_session(self, project_id: str, profile_id: str) -> BackendSession: ...

    def events(self, request: PreparedAuthoring, cancellation: CancellationToken
               ) -> Iterable[AuthoringEvent]: ...

    def close_session(self, session: BackendSession) -> None: ...


class FakeAuthoringBackend:
    """Deterministic local adapter. The draft supplies the complete fixture source."""

    def capabilities(self) -> BackendCapabilities:
        return BackendCapabilities("deterministic-fake", "1", connected=True, remote=False)

    def open_session(self, project_id: str, profile_id: str) -> BackendSession:
        return BackendSession(uuid4().hex, project_id, profile_id)

    def events(self, request: PreparedAuthoring, cancellation: CancellationToken
               ) -> Iterable[AuthoringEvent]:
        identity = (request.session.session_id, request.turn_id, request.identity)
        yield AuthoringEvent(*identity, EventKind.PROGRESS)
        if cancellation.cancelled:
            yield AuthoringEvent(*identity, EventKind.CANCELLED)
            return
        yield AuthoringEvent(*identity, EventKind.PROPOSAL, request.question)

    def close_session(self, session: BackendSession) -> None:
        pass


def prepare_authoring(session, target, intent, revision, original, question) -> PreparedAuthoring:
    if not question.strip() or len(question.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise AssistanceError("authoring_request_empty_or_too_large")
    context = () if original is None else (SuppliedContext("workflow_source", original, target.handle),)
    composition = compose(question=question, persona=DEFAULT_PERSONA, custom_system="",
        prompts=PromptCatalog().select(FAMILY, intent), context=context,
        task_metadata={"intent": intent.value, "artifact": target.kind.value, "family": FAMILY,
                       "source_revision": revision, "requirements": AUTHORING_POLICY})
    identity = text_hash(json.dumps([session.session_id, session.project_id, session.profile_id,
        target.handle, revision, composition.system, composition.user], ensure_ascii=False))
    return PreparedAuthoring(session, uuid4().hex, target, intent, revision, original, question,
                             composition, identity)


@dataclass(frozen=True)
class AuthoringReview:
    request: PreparedAuthoring
    status: str
    candidate: c.Candidate | None = None
    candidate_hash: str | None = None
    diff: str = ""
    validation: tuple[StaticValidation, ...] = ()

    @property
    def applicable(self) -> bool:
        return self.status == "reviewable" and self.candidate is not None and bool(self.validation) and all(
            check.status is c.ValidationStatus.PASS for check in self.validation)


def _diff_lines(source: str | None) -> str:
    # Render line endings and control characters visibly. Each encoded row
    # represents one complete source line, including its terminator if present.
    return "".join(json.dumps(line) + "\n" for line in (source or "").splitlines(keepends=True))


def validate_linear_source(source: str) -> tuple[StaticValidation, ...]:
    return validate_candidate(c.ArtifactKind.MODELSPEC, source, family=FAMILY)


def run_authoring(backend: AuthoringBackend, request: PreparedAuthoring,
                  cancellation: CancellationToken) -> AuthoringReview:
    """Accept exactly one correlated terminal event; quarantine partial output."""
    expected = (request.session.session_id, request.turn_id, request.identity)
    terminal = None
    try:
        for count, event in enumerate(backend.events(request, cancellation), start=1):
            if cancellation.cancelled:
                break
            if (count > MAX_EVENTS or terminal is not None or type(event) is not AuthoringEvent
                    or (event.session_id, event.turn_id, event.request_hash) != expected
                    or type(event.kind) is not EventKind
                    or (event.kind is not EventKind.PROPOSAL and event.candidate is not None)):
                return AuthoringReview(request, "inconsistent_result")
            if event.kind is not EventKind.PROGRESS:
                terminal = event
    except Exception:
        # Backend exceptions may contain credentials, paths or response bodies.
        return AuthoringReview(request, "cancelled" if cancellation.cancelled else "backend_failed")
    finally:
        try:
            backend.close_session(request.session)
        except Exception:
            terminal = None

    if cancellation.cancelled:
        return AuthoringReview(request, "cancelled")
    if terminal is None:
        return AuthoringReview(request, "missing_terminal_result")
    if terminal.kind is not EventKind.PROPOSAL:
        return AuthoringReview(request, "cancelled" if terminal.kind is EventKind.CANCELLED else "backend_failed")
    source = terminal.candidate
    try:
        if (type(source) is not str or not source.strip() or len(source) > MAX_SOURCE_BYTES
                or len(source.encode("utf-8")) > MAX_SOURCE_BYTES or "\x00" in source):
            return AuthoringReview(request, "invalid_candidate_envelope")
    except UnicodeError:
        return AuthoringReview(request, "invalid_candidate_envelope")
    validation = validate_linear_source(source)
    status = "unchanged_candidate" if request.original == source else "reviewable"
    return AuthoringReview(request, status, c.Candidate(request.target, source), text_hash(source),
        source_diff(_diff_lines(request.original), _diff_lines(source), request.target.kind), validation)
