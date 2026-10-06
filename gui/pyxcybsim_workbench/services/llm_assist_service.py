"""Offline planning and a thin Workbench consumer of shared LLM assistance."""
from __future__ import annotations

import json
import stat
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from core.llm import contracts as c
from core.llm.assistance import (
    DEFAULT_PERSONA,
    AssistanceError,
    AssistanceService,
    PreparedQuestion,
)
from core.llm.context import ModelBudget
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
from core.llm.rag import PreparedEmbedding, SourceSelection, collect, retrieve
from core.llm.state import StateLocations, StateStore
from core.llm.workflows import PreparedWorkflow, WorkflowOutcome, WorkflowService, check_workflow

from ..viewmodels.llm_assist import (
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
)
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
class WorkbenchPreparation:
    """UI inputs paired with the shared immutable preparation, not new consent."""

    inputs: LlmQuestionInput
    shared: PreparedQuestion | PreparedEmbedding
    source_context: tuple[SuppliedContext, ...]
    target: c.ArtifactTarget | None
    selection_scopes: tuple[tuple[str, str], ...]
    workflow: PreparedWorkflow | None = None

    @property
    def preview(self):
        return self.shared.preview


def create_assistance_service(project_root=None):
    """Explicit scope only; reads never create user/project state."""
    return AssistanceService(state=StateStore(StateLocations.resolve(project_root=project_root)))


class WorkbenchAssistance:
    """Map selected files and UI stages to accepted L0–L3 services."""

    def __init__(self, service: AssistanceService):
        self.service = service

    @property
    def project(self):
        location = self.service.state.locations.project
        return None if location is None else location.parent.parent

    def _source(self, inputs):
        context, target = [], None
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
                with path.open(encoding="utf-8") as stream:
                    text = stream.read(self.service.budget.max_item_chars + 1)
                if "\x00" in text:
                    raise ValueError("binary")
                status = classify_source_status(path, project_root=self.project)
            except (OSError, UnicodeError, ValueError):
                raise AssistanceError("selected_artifact_unavailable_or_unreadable") from None
            if len(text) > self.service.budget.max_item_chars:
                raise AssistanceError("selected_artifact_exceeds_context_budget")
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

    def _request(self, inputs, request_id):
        target, context = self._source(inputs)
        if not inputs.rag_requested and inputs.evidence_paths:
            raise AssistanceError("evidence_requires_explicit_rag")
        request = self.service.request(inputs.question, request_id=request_id,
            profile_id=inputs.profile_id, persona_id=inputs.persona_id, mode=inputs.mode, intent=inputs.intent,
            custom_system=inputs.custom_system, target=target,
            context_handles=tuple(x.handle for x in context),
            max_output_tokens=inputs.max_output_tokens, rag_requested=inputs.rag_requested)
        return request, target, context

    def _prepare_generation(self, request, context, inputs, *, evidence=None):
        budget = inputs.model_budget
        if inputs.rag_requested and budget is None:
            windows = dict(inputs.model_windows)
            models = tuple(dict.fromkeys(r.model for r in (
                request.profile.generation, *request.profile.fallback_routes)
                if r is not None and r.operation is c.Operation.GENERATION))
            if not models or any(m.requested not in windows for m in models):
                raise AssistanceError("explicit_generation_model_windows_required")
            budgets = tuple(ModelBudget(m, windows[m.requested]) for m in models)
            budget = ModelBudget(budgets[0].model, budgets[0].context_window,
                                 fallback_budgets=budgets[1:])
        if inputs.intent is c.Intent.QUESTION:
            return self.service.prepare(request, family=inputs.family, context=context,
                evidence=evidence, model_budget=budget), None
        source = next((item.text for item in context if item.handle == "selected_artifact"), None)
        explicit = tuple(item for item in context if item.handle != "selected_artifact")
        workflow = WorkflowService(self.service).prepare(request, source=source, context=explicit,
            family=inputs.family, evidence=evidence, model_budget=budget)
        return workflow.shared, workflow

    def prepare(self, inputs: LlmQuestionInput, *, previous=None, outcome=None):
        """No provider calls. Invoke off-thread for selected evidence extraction."""
        request_id = uuid4().hex if previous is None else previous.preview.request.request_id
        request, target, context = self._request(inputs, request_id)
        workflow = None
        if inputs.intent is not c.Intent.QUESTION:
            if target is not None and target.ownership is c.ArtifactOwnership.GENERATED:
                raise AssistanceError("generated_artifact_redirect_to_source: "
                    + (target.source_handle or "authoritative declaration required"))
            check_workflow(request, next((x.text for x in context if x.handle == "selected_artifact"), None),
                           family=inputs.family)
        if previous is not None:
            if inputs != previous.inputs:
                raise AssistanceError("request_changed_prepare_again")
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
        return WorkbenchPreparation(inputs, shared, context, target,
            (("profile", profile_scope.value), ("persona", persona_scope.value)), workflow)

    def ensure_source_current(self, prepared):
        """Read only the reviewed source snapshot; no prompt/provider/cache work."""
        target, context = self._source(prepared.inputs)
        if target != prepared.target or context != prepared.source_context:
            raise AssistanceError("selected_source_changed_prepare_again")

    def ensure_current(self, prepared):
        """Re-read selected disk input and selections before shared authorization/use."""
        self.ensure_source_current(prepared)
        request, _, context = self._request(prepared.inputs, prepared.preview.request.request_id)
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

    def execute(self, prepared, authorization, *, cancellation):
        self.ensure_current(prepared)
        if prepared.preview.action is c.Action.SEND:
            executor = self.service if prepared.workflow is None else WorkflowService(self.service)
            outcome = executor.execute(prepared.shared if prepared.workflow is None else prepared.workflow,
                authorization, cancellation=cancellation,
                consistency_check=(None if prepared.inputs.target_path is None else
                                   lambda: self.ensure_source_current(prepared)))
            if outcome.result.status is not c.CompletionStatus.COMPLETED:
                # Preserve L1's sanitized terminal failure instead of masking it
                # with a post-execution source/preparation diagnostic.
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
            *[f"Route: {r.provider.adapter} / {r.model.requested} / {r.runtime.locality.value} / {r.runtime.endpoint}"
              for r in p.routes],
            "Remote egress: " + ("YES — confirmation required" if any(
                r.runtime.locality is c.Locality.REMOTE for r in p.routes) else "no"),
            "Context: " + (", ".join(x.locator for x in p.context.items) or "none"),
            "RAG: " + ("explicit staged evidence" if request.rag_requested else "disabled"),
            "Cache: " + ("opt-in plaintext with shared TTL/quota" if json.loads(p.serialized_messages)["cache"] else "disabled"),
            "Session: memory only; prior turns are not sent. Provider retention is external policy.",
            "Omissions: " + ("; ".join(p.context.omissions) or "none reported"),
            "Diagnostics: " + ("; ".join(p.diagnostics) or "none"),
            "Candidate is not applied. Static checks do not establish scientific validity.",
            "Preview identity: " + p.preview_hash]
        if request.target and request.target.source_handle:
            lines.append("Authoritative source: " + request.target.source_handle)
        return "\n".join(lines)

    def preview_text(self, prepared):
        p, cfg = prepared.preview, self.service.config
        owner = c.StateOwner.PROJECT if self.project is not None else c.StateOwner.USER
        # All values below are shared inputs; null explicitly means unknown.
        details = dict(preview_hash=p.preview_hash, action=p.action, request=asdict(p.request),
            effective_selection_scopes=dict(prepared.selection_scopes),
            destinations=[asdict(r) for r in p.routes], context=asdict(p.context),
            context_hash=p.context_hash, prompt_hashes=p.prompt_hashes,
            persona_hash=c.contract_hash(p.request.persona), configuration_hash=p.config_hash,
            state_epoch=p.authorization_epoch, diagnostics=p.diagnostics,
            remote_egress=any(r.runtime.locality is c.Locality.REMOTE for r in p.routes),
            retention=dict(cache_enabled=json.loads(p.serialized_messages)["cache"],
                plaintext=True, owner=owner, root=str(self.service.state.cache_root(owner)),
                ttl_seconds=cfg.cache_ttl_s, quota_bytes=cfg.cache_quota_bytes,
                plan_hash=p.cache_plan_hash, history_persisted=False,
                provider_retention="external policy; no product guarantee"),
            context_budget=asdict(self.service.budget), estimated_input_tokens=p.token_estimate,
            output_allowance=p.request.max_output_tokens,
            bounded_evidence=(asdict(prepared.shared.bounded_evidence)
                if isinstance(prepared.shared, PreparedQuestion) and prepared.shared.bounded_evidence else None))
        return ("Review this exact stage. Null usage/budget values mean unknown.\n"
                "LLM output and retrieval scores are not scientific validation.\n"
                + json.dumps(details, ensure_ascii=False, indent=2)
                + "\n\nEXACT SERIALIZED PAYLOAD\n" + p.serialized_messages)


def format_assistance_outcome(outcome):
    """Plain text only, including untrusted provider answers and citation locators."""
    if isinstance(outcome, WorkflowOutcome):
        sections = workflow_sections(outcome)
        return "\n\n".join(title + "\n" + text for title, text in sections)
    data = asdict(outcome)
    answer = data.get("result", {}).pop("answer", "")
    return ("ANSWER (reviewable text)\n" + answer + "\n\nSTATUS / PROVENANCE\n"
            + json.dumps(data, ensure_ascii=False, indent=2)) + (
        "\nUnknown usage/cost remains null. No scientific or deterministic validation granted.")


class SourceFreshness(StrEnum):
    CURRENT = "CURRENT"
    STALE_SOURCE_CHANGED = "STALE — SOURCE CHANGED"
    STALE_SOURCE_MISSING = "STALE — SOURCE MISSING"
    STALE_SOURCE_UNREADABLE = "STALE — SOURCE UNREADABLE"
    STALE_DESTINATION_NOW_EXISTS = "STALE — DESTINATION NOW EXISTS"
    STALE_DESTINATION_UNAVAILABLE = "STALE — DESTINATION UNAVAILABLE"


def workflow_source_freshness(outcome: WorkflowOutcome) -> SourceFreshness:
    """Observe one retained snapshot, without changing its historical evidence.

    Match the preparation's UTF-8/universal-newline text identity. Read at most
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
        with path.open(encoding="utf-8") as stream:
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


def workflow_sections(outcome):
    """Plain text sections; no provider HTML, links, notebook output rendering or actions."""
    result = outcome.result
    sections = [("Unvalidated model interpretation", result.answer)]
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
        cached=outcome.assistance.cached, diagnostics=(*outcome.assistance.diagnostics, *outcome.diagnostics)),
        ensure_ascii=False, indent=2)))
    return tuple(sections)
