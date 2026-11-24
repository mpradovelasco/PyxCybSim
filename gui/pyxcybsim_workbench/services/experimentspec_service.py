"""Non-Qt service wrappers for declarative experiment specifications."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.scenarios.experiment_specs import (
    ExperimentSpec,
    ExperimentSpecError,
    ExperimentSpecParseError,
    lower_experiment_spec,
    parse_experiment_spec,
    parse_experiment_spec_file,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
    diagnostic_from_raw,
    diagnostics_from_exception_collection,
)
from .project_code_boundary import ISOLATION_REQUIRED, ISOLATION_REQUIRED_CODE, admit_local_project_code


@dataclass(frozen=True)
class ExperimentSpecSummary:
    """Small source-level summary for experiment workspace panels."""

    name: str
    version: str
    is_external: bool
    model_module: str | None
    model_factory: str | None
    model_variant: str | None
    model_kind: str | None
    external_backend: str | None
    regimen_names: tuple[str, ...]
    cohort_names: tuple[str, ...]
    arm_names: tuple[str, ...]
    output_names: tuple[str, ...]
    dataset_names: tuple[str, ...]
    metric_names: tuple[str, ...]
    summary_names: tuple[str, ...]
    execution_engine: str | None
    execution_mode: str | None


@dataclass(frozen=True)
class ExperimentSpecAnalysis:
    """Result of analyzing an experiment specification source."""

    source_name: str | None
    spec: ExperimentSpec | None
    static_report: Any | None
    model_binding_report: Any | None
    lowered: Any | None
    summary: ExperimentSpecSummary | None
    diagnostics: tuple[WorkbenchDiagnostic, ...]

    @property
    def ok(self) -> bool:
        """Whether requested analysis stages completed without error diagnostics."""

        return self.spec is not None and not any(item.severity == "error" for item in self.diagnostics)


def analyze_experiment_spec_file(
    path: str | Path,
    *,
    model_bound: bool = False,
    lower: bool = False,
) -> ExperimentSpecAnalysis:
    """Analyze an `.experimentspec` file without executing the experiment."""

    spec_path = Path(path)
    try:
        spec = parse_experiment_spec_file(spec_path)
    except ExperimentSpecParseError as exc:
        return _failed(str(spec_path), exc, DiagnosticStage.PARSE)
    except ExperimentSpecError as exc:
        return _failed(str(spec_path), exc, DiagnosticStage.PARSE)
    except Exception as exc:  # pragma: no cover - defensive boundary
        return _failed(str(spec_path), exc, DiagnosticStage.INTERNAL)
    return _analyze_parsed_experiment_spec(
        spec,
        source_name=str(spec_path),
        model_bound=model_bound,
        lower=lower,
    )


def analyze_experiment_spec_text(
    text: str,
    *,
    source_name: str | None = None,
    model_bound: bool = False,
    lower: bool = False,
) -> ExperimentSpecAnalysis:
    """Analyze `.experimentspec` text without executing the experiment."""

    try:
        spec = parse_experiment_spec(text, source_name=source_name)
    except ExperimentSpecParseError as exc:
        return _failed(source_name, exc, DiagnosticStage.PARSE)
    except ExperimentSpecError as exc:
        return _failed(source_name, exc, DiagnosticStage.PARSE)
    except Exception as exc:  # pragma: no cover - defensive boundary
        return _failed(source_name, exc, DiagnosticStage.INTERNAL)
    return _analyze_parsed_experiment_spec(
        spec,
        source_name=source_name,
        model_bound=model_bound,
        lower=lower,
    )


def summarize_experiment_spec(spec: ExperimentSpec) -> ExperimentSpecSummary:
    """Return a stable summary from parsed experiment-spec IR."""

    model = spec.model
    external = spec.external
    study = spec.study
    cohorts = () if study is None else study.cohorts
    arm_names = tuple(arm.name for cohort in cohorts for arm in cohort.arms)
    outputs = () if spec.outputs is None else spec.outputs.variables
    execution = spec.execution
    return ExperimentSpecSummary(
        name=spec.name,
        version=spec.version,
        is_external=external is not None,
        model_module=None if model is None else model.module,
        model_factory=None if model is None else model.factory,
        model_variant=None if model is None else model.variant,
        model_kind=_enum_value(None if model is None else model.kind),
        external_backend=None if external is None else _enum_value(external.model.backend),
        regimen_names=tuple(regimen.name for regimen in spec.regimens),
        cohort_names=tuple(cohort.name for cohort in cohorts),
        arm_names=arm_names,
        output_names=tuple(output.name for output in outputs),
        dataset_names=tuple(dataset.name for dataset in spec.datasets),
        metric_names=tuple(metric.name for metric in spec.metrics),
        summary_names=tuple(summary.name for summary in spec.summaries),
        execution_engine=None if execution is None else _enum_value(execution.engine),
        execution_mode=None if execution is None else _enum_value(execution.mode),
    )


def _analyze_parsed_experiment_spec(
    spec: ExperimentSpec,
    *,
    source_name: str | None,
    model_bound: bool,
    lower: bool,
) -> ExperimentSpecAnalysis:
    diagnostics: list[WorkbenchDiagnostic] = []
    static_report = None
    model_binding_report = None
    lowered = None

    try:
        static_report = validate_experiment_spec(spec)
        diagnostics.extend(
            diagnostic_from_raw(issue, stage=DiagnosticStage.VALIDATION)
            for issue in static_report.issues
        )
    except ExperimentSpecError as exc:
        diagnostics.extend(diagnostics_from_exception_collection(exc, stage=DiagnosticStage.VALIDATION))
    except Exception as exc:
        diagnostics.append(diagnostic_from_exception(exc, stage=DiagnosticStage.VALIDATION))

    should_bind = model_bound or lower
    if (should_bind and spec.external is None and not any(item.severity == "error" for item in diagnostics)
            and not admit_local_project_code()):
        diagnostics.append(WorkbenchDiagnostic(
            severity="error",
            message=ISOLATION_REQUIRED,
            stage=DiagnosticStage.MODEL_BINDING,
            code=ISOLATION_REQUIRED_CODE,
            source_name=source_name,
        ))
    if should_bind and not any(item.severity == "error" for item in diagnostics):
        try:
            model_binding_report = validate_experiment_spec_model_bound(spec)
            diagnostics.extend(
                diagnostic_from_raw(issue, stage=DiagnosticStage.MODEL_BINDING)
                for issue in model_binding_report.issues
            )
        except ExperimentSpecError as exc:
            diagnostics.extend(
                diagnostics_from_exception_collection(exc, stage=DiagnosticStage.MODEL_BINDING)
            )
        except Exception as exc:
            diagnostics.append(diagnostic_from_exception(exc, stage=DiagnosticStage.MODEL_BINDING))

    if lower and not any(item.severity == "error" for item in diagnostics):
        try:
            lowered = lower_experiment_spec(spec, validate=True)
        except ExperimentSpecError as exc:
            diagnostics.extend(diagnostics_from_exception_collection(exc, stage=DiagnosticStage.LOWERING))
        except Exception as exc:
            diagnostics.append(diagnostic_from_exception(exc, stage=DiagnosticStage.LOWERING))

    return ExperimentSpecAnalysis(
        source_name=source_name,
        spec=spec,
        static_report=static_report,
        model_binding_report=model_binding_report,
        lowered=lowered,
        summary=summarize_experiment_spec(spec),
        diagnostics=tuple(diagnostics),
    )


def _failed(
    source_name: str | None,
    exc: BaseException,
    stage: DiagnosticStage,
) -> ExperimentSpecAnalysis:
    return ExperimentSpecAnalysis(
        source_name=source_name,
        spec=None,
        static_report=None,
        model_binding_report=None,
        lowered=None,
        summary=None,
        diagnostics=diagnostics_from_exception_collection(exc, stage=stage, source_name=source_name),
    )


def _enum_value(value: Any) -> str | None:
    if value is None:
        return None
    return str(getattr(value, "value", value))

