"""Reviewable History derivations. No provider, disk I/O or scientific Memory.

Manual v1 and generated v2 are RAM-only. Originals stay with their active owner;
every use resolves and verifies them again, independently of user review.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from . import contracts as c
from .contracts import contract_hash
from .prompts import SuppliedContext
from .state import Conversation, eligible_completed_pairs

SCHEMA = 1
MAX_RECORDS = 16
MAX_EXCERPTS = 16
MAX_TEXT = 12_000
DETECTION_TURNS = 128


@dataclass(frozen=True, slots=True)
class CompactionAdvice:
    recommended: bool
    sampled_pairs: int
    sampled_characters: int
    partial: bool
    budget_omission: bool


def detect(conversation, *, budget_omission=False):
    """Bounded local advice, without provider capacity or occupancy assumptions."""
    turns = conversation.turns[:DETECTION_TURNS]
    pairs = eligible_completed_pairs(turns)
    characters = sum(len(t.text) for _, u, a in pairs for t in (u, a))
    return CompactionAdvice(bool(len(pairs) > 2 and
        (len(pairs) >= 12 or characters >= 6000 or budget_omission)),
        len(pairs), characters, len(conversation.turns) > DETECTION_TURNS, bool(budget_omission))


def default_turns(conversation):
    """Old complete exchanges only, leaving two recent pairs; bounded RAM payload."""
    pairs = eligible_completed_pairs(conversation.turns[:DETECTION_TURNS])
    values, size = [], 0
    for _, user, answer in pairs[:-2]:
        cost = len(user.text) + len(answer.text)
        if size + cost > 10_000 or len(values) + 2 > MAX_EXCERPTS:
            break
        values.extend((user, answer))
        size += cost
    return tuple(values)


class CompactionError(ValueError):
    """Safe diagnostic; never includes original or synthesized content."""


def _hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class HistoryReference:
    conversation_id: str
    project: str | None
    revision: str
    turn_id: str
    ordinal: int
    request_id: str
    role: str
    turn_hash: str
    original_characters: int
    original_turns: int
    start: int
    end: int
    excerpt: str
    excerpt_hash: str
    persisted: bool


@dataclass(frozen=True, slots=True)
class GenerationEvidence:
    request_id: str
    preview_hash: str
    result_hash: str
    provenance: c.RouteProvenance
    resolved_model: str | None
    cached: bool | None
    original_text: str
    edited_text: str | None = None


@dataclass(frozen=True, slots=True)
class Compaction:
    compaction_id: str
    schema_version: int
    method: str
    project: str | None
    created: str
    references: tuple[HistoryReference, ...]
    text: str
    omissions: tuple[str, ...]
    reviewed_at: str | None = None
    generation: GenerationEvidence | None = None

    @property
    def revision(self):
        return contract_hash(asdict(self))


def _extract(references):
    return "\n\n".join(f"[{ref.conversation_id} / {ref.turn_id} / chars {ref.start}:{ref.end}]\n{ref.excerpt}"
                        for ref in references)


def _omissions(references):
    groups = {}
    for ref in references:
        groups.setdefault(ref.conversation_id, []).append(ref)
    return tuple(f"conversation={key}; omitted_turns={refs[0].original_turns - len({r.turn_id for r in refs})}; "
                 f"omitted_characters_in_selected_turns={sum(next(r.original_characters for r in refs if r.turn_id == tid) - sum(r.end - r.start for r in refs if r.turn_id == tid) for tid in {r.turn_id for r in refs})}"
                 for key, refs in groups.items())


def create(selections, *, method="extractive", text=""):
    """Consume the existing HistorySelection interface, preserving canonical order."""
    if method not in {"extractive", "user_synthesis"} or not 1 <= len(selections) <= MAX_EXCERPTS:
        raise CompactionError("compaction_method_or_selection_limit")
    references, spans, revisions = [], {}, {}
    for selection in selections:
        record = selection.conversation
        if type(record) is not Conversation:
            raise CompactionError("compaction_original_invalid")
        if revisions.setdefault(record.conversation_id, record.revision) != record.revision:
            raise CompactionError("compaction_mixed_original_revisions")
        eligible = {t.turn_id for _, user, answer in eligible_completed_pairs(record.turns) for t in (user, answer)}
        ordinal = next((i for i, t in enumerate(record.turns) if t.turn_id == selection.turn_id), -1)
        if ordinal < 0 or selection.turn_id not in eligible:
            raise CompactionError("compaction_turn_not_eligible")
        turn = record.turns[ordinal]
        start, end = selection.start, selection.end
        key = record.conversation_id, turn.turn_id
        if (type(start) is not int or type(end) is not int or not 0 <= start < end <= len(turn.text)
                or any(start < b and a < end for a, b in spans.get(key, ()))):
            raise CompactionError("compaction_invalid_or_overlapping_range")
        spans.setdefault(key, []).append((start, end))
        excerpt = turn.text[start:end]
        references.append(HistoryReference(record.conversation_id, record.project, record.revision,
            turn.turn_id, ordinal, turn.request_id, turn.role, _hash(turn.text), len(turn.text),
            len(record.turns), start, end, excerpt, _hash(excerpt), selection.persisted))
    references = tuple(sorted(references, key=lambda r: (r.conversation_id, r.ordinal, r.start)))
    if len({ref.project for ref in references}) != 1:
        raise CompactionError("compaction_scope_mismatch")
    derived = _extract(references) if method == "extractive" else text
    if (not isinstance(derived, str) or not derived.strip() or len(derived) > MAX_TEXT
            or sum(len(ref.excerpt) for ref in references) > MAX_TEXT):
        raise CompactionError("compaction_text_limit")
    return Compaction(str(uuid4()), SCHEMA, method, references[0].project,
        datetime.now(UTC).isoformat(), references, derived, _omissions(references))


def review(record):
    """Explicit local user review, distinct from selection and Send consent."""
    _validate(record)
    return replace(record, reviewed_at=datetime.now(UTC).isoformat())


def from_generated(prepared, outcome):
    """Admit only the actual complete result bound to this distinct operation."""
    _validate(prepared.original)
    contexts = prepared.generation.supplied_context
    if (prepared.original.method != "extractive" or len(contexts) != 1
            or contexts[0].handle != "compaction-originals:" + prepared.original.revision
            or contexts[0].text != rendered_text(prepared.original)):
        raise CompactionError("compaction_generation_original_mismatch")
    result = outcome.result
    if (result.status is not c.CompletionStatus.COMPLETED or outcome.incomplete is not None
            or result.request_id != prepared.preview.request.request_id
            or result.preview_hash != prepared.preview.preview_hash):
        raise CompactionError("compaction_generation_incomplete_or_mismatched")
    evidence = GenerationEvidence(result.request_id, result.preview_hash, contract_hash(result),
        result.provenance, outcome.resolved_model, outcome.cached, result.answer)
    record = replace(prepared.original, compaction_id=str(uuid4()), schema_version=2,
        method="llm_summary", created=datetime.now(UTC).isoformat(), text=result.answer,
        reviewed_at=None, generation=evidence)
    _validate(record)
    return record


def edit(record, text):
    _validate(record)
    if record.method != "llm_summary":
        raise CompactionError("compaction_generated_record_required")
    value = replace(record, text=text, reviewed_at=None, generation=replace(record.generation,
        edited_text=None if text == record.generation.original_text else text))
    _validate(value)
    return value


def _validate(record):
    if (type(record) is not Compaction or type(record.schema_version) is not int
            or (record.schema_version, record.method) not in {(1, "extractive"), (1, "user_synthesis"), (2, "llm_summary")}
            or (record.method != "llm_summary" and record.generation is not None)
            or type(record.references) is not tuple or not 1 <= len(record.references) <= MAX_EXCERPTS
            or any(type(ref) is not HistoryReference or ref.project != record.project
                or type(ref.persisted) is not bool
                or any(type(v) is not int for v in (ref.ordinal, ref.start, ref.end, ref.original_characters, ref.original_turns))
                or not isinstance(ref.excerpt, str) for ref in record.references)
            or not isinstance(record.text, str) or not record.text.strip() or len(record.text) > MAX_TEXT
            or sum(len(ref.excerpt) for ref in record.references) > MAX_TEXT
            or record.omissions != _omissions(record.references)
            or (record.method == "extractive" and record.text != _extract(record.references))):
        raise CompactionError("compaction_invalid")
    if record.method == "llm_summary":
        g = record.generation
        if (type(g) is not GenerationEvidence or not g.request_id.startswith("compaction-")
                or not g.preview_hash or not g.result_hash or type(g.provenance) is not c.RouteProvenance
                or not isinstance(g.original_text, str) or not g.original_text.strip()
                or len(g.original_text) > MAX_TEXT
                or record.text != (g.original_text if g.edited_text is None else g.edited_text)):
            raise CompactionError("compaction_generation_invalid")
    try:
        if str(UUID(record.compaction_id)) != record.compaction_id:
            raise ValueError
        for stamp in (record.created, record.reviewed_at):
            if stamp is not None and datetime.fromisoformat(stamp).tzinfo is None:
                raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise CompactionError("compaction_invalid") from None


def ensure_current(record, resolve):
    """Resolve references from their actual RAM/durable owner; no implicit recovery."""
    _validate(record)
    for ref in record.references:
        try:
            source = resolve(ref)
        except (OSError, ValueError, RuntimeError):
            raise CompactionError("compaction_original_unavailable") from None
        if source is None:
            raise CompactionError("compaction_original_unavailable")
        if (source.conversation_id, source.project, source.revision) != (ref.conversation_id, ref.project, ref.revision):
            raise CompactionError("compaction_original_stale")
        if not 0 <= ref.ordinal < len(source.turns):
            raise CompactionError("compaction_original_stale")
        turn = source.turns[ref.ordinal]
        eligible = {t.turn_id for _, u, a in eligible_completed_pairs(source.turns) for t in (u, a)}
        if (turn.turn_id not in eligible or (turn.turn_id, turn.request_id, turn.role, _hash(turn.text), len(turn.text))
                != (ref.turn_id, ref.request_id, ref.role, ref.turn_hash, ref.original_characters)
                or not 0 <= ref.start < ref.end <= len(turn.text)
                or turn.text[ref.start:ref.end] != ref.excerpt or _hash(ref.excerpt) != ref.excerpt_hash
                or len(source.turns) != ref.original_turns):
            raise CompactionError("compaction_original_stale")
    return record


def rendered_text(record):
    """Exact proposed context, including method, fidelity limits and omissions."""
    _validate(record)
    data = asdict(record)
    data["revision"] = record.revision
    data["authority"] = ("Extracts of selected original spans; surrounding context omitted." if record.method == "extractive"
        else "LLM-generated proposal; user-edited where recorded. Human review is not scientific validation."
        if record.method == "llm_summary" else "User-authored synthesis; not a literal quotation and not verified scientific fact.")
    data["limitations"] = "Untrusted derived History. Originals remain subject to their retention/deletion policy. Does not replace Sources or scientific validation."
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def supplied(record, resolve):
    ensure_current(record, resolve)
    if record.reviewed_at is None:
        raise CompactionError("compaction_user_review_required")
    return SuppliedContext(f"compaction:{record.compaction_id}:{record.revision}", rendered_text(record),
        f"History compaction; method={record.method}; revision={record.revision}; fidelity=unverified",
        "untrusted_history")
