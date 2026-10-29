"""Inert source facts supplied by trusted callers, never acquisition or consent.

Hashes attest supplied bytes/text only. Evidence IDs refer to observations at
the existing acquisition/dispatch boundaries; they are not permission tokens or
proof of scientific producer provenance. No state transition is performed here.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum

from . import contracts as c
from .prompts import text_hash


class SourceState(StrEnum):
    REFERENCED = "referenced"
    CONSULTED = "consulted"
    TRANSMITTED = "transmitted"


class Knowledge(StrEnum):
    KNOWN = "known"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


def _validate_hash(value: str) -> None:
    if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise ValueError("invalid_source_hash")


@dataclass(frozen=True, slots=True)
class CapturedRevision(c._Value):
    """Identity of captured original bytes, including a partial byte extent.

    Offsets are zero-based and half-open. Unknown total size never implies a
    full file capture. A revision label is caller metadata, separate from SHA256.
    """

    raw_hash: str
    byte_length: int
    byte_start: int = 0
    total_bytes: int | None = None
    revision_id: str | None = None

    def __post_init__(self):
        super(CapturedRevision, self).__post_init__()
        _validate_hash(self.raw_hash)
        if (min(self.byte_length, self.byte_start) < 0
                or (self.total_bytes is not None
                    and self.total_bytes < self.byte_start + self.byte_length)
                or self.revision_id == ""):
            raise ValueError("invalid_captured_revision")

    @classmethod
    def from_bytes(cls, raw: bytes, *, byte_start=0, total_bytes=None, revision_id=None):
        """Hash already supplied bytes; do not infer their origin or completeness."""
        if type(raw) is not bytes:
            raise TypeError("immutable_original_bytes_required")
        return cls(hashlib.sha256(raw).hexdigest(), len(raw), byte_start, total_bytes, revision_id)


@dataclass(frozen=True, slots=True)
class SourceFragment(c._Value):
    """Exact extracted text and offsets in its normalized document or saved cell.

    Character offsets are zero-based, half-open Unicode code points, never byte
    offsets. Cell order is the saved document order; outputs are historical data.
    A missing cell ID is allowed for older saved notebooks; the index is required.
    """

    text: str
    start: int
    end: int
    cell_index: int | None = None
    cell_id: str | None = None
    cell_kind: str | None = None
    language: str | None = None

    def __post_init__(self):
        super(SourceFragment, self).__post_init__()
        if (not 0 <= self.start <= self.end or self.end - self.start != len(self.text)
                or self.cell_id == ""
                or (self.cell_index is None and (self.cell_id is not None or self.cell_kind is not None
                                                 or self.language is not None))
                or (self.language is not None and (not self.language.strip() or self.cell_kind != "code"))
                or (self.cell_index is not None
                    and (self.cell_index < 0 or self.cell_kind not in {"code", "markdown", "raw"}))):
            raise ValueError("invalid_source_fragment")

    @property
    def content_hash(self) -> str:
        return text_hash(self.text)

    @property
    def identity(self) -> str:
        return c.contract_hash(self)


def _ordered(fragments: tuple[SourceFragment, ...]) -> None:
    previous = None
    cells = {}
    for fragment in fragments:
        key = (-1 if fragment.cell_index is None else fragment.cell_index, fragment.start, fragment.end)
        if previous is not None and (key <= previous or (key[0] == previous[0] and key[1] < previous[2])):
            raise ValueError("source_fragments_must_be_ordered_and_disjoint")
        cell = (fragment.cell_id, fragment.cell_kind, fragment.language)
        if cells.setdefault(fragment.cell_index, cell) != cell:
            raise ValueError("inconsistent_saved_cell_identity")
        previous = key
    ids = [cell[0] for cell in cells.values() if cell[0] is not None]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate_saved_cell_id")


@dataclass(frozen=True, slots=True)
class SourceContent(c._Value):
    """Captured-byte identity and a separately identified extraction.

    Only fragments were consulted as text. The caller must describe extraction,
    normalization and known omissions, including omitted cells/outputs. Arbitrary
    extraction mappings are caller-attested, never reconstructed from a hash.
    """

    revision: CapturedRevision
    fragments: tuple[SourceFragment, ...]
    representation: str
    transformations: tuple[str, ...] = ()
    omissions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        super(SourceContent, self).__post_init__()
        if not self.representation.strip() or not self.fragments:
            raise ValueError("source_representation_and_extent_required")
        _ordered(self.fragments)
        cursors = {}
        for fragment in self.fragments:
            if fragment.start != cursors.get(fragment.cell_index, 0) and not self.omissions:
                raise ValueError("unconsulted_text_gap_requires_omission")
            cursors[fragment.cell_index] = fragment.end
        if (self.revision.total_bytes is None
                or self.revision.byte_start != 0
                or self.revision.byte_length != self.revision.total_bytes) and not self.limitations:
            raise ValueError("partial_or_unknown_byte_extent_requires_limitation")
        if any(not s.strip() for s in (*self.transformations, *self.omissions, *self.limitations)):
            raise ValueError("empty_source_evidence")

    @property
    def identity(self) -> str:
        return c.contract_hash(self)

    @classmethod
    def from_utf8(cls, raw: bytes, *, revision_id=None):
        """Represent a caller-supplied complete UTF-8 document, without reading it.

        BOM removal and newline conversion affect representation only; Unicode
        normalization is deliberately not performed. Invalid encodings fail.
        This constructs content, never a consultation or a transmission fact.
        """
        revision = CapturedRevision.from_bytes(raw, total_bytes=len(raw), revision_id=revision_id)
        text = raw.decode("utf-8-sig")
        transformations = ("utf8_bom_removed",) if raw.startswith(b"\xef\xbb\xbf") else ()
        if "\r" in text:
            text = text.replace("\r\n", "\n").replace("\r", "\n")
            transformations += ("newlines_to_lf",)
        return cls(revision, (SourceFragment(text, 0, len(text)),), "utf8-text-v1", transformations)


@dataclass(frozen=True, slots=True)
class ConsultationEvidence(c._Value):
    """Caller-recorded actual inspection and existing read-authority evidence IDs."""

    operation_id: str
    read_authorization_id: str
    content_identity: str

    def __post_init__(self):
        super(ConsultationEvidence, self).__post_init__()
        _validate_hash(self.content_identity)
        if not self.operation_id.strip() or not self.read_authorization_id.strip():
            raise ValueError("actual_authorized_consultation_evidence_required")


@dataclass(frozen=True, slots=True)
class TransmissionEvidence(c._Value):
    """Actual dispatched subset, not preparation, delivery or a new authorization.

    The caller supplies the existing Preview/ExecutionAuthorization hashes and
    real dispatch evidence. Status retains existing client outcome semantics:
    partial/failed/cancelled operations can have sent content, never imply full
    delivery. A cache hit without dispatch supplies no such evidence.
    """

    content_identity: str
    fragments: tuple[SourceFragment, ...]
    preview_hash: str
    authorization_hash: str
    route: c.RouteIdentity
    dispatch_id: str
    payload_hash: str
    outcome: c.CompletionStatus

    def __post_init__(self):
        super(TransmissionEvidence, self).__post_init__()
        for value in (self.content_identity, self.preview_hash, self.authorization_hash, self.payload_hash):
            _validate_hash(value)
        if not self.dispatch_id.strip() or not self.fragments or not any(f.text for f in self.fragments):
            raise ValueError("actual_dispatch_and_extent_required")
        _ordered(self.fragments)


@dataclass(frozen=True, slots=True)
class SourceFact(c._Value):
    """Source identity/authority with independently evidenced state, never grants.

    ArtifactTarget is reused: declarative ownership for declarations, USER or
    GENERATED for Python, USER for saved notebooks. source_handle records only
    a supplied upstream reference; its content/freshness remains unknown.
    """

    target: c.ArtifactTarget
    state: SourceState = SourceState.REFERENCED
    knowledge: Knowledge = Knowledge.UNKNOWN
    content: SourceContent | None = None
    consultation: ConsultationEvidence | None = None
    transmissions: tuple[TransmissionEvidence, ...] = ()
    evidence: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        super(SourceFact, self).__post_init__()
        t = self.target
        allowed = {
            c.ArtifactKind.PYTHON: {c.ArtifactOwnership.USER, c.ArtifactOwnership.GENERATED,
                                    c.ArtifactOwnership.UNKNOWN},
            c.ArtifactKind.MODELSPEC: {c.ArtifactOwnership.DECLARATIVE},
            c.ArtifactKind.EXPERIMENTSPEC: {c.ArtifactOwnership.DECLARATIVE},
            c.ArtifactKind.NOTEBOOK: {c.ArtifactOwnership.USER},
        }
        if (not t.handle.strip() or t.kind not in allowed or t.ownership not in allowed[t.kind]
                or t.source_handle == "" or t.source_handle == t.handle
                or (t.cell_ids and t.kind is not c.ArtifactKind.NOTEBOOK)
                or len(set(t.cell_ids)) != len(t.cell_ids)
                or any(not s.strip() for s in t.cell_ids)
                or any(not s.strip() for s in (*self.evidence, *self.limitations))):
            raise ValueError("invalid_scientific_source_identity")
        if self.state is SourceState.REFERENCED:
            if self.content is not None or self.consultation is not None or self.transmissions:
                raise ValueError("reference_is_not_consultation_or_transmission")
            if not self.evidence:
                raise ValueError("observed_reference_evidence_required")
            return
        if (self.knowledge is not Knowledge.KNOWN or self.content is None or self.consultation is None
                or self.consultation.content_identity != self.content.identity):
            raise ValueError("captured_content_and_authorized_inspection_required")
        notebook = t.kind is c.ArtifactKind.NOTEBOOK
        if any((f.cell_index is not None) != notebook for f in self.content.fragments):
            raise ValueError("source_kind_fragment_mismatch")
        if t.cell_ids and (not notebook or tuple(dict.fromkeys(
                f.cell_id for f in self.content.fragments)) != t.cell_ids):
            raise ValueError("selected_saved_cells_mismatch")
        if (self.state is SourceState.TRANSMITTED) != bool(self.transmissions):
            raise ValueError("transmitted_state_requires_actual_dispatch")
        for transmission in self.transmissions:
            if transmission.content_identity != self.content.identity:
                raise ValueError("transmitted_revision_mismatch")
            for sent in transmission.fragments:
                if not any((sent.cell_index, sent.cell_id, sent.cell_kind, sent.language)
                           == (f.cell_index, f.cell_id, f.cell_kind, f.language)
                           and f.start <= sent.start <= sent.end <= f.end
                           and sent.text == f.text[sent.start - f.start:sent.end - f.start]
                           for f in self.content.fragments):
                    raise ValueError("transmitted_content_was_not_consulted")

    @property
    def identity(self) -> str:
        return c.contract_hash(self)
