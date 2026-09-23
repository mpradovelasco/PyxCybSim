"""Non-Qt services for safe experiment notebook scaffold generation.

Generation runs through `core.scenarios.experiment_specs.scaffolds.notebook`, the
shipped single implementation also used by
`scripts/experimentspec_py_to_notebook.py`, so it works in the repository,
portable, and installed routes alike. The runner is never imported or run. The
`stdout`/`stderr` fields carry the text the equivalent CLI command would print.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.config.paths import is_inside_installation
from core.scenarios.experiment_specs.scaffolds.notebook import (
    ExperimentSpecNotebookError,
    generate_notebook_document,
    notebook_output_path,
    validate_runner_path,
    write_notebook_from_runner,
)

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic, diagnostic_from_exception
from ..viewmodels.experiment_generation import (
    ExperimentGenerationActionStatus,
    ExperimentGenerationFailureKind,
    ExperimentGenerationPlan,
    ExperimentGenerationResult,
    ExperimentNotebookGenerationRequest,
    GeneratedExperimentArtifactStatus,
)
from .experiment_generation_service import (
    blocked_by_installation,
    classify_generated_experiment_artifact_status,
    summarize_experiment_generation_result,
)

NOTEBOOK_TOOL = "core.scenarios.experiment_specs.scaffolds.notebook.write_notebook_from_runner"
NOTEBOOK_CLI_EQUIVALENT = "scripts/experimentspec_py_to_notebook.py"


def plan_experiment_notebook_generation(
    request: ExperimentNotebookGenerationRequest,
) -> ExperimentGenerationResult:
    """Plan notebook generation from a runner without writing a notebook."""

    runner_path = Path(request.runner_path)
    preflight = _preflight_runner_path(runner_path)
    if preflight is not None:
        return preflight

    dry_run = _run_notebook_generator(request, dry_run=True)
    if dry_run.diagnostics:
        return dry_run

    notebook_path = None if dry_run.plan is None else dry_run.plan.generated_path
    if notebook_path is None:  # pragma: no cover - a successful dry run resolves the output
        return dry_run
    output_status = classify_generated_experiment_artifact_status(runner_path, notebook_path)
    overwrite_required = notebook_path.exists() and not request.overwrite
    plan_status = (
        GeneratedExperimentArtifactStatus.OVERWRITE_REQUIRED
        if overwrite_required
        else output_status
    )
    message = (
        "Generated notebook exists; explicit overwrite is required to write."
        if overwrite_required
        else "Experiment notebook generation planned; no file was written."
    )
    plan = ExperimentGenerationPlan(
        source_path=runner_path,
        generated_path=notebook_path,
        artifact_kind="notebook",
        generation_mode=request.mode.value,
        output_status=plan_status,
        overwrite_required=overwrite_required,
        message=message,
        provenance=_provenance(runner_path, notebook_path, dry_run=True),
    )
    return ExperimentGenerationResult(
        requested_path=runner_path,
        status=ExperimentGenerationActionStatus.PLANNED,
        plan=plan,
        message=message,
        stdout=dry_run.stdout,
        stderr=dry_run.stderr,
    )


def generate_experiment_notebook(
    request: ExperimentNotebookGenerationRequest,
) -> ExperimentGenerationResult:
    """Write a notebook scaffold only through an explicit service request."""

    planned = plan_experiment_notebook_generation(request)
    if not planned.ok or planned.plan is None:
        return planned
    plan = planned.plan
    if plan.generated_path is None:
        return planned
    if plan.generated_path.exists() and not request.overwrite:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Generated notebook exists; pass overwrite=True to replace it.",
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        blocked_plan = ExperimentGenerationPlan(
            source_path=plan.source_path,
            generated_path=plan.generated_path,
            artifact_kind=plan.artifact_kind,
            generation_mode=plan.generation_mode,
            output_status=GeneratedExperimentArtifactStatus.OVERWRITE_REQUIRED,
            overwrite_required=True,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
            provenance=plan.provenance,
        )
        return ExperimentGenerationResult(
            requested_path=Path(request.runner_path),
            status=ExperimentGenerationActionStatus.BLOCKED,
            plan=blocked_plan,
            failure_kind=ExperimentGenerationFailureKind.PROTECTED_OUTPUT,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            stdout=planned.stdout,
            stderr=planned.stderr,
        )

    written = _run_notebook_generator(request, dry_run=False)
    if written.diagnostics:
        return written

    written_path = (
        written.plan.generated_path
        if written.plan is not None and written.plan.generated_path is not None
        else plan.generated_path
    )
    written_plan = ExperimentGenerationPlan(
        source_path=plan.source_path,
        generated_path=written_path,
        artifact_kind="notebook",
        generation_mode=request.mode.value,
        output_status=classify_generated_experiment_artifact_status(
            plan.source_path,
            written_path,
        ),
        message="Generated experiment notebook written.",
        provenance=_provenance(plan.source_path, written_path, dry_run=False),
    )
    return ExperimentGenerationResult(
        requested_path=Path(request.runner_path),
        status=ExperimentGenerationActionStatus.WRITTEN,
        plan=written_plan,
        message="Generated experiment notebook written.",
        stdout=written.stdout,
        stderr=written.stderr,
    )


def _preflight_runner_path(path: Path) -> ExperimentGenerationResult | None:
    if path.suffix.lower() != ".py":
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Expected a .py runner, got {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return ExperimentGenerationResult(
            requested_path=path,
            status=ExperimentGenerationActionStatus.FAILED,
            failure_kind=ExperimentGenerationFailureKind.WRONG_SUFFIX,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    if not path.exists():
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Experiment runner does not exist: {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return ExperimentGenerationResult(
            requested_path=path,
            status=ExperimentGenerationActionStatus.FAILED,
            failure_kind=ExperimentGenerationFailureKind.MISSING_SOURCE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    return None


def _run_notebook_generator(
    request: ExperimentNotebookGenerationRequest,
    *,
    dry_run: bool,
) -> ExperimentGenerationResult:
    """Run the core notebook generator; errors come back as diagnostics."""

    runner_path = Path(request.runner_path)
    output_path = None if request.output_path is None else Path(request.output_path)
    # Same condition the core generator refuses: the default output sits beside
    # the runner, so a runner inside an installation has no safe default.
    if output_path is None and is_inside_installation(runner_path.parent):
        return blocked_by_installation(runner_path)
    try:
        runner = validate_runner_path(runner_path)
        if dry_run:
            notebook_path = notebook_output_path(runner, output_path=output_path)
            document = generate_notebook_document(
                runner,
                output_path=notebook_path,
                mode=request.mode.value,
            )
            stdout = _dry_run_outline(notebook_path, document, mode=request.mode.value)
        else:
            notebook_path = write_notebook_from_runner(
                runner,
                output_path=output_path,
                overwrite=request.overwrite,
                mode=request.mode.value,
            )
            stdout = f"Generated tutorial notebook: {notebook_path}\n"
    except ExperimentSpecNotebookError as exc:
        stderr = f"error: {exc}\n"
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=_first_error_message(stderr),
            stage=DiagnosticStage.CODEGEN if dry_run else DiagnosticStage.WRITE,
            source_name=str(runner_path),
        )
        return ExperimentGenerationResult(
            requested_path=runner_path,
            status=ExperimentGenerationActionStatus.FAILED,
            failure_kind=(
                ExperimentGenerationFailureKind.CODEGEN
                if dry_run
                else ExperimentGenerationFailureKind.WRITE
            ),
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            stderr=stderr,
        )
    except Exception as exc:  # pragma: no cover - defensive boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.INTERNAL,
            source_name=str(runner_path),
        )
        return ExperimentGenerationResult(
            requested_path=runner_path,
            status=ExperimentGenerationActionStatus.FAILED,
            failure_kind=ExperimentGenerationFailureKind.INTERNAL,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    return ExperimentGenerationResult(
        requested_path=runner_path,
        status=(
            ExperimentGenerationActionStatus.PLANNED
            if dry_run
            else ExperimentGenerationActionStatus.WRITTEN
        ),
        plan=ExperimentGenerationPlan(
            source_path=runner_path,
            generated_path=notebook_path,
            artifact_kind="notebook",
            output_status=GeneratedExperimentArtifactStatus.UNKNOWN,
        ),
        message="notebook generator completed",
        stdout=stdout,
    )


def _dry_run_outline(notebook_path: Path, document: dict[str, Any], *, mode: str) -> str:
    """Return the outline `scripts/experimentspec_py_to_notebook.py --dry-run` prints."""

    lines = [
        f"Would generate tutorial notebook: {notebook_path}",
        f"Notebook mode: {mode}",
        "Notebook outline:",
    ]
    for index, cell in enumerate(document["cells"], start=1):
        first_line = str(cell["source"]).splitlines()[0]
        lines.append(f"{index}. {cell['cell_type']}: {first_line}")
    return "\n".join(lines) + "\n"


def _first_error_message(stderr: str) -> str:
    for line in stderr.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("error:"):
            return stripped
    for line in stderr.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _provenance(
    runner_path: Path,
    notebook_path: Path,
    *,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    return (
        ("source_path", str(runner_path)),
        ("generated_path", str(notebook_path)),
        ("artifact_kind", "notebook"),
        ("tool", NOTEBOOK_TOOL),
        ("cli_equivalent", NOTEBOOK_CLI_EQUIVALENT),
        ("dry_run", str(dry_run).lower()),
    )


__all__ = [
    "generate_experiment_notebook",
    "plan_experiment_notebook_generation",
    "summarize_experiment_generation_result",
]
