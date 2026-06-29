"""Non-Qt services for safe `.experimentspec` runner generation."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
from pathlib import Path
from types import ModuleType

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

_GENERATOR_MODULE_CACHE: dict[str, ModuleType] = {}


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

    generated_path = _extract_generated_path(dry_run.stdout) or _planned_runner_path(request)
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
            tool=_runner_tool_name(request.runner_kind),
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

    written_path = _extract_generated_path(written.stdout) or plan.generated_path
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
            tool=_runner_tool_name(request.runner_kind),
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
    path = Path(request.path)
    args = _runner_args(request, dry_run=dry_run)
    try:
        main_func = _load_runner_generator_main(request.runner_kind)
    except Exception as exc:  # pragma: no cover - defensive import boundary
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
    return _run_script_main(
        main_func,
        args=args,
        requested_path=path,
        dry_run=dry_run,
    )


def _load_runner_generator_main(kind: ExperimentRunnerKind):
    module_stem = (
        "experimentspec_generate_real_driver"
        if kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER
        else "experimentspec_generate"
    )
    module = _load_repo_script_module(module_stem)
    main_func = getattr(module, "main", None)
    if main_func is None:
        raise ImportError(f"script module {module_stem!r} does not define main()")
    return main_func


def _load_repo_script_module(module_stem: str) -> ModuleType:
    cached = _GENERATOR_MODULE_CACHE.get(module_stem)
    if cached is not None:
        return cached

    repo_root = Path(__file__).resolve().parents[3]
    script_path = repo_root / "scripts" / f"{module_stem}.py"
    if not script_path.exists():
        raise ImportError(f"could not locate generator script: {script_path}")

    module_name = f"_pyxcybsim_workbench_scripts.{module_stem}"
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"could not load generator script: {script_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    _GENERATOR_MODULE_CACHE[module_stem] = module
    return module


def _runner_args(request: ExperimentGenerationRequest, *, dry_run: bool) -> list[str]:
    args = [str(request.path)]
    if dry_run:
        args.append("--dry-run")
    if request.overwrite:
        args.append("--overwrite")

    if request.runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER:
        if request.output_path is not None:
            args.extend(["--output", str(request.output_path)])
        if request.output_dir is not None:
            args.extend(["--output-dir", str(request.output_dir)])
        if request.driver_name:
            args.extend(["--driver-name", request.driver_name])
        args.extend(["--backend", request.backend])
        args.extend(["--build-dataset", _bool_text(request.build_dataset)])
        args.extend(["--build-exports", _bool_text(request.build_exports)])
        return args

    if request.output_dir is not None:
        args.extend(["--output-dir", str(request.output_dir)])
    if request.include_lowering:
        args.append("--include-lowering")
    return args


def _run_script_main(
    main_func,
    *,
    args: list[str],
    requested_path: Path,
    dry_run: bool,
) -> ExperimentGenerationResult:
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    try:
        with (
            contextlib.redirect_stdout(stdout_buffer),
            contextlib.redirect_stderr(stderr_buffer),
        ):
            exit_code = main_func(args)
    except Exception as exc:  # pragma: no cover - defensive boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.INTERNAL,
            source_name=str(requested_path),
        )
        return ExperimentGenerationResult(
            requested_path=requested_path,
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
            message=_first_error_message(stderr) or f"generator failed with exit code {exit_code}",
            stage=DiagnosticStage.CODEGEN if dry_run else DiagnosticStage.WRITE,
            source_name=str(requested_path),
        )
        return ExperimentGenerationResult(
            requested_path=requested_path,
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
        requested_path=requested_path,
        status=(
            ExperimentGenerationActionStatus.PLANNED
            if dry_run
            else ExperimentGenerationActionStatus.WRITTEN
        ),
        message="experiment generator completed",
        stdout=stdout,
        stderr=stderr,
    )


def _planned_runner_path(request: ExperimentGenerationRequest) -> Path:
    source = Path(request.path)
    if request.runner_kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER:
        if request.output_path is not None:
            return Path(request.output_path)
        directory = source.parent if request.output_dir is None else Path(request.output_dir)
        filename = request.driver_name or f"{source.stem}_real_demo.py"
        return directory / filename
    directory = source.parent if request.output_dir is None else Path(request.output_dir)
    return directory / f"{source.stem}.py"


def _extract_generated_path(stdout: str) -> Path | None:
    prefixes = (
        "Would generate experiment runner:",
        "Generated experiment runner:",
        "Would generate real-runtime driver:",
        "Generated real-runtime driver:",
        "Would generate tutorial notebook:",
        "Generated tutorial notebook:",
    )
    for line in stdout.splitlines():
        stripped = line.strip()
        for prefix in prefixes:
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


def _runner_tool_name(kind: ExperimentRunnerKind) -> str:
    if kind is ExperimentRunnerKind.EXTERNAL_REAL_DRIVER:
        return "scripts.experimentspec_generate_real_driver"
    return "scripts.experimentspec_generate"


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def _provenance(
    *,
    source_path: Path,
    generated_path: Path,
    artifact_kind: str,
    tool: str,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    return (
        ("source_path", str(source_path)),
        ("generated_path", str(generated_path)),
        ("artifact_kind", artifact_kind),
        ("tool", tool),
        ("dry_run", str(dry_run).lower()),
    )
