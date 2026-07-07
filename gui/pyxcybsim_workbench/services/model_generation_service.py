"""Non-Qt service for safe `.modelspec` model generation."""

from __future__ import annotations

import contextlib
import io
import keyword
import re
from pathlib import Path

from scripts import modelspec_generate

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
)
from ..viewmodels.model_generation import (
    GeneratedModelOutputStatus,
    ModelGenerationActionStatus,
    ModelGenerationFailureKind,
    ModelGenerationPlan,
    ModelGenerationRequest,
    ModelGenerationResult,
)
from .modelspec_service import analyze_model_spec_file


def plan_model_generation(request: ModelGenerationRequest) -> ModelGenerationResult:
    """Plan model generation without writing a generated module."""

    path = Path(request.path)
    preflight = _preflight_source_path(path)
    if preflight is not None:
        return preflight

    analysis = analyze_model_spec_file(path, lower=False)
    if not analysis.ok or analysis.summary is None:
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.ANALYSIS,
            message="Model specification analysis failed before generation.",
            diagnostics=analysis.diagnostics,
            plan=ModelGenerationPlan(
                source_path=path,
                generated_path=None,
                model_name=None,
                model_kind=None,
                output_status=GeneratedModelOutputStatus.UNKNOWN,
                diagnostics=analysis.diagnostics,
                message="Model specification analysis failed before generation.",
            ),
        )

    generated_path = _generated_model_path(
        analysis.summary.model_name,
        output_dir=None if request.output_dir is None else Path(request.output_dir),
    )
    output_status = classify_generated_model_status(path, generated_path)
    overwrite_required = generated_path.exists() and not request.overwrite

    codegen = _run_modelspec_cli(
        path=path,
        output_dir=None if request.output_dir is None else Path(request.output_dir),
        overwrite=request.overwrite,
        dry_run=True,
    )
    diagnostics = codegen.diagnostics
    if diagnostics:
        plan = ModelGenerationPlan(
            source_path=path,
            generated_path=generated_path,
            model_name=analysis.summary.model_name,
            model_kind=analysis.summary.model_kind,
            output_status=GeneratedModelOutputStatus.UNKNOWN,
            overwrite_required=overwrite_required,
            diagnostics=diagnostics,
            message=codegen.message,
            provenance=_provenance(
                source_path=path,
                generated_path=generated_path,
                model_kind=analysis.summary.model_kind,
                dry_run=True,
            ),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.CODEGEN,
            message=codegen.message,
            diagnostics=diagnostics,
            plan=plan,
            stdout=codegen.stdout,
            stderr=codegen.stderr,
        )

    if overwrite_required:
        plan_status = GeneratedModelOutputStatus.OVERWRITE_REQUIRED
        message = "Generated module exists; explicit overwrite is required to write."
    else:
        plan_status = output_status
        message = "Model generation planned; no file was written."

    plan = ModelGenerationPlan(
        source_path=path,
        generated_path=generated_path,
        model_name=analysis.summary.model_name,
        model_kind=analysis.summary.model_kind,
        output_status=plan_status,
        overwrite_required=overwrite_required,
        message=message,
        provenance=_provenance(
            source_path=path,
            generated_path=generated_path,
            model_kind=analysis.summary.model_kind,
            dry_run=True,
        ),
    )
    return ModelGenerationResult(
        requested_path=path,
        status=ModelGenerationActionStatus.PLANNED,
        plan=plan,
        message=message,
        stdout=codegen.stdout,
        stderr=codegen.stderr,
    )


def generate_model_from_spec(request: ModelGenerationRequest) -> ModelGenerationResult:
    """Write a generated model module only through an explicit request."""

    planned = plan_model_generation(request)
    if not planned.ok or planned.plan is None:
        return planned
    plan = planned.plan
    if plan.generated_path is None:
        return planned
    if plan.generated_path.exists() and not request.overwrite:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Generated module exists; pass overwrite=True to replace it.",
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        blocked_plan = ModelGenerationPlan(
            source_path=plan.source_path,
            generated_path=plan.generated_path,
            model_name=plan.model_name,
            model_kind=plan.model_kind,
            output_status=GeneratedModelOutputStatus.OVERWRITE_REQUIRED,
            overwrite_required=True,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
            provenance=plan.provenance,
        )
        return ModelGenerationResult(
            requested_path=Path(request.path),
            status=ModelGenerationActionStatus.BLOCKED,
            plan=blocked_plan,
            failure_kind=ModelGenerationFailureKind.PROTECTED_OUTPUT,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            stdout=planned.stdout,
            stderr=planned.stderr,
        )

    write = _run_modelspec_cli(
        path=plan.source_path,
        output_dir=None if request.output_dir is None else Path(request.output_dir),
        overwrite=request.overwrite,
        dry_run=False,
    )
    if write.diagnostics:
        return ModelGenerationResult(
            requested_path=Path(request.path),
            status=ModelGenerationActionStatus.FAILED,
            plan=plan,
            failure_kind=ModelGenerationFailureKind.WRITE,
            message=write.message,
            diagnostics=write.diagnostics,
            stdout=write.stdout,
            stderr=write.stderr,
        )

    written_path = _extract_output_path(write.stdout) or plan.generated_path
    written_plan = ModelGenerationPlan(
        source_path=plan.source_path,
        generated_path=written_path,
        model_name=plan.model_name,
        model_kind=plan.model_kind,
        output_status=classify_generated_model_status(plan.source_path, written_path),
        overwrite_required=False,
        message="Generated model module written.",
        provenance=_provenance(
            source_path=plan.source_path,
            generated_path=written_path,
            model_kind=plan.model_kind,
            dry_run=False,
        ),
    )
    return ModelGenerationResult(
        requested_path=Path(request.path),
        status=ModelGenerationActionStatus.WRITTEN,
        plan=written_plan,
        message="Generated model module written.",
        stdout=write.stdout,
        stderr=write.stderr,
    )


def classify_generated_model_status(
    source_path: Path,
    output_path: Path | None = None,
) -> GeneratedModelOutputStatus:
    """Classify a generated model module path using only filesystem metadata."""

    if output_path is None:
        return GeneratedModelOutputStatus.UNKNOWN
    source = Path(source_path)
    output = Path(output_path)
    if not output.exists():
        return GeneratedModelOutputStatus.MISSING
    if not source.exists():
        return GeneratedModelOutputStatus.UNKNOWN
    if source.stat().st_mtime > output.stat().st_mtime:
        return GeneratedModelOutputStatus.STALE
    return GeneratedModelOutputStatus.CURRENT


def summarize_model_generation_result(
    result: ModelGenerationResult,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    plan = result.plan
    items = [
        ("status", result.status.value),
        ("failure_kind", result.failure_kind.value),
    ]
    if plan is not None:
        items.extend(
            [
                ("source_path", str(plan.source_path)),
                (
                    "generated_path",
                    "" if plan.generated_path is None else str(plan.generated_path),
                ),
                ("model_name", "" if plan.model_name is None else plan.model_name),
                ("model_kind", "" if plan.model_kind is None else plan.model_kind),
                ("output_status", plan.output_status.value),
                ("overwrite_required", str(plan.overwrite_required).lower()),
            ]
        )
    return tuple(items)


def _preflight_source_path(path: Path) -> ModelGenerationResult | None:
    if path.suffix.lower() != ".modelspec":
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Expected a .modelspec source, got {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.WRONG_SUFFIX,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    if not path.exists():
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Model specification source does not exist: {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.MISSING_SOURCE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    return None


def _run_modelspec_cli(
    *,
    path: Path,
    output_dir: Path | None,
    overwrite: bool,
    dry_run: bool,
) -> ModelGenerationResult:
    args = [
        str(path),
        "--overwrite",
        "true" if overwrite else "false",
        "--dry-run",
        "true" if dry_run else "false",
    ]
    if output_dir is not None:
        args.extend(["--output-dir", str(output_dir)])

    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    try:
        with (
            contextlib.redirect_stdout(stdout_buffer),
            contextlib.redirect_stderr(stderr_buffer),
        ):
            exit_code = modelspec_generate.main(args)
    except Exception as exc:  # pragma: no cover - defensive boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.INTERNAL,
            source_name=str(path),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.INTERNAL,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    stdout = stdout_buffer.getvalue()
    stderr = stderr_buffer.getvalue()
    if exit_code != 0:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=(
                _first_error_message(stderr)
                or f"modelspec generator failed with exit code {exit_code}"
            ),
            stage=DiagnosticStage.CODEGEN if dry_run else DiagnosticStage.WRITE,
            source_name=str(path),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.CODEGEN if dry_run else ModelGenerationFailureKind.WRITE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            stdout=stdout,
            stderr=stderr,
        )
    return ModelGenerationResult(
        requested_path=path,
        status=(
            ModelGenerationActionStatus.PLANNED
            if dry_run
            else ModelGenerationActionStatus.WRITTEN
        ),
        message="modelspec generator completed",
        stdout=stdout,
        stderr=stderr,
    )


def _generated_model_path(model_name: str, *, output_dir: Path | None) -> Path:
    directory = _default_model_output_dir() if output_dir is None else output_dir
    return directory / f"{_to_snake_case(model_name)}.py"


def _default_model_output_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "pyxcybsim" / "models" / "models_py"


def _to_snake_case(name: str) -> str:
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    second = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first)
    candidate = re.sub(r"_+", "_", second).strip("_").lower()
    if not candidate or not candidate.isidentifier() or keyword.iskeyword(candidate):
        raise ValueError(f"cannot derive generated module name from {name!r}")
    return candidate


def _extract_output_path(stdout: str) -> Path | None:
    for line in stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("output:"):
            value = stripped.split(":", 1)[1].strip()
            if value and not value.startswith("<"):
                return Path(value)
        marker = "Python model module:"
        if marker in stripped:
            return Path(stripped.split(marker, 1)[1].strip())
    return None


def _first_error_message(stderr: str) -> str:
    for line in stderr.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("ERROR:"):
            return stripped
    for line in stderr.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _provenance(
    *,
    source_path: Path,
    generated_path: Path,
    model_kind: str | None,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    return (
        ("source_path", str(source_path)),
        ("generated_path", str(generated_path)),
        ("model_kind", "" if model_kind is None else model_kind),
        ("tool", "scripts.modelspec_generate"),
        ("dry_run", str(dry_run).lower()),
    )
