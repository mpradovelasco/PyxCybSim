"""Qt-independent DTOs for `.experimentspec` generation workflows."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .diagnostics import WorkbenchDiagnostic


class ExperimentGenerationActionStatus(StrEnum):
    """High-level outcome for experiment-generation service calls."""

    PLANNED = "planned"
    WRITTEN = "written"
    BLOCKED = "blocked"
    FAILED = "failed"


class GeneratedExperimentArtifactStatus(StrEnum):
    """State of a derived experiment runner or notebook artifact."""

    MISSING = "missing"
    CURRENT = "current"
    STALE = "stale"
    OVERWRITE_REQUIRED = "overwrite_required"
    UNKNOWN = "unknown"


class ExperimentGenerationFailureKind(StrEnum):
    """Failure classification without replacing source diagnostics."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    WRONG_SUFFIX = "wrong_suffix"
    ANALYSIS = "analysis"
    INCOMPATIBLE_SOURCE = "incompatible_source"
    CODEGEN = "codegen"
    PROTECTED_OUTPUT = "protected_output"
    WRITE = "write"
    INTERNAL = "internal"


class ExperimentRunnerKind(StrEnum):
    """Runner script generation route."""

    STANDARD = "standard"
    EXTERNAL_REAL_DRIVER = "external_real_driver"


class ExperimentNotebookMode(StrEnum):
    """Notebook scaffold generation mode."""

    INTERNAL = "internal"
    EXTERNAL_REAL = "external-real"


@dataclass(frozen=True)
class ExperimentGenerationRequest:
    """Request to plan or write a generated experiment runner/driver."""

    path: Path | str
    output_dir: Path | str | None = None
    output_path: Path | str | None = None
    overwrite: bool = False
    include_lowering: bool = False
    runner_kind: ExperimentRunnerKind = ExperimentRunnerKind.STANDARD
    backend: str = "auto"
    build_dataset: bool = True
    build_exports: bool = False
    driver_name: str | None = None


@dataclass(frozen=True)
class ExperimentNotebookGenerationRequest:
    """Request to plan or write a notebook scaffold from a generated runner."""

    runner_path: Path | str
    output_path: Path | str | None = None
    overwrite: bool = False
    mode: ExperimentNotebookMode = ExperimentNotebookMode.INTERNAL


@dataclass(frozen=True)
class ExperimentGenerationPlan:
    """Plan for a generated runner, external driver, or notebook."""

    source_path: Path
    generated_path: Path | None
    artifact_kind: str
    experiment_name: str | None = None
    experiment_kind: str | None = None
    generation_mode: str | None = None
    output_status: GeneratedExperimentArtifactStatus = GeneratedExperimentArtifactStatus.UNKNOWN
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
class ExperimentGenerationResult:
    """Result of planning or writing a generated experiment artifact."""

    requested_path: Path
    status: ExperimentGenerationActionStatus
    plan: ExperimentGenerationPlan | None = None
    failure_kind: ExperimentGenerationFailureKind = ExperimentGenerationFailureKind.NONE
    message: str = ""
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        """Whether the service call completed as intended."""

        return self.status in {
            ExperimentGenerationActionStatus.PLANNED,
            ExperimentGenerationActionStatus.WRITTEN,
        }
