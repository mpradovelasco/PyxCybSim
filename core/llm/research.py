"""Exact, purpose-bound Internet research owned by a single Assistant session."""
from __future__ import annotations

import json
import re
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from threading import RLock
from time import monotonic
from typing import Protocol
from unicodedata import category
from uuid import uuid4

from . import contracts as c
from .client import CancellationToken
from .profiles import digest, reject_secrets
from .prompts import SuppliedContext, text_hash
from .state import StateError, StateStore

MAX_QUERY_BYTES = 800
MAX_EXCERPT_CHARS = 4000
MAX_SELECTED = 4
EVIDENCE_ROLE = "external_research_excerpt"
HANDLE_PREFIX = "research:"
GRANT_SECONDS = 600
GRANT_REQUESTS = 5


class ResearchError(ValueError):
    """A fixed diagnostic suitable for display without provider error bodies."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class ResearchPermissionError(ResearchError):
    """The first remote-permission gate that blocked preparation."""
    def __init__(self, scope: str, profile_id: str | None = None):
        super().__init__("research_permission_denied")
        self.scope = scope
        self.profile_id = profile_id


class ResearchOperation(StrEnum):
    SEARCH = "search"
    RETRIEVE = "retrieve"


class Disclosure(StrEnum):
    REVIEW_EACH = "explicit query"
    PUBLIC = "declared public data"
    PROJECT = "project-derived or confidential"


class ResearchStatus(StrEnum):
    COMPLETED = "completed"
    EMPTY = "empty"
    FAILED = "failed"
    CANCELLED = "cancelled"
    STALE = "stale"


class SourceStatus(StrEnum):
    DISCOVERED = "discovered metadata"
    ABSTRACT = "retrieved abstract excerpt"
    MISSING = "record retrieved without abstract"


@dataclass(frozen=True, slots=True)
class ResearchLimits(c._Value):
    response_bytes: int = 256 * 1024
    seconds: int = 12
    results: int = 8
    excerpt_characters: int = MAX_EXCERPT_CHARS
    requests: int = 1
    redirects: int = 0
    http_bytes: int = 320 * 1024


@dataclass(frozen=True, slots=True)
class ResearchRoute(c._Value):
    backend_id: str
    label: str
    destination: str
    revision: str
    operations: tuple[ResearchOperation, ...]
    fixture: bool = False
    limits: ResearchLimits = ResearchLimits()


@dataclass(frozen=True, slots=True)
class ResearchTarget(c._Value):
    value: str
    outbound_url: str
    source_revision: str = ""


@dataclass(frozen=True, slots=True)
class ResearchPreview(c._Value):
    owner_id: str
    conversation_id: str
    project: str | None
    operation: ResearchOperation
    route: ResearchRoute
    target: ResearchTarget
    disclosure: Disclosure
    profile_id: str | None
    effective_profile: str
    policy_revision: str
    preview_id: str

    @property
    def identity(self):
        return c.contract_hash(self)

    def review(self, *, audit=False):
        route, limits = self.route, self.route.limits
        lines = [
            f"{self.operation.value.title()} via {route.label}",
            f"Recipient {route.destination} · {'offline fixture' if route.fixture else 'remote HTTPS'}",
            ("Query " if self.operation is ResearchOperation.SEARCH else "Selected record ")
            + json.dumps(self.target.value, ensure_ascii=False),
            f"Exact GET {self.target.outbound_url}",
            f"URL size {len(self.target.outbound_url.encode('utf-8')):,} UTF-8 bytes",
            f"Disclosure {self.disclosure.value}. Only the displayed request goes to this recipient.",
            f"Limits {limits.requests} request · {limits.redirects} redirects · {limits.seconds} s"
            f" · {limits.response_bytes:,} body bytes · {limits.http_bytes:,} HTTP response bytes including framing"
            f" · {limits.results} search results"
            f" · {limits.excerpt_characters:,} characters per excerpt",
        ]
        if audit:
            lines.extend((f"Preview {self.identity}", f"Policy {self.policy_revision}",
                          f"Route revision {route.revision}",
                          f"Source revision {self.target.source_revision or 'none'}"))
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class ResearchAuthorization(c._Value):
    preview_hash: str
    decision_id: str
    grant_id: str | None = None


@dataclass(frozen=True, slots=True)
class ResearchGrant(c._Value):
    grant_id: str
    owner_id: str
    conversation_id: str
    project: str | None
    operation: ResearchOperation
    route: ResearchRoute
    profile_id: str | None
    policy_revision: str
    expires_at: float
    remaining: int

    def matches(self, preview):
        return (self.owner_id, self.conversation_id, self.project, self.operation, self.route,
                self.profile_id, self.policy_revision) == (
                    preview.owner_id, preview.conversation_id, preview.project, preview.operation,
                    preview.route, preview.profile_id, preview.policy_revision)


@dataclass(frozen=True, slots=True)
class PublicationMetadata(c._Value):
    """Bounded bibliographic fields reported by the index."""
    source: str
    record_id: str
    pmcid: str | None = None
    authors: str | None = None
    journal: str | None = None
    publication_date: str | None = None
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None


@dataclass(frozen=True, slots=True)
class ResearchSource(c._Value):
    title: str
    canonical_url: str
    status: SourceStatus
    doi: str | None = None
    pmid: str | None = None
    excerpt: str = ""
    omissions: tuple[str, ...] = ()
    provider: str = ""
    search_query: str | None = None
    final_url: str | None = None
    observed_at: str = ""
    receipt_id: str = ""
    publication: PublicationMetadata | None = None

    @property
    def excerpt_hash(self):
        return text_hash(self.excerpt) if self.excerpt else None

    @property
    def identity(self):
        return c.contract_hash(self)

    @property
    def handle(self):
        if self.pmid is not None:
            return f"{HANDLE_PREFIX}PMID-{self.pmid}"
        return HANDLE_PREFIX + self.identity[:16]

    def matches_publication(self, other: ResearchSource) -> bool:
        if (self.canonical_url, self.pmid) != (other.canonical_url, other.pmid):
            return False
        if self.doi and other.doi and self.doi.casefold() != other.doi.casefold():
            return False
        left, right = self.publication, other.publication
        if left is None or right is None:
            return True
        return ((left.source, left.record_id) == (right.source, right.record_id)
                and (left.pmcid is None or right.pmcid is None or left.pmcid == right.pmcid))

    def context(self):
        if self.status is not SourceStatus.ABSTRACT or not self.excerpt:
            raise ResearchError("research_abstract_required")
        evidence = {
            "citation": f"[{self.handle}]", "title": self.title, "url": self.canonical_url,
            "pmid": self.pmid, "doi_reported_by_index": self.doi,
            "evidence": self.status.value, "observed_at": self.observed_at,
            "limitations": self.omissions, "excerpt": self.excerpt,
        }
        if self.publication is not None:
            evidence["publication_reported_by_index"] = {
                key: value for key, value in asdict(self.publication).items() if value is not None}
        return SuppliedContext(self.handle, json.dumps(evidence, ensure_ascii=False), self.canonical_url, EVIDENCE_ROLE,
                               "excerpt_truncated" in self.omissions)


@dataclass(frozen=True, slots=True)
class ResearchReceipt(c._Value):
    preview: ResearchPreview
    status: ResearchStatus
    attempted_at: str | None
    completed_at: str
    diagnostic: str = ""
    response_received: bool = False
    grant_used: bool = False

    def audit(self):
        attempt = self.attempted_at or "not attempted"
        return (f"{self.preview.review(audit=True)}\nStatus {self.status.value}\n"
                f"Dispatch {attempt}\nHTTP response received {self.response_received}\n"
                f"Completed {self.completed_at}\nSession permission used {self.grant_used}"
                + (f"\nDiagnostic {self.diagnostic}" if self.diagnostic else ""))


@dataclass(frozen=True, slots=True)
class ResearchResult(c._Value):
    receipt: ResearchReceipt
    sources: tuple[ResearchSource, ...] = ()


@dataclass(frozen=True, slots=True)
class ResearchSelection:
    """Exact public excerpts explicitly selected from this session's retrievals."""
    owner: ResearchSession
    sources: tuple[ResearchSource, ...]

    @property
    def manifest_hash(self):
        return digest((EVIDENCE_ROLE, tuple(source.identity for source in self.sources)))

    def context(self, state: StateStore, *, session: ResearchSession, conversation_id: str):
        session.check_selection(self, state, conversation_id)
        return tuple(source.context() for source in self.sources)

    def citations(self, answer: str):
        known = {source.handle: source for source in self.sources}
        markers = dict.fromkeys(re.findall(r"\[(research:[^\]\r\n]*)\]", answer))
        citations = tuple(known[key] for key in markers if key in known)
        diagnostics = []
        if any(key not in known for key in markers):
            diagnostics.append("unknown_or_unsupplied_research_citation")
        if not citations:
            diagnostics.append("no_verified_research_attribution")
        return citations, tuple(diagnostics)


class ResearchBackend(Protocol):
    """Trusted host adapter. Preparation is pure and dispatch is guarded once."""
    route: ResearchRoute

    def target(self, operation: ResearchOperation, value: str) -> ResearchTarget: ...

    def execute(self, preview: ResearchPreview, *, cancelled: Callable[[], bool],
                before_send: Callable[[], None], on_response: Callable[[], None]
                ) -> tuple[ResearchSource, ...]: ...


@dataclass(slots=True)
class _Operation:
    preview: ResearchPreview
    backend: ResearchBackend
    token: CancellationToken
    caller_token: CancellationToken | None
    grant_id: str | None
    defer_publication: bool
    attempted_at: str | None = None
    response_received: bool = False

    def cancelled(self):
        return self.token.cancelled or (
            self.caller_token is not None and self.caller_token.cancelled)


def _now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def _validate_value(value, operation):
    code = "research_invalid_query" if operation is ResearchOperation.SEARCH else "research_invalid_url"
    if (type(value) is not str or not value.strip() or len(value) > MAX_QUERY_BYTES
            or any(category(char) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for char in value)
            or len(value.encode("utf-8")) > MAX_QUERY_BYTES):
        raise ResearchError(code)
    if operation is ResearchOperation.SEARCH:
        try:
            reject_secrets(value)
        except ValueError:
            raise ResearchError("research_possible_secret") from None


class ResearchSession:
    """One active owner, one pending Preview and one in-flight operation."""
    def __init__(self, state: StateStore, backend: ResearchBackend | None = None, *,
                 conversation_id: str | None = None, clock=monotonic):
        self._state = state
        self._backend = backend
        self._clock = clock
        self._owner = uuid4().hex
        self._conversation = conversation_id or uuid4().hex
        self._lock = RLock()
        self._closed = self._enabled = False
        self._pending = self._authorization = self._grant = self._active = None
        self._completed = self._pending_publication = None
        self._audit = deque(maxlen=32)
        self._evidence: dict[str, ResearchSource] = {}

    @property
    def enabled(self):
        with self._lock:
            return self._enabled

    @property
    def conversation_id(self) -> str:
        return self._conversation

    @property
    def route(self):
        with self._lock:
            return None if self._backend is None else self._backend.route

    @property
    def receipts(self):
        with self._lock:
            return tuple(self._audit)

    def receipt_sources(self, receipt: ResearchReceipt):
        with self._lock:
            return tuple(source for source in self._evidence.values()
                         if source.receipt_id == receipt.preview.preview_id)

    @property
    def retained_sources(self):
        with self._lock:
            return tuple(self._evidence.values())

    @property
    def grant_status(self):
        with self._lock:
            grant = self._grant
            if grant is not None and self._clock() < grant.expires_at and grant.remaining:
                try:
                    revision, _ = self._policy(grant.profile_id)
                    if revision == grant.policy_revision and self.route == grant.route:
                        return grant
                except ResearchError:
                    pass
                self.revoke()
            return None

    def enable(self, enabled: bool):
        with self._lock:
            if self._closed:
                raise ResearchError("research_session_closed")
            if enabled is True:
                self._enabled = True
            else:
                self._enabled = False
                self.revoke()

    def cancel(self):
        with self._lock:
            self._pending = self._authorization = None
            self._completed = self._pending_publication = None
            if self._active is not None:
                self._active.token.cancel()

    def revoke(self):
        """Revoke the grant and every queued approval, and cancel running research."""
        with self._lock:
            self._grant = None
            self.cancel()

    def close(self):
        with self._lock:
            self._closed = True
            self._enabled = False
            self.revoke()
            self._audit.clear()
            self._evidence.clear()

    def _snapshot(self):
        project = self._state.locations.project
        return (self._state.read(c.StateOwner.USER),
                None if project is None else self._state.read(c.StateOwner.PROJECT))

    def _policy(self, profile_id):
        try:
            user, project = self._snapshot()
            if not user["privacy"]["allow_remote"]:
                raise ResearchPermissionError("user")
            if project is not None and not project["context_policy"].get("allow_remote", True):
                raise ResearchPermissionError("project")
            try:
                profile, _ = self._state.selected_profile(profile_id)
            except ValueError as exc:
                if "remote_egress_disabled" in str(exc):
                    raise ResearchPermissionError("profile", profile_id) from None
                raise
            if not profile.allow_remote_egress:
                raise ResearchPermissionError("profile", profile.profile_id)
            revision = digest((user, project))
            if revision != digest(self._snapshot()):
                raise ResearchError("research_settings_changed")
            return revision, profile.profile_id
        except ResearchError:
            raise
        except (StateError, ValueError, TypeError):
            raise ResearchError("research_profile_unavailable") from None

    def _available(self):
        if not self._enabled:
            raise ResearchError("research_disabled")
        if self._backend is None:
            raise ResearchError("research_backend_unavailable")

    def prepare(self, operation: ResearchOperation, value: str | ResearchSource, *,
                disclosure: Disclosure = Disclosure.REVIEW_EACH, profile_id=None) -> ResearchPreview:
        """Prepare only the supplied text or exact selected source. Zero transport."""
        with self._lock:
            self.cancel()
            self._available()
            if type(operation) is not ResearchOperation or operation not in self.route.operations:
                raise ResearchError("research_operation_unsupported")
            if type(disclosure) is not Disclosure:
                raise ResearchError("research_invalid_disclosure")
            source = value if type(value) is ResearchSource else None
            if source is not None:
                if operation is not ResearchOperation.RETRIEVE or not self._has_source(source):
                    raise ResearchError("research_source_not_current")
                value = source.canonical_url
            _validate_value(value, operation)
            revision, effective = self._policy(profile_id)
            target = self._backend.target(operation, value)
            if source is not None:
                target = replace(target, source_revision=source.identity)
            project_root = self._state.locations.project
            project = None if project_root is None else str(project_root.parent.parent)
            preview = ResearchPreview(self._owner, self._conversation, project, operation,
                self.route, target, disclosure, profile_id, effective, revision, uuid4().hex)
            grant = self._grant
            if grant is not None and (grant.profile_id != profile_id
                                      or grant.policy_revision != revision or grant.route != self.route):
                self._grant = None
            self._pending = preview
            return preview

    def _check_current(self, preview):
        self._available()
        revision, effective = self._policy(preview.profile_id)
        if (revision != preview.policy_revision or effective != preview.effective_profile
                or self.route != preview.route):
            raise ResearchError("research_settings_changed")

    def _reviewed(self, preview):
        if preview is None or preview is not self._pending:
            raise ResearchError("research_preview_expired")
        self._check_current(preview)

    def grant(self, preview: ResearchPreview, *, explicit: bool = False) -> ResearchGrant:
        with self._lock:
            self._reviewed(preview)
            if explicit is not True or preview.disclosure is not Disclosure.PUBLIC:
                raise ResearchError("research_explicit_public_grant_required")
            if self._active is not None:
                raise ResearchError("research_busy")
            self._authorization = None
            grant = ResearchGrant(uuid4().hex, self._owner, self._conversation, preview.project,
                preview.operation, preview.route, preview.profile_id, preview.policy_revision,
                self._clock() + GRANT_SECONDS, GRANT_REQUESTS)
            self._grant = grant
            return grant

    def _check_grant(self, preview, grant_id, *, dispatched=False):
        grant = self._grant
        if (grant is None or grant.grant_id != grant_id or not grant.matches(preview)
                or self._clock() >= grant.expires_at or (not dispatched and not grant.remaining)
                or preview.disclosure is not Disclosure.PUBLIC):
            raise ResearchError("research_grant_unavailable_or_expired")
        return grant

    def authorize(self, preview: ResearchPreview, *, explicit: bool = False,
                  project_confirmed: bool = False, use_grant: bool = False,
                  expected_grant_id: str | None = None) -> ResearchAuthorization:
        with self._lock:
            self._authorization = None
            self._reviewed(preview)
            if explicit is not True:
                raise ResearchError("research_explicit_approval_required")
            if preview.disclosure is Disclosure.PROJECT and project_confirmed is not True:
                raise ResearchError("research_project_disclosure_required")
            grant_id = None
            if use_grant or expected_grant_id is not None:
                grant_id = (getattr(self._grant, "grant_id", None) if expected_grant_id is None
                            else expected_grant_id)
                try:
                    grant_id = self._check_grant(preview, grant_id).grant_id
                except ResearchError:
                    if expected_grant_id is not None:
                        self._pending = None
                    raise
            auth = ResearchAuthorization(preview.identity, uuid4().hex, grant_id)
            self._authorization = auth
            return auth

    def execute(self, preview: ResearchPreview, authorization: ResearchAuthorization, *,
                cancellation: CancellationToken | None = None, defer_publication=False) -> ResearchResult:
        """Queued hosts may hold evidence until their local delivery checkpoint."""
        with self._lock:
            if (type(authorization) is not ResearchAuthorization
                    or authorization is not self._authorization
                    or preview is not self._pending or authorization.preview_hash != preview.identity):
                raise ResearchError("research_current_approval_required")
            if self._active is not None:
                raise ResearchError("research_busy")
            self._active = run = _Operation(preview, self._backend, CancellationToken(),
                                            cancellation, authorization.grant_id, defer_publication)
            self._pending = self._authorization = None

        def before_send():
            with self._lock:
                self._check_operation(run)
                if run.attempted_at is not None:
                    raise ResearchError("research_request_limit")
                if run.grant_id is not None:
                    grant = self._grant
                    self._grant = replace(grant, remaining=grant.remaining - 1)
                run.attempted_at = _now()

        def on_response():
            with self._lock:
                if run.attempted_at is not None and self._active is run:
                    run.response_received = True

        try:
            with self._lock:
                self._check_operation(run)
            sources = run.backend.execute(preview, cancelled=run.cancelled, before_send=before_send,
                                          on_response=on_response)
            if (run.attempted_at is None or type(sources) is not tuple
                    or len(sources) > (preview.route.limits.results if
                        preview.operation is ResearchOperation.SEARCH else 1)
                    or any(type(source) is not ResearchSource for source in sources)):
                raise ResearchError("research_invalid_backend_result")
            error = ""
        except ResearchError as exc:
            sources, error = (), exc.code
        except (KeyboardInterrupt, SystemExit):
            run.token.cancel()
            self._finish(run, (), "research_cancelled")
            raise
        except Exception:
            sources, error = (), "research_backend_failed"
        return self._finish(run, sources, error)

    def _check_operation(self, run):
        if run.cancelled():
            raise ResearchError("research_cancelled")
        self._check_current(run.preview)
        if run.grant_id is not None:
            self._check_grant(run.preview, run.grant_id, dispatched=run.attempted_at is not None)

    def _finish(self, run, sources, error):
        with self._lock:
            preview = run.preview
            try:
                self._check_operation(run)
            except ResearchError as exc:
                sources, error = (), exc.code
            origin = self._evidence.get(preview.target.source_revision)
            if (sources and preview.target.source_revision
                    and (origin is None or not sources[0].matches_publication(origin))):
                sources, error = (), "research_record_identity_mismatch"
            completed = _now()
            status = {
                "research_cancelled": ResearchStatus.CANCELLED,
                "research_settings_changed": ResearchStatus.STALE,
                "research_grant_unavailable_or_expired": ResearchStatus.STALE,
            }.get(error, ResearchStatus.FAILED if error else
                  (ResearchStatus.COMPLETED if sources else ResearchStatus.EMPTY))
            receipt = ResearchReceipt(preview, status, run.attempted_at, completed,
                                      error, run.response_received, run.grant_id is not None)
            if sources:
                if preview.operation is ResearchOperation.SEARCH:
                    query = preview.target.value
                else:
                    query = None if origin is None else origin.search_query
                sources = tuple(replace(source, provider=preview.route.backend_id,
                    final_url=preview.target.outbound_url, search_query=query,
                    observed_at=completed, receipt_id=preview.preview_id) for source in sources)
                if not run.defer_publication:
                    self._retain(sources)
            if not self._closed:
                self._audit.append(receipt)
            self._active = None
            result = ResearchResult(receipt, sources)
            self._completed = result if not error else None
            self._pending_publication = (result, run) if run.defer_publication and not error else None
            return result

    def _retain(self, sources):
        for source in sources:
            self._evidence[source.identity] = source
        while len(self._evidence) > 48:
            del self._evidence[next(iter(self._evidence))]

    def publish(self, result: ResearchResult) -> bool:
        """Release queued sources once, only while the operation is current."""
        with self._lock:
            pending = self._pending_publication
            if pending is None or pending[0] is not result:
                return False
            current = self.presentable(result)
            self._pending_publication = None
            if not current:
                self._completed = None
                return False
            self._retain(result.sources)
            return True

    def presentable(self, result: ResearchResult):
        """Recheck a completed result before handing it to a queued frontend."""
        with self._lock:
            if result is None or result is not self._completed:
                return False
            try:
                pending = self._pending_publication
                if pending is not None and pending[0] is result:
                    self._check_operation(pending[1])
                else:
                    self._check_current(result.receipt.preview)
            except ResearchError:
                return False
            return True

    def _has_source(self, source):
        return self._evidence.get(source.identity) == source

    def select(self, sources: tuple[ResearchSource, ...]) -> ResearchSelection:
        selection = ResearchSelection(self, tuple(sources))
        self.check_selection(selection, self._state, self._conversation)
        return selection

    def check_selection(self, selection, state, conversation_id):
        with self._lock:
            sources = selection.sources
            if (self._closed or selection.owner is not self or state is not self._state
                    or self._conversation != conversation_id):
                raise ResearchError("research_evidence_scope_changed")
            if (type(sources) is not tuple or not 1 <= len(sources) <= MAX_SELECTED or
                    any(type(source) is not ResearchSource for source in sources) or
                    any(not self._has_source(source) or source.status is not SourceStatus.ABSTRACT
                        or not 0 < len(source.excerpt) <= MAX_EXCERPT_CHARS for source in sources)):
                raise ResearchError("research_select_current_abstracts")
            if len({source.handle for source in sources}) != len(sources):
                raise ResearchError("research_duplicate_citation_marker")
