"""Qt-independent DTOs for PyxCybSim-specific LLM assistance."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum
from hashlib import sha256
from os.path import normcase
from pathlib import Path
from threading import Lock
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from core.llm import scientific_memory as memory
from core.llm.compaction import Compaction
from core.llm.context import ModelBudget
from core.llm.continuity import Summary
from core.llm.contracts import ArtifactOwnership, BudgetPolicy, Intent, Mode, OutputMode
from core.llm.document_context import DocumentSelectionPlan
from core.llm.rag import EmbeddingRecipe, SourceSelection
from core.llm.research import ResearchSelection
from core.llm.source_context import SourceContextSelection, SourceFact
from core.llm.source_relationships import RelationshipAnalysis
from core.llm.state import Conversation, StateError

if TYPE_CHECKING:
    from ..services.scientific_result_context import ScientificResult


def history_quota_advice(limits, usage=None):
    """Local storage arithmetic, not provider quotas or automatic policy changes."""
    def size(value):
        return f"{value / 1048576:g} MiB" if value >= 1048576 else f"{value / 1024:g} KiB"
    lines = ["Storage suggestions within the current effective local limits (no changes applied):"]
    for title, days, count, divisor in (("Light", 7, 20, 4), ("Usual", 14, 60, 2), ("Intensive", 30, 100, 1)):
        total = max(1, limits["total_bytes"] // divisor)
        single = min(total, max(1, limits["record_bytes"] // divisor))
        number = min(count, limits["conversations"])
        lines.append(f"{title}: {min(days, limits['retention_days'])} days, up to {number} conversations; "
            f"total {size(total)}, single {size(single)}. At 128 KiB average (example), "
            f"about {min(number, total // 131072)} fit.")
    if usage is not None:
        lines.append(f"Measured snapshot: this association {size(usage['scope_bytes'])} / {usage['scope_conversations']} conversations; "
            f"all associations {size(usage['global_bytes'])} / {usage['global_conversations']}; "
            f"temporary copies {size(usage['temporary_bytes'])}. Includes expired/temporary files; not validated content or a reservation.")
        if usage["scope_conversations"]:
            average = usage["scope_bytes"] / usage["scope_conversations"]
            lines.append(f"Measured average physical storage per conversation identity: {size(average)}.")
    else:
        lines.append("Actual occupancy unknown; choose Measure local storage for a bounded read-only snapshot.")
    lines.append("Actual size/retention determine fit; all associations share USER ceilings. Provider/model does not set these quotas. "
        "Manual compactions are RAM-only and are not saved by History. No extra deletion or policy change is performed.")
    return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class SourceDiscovery:
    """Bounded names only; no consultation, permission store or source bodies."""

    project: str
    candidates: tuple[SourceSelection, ...] = ()
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SourceObservation:
    """One explicit local read result; never an execution authorization."""

    selection: SourceSelection
    fact: SourceFact | None = None
    analysis: RelationshipAnalysis | None = None
    diagnostic: str = ""
    freshness: str = "Captured now; not rechecked"


@dataclass(frozen=True, slots=True)
class ContextItemView:
    """Presentation of one captured revision; never an admission decision."""

    record_id: str
    revision: str
    kind: str
    statement: str
    disposition: str
    approval: str
    requested: str
    outcome: str = "Not prepared"
    reasons: tuple[str, ...] = ()
    coverage: str = "Unknown until preparation"
    origins: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class EffectiveContextView:
    """Frozen request/preview association, with no bodies or execution authority."""

    state: str
    summary: str
    items: tuple[ContextItemView, ...] = ()
    request_id: str = ""
    preview_hash: str = ""
    owner_epoch: str = ""
    session_revision: str = ""
    origin_revision: str = ""
    details: tuple[str, ...] = ()


class ScientificMemoryOwner:
    """One thread-safe live pointer; no Qt, persistence or execution authority."""

    def __init__(self, session: memory.MemorySession, origins: memory.OriginView):
        self._lock = Lock()
        self._session, self._origins = session, origins

    def snapshot(self):
        with self._lock:
            return self._session, self._origins

    def update_origins(self, origins):
        with self._lock:
            memory._scope(self._session, origins)
            self._origins = origins

    def publish(self, session, *, expected_revision, expected_origins):
        with self._lock:
            if self._session.revision != expected_revision or self._origins.revision != expected_origins:
                raise memory.MemoryError("memory_owner_cas_failed")
            if (session.owner_epoch, session.conversation_id, session.project) != (
                    self._session.owner_epoch, self._session.conversation_id, self._session.project):
                raise memory.MemoryError("memory_owner_changed")
            self._session = session

    def reset(self, origins, *, owner_epoch):
        with self._lock:
            self._session = memory.MemorySession(owner_epoch, origins.conversation.conversation_id,
                origins.conversation.project)
            self._origins = origins

    def check(self, request):
        with self._lock:
            if (request.session.revision != self._session.revision
                    or request.origins.revision != self._origins.revision):
                raise memory.MemoryError("memory_live_state_changed")
            # Freshly assess the LIVE owner values, including new conflicts and descendants.
            current = replace(request, session=self._session, origins=self._origins)
            current.eligible()


class ConversationWrites:
    """Receipts for this conversation's own commits, independent of Qt delivery.

    Only worker threads take the lock. The immutable committed record is published
    after StateStore returns successfully, even if presentation was cancelled.
    External updates are never adopted implicitly: StateStore still checks CAS.
    """

    def __init__(self, committed: Conversation | None = None):
        self.committed = committed
        self._lock = Lock()

    @property
    def revision(self):
        record = self.committed
        return None if record is None else record.revision

    def save(self, state, record, *, profile_id=None, cancellation=None):
        with self._lock:
            committed = self.committed
            if committed is not None:
                if (record.project, record.conversation_id) != (committed.project, committed.conversation_id):
                    raise StateError("history_commit_identity_mismatch")
                known = {turn.turn_id: turn for turn in committed.turns}
                if any(turn.turn_id in known and known[turn.turn_id] != turn for turn in record.turns):
                    raise StateError("history_committed_turn_changed")
                # Preserve own commits whose UI delivery was cancelled. Never replay
                # them as context or inject them into the visible conversation.
                record = replace(record, turns=committed.turns + tuple(
                    turn for turn in record.turns if turn.turn_id not in known),
                    updated=max(record.updated, committed.updated))
            revision = state.save_conversation(record, profile_id=profile_id,
                expected_revision=None if committed is None else committed.revision,
                cancellation=cancellation)
            self.committed = record
            return revision


@dataclass(frozen=True)
class AttachmentSelection:
    """Logical user selection, independent of the file's current content/length."""

    selected_path: str
    start: int = 0
    end: int | None = None

    @property
    def source(self):
        return Path(self.selected_path).absolute()

    @property
    def identity(self):
        value = f"{normcase(str(self.source))}\0{self.start}\0{self.end}"
        return sha256(value.encode("utf-8")).hexdigest()

    def incorporates(self, other):
        """Explicit whole-source or replacement-excerpt recovery, never another file."""
        return self.source == other.source and (
            self.identity == other.identity or (self.start == 0 and self.end is None)
            or (other.start == 0 and other.end is None))


@dataclass(frozen=True)
class AttachmentSnapshot:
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
    whole_file: bool = False
    stage_plan: DocumentSelectionPlan | None = None
    stage_index: int = 0

    @property
    def selection(self):
        return AttachmentSelection(self.selected_path, self.start, None if self.whole_file else self.end)


@dataclass(frozen=True)
class AttachmentRejection:
    selection: AttachmentSelection
    diagnostic: str


@dataclass(frozen=True)
class AttachmentBatch:
    accepted: tuple[AttachmentSnapshot, ...]
    rejected: tuple[AttachmentRejection, ...]


def replace_attachment_snapshots(existing, accepted):
    """Replace the same source/range; preserve independent selections and ordering."""
    values = {item.selection.identity: item for item in existing}
    for item in accepted:
        values[item.selection.identity] = item
    return tuple(sorted(values.values(), key=lambda item: (
        item.resolved_path, item.start, item.end, item.whole_file)))


@dataclass(frozen=True)
class HistorySelection:
    conversation: Conversation
    turn_id: str
    start: int
    end: int
    persisted: bool = False


class SessionHistoryOwner:
    """Thread-safe references to live RAM sessions; no copies or durable store."""
    def __init__(self):
        self._lock = Lock()
        self._records = {}

    def publish(self, records):
        with self._lock:
            self._records = {(r.project, r.conversation_id): r for r in records}

    def resolve(self, project, conversation_id):
        with self._lock:
            return self._records.get((project, conversation_id))


class LlmAssistMode(StrEnum):
    """Supported assistance intents."""

    CREATE = "create"
    MODIFY = "modify"
    REVIEW = "review"
    EXPLAIN = "explain"
    ANALYZE = "analyze"


@dataclass(frozen=True)
class LlmQuestionInput:
    """Explicit UI selections only; never an execution authorization."""

    question: str
    mode: Mode = Mode.STANDARD
    profile_id: str | None = None
    persona_id: str | None = None
    custom_system: str = ""
    target_path: Path | None = None
    family: str | None = None
    context_text: str = ""
    max_output_tokens: int | None = None
    evidence_paths: tuple[Path, ...] = ()
    rag_requested: bool = False
    recipe: EmbeddingRecipe | None = None
    model_budget: ModelBudget | None = None
    intent: Intent = Intent.QUESTION
    user_owned: bool = False
    model_windows: tuple[tuple[str, int], ...] = ()
    attachments: tuple[AttachmentSnapshot, ...] = ()
    history: tuple[HistorySelection, ...] = ()
    reasoning_effort: str | None = None
    budget_policy: BudgetPolicy = field(default_factory=BudgetPolicy)
    model_id: str | None = None
    conversation: Conversation | None = None
    include_previous: bool = True
    memory: memory.MemoryRequest | None = None
    source_discovery: SourceDiscovery | None = None
    source_observations: tuple[SourceObservation, ...] = ()
    source_selections: tuple[SourceContextSelection, ...] = ()
    compactions: tuple[Compaction, ...] = ()
    continuity: Summary | None = None
    output_mode: OutputMode | None = None
    research: ResearchSelection | None = None
    scientific_results: tuple[ScientificResult, ...] = ()


class LlmProviderPlanStatus(StrEnum):
    """Provider execution status exposed to the Workbench."""

    DISABLED = "disabled"
    PREFLIGHT_PLANNED = "preflight_planned"
    REAL_PROVIDER_REQUIRED = "real_provider_required"


class LlmDraftStatus(StrEnum):
    """High-level status for deterministic LLM draft planning."""

    PLANNED = "planned"
    DRAFTED = "drafted"
    BLOCKED = "blocked"
    FAILED = "failed"


class LlmDraftFailureKind(StrEnum):
    """Stable failure classes for UI messages and tests."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    READ = "read"
    PROMPT_FILE = "prompt_file"
    UNSUPPORTED_TARGET = "unsupported_target"
    PROVIDER_DISABLED = "provider_disabled"
    INTERNAL = "internal"


@dataclass(frozen=True)
class LlmContextSnippet:
    """Bounded text excerpt included in a prompt bundle."""

    label: str
    text: str
    path: Path | None = None
    role: str = "source"
    source_status: str | None = None
    truncated: bool = False

    def __post_init__(self) -> None:
        if self.path is not None:
            object.__setattr__(self, "path", Path(self.path))


@dataclass(frozen=True)
class LlmPromptLayer:
    """One project prompt or instruction layer selected for the request."""

    path: Path
    role: str
    label: str
    snippet: str = ""
    included: bool = True
    truncated: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))


@dataclass(frozen=True)
class LlmPromptBundle:
    """Deterministic prompt bundle; no provider execution is implied."""

    mode: LlmAssistMode
    system_prompt: str
    user_prompt: str
    target_path: Path | None = None
    source_status: str | None = None
    prompt_layers: tuple[LlmPromptLayer, ...] = ()
    context_snippets: tuple[LlmContextSnippet, ...] = ()
    provider_status: LlmProviderPlanStatus = LlmProviderPlanStatus.DISABLED
    preflight_command: tuple[str, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "mode", LlmAssistMode(str(self.mode)))
        if self.target_path is not None:
            object.__setattr__(self, "target_path", Path(self.target_path))
        object.__setattr__(self, "prompt_layers", tuple(self.prompt_layers))
        object.__setattr__(self, "context_snippets", tuple(self.context_snippets))
        object.__setattr__(self, "provider_status", LlmProviderPlanStatus(str(self.provider_status)))
        object.__setattr__(self, "preflight_command", tuple(self.preflight_command))
        object.__setattr__(self, "provenance", tuple(self.provenance))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))

    @property
    def prompt_text(self) -> str:
        """Return the assembled system and user prompt as a single preview."""

        return f"SYSTEM:\n{self.system_prompt}\n\nUSER:\n{self.user_prompt}"

    @property
    def provenance_mapping(self) -> MappingProxyType[str, str]:
        """Return provenance as a read-only mapping."""

        return MappingProxyType(dict(self.provenance))


@dataclass(frozen=True)
class LlmAssistRequest:
    """Request to assemble or plan a project-specific LLM assistance draft."""

    mode: LlmAssistMode = LlmAssistMode.REVIEW
    target_path: Path | None = None
    instruction: str = ""
    project_root: Path | None = None
    max_source_chars: int = 6_000
    max_prompt_chars: int = 2_000
    prompt_family: str | None = None
    assistance_mode: Mode = Mode.STANDARD
    target_ownership: ArtifactOwnership = ArtifactOwnership.UNKNOWN

    def __post_init__(self) -> None:
        object.__setattr__(self, "mode", LlmAssistMode(str(self.mode)))
        object.__setattr__(self, "assistance_mode", Mode(self.assistance_mode))
        object.__setattr__(self, "target_ownership", ArtifactOwnership(self.target_ownership))
        if self.target_path is not None:
            object.__setattr__(self, "target_path", Path(self.target_path))
        if self.project_root is not None:
            object.__setattr__(self, "project_root", Path(self.project_root))
        object.__setattr__(self, "max_source_chars", max(200, int(self.max_source_chars)))
        object.__setattr__(self, "max_prompt_chars", max(200, int(self.max_prompt_chars)))


@dataclass(frozen=True)
class LlmDraftPlan:
    """Reviewable draft envelope produced without calling an LLM provider."""

    prompt_bundle: LlmPromptBundle
    draft_text: str
    status: LlmDraftStatus = LlmDraftStatus.PLANNED
    diagnostics: tuple[str, ...] = ()
    message: str = "Prompt bundle planned; provider execution is disabled."

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", LlmDraftStatus(str(self.status)))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))


@dataclass(frozen=True)
class LlmDraftResult:
    """Result returned by deterministic draft planning."""

    status: LlmDraftStatus
    failure_kind: LlmDraftFailureKind = LlmDraftFailureKind.NONE
    plan: LlmDraftPlan | None = None
    diagnostics: tuple[str, ...] = ()
    message: str = ""
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", LlmDraftStatus(str(self.status)))
        object.__setattr__(self, "failure_kind", LlmDraftFailureKind(str(self.failure_kind)))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def ok(self) -> bool:
        """Whether the request produced a reviewable deterministic plan."""

        return self.status in {LlmDraftStatus.PLANNED, LlmDraftStatus.DRAFTED}


@dataclass(frozen=True)
class LlmPreflightRequest:
    """A planned LLM preflight command; this DTO never executes it."""

    command: tuple[str, ...]
    provider_status: LlmProviderPlanStatus = LlmProviderPlanStatus.PREFLIGHT_PLANNED
    message: str = "LLM provider preflight command planned; no provider was called."

    def __post_init__(self) -> None:
        object.__setattr__(self, "command", tuple(self.command))
        object.__setattr__(self, "provider_status", LlmProviderPlanStatus(str(self.provider_status)))
