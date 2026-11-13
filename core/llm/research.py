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
from typing import TYPE_CHECKING, Protocol
from unicodedata import category
from urllib.parse import urlsplit
from uuid import uuid4

from . import contracts as c
from .client import CancellationToken
from .profiles import digest, reject_secrets
from .prompts import ContextBudget, PromptError, SuppliedContext, text_hash, validate_context
from .state import StateError, StateStore

if TYPE_CHECKING:
    from .research_documents import _DownloadedPDF
    from .research_pdf import PDFExtraction

MAX_QUERY_BYTES = 800
MAX_EXCERPT_CHARS = 4000
MAX_RETAINED_SOURCES = 48
MAX_RETAINED_PDFS = 2
EVIDENCE_ROLE = "external_research_excerpt"
HANDLE_PREFIX = "research:"
GRANT_SECONDS = 600
GRANT_REQUESTS = 5
DOI_PATTERN = re.compile(r"10\.[0-9]{4,9}/[-A-Za-z0-9._;()/+:]{1,200}")


class ResearchError(ValueError):
    """A fixed diagnostic suitable for display without provider error bodies."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class ResearchPermissionError(ResearchError):
    """The outbound policy that blocked public research."""
    def __init__(self, scope: str):
        super().__init__(f"research_{scope}_policy_blocks_external_access")
        self.scope = scope


class ResearchOperation(StrEnum):
    SEARCH = "search"
    RETRIEVE = "retrieve"
    FULL_TEXT_LOOKUP = "check full text availability"
    FULL_TEXT = "retrieve full text"
    DOCUMENT = "read public page"


class ResearchChannel(StrEnum):
    SCHOLARLY = "scientific"
    WEB = "general web"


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
    FULL_TEXT = "retrieved full text"
    DOCUMENT = "retrieved public document"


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
    full_text_limits: ResearchLimits | None = None
    recipient_note: str = ""
    pdf_download_limits: ResearchLimits | None = None

    def limits_for(self, operation, *, expect_pdf=False):
        if operation is ResearchOperation.FULL_TEXT and self.full_text_limits is not None:
            return self.full_text_limits
        if operation is ResearchOperation.DOCUMENT and expect_pdf and self.pdf_download_limits is not None:
            return self.pdf_download_limits
        return self.limits


@dataclass(frozen=True, slots=True)
class ResearchTarget(c._Value):
    value: str
    outbound_url: str
    source_revision: str = ""
    effective_query: str | None = None
    pmcid: str | None = None


@dataclass(frozen=True, slots=True)
class ResearchPreview(c._Value):
    owner_id: str
    conversation_id: str
    project: str | None
    operation: ResearchOperation
    route: ResearchRoute
    target: ResearchTarget
    disclosure: Disclosure
    policy_revision: str
    preview_id: str
    channel: ResearchChannel = ResearchChannel.SCHOLARLY
    discovery_grant_id: str | None = None
    expect_pdf: bool = False

    @property
    def identity(self):
        return c.contract_hash(self)

    def activity(self):
        operation = "Retrieve abstract" if self.operation is ResearchOperation.RETRIEVE else self.operation.value.capitalize()
        if self.expect_pdf and self.route.pdf_download_limits is not None:
            operation = "Download PDF"
        target = self.target
        selector = (f"Query {target.effective_query}" if target.effective_query is not None else
                    f"PMCID {target.pmcid}" if target.pmcid else target.value)
        destination = f"\nRecipient {self.route.destination}" if self.operation is ResearchOperation.DOCUMENT else ""
        return f"{operation} · {self.route.label}\n{selector}{destination}"

    def review(self, *, audit=False):
        route = self.route
        limits = route.limits_for(self.operation, expect_pdf=self.expect_pdf)
        operation = "Download PDF" if self.expect_pdf and route.pdf_download_limits is not None else self.operation.value.title()
        lines = [
            f"{operation} via {route.label}",
            f"Recipient {route.destination} · {'offline fixture' if route.fixture else 'remote HTTPS'}",
            ("Query " if self.operation is ResearchOperation.SEARCH else "Selected record ")
            + json.dumps(self.target.value, ensure_ascii=False),
            f"Exact GET {self.target.outbound_url}",
            f"URL size {len(self.target.outbound_url.encode('utf-8')):,} UTF-8 bytes",
            f"Disclosure {self.disclosure.value}.",
            f"Limits {limits.requests} request · {limits.redirects} redirects · {limits.seconds} s"
            f" · {limits.response_bytes:,} body bytes · {limits.http_bytes:,} HTTP response bytes including framing"
            f" · {limits.results} search results"
            f" · {limits.excerpt_characters:,} characters per excerpt",
        ]
        if route.recipient_note:
            lines.insert(2, route.recipient_note)
        if self.expect_pdf:
            lines.append("Expected media type application/pdf.")
        if audit:
            lines.extend((f"Preview {self.identity}", f"Policy {self.policy_revision}",
                          f"Route revision {route.revision}",
                          f"Source revision {self.target.source_revision or 'none'}"))
            if self.target.effective_query is not None:
                lines.append(f"Effective query {self.target.effective_query}")
            if self.target.pmcid is not None:
                lines.append(f"PMCID {self.target.pmcid}")
            if self.discovery_grant_id is not None:
                lines.append(f"Discovery session permission ID {self.discovery_grant_id}")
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
    operations: tuple[ResearchOperation, ...]
    route: ResearchRoute
    policy_revision: str
    expires_at: float
    remaining: int
    target_url: str = ""
    channel: ResearchChannel = ResearchChannel.SCHOLARLY
    allow_selected_documents: bool = False

    def matches(self, preview):
        if preview.disclosure is not Disclosure.PUBLIC or (
                self.owner_id, self.conversation_id, self.project, self.channel, self.policy_revision) != (
                preview.owner_id, preview.conversation_id, preview.project, preview.channel, preview.policy_revision):
            return False
        if self.allow_selected_documents and preview.operation is ResearchOperation.DOCUMENT:
            return (preview.route.backend_id == "public-document"
                    and preview.discovery_grant_id == self.grant_id)
        return (preview.operation in self.operations and self.route == preview.route
                and (not self.target_url or self.target_url == preview.target.outbound_url))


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
    is_open_access: bool | None = None
    in_europe_pmc: bool | None = None

    @property
    def full_text_eligible(self):
        return bool(self.pmcid and self.is_open_access is True and self.in_europe_pmc is True)


@dataclass(frozen=True, slots=True)
class ResearchSection(c._Value):
    heading: str
    text: str
    truncated: bool = False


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
    license_url: str | None = None
    sections: tuple[ResearchSection, ...] = ()
    section: int | None = None
    section_heading: str | None = None
    document_revision: str = ""
    content_type: str | None = None
    content_sha256: str | None = None
    content_bytes: int | None = None
    redirects: tuple[str, ...] = ()
    publisher_url: str | None = None
    publisher_pdf_url: str | None = None
    pdf_page_count: int | None = None
    pdf_selected_range: tuple[int, int] | None = None
    pdf_selection_revision: str = ""

    @property
    def excerpt_hash(self):
        return text_hash(self.excerpt) if self.excerpt else None

    @property
    def identity(self):
        return c.contract_hash(self)

    @property
    def handle(self):
        if self.pdf_selected_range is not None:
            return HANDLE_PREFIX + digest((self.canonical_url, self.content_sha256))[:16] + f"-S{self.section}"
        if self.pmid is not None:
            handle = f"{HANDLE_PREFIX}PMID-{self.pmid}"
            return handle if self.section is None else f"{handle}-S{self.section}"
        if self.status is SourceStatus.DOCUMENT:
            handle = HANDLE_PREFIX + digest((self.canonical_url, self.content_sha256))[:16]
            return handle if self.section is None else f"{handle}-S{self.section}"
        return HANDLE_PREFIX + self.identity[:16]

    @property
    def selectable(self):
        return bool(self.excerpt) and (
            self.status in {SourceStatus.ABSTRACT, SourceStatus.DOCUMENT}
            or (self.status is SourceStatus.FULL_TEXT and self.section is not None))

    def section_capture(self, number: int):
        """Select one exact, numbered section from a retained document."""
        if (self.status not in {SourceStatus.FULL_TEXT, SourceStatus.DOCUMENT}
                or type(number) is not int or not 1 <= number <= len(self.sections)):
            raise ResearchError("research_select_current_evidence")
        section = self.sections[number - 1]
        selection = "selected_page_only" if self.status is SourceStatus.DOCUMENT else "selected_section_only"
        omissions = (*self.omissions, selection)
        if section.truncated:
            omissions += ("excerpt_truncated",)
        return replace(self, excerpt=section.text, omissions=omissions, sections=(), section=number,
                       section_heading=section.heading, document_revision=self.identity)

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
        if not self.selectable:
            raise ResearchError("research_select_current_evidence")
        evidence = {
            "citation": f"[{self.handle}]", "title": self.title, "url": self.canonical_url,
            "pmid": self.pmid, "doi_reported_by_index": self.doi,
            "evidence": self.status.value, "observed_at": self.observed_at,
            "limitations": self.omissions, "excerpt": self.excerpt,
        }
        if self.publication is not None:
            evidence["publication_reported_by_index"] = {
                key: value for key, value in asdict(self.publication).items() if value is not None}
        if self.section is not None:
            evidence.update(section=self.section_heading, license=self.license_url,
                            document_capture=self.document_revision)
        if self.status is SourceStatus.DOCUMENT:
            evidence.update(section=self.section_heading, content_type=self.content_type,
                            content_sha256=self.content_sha256, content_bytes=self.content_bytes)
            if self.section is not None:
                evidence["final_url"] = self.final_url
        if self.pdf_selected_range is not None:
            evidence.update(pdf_page=self.section, pdf_page_count=self.pdf_page_count,
                            pdf_selected_range=self.pdf_selected_range, retrieval_receipt=self.receipt_id,
                            extraction_origin="embedded PDF text layer")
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
    authorization_id: str = ""
    grant_id: str | None = None

    def audit(self):
        attempt = self.attempted_at or "not attempted"
        return (f"{self.preview.review(audit=True)}\nStatus {self.status.value}\n"
                f"Dispatch {attempt}\nHTTP response received {self.response_received}\n"
                f"Completed {self.completed_at}\nSession permission used {self.grant_used}"
                f"\nAuthorization {self.authorization_id or 'none'}"
                f"\nSession permission ID {self.grant_id or 'none'}"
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

    @property
    def context_characters(self):
        return sum(len(source.context().text) for source in self.sources)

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

    def target(self, operation: ResearchOperation, value: str, *, pmcid: str | None = None) -> ResearchTarget: ...

    def execute(self, preview: ResearchPreview, *, cancelled: Callable[[], bool],
                before_send: Callable[[], None], on_response: Callable[[], None]
                ) -> tuple[ResearchSource, ...] | _DownloadedPDF: ...


@dataclass(slots=True)
class _Operation:
    preview: ResearchPreview
    backend: ResearchBackend
    token: CancellationToken
    caller_token: CancellationToken | None
    authorization_id: str
    grant_id: str | None
    defer_publication: bool
    attempted_at: str | None = None
    response_received: bool = False

    def cancelled(self):
        return self.token.cancelled or (
            self.caller_token is not None and self.caller_token.cancelled)


@dataclass(slots=True)
class _RetainedPDF:
    body: bytes
    extraction: PDFExtraction | None = None
    revision: str = ""
    pdf_revision: int | None = None
    staged: tuple[ResearchSource, ...] = ()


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


def configured_backend(settings, channel, document_url=None, *, defer_pdf=False):
    """Resolve an explicit route without making a network request."""
    from .research_documents import PublicDocument
    from .research_europe_pmc import EuropePMC
    from .research_providers import Marginalia, Mwmbl, PubMed, SearXNG

    if document_url is not None:
        if defer_pdf:
            return PublicDocument(document_url, defer_pdf=True, pdf_limits=settings.pdf_limits)
        return PublicDocument(document_url)
    if channel is ResearchChannel.WEB:
        if settings.general_backend == "marginalia":
            return Marginalia(results=settings.max_results)
        if settings.general_backend == "mwmbl":
            return Mwmbl(results=settings.max_results)
        if settings.general_backend != "searxng":
            raise ResearchError("research_general_backend_unavailable")
        return SearXNG(settings.searxng_instance, settings.searxng_engine,
                       results=settings.max_results, language=settings.search_language)
    if settings.scholarly_backend == "pubmed":
        return PubMed(results=settings.max_results)
    return EuropePMC(results=settings.max_results)


class ResearchSession:
    """One active owner, one pending Preview and one in-flight operation."""
    def __init__(self, state: StateStore, backend: ResearchBackend | None = None, *,
                 conversation_id: str | None = None, clock=monotonic, backend_factory=None):
        self._state = state
        self._backend = backend
        self._backend_factory = backend_factory
        self._clock = clock
        self._owner = uuid4().hex
        self._conversation = conversation_id or uuid4().hex
        self._lock = RLock()
        self._closed = self._enabled = False
        self._pending = self._pending_backend = self._authorization = self._grant = self._active = None
        self._completed = self._pending_publication = None
        self._audit = deque(maxlen=32)
        self._evidence: dict[str, ResearchSource] = {}
        self._pdfs: dict[str, _RetainedPDF] = {}

    @property
    def enabled(self):
        with self._lock:
            return self._enabled

    @property
    def conversation_id(self) -> str:
        return self._conversation

    @property
    def route(self):
        try:
            return self.route_for()
        except ResearchError:
            return None

    def route_for(self, channel=ResearchChannel.SCHOLARLY):
        with self._lock:
            return self._backend_for(channel).route

    def _backend_for(self, channel, document_url=None):
        if self._backend_factory is not None:
            try:
                settings, _revision = self._state.research_configuration()
                return self._backend_factory(settings, channel, document_url)
            except StateError:
                raise ResearchError("research_policy_unavailable") from None
        if self._backend is None or channel is not ResearchChannel.SCHOLARLY or document_url is not None:
            raise ResearchError("research_general_backend_unavailable" if channel is ResearchChannel.WEB
                                else "research_backend_unavailable")
        return self._backend

    def _preview_backend(self, preview):
        document_url = preview.target.value if preview.operation is ResearchOperation.DOCUMENT else None
        return self._backend_for(preview.channel, document_url)

    @property
    def receipts(self):
        with self._lock:
            return tuple(self._audit)

    @property
    def dispatch_started(self):
        with self._lock:
            return self._active is not None and self._active.attempted_at is not None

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
                    revision = self._policy()
                    backend = self._backend_for(grant.channel, grant.target_url or None)
                    if revision == grant.policy_revision and backend.route == grant.route:
                        return grant
                except ResearchError:
                    pass
                self.revoke()
            return None

    def grant_seconds_remaining(self, grant: ResearchGrant):
        with self._lock:
            return max(0, int(grant.expires_at - self._clock() + 0.999))

    @property
    def grant_end_reason(self):
        with self._lock:
            grant = self._grant
            if grant is None:
                return ""
            if self._clock() >= grant.expires_at:
                return "Research permission expired"
            if not grant.remaining:
                return "Research request limit reached"
            return ""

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
            self._pending = self._pending_backend = self._authorization = None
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
            self._pdfs.clear()

    def _snapshot(self):
        project = self._state.locations.project
        return (self._state.read(c.StateOwner.USER),
                None if project is None else self._state.read(c.StateOwner.PROJECT))

    def _policy(self):
        try:
            user, project = self._snapshot()
            if not user["privacy"]["allow_remote"]:
                raise ResearchPermissionError("user")
            if project is not None and not project["context_policy"].get("allow_remote", True):
                raise ResearchPermissionError("project")
            # Bind the shared state revision, including its ABA protection.
            # Generation profile locality and egress are evaluated by Send.
            revision = digest((user, project))
            if revision != digest(self._snapshot()):
                raise ResearchError("research_settings_changed")
            return revision
        except ResearchError:
            raise
        except (StateError, ValueError, TypeError):
            raise ResearchError("research_policy_unavailable") from None

    def _project(self):
        root = self._state.locations.project
        return None if root is None else str(root.parent.parent)

    def _available(self):
        if self._closed:
            raise ResearchError("research_session_closed")
        if not self._enabled:
            raise ResearchError("research_disabled")

    def prepare(self, operation: ResearchOperation, value: str | ResearchSource, *,
                disclosure: Disclosure = Disclosure.REVIEW_EACH, profile_id=None,
                channel=ResearchChannel.SCHOLARLY, review_disabled=False, provider_id=None,
                expect_pdf=False, publisher_pdf_source: ResearchSource | None = None) -> ResearchPreview:
        """Bind supplied text or a selected source locally. profile_id is a legacy host argument."""
        with self._lock:
            self.cancel()
            if self._closed or not (review_disabled and disclosure is Disclosure.PUBLIC):
                self._available()
            if type(disclosure) is not Disclosure or type(channel) is not ResearchChannel:
                raise ResearchError("research_invalid_disclosure")
            if type(operation) is not ResearchOperation:
                raise ResearchError("research_operation_unsupported")
            source = value if type(value) is ResearchSource else None
            if publisher_pdf_source is not None:
                if (source is not None or operation is not ResearchOperation.DOCUMENT or not expect_pdf
                        or type(publisher_pdf_source) is not ResearchSource
                        or value != publisher_pdf_source.publisher_pdf_url
                        or not self._has_source(publisher_pdf_source)):
                    raise ResearchError("research_source_not_current")
                source = publisher_pdf_source
            if source is not None:
                if operation is ResearchOperation.SEARCH or not self._has_source(source):
                    raise ResearchError("research_source_not_current")
                if publisher_pdf_source is None:
                    value = source.canonical_url
            _validate_value(value, operation)
            revision = self._policy()
            backend = self._backend_for(channel, value if operation is ResearchOperation.DOCUMENT else None)
            route = backend.route
            if provider_id is not None and provider_id != route.backend_id:
                raise ResearchError("research_destination_not_permitted")
            if operation not in route.operations:
                if operation in {ResearchOperation.FULL_TEXT, ResearchOperation.FULL_TEXT_LOOKUP}:
                    raise ResearchError("research_full_text_provider_unsupported")
                raise ResearchError("research_operation_unsupported")
            if (operation in {ResearchOperation.RETRIEVE, ResearchOperation.FULL_TEXT_LOOKUP}
                    and route.backend_id == "europe-pmc" and re.fullmatch(r"[1-9][0-9]{0,11}", value)):
                value = f"https://europepmc.org/article/MED/{value}"
            if operation is ResearchOperation.FULL_TEXT:
                if source is None or source.publication is None or not source.publication.full_text_eligible:
                    raise ResearchError("research_full_text_unavailable")
                target = backend.target(operation, value, pmcid=source.publication.pmcid)
            else:
                target = backend.target(operation, value)
            if revision != self._policy():
                raise ResearchError("research_settings_changed")
            if source is not None:
                target = replace(target, source_revision=source.identity)
            discovery_grant_id = None
            if (operation is ResearchOperation.DOCUMENT and source is not None
                    and source.status is SourceStatus.DISCOVERED and disclosure is Disclosure.PUBLIC):
                discovery_grant_id = next((receipt.grant_id for receipt in reversed(self._audit)
                    if receipt.preview.preview_id == source.receipt_id
                    and receipt.preview.operation is ResearchOperation.SEARCH
                    and receipt.preview.channel is ResearchChannel.WEB
                    and receipt.preview.policy_revision == revision
                    and receipt.status is ResearchStatus.COMPLETED), None)
            pdf = operation is ResearchOperation.DOCUMENT and (
                expect_pdf is True or urlsplit(target.outbound_url).path.lower().endswith(".pdf")
                or (source is not None and source.publisher_pdf_url == target.outbound_url))
            preview = ResearchPreview(self._owner, self._conversation, self._project(), operation,
                route, target, disclosure, revision, uuid4().hex, channel, discovery_grant_id, pdf)
            if self._grant is not None and self._grant.policy_revision != revision:
                self._grant = None
            self._pending, self._pending_backend = preview, backend
            return preview

    def _check_current(self, preview, *, review_disabled=False):
        if self._closed or not review_disabled:
            self._available()
        if self._policy() != preview.policy_revision:
            raise ResearchError("research_settings_changed")
        backend = self._preview_backend(preview)
        if backend.route.destination != preview.route.destination:
            raise ResearchError("research_destination_not_permitted")
        if backend.route != preview.route:
            raise ResearchError("research_settings_changed")
        return backend

    def continue_full_text(self, result: ResearchResult) -> ResearchPreview:
        """Bind the optional XML GET to the just-delivered metadata result."""
        with self._lock:
            if (self._completed is not result or self._pending_publication is not None
                    or result.receipt.preview.operation is not ResearchOperation.FULL_TEXT_LOOKUP
                    or len(result.sources) != 1):
                raise ResearchError("research_source_not_current")
            self._check_current(result.receipt.preview)
            return self.prepare(ResearchOperation.FULL_TEXT, result.sources[0],
                                disclosure=result.receipt.preview.disclosure, channel=result.receipt.preview.channel)

    def _reviewed(self, preview):
        if preview is None or preview is not self._pending:
            raise ResearchError("research_preview_expired")
        self._check_current(preview)

    def grant(self, preview: ResearchPreview, *, explicit: bool = False) -> ResearchGrant:
        """Retain a single-operation public grant for hosts that choose that scope."""
        with self._lock:
            self._reviewed(preview)
            if explicit is not True or preview.disclosure is not Disclosure.PUBLIC:
                raise ResearchError("research_explicit_public_grant_required")
            return self._grant_for(preview.route, (preview.operation,), preview.policy_revision,
                                   preview.channel, self._grant_target(preview))

    def grant_public(self, *, explicit: bool = False, preview=None, allow_selected_documents=False) -> ResearchGrant:
        """Activate the route. Hosts may explicitly approve reads of its selected Web results."""
        with self._lock:
            if explicit is not True:
                raise ResearchError("research_explicit_public_grant_required")
            if self._closed:
                raise ResearchError("research_session_closed")
            if preview is None:
                route, revision = self.route_for(), self._policy()
                channel, target_url = ResearchChannel.SCHOLARLY, ""
            else:
                if preview is not self._pending or preview.disclosure is not Disclosure.PUBLIC:
                    raise ResearchError("research_preview_expired")
                self._check_current(preview, review_disabled=True)
                route, revision = preview.route, preview.policy_revision
                channel, target_url = preview.channel, self._grant_target(preview)
            grant = self._grant_for(route, route.operations, revision, channel, target_url,
                allow_selected_documents=(allow_selected_documents is True and channel is ResearchChannel.WEB
                                          and ResearchOperation.SEARCH in route.operations and not target_url))
            self._enabled = True
            return grant

    @staticmethod
    def _grant_target(preview):
        return preview.target.outbound_url if preview.operation is ResearchOperation.DOCUMENT else ""

    def _grant_for(self, route, operations, revision, channel, target_url, *, allow_selected_documents=False):
        if self._active is not None:
            raise ResearchError("research_busy")
        self._authorization = None
        self._grant = ResearchGrant(uuid4().hex, self._owner, self._conversation, self._project(),
            operations, route, revision, self._clock() + GRANT_SECONDS,
            1 if target_url else GRANT_REQUESTS, target_url, channel, allow_selected_documents)
        return self._grant

    def _check_grant(self, preview, grant_id, *, dispatched=False):
        grant = self._grant
        if (grant is None or grant.grant_id != grant_id or not grant.matches(preview)
                or self._clock() >= grant.expires_at or (not dispatched and not grant.remaining)
                or preview.disclosure is not Disclosure.PUBLIC):
            raise ResearchError("research_grant_unavailable_or_expired")
        if (preview.discovery_grant_id is not None and grant.allow_selected_documents
                and self._backend_for(grant.channel).route != grant.route):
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
                        self._pending = self._pending_backend = None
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
            self._active = run = _Operation(preview, self._pending_backend, CancellationToken(),
                                            cancellation, authorization.decision_id,
                                            authorization.grant_id, defer_publication)
            self._pending = self._pending_backend = self._authorization = None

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
            from .research_documents import _DownloadedPDF

            pdf_body = None
            if type(sources) is _DownloadedPDF:
                pdf_body, sources = sources.body, (sources.source,)
                if (preview.operation is not ResearchOperation.DOCUMENT
                        or preview.route.pdf_download_limits is None or type(pdf_body) is not bytes
                        or type(sources[0]) is not ResearchSource
                        or sources[0].content_bytes != len(pdf_body)
                        or sources[0].pdf_page_count is None):
                    raise ResearchError("research_invalid_backend_result")
            if (run.attempted_at is None or type(sources) is not tuple
                    or len(sources) > (preview.route.limits.results if
                        preview.operation is ResearchOperation.SEARCH else 1)
                    or any(type(source) is not ResearchSource for source in sources)):
                raise ResearchError("research_invalid_backend_result")
            error = ""
        except ResearchError as exc:
            sources, error, pdf_body = (), exc.code, None
        except (KeyboardInterrupt, SystemExit):
            run.token.cancel()
            self._finish(run, (), "research_cancelled")
            raise
        except Exception:
            sources, error, pdf_body = (), "research_backend_failed", None
        return self._finish(run, sources, error, pdf_body)

    def _check_operation(self, run):
        if run.cancelled():
            raise ResearchError("research_cancelled")
        self._check_current(run.preview)
        if run.grant_id is not None:
            self._check_grant(run.preview, run.grant_id, dispatched=run.attempted_at is not None)

    def _finish(self, run, sources, error, pdf_body=None):
        with self._lock:
            preview = run.preview
            try:
                self._check_operation(run)
            except ResearchError as exc:
                sources, error = (), exc.code
            origin = self._evidence.get(preview.target.source_revision)
            indexed_pdf = (preview.expect_pdf and origin is not None
                           and origin.publisher_pdf_url == preview.target.outbound_url)
            if (sources and preview.target.source_revision
                    and (origin is None or (not indexed_pdf and not sources[0].matches_publication(origin)))):
                sources, error = (), "research_record_identity_mismatch"
            completed = _now()
            status = {
                "research_cancelled": ResearchStatus.CANCELLED,
                "research_settings_changed": ResearchStatus.STALE,
                "research_grant_unavailable_or_expired": ResearchStatus.STALE,
            }.get(error, ResearchStatus.FAILED if error else
                  (ResearchStatus.COMPLETED if sources else ResearchStatus.EMPTY))
            receipt = ResearchReceipt(preview, status, run.attempted_at, completed,
                                      error, run.response_received, run.grant_id is not None,
                                      run.authorization_id, run.grant_id)
            if sources:
                if preview.operation is ResearchOperation.SEARCH:
                    query = preview.target.value
                else:
                    query = None if origin is None else origin.search_query
                if preview.operation is ResearchOperation.FULL_TEXT and origin is not None:
                    sources = (replace(sources[0], title=origin.title, doi=origin.doi,
                                       publication=origin.publication, publisher_url=origin.publisher_url,
                                       publisher_pdf_url=origin.publisher_pdf_url),)
                if pdf_body is not None and origin is not None:
                    sources = (replace(sources[0], title=origin.title, doi=origin.doi, pmid=origin.pmid,
                                       publication=origin.publication,
                                       publisher_url=origin.publisher_url),)
                sources = tuple(replace(source, provider=preview.route.backend_id,
                    final_url=preview.target.outbound_url, search_query=query,
                    observed_at=completed, receipt_id=preview.preview_id) for source in sources)
                if not run.defer_publication:
                    self._retain(sources, pdf_body)
            if not self._closed:
                self._audit.append(receipt)
            self._active = None
            result = ResearchResult(receipt, sources)
            self._completed = result if not error else None
            self._pending_publication = (result, run, pdf_body) if run.defer_publication and not error else None
            return result

    def _retain(self, sources, pdf_body=None):
        for source in sources:
            self._evidence[source.identity] = source
        if pdf_body is not None:
            self._pdfs[sources[0].identity] = _RetainedPDF(pdf_body)
        while len(self._pdfs) > MAX_RETAINED_PDFS:
            discarded = next(iter(self._pdfs))
            del self._pdfs[discarded]
            self._evidence.pop(discarded, None)
        while len(self._evidence) > MAX_RETAINED_SOURCES:
            discarded = next(iter(self._evidence))
            del self._evidence[discarded]
            self._pdfs.pop(discarded, None)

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
            self._retain(result.sources, pending[2])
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

    def _retained_pdf(self, source: ResearchSource) -> _RetainedPDF:
        if (self._closed or type(source) is not ResearchSource or source.pdf_page_count is None
                or source.pdf_selected_range is not None):
            raise ResearchError("research_pdf_source_not_current")
        identity = source.identity
        capture = self._pdfs.get(identity)
        if capture is None or self._evidence.get(identity) != source:
            raise ResearchError("research_pdf_source_not_current")
        return capture

    def pdf_bytes(self, source: ResearchSource) -> bytes:
        """Get an exact current PDF's immutable bytes for the isolated viewer."""
        with self._lock:
            return self._retained_pdf(source).body

    def prepared_pdf_reviews(self, selection: ResearchSelection):
        """Return extraction reviews for the exact staged pages admitted to a request."""
        with self._lock:
            self.check_selection(selection, self._state, self._conversation)
            documents = dict.fromkeys(source.document_revision for source in selection.sources
                                      if source.pdf_selected_range is not None)
            return tuple(self._pdfs[identity].extraction for identity in documents)

    def _pdf_configuration(self):
        try:
            return self._state.pdf_configuration()
        except StateError:
            raise ResearchError("research_policy_unavailable") from None

    def invalidate_pdf_selection(self, source: ResearchSource):
        """Invalidate uncommitted review and staged evidence for a changed page range."""
        with self._lock:
            capture = self._retained_pdf(source)
            capture.extraction = None
            capture.revision = ""
            capture.pdf_revision = None
            capture.staged = ()

    def extract_pdf_selection(self, source: ResearchSource, first_page: int, last_page: int,
                              *, cancelled=lambda: False) -> PDFExtraction:
        """Review local text for a selected inclusive range. This never stages evidence."""
        from .research_pdf import extract_pdf_range

        with self._lock:
            capture = self._retained_pdf(source)
            limits, pdf_revision = self._pdf_configuration()
            revision = uuid4().hex
            capture.extraction, capture.revision, capture.staged = None, revision, ()

        def stale():
            with self._lock:
                return (self._pdfs.get(source.identity) is not capture or capture.revision != revision)

        extraction = extract_pdf_range(capture.body, source, first_page, last_page, limits=limits,
                                       cancelled=lambda: cancelled() or stale())
        with self._lock:
            if stale() or cancelled() or self._pdf_configuration()[1] != pdf_revision:
                raise ResearchError("research_pdf_selection_stale")
            capture.extraction = extraction
            capture.pdf_revision = pdf_revision
        return extraction

    def stage_pdf_selection(self, extraction: PDFExtraction, *, pages: tuple[int, ...] | None = None
                            ) -> tuple[ResearchSource, ...]:
        """Explicitly stage reviewed physical pages. Model admission is a separate step."""
        from .research_pdf import PDFExtraction

        with self._lock:
            if type(extraction) is not PDFExtraction:
                raise ResearchError("research_pdf_selection_stale")
            source = extraction.source
            capture = self._retained_pdf(source)
            if capture.extraction is not extraction or capture.pdf_revision != self._pdf_configuration()[1]:
                raise ResearchError("research_pdf_selection_stale")
            readable = {page.page_number: page for page in extraction.pages if page.text}
            if pages is None:
                pages = tuple(readable)
            if (type(pages) is not tuple or not pages or any(type(page) is not int for page in pages)
                    or len(set(pages)) != len(pages) or any(page not in readable for page in pages)):
                raise ResearchError("research_select_current_evidence")
            captured = []
            for number in sorted(pages):
                page = readable[number]
                omissions = extraction.omissions + (("excerpt_truncated",) if page.truncated else ())
                captured.append(replace(source, excerpt=page.text, omissions=omissions, section=number,
                    section_heading=f"PDF page {number}", document_revision=source.identity,
                    pdf_selected_range=(extraction.first_page, extraction.last_page),
                    pdf_selection_revision=capture.revision))
            sources = tuple(captured)
            self._check_pdf_evidence_budget(sources)
            try:
                validate_context(tuple(page.context() for page in sources), ContextBudget())
            except PromptError:
                raise ResearchError("research_pdf_evidence_over_budget") from None
            capture.staged = sources
            return sources

    def _check_pdf_evidence_budget(self, sources):
        selected = tuple(source for source in sources if source.pdf_selected_range is not None)
        if selected and sum(len(source.excerpt) for source in selected) > self._pdf_configuration()[0].max_evidence_characters:
            raise ResearchError("research_pdf_evidence_over_budget")

    def _has_source(self, source):
        if source.pdf_selected_range is not None:
            capture = self._pdfs.get(source.document_revision)
            return (capture is not None and source.pdf_selection_revision == capture.revision
                    and source in capture.staged and capture.pdf_revision == self._pdf_configuration()[1])
        if source.section is not None:
            parent = self._evidence.get(source.document_revision)
            return bool(parent and type(source.section) is int and 1 <= source.section <= len(parent.sections)
                        and parent.section_capture(source.section) == source)
        return self._evidence.get(source.identity) == source

    def has_source(self, source: ResearchSource) -> bool:
        """Check whether a retrieved record or staged page is still current."""
        with self._lock:
            try:
                return not self._closed and type(source) is ResearchSource and self._has_source(source)
            except ResearchError:
                return False

    def select(self, sources: tuple[ResearchSource, ...], *,
               budget: ContextBudget | None = None) -> ResearchSelection:
        selection = ResearchSelection(self, tuple(sources))
        self.check_selection(selection, self._state, self._conversation)
        try:
            validate_context(tuple(source.context() for source in selection.sources), budget or ContextBudget())
        except PromptError:
            raise ResearchError("research_selection_over_budget") from None
        return selection

    def check_selection(self, selection, state, conversation_id):
        with self._lock:
            sources = selection.sources
            if (self._closed or selection.owner is not self or state is not self._state
                    or self._conversation != conversation_id):
                raise ResearchError("research_evidence_scope_changed")
            if (type(sources) is not tuple or not 1 <= len(sources) <= MAX_RETAINED_SOURCES or
                    any(type(source) is not ResearchSource for source in sources) or
                    any(not self._has_source(source) or not source.selectable
                        or not 0 < len(source.excerpt) <= MAX_EXCERPT_CHARS for source in sources)):
                raise ResearchError("research_select_current_evidence")
            if len({source.handle for source in sources}) != len(sources):
                raise ResearchError("research_duplicate_citation_marker")
            self._check_pdf_evidence_budget(sources)
