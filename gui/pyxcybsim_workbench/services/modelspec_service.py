"""Non-Qt service wrappers for declarative model specifications."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.models_py.specs import (
    LinearModelSpec,
    ModelSpecParseError,
    NonlinearModelSpec,
    parse_model_spec,
    parse_model_spec_file,
)
from core.models_py.specs.lowering import (
    lower_linear_model_spec,
    lower_nonlinear_model_spec,
)
from core.models_py.specs.validator import (
    validate_linear_model_spec,
    validate_nonlinear_model_spec,
)

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
    diagnostic_from_raw,
)


@dataclass(frozen=True)
class ModelSpecSummary:
    """Small source-level summary for model workspace panels."""

    model_name: str
    model_kind: str
    version: str
    parameter_names: tuple[str, ...]
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    observable_names: tuple[str, ...]
    has_hybrid: bool = False


@dataclass(frozen=True)
class ModelSpecAnalysis:
    """Result of analyzing a model specification source."""

    source_name: str | None
    spec: LinearModelSpec | NonlinearModelSpec | None
    validation_report: Any | None
    lowered: Any | None
    summary: ModelSpecSummary | None
    diagnostics: tuple[WorkbenchDiagnostic, ...]

    @property
    def ok(self) -> bool:
        """Whether parse, validation, and requested lowering completed cleanly."""

        return self.spec is not None and not any(item.severity == "error" for item in self.diagnostics)


def analyze_model_spec_file(path: str | Path, *, lower: bool = True) -> ModelSpecAnalysis:
    """Analyze a `.modelspec` file without writing generated artifacts."""

    spec_path = Path(path)
    try:
        spec = parse_model_spec_file(spec_path)
    except ModelSpecParseError as exc:
        return _failed(str(spec_path), exc, DiagnosticStage.PARSE)
    except Exception as exc:  # pragma: no cover - defensive boundary
        return _failed(str(spec_path), exc, DiagnosticStage.INTERNAL)
    return _analyze_parsed_model_spec(spec, source_name=str(spec_path), lower=lower)


def analyze_model_spec_text(
    text: str,
    *,
    source_name: str | None = None,
    lower: bool = True,
) -> ModelSpecAnalysis:
    """Analyze `.modelspec` text without writing generated artifacts."""

    try:
        spec = parse_model_spec(text)
    except ModelSpecParseError as exc:
        return _failed(source_name, exc, DiagnosticStage.PARSE)
    except Exception as exc:  # pragma: no cover - defensive boundary
        return _failed(source_name, exc, DiagnosticStage.INTERNAL)
    return _analyze_parsed_model_spec(spec, source_name=source_name, lower=lower)


def summarize_model_spec(spec: LinearModelSpec | NonlinearModelSpec) -> ModelSpecSummary:
    """Return a stable summary from parsed model-spec IR."""

    if isinstance(spec, LinearModelSpec):
        return ModelSpecSummary(
            model_name=spec.model_name,
            model_kind="linear",
            version=spec.version,
            parameter_names=tuple(param.name for param in spec.parameters),
            state_names=spec.extended.state_names,
            input_names=spec.extended.input_names,
            observable_names=tuple(item.name for item in spec.extended.observables),
            has_hybrid=False,
        )
    return ModelSpecSummary(
        model_name=spec.model_name,
        model_kind="nonlinear",
        version=spec.version,
        parameter_names=tuple(param.name for param in spec.parameters),
        state_names=spec.state_names,
        input_names=spec.input_names,
        observable_names=tuple(item.name for item in spec.observables),
        has_hybrid=spec.hybrid is not None,
    )


def _analyze_parsed_model_spec(
    spec: LinearModelSpec | NonlinearModelSpec,
    *,
    source_name: str | None,
    lower: bool,
) -> ModelSpecAnalysis:
    diagnostics: list[WorkbenchDiagnostic] = []
    validation_report = None
    lowered = None
    try:
        validation_report = _validate_model_spec(spec)
        diagnostics.extend(
            diagnostic_from_raw(issue, stage=DiagnosticStage.VALIDATION)
            for issue in getattr(validation_report, "issues", ())
        )
    except Exception as exc:
        diagnostics.append(diagnostic_from_exception(exc, stage=DiagnosticStage.VALIDATION))

    if lower and not any(item.severity == "error" for item in diagnostics):
        try:
            lowered = _lower_model_spec(spec)
        except Exception as exc:
            diagnostics.append(diagnostic_from_exception(exc, stage=DiagnosticStage.LOWERING))

    return ModelSpecAnalysis(
        source_name=source_name,
        spec=spec,
        validation_report=validation_report,
        lowered=lowered,
        summary=summarize_model_spec(spec),
        diagnostics=tuple(diagnostics),
    )


def _validate_model_spec(spec: LinearModelSpec | NonlinearModelSpec) -> Any:
    if isinstance(spec, LinearModelSpec):
        return validate_linear_model_spec(spec, raise_on_error=False)
    return validate_nonlinear_model_spec(spec, raise_on_error=False)


def _lower_model_spec(spec: LinearModelSpec | NonlinearModelSpec) -> Any:
    if isinstance(spec, LinearModelSpec):
        return lower_linear_model_spec(spec, validate=True)
    return lower_nonlinear_model_spec(spec, validate=True)


def _failed(
    source_name: str | None,
    exc: BaseException,
    stage: DiagnosticStage,
) -> ModelSpecAnalysis:
    return ModelSpecAnalysis(
        source_name=source_name,
        spec=None,
        validation_report=None,
        lowered=None,
        summary=None,
        diagnostics=(diagnostic_from_exception(exc, stage=stage, source_name=source_name),),
    )

