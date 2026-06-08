"""Diagnostics for declarative experiment specifications."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class SourceLocation:
    """One-based position in an experiment specification source."""

    line: int
    column: int = 1
    source_name: str | None = None


@dataclass(frozen=True)
class SourceSpan:
    """Source range associated with a diagnostic."""

    start: SourceLocation
    end: SourceLocation | None = None


class DiagnosticSeverity(StrEnum):
    """Severity of an experiment specification diagnostic."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class ExperimentSpecDiagnostic:
    """A source-aware issue reported by a later processing stage."""

    severity: DiagnosticSeverity
    message: str
    span: SourceSpan | None = None
    section: str | None = None
    hint: str | None = None


class ExperimentSpecError(ValueError):
    """Base exception for declarative experiment specification failures."""

    def __init__(
        self,
        message: str,
        *,
        diagnostic: ExperimentSpecDiagnostic | None = None,
        diagnostics: tuple[ExperimentSpecDiagnostic, ...] = (),
    ) -> None:
        self.message = message
        self.diagnostics = diagnostics or (() if diagnostic is None else (diagnostic,))
        self.diagnostic = diagnostic or (self.diagnostics[0] if self.diagnostics else None)
        super().__init__(message)


class ExperimentSpecParseError(ExperimentSpecError):
    """Raised when an experiment specification cannot be parsed."""


class ExperimentSpecValidationError(ExperimentSpecError):
    """Raised when an experiment specification is invalid."""


__all__ = [
    "DiagnosticSeverity",
    "ExperimentSpecDiagnostic",
    "ExperimentSpecError",
    "ExperimentSpecParseError",
    "ExperimentSpecValidationError",
    "SourceLocation",
    "SourceSpan",
]
