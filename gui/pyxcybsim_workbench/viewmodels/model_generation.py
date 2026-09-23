"""Qt-independent DTOs for `.modelspec` model-generation workflows."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .diagnostics import WorkbenchDiagnostic


class ModelGenerationActionStatus(StrEnum):
    """High-level outcome for a model-generation service call."""

    PLANNED = "planned"
    WRITTEN = "written"
    BLOCKED = "blocked"
    FAILED = "failed"


class GeneratedModelOutputStatus(StrEnum):
    """State of the derived Python model module."""

    MISSING = "missing"
    CURRENT = "current"
    STALE = "stale"
    OVERWRITE_REQUIRED = "overwrite_required"
    UNKNOWN = "unknown"


class ModelGenerationFailureKind(StrEnum):
    """Failure classification without replacing source diagnostics."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    WRONG_SUFFIX = "wrong_suffix"
    ANALYSIS = "analysis"
    CODEGEN = "codegen"
    PROTECTED_OUTPUT = "protected_output"
    WRITE = "write"
    INTERNAL = "internal"


@dataclass(frozen=True)
class ModelGenerationRequest:
    """Request to plan or write a generated model module from `.modelspec`.

    ``output_dir`` defaults to the directory of the `.modelspec`. ``project_root``
    is the active Workbench project; when given, the source and destination paths
    recorded in the generated header are relative to it.
    """

    path: Path | str
    output_dir: Path | str | None = None
    overwrite: bool = False
    project_root: Path | str | None = None


@dataclass(frozen=True)
class ModelGenerationPlan:
    """Plan for a generated Python model module without writing it."""

    source_path: Path
    generated_path: Path | None
    model_name: str | None
    model_kind: str | None
    output_status: GeneratedModelOutputStatus
    overwrite_required: bool = False
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    message: str = ""
    provenance: tuple[tuple[str, str], ...] = ()

    @property
    def ok(self) -> bool:
        """Whether generation can be attempted for this plan."""

        return self.generated_path is not None and not any(
            item.severity == "error" for item in self.diagnostics
        )


@dataclass(frozen=True)
class ModelGenerationResult:
    """Result of planning or writing a generated model module."""

    requested_path: Path
    status: ModelGenerationActionStatus
    plan: ModelGenerationPlan | None = None
    failure_kind: ModelGenerationFailureKind = ModelGenerationFailureKind.NONE
    message: str = ""
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        """Whether the service call completed as intended."""

        return self.status in {
            ModelGenerationActionStatus.PLANNED,
            ModelGenerationActionStatus.WRITTEN,
        }
