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
    "ExperimentSpecParseError",
    "ExperimentSpecValidationError",
    "GridDecl",
    "InitialStateDecl",
    "InputOptionsDecl",
    "ModelRefDecl",
    "OutputDecl",
    "OutputSourceKind",
    "ParameterOverrideDecl",
    "RegimenDecl",
    "SourceLocation",
    "SourceSpan",
    "StudyDecl",
    "TimeGridDecl",
    "TimeGridKind",
    "UnitContextDecl",
    "VariableOutputDecl",
]
