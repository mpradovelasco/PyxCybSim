"""Workbench compatibility facade for shared prompt preparation; no GUI send."""
from __future__ import annotations

from pathlib import Path

from core.llm import contracts as c
from core.llm.assistance import DEFAULT_PERSONA
from core.llm.prompts import (ContextBudget, PRODUCT_POLICY, PromptCatalog, PromptError,
                              SuppliedContext, compose, validate_prompt_compatibility)
from ..viewmodels.llm_assist import (
    LlmAssistMode, LlmAssistRequest, LlmContextSnippet, LlmDraftFailureKind,
    LlmDraftPlan, LlmDraftResult, LlmDraftStatus, LlmPreflightRequest,
    LlmPromptBundle, LlmPromptLayer, LlmProviderPlanStatus,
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
