"""Qt-independent DTOs for internal simulation-builder script generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .diagnostics import WorkbenchDiagnostic


class SimulationBuilderGenerationActionStatus(StrEnum):
    """High-level status for a generation request."""

    PLANNED = "planned"
    WRITTEN = "written"
    BLOCKED = "blocked"
    FAILED = "failed"


class GeneratedSimulationBuilderArtifactStatus(StrEnum):
    """Filesystem status for a generated builder script."""

    MISSING = "missing"
    CURRENT = "current"
    STALE = "stale"
    OVERWRITE_REQUIRED = "overwrite_required"
    UNKNOWN = "unknown"


class SimulationBuilderGenerationFailureKind(StrEnum):
    """Stable failure classification for UI and logs."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    WRONG_SUFFIX = "wrong_suffix"
    ANALYSIS = "analysis"
    INCOMPATIBLE_SOURCE = "incompatible_source"
    CODEGEN = "codegen"
    PROTECTED_OUTPUT = "protected_output"
    WRITE = "write"
    INTERNAL = "internal"


@dataclass(frozen=True)
class SimulationBuilderGenerationRequest:
    """Request to plan or write one internal builder-generated Python script."""

    path: Path
    project_root: Path | None = None
    output_path: Path | None = None
    overwrite: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))
        if self.project_root is not None:
            object.__setattr__(self, "project_root", Path(self.project_root))
        if self.output_path is not None:
            object.__setattr__(self, "output_path", Path(self.output_path))


@dataclass(frozen=True)
class SimulationBuilderGenerationPlan:
    """Plan for a generated script derived from a builder JSON source."""

    source_path: Path
    generated_path: Path | None
    builder_name: str | None = None
    builder_kind: str | None = None
    output_status: GeneratedSimulationBuilderArtifactStatus = (
        GeneratedSimulationBuilderArtifactStatus.UNKNOWN
    )
    overwrite_required: bool = False
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    message: str = ""
    provenance: tuple[tuple[str, str], ...] = ()
    script_preview: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_path", Path(self.source_path))
        if self.generated_path is not None:
            object.__setattr__(self, "generated_path", Path(self.generated_path))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", tuple(self.provenance))

    @property
    def provenance_mapping(self) -> MappingProxyType[str, str]:
        """Return provenance as a read-only mapping."""

        return MappingProxyType(dict(self.provenance))


@dataclass(frozen=True)
class SimulationBuilderGenerationResult:
    """Result returned by builder generation planning or writing."""

    requested_path: Path
    status: SimulationBuilderGenerationActionStatus
    failure_kind: SimulationBuilderGenerationFailureKind = (
        SimulationBuilderGenerationFailureKind.NONE
    )
    message: str = ""
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    plan: SimulationBuilderGenerationPlan | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "requested_path", Path(self.requested_path))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def ok(self) -> bool:
        """Whether the request completed without an error status."""

        return self.status in {
            SimulationBuilderGenerationActionStatus.PLANNED,
            SimulationBuilderGenerationActionStatus.WRITTEN,
        }
