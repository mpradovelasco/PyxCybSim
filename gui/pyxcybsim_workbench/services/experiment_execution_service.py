"""Non-Qt execution wrapper for internal `.experimentspec` sources."""

from __future__ import annotations

from pathlib import Path

from core.scenarios.experiment_specs import (
    ExperimentSpecDatasetError,
    ExperimentSpecError,
    ExperimentSpecExecutionError,
    ExperimentSpecMetricError,
    ExperimentSpecParseError,
    ExperimentSpecSummaryError,
    ExperimentSpecValidationError,
    run_experiment_spec_file,
)
from core.scenarios.runners import FailedCase

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
    diagnostics_from_exception_collection,
)
from ..viewmodels.execution import (
    ExperimentExecutionFailureKind,
    ExperimentExecutionRequest,
    ExperimentExecutionResult,
    ExperimentExecutionStatus,
)
from .experimentspec_service import analyze_experiment_spec_file
from .project_code_boundary import ISOLATION_REQUIRED, ISOLATION_REQUIRED_CODE
from .result_artifact_service import summarize_experiment_run_result


def run_internal_experiment_spec(
    request: ExperimentExecutionRequest,
) -> ExperimentExecutionResult:
    """Execute one internal `.experimentspec` source only when explicitly called."""

    path = Path(request.path)
    preflight = _preflight_path(path)
    if preflight is not None:
        return preflight

    static_analysis = analyze_experiment_spec_file(path, model_bound=False, lower=False)
    if not static_analysis.ok:
        return _analysis_failure(path, static_analysis)
    if static_analysis.summary is not None and static_analysis.summary.is_external:
        return ExperimentExecutionResult(
            requested_path=path,
            source_path=path,
            status=ExperimentExecutionStatus.BLOCKED,
            failure_kind=ExperimentExecutionFailureKind.EXTERNAL_OUT_OF_SCOPE,
            message="External .experimentspec execution is out of scope for Phase 8.",
            experiment_name=static_analysis.summary.name,
            diagnostics=static_analysis.diagnostics,
        )

    bound_analysis = analyze_experiment_spec_file(path, model_bound=True, lower=False)
    if not bound_analysis.ok:
        return _analysis_failure(path, bound_analysis)

    try:
        raw_result = run_experiment_spec_file(path, validate=request.validate)
    except ExperimentSpecParseError as exc:
        return _exception_failure(path, exc, ExperimentExecutionFailureKind.PARSE, DiagnosticStage.PARSE)
    except ExperimentSpecValidationError as exc:
        return _exception_failure(
            path,
            exc,
            ExperimentExecutionFailureKind.VALIDATION,
            DiagnosticStage.VALIDATION,
        )
    except (
        ExperimentSpecExecutionError,
        ExperimentSpecDatasetError,
        ExperimentSpecMetricError,
        ExperimentSpecSummaryError,
    ) as exc:
        return _exception_failure(
            path,
            exc,
            ExperimentExecutionFailureKind.EXECUTION,
            DiagnosticStage.EXECUTION,
        )
    except ExperimentSpecError as exc:
        return _exception_failure(
            path,
            exc,
            ExperimentExecutionFailureKind.EXECUTION,
            DiagnosticStage.EXECUTION,
        )
    except Exception as exc:  # pragma: no cover - defensive boundary
        return _exception_failure(
            path,
            exc,
            ExperimentExecutionFailureKind.INTERNAL,
            DiagnosticStage.INTERNAL,
        )

    failures = [outcome for outcome in raw_result.outcomes if isinstance(outcome, FailedCase)]
    if failures:
        first = failures[0]
        detail = first.error_msg.partition("\nTRACEBACK:")[0][:2048].replace("\0", "\ufffd")
        return ExperimentExecutionResult(
            requested_path=path,
            source_path=path,
            status=ExperimentExecutionStatus.FAILED,
            failure_kind=ExperimentExecutionFailureKind.EXECUTION,
            message=f"Experiment result incomplete: {len(failures)} of {len(raw_result.outcomes)} cases failed.",
            experiment_name=raw_result.spec.name,
            diagnostics=(WorkbenchDiagnostic(
                "error", f"{first.error_type}: {detail}", DiagnosticStage.EXECUTION, source_name=str(path),
            ),),
        )

    summary = summarize_experiment_run_result(raw_result, source_path=path)
    return ExperimentExecutionResult(
        requested_path=path,
        source_path=path,
        status=ExperimentExecutionStatus.SUCCEEDED,
        experiment_name=summary.experiment_name,
        summary=summary,
        raw_result=raw_result,
        message="Internal experiment executed successfully.",
    )


def _preflight_path(path: Path) -> ExperimentExecutionResult | None:
    if path.suffix.lower() != ".experimentspec":
        return ExperimentExecutionResult(
            requested_path=path,
            status=ExperimentExecutionStatus.FAILED,
            failure_kind=ExperimentExecutionFailureKind.WRONG_SUFFIX,
            message=f"Expected an .experimentspec source, got {path}.",
        )
    if not path.exists():
        return ExperimentExecutionResult(
            requested_path=path,
            status=ExperimentExecutionStatus.FAILED,
            failure_kind=ExperimentExecutionFailureKind.MISSING_SOURCE,
            message=f"Experiment source does not exist: {path}.",
        )
    return None


def _analysis_failure(path: Path, analysis) -> ExperimentExecutionResult:
    failure_kind = _failure_kind_from_diagnostics(analysis.diagnostics)
    summary = analysis.summary
    isolation_required = failure_kind is ExperimentExecutionFailureKind.ISOLATION_REQUIRED
    return ExperimentExecutionResult(
        requested_path=path,
        source_path=path,
        status=ExperimentExecutionStatus.BLOCKED if isolation_required else ExperimentExecutionStatus.FAILED,
        failure_kind=failure_kind,
        message=(ISOLATION_REQUIRED if isolation_required
                 else "Experiment source analysis failed before execution."),
        experiment_name=None if summary is None else summary.name,
        diagnostics=analysis.diagnostics,
    )


def _exception_failure(
    path: Path,
    exc: BaseException,
    failure_kind: ExperimentExecutionFailureKind,
    stage: DiagnosticStage,
) -> ExperimentExecutionResult:
    if isinstance(exc, ExperimentSpecError):
        diagnostics = diagnostics_from_exception_collection(exc, stage=stage, source_name=str(path))
    else:
        diagnostics = (diagnostic_from_exception(exc, stage=stage, source_name=str(path)),)
    return ExperimentExecutionResult(
        requested_path=path,
        source_path=path,
        status=ExperimentExecutionStatus.FAILED,
        failure_kind=failure_kind,
        message=str(exc),
        diagnostics=diagnostics,
    )


def _failure_kind_from_diagnostics(diagnostics) -> ExperimentExecutionFailureKind:
    for diagnostic in diagnostics:
        if diagnostic.severity != "error":
            continue
        if diagnostic.stage is DiagnosticStage.PARSE:
            return ExperimentExecutionFailureKind.PARSE
        if diagnostic.stage is DiagnosticStage.VALIDATION:
            return ExperimentExecutionFailureKind.VALIDATION
        if diagnostic.stage is DiagnosticStage.MODEL_BINDING:
            if diagnostic.code == ISOLATION_REQUIRED_CODE:
                return ExperimentExecutionFailureKind.ISOLATION_REQUIRED
            return ExperimentExecutionFailureKind.MODEL_BINDING
    return ExperimentExecutionFailureKind.INTERNAL
