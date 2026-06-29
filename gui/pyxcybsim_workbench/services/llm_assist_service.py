"""Deterministic LLM prompt assembly for PyxCybSim Workbench assistance."""

from __future__ import annotations

from pathlib import Path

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
)
from .source_status import SourceStatus, classify_source_status


PROMPT_LAYER_PATHS = {
    "project_contract": Path(".github/copilot-instructions.md"),
    "create_model_linear": Path(".github/prompts/create-model-linear-spec.prompt.md"),
    "create_model_hybrid": Path(".github/prompts/create-model-nonlinear-hybrid-spec.prompt.md"),
    "create_experiment": Path(".github/prompts/create-experiment-spec.prompt.md"),
    "create_experiment_baseline": Path(
        ".github/prompts/create-experiment-spec-baseline-from-module.prompt.md"
    ),
    "flow_study": Path(".github/prompts/flow-study.prompt.md"),
    "flow_sim_lti": Path(".github/prompts/flow-sim-lti.prompt.md"),
    "flow_sim_modelica": Path(".github/prompts/flow-sim-modelica.prompt.md"),
    "flow_sweeps": Path(".github/prompts/flow-sweeps.prompt.md"),
    "flow_datasets": Path(".github/prompts/flow-datasets.prompt.md"),
    "module_create_python": Path(".github/prompts/module-create-python.prompt.md"),
    "module_extend_python": Path(".github/prompts/module-extend-python.prompt.md"),
    "module_review_python": Path(".github/prompts/module-review-python.prompt.md"),
    "overlay_results": Path(".github/prompts/overlay-results.prompt.md"),
}

SYSTEM_PROMPT = """You are the PyxCybSim Workbench LLM assistance planner.

Operate in review-first mode. Preserve PyxCybSim scientific contracts, source ownership,
generated-artifact provenance, solver semantics, dataset/export semantics, and external-runtime
boundaries. Do not execute generated code, run simulations, call external runtimes, mutate files,
or call an LLM provider unless a later explicit workflow enables provider execution."""

LLM_PREFLIGHT_COMMAND = (
    "conda",
    "run",
    "--no-capture-output",
    "-n",
    "om_env",
    "python",
    "tools/agent/preflight_runtime.py",
    "llm",
)


def build_llm_preflight_request() -> LlmPreflightRequest:
    """Return the canonical LLM preflight command without running it."""

    return LlmPreflightRequest(command=LLM_PREFLIGHT_COMMAND)


def select_llm_prompt_paths_for_artifact(
    target_path: str | Path | None,
    *,
    mode: LlmAssistMode = LlmAssistMode.REVIEW,
) -> tuple[tuple[str, Path], ...]:
    """Select project prompt layers for a target artifact and assistance mode."""

    mode = LlmAssistMode(str(mode))
    labels: list[str] = ["project_contract"]
    path = None if target_path is None else Path(target_path)
    suffix = "" if path is None else path.suffix.lower()
    name = "" if path is None else path.name.lower()

    if suffix == ".modelspec":
        labels.extend(["create_model_linear", "create_model_hybrid", "flow_sim_lti"])
    elif suffix == ".experimentspec":
        labels.extend(["create_experiment", "create_experiment_baseline", "flow_study"])
    elif name.endswith(".simulationbuilder.json"):
        labels.extend(["flow_study", "flow_sweeps", "flow_datasets"])
    elif suffix == ".py":
        if mode is LlmAssistMode.CREATE:
            labels.append("module_create_python")
        elif mode is LlmAssistMode.MODIFY:
            labels.append("module_extend_python")
        else:
            labels.append("module_review_python")
    elif suffix in {".csv", ".tsv", ".parquet"}:
        labels.extend(["flow_datasets", "overlay_results"])
    elif suffix in {".json", ".ipynb"}:
        labels.extend(["flow_study", "flow_datasets"])
    else:
        labels.append("module_review_python")

    if mode is LlmAssistMode.ANALYZE and "overlay_results" not in labels:
        labels.append("overlay_results")
    if mode is LlmAssistMode.EXPLAIN and "module_review_python" not in labels:
        labels.append("module_review_python")

    seen: set[str] = set()
    selected: list[tuple[str, Path]] = []
    for label in labels:
        if label in seen:
            continue
        seen.add(label)
        selected.append((label, PROMPT_LAYER_PATHS[label]))
    return tuple(selected)


def build_llm_prompt_bundle(request: LlmAssistRequest) -> LlmPromptBundle:
    """Assemble a deterministic prompt bundle without calling an LLM provider."""

    project_root = _project_root(request.project_root)
    source_status = None
    context_snippets: list[LlmContextSnippet] = []
    diagnostics: list[str] = []

    if request.target_path is not None and request.target_path.exists():
        info = classify_source_status(request.target_path, project_root=project_root)
        source_status = info.status.value
        text, truncated, read_error = _read_bounded_text(
            request.target_path,
            max_chars=request.max_source_chars,
        )
        if read_error is None:
            context_snippets.append(
                LlmContextSnippet(
                    label="selected_artifact",
                    path=request.target_path,
                    role="source",
                    source_status=source_status,
                    text=text,
                    truncated=truncated,
                )
            )
        else:
            diagnostics.append(f"selected artifact read failed: {read_error}")
    elif request.target_path is not None:
        source_status = SourceStatus.UNKNOWN.value
        diagnostics.append(f"selected artifact does not exist: {request.target_path}")

    prompt_layers = _build_prompt_layers(
        project_root,
        select_llm_prompt_paths_for_artifact(request.target_path, mode=request.mode),
        max_chars=request.max_prompt_chars,
        diagnostics=diagnostics,
    )
    user_prompt = _build_user_prompt(
        request,
        source_status=source_status,
        prompt_layers=prompt_layers,
        context_snippets=tuple(context_snippets),
        diagnostics=tuple(diagnostics),
    )
    preflight = build_llm_preflight_request()
    provenance = (
        ("mode", request.mode.value),
        ("target_path", "" if request.target_path is None else str(request.target_path)),
        ("provider_execution", "false"),
        ("provider_status", LlmProviderPlanStatus.DISABLED.value),
        ("prompt_layer_count", str(len(prompt_layers))),
        ("context_snippet_count", str(len(context_snippets))),
    )
    return LlmPromptBundle(
        mode=request.mode,
        target_path=request.target_path,
        source_status=source_status,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        prompt_layers=prompt_layers,
        context_snippets=tuple(context_snippets),
        provider_status=LlmProviderPlanStatus.DISABLED,
        preflight_command=preflight.command,
        provenance=provenance,
        diagnostics=tuple(diagnostics),
    )


def plan_llm_draft(request: LlmAssistRequest) -> LlmDraftResult:
    """Plan a reviewable draft envelope without provider execution or file mutation."""

    if (
        request.target_path is not None
        and not request.target_path.exists()
        and request.mode is not LlmAssistMode.CREATE
    ):
        message = f"Selected artifact does not exist: {request.target_path}"
        return LlmDraftResult(
            status=LlmDraftStatus.FAILED,
            failure_kind=LlmDraftFailureKind.MISSING_SOURCE,
            message=message,
            diagnostics=(message,),
            metadata={"provider_execution": False},
        )

    bundle = build_llm_prompt_bundle(request)
    draft_text = _build_draft_text(bundle, request)
    plan = LlmDraftPlan(
        prompt_bundle=bundle,
        draft_text=draft_text,
        status=LlmDraftStatus.PLANNED,
        diagnostics=bundle.diagnostics,
    )
    return LlmDraftResult(
        status=LlmDraftStatus.PLANNED,
        failure_kind=LlmDraftFailureKind.NONE,
        plan=plan,
        diagnostics=bundle.diagnostics,
        message="Prompt bundle planned; provider execution is disabled.",
        metadata={
            "provider_execution": False,
            "provider_status": bundle.provider_status.value,
        },
    )


def summarize_llm_prompt_bundle(bundle: LlmPromptBundle) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels and tests."""

    return (
        ("mode", bundle.mode.value),
        ("target_path", "" if bundle.target_path is None else str(bundle.target_path)),
        ("source_status", "" if bundle.source_status is None else bundle.source_status),
        ("provider_status", bundle.provider_status.value),
        ("prompt_layers", ",".join(layer.label for layer in bundle.prompt_layers)),
        ("context_snippets", str(len(bundle.context_snippets))),
        ("preflight_command", " ".join(bundle.preflight_command)),
    )


def _project_root(project_root: Path | None) -> Path:
    return Path.cwd() if project_root is None else Path(project_root)


def _build_prompt_layers(
    project_root: Path,
    selected: tuple[tuple[str, Path], ...],
    *,
    max_chars: int,
    diagnostics: list[str],
) -> tuple[LlmPromptLayer, ...]:
    layers: list[LlmPromptLayer] = []
    for label, relative_path in selected:
        path = project_root / relative_path
        snippet, truncated, read_error = _read_bounded_text(path, max_chars=max_chars)
        included = read_error is None
        if read_error is not None:
            diagnostics.append(f"prompt layer not available: {relative_path}")
        layers.append(
            LlmPromptLayer(
                path=relative_path,
                role="project_prompt",
                label=label,
                snippet=snippet if included else "",
                included=included,
                truncated=truncated,
            )
        )
    return tuple(layers)


def _read_bounded_text(path: Path, *, max_chars: int) -> tuple[str, bool, str | None]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return "", False, str(exc)
    truncated = len(text) > max_chars
    if truncated:
        text = text[:max_chars] + "\n[snippet truncated]\n"
    return text, truncated, None


def _build_user_prompt(
    request: LlmAssistRequest,
    *,
    source_status: str | None,
    prompt_layers: tuple[LlmPromptLayer, ...],
    context_snippets: tuple[LlmContextSnippet, ...],
    diagnostics: tuple[str, ...],
) -> str:
    instruction = request.instruction.strip() or "Prepare a reviewable PyxCybSim-specific draft."
    lines = [
        f"Mode: {request.mode.value}",
        f"Target path: {_display_path(request.target_path)}",
        f"Source status: {source_status or 'not-selected'}",
        "Provider execution: disabled",
        "Preflight command is planned only and must not be executed by this prompt assembly.",
        "",
        "User instruction:",
        instruction,
        "",
        "Selected PyxCybSim prompt layers:",
    ]
    lines.extend(
        f"- {layer.label}: {_display_path(layer.path)}"
        for layer in prompt_layers
        if layer.included
    )
    missing = [layer for layer in prompt_layers if not layer.included]
    if missing:
        lines.append("")
        lines.append("Unavailable prompt layers:")
        lines.extend(f"- {layer.label}: {_display_path(layer.path)}" for layer in missing)

    if context_snippets:
        lines.append("")
        lines.append("Bounded context snippets:")
        for snippet in context_snippets:
            lines.append(
                f"--- {snippet.label} [{snippet.source_status or 'unknown'}] "
                f"{_display_path(snippet.path)} ---"
            )
            lines.append(snippet.text)
            if snippet.truncated:
                lines.append("[source snippet truncated]")

    if source_status in {SourceStatus.GENERATED.value, SourceStatus.STALE_GENERATED.value}:
        lines.append("")
        lines.append(
            "Source ownership warning: selected artifact is generated; propose changes to the "
            "authoritative declaration or builder source."
        )

    if diagnostics:
        lines.append("")
        lines.append("Diagnostics:")
        lines.extend(f"- {item}" for item in diagnostics)

    return "\n".join(lines).rstrip()


def _build_draft_text(bundle: LlmPromptBundle, request: LlmAssistRequest) -> str:
    summary = summarize_llm_prompt_bundle(bundle)
    lines = [
        "# PyxCybSim LLM assistance draft plan",
        "# Provider execution: disabled",
        f"# Mode: {request.mode.value}",
        f"# Target: {_display_path(request.target_path)}",
        "",
        "This deterministic draft contains the prompt bundle to review before any provider call.",
        "",
        "Summary:",
    ]
    lines.extend(f"- {key}: {value}" for key, value in summary)
    lines.append("")
    lines.append("User prompt preview:")
    lines.append(bundle.user_prompt)
    return "\n".join(lines)


def _display_path(path: Path | None) -> str:
    if path is None:
        return ""
    return path.as_posix()
