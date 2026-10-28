"""Explicit session scientific memory. Pure values and transformations; no I/O.

References establish attribution, never semantic entailment or scientific truth.
The application owns explicit review actions and the current session pointer.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import StrEnum
from functools import cached_property

from .state import Conversation, _history_is_immutable, eligible_completed_pairs

POLICY = "scientific-memory-b1-v1"


class MemoryError(ValueError):
    """A bounded diagnostic without scientific text or private paths."""


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _plain(value):
    if is_dataclass(value):
        return {f.name: _plain(getattr(value, f.name)) for f in fields(value) if not f.name.startswith("_")}
    if isinstance(value, tuple):
        return [_plain(v) for v in value]
    return value


def identity(value) -> str:
    # The standard one-shot encoder preserves the exact canonical bytes without
    # retaining the recursive Python iterator closures between local actions.
    encoded = json.dumps(_plain(value), sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _strings(values):
    return type(values) is tuple and all(type(v) is str for v in values)


def _range(start, end, length):
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= length:
        raise MemoryError("invalid_memory_range")


class MemoryKind(StrEnum):
    DEFINITION = "definition"
    CONVENTION = "convention"
    ASSUMPTION = "assumption"
    HYPOTHESIS = "hypothesis"
    DECISION = "decision"
    PROPOSAL = "proposal"
    RESULT_CLAIM = "result_claim"
    REJECTED_ALTERNATIVE = "rejected_alternative"
    UNRESOLVED_QUESTION = "unresolved_question"
    VERSION_DEPENDENCY = "version_dependency"


@dataclass(frozen=True, slots=True)
class SnapshotRef:
    conversation_id: str
    project: str | None
    title: str
    created: str
    updated: str
    schema_version: int
    turn_count: int
    revision: str

    def __post_init__(self):
        if (not all(type(getattr(self, n)) is str for n in (
                "conversation_id", "title", "created", "updated", "revision"))
                or not self.conversation_id or (self.project is not None and type(self.project) is not str)
                or type(self.schema_version) is not int or type(self.turn_count) is not int
                or self.turn_count < 1):
            raise MemoryError("invalid_memory_snapshot")


@dataclass(frozen=True, slots=True)
class TurnSpanRef:
    snapshot: SnapshotRef
    turn_id: str
    ordinal: int
    request_id: str
    role: str
    status: str
    content_hash: str
    start: int
    end: int
    range_hash: str

    def __post_init__(self):
        if (type(self.snapshot) is not SnapshotRef or type(self.ordinal) is not int or self.ordinal < 0
                or not all(type(getattr(self, n)) is str for n in (
                    "turn_id", "request_id", "role", "status", "content_hash", "range_hash"))
                or not self.turn_id or not self.request_id):
            raise MemoryError("invalid_memory_turn_reference")
        _range(self.start, self.end, self.end)


@dataclass(frozen=True, slots=True)
class SourceSnapshot:
    """Projection of an already selected, verified inert attachment snapshot."""
    handle: str
    selected_path: str
    resolved_path: str
    raw_hash: str
    text_hash: str
    byte_count: int
    text: str
    start: int
    end: int
    total_chars: int
    scope: str
    losses: tuple[str, ...] = ()

    def __post_init__(self):
        if (not all(type(getattr(self, n)) is str for n in (
                "handle", "selected_path", "resolved_path", "raw_hash", "text_hash", "text", "scope"))
                or not _strings(self.losses) or self.losses
                or any(type(v) is not int for v in (self.byte_count, self.start, self.end, self.total_chars))
                or not self.handle or self.byte_count < 0 or self.end - self.start != len(self.text)):
            raise MemoryError("invalid_memory_source_snapshot")
        _range(self.start, self.end, self.total_chars)

    @property
    def revision(self):
        return identity((self.handle, self.selected_path, self.resolved_path, self.raw_hash,
            self.text_hash, self.byte_count, self.start, self.end, self.total_chars,
            self.scope, self.losses, text_hash(self.text)))


@dataclass(frozen=True, slots=True)
class SourceSpanRef:
    handle: str
    source_revision: str
    raw_hash: str
    text_hash: str
    start: int
    end: int
    range_hash: str

    def __post_init__(self):
        if not all(type(getattr(self, n)) is str and getattr(self, n) for n in (
                "handle", "source_revision", "raw_hash", "text_hash", "range_hash")):
            raise MemoryError("invalid_memory_source_reference")
        _range(self.start, self.end, self.end)


OriginRef = TurnSpanRef | SourceSpanRef


@dataclass(frozen=True)
class OriginView:
    conversation: Conversation
    sources: tuple[SourceSnapshot, ...] = ()

    def __post_init__(self):
        if (not _history_is_immutable(self.conversation)
                or type(self.sources) is not tuple or any(type(s) is not SourceSnapshot for s in self.sources)
                or len({s.handle for s in self.sources}) != len(self.sources)):
            raise MemoryError("invalid_memory_origins")

    @cached_property
    def revision(self):
        return identity((self._conversation_revision, tuple(s.revision for s in self.sources)))

    @cached_property
    def _conversation_revision(self):
        return self.conversation.revision

    @cached_property
    def snapshot(self):
        record = self.conversation
        return SnapshotRef(record.conversation_id, record.project, record.title, record.created,
            record.updated, record.schema_version, len(record.turns), self._conversation_revision)

    @cached_property
    def _eligible(self):
        return frozenset(t.turn_id for _, u, a in eligible_completed_pairs(self.conversation.turns) for t in (u, a))

    @cached_property
    def _ids(self):
        from types import MappingProxyType
        return MappingProxyType(dict(Counter(t.turn_id for t in self.conversation.turns)))

    @cached_property
    def _prefix_proofs(self):
        # Per-view hash states contain no transcript copies or approval state.
        # They are reusable only because the entire input passed History's exact
        # deep-immutability predicate before any identity was memoized.
        return {}

    def _prefix_revision(self, snap):
        """Exact existing History logical SHA256, sharing immutable prefix work."""
        header = dict(conversation_id=snap.conversation_id, created=snap.created,
            project=snap.project, schema_version=snap.schema_version, title=snap.title)
        encode = json.JSONEncoder(sort_keys=True, ensure_ascii=False,
            separators=(",", ":"), allow_nan=False).encode
        header_bytes = encode(header).encode("utf-8")
        states = self._prefix_proofs.get(header_bytes)
        if states is None:
            digest = hashlib.sha256(b'{"schema":1,"type":"dict","value":' +
                header_bytes[:-1] + b',"turns":[')
            prefixes = [digest.copy()]
            for ordinal, turn in enumerate(self.conversation.turns):
                if ordinal:
                    digest.update(b",")
                digest.update(encode(_plain(turn)).encode("utf-8"))
                prefixes.append(digest.copy())
            states = tuple(prefixes)
            self._prefix_proofs[header_bytes] = states
        digest = states[snap.turn_count].copy()
        digest.update(b'],"updated":' + encode(snap.updated).encode("utf-8") + b"}}")
        return digest.hexdigest()


def turn_span(view: OriginView, ordinal: int, start: int, end: int) -> TurnSpanRef:
    record = view.conversation
    if type(ordinal) is not int or not 0 <= ordinal < len(record.turns):
        raise MemoryError("invalid_memory_turn")
    turn = record.turns[ordinal]
    _range(start, end, len(turn.text))
    snapshot = view.snapshot
    ref = TurnSpanRef(snapshot, turn.turn_id, ordinal, turn.request_id, turn.role, turn.status,
        text_hash(turn.text), start, end, text_hash(turn.text[start:end]))
    resolve(ref, view)
    return ref


def source_span(source: SourceSnapshot, start: int, end: int) -> SourceSpanRef:
    _range(start, end, len(source.text))
    return SourceSpanRef(source.handle, source.revision, source.raw_hash, source.text_hash,
        source.start + start, source.start + end, text_hash(source.text[start:end]))


def resolve(ref: OriginRef, view: OriginView, proofs=None) -> str:
    """Resolve exact retained originals only. Never opens a source location."""
    if type(ref) is TurnSpanRef:
        record, snap = view.conversation, ref.snapshot
        if (type(snap) is not SnapshotRef or record.conversation_id != snap.conversation_id
                or record.project != snap.project or type(snap.turn_count) is not int
                or not 0 <= ref.ordinal < snap.turn_count <= len(record.turns)):
            raise MemoryError("memory_origin_scope_or_snapshot")
        proofs = {} if proofs is None else proofs
        if snap not in proofs:
            if snap != view.snapshot and view._prefix_revision(snap) != snap.revision:
                raise MemoryError("memory_origin_changed")
            # A currently eligible adjacent pair is eligible in every exact
            # prefix containing its Assistant ordinal: both turns precede the
            # boundary, and uniqueness in the full input implies uniqueness in
            # that prefix. No growing eligibility set is copied per snapshot.
            proofs[snap] = view._eligible
        if "current_ids" not in proofs:
            proofs["current_ids"] = view._ids
            proofs["current_eligible"] = view._eligible
        turn = record.turns[ref.ordinal]
        if (proofs["current_ids"].get(ref.turn_id, 0) != 1
                or (turn.turn_id, turn.request_id, turn.role, turn.status) !=
                    (ref.turn_id, ref.request_id, ref.role, ref.status)
                or turn.status != "completed" or turn.role not in {"user", "assistant"}
                or text_hash(turn.text) != ref.content_hash
                or (turn.role == "assistant" and (turn.turn_id not in proofs[snap]
                    or turn.turn_id not in proofs["current_eligible"]))):
            raise MemoryError("memory_turn_not_eligible")
        _range(ref.start, ref.end, len(turn.text))
        text = turn.text[ref.start:ref.end]
    elif type(ref) is SourceSpanRef:
        source = next((s for s in view.sources if s.handle == ref.handle), None)
        if source is None:
            raise MemoryError("memory_source_not_currently_selected")
        if (source.revision != ref.source_revision or source.raw_hash != ref.raw_hash
                or source.text_hash != ref.text_hash):
            raise MemoryError("memory_source_changed")
        _range(ref.start - source.start, ref.end - source.start, len(source.text))
        text = source.text[ref.start - source.start:ref.end - source.start]
    else:
        raise MemoryError("invalid_memory_reference")
    if text_hash(text) != ref.range_hash:
        raise MemoryError("memory_range_changed")
    return text


@dataclass(frozen=True, slots=True)
class Qualifier:
    name: str
    value: str
    origins: tuple[OriginRef, ...] = ()
    user_assertion: bool = False

    def __post_init__(self):
        if (self.name not in {"symbol", "unit_text", "scope_text"} or type(self.value) is not str
                or not self.value or type(self.origins) is not tuple or type(self.user_assertion) is not bool
                or any(type(r) not in {TurnSpanRef, SourceSpanRef} for r in self.origins)
                or (not self.origins and not self.user_assertion)):
            raise MemoryError("invalid_memory_qualifier")


@dataclass(frozen=True, slots=True)
class Relation:
    kind: str
    record_id: str
    revision: str

    def __post_init__(self):
        if (self.kind not in {"depends_on", "contradicts", "supersedes"}
                or type(self.record_id) is not str or not self.record_id or type(self.revision) is not str):
            raise MemoryError("invalid_memory_relation")


@dataclass(frozen=True)
class MemoryContent:
    record_id: str
    owner_epoch: str
    conversation_id: str
    project: str | None
    kind: MemoryKind
    statement: str
    origins: tuple[OriginRef, ...]
    evidence: tuple[str, ...]
    parent_revision: str = ""
    statement_form: str = "verbatim"
    disposition: str = "proposed"
    qualifiers: tuple[Qualifier, ...] = ()
    relations: tuple[Relation, ...] = ()
    fidelity_attested: bool = False
    supported_by_origin: bool = True
    declared_omissions: tuple[str, ...] = ()
    validation_status: str = "unverified"
    derivation: str = "explicit_capture_v1"
    schema_version: int = 1

    def __post_init__(self):
        if (type(self.kind) is not MemoryKind or self.schema_version != 1
                or type(self.schema_version) is not int
                or not all(type(v) is str and v for v in (self.record_id, self.owner_epoch,
                    self.conversation_id, self.statement)) or type(self.parent_revision) is not str
                or (self.project is not None and type(self.project) is not str)
                or self.statement_form not in {"verbatim", "user_paraphrase", "user_interpretation"}
                or self.disposition not in {"proposed", "adopted_for_work", "rejected_for_work"}
                or self.validation_status != "unverified"
                or self.derivation not in {"explicit_capture_v1", "user_edit_v1", "restore_v1", "withdraw_v1"}
                or type(self.fidelity_attested) is not bool or type(self.supported_by_origin) is not bool
                or type(self.origins) is not tuple or not self.origins
                or any(type(r) not in {TurnSpanRef, SourceSpanRef} for r in self.origins)
                or len(set(self.origins)) != len(self.origins)
                or not _strings(self.evidence) or len(self.evidence) != len(self.origins)
                or any(e not in {"user_assertion", "assistant_statement", "source_declaration_text", "quoted_report_text"}
                    for e in self.evidence)
                or not _strings(self.declared_omissions)
                or type(self.qualifiers) is not tuple or any(type(q) is not Qualifier for q in self.qualifiers)
                or type(self.relations) is not tuple or any(type(r) is not Relation for r in self.relations)
                or len(set(self.relations)) != len(self.relations)
                or any(r.record_id == self.record_id for r in self.relations)):
            raise MemoryError("invalid_scientific_memory_content")
        for ref, evidence in zip(self.origins, self.evidence, strict=True):
            allowed = ({"user_assertion"} if type(ref) is TurnSpanRef and ref.role == "user" else
                {"assistant_statement"} if type(ref) is TurnSpanRef else
                {"source_declaration_text", "quoted_report_text"})
            if evidence not in allowed:
                raise MemoryError("memory_evidence_authority_mismatch")

    @cached_property
    def content_hash(self):
        # Every public dataclass field participates, including scientific review details.
        return identity((POLICY, self))


@dataclass(frozen=True, slots=True)
class ReviewReceipt:
    action_id: str
    content_hash: str
    owner_epoch: str
    action: str = "approve_for_context"


@dataclass(frozen=True)
class MemoryRevision:
    content: MemoryContent
    receipt: ReviewReceipt
    state: str = "approved_for_context"

    def __post_init__(self):
        if (type(self.content) is not MemoryContent or type(self.receipt) is not ReviewReceipt
                or type(self.receipt.action_id) is not str or not self.receipt.action_id
                or self.receipt.content_hash != self.content.content_hash
                or self.receipt.owner_epoch != self.content.owner_epoch
                or (self.state, self.receipt.action) not in {
                    ("approved_for_context", "approve_for_context"), ("withdrawn", "withdraw")}):
            raise MemoryError("memory_review_receipt_mismatch")

    @cached_property
    def revision_hash(self):
        return identity((POLICY, self.content.content_hash, self.receipt, self.state))


@dataclass(frozen=True)
class MemorySession:
    owner_epoch: str
    conversation_id: str
    project: str | None
    revisions: tuple[MemoryRevision, ...] = ()
    heads: tuple[tuple[str, str], ...] = ()
    tombstones: tuple[str, ...] = ()

    def __post_init__(self):
        if (not all(type(v) is str and v for v in (self.owner_epoch, self.conversation_id))
                or (self.project is not None and type(self.project) is not str)
                or type(self.revisions) is not tuple or any(type(r) is not MemoryRevision for r in self.revisions)
                or type(self.heads) is not tuple or any(not _strings(h) or len(h) != 2 for h in self.heads)
                or len(dict(self.heads)) != len(self.heads) or not _strings(self.tombstones)):
            raise MemoryError("invalid_memory_session")
        known = {r.revision_hash: r for r in self.revisions}
        if len(known) != len(self.revisions):
            raise MemoryError("duplicate_memory_revision")
        for key, revision in self.heads:
            row = known.get(revision)
            if row is None or row.content.record_id != key:
                raise MemoryError("invalid_memory_head")
        for row in self.revisions:
            content = row.content
            if (content.owner_epoch, content.conversation_id, content.project) != (
                    self.owner_epoch, self.conversation_id, self.project):
                raise MemoryError("memory_session_scope_mismatch")

    @cached_property
    def revision(self):
        return identity((POLICY, self.owner_epoch, self.conversation_id, self.project, self.heads, self.tombstones))

    def head(self, record_id):
        return self._head_rows.get(record_id)

    @cached_property
    def _head_rows(self):
        from types import MappingProxyType
        known = {r.revision_hash: r for r in self.revisions}
        return MappingProxyType({key: known[revision] for key, revision in self.heads})

    @cached_property
    def _incoming(self):
        from types import MappingProxyType
        incoming = {}
        for row in self._head_rows.values():
            if row.state == "approved_for_context":
                for link in row.content.relations:
                    if link.kind in {"contradicts", "supersedes"}:
                        incoming.setdefault(link.record_id, []).append(link.kind)
        return MappingProxyType({key: tuple(values) for key, values in incoming.items()})


@dataclass(frozen=True)
class MemoryDraft:
    content: MemoryContent
    expected_session_revision: str
    expected_origin_revision: str


def _scope(session, view):
    if (session.conversation_id, session.project) != (view.conversation.conversation_id, view.conversation.project):
        raise MemoryError("memory_scope_mismatch")


def validate_content(content: MemoryContent, view: OriginView, proofs=None):
    if (content.conversation_id, content.project) != (view.conversation.conversation_id, view.conversation.project):
        raise MemoryError("memory_scope_mismatch")
    texts = tuple(resolve(ref, view, proofs) for ref in content.origins)
    if content.statement_form == "verbatim" and content.statement != texts[0]:
        raise MemoryError("memory_verbatim_changed")
    for qualifier in content.qualifiers:
        values = tuple(resolve(ref, view, proofs) for ref in qualifier.origins)
        if not qualifier.user_assertion and qualifier.value not in values:
            raise MemoryError("memory_qualifier_not_evidenced")


def propose_capture(session, view, ref, *, record_id, kind):
    _scope(session, view)
    if session.head(record_id) is not None or record_id in session.tombstones:
        raise MemoryError("memory_record_already_exists")
    evidence = ("user_assertion" if type(ref) is TurnSpanRef and ref.role == "user" else
        "assistant_statement" if type(ref) is TurnSpanRef else "source_declaration_text")
    content = MemoryContent(record_id, session.owner_epoch, session.conversation_id, session.project,
        MemoryKind(kind), resolve(ref, view), (ref,), (evidence,))
    return MemoryDraft(content, session.revision, view.revision)


def revise_record(session, view, record_id, *, from_revision=None, **changes):
    _scope(session, view)
    head = session.head(record_id)
    if head is None:
        raise MemoryError("memory_record_missing")
    original = head if from_revision is None else next(
        (r for r in session.revisions if r.revision_hash == from_revision and r.content.record_id == record_id), None)
    if original is None:
        raise MemoryError("memory_revision_missing")
    if set(changes) & {"origins", "record_id", "owner_epoch", "conversation_id", "project", "schema_version", "parent_revision"}:
        raise MemoryError("memory_origin_is_immutable")
    content = replace(original.content, parent_revision=head.revision_hash,
        derivation="user_edit_v1" if from_revision is None else "restore_v1", **changes)
    if content.statement != original.content.statement and content.statement_form == "verbatim":
        content = replace(content, statement_form="user_paraphrase", fidelity_attested=False)
    return MemoryDraft(content, session.revision, view.revision)


def publish_review(session, view, draft, *, action_id, explicit_action, decision_adopted=False):
    _scope(session, view)
    if (explicit_action is not True or draft.expected_session_revision != session.revision
            or draft.expected_origin_revision != view.revision):
        raise MemoryError("memory_review_changed_or_not_explicit")
    content = draft.content
    if content.record_id in session.tombstones:
        raise MemoryError("memory_record_deleted")
    head = session.head(content.record_id)
    if content.owner_epoch != session.owner_epoch or content.parent_revision != ("" if head is None else head.revision_hash):
        raise MemoryError("memory_review_cas_failed")
    if content.kind is MemoryKind.DECISION and content.disposition == "adopted_for_work" and decision_adopted is not True:
        raise MemoryError("memory_explicit_decision_required")
    validate_content(content, view, {})
    _validate_relations(session, content)
    receipt = ReviewReceipt(action_id, content.content_hash, session.owner_epoch)
    row = MemoryRevision(content, receipt)
    heads = dict(session.heads)
    heads[content.record_id] = row.revision_hash
    return replace(session, revisions=(*session.revisions, row), heads=tuple(heads.items()))


def _validate_relations(session, content):
    if not content.relations:
        return  # Removing all outgoing edges cannot introduce a cycle.
    known = {(r.content.record_id, r.revision_hash): r for r in session.revisions}
    for link in content.relations:
        if (link.record_id, link.revision) not in known:
            raise MemoryError("memory_relation_missing")
    graph = {key: [r.record_id for r in session.head(key).content.relations if r.kind != "contradicts"]
        for key, _ in session.heads}
    graph[content.record_id] = [r.record_id for r in content.relations if r.kind != "contradicts"]
    active, done = set(), set()
    def visit(key):
        if key in active:
            raise MemoryError("memory_dependency_cycle")
        if key not in done:
            active.add(key)
            for target in graph.get(key, ()):
                visit(target)
            active.remove(key)
            done.add(key)
    for key in graph:
        visit(key)


def withdraw(session, record_id, *, expected_revision, action_id):
    if expected_revision != session.revision:
        raise MemoryError("memory_review_cas_failed")
    head = session.head(record_id)
    if head is None:
        raise MemoryError("memory_record_missing")
    content = replace(head.content, parent_revision=head.revision_hash, derivation="withdraw_v1")
    row = MemoryRevision(content, ReviewReceipt(action_id, content.content_hash, session.owner_epoch, "withdraw"), "withdrawn")
    heads = dict(session.heads)
    heads[record_id] = row.revision_hash
    return replace(session, revisions=(*session.revisions, row), heads=tuple(heads.items()))


def delete_payloads(session, record_ids=(), *, origin_handles=()):
    """Remove every affected retained revision and dependent payload, not just heads."""
    removed = set(record_ids)
    for row in session.revisions:
        refs = (*row.content.origins, *(ref for q in row.content.qualifiers for ref in q.origins))
        if any(origin_key(ref) in origin_handles for ref in refs):
            removed.add(row.content.record_id)
    while True:
        extra = {r.content.record_id for r in session.revisions
            if any(link.record_id in removed for link in r.content.relations)} - removed
        if not extra:
            break
        removed.update(extra)
    return replace(session, revisions=tuple(r for r in session.revisions if r.content.record_id not in removed),
        heads=tuple(h for h in session.heads if h[0] not in removed),
        tombstones=tuple(dict.fromkeys((*session.tombstones, *sorted(removed)))))


def origin_key(ref):
    return (f"conversation:{ref.snapshot.conversation_id}:{ref.turn_id}" if type(ref) is TurnSpanRef else ref.handle)


def reasons(session, row, view, proofs=None, _seen=()):
    proofs = {} if proofs is None else proofs
    key = ("memory_reasons", row.revision_hash)
    if key in proofs:
        return proofs[key]
    result = []
    if row.content.record_id in _seen:
        return ("memory_dependency_cycle",)
    try:
        _scope(session, view)
        validate_content(row.content, view, proofs)
    except MemoryError as exc:
        result.append(str(exc))
    if row.state != "approved_for_context":
        result.append("memory_withdrawn")
    if (not row.content.supported_by_origin or
            (row.content.statement_form != "verbatim" and not row.content.fidelity_attested)):
        result.append("memory_unsupported_statement")
    heads = session._head_rows
    for link in row.content.relations:
        target = heads.get(link.record_id)
        if link.kind == "depends_on" and (target is None or target.revision_hash != link.revision
                or target.state != "approved_for_context"
                or reasons(session, target, view, proofs, (*_seen, row.content.record_id))):
            result.append("memory_stale_dependency")
        if link.kind == "contradicts" and target is not None and target.state == "approved_for_context":
            result.append("memory_conflict")
    for kind in session._incoming.get(row.content.record_id, ()):
        result.append("memory_superseded" if kind == "supersedes" else "memory_conflict")
    proofs[key] = tuple(dict.fromkeys(result))
    return proofs[key]


@dataclass(frozen=True)
class MemoryRequest:
    session: MemorySession
    origins: OriginView
    required: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()
    include_optional: bool = True

    def __post_init__(self):
        if (type(self.session) is not MemorySession or type(self.origins) is not OriginView
                or not _strings(self.required) or not _strings(self.excluded)
                or len(set(self.required)) != len(self.required) or len(set(self.excluded)) != len(self.excluded)
                or set(self.required) & set(self.excluded) or type(self.include_optional) is not bool
                or not set((*self.required, *self.excluded)) <= dict(self.session.heads).keys()):
            raise MemoryError("invalid_memory_request_selection")
        _scope(self.session, self.origins)

    def eligible(self):
        required, optional, omissions, proofs = [], [], [], {}
        for key, _ in self.session.heads:
            row = self.session.head(key)
            if key in self.excluded or (not self.include_optional and key not in self.required):
                why = ("memory_excluded_for_request",)
            else:
                why = reasons(self.session, row, self.origins, proofs)
            if why:
                if key in self.required:
                    raise MemoryError("required_memory_invalid:" + why[0])
                omissions.extend(f"memory:{key}:{code}" for code in why)
            elif key in self.required:
                required.append(row)
            else:
                optional.append(row)
        return tuple(required), tuple(optional), tuple(omissions)


def utf16_to_codepoint(text: str, offset: int) -> int:
    if type(offset) is not int or offset < 0:
        raise MemoryError("invalid_original_selection")
    units = 0
    for index, char in enumerate(text):
        if units == offset:
            return index
        units += 2 if ord(char) > 0xFFFF else 1
        if units > offset:
            raise MemoryError("selection_splits_surrogate")
    if units == offset:
        return len(text)
    raise MemoryError("invalid_original_selection")
