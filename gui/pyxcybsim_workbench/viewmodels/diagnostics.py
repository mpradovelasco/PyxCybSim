"""Qt-independent diagnostic DTOs for Workbench services."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class DiagnosticStage(StrEnum):
    """Pipeline stage that produced a diagnostic."""

    PARSE = "parse"
    VALIDATION = "validation"
    MODEL_BINDING = "model_binding"
    LOWERING = "lowering"
    CODEGEN = "codegen"
    WRITE = "write"
    EXECUTION = "execution"
    INTERNAL = "internal"


@dataclass(frozen=True)
class WorkbenchDiagnostic:
    """Normalized diagnostic that preserves source information when available."""

    severity: str
    message: str
    stage: DiagnosticStage
    section: str | None = None
    code: str | None = None
    hint: str | None = None
    source_name: str | None = None
    line: int | None = None
    column: int | None = None
    raw_type: str | None = None

    @property
    def has_line(self) -> bool:
        """Whether a one-based line number was reported by the source layer."""

        return self.line is not None

    @property
    def has_column(self) -> bool:
        """Whether a one-based column number was reported by the source layer."""

        return self.column is not None


def diagnostic_from_exception(
    exc: BaseException,
    *,
    stage: DiagnosticStage,
    severity: str = "error",
    source_name: str | None = None,
) -> WorkbenchDiagnostic:
    """Normalize an exception without inventing source positions."""

    return WorkbenchDiagnostic(
        severity=severity,
        message=str(exc),
        stage=stage,
        section=getattr(exc, "section", None),
        source_name=source_name,
        line=getattr(exc, "line", None),
        raw_type=type(exc).__name__,
    )


def diagnostics_from_exception_collection(
    exc: BaseException,
    *,
    stage: DiagnosticStage,
    source_name: str | None = None,
) -> tuple[WorkbenchDiagnostic, ...]:
    """Normalize exceptions that may carry a ``diagnostics`` collection."""

    raw_items = getattr(exc, "diagnostics", None)
    if raw_items:
        return tuple(diagnostic_from_raw(item, stage=stage) for item in raw_items)
    return (diagnostic_from_exception(exc, stage=stage, source_name=source_name),)


def diagnostic_from_raw(raw: Any, *, stage: DiagnosticStage) -> WorkbenchDiagnostic:
    """Normalize project diagnostic objects by attribute convention."""

    span = getattr(raw, "span", None)
    start = None if span is None else getattr(span, "start", None)
    severity = getattr(raw, "severity", "error")
    severity_value = getattr(severity, "value", severity)
    return WorkbenchDiagnostic(
        severity=str(severity_value),
        message=str(getattr(raw, "message", raw)),
        stage=stage,
        section=getattr(raw, "section", None),
        code=getattr(raw, "code", None),
        hint=getattr(raw, "hint", None),
        source_name=None if start is None else getattr(start, "source_name", None),
        line=None if start is None else getattr(start, "line", None),
        column=None if start is None else getattr(start, "column", None),
        raw_type=type(raw).__name__,
    )
