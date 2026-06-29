"""Non-Qt services for safe experiment notebook scaffold generation."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

from scripts import experimentspec_py_to_notebook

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
    classify_generated_experiment_artifact_status,
    summarize_experiment_generation_result,
)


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

    notebook_path = _extract_notebook_path(dry_run.stdout) or _planned_notebook_path(request)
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
        provenance=(
            ("source_path", str(runner_path)),
            ("generated_path", str(notebook_path)),
            ("artifact_kind", "notebook"),
            ("tool", "scripts.experimentspec_py_to_notebook"),
            ("dry_run", "true"),
        ),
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

    written_path = _extract_notebook_path(written.stdout) or plan.generated_path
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
        provenance=(
            ("source_path", str(plan.source_path)),
            ("generated_path", str(written_path)),
            ("artifact_kind", "notebook"),
            ("tool", "scripts.experimentspec_py_to_notebook"),
            ("dry_run", "false"),
        ),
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
    runner_path = Path(request.runner_path)
    args = [str(runner_path), "--mode", request.mode.value]
    if dry_run:
        args.append("--dry-run")
    if request.overwrite:
        args.append("--overwrite")
    if request.output_path is not None:
        args.extend(["--output", str(request.output_path)])

    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    try:
        with (
            contextlib.redirect_stdout(stdout_buffer),
            contextlib.redirect_stderr(stderr_buffer),
        ):
            exit_code = experimentspec_py_to_notebook.main(args)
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

    stdout = stdout_buffer.getvalue()
    stderr = stderr_buffer.getvalue()
    if exit_code != 0:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=_first_error_message(stderr) or f"notebook generator failed with exit code {exit_code}",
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
            stdout=stdout,
            stderr=stderr,
        )
    return ExperimentGenerationResult(
        requested_path=runner_path,
        status=(
            ExperimentGenerationActionStatus.PLANNED
            if dry_run
            else ExperimentGenerationActionStatus.WRITTEN
        ),
        message="notebook generator completed",
        stdout=stdout,
        stderr=stderr,
    )


def _planned_notebook_path(request: ExperimentNotebookGenerationRequest) -> Path:
    if request.output_path is not None:
        return Path(request.output_path)
    return Path(request.runner_path).with_suffix(".ipynb")


def _extract_notebook_path(stdout: str) -> Path | None:
    for line in stdout.splitlines():
        stripped = line.strip()
        for prefix in ("Would generate tutorial notebook:", "Generated tutorial notebook:"):
            if stripped.startswith(prefix):
                return Path(stripped.split(":", 1)[1].strip())
    return None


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


__all__ = [
    "generate_experiment_notebook",
    "plan_experiment_notebook_generation",
    "summarize_experiment_generation_result",
]
