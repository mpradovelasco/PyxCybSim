"""Declarative experiment specifications, distinct from model specifications.

This package contains lightweight source-level declarations and diagnostics.
It does not define models or import experiment execution infrastructure.
"""

from __future__ import annotations

from .diagnostics import (
    DiagnosticSeverity,
    ExperimentSpecDiagnostic,
    ExperimentSpecError,
    ExperimentSpecParseError,
    ExperimentSpecValidationError,
    SourceLocation,
    SourceSpan,
)
from .execution import (
    ExperimentRunResult,
    ExperimentSpecExecutionError,
    prepare_experiment,
    run_experiment_spec,
    run_experiment_spec_file,
)
from .ir import (
    ArmDecl,
    CohortDecl,
    DatasetDecl,
    DoseEventDecl,
    DoseEventKind,
    ExecutionDecl,
    ExperimentEngine,
    ExperimentSpec,
    GridDecl,
    InitialStateDecl,
    InputOptionsDecl,
    ModelRefDecl,
    OutputDecl,
    OutputSourceKind,
    ParameterOverrideDecl,
    RegimenDecl,
    StudyDecl,
    TimeGridDecl,
    TimeGridKind,
    UnitContextDecl,
    VariableOutputDecl,
)
from .lowering import (
    ExperimentSpecLoweringError,
    LoweredDatasetSpec,
    LoweredExperiment,
    LoweredOutputSpec,
    lower_experiment_spec,
)
from .model_binding import (
    ModelBindingReport,
    ResolvedModelContract,
    raise_for_invalid_experiment_spec_model_bound,
    resolve_model_contract,
    validate_experiment_spec_model_bound,
)
from .parser import parse_experiment_spec, parse_experiment_spec_file
from .validator import ValidationReport, raise_for_invalid_experiment_spec, validate_experiment_spec

__all__ = [
    "ArmDecl",
    "CohortDecl",
    "DatasetDecl",
    "DiagnosticSeverity",
    "DoseEventDecl",
    "DoseEventKind",
    "ExecutionDecl",
    "ExperimentEngine",
    "ExperimentSpec",
    "ExperimentSpecDiagnostic",
    "ExperimentSpecError",
    "ExperimentSpecExecutionError",
    "ExperimentSpecLoweringError",
    "ExperimentSpecParseError",
    "ExperimentSpecValidationError",
    "GridDecl",
    "InitialStateDecl",
    "InputOptionsDecl",
    "ExperimentRunResult",
    "LoweredDatasetSpec",
    "LoweredExperiment",
    "LoweredOutputSpec",
    "ModelRefDecl",
    "ModelBindingReport",
    "OutputDecl",
    "OutputSourceKind",
    "ParameterOverrideDecl",
    "RegimenDecl",
    "ResolvedModelContract",
    "SourceLocation",
    "SourceSpan",
    "StudyDecl",
    "TimeGridDecl",
    "TimeGridKind",
    "UnitContextDecl",
    "VariableOutputDecl",
    "ValidationReport",
    "parse_experiment_spec",
    "parse_experiment_spec_file",
    "prepare_experiment",
    "lower_experiment_spec",
    "raise_for_invalid_experiment_spec_model_bound",
    "raise_for_invalid_experiment_spec",
    "resolve_model_contract",
    "run_experiment_spec",
    "run_experiment_spec_file",
    "validate_experiment_spec",
    "validate_experiment_spec_model_bound",
]
