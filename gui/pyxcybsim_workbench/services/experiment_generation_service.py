"""Non-Qt services for safe `.experimentspec` runner generation.

Generation runs through `core.scenarios.experiment_specs.scaffolds`, the shipped
single implementation also used by `scripts/experimentspec_generate.py` and
`scripts/experimentspec_generate_real_driver.py`, so it works in the
repository, portable, and installed routes alike. The `stdout`/`stderr` fields
carry the text the equivalent CLI command would print.
"""

from __future__ import annotations

from pathlib import Path

from core.config.paths import is_inside_installation
from core.scenarios.experiment_specs.scaffolds.real_driver import (
    RealDriverGeneratorError,
    generate_real_driver_source,
    real_driver_output_path,
    validate_real_driver_spec_path,
    write_real_driver,
)
from core.scenarios.experiment_specs.scaffolds.runner import (
    ExperimentSpecGeneratorError,
    generate_experiment_runner_source,
    installation_default_message,
    runner_output_path,
    validate_experiment_spec_path,
    write_experiment_runner,
)

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
)
from ..viewmodels.experiment_generation import (
    ExperimentGenerationActionStatus,
    ExperimentGenerationFailureKind,
    ExperimentGenerationPlan,
    ExperimentGenerationRequest,
    ExperimentGenerationResult,
    ExperimentRunnerKind,
    GeneratedExperimentArtifactStatus,
)
from .experimentspec_service import analyze_experiment_spec_file

RUNNER_TOOL = "core.scenarios.experiment_specs.scaffolds.runner.write_experiment_runner"
RUNNER_CLI_EQUIVALENT = "scripts/experimentspec_generate.py"
REAL_DRIVER_TOOL = "core.scenarios.experiment_specs.scaffolds.real_driver.write_real_driver"
REAL_DRIVER_CLI_EQUIVALENT = "scripts/experimentspec_generate_real_driver.py"


def plan_experiment_runner_generation(
    request: ExperimentGenerationRequest,
) -> ExperimentGenerationResult:
    """Plan experiment runner generation without writing a file."""

    path = Path(request.path)
    preflight = _preflight_experiment_source(path)
    if preflight is not None:
        return preflight

    analysis = analyze_experiment_spec_file(path, model_bound=False, lower=False)
    if not analysis.ok or analysis.summary is None:
        return _analysis_failure(path, analysis.diagnostics)

    if (
        request.runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER
        and not analysis.summary.is_external
    ):
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="External real-driver generation requires an external .experimentspec.",
            stage=DiagnosticStage.CODEGEN,
            source_name=str(path),
        )
        return ExperimentGenerationResult(
            requested_path=path,
            status=ExperimentGenerationActionStatus.BLOCKED,
            failure_kind=ExperimentGenerationFailureKind.INCOMPATIBLE_SOURCE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )

    dry_run = _run_runner_generator(request, dry_run=True)
    if dry_run.diagnostics:
        return dry_run

    generated_path = dry_run.plan.generated_path if dry_run.plan is not None else None
    if generated_path is None:  # pragma: no cover - a successful dry run resolves the output
        return dry_run
    output_status = classify_generated_experiment_artifact_status(path, generated_path)
    overwrite_required = generated_path.exists() and not request.overwrite
    plan_status = (
        GeneratedExperimentArtifactStatus.OVERWRITE_REQUIRED
        if overwrite_required
        else output_status
    )
    artifact_kind = (
        "external_real_driver"
        if request.runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER
        else "runner"
    )
    message = (
        "Generated artifact exists; explicit overwrite is required to write."
        if overwrite_required
        else "Experiment runner generation planned; no file was written."
    )
    plan = ExperimentGenerationPlan(
        source_path=path,
        generated_path=generated_path,
        artifact_kind=artifact_kind,
        experiment_name=analysis.summary.name,
        experiment_kind="external" if analysis.summary.is_external else "internal",
        generation_mode=request.runner_kind.value,
        output_status=plan_status,
        overwrite_required=overwrite_required,
        message=message,
        provenance=_provenance(
            source_path=path,
            generated_path=generated_path,
            artifact_kind=artifact_kind,
            runner_kind=request.runner_kind,
            dry_run=True,
        ),
    )
    return ExperimentGenerationResult(
        requested_path=path,
        status=ExperimentGenerationActionStatus.PLANNED,
        plan=plan,
        message=message,
        stdout=dry_run.stdout,
        stderr=dry_run.stderr,
    )


def generate_experiment_runner(
    request: ExperimentGenerationRequest,
) -> ExperimentGenerationResult:
    """Write a generated runner only through an explicit service request."""

    planned = plan_experiment_runner_generation(request)
    if not planned.ok or planned.plan is None:
        return planned
    plan = planned.plan
    if plan.generated_path is None:
        return planned
    if plan.generated_path.exists() and not request.overwrite:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Generated artifact exists; pass overwrite=True to replace it.",
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        blocked_plan = _replace_plan_failure(
            plan,
            status=GeneratedExperimentArtifactStatus.OVERWRITE_REQUIRED,
            diagnostic=diagnostic,
        )
        return ExperimentGenerationResult(
            requested_path=Path(request.path),
            status=ExperimentGenerationActionStatus.BLOCKED,
            plan=blocked_plan,
            failure_kind=ExperimentGenerationFailureKind.PROTECTED_OUTPUT,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            stdout=planned.stdout,
            stderr=planned.stderr,
        )

    written = _run_runner_generator(request, dry_run=False)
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
        artifact_kind=plan.artifact_kind,
        experiment_name=plan.experiment_name,
        experiment_kind=plan.experiment_kind,
        generation_mode=plan.generation_mode,
        output_status=classify_generated_experiment_artifact_status(
            plan.source_path,
            written_path,
        ),
        message="Generated experiment artifact written.",
        provenance=_provenance(
            source_path=plan.source_path,
            generated_path=written_path,
            artifact_kind=plan.artifact_kind,
            runner_kind=request.runner_kind,
            dry_run=False,
        ),
    )
    return ExperimentGenerationResult(
        requested_path=Path(request.path),
        status=ExperimentGenerationActionStatus.WRITTEN,
        plan=written_plan,
        message="Generated experiment artifact written.",
        stdout=written.stdout,
        stderr=written.stderr,
    )


def classify_generated_experiment_artifact_status(
    source_path: Path,
    output_path: Path | None = None,
) -> GeneratedExperimentArtifactStatus:
    """Classify a generated runner/notebook using only filesystem metadata."""

    if output_path is None:
        return GeneratedExperimentArtifactStatus.UNKNOWN
    source = Path(source_path)
    output = Path(output_path)
    if not output.exists():
        return GeneratedExperimentArtifactStatus.MISSING
    if not source.exists():
        return GeneratedExperimentArtifactStatus.UNKNOWN
    if source.stat().st_mtime > output.stat().st_mtime:
        return GeneratedExperimentArtifactStatus.STALE
    return GeneratedExperimentArtifactStatus.CURRENT


def summarize_experiment_generation_result(
    result: ExperimentGenerationResult,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    items = [
        ("status", result.status.value),
        ("failure_kind", result.failure_kind.value),
    ]
    plan = result.plan
    if plan is not None:
        items.extend(
            [
                ("source_path", str(plan.source_path)),
                (
                    "generated_path",
                    "" if plan.generated_path is None else str(plan.generated_path),
                ),
                ("artifact_kind", plan.artifact_kind),
                ("experiment_name", "" if plan.experiment_name is None else plan.experiment_name),
                ("experiment_kind", "" if plan.experiment_kind is None else plan.experiment_kind),
                ("generation_mode", "" if plan.generation_mode is None else plan.generation_mode),
                ("output_status", plan.output_status.value),
                ("overwrite_required", str(plan.overwrite_required).lower()),
            ]
        )
    return tuple(items)


def _preflight_experiment_source(path: Path) -> ExperimentGenerationResult | None:
    if path.suffix.lower() != ".experimentspec":
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Expected an .experimentspec source, got {path}.",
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
            message=f"Experiment specification source does not exist: {path}.",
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


def _analysis_failure(
    path: Path,
    diagnostics: tuple[WorkbenchDiagnostic, ...],
) -> ExperimentGenerationResult:
    return ExperimentGenerationResult(
        requested_path=path,
        status=ExperimentGenerationActionStatus.FAILED,
        failure_kind=ExperimentGenerationFailureKind.ANALYSIS,
        message="Experiment specification analysis failed before generation.",
        diagnostics=diagnostics,
        plan=ExperimentGenerationPlan(
            source_path=path,
            generated_path=None,
            artifact_kind="runner",
            output_status=GeneratedExperimentArtifactStatus.UNKNOWN,
            diagnostics=diagnostics,
            message="Experiment specification analysis failed before generation.",
        ),
    )


def _run_runner_generator(
    request: ExperimentGenerationRequest,
    *,
    dry_run: bool,
) -> ExperimentGenerationResult:
    """Run the core scaffold generator; errors come back as diagnostics."""

    path = Path(request.path)
    if _default_output_refused(request):
        return blocked_by_installation(path)
    try:
        if request.runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER:
            output_path, stdout = _real_driver(request, dry_run=dry_run)
        else:
            output_path, stdout = _runner(request, dry_run=dry_run)
    except (ExperimentSpecGeneratorError, RealDriverGeneratorError) as exc:
        stderr = f"error: {exc}\n"
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=_first_error_message(stderr),
            stage=DiagnosticStage.CODEGEN if dry_run else DiagnosticStage.WRITE,
            source_name=str(path),
        )
        return ExperimentGenerationResult(
            requested_path=path,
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
            source_name=str(path),
        )
        return ExperimentGenerationResult(
            requested_path=path,
            status=ExperimentGenerationActionStatus.FAILED,
            failure_kind=ExperimentGenerationFailureKind.INTERNAL,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    return ExperimentGenerationResult(
        requested_path=path,
        status=(
            ExperimentGenerationActionStatus.PLANNED
            if dry_run
            else ExperimentGenerationActionStatus.WRITTEN
        ),
        plan=ExperimentGenerationPlan(
            source_path=path,
            generated_path=output_path,
            artifact_kind="runner",
            output_status=GeneratedExperimentArtifactStatus.UNKNOWN,
        ),
        message="experiment generator completed",
        stdout=stdout,
    )


def _runner(request: ExperimentGenerationRequest, *, dry_run: bool) -> tuple[Path, str]:
    output_dir = None if request.output_dir is None else Path(request.output_dir)
    spec_path = validate_experiment_spec_path(Path(request.path))
    if dry_run:
        output_path = runner_output_path(spec_path, output_dir=output_dir)
        source = generate_experiment_runner_source(
            spec_path,
            output_path=output_path,
            include_lowering=request.include_lowering,
        )
        return output_path, f"Would generate experiment runner: {output_path}\n{source}"
    written = write_experiment_runner(
        spec_path,
        output_dir=output_dir,
        overwrite=request.overwrite,
        include_lowering=request.include_lowering,
    )
    return written, f"Generated experiment runner: {written}\n"


def _real_driver(request: ExperimentGenerationRequest, *, dry_run: bool) -> tuple[Path, str]:
    output_path_arg = None if request.output_path is None else Path(request.output_path)
    output_dir = None if request.output_dir is None else Path(request.output_dir)
    driver_name = request.driver_name or None
    spec_path = validate_real_driver_spec_path(Path(request.path))
    if dry_run:
        output_path = real_driver_output_path(
            spec_path,
            output_path=output_path_arg,
            output_dir=output_dir,
            driver_name=driver_name,
        )
        source = generate_real_driver_source(
            spec_path,
            output_path=output_path,
            backend=request.backend,
            build_dataset=request.build_dataset,
            build_exports=request.build_exports,
        )
        return output_path, f"Would generate real-runtime driver: {output_path}\n{source}"
    written = write_real_driver(
        spec_path,
        output_path=output_path_arg,
        output_dir=output_dir,
        driver_name=driver_name,
        backend=request.backend,
        build_dataset=request.build_dataset,
        build_exports=request.build_exports,
        overwrite=request.overwrite,
    )
    return written, f"Generated real-runtime driver: {written}\n"


def _default_output_refused(request: ExperimentGenerationRequest) -> bool:
    """Whether the default output directory -- the source's -- is inside an installation.

    This is the same condition the core generators refuse; checking it first
    keeps the refusal distinct from any other generator error.
    """

    explicit = request.output_dir is not None or request.output_path is not None
    return not explicit and is_inside_installation(Path(request.path).parent)


def blocked_by_installation(path: Path) -> ExperimentGenerationResult:
    """Return the BLOCKED result for a default output inside the installation."""

    message = installation_default_message(path.parent)
    diagnostic = WorkbenchDiagnostic(
        severity="error",
        message=message,
        stage=DiagnosticStage.WRITE,
        source_name=str(path),
    )
    return ExperimentGenerationResult(
        requested_path=path,
        status=ExperimentGenerationActionStatus.BLOCKED,
        failure_kind=ExperimentGenerationFailureKind.PROTECTED_OUTPUT,
        message=message,
        diagnostics=(diagnostic,),
        stderr=f"error: {message}\n",
    )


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


def _replace_plan_failure(
    plan: ExperimentGenerationPlan,
    *,
    status: GeneratedExperimentArtifactStatus,
    diagnostic: WorkbenchDiagnostic,
) -> ExperimentGenerationPlan:
    return ExperimentGenerationPlan(
        source_path=plan.source_path,
        generated_path=plan.generated_path,
        artifact_kind=plan.artifact_kind,
        experiment_name=plan.experiment_name,
        experiment_kind=plan.experiment_kind,
        generation_mode=plan.generation_mode,
        output_status=status,
        overwrite_required=True,
        diagnostics=(diagnostic,),
        message=diagnostic.message,
        provenance=plan.provenance,
    )


def _provenance(
    *,
    source_path: Path,
    generated_path: Path,
    artifact_kind: str,
    runner_kind: ExperimentRunnerKind,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    real = runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER
    return (
        ("source_path", str(source_path)),
        ("generated_path", str(generated_path)),
        ("artifact_kind", artifact_kind),
        ("tool", REAL_DRIVER_TOOL if real else RUNNER_TOOL),
        ("cli_equivalent", REAL_DRIVER_CLI_EQUIVALENT if real else RUNNER_CLI_EQUIVALENT),
        ("dry_run", str(dry_run).lower()),
    )
