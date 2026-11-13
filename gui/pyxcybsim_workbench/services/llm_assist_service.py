"""Offline planning and a thin Workbench consumer of shared LLM assistance."""
from __future__ import annotations

import json
import os
import stat
import sys
from collections import Counter
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from functools import partial
from pathlib import Path
from uuid import uuid4

from core.llm import contracts as c
from core.llm.assistance import (
    DEFAULT_PERSONA,
    AssistanceError,
    AssistanceService,
    PreparedQuestion,
)
from core.llm.client import LLMExecutionError
from core.llm.context import (
    BudgetError,
    ConversationInput,
    ConversationPosition,
    ConversationSelection,
    dialogue_entry,
    rag_budget_policy,
    selection_budget,
)
from core.llm.profiles import digest, reject_secrets
from core.llm.prompts import (
    PRODUCT_POLICY,
    ContextBudget,
    PromptCatalog,
    PromptError,
    SuppliedContext,
    compose,
    text_hash,
    validate_prompt_compatibility,
)
from core.llm.providers.base import effective_capabilities
from core.llm.rag import (
    EXTRACTOR,
    MAX_CHUNKS,
    MAX_COLLECTION_BYTES,
    MAX_SOURCE_BYTES,
    EvidenceError,
    PreparedEmbedding,
    SourceSelection,
    acquire_source,
    collect,
    retrieve,
)
from core.llm.research_pdf import PDFExtraction
from core.llm.source_context import selected_source_context
from core.llm.source_relationships import ReferenceBinding, RelationshipScope, analyze_relationships
from core.llm.state import StateLocations, StateStore, eligible_completed_pairs
from core.llm.workflows import PreparedWorkflow, WorkflowOutcome, WorkflowService, check_workflow

from ..viewmodels.llm_assist import (
    AttachmentBatch,
    AttachmentRejection,
    AttachmentSelection,
    AttachmentSnapshot,
    LlmAssistMode,
    LlmAssistRequest,
    LlmContextSnippet,
    LlmDraftFailureKind,
    LlmDraftPlan,
    LlmDraftResult,
    LlmDraftStatus,
    LlmPreflightRequest,
    LlmPromptBundle,
    LlmPromptLayer,
    LlmProviderPlanStatus,
    LlmQuestionInput,
    SourceDiscovery,
    SourceObservation,
)
from .artifact_registry import IGNORED_DIR_NAMES, SOURCE_RELEVANT_ROOTS
from .scientific_file_context import ATTACHMENT_ROLES, scientific_file_context
from .source_status import SourceStatus, classify_source_status

SYSTEM_PROMPT = PRODUCT_POLICY
LLM_PREFLIGHT_COMMAND = ("conda", "run", "--no-capture-output", "-n", "om_env",
                         "python", "tools/agent/preflight_runtime.py", "llm")
_INTENTS = {LlmAssistMode.CREATE: c.Intent.CREATE, LlmAssistMode.MODIFY: c.Intent.REFINE,
            LlmAssistMode.REVIEW: c.Intent.TECHNICAL_REVIEW, LlmAssistMode.EXPLAIN: c.Intent.EXPLAIN,
            LlmAssistMode.ANALYZE: c.Intent.SCIENTIFIC_REVIEW}


def build_llm_preflight_request() -> LlmPreflightRequest:
    return LlmPreflightRequest(command=LLM_PREFLIGHT_COMMAND)


def _family(path, explicit=None, *, mode=LlmAssistMode.REVIEW,
            assistance_mode=c.Mode.STANDARD, ownership=c.ArtifactOwnership.UNKNOWN,
            source_status=None):
    """Adapt filesystem identity to L0; shared validation owns compatibility."""
    path = None if path is None else Path(path)
    kind = None if path is None else {
        ".modelspec": c.ArtifactKind.MODELSPEC, ".experimentspec": c.ArtifactKind.EXPERIMENTSPEC,
        ".py": c.ArtifactKind.PYTHON, ".ipynb": c.ArtifactKind.NOTEBOOK,
        ".csv": c.ArtifactKind.DATASET, ".tsv": c.ArtifactKind.DATASET,
        ".parquet": c.ArtifactKind.DATASET,
    }.get(path.suffix.lower())
    if source_status in {SourceStatus.GENERATED.value, SourceStatus.STALE_GENERATED.value}:
        ownership = c.ArtifactOwnership.GENERATED
    elif (ownership is c.ArtifactOwnership.UNKNOWN
          and kind in {c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC}):
        ownership = c.ArtifactOwnership.DECLARATIVE
    target = None if kind is None else c.ArtifactTarget(str(path), kind, ownership)
    if explicit is None and path is not None and path.name.endswith(".simulationbuilder.json"):
        explicit = "study"
    # Inert policy DTO: no profile selection, credentials, transport or execution.
    request = c.AssistanceRequest("workbench-preview", _INTENTS[mode], "Prepare a reviewable draft.",
        DEFAULT_PERSONA, c.ResolvedProfile("disabled", "1", c.ProfileKind.LOCAL, None, None),
        mode=assistance_mode, target=target)
    return validate_prompt_compatibility(request, family=explicit)


def select_llm_prompt_paths_for_artifact(target_path: str | Path | None, *,
        mode: LlmAssistMode = LlmAssistMode.REVIEW, prompt_family: str | None = None,
        assistance_mode: c.Mode = c.Mode.STANDARD,
        target_ownership: c.ArtifactOwnership = c.ArtifactOwnership.UNKNOWN) -> tuple[tuple[str, Path], ...]:
    mode = LlmAssistMode(str(mode))
    selection = _family(target_path, prompt_family, mode=mode,
        assistance_mode=assistance_mode, ownership=target_ownership)
    if selection.diagnostics:
        raise PromptError(selection.diagnostics[0])
    selected = PromptCatalog().select(selection.family, _INTENTS[mode])
    return tuple((p.label, Path(p.path)) for p in selected)


def build_llm_prompt_bundle(request: LlmAssistRequest) -> LlmPromptBundle:
    """DTO projection of shared composition, not an executable transport preview.

    max_prompt_chars remains for compatibility; it never truncates instructions.
    L4 must use AssistanceService for an authorized send.
    """
    diagnostics, snippets = [], []
    source_status = None
    path = request.target_path
    if path is not None:
        if not path.is_absolute():
            if request.project_root is None or not request.project_root.is_absolute():
                diagnostics.append("absolute_target_or_project_required")
                path = None
            else:
                path = request.project_root / path
        if path is not None:
            try:
                # lstat distinguishes an absent destination from a dangling link.
                # Errors opening an entry observed here never become CREATE permission.
                path.lstat()
            except FileNotFoundError:
                if request.mode is LlmAssistMode.CREATE:
                    source_status = "new_destination"
                else:
                    source_status = SourceStatus.UNKNOWN.value
                    diagnostics.append("selected_artifact_unavailable")
            except OSError:
                source_status = SourceStatus.UNKNOWN.value
                diagnostics.append("selected_artifact_read_failed")
            else:
                try:
                    with path.open(encoding="utf-8") as stream:
                        text = stream.read(request.max_source_chars + 1)
                    if "\x00" in text:
                        raise ValueError("binary_source")
                    info = classify_source_status(path, project_root=request.project_root)
                    source_status = info.status.value
                    truncated = len(text) > request.max_source_chars
                    snippets.append(LlmContextSnippet("selected_artifact", text[:request.max_source_chars],
                        path, "source", source_status, truncated))
                except (OSError, UnicodeError, ValueError):
                    source_status = SourceStatus.UNKNOWN.value
                    diagnostics.append("selected_artifact_read_failed")
    prompts, layers, system, user = (), (), PRODUCT_POLICY, "Provider execution: disabled"
    try:
        selection = _family(request.target_path, request.prompt_family, mode=request.mode,
            assistance_mode=request.assistance_mode, ownership=request.target_ownership,
            source_status=source_status)
        diagnostics.extend(selection.diagnostics)
        prompts = PromptCatalog().select(selection.family, _INTENTS[request.mode])
        layers = tuple(LlmPromptLayer(Path(p.path), "project_prompt", p.label, p.body) for p in prompts)
        composition = compose(question=request.instruction or "Prepare a reviewable PyxCybSim draft.",
            persona=DEFAULT_PERSONA, custom_system="", prompts=prompts,
            context=tuple(SuppliedContext(s.label, s.text, str(s.path), s.role, s.truncated) for s in snippets),
            budget=ContextBudget(max_item_chars=request.max_source_chars,
                                 max_total_chars=request.max_source_chars),
            task_metadata=dict(mode=request.mode.value, assistance_mode=request.assistance_mode.value,
                               source_status=source_status,
                               provider_execution="disabled"))
        system, user = composition.system, user + "\n" + composition.user
        if source_status in {SourceStatus.GENERATED.value, SourceStatus.STALE_GENERATED.value}:
            user += "\nSource ownership warning: generated artifact; propose changes to the authoritative source."
    except PromptError as exc:
        diagnostics.append(str(exc))
    provenance = (("provider_execution", "false"), ("provider_status", "disabled"),
                  ("preview_kind", "composition_only_not_authorized_transport"),
                  ("source_status", source_status or ""),
                  *((f"prompt:{p.label}", f"{p.path}:{p.source_hash}:{p.body_hash}:{p.version}") for p in prompts))
    return LlmPromptBundle(request.mode, system, user, request.target_path, source_status,
        layers, tuple(snippets), LlmProviderPlanStatus.DISABLED, LLM_PREFLIGHT_COMMAND,
        provenance, tuple(diagnostics))


def plan_llm_draft(request: LlmAssistRequest) -> LlmDraftResult:
    bundle = build_llm_prompt_bundle(request)
    if bundle.diagnostics:
        missing = "selected_artifact_unavailable" in bundle.diagnostics
        read_failed = "selected_artifact_read_failed" in bundle.diagnostics
        failure = (LlmDraftFailureKind.MISSING_SOURCE if missing else
                   LlmDraftFailureKind.READ if read_failed else LlmDraftFailureKind.PROMPT_FILE)
        return LlmDraftResult(LlmDraftStatus.FAILED if missing or read_failed else LlmDraftStatus.BLOCKED,
            failure,
            diagnostics=bundle.diagnostics, message="Prompt preparation blocked.",
            metadata={"provider_execution": False})
    text = "# PyxCybSim LLM assistance draft plan\n# Provider execution: disabled\n\n" + bundle.prompt_text
    plan = LlmDraftPlan(bundle, text)
    return LlmDraftResult(LlmDraftStatus.PLANNED, plan=plan,
        message="Prompt bundle planned; provider execution is disabled.",
        metadata={"provider_execution": False, "provider_status": "disabled"})


def summarize_llm_prompt_bundle(bundle: LlmPromptBundle) -> tuple[tuple[str, str], ...]:
    return (("mode", bundle.mode.value), ("target_path", "" if bundle.target_path is None else str(bundle.target_path)),
        ("source_status", bundle.source_status or ""), ("provider_status", bundle.provider_status.value),
        ("prompt_layers", ",".join(p.label for p in bundle.prompt_layers)),
        ("context_snippets", str(len(bundle.context_snippets))),
        ("preflight_command", " ".join(bundle.preflight_command)))


@dataclass(frozen=True)
class GenerationAdmission:
    """Budget and coverage facts from a local generation preparation."""

    selection: ConversationSelection | None
    assessment: c.BudgetAssessment | None
    diagnostics: tuple[str, ...]
    wire_bytes: tuple[int, ...]

    @classmethod
    def from_question(cls, prepared: PreparedQuestion) -> GenerationAdmission:
        preview = prepared.preview
        return cls(prepared.conversation_selection, preview.budget_assessment, preview.diagnostics,
            tuple(row.wire_bytes for row in preview.message_projections))


@dataclass(frozen=True)
class WorkbenchPreparation:
    """UI inputs paired with the shared immutable preparation, not new consent."""

    inputs: LlmQuestionInput
    shared: PreparedQuestion | PreparedEmbedding
    source_context: tuple[SuppliedContext, ...]
    target: c.ArtifactTarget | None
    selection_scopes: tuple[tuple[str, str], ...]
    workflow: PreparedWorkflow | None = None
    initial_generation_admission: GenerationAdmission | None = None
    pdf_reviews: tuple[PDFExtraction, ...] = ()

    @property
    def preview(self):
        return self.shared.preview

    @property
    def generation_admission(self) -> GenerationAdmission | None:
        if isinstance(self.shared, PreparedQuestion):
            return GenerationAdmission.from_question(self.shared)
        return self.initial_generation_admission


def attachment_context_handle(item):
    return "attachment:" + text_hash(item.resolved_path) + f":{item.start}:{item.end}"


def _prepared_file_sources(prepared):
    """Project file selections, joined by the existing captured manifest identity.

    A source is a selected file/range, not a distinct physical path. Identical
    selections already collapse during preparation; disjoint ranges remain
    distinct. Text, History, memory and retrieved evidence keep their own counts.
    This reads frozen facts only; live currentness and consent remain external.
    """
    def category(item):
        if item.handle in {"selected_artifact", "workflow_source"} and item.role == "source":
            return "workflow/target"
        if item.role in ATTACHMENT_ROLES:
            return "attachments"
        if item.role == "selected_source":
            return "Sources fragments"
        return None

    def entry_identity(item):
        return item.handle, item.locator, item.role, item.truncated

    requested = {entry_identity(item): item for item in prepared.source_context if category(item)}
    admitted = {}
    if prepared.preview.action is c.Action.SEND:
        composition = prepared.shared.composition
        entries = {entry_identity(item) for item in composition.entries if category(item)}
        captured = set(composition.context.items)
        admitted = {item.handle: item for item in prepared.preview.context.items
            if item in captured and entry_identity(item) in entries and category(item)}
    counts = Counter(category(item) for item in admitted.values())
    summary = (f"{len(admitted)} file sources admitted "
        f"({counts['workflow/target']} workflow/target, {counts['attachments']} attachments"
        + (f", {counts['Sources fragments']} Sources fragments" if counts['Sources fragments'] else "") + "; "
        f"{len(requested)} requested)")
    details = ["File sources count distinct prepared selections/ranges, not unique physical files. "
        "Text, previous messages, explicit History, memory and retrieved evidence are separate context categories.",
        "Requested file sources: " + ("; ".join(f"{category(item)}: {item.handle} [{item.locator}]"
            for item in requested.values()) or "none"),
        "Admitted file sources: " + ("; ".join(
            f"{category(item)}: {item.handle} [{item.locator}]; content={item.content_hash}"
            for item in admitted.values()) or "none"),
        "Transmission authorization: none granted by preparation or inspection. "
        "Authorization and any actual dispatch/cache outcome are recorded separately for that request."]
    return summary, tuple(details)


def effective_context_view(request, prepared=None, *, state="Not prepared", diagnostic="", assess=False):
    """Project captured values only. No prepare, selection, I/O or authorization.

    Expensive eligibility inspection is explicit and runs in the existing bounded
    worker. Prepared outcomes come exclusively from the composition/manifest.
    """
    from core.llm import scientific_memory as m

    from ..viewmodels.llm_assist import ContextItemView, EffectiveContextView

    if prepared is not None:
        request = prepared.inputs.memory
    required = set(() if request is None else request.required)
    excluded = set(() if request is None else request.excluded)
    envelopes, omissions = {}, {}
    available, positions = {}, {}
    embedding = prepared is not None and prepared.preview.action is not c.Action.SEND
    if prepared is not None and not embedding:
        available = {entry.handle: entry for entry in prepared.shared.composition.entries}
        conversation = prepared.shared.conversation
        for position in (() if conversation is None else conversation.positions):
            positions.setdefault((position.turn_id, position.ordinal), []).append(position)
        for entry in prepared.shared.composition.entries:
            if entry.role == "scientific_working_memory":
                value = json.loads(entry.text)
                envelopes[(value["content"]["record_id"], value["revision"])] = value["coverage"]
        for omission in prepared.preview.context.omissions:
            if omission.startswith("memory:"):
                # The manifest suffix is a diagnostic code; IDs may contain ':'.
                key, _, reason = omission[len('memory:'):].rpartition(':')
                if request is not None and key in request.session._head_rows:
                    omissions.setdefault(key, []).append(reason)
    rows, proofs = [], {}
    for key, revision in (() if request is None else request.session.heads):
        row = request.session.head(key)
        mode = ("Required" if key in required else "Excluded" if key in excluded
                or not request.include_optional else "Optional")
        reasons = tuple(omissions.get(key, ()))
        if assess and prepared is None and mode != "Excluded":
            reasons = m.reasons(request.session, row, request.origins, proofs)
        coverage = envelopes.get((key, revision), "Unknown until preparation")
        if prepared is not None and not embedding and (key, revision) not in envelopes:
            refs = (*row.content.origins, *(ref for q in row.content.qualifiers for ref in q.origins))
            exact = []
            for ref in refs:
                if type(ref) is m.SourceSpanRef:
                    source = next((s for s in request.origins.sources if s.handle == ref.handle), None)
                    item = available.get(ref.handle)
                    exact.append(source is not None and item is not None and source.revision == ref.source_revision
                        and item.text == source.text)
                else:
                    original = request.origins.conversation
                    turn = original.turns[ref.ordinal] if ref.ordinal < len(original.turns) else None
                    exact.append(turn is not None and original.conversation_id == ref.snapshot.conversation_id
                        and turn.turn_id == ref.turn_id and turn.role == ref.role
                        and m.text_hash(turn.text[ref.start:ref.end]) == ref.range_hash
                        and any(p.start <= ref.start < ref.end <= p.end and p.handle in available
                            and available[p.handle].text == turn.text[p.start:p.end]
                            for p in positions.get((ref.turn_id, ref.ordinal), ())))
            coverage = ('Exact original spans present independently through messages/History/sources'
                if exact and all(exact) else 'Partial or unknown original overlap; no complete coverage proved')
        outcome = "Not prepared"
        if mode == "Excluded":
            outcome = "Excluded by request"
        elif embedding:
            outcome = "Held for later SEND; absent from embedding"
        elif (key, revision) in envelopes:
            outcome = ("Included—exact original covers text (metadata only)"
                if coverage == "covered_exact_origin" else "Included—full record")
        elif prepared is not None:
            outcome = ("Omitted—residual budget" if "memory_does_not_fit_residual" in reasons
                       else "Omitted—not eligible" if reasons else "Not prepared—no matching revision")
        elif reasons and mode == "Required":
            outcome = "Blocked—required invalid; Review / Make optional / Exclude"
        elif diagnostic and mode == "Required":
            outcome = "Blocked—prepare failed; Review / Make optional / Exclude"
        origins = tuple((f"{ref.role} message {ref.ordinal + 1}, characters {ref.start}:{ref.end}"
            if type(ref) is m.TurnSpanRef else f"Source {ref.handle}, characters {ref.start}:{ref.end}")
            for ref in row.content.origins)
        rows.append(ContextItemView(key, revision, row.content.kind.value, row.content.statement[:140],
            row.content.disposition, row.state, mode, outcome, reasons, coverage, origins))
    counts = Counter(row.requested for row in rows)
    summary = (f"Memory requested: {counts['Required']} required, {counts['Optional']} optional, "
               f"{counts['Excluded']} excluded · {state.lower()}")
    details = ["Approval permits conversational reuse. Scientific validation: Unverified.",
        "Excluded as memory. Its original text can still be included through previous messages or explicit History selections.",
        "Required pins remain until changed. One-request exclusions reset at terminal/reset boundaries; no durable preferences."]
    if diagnostic:
        summary = state + ": " + diagnostic + " · " + summary
    if prepared is not None:
        p = prepared.preview
        preview_hash = p.preview_hash
        source_summary, source_details = _prepared_file_sources(prepared)
        if embedding:
            summary = "Prepared embedding stage · memory and previous messages held for later SEND"
        else:
            included = [row for row in rows if (row.record_id, row.revision) in envelopes]
            covered = sum(row.coverage == "covered_exact_origin" for row in included)
            r = sum(row.requested == "Required" for row in included)
            assessment = p.budget_assessment
            summary = (f"Prepared: {r} required + {len(included) - r} optional memory; "
                f"{covered} covered by originals (subset); "
                f"{sum(row.outcome.startswith('Omitted') for row in rows)} omitted · "
                f"{0 if assessment is None else assessment.dialogue_count} previous messages · "
                f"{source_summary} · output up to "
                f"{p.request.max_output_tokens if assessment is None else assessment.effective_output_tokens}")
        details.extend(("Included in prepared context; preparation alone does not send.",
            source_summary, *source_details,
            "Request: " + p.request.request_id, "Preview: " + preview_hash,
            WorkbenchAssistance.conversation_summary(prepared), WorkbenchAssistance.budget_summary(prepared),
            "Omissions: " + "; ".join(x for x in p.context.omissions if not x.startswith("memory_selection:"))))
        if p.diagnostics:
            summary = "Blocked: " + "; ".join(p.diagnostics) + " · " + summary
        state = "Prepared for this request"
    return EffectiveContextView(state, summary, tuple(rows),
        "" if prepared is None else prepared.preview.request.request_id,
        "" if prepared is None else preview_hash,
        "" if request is None else request.session.owner_epoch,
        "" if request is None else request.session.revision,
        "" if request is None else request.origins.revision, tuple(details))


def create_assistance_service(project_root=None):
    """Explicit scope only; reads never create user/project state."""
    from core.llm.research import configured_backend

    return AssistanceService(state=StateStore(StateLocations.resolve(project_root=project_root)),
                             research_backend_factory=partial(configured_backend, defer_pdf=True))


class WorkbenchAssistance:
    """Map selected files and UI stages to accepted L0–L3 services."""

    @staticmethod
    def context_recovery(diagnostic):
        from core.llm.recovery import classify
        return classify(diagnostic)

    def __init__(self, service: AssistanceService):
        self.service = service
        self.memory_owner = None
        self._research = None

    def new_research_session(self, *, conversation_id: str):
        """Bind research to this adapter and its current Conversation."""
        if not conversation_id:
            raise AssistanceError("research_evidence_scope_changed")
        if self._research is not None:
            self._research.close()
        self._research = self.service.research_session(conversation_id=conversation_id)
        return self._research

    effective_context_view = staticmethod(effective_context_view)

    @staticmethod
    def memory_sources(attachments):
        from core.llm.scientific_memory import SourceSnapshot
        return tuple(SourceSnapshot("attachment:" + text_hash(s.resolved_path) + f":{s.start}:{s.end}",
            s.selected_path, s.resolved_path, s.raw_hash, s.text_hash, s.byte_count, s.text,
            s.start, s.end, s.total_chars, s.scope, s.losses) for s in attachments)

    def ensure_memory_current(self, inputs):
        if inputs.memory is None:
            return
        from core.llm.scientific_memory import OriginView
        if self.memory_owner is None:
            raise AssistanceError("memory_live_owner_required")
        if inputs.conversation is None or inputs.memory.origins != OriginView(
                inputs.conversation, self.memory_sources(inputs.attachments)):
            raise AssistanceError("memory_original_input_mismatch")
        try:
            self.memory_owner.check(inputs.memory)
        except ValueError as exc:
            if str(exc).startswith("required_memory_invalid:"):
                from core.llm.scientific_memory import reasons
                proofs = {}
                for key, _ in inputs.memory.session.heads:
                    if key not in inputs.memory.required:
                        continue
                    row = inputs.memory.session.head(key)
                    if reasons(inputs.memory.session, row, inputs.memory.origins, proofs):
                        raise AssistanceError(str(exc) + ";memory_id=" + json.dumps(key)) from None
            raise AssistanceError("memory_live_state_changed") from None

    @property
    def project(self):
        location = self.service.state.locations.project
        return None if location is None else location.parent.parent

    def _sources_path(self, selection):
        """Names/metadata only; same project and visible Workbench source roots.

        Sources narrows the existing explicit-file surface: hidden paths and
        links are not admitted implicitly. This grants neither ownership nor
        transmission and does not change shared attachment/RAG policy.
        """
        if self.project is None:
            raise EvidenceError("explicit_project_required_for_sources")
        root = self.project.resolve(strict=True)
        relative = Path(selection.logical_path)
        if (selection.project != str(root) or selection.root != str(root)
                or selection.collection != "workbench-sources" or relative.is_absolute()
                or relative.drive or not relative.parts or ".." in relative.parts
                or relative.parts[0] not in SOURCE_RELEVANT_ROOTS
                or any(p.startswith(".") or ":" in p or p.lower() in IGNORED_DIR_NAMES
                       or p.lower().endswith(".egg-info") for p in relative.parts)):
            raise EvidenceError("source_outside_visible_project_scope")
        cursor = root
        for part in relative.parts:
            cursor /= part
            if cursor.is_symlink() or cursor.is_junction():
                raise EvidenceError("source_link_requires_explicit_resolved_selection")
        if not cursor.resolve(strict=False).is_relative_to(root):
            raise EvidenceError("source_scope_escape_or_not_file")
        return cursor

    def discover_sources(self):
        """Bounded traversal, no classification that could read candidate bodies."""
        if self.project is None:
            raise EvidenceError("explicit_project_required_for_sources")
        root = self.project.resolve(strict=True)
        if not root.is_dir():
            raise EvidenceError("source_project_unavailable")
        candidates, notes = [], [
            "names_only_not_consulted_no_transmission",
            "scope=Workbench source roots: " + ", ".join(sorted(SOURCE_RELEVANT_ROOTS)),
            f"traversal_limit={MAX_CHUNKS} entries; max_depth=8; incomplete_discovery_possible",
            f"read_limits={MAX_SOURCE_BYTES} bytes/file; {MAX_COLLECTION_BYTES} bytes/selection",
            "formats=.py,.modelspec,.experimentspec,.ipynb (saved cells; outputs omitted)",
            "hidden_excluded_and_linked_paths_not_traversed; hardlinks_follow_existing_file_policy",
        ]
        pending = [(root / name, 1) for name in sorted(SOURCE_RELEVANT_ROOTS, reverse=True)]
        visited = 0
        while pending and visited < MAX_CHUNKS:
            directory, depth = pending.pop()
            selection = SourceSelection(str(root), "workbench-sources", str(root),
                                        directory.relative_to(root).as_posix())
            try:
                self._sources_path(selection)
                if not directory.is_dir():
                    continue
                with os.scandir(directory) as entries:
                    for entry in entries:
                        visited += 1
                        if visited > MAX_CHUNKS:
                            notes.append("traversal_entry_limit_reached")
                            break
                        relative = Path(entry.path).relative_to(root).as_posix()
                        selected = replace(selection, logical_path=relative)
                        try:
                            path = self._sources_path(selected)
                            if entry.is_dir(follow_symlinks=False):
                                if depth < 8:
                                    pending.append((path, depth + 1))
                                else:
                                    notes.append("traversal_depth_limit_reached")
                            elif (entry.is_file(follow_symlinks=False) and path.suffix.lower()
                                  in {".py", ".modelspec", ".experimentspec", ".ipynb"}):
                                candidates.append(selected)
                        except (OSError, ValueError, RuntimeError):
                            notes.append("excluded_or_unavailable_entry")
            except (OSError, ValueError, RuntimeError):
                notes.append("excluded_or_unavailable_directory")
        if pending:
            notes.append("traversal_entry_limit_reached")
        return SourceDiscovery(str(root), tuple(sorted(candidates, key=lambda s: s.logical_path)),
                               tuple(dict.fromkeys(notes)))

    def consult_sources(self, discovery, selections, *, retained=()):
        """An explicit local read request for exactly the checked candidates.

        No recursion or request preparation. The discovery list is not a grant:
        each chosen path is rechecked against scope, OS permissions and limits.
        Rejected selections are retained individually, without substitution.
        """
        if not isinstance(discovery, SourceDiscovery) or type(selections) is not tuple:
            raise EvidenceError("explicit_discovery_and_selection_required")
        selected_set = set(selections)
        total = sum(o.fact.content.revision.byte_length for o in retained
                    if o.fact is not None and o.selection not in selected_set)

        def account_read(size):
            nonlocal total
            total += size

        results = []
        bindings = []
        modules = {}
        for candidate in discovery.candidates:
            if Path(candidate.logical_path).suffix.lower() == ".py":
                parts = list(Path(candidate.logical_path).with_suffix("").parts)
                if parts[-1] == "__init__":
                    parts.pop()
                name = ".".join(parts)
                if name and all(p.isidentifier() for p in parts):
                    modules.setdefault(name, []).append(c.ArtifactTarget(candidate.logical_path,
                        c.ArtifactKind.PYTHON, c.ArtifactOwnership.UNKNOWN))
        for name, targets in modules.items():
            bindings.append(ReferenceBinding(name,
                RelationshipScope.INTERNAL if len(targets) == 1 else RelationshipScope.UNKNOWN,
                "bounded project filename candidate; no runtime resolution or content read", tuple(targets)))
        for selection in dict.fromkeys(selections):
            try:
                if (selection not in discovery.candidates or self.project is None
                        or discovery.project != str(self.project.resolve(strict=True))):
                    raise EvidenceError("source_not_discovered_or_not_selected_in_current_project")
                self._sources_path(selection).stat()  # Availability only; never a byte reservation.
                if total >= MAX_COLLECTION_BYTES:
                    raise EvidenceError("source_collection_size_limit")
                fact = acquire_source(selection, remaining_bytes=MAX_COLLECTION_BYTES - total,
                                      on_read=account_read)
                package_parts = Path(selection.logical_path).parent.parts
                package = ".".join(package_parts) if all(p.isidentifier() for p in package_parts) else None
                analysis = analyze_relationships(fact, package=package or None)
                observed = {r.reference for r in analysis.relationships}
                # Do not copy the whole discovered index into every capture.
                source_bindings = [b for b in bindings if b.reference in observed]
                if fact.target.source_handle is not None:
                    upstream = next((s for s in discovery.candidates
                                     if s.logical_path == fact.target.source_handle), None)
                    if upstream is not None:
                        kind = {".modelspec": c.ArtifactKind.MODELSPEC,
                                ".experimentspec": c.ArtifactKind.EXPERIMENTSPEC}.get(Path(upstream.logical_path).suffix)
                        if kind is not None:
                            source_bindings = [b for b in source_bindings if b.reference != upstream.logical_path]
                            source_bindings.append(ReferenceBinding(upstream.logical_path, RelationshipScope.INTERNAL,
                                "selected header reference matches discovered name; upstream not read",
                                (c.ArtifactTarget(upstream.logical_path, kind, c.ArtifactOwnership.DECLARATIVE),)))
                external = {r.reference for r in analysis.relationships
                    if r.kind == "import" and r.scope is RelationshipScope.UNKNOWN
                    and r.reference not in {b.reference for b in source_bindings}
                    and r.reference.split(".")[0] in sys.stdlib_module_names}
                if external:
                    source_bindings.extend(ReferenceBinding(name, RelationshipScope.EXTERNAL,
                        "interpreter stdlib-name hint only; not imported, located or runtime-resolved")
                        for name in sorted(external))
                if source_bindings:
                    analysis = analyze_relationships(fact, bindings=tuple(source_bindings), package=package or None)
                results.append(SourceObservation(selection, fact, analysis))
            except EvidenceError as exc:
                results.append(SourceObservation(selection, diagnostic=str(exc)))
            except (OSError, ValueError, RuntimeError):
                results.append(SourceObservation(selection, diagnostic="source_missing_denied_invalid_or_sensitive"))
        return tuple(results)

    def check_sources_current(self, discovery, observations):
        """Explicitly re-read retained selections; stat equality is insufficient."""
        current = self.consult_sources(discovery, tuple(o.selection for o in observations))
        return tuple(replace(old, freshness=(
            "UNAVAILABLE: " + new.diagnostic if new.fact is None else
            "CURRENT at explicit check" if old.fact is not None and old.fact.content == new.fact.content else
            "STALE: captured bytes changed; select and consult again"))
            for old, new in zip(observations, current, strict=True))

    def sources_context(self, inputs):
        """Recheck authorized S2 captures before shared preparation/use/cache.

        Only selected observations are reread, under the unchanged S2 physical
        aggregate cap. Reference candidates never become implicit content.
        """
        if not inputs.source_selections:
            if inputs.source_observations:
                raise AssistanceError("explicit_source_selection_required")
            return ()
        observations = inputs.source_observations
        if (inputs.source_discovery is None or len(observations) != len(inputs.source_selections)
                or any(o.fact != s.fact for o, s in zip(observations, inputs.source_selections, strict=True))):
            raise AssistanceError("explicit_consulted_source_snapshot_required")
        current = self.consult_sources(inputs.source_discovery, tuple(o.selection for o in observations))
        for old, new in zip(observations, current, strict=True):
            if new.fact is None:
                raise AssistanceError("selected_sources_unavailable:" + new.diagnostic)
            if old.fact != new.fact:
                raise AssistanceError("selected_sources_changed_consult_again")
        return selected_source_context(inputs.source_selections)

    def attachment(self, path, *, start=0, end=None, approved_resolved=None, budget_policy=None, cancellation=None):
        return self._attachment_snapshots(path, ((start, end),), approved_resolved=approved_resolved,
            budget_policy=budget_policy, cancellation=cancellation)[0]

    def _attachment_snapshots(self, path, ranges, *, approved_resolved=None, budget_policy=None, cancellation=None):
        """One streaming identity pass for all explicit ranges of this source."""
        from core.llm.document_context import DocumentError, capture
        path = Path(path)
        try:
            if not path.is_absolute():
                raise AssistanceError("absolute_attachment_required")
            resolved = path.resolve(strict=True)
            if resolved != path.absolute() and str(resolved) != approved_resolved:
                raise AssistanceError("select_resolved_attachment_explicitly: " + str(resolved))
            if not resolved.is_file() or resolved.suffix.lower() not in {
                    ".md", ".tex", ".py", ".modelspec", ".experimentspec", ".txt", ".json", ".csv", ".tsv"}:
                raise AssistanceError("unsupported_attachment_use_inert_utf8_text")
            policy = budget_policy or c.BudgetPolicy()
            budget = selection_budget(policy, self.service.budget)
            captured = capture(resolved, ranges,
                byte_limit=512000 if policy.documents is None else policy.documents.file_bytes,
                selection_limit=budget.max_item_chars, cancellation=cancellation)
            try:
                # Whole selected strings are bounded. A secret crossing a read
                # boundary cannot bypass the existing scanner.
                reject_secrets((*captured.selections, str(path), str(resolved)))
            except ValueError:
                raise AssistanceError("attachment_sensitive_content") from None
            scope = "repository-associated (no ownership grant)" if self.project and resolved.is_relative_to(self.project) else "external / explicitly selected"
            return tuple(AttachmentSnapshot(str(path), str(resolved), captured.raw_hash, captured.text_hash,
                captured.byte_count, text, start, captured.total_characters if end is None else end,
                captured.total_characters, scope, (), start == 0 and end is None)
                for (start, end), text in zip(ranges, captured.selections, strict=True))
        except DocumentError as exc:
            raise AssistanceError(str(exc)) from None
        except AssistanceError:
            raise
        except (OSError, UnicodeError, ValueError, RuntimeError):
            raise AssistanceError("attachment_missing_unreadable_or_sensitive") from None

    def attachments(self, paths, *, start=0, end=None, budget_policy=None, cancellation=None):
        """Validate each explicit selection, retaining failures by source/range."""
        accepted, rejected = [], []
        policy = budget_policy or c.BudgetPolicy()
        for index, path in enumerate(dict.fromkeys(paths)):
            selection = AttachmentSelection(str(Path(path)), start, end)
            try:
                if policy.documents is not None and index >= 16:
                    raise AssistanceError("explicit_context_budget_exceeded")
                if policy.documents is not None:
                    # Stat is only an early resource refusal. Captured full hashes
                    # still establish identity; size/mtime never establish freshness.
                    size = Path(path).stat().st_size
                    if sum(s.byte_count for s in accepted) + size > policy.documents.collection_bytes:
                        raise AssistanceError("attachment_collection_size_limit")
                snapshot = self.attachment(selection.selected_path, start=start, end=end,
                    budget_policy=policy, cancellation=cancellation)
                if policy.documents is not None and sum(len(s.text) for s in accepted) + len(snapshot.text) > policy.documents.selected_characters:
                    raise AssistanceError("explicit_context_budget_exceeded")
                accepted.append(snapshot)
            except OSError:
                rejected.append(AttachmentRejection(selection, "attachment_missing_unreadable_or_sensitive"))
            except AssistanceError as exc:
                # These are the existing bounded diagnostic codes, never provider bodies.
                rejected.append(AttachmentRejection(selection, str(exc)))
        return AttachmentBatch(tuple(accepted), tuple(rejected))

    def document_stages(self, path, *, characters=64_000, budget_policy=None, cancellation=None):
        """Local plan only. A stage remains an ordinary, separately reviewed request."""
        from core.llm.document_context import CapturedText, staged_plan
        captured = self.attachment(path, start=0, end=1, budget_policy=budget_policy, cancellation=cancellation)
        return staged_plan(CapturedText(captured.raw_hash, captured.text_hash,
            captured.byte_count, captured.total_chars, (), ()), characters=characters)

    def document_stage(self, path, plan, index, *, budget_policy=None, cancellation=None):
        from core.llm.document_context import DocumentError, DocumentSelectionPlan
        if type(plan) is not DocumentSelectionPlan or plan.strategy != "staged" or type(index) is not int or not 0 <= index < len(plan.ranges):
            raise AssistanceError("invalid_document_stage")
        start, end = plan.ranges[index]
        snapshot = self.attachment(path, start=start, end=end, budget_policy=budget_policy, cancellation=cancellation)
        if snapshot.raw_hash != plan.source_hash or snapshot.total_chars != plan.total_characters:
            raise DocumentError("attachment_changed_select_again")
        return replace(snapshot, stage_plan=plan, stage_index=index)

    @staticmethod
    def attachment_collection_diagnostic(attachments, budget_policy=None):
        """Current accepted source-set guard; no reads or independent GUI policy."""
        limit = 2000000 if budget_policy is None or budget_policy.documents is None else budget_policy.documents.collection_bytes
        if sum(s.byte_count for s in {s.resolved_path: s for s in attachments}.values()) > limit:
            return "attachment_collection_size_limit"
        return None

    def explicit_context(self, inputs, *, cancellation=None):
        """Target/text, history by conversation/turn/range, then path/range attachments.

        Identical selections collapse; file ranges use source identity, never
        text equality. RAG evidence keeps its own deduplication.
        """
        result, spans = [], {}
        histories = sorted(set(inputs.history), key=lambda s: (
            s.conversation.conversation_id, next((i for i, t in enumerate(s.conversation.turns) if t.turn_id == s.turn_id), -1), s.start, s.end))
        for selection in histories:
            record = selection.conversation
            if record.project != (None if self.project is None else str(self.project)):
                raise AssistanceError("history_scope_mismatch")
            if selection.persisted:
                current = self.service.state.read_conversation(record.project, record.conversation_id)
                if current.revision != record.revision:
                    raise AssistanceError("selected_history_changed_or_deleted")
            elif getattr(self, "history_owner", None) is not None:
                current = self.history_owner.resolve(record.project, record.conversation_id)
                if current is None or current.turns[:len(record.turns)] != record.turns:
                    raise AssistanceError("selected_history_changed_or_deleted")
            turn = next((t for t in record.turns if t.turn_id == selection.turn_id), None)
            if turn is None or not 0 <= selection.start < selection.end <= len(turn.text):
                raise AssistanceError("invalid_history_selection")
            key = "history:" + record.conversation_id + ":" + turn.turn_id
            self._context_range(spans, key, selection.start, selection.end)
            locator = f"{key}; role={turn.role}; revision={record.revision}; chars={selection.start}:{selection.end}/{len(turn.text)}"
            result.append(SuppliedContext(key + f":{selection.start}:{selection.end}",
                turn.text[selection.start:selection.end], locator, "untrusted_history",
                selection.start != 0 or selection.end != len(turn.text)))
        attachments = sorted(set(inputs.attachments), key=lambda s: (s.resolved_path, s.start, s.end))
        collection_diagnostic = self.attachment_collection_diagnostic(attachments, inputs.budget_policy)
        if collection_diagnostic:
            raise AssistanceError(collection_diagnostic)
        current_selections = {}
        for selected_path, resolved_path in dict.fromkeys((s.selected_path, s.resolved_path) for s in attachments):
            group = tuple(s for s in attachments if (s.selected_path, s.resolved_path) == (selected_path, resolved_path))
            captured = self._attachment_snapshots(selected_path,
                tuple((s.start, None if s.whole_file else s.end) for s in group),
                approved_resolved=resolved_path, budget_policy=inputs.budget_policy, cancellation=cancellation)
            current_selections.update(zip(group, captured, strict=True))
        for item in attachments:
            try:
                current = current_selections[item]
                if item.stage_plan is not None:
                    plan = item.stage_plan
                    if (plan.strategy != "staged" or plan.source_hash != current.raw_hash
                            or plan.total_characters != current.total_chars
                            or not 0 <= item.stage_index < len(plan.ranges)
                            or plan.ranges[item.stage_index] != (current.start, current.end)):
                        raise AssistanceError("stale_document_stage")
                    current = replace(current, stage_plan=plan, stage_index=item.stage_index)
                if current != item:
                    raise AssistanceError("attachment_changed_select_again")
            except AssistanceError as exc:
                raise AssistanceError(f"{exc};selection={item.selection.identity}") from None
            if inputs.target_path and str(inputs.target_path.resolve()) == item.resolved_path:
                raise AssistanceError("attachment_duplicates_workflow_target")
            self._context_range(spans, item.resolved_path, item.start, item.end)
            key = attachment_context_handle(item)
            locator = (f"{item.resolved_path}; {item.scope}; raw={item.raw_hash}; utf8_text={item.text_hash}; "
                       f"chars={item.start}:{item.end}/{item.total_chars}; losses={','.join(item.losses) or 'none'}")
            if item.stage_plan is not None:
                locator += (f"; explicit document stage {item.stage_index + 1}/{len(item.stage_plan.ranges)}; "
                    "partial analysis only; other stages are not included or analyzed by this request")
            result.append(scientific_file_context(item, key=key, locator=locator) or SuppliedContext(
                key, item.text, locator, "explicit_attachment", item.start != 0 or item.end != item.total_chars))
        try:
            result.extend(item.as_supplied_context() for item in inputs.scientific_results)
        except ValueError as exc:
            raise AssistanceError(str(exc)) from None
        sources = self.sources_context(inputs)
        self._check_source_channel_overlap(inputs)
        from core.llm import compaction
        try:
            derived = []
            for record in inputs.compactions:
                if record.project != (None if self.project is None else str(self.project)):
                    raise AssistanceError("history_scope_mismatch")
                if inputs.continuity is not None and inputs.include_previous:
                    covered = {ref.turn_id for ref in inputs.continuity.coverage}
                    if any(ref.conversation_id == inputs.continuity.conversation_id
                            and ref.turn_id in covered for ref in record.references):
                        raise AssistanceError("continuity_duplicates_legacy_compaction")
                derived.append(compaction.supplied(record, self.resolve_history_reference))
        except compaction.CompactionError as exc:
            raise AssistanceError(str(exc)) from None
        if inputs.continuity is not None and inputs.include_previous:
            from core.llm import continuity
            if inputs.conversation is None:
                raise AssistanceError("continuity_conversation_required")
            current = inputs.conversation
            owner = getattr(self, "history_owner", None)
            if owner is not None:
                current = owner.resolve(current.project, current.conversation_id)
            derived.append(continuity.supplied(inputs.continuity, current))
        research = ()
        if inputs.research is not None:
            if inputs.conversation is None:
                raise AssistanceError("research_evidence_scope_changed")
            research = self.service.research_context(inputs.research, research_session=self._research,
                                                     conversation=inputs.conversation)
        return (*result, *sources, *derived, *research)

    def resolve_history_reference(self, ref):
        if ref.persisted:
            return self.service.state.read_conversation(ref.project, ref.conversation_id)
        owner = getattr(self, "history_owner", None)
        return None if owner is None else owner.resolve(ref.project, ref.conversation_id)

    def _check_source_channel_overlap(self, inputs):
        """Compare existing file identities/extents across explicit channels.

        Sources offsets address extracted text; attachment offsets address raw
        UTF-8 text. Without a common representation, reject the same file rather
        than invent a normalization/offset mapping. samefile also covers aliases.
        This metadata-only check grants no acquisition and keeps no new identity.
        """
        diagnostic = "source_context_overlap_or_unverifiable_choose_one"
        sources = tuple((self._sources_path(o.selection), s)
                        for o, s in zip(inputs.source_observations, inputs.source_selections, strict=True))
        try:
            for index, (path, selected) in enumerate(sources):
                if (inputs.target_path is not None and inputs.intent is not c.Intent.CREATE
                        and path.samefile(inputs.target_path)):
                    raise AssistanceError(diagnostic)  # Target captures the whole saved document.
                content = selected.fact.content
                for attachment in inputs.attachments:
                    if not path.samefile(attachment.resolved_path):
                        continue
                    if (content.representation != EXTRACTOR or content.transformations
                            or content.revision.byte_start != 0
                            or content.revision.total_bytes != content.revision.byte_length
                            or content.revision.raw_hash != attachment.raw_hash
                            or any(f.cell_index is not None for f in selected.fragments)
                            or any(f.start < attachment.end and attachment.start < f.end
                                   for f in selected.fragments)):
                        raise AssistanceError(diagnostic)
                for other_path, other in sources[:index]:
                    if path.samefile(other_path) and (
                            content.identity != other.fact.content.identity
                            or any(a.cell_index == b.cell_index and (
                                (a.start, a.end) == (b.start, b.end)
                                or a.start < b.end and b.start < a.end)
                                for a in selected.fragments for b in other.fragments)):
                        raise AssistanceError(diagnostic)
        except (OSError, ValueError, RuntimeError):
            raise AssistanceError(diagnostic) from None

    @staticmethod
    def _context_range(spans, key, start, end):
        if any(start < b and a < end for a, b in spans.get(key, ())):
            raise AssistanceError("overlapping_context_ranges_choose_one")
        spans.setdefault(key, []).append((start, end))

    def model_choices(self, profile_id=None):
        """Only compatible existing profiles; no model discovery or transport."""
        from dataclasses import replace
        selected, _ = self.service.state.selected_profile(profile_id)
        def identity(profile):
            return (None if profile.generation is None else replace(profile.generation, model=c.ModelIdentity("comparison")),
                    profile.embedding, profile.fallback_routes, profile.allow_remote_egress,
                    profile.persistent_payloads, profile.kind, profile.retention_policy_hash, profile.policy_version)
        choices = []
        for name in self.service.selections()["profiles"]:
            try:
                candidate, _ = self.service.state.selected_profile(name)
                if candidate.generation and identity(candidate) == identity(selected):
                    choices.append((name, candidate.generation.model.requested))
            except ValueError:
                continue
        return selected, tuple(choices)

    def _source(self, inputs):
        context, target = [], None
        budget = selection_budget(inputs.budget_policy, self.service.budget)
        path = inputs.target_path
        if path is not None:
            if not path.is_absolute():
                raise AssistanceError("absolute_selected_artifact_required")
            kinds = {".modelspec": c.ArtifactKind.MODELSPEC,
                     ".experimentspec": c.ArtifactKind.EXPERIMENTSPEC,
                     ".py": c.ArtifactKind.PYTHON, ".ipynb": c.ArtifactKind.NOTEBOOK,
                     ".csv": c.ArtifactKind.DATASET, ".tsv": c.ArtifactKind.DATASET}
            if path.suffix.lower() not in kinds:
                raise AssistanceError("unsupported_selected_artifact")
            kind = kinds[path.suffix.lower()]
            if inputs.intent is c.Intent.CREATE:
                try:
                    path.lstat()
                except FileNotFoundError:
                    if not path.parent.is_dir():
                        raise AssistanceError("create_destination_parent_required") from None
                    owner = (c.ArtifactOwnership.DECLARATIVE if kind in {
                        c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC} else
                        c.ArtifactOwnership.USER if inputs.user_owned else c.ArtifactOwnership.UNKNOWN)
                    target = c.ArtifactTarget(str(path), kind, owner)
                    if inputs.context_text:
                        context.append(SuppliedContext("explicit_context", inputs.context_text))
                    return target, tuple(context)
                except OSError:
                    raise AssistanceError("create_destination_unreadable") from None
                raise AssistanceError("create_requires_new_destination")
            try:
                with path.open(encoding="utf-8", newline="") as stream:
                    text = stream.read(budget.max_item_chars + 1)
                if "\x00" in text:
                    raise ValueError("binary")
                status = classify_source_status(path, project_root=self.project)
            except (OSError, UnicodeError, ValueError):
                raise AssistanceError("selected_artifact_unavailable_or_unreadable") from None
            if len(text) > budget.max_item_chars:
                raise AssistanceError(f"selected_artifact_exceeds_context_budget;unit=characters;actual_at_least={len(text)};limit={budget.max_item_chars}")
            owner = (c.ArtifactOwnership.GENERATED if status.status in {
                SourceStatus.GENERATED, SourceStatus.STALE_GENERATED} else
                c.ArtifactOwnership.DECLARATIVE if kind in {
                    c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC} else
                c.ArtifactOwnership.USER if status.is_editable_source or (
                    inputs.user_owned and status.status is SourceStatus.UNKNOWN) else c.ArtifactOwnership.UNKNOWN)
            target = c.ArtifactTarget(str(path), kind, owner,
                None if status.source_path is None else str(status.source_path))
            context.append(SuppliedContext("selected_artifact", text, str(path)))
        if inputs.context_text:
            context.append(SuppliedContext("explicit_context", inputs.context_text))
        return target, tuple(context)

    def _request(self, inputs, request_id, *, cancellation=None):
        if inputs.research is not None and (inputs.intent is not c.Intent.QUESTION or inputs.rag_requested):
            raise AssistanceError("research_excerpts_require_question_without_rag")
        target, context = self._source(inputs)
        context += self.explicit_context(inputs, cancellation=cancellation)
        other_context = tuple(x for x in context if x.handle != "selected_artifact"
                              and x.role not in ATTACHMENT_ROLES
                              and x.role not in {"selected_source", "scientific_result"})
        if len({x.text for x in other_context}) != len(other_context):
            raise AssistanceError("duplicate_explicit_context_choose_one")
        budget = selection_budget(inputs.budget_policy, self.service.budget)
        if (len(context) > budget.max_items or any(len(item.text) > budget.max_item_chars for item in context)
                or sum(len(item.text) for item in context) > budget.max_total_chars):
            raise AssistanceError(f"explicit_context_budget_exceeded;items={len(context)}/{budget.max_items};"
                f"characters={sum(len(item.text) for item in context)}/{budget.max_total_chars};per_item={budget.max_item_chars}")
        if not inputs.rag_requested and inputs.evidence_paths:
            raise AssistanceError("evidence_requires_explicit_rag")
        request = self.service.request(inputs.question, request_id=request_id,
            profile_id=inputs.profile_id, persona_id=inputs.persona_id, mode=inputs.mode, intent=inputs.intent,
            custom_system=inputs.custom_system, target=target,
            context_handles=tuple(x.handle for x in context),
            max_output_tokens=inputs.max_output_tokens, rag_requested=inputs.rag_requested,
            reasoning_effort=inputs.reasoning_effort, budget_policy=inputs.budget_policy, model_id=inputs.model_id)
        if inputs.rag_requested:
            routes = tuple(r for r in (request.profile.generation, *request.profile.fallback_routes)
                           if r is not None and r.operation is c.Operation.GENERATION)
            capabilities = tuple(item for route in routes
                for item in effective_capabilities(route, self.service.config))
            try:
                request = replace(request, budget_policy=rag_budget_policy(request, capabilities,
                    model_budget=inputs.model_budget, model_windows=inputs.model_windows))
            except (EvidenceError, BudgetError) as exc:
                raise AssistanceError(str(exc)) from None
        return request, target, context

    def _prepare_generation(self, request, context, inputs, *, evidence=None):
        # RAG declarations are already frozen in the request for every stage.
        # Preserve the existing direct-call rejection of a legacy ModelBudget.
        budget = None if inputs.rag_requested else inputs.model_budget
        conversation = self.conversation_input(inputs)
        if inputs.intent is c.Intent.QUESTION:
            def prepare_question(candidate, selected, dialogue):
                return self.service.prepare(candidate, family=inputs.family, context=selected,
                    evidence=evidence, model_budget=budget, conversation=dialogue,
                    **({} if inputs.research is None else {
                        "research": inputs.research, "research_session": self._research}),
                    **({} if inputs.memory is None else {"memory": inputs.memory}),
                    **({} if not inputs.source_selections else {"sources": inputs.source_selections}))
            try:
                return prepare_question(request, context, conversation), None
            except AssistanceError as exc:
                capacity = {"complete_prompt_exceeds_input_budget", "canonical_serialized_request_limit",
                    "mandatory_prompt_and_output_exceed_model_budget", "auto_output_below_floor"}
                if (str(exc).split(";", 1)[0] not in capacity
                        or inputs.continuity is None or not inputs.include_previous):
                    raise
                # Local counterfactual admission only, never an executable request:
                # all independently selected sources/memory/evidence stay present.
                selected = tuple(item for item in context if item.handle != "continuity:" + inputs.continuity.identity)
                candidate = replace(request, context_handles=tuple(item.handle for item in selected))
                try:
                    # Preserve coverage-dependent Required Memory admission:
                    # RDX may fit it only alongside its exact recent originals.
                    prepare_question(candidate, selected, conversation)
                except AssistanceError as mandatory:
                    if str(mandatory).split(";", 1)[0] in capacity:
                        raise AssistanceError("continuity_mandatory_context_exceeds_budget;" + str(mandatory)) from None
                    raise
                raise
        source = next((item.text for item in context if item.handle == "selected_artifact"), None)
        explicit = tuple(item for item in context if item.handle != "selected_artifact")
        workflow = WorkflowService(self.service).prepare(request, source=source, context=explicit,
            family=inputs.family, evidence=evidence, model_budget=budget, conversation=conversation,
            output_mode=c.OutputMode.JSON_SCHEMA if inputs.output_mode is None else inputs.output_mode,
            **({} if inputs.memory is None else {"memory": inputs.memory}),
            **({} if not inputs.source_selections else {"sources": inputs.source_selections}))
        return workflow.shared, workflow

    def conversation_input(self, inputs):
        """Project the active committed record; never read a persisted history store."""
        record = inputs.conversation
        if record is None:
            return None
        if record.project != (None if self.project is None else str(self.project)):
            raise AssistanceError("conversation_scope_mismatch")
        ids = Counter(turn.turn_id for turn in record.turns)
        eligible = tuple(eligible_completed_pairs(record.turns))
        eligible_ids = {turn.turn_id for _, user, answer in eligible for turn in (user, answer)}
        positions = []
        for selection in set(inputs.history):
            snapshot = selection.conversation
            if snapshot.conversation_id != record.conversation_id:
                continue
            if (snapshot.project != record.project or ids[selection.turn_id] != 1
                    or snapshot.turns != record.turns[:len(snapshot.turns)]
                    or sum(turn.turn_id == selection.turn_id for turn in snapshot.turns) != 1):
                raise AssistanceError("selected_history_changed_or_ambiguous")
            ordinal = next(i for i, turn in enumerate(record.turns) if turn.turn_id == selection.turn_id)
            turn = record.turns[ordinal]
            positions.append(ConversationPosition(
                f"history:{record.conversation_id}:{turn.turn_id}:{selection.start}:{selection.end}",
                turn.turn_id, ordinal, selection.start, selection.end, turn.role,
                turn.turn_id in eligible_ids))
        explicit = {p.turn_id for p in positions}
        covered = set()
        if inputs.continuity is not None and inputs.include_previous:
            from core.llm import continuity
            continuity.ensure_current(inputs.continuity, record)
            covered = {r.turn_id for r in inputs.continuity.coverage}
            if covered & explicit:
                raise AssistanceError("continuity_duplicates_explicit_history")
        pairs, overlaps = [], 0
        for ordinal, user, answer in eligible:
            if user.turn_id in covered:
                continue
            if {user.turn_id, answer.turn_id} & explicit:
                overlaps += 1
                continue
            user_item, user_position = dialogue_entry(record, user, ordinal)
            answer_item, answer_position = dialogue_entry(record, answer, ordinal + 1)
            pairs.append((user_item, answer_item))
            positions.extend((user_position, answer_position))
        return ConversationInput(record.conversation_id, tuple(pairs), inputs.include_previous,
            len(record.turns) - len(covered) - 2 * (len(pairs) + overlaps), overlaps,
            tuple(sorted(positions, key=lambda p: (p.ordinal, p.start, p.end))), legacy_positions=bool(explicit))

    def prepare(self, inputs: LlmQuestionInput, *, previous=None, outcome=None, continuity_update=None, cancellation=None):
        """No provider calls. Invoke off-thread for selected evidence extraction."""
        self.ensure_memory_current(inputs)
        request_id = uuid4().hex if previous is None else previous.preview.request.request_id
        request, target, context = self._request(inputs, request_id, cancellation=cancellation)
        workflow = None
        initial_generation_admission = None
        if inputs.intent is not c.Intent.QUESTION:
            if target is not None and target.ownership is c.ArtifactOwnership.GENERATED:
                raise AssistanceError("generated_artifact_redirect_to_source: "
                    + (target.source_handle or "authoritative declaration required"))
            check_workflow(request, next((x.text for x in context if x.handle == "selected_artifact"), None),
                           family=inputs.family)
        if previous is not None:
            if inputs != previous.inputs:
                from core.llm import continuity
                if (continuity_update is not inputs.continuity or type(continuity_update) is not continuity.Summary
                        or previous.preview.action is not c.Action.QUERY_EMBEDDING
                        or replace(inputs, continuity=previous.inputs.continuity) != previous.inputs):
                    raise AssistanceError("request_changed_prepare_again")
                continuity.ensure_current(continuity_update, inputs.conversation)
                parent = previous.inputs.continuity
                if parent is not None and continuity_update.coverage[:len(parent.coverage)] != parent.coverage:
                    raise AssistanceError("continuity_parent_coverage_mismatch")
            self.ensure_current(previous)
            if outcome is None or outcome.status is not c.CompletionStatus.COMPLETED:
                raise AssistanceError("evidence_stage_not_completed")
        if not inputs.rag_requested:
            shared, workflow = self._prepare_generation(request, context, inputs)
        elif previous is None:
            if self.project is None:
                raise AssistanceError("explicit_project_required_for_rag")
            if not inputs.evidence_paths or inputs.recipe is None:
                raise AssistanceError("explicit_evidence_and_recipe_required")
            if any(not p.is_absolute() for p in inputs.evidence_paths):
                raise AssistanceError("absolute_evidence_paths_required")
            # Complete mandatory selected text is available here: check before
            # extraction or embeddings. The later stage still assesses evidence.
            direct = replace(request, rag_requested=False)
            generation, _ = self._prepare_generation(direct, context, replace(inputs, rag_requested=False, model_budget=None))
            initial_generation_admission = GenerationAdmission.from_question(generation)
            selections = tuple(SourceSelection(str(self.project), "workbench-selection",
                str(p.parent), p.name, approved_document=True) for p in inputs.evidence_paths)
            corpus = collect(selections)
            shared = self.service.prepare_index(request, corpus, recipe=inputs.recipe)
        elif previous.preview.action is c.Action.BUILD_INDEX:
            if outcome.index is None:
                raise AssistanceError("evidence_index_missing")
            shared = self.service.prepare_query(request, outcome.index)
        elif previous.preview.action is c.Action.QUERY_EMBEDDING:
            if outcome.query is None or previous.shared.index is None:
                raise AssistanceError("evidence_query_missing")
            evidence = retrieve(previous.shared.index, outcome.query)
            shared, workflow = self._prepare_generation(request, context, inputs, evidence=evidence)
        else:
            raise AssistanceError("generation_requires_new_preparation")
        state = self.service.state
        _, profile_scope = state.selected_profile(inputs.profile_id)
        user = state.read(c.StateOwner.USER)
        project = state.read(c.StateOwner.PROJECT) if self.project is not None else None
        persona_scope = c.resolve_selection(request=inputs.persona_id,
            project=None if project is None else project["selection"].get("persona"),
            user=user["defaults"].get("persona"), shipped=DEFAULT_PERSONA.persona_id,
            project_selected=project is not None).scope
        pdf_reviews = (() if not isinstance(shared, PreparedQuestion) or shared.research is None else
                       self._research.prepared_pdf_reviews(shared.research))
        return WorkbenchPreparation(inputs, shared, context, target,
            (("profile", profile_scope.value), ("persona", persona_scope.value)), workflow,
            initial_generation_admission, pdf_reviews)

    def ensure_source_current(self, prepared, *, cancellation=None):
        """Read only the reviewed source snapshot; no prompt/provider/cache work."""
        self.ensure_memory_current(prepared.inputs)
        target, context = self._source(prepared.inputs)
        context += self.explicit_context(prepared.inputs, cancellation=cancellation)
        if target != prepared.target or context != prepared.source_context:
            raise AssistanceError("selected_source_changed_prepare_again")

    def ensure_current(self, prepared, *, cancellation=None):
        """Re-read selected disk input and selections before shared authorization/use."""
        self.ensure_source_current(prepared, cancellation=cancellation)
        request, _, context = self._request(prepared.inputs, prepared.preview.request.request_id, cancellation=cancellation)
        shared = prepared.shared
        if isinstance(shared, PreparedQuestion):
            current, workflow = self._prepare_generation(request, context, prepared.inputs,
                                                         evidence=shared.evidence)
            if workflow != prepared.workflow:
                raise AssistanceError("stale_workflow_preparation")
        elif shared.index is None:
            current = self.service.prepare_index(request, shared.corpus, recipe=shared.recipe,
                persist_index_metadata=shared.persist_index_metadata)
        else:
            current = self.service.prepare_query(request, shared.index)
        if current != shared:
            raise AssistanceError("stale_preparation")

    def execute(self, prepared, authorization, *, cancellation, on_dispatch=None, generation_permission=None):
        if generation_permission is not None and (prepared.preview.action is not c.Action.SEND
                or prepared.workflow is not None):
            raise AssistanceError("remote_generation_session_permission_required")
        selection = getattr(prepared.shared, "conversation_selection", None)
        if (prepared.inputs.continuity is not None and prepared.inputs.include_previous and selection
                and selection.eligible_pairs - selection.omitted_pairs < min(2, selection.eligible_pairs)):
            raise AssistanceError("continuity_recent_exchanges_need_space")
        self.ensure_current(prepared, cancellation=cancellation)
        if prepared.preview.action is c.Action.SEND:
            def check_consistency():
                if generation_permission is not None:
                    owner, permit = generation_permission
                    owner.check(permit, prepared.shared, epoch=digest(self.service.state.profile_configuration()))
                if source_check:
                    self.ensure_source_current(prepared, cancellation=cancellation)
            def report_dispatch(route):
                if generation_permission is not None:
                    owner, permit = generation_permission
                    try:
                        owner.commit_dispatch(permit, prepared.shared,
                            epoch=digest(self.service.state.profile_configuration()), route=route)
                    except AssistanceError as exc:
                        raise LLMExecutionError(exc.code) from None
                if on_dispatch is not None:
                    on_dispatch(route)
            source_check = bool(prepared.inputs.target_path or prepared.inputs.attachments or prepared.inputs.history
                or prepared.inputs.memory is not None or prepared.inputs.source_selections
                or prepared.inputs.compactions or prepared.inputs.continuity or prepared.inputs.research is not None
                or prepared.inputs.scientific_results)
            executor = self.service if prepared.workflow is None else WorkflowService(self.service)
            outcome = executor.execute(prepared.shared if prepared.workflow is None else prepared.workflow,
                authorization, cancellation=cancellation,
                consistency_check=check_consistency if source_check or generation_permission is not None else None,
                **({} if prepared.inputs.research is None else {"research_session": self._research}),
                **({"on_dispatch": report_dispatch} if prepared.workflow is None
                    and (on_dispatch is not None or generation_permission is not None) else {}))
            if outcome.result.status is not c.CompletionStatus.COMPLETED:
                # Preserve L1's sanitized terminal failure instead of masking it
                # with a post-execution source/preparation diagnostic.
                if isinstance(outcome, WorkflowOutcome) and outcome.assistance.incomplete is not None:
                    assessment = prepared.preview.budget_assessment
                    allowance = (prepared.preview.request.max_output_tokens if assessment is None
                                 else assessment.effective_output_tokens)
                    outcome = replace(outcome, diagnostics=(*outcome.diagnostics,
                        f"Total output allowance: {allowance} tokens (including reasoning)."))
                return outcome
        else:
            outcome = self.service.execute_evidence(prepared.shared, authorization, cancellation=cancellation)
        # Disk changes during execution cannot become a current UI result.
        self.ensure_current(prepared)
        return outcome

    def preview_summary(self, prepared):
        p = prepared.preview
        request = p.request
        lines = [f"{p.action.value.upper()} · {request.intent.value.replace('_', ' ')}",
            "Target: " + ("none — direct question" if request.target is None else request.target.handle),
            f"Profile: {request.profile.profile_id} · Persona: {request.persona.display_name}",
            f"Mode: {request.mode.value}",
            *([f"Response format: {p.output_format.review_label}"] if p.action is c.Action.SEND else []),
            *([f"Reasoning effort: {request.reasoning_effort or 'Default (omitted)'}"]
              if p.action is c.Action.SEND else []),
            *[f"Route: {r.provider.adapter} / {r.model.requested} / {r.runtime.locality.value} / {r.runtime.endpoint}"
              for r in p.routes],
            *[f"Transport: {'native conversation messages' if item.mode == 'native_messages' else 'compatible text'}"
              f" / {item.endpoint} / {item.reason}"
              + (f" / configured projection: {item.declared_endpoint}" if item.endpoint != item.declared_endpoint else "")
              for item in p.message_projections],
            "Remote egress: " + ("YES — confirmation required" if any(
                r.runtime.locality is c.Locality.REMOTE for r in p.routes) else "no"),
            "Context: " + (", ".join(x.locator for x in p.context.items) or "none"),
            f"Explicit input budget: {len(prepared.source_context)} items / "
                f"{sum(len(x.text) for x in prepared.source_context)} characters; "
                f"output ceiling {request.max_output_tokens} total tokens (including reasoning); "
                f"model input estimate {p.token_estimate if p.token_estimate is not None else 'unknown'}",
            "RAG: " + ("explicit staged evidence" if request.rag_requested else "disabled"),
            "History selection: " + str(len(prepared.inputs.history)) +
                (" frozen for later generation; not sent in this embedding stage" if p.action is not c.Action.SEND
                 else " explicit selections included in this generation payload"),
            f"Sources: {len(prepared.inputs.source_selections)} selected consulted captures; "
                + ("exact fragments included, all-or-refuse budget; no transmission yet" if p.action is c.Action.SEND
                   else "held for generation; NOT sent in this embedding stage"),
            "Cache: " + ("opt-in plaintext with shared TTL/quota" if json.loads(p.serialized_messages)["cache"] else "disabled"),
            self.conversation_summary(prepared),
            "History persistence: " + json.dumps(self.service.state.history_policy(self.project), ensure_ascii=False)
                + "; independent of active conversation context. Provider retention is external policy.",
            "Omissions: " + ("; ".join(p.context.omissions) or "none reported"),
            "Diagnostics: " + ("; ".join(p.diagnostics) or "none"),
            "Candidate is not applied. Static checks do not establish scientific validity.",
            "Preview identity: " + p.preview_hash]
        if request.target and request.target.source_handle:
            lines.append("Authoritative source: " + request.target.source_handle)
        if prepared.inputs.research is not None:
            lines.append(f"Internet research: {len(prepared.inputs.research.sources)} admitted abstracts or sections. "
                         "The exact excerpts are in this Send Preview. Research approval is separate.")
        lines.append(self.budget_summary(prepared))
        presentation = effective_context_view(prepared.inputs.memory, prepared)
        lines.extend((presentation.summary, *presentation.details))
        if prepared.inputs.memory is not None:
            included = [item for item in p.context.items if item.role == "scientific_working_memory"]
            lines.append(f"Scientific memory: {len(included)} reviewed revisions included; "
                f"{len(prepared.inputs.memory.required)} explicitly required. Derived/unverified; "
                "request metadata and memory count toward all budgets. Existing answer persistence remains independent.")
            if isinstance(prepared.shared, PreparedQuestion):
                for item in prepared.shared.composition.entries:
                    if item.role == "scientific_working_memory":
                        data = json.loads(item.text)
                        lines.append(f"Memory {data['content']['record_id']}: {data['coverage']} · revision {data['revision']}")
        return "\n".join(lines)

    @staticmethod
    def conversation_summary(prepared):
        if not isinstance(prepared.shared, PreparedQuestion):
            return "Previous messages are held for generation; none are sent in this embedding stage."
        selected = prepared.shared.conversation_selection
        if selected is None:
            return "No automatic conversation context supplied."
        if not selected.enabled:
            return "Previous messages excluded for this request. Explicit context and active files remain included."
        summary = f"Previous messages: {len(selected.included_turns)} included from this conversation."
        if selected.omitted_pairs:
            summary += (f" {selected.omitted_pairs} older exchanges omitted to fit limits. "
                "Start a new conversation or provide the needed context explicitly.")
        if selected.explicit_pairs:
            summary += f" {selected.explicit_pairs} exchanges use your explicit selections instead of automatic replay."
        if selected.ineligible_turns:
            summary += " Failed, incomplete, cancelled or unpaired messages are excluded."
        return summary

    @staticmethod
    def budget_summary(prepared):
        assessment = prepared.preview.budget_assessment
        if assessment is None:
            return "Model window unverified; input fit is not established."
        maximum = max((r.estimated_input_units for r in assessment.routes), default=0)
        limiting = next((r for r in assessment.routes
                         if r.capability.identity == assessment.limiting_route_identity), None)
        capacity = ("unverified; input fit is not established" if not assessment.capacity_complete else
            "; ".join(dict.fromkeys(r.capacity_provenance for r in assessment.routes)))
        route = "unknown" if limiting is None else (
            limiting.capability.route.model.requested + " / " + limiting.capability.endpoint)
        evidence = prepared.shared.bounded_evidence if isinstance(prepared.shared, PreparedQuestion) else None
        selection = None if evidence is None else evidence.selection
        evidence_summary = "" if selection is None else (
            f"Mandatory context: {selection.mandatory_count} items, {selection.mandatory_characters:,} characters; "
            f"admitted retrieved evidence: {selection.admitted_groups} groups, {selection.admitted_locators} locators, "
            f"{selection.admitted_characters:,} text characters; omitted retrieved groups: {selection.omitted_groups}. ")
        dialogue_summary = (f"Previous dialogue: {assessment.dialogue_count} messages, "
            f"{assessment.dialogue_characters:,} characters (separate from source/pin slots). "
            if assessment.dialogue_count else "")
        return (f"Input: approximately {maximum:,} budget units; model window {capacity}. "
            f"Effective output: {assessment.effective_output_tokens:,} / selected ceiling {assessment.output_ceiling:,} total tokens. "
            f"Selection: {assessment.selected_count} items, {assessment.selected_characters:,} characters; "
            f"omission records: {len(assessment.omissions)}. " + dialogue_summary + evidence_summary + f"Limiting route: {route}. "
            + ("Auto reduced output within your ceiling. " if assessment.effective_output_tokens < assessment.output_ceiling else "")
            + "Approximation, not a token-fit guarantee.")

    def preview_text(self, prepared):
        p, cfg = prepared.preview, self.service.config
        owner = c.StateOwner.PROJECT if self.project is not None else c.StateOwner.USER
        # All values below are shared inputs; null explicitly means unknown.
        details = dict(preview_hash=p.preview_hash, action=p.action, request=asdict(p.request),
            authorization_state="prepared; no authorization is granted by viewing this preview",
            prompt_family=prepared.shared.family if isinstance(prepared.shared, PreparedQuestion) else "generation stage pending",
            explicit_input_totals=dict(items=len(prepared.source_context),
                characters=sum(len(x.text) for x in prepared.source_context),
                raw_attachment_file_bytes=sum(item.byte_count for item in
                    {item.resolved_path: item for item in prepared.inputs.attachments}.values()),
                utf8_bytes=sum(len(x.text.encode('utf-8')) for x in prepared.source_context)),
            sources_stage=("exact selected fragments in generation payload; no transmission yet"
                if p.action is c.Action.SEND else "held for generation; NOT in this embedding payload"),
            sources=([dict(target=asdict(s.fact.target), content_identity=s.fact.content.identity,
                fragments=[dict(handle=x.handle, content_hash=text_hash(x.text), locator=x.locator)
                           for x in s.context()], omissions=s.omissions) for s in prepared.inputs.source_selections]
                if p.action is c.Action.SEND else []),
            effective_selection_scopes=dict(prepared.selection_scopes),
            destinations=[asdict(r) for r in p.routes], context=asdict(p.context),
            context_hash=p.context_hash, prompt_hashes=p.prompt_hashes,
            persona_hash=c.contract_hash(p.request.persona), configuration_hash=p.config_hash,
            state_epoch=p.authorization_epoch, diagnostics=p.diagnostics,
            remote_egress=any(r.runtime.locality is c.Locality.REMOTE for r in p.routes),
            retention=dict(cache_enabled=json.loads(p.serialized_messages)["cache"],
                plaintext=True, owner=owner, root=str(self.service.state.cache_root(owner)),
                ttl_seconds=cfg.cache_ttl_s, quota_bytes=cfg.cache_quota_bytes,
                plan_hash=p.cache_plan_hash,
                history_policy=self.service.state.history_policy(self.project),
                history_persisted=(self.service.state.history_policy(self.project)["enabled"]
                                   and p.request.profile.persistent_payloads),
                provider_retention="external policy; no product guarantee"),
            context_budget=asdict(selection_budget(p.request.budget_policy, self.service.budget)),
            estimated_input_budget_units=p.token_estimate,
            conversation_selection=(asdict(prepared.shared.conversation_selection)
                if isinstance(prepared.shared, PreparedQuestion) and prepared.shared.conversation_selection else None),
            capability_evidence=[asdict(item) for item in p.effective_capabilities],
            output_format=asdict(p.output_format),
            message_plan_hash=p.message_plan_hash,
            message_transports=[asdict(item) for item in p.message_projections],
            budget_assessment=None if p.budget_assessment is None else asdict(p.budget_assessment),
            rag_selection=(asdict(prepared.shared.bounded_evidence.selection)
                if isinstance(prepared.shared, PreparedQuestion) and prepared.shared.bounded_evidence
                and prepared.shared.bounded_evidence.selection is not None else None),
            output_allowance=(p.request.max_output_tokens if p.budget_assessment is None
                              else p.budget_assessment.effective_output_tokens),
            bounded_evidence=(asdict(prepared.shared.bounded_evidence)
                if isinstance(prepared.shared, PreparedQuestion) and prepared.shared.bounded_evidence else None))
        native_payloads = []
        if isinstance(prepared.shared, PreparedQuestion) and prepared.shared.message_plan is not None:
            from core.llm.messages import body
            for projection, rule in zip(p.message_projections, prepared.shared.message_rules, strict=True):
                if projection.mode == "native_messages" or p.output_format.native:
                    native_payloads.append("\n\nEXACT NATIVE PROVIDER BODY — " + projection.endpoint + "\n"
                        + body(prepared.shared.message_plan, projection, rule).decode("utf-8"))
        return ("Review this exact stage. Null usage/budget values mean unknown.\n"
                "Persona provenance identifies the authoring source of instructions, not a selected or read file. "
                "For example core/llm/assistance.py defines the shipped Scientific assistant persona.\n"
                "Selected Sources and exact fragments appear below; preparation is not transmission.\n"
                "LLM output and retrieval scores are not scientific validation.\n"
                + json.dumps(details, ensure_ascii=False, indent=2)
                + "\n\nEXACT SERIALIZED PAYLOAD\n" + p.serialized_messages + "".join(native_payloads))


def format_assistance_outcome(outcome):
    """Plain text only, including untrusted provider answers and citation locators."""
    if isinstance(outcome, WorkflowOutcome):
        sections = workflow_sections(outcome)
        return "\n\n".join(title + "\n" + text for title, text in sections)
    data = asdict(outcome)
    answer = data.get("result", {}).pop("answer", "")
    return ("ANSWER (unvalidated model text; references are not evidence of file access)\n" + answer
            + "\n\n" + source_evidence_summary(outcome) + "\n\nSTATUS / PROVENANCE\n"
            + json.dumps(data, ensure_ascii=False, indent=2)) + (
        "\nUnknown usage/cost remains null. No scientific or deterministic validation granted.")


def source_evidence_summary(assistance):
    """Only the independently recorded dispatch receipts establish transmission."""
    if not hasattr(assistance, "source_transmissions"):
        return ("Sources S0–S4 transmission receipts do not apply to this evidence stage. "
            "Inspect its exact payload and execution provenance; no file-reading claim is inferred.")
    names = tuple(dict.fromkeys(source for source, _ in assistance.source_transmissions))
    return ("Recorded source transmissions for this operation: " + (", ".join(names) if names else "none")
        + " (Sources S0–S4 receipts only; attachments/workflow targets may still be in the exact payload). Dispatch status: " + assistance.source_dispatch
        + ". Result provenance describes execution routes/cache, not files read. "
        "Model references and citations are unvalidated claims; matching a supplied locator does not prove model reading. "
        "Current local selection/consultation is shown separately in Sources; exact receipts remain below.")


class SourceFreshness(StrEnum):
    CURRENT = "CURRENT"
    STALE_SOURCE_CHANGED = "STALE — SOURCE CHANGED"
    STALE_SOURCE_MISSING = "STALE — SOURCE MISSING"
    STALE_SOURCE_UNREADABLE = "STALE — SOURCE UNREADABLE"
    STALE_DESTINATION_NOW_EXISTS = "STALE — DESTINATION NOW EXISTS"
    STALE_DESTINATION_UNAVAILABLE = "STALE — DESTINATION UNAVAILABLE"


def workflow_source_freshness(outcome: WorkflowOutcome) -> SourceFreshness:
    """Observe one retained snapshot, without changing its historical evidence.

    Match the preparation's exact UTF-8 text identity. Read at most
    snapshot length + 1 characters; CREATE only inspects destination existence.
    This is presentation freshness, never execution authorization or validation.
    """
    path = Path(outcome.target.handle)
    if outcome.intent is c.Intent.CREATE:
        try:
            path.lstat()  # Includes dangling links; never read an appeared destination.
        except FileNotFoundError:
            try:
                return (SourceFreshness.CURRENT if path.parent.is_dir() else
                        SourceFreshness.STALE_DESTINATION_UNAVAILABLE)
            except OSError:
                return SourceFreshness.STALE_DESTINATION_UNAVAILABLE
        except OSError:
            return SourceFreshness.STALE_DESTINATION_UNAVAILABLE
        return SourceFreshness.STALE_DESTINATION_NOW_EXISTS
    try:
        if not stat.S_ISREG(path.stat().st_mode) or outcome.original_source is None:
            return SourceFreshness.STALE_SOURCE_UNREADABLE
        with path.open(encoding="utf-8", newline="") as stream:
            current = stream.read(len(outcome.original_source) + 1)
    except FileNotFoundError:
        return SourceFreshness.STALE_SOURCE_MISSING
    except (OSError, UnicodeError, ValueError):
        return SourceFreshness.STALE_SOURCE_UNREADABLE
    return (SourceFreshness.CURRENT if text_hash(current) == outcome.source_hash else
            SourceFreshness.STALE_SOURCE_CHANGED)


def workflow_freshness_text(outcome: WorkflowOutcome, freshness: SourceFreshness) -> str:
    snapshot = outcome.source_hash or "absent destination (CREATE)"
    lines = ["SOURCE COMPARISON: " + freshness.value,
             "Original snapshot: " + snapshot]
    if freshness is SourceFreshness.CURRENT:
        lines.append("Matches the recorded source/destination at the last check.")
    else:
        lines.append("Original diff and source-relative findings are historical, not a current comparison. "
                     "Prepare a new workflow, review its preview and authorize it separately.")
    lines.append("Candidate content and its hash-bound validation remain unchanged; "
                 "scientific findings remain unvalidated.")
    return "\n".join(lines)


def _source_transmission_audit(assistance):
    """Project existing evidence without source bodies or extra route metadata.

    Fragment identities/hashes and saved extents link to the exact Preview.
    Formatting neither creates transmission evidence nor persists another copy.
    """
    return [dict(source=source, content_identity=e.content_identity, dispatch_id=e.dispatch_id,
        payload_hash=e.payload_hash, preview_hash=e.preview_hash, authorization_hash=e.authorization_hash,
        route_hash=c.contract_hash(e.route), outcome=e.outcome,
        fragments=[dict(identity=f.identity, content_hash=f.content_hash, start=f.start, end=f.end,
            cell_index=f.cell_index, cell_id=f.cell_id, cell_kind=f.cell_kind, language=f.language)
                   for f in e.fragments]) for source, e in assistance.source_transmissions]


def workflow_sections(outcome):
    """Plain text sections; no provider HTML, links, notebook output rendering or actions."""
    result = outcome.result
    sections = [("Unvalidated model interpretation", result.answer)]
    sections.append(("Independent source transmission evidence", source_evidence_summary(outcome.assistance)))
    for title, kinds in (("Technical findings (unvalidated)", {c.FindingKind.TECHNICAL}),
                         ("Scientific / assumption findings (unvalidated)", {c.FindingKind.SCIENTIFIC, c.FindingKind.ASSUMPTION}),
                         ("Scientific questions", {c.FindingKind.QUESTION})):
        sections.append((title, "\n".join(x.text for x in result.findings if x.kind in kinds) or "None reported."))
    sections.append(("Unsupported claims", "\n".join(outcome.unsupported_claims)
        or "None identified by provider; all scientific interpretation remains unvalidated."))
    if result.candidate is not None:
        sections.extend((("Candidate — NOT APPLIED", result.candidate.text),
                         ("Diff — original to candidate", outcome.diff or "No source changes.")))
    sections.append(("Deterministic validation", "\n".join(
        f"{v.kind.value}: {v.status.value} · {v.api}\nHash: {v.candidate_hash}\n" + "; ".join(v.diagnostics)
        for v in outcome.validation) or "Not run: report has no candidate."))
    sections.append(("Provenance / diagnostics", json.dumps(dict(
        request_id=result.request_id, intent=outcome.intent, target=asdict(outcome.target),
        source_hash=outcome.source_hash, candidate_hash=outcome.candidate_hash,
        preview_hash=result.preview_hash, status=result.status, citations=[asdict(x) for x in result.citations],
        provenance=asdict(result.provenance), usage=asdict(result.usage),
        source_dispatch=outcome.assistance.source_dispatch,
        source_transmissions=_source_transmission_audit(outcome.assistance),
        incomplete=None if outcome.assistance.incomplete is None else asdict(outcome.assistance.incomplete),
        usage_semantics="Reported output_tokens includes reasoning_tokens; do not add them. Null usage is unknown.",
        cached=outcome.assistance.cached, diagnostics=(*outcome.assistance.diagnostics, *outcome.diagnostics)),
        ensure_ascii=False, indent=2)))
    return tuple(sections)
