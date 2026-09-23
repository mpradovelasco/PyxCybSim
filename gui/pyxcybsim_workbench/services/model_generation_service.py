"""Non-Qt service for safe `.modelspec` model generation.

Generation runs through `core.models_py.specs.generation`, the shipped single
implementation also used by `scripts/modelspec_generate.py`, so it works in the
repository, portable, and installed routes alike. The `stdout`/`stderr` fields
carry the text the equivalent CLI command would print.
"""

from __future__ import annotations

from pathlib import Path

from core.config.paths import is_inside_installation
from core.models_py.specs.generation import (
    GeneratedModelModule,
    ModelSpecGenerationError,
    generate_model_module,
    model_output_path,
    parse_model_spec_source,
)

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

GENERATION_TOOL = "core.models_py.specs.generation.generate_model_module"
CLI_EQUIVALENT = "scripts/modelspec_generate.py"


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

    output_dir = _output_dir(request)
    codegen = _run_generation(request, dry_run=True)
    if codegen.diagnostics:
        if codegen.status is ModelGenerationActionStatus.BLOCKED:
            return codegen
        generated_path = _planned_model_path(path, output_dir=output_dir)
        plan = ModelGenerationPlan(
            source_path=path,
            generated_path=generated_path,
            model_name=analysis.summary.model_name,
            model_kind=analysis.summary.model_kind,
            output_status=GeneratedModelOutputStatus.UNKNOWN,
            overwrite_required=generated_path is not None
            and generated_path.exists()
            and not request.overwrite,
            diagnostics=codegen.diagnostics,
            message=codegen.message,
            provenance=(
                ()
                if generated_path is None
                else _provenance(
                    source_path=path,
                    generated_path=generated_path,
                    model_kind=analysis.summary.model_kind,
                    dry_run=True,
                )
            ),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.CODEGEN,
            message=codegen.message,
            diagnostics=codegen.diagnostics,
            plan=plan,
            stdout=codegen.stdout,
            stderr=codegen.stderr,
        )

    generated_path = None if codegen.plan is None else codegen.plan.generated_path
    if generated_path is None:  # pragma: no cover - a successful dry run resolves the output
        return codegen
    output_status = classify_generated_model_status(path, generated_path)
    overwrite_required = generated_path.exists() and not request.overwrite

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

    write = _run_generation(request, dry_run=False)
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

    written_path = (
        write.plan.generated_path
        if write.plan is not None and write.plan.generated_path is not None
        else plan.generated_path
    )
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


def _output_dir(request: ModelGenerationRequest) -> Path | None:
    return None if request.output_dir is None else Path(request.output_dir)


def _display_root(request: ModelGenerationRequest) -> Path | None:
    return None if request.project_root is None else Path(request.project_root)


def _run_generation(
    request: ModelGenerationRequest,
    *,
    dry_run: bool,
) -> ModelGenerationResult:
    """Run the core generator; errors come back as diagnostics, not exceptions."""

    path = Path(request.path)
    output_dir = _output_dir(request)
    try:
        generated = generate_model_module(
            path,
            output_dir=output_dir,
            overwrite=request.overwrite,
            dry_run=dry_run,
            display_root=_display_root(request),
        )
    except ModelSpecGenerationError as err:
        stderr = _format_error(err)
        # The installation guard is the only "write"-stage refusal that can reach a
        # plan: overwrite refusal and OS errors need a real write, which the plan
        # never attempts, and the write step only runs after a successful plan.
        if (
            output_dir is None
            and err.stage == "write"
            and is_inside_installation(path.parent)
        ):
            return _installation_refusal(path, err, stderr=stderr)
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=_first_error_message(stderr),
            stage=DiagnosticStage.CODEGEN if dry_run else DiagnosticStage.WRITE,
            source_name=str(path),
        )
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=(
                ModelGenerationFailureKind.CODEGEN if dry_run else ModelGenerationFailureKind.WRITE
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
        return ModelGenerationResult(
            requested_path=path,
            status=ModelGenerationActionStatus.FAILED,
            failure_kind=ModelGenerationFailureKind.INTERNAL,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    return ModelGenerationResult(
        requested_path=path,
        status=(
            ModelGenerationActionStatus.PLANNED
            if dry_run
            else ModelGenerationActionStatus.WRITTEN
        ),
        plan=ModelGenerationPlan(
            source_path=path,
            generated_path=generated.output_path,
            model_name=generated.info.model_name,
            model_kind=generated.info.kind,
            output_status=GeneratedModelOutputStatus.UNKNOWN,
        ),
        message="modelspec generator completed",
        stdout=_format_success(path, generated, dry_run=dry_run),
    )


def _installation_refusal(
    path: Path,
    err: ModelSpecGenerationError,
    *,
    stderr: str,
) -> ModelGenerationResult:
    message = err.messages[0] if err.messages else err.headline
    diagnostic = WorkbenchDiagnostic(
        severity="error",
        message=message,
        stage=DiagnosticStage.WRITE,
        source_name=str(path),
    )
    return ModelGenerationResult(
        requested_path=path,
        status=ModelGenerationActionStatus.BLOCKED,
        failure_kind=ModelGenerationFailureKind.PROTECTED_OUTPUT,
        message=message,
        diagnostics=(diagnostic,),
        plan=ModelGenerationPlan(
            source_path=path,
            generated_path=None,
            model_name=err.model_name,
            model_kind=err.kind,
            output_status=GeneratedModelOutputStatus.UNKNOWN,
            diagnostics=(diagnostic,),
            message=message,
        ),
        stderr=stderr,
    )


def _planned_model_path(path: Path, *, output_dir: Path | None) -> Path | None:
    """Best-effort destination for a plan whose code generation failed."""

    try:
        info = parse_model_spec_source(path)
        return model_output_path(info, spec_path=path, output_dir=output_dir)
    except Exception:
        return None


def _format_success(path: Path, generated: GeneratedModelModule, *, dry_run: bool) -> str:
    """Return the text `scripts/modelspec_generate.py` prints on success."""

    lines = [
        (
            "OK: dry run completed; model module was not written"
            if dry_run
            else "OK: generated model module"
        ),
        f"  spec: {path}",
        f"  type: {generated.info.kind}",
        f"  model: {generated.info.model_name}",
        "  output: <dry-run: not written>" if dry_run else f"  output: {generated.output_path}",
    ]
    return "\n".join(lines) + "\n"


def _format_error(err: ModelSpecGenerationError) -> str:
    """Return the text `scripts/modelspec_generate.py` prints for ``err``."""

    lines = [f"ERROR: {err.headline}", f"  stage: {err.stage}"]
    if err.spec_path is not None:
        lines.append(f"  spec: {err.spec_path}")
    if err.kind is not None:
        lines.append(f"  type: {err.kind}")
    if err.model_name is not None:
        lines.append(f"  model: {err.model_name}")
    for message in err.messages:
        lines.extend(["", str(message)])
    return "\n".join(lines) + "\n"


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
        ("tool", GENERATION_TOOL),
        ("cli_equivalent", CLI_EQUIVALENT),
        ("dry_run", str(dry_run).lower()),
    )
