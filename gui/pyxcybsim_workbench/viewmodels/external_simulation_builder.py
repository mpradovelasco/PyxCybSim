"""Qt-independent DTOs for external OM/FMU simulation-builder workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .diagnostics import WorkbenchDiagnostic
from .simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
    SimulationBuilderGenerationActionStatus,
    SimulationBuilderGenerationFailureKind,
)


class ExternalRuntimeEvidenceStatus(StrEnum):
    """Evidence level for external-runtime workflows."""

    FAKE_FIRST = "fake_first"
    PREFLIGHT_PLANNED = "preflight_planned"
    REAL_RUNTIME_REQUIRED = "real_runtime_required"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class ExternalVariablePreview:
    """One requested external variable as shown by the Workbench."""

    name: str
    alias: str | None = None
    unit: str | None = None
    role: str = "output"
    required: bool = True


@dataclass(frozen=True)
class ExternalRequestPreview:
    """Runtime-request preview without constructing or executing a backend."""

    builder_kind: str
    model_class: str | None = None
    fmu_path: Path | None = None
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    number_of_intervals: int | None = None
    output_times: tuple[float, ...] | None = None
    variables: tuple[ExternalVariablePreview, ...] = ()
    parameter_overrides: MappingProxyType[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )
    start_value_overrides: MappingProxyType[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )
    backend_options: MappingProxyType[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )
    evidence_status: ExternalRuntimeEvidenceStatus = ExternalRuntimeEvidenceStatus.FAKE_FIRST
    preflight_command: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.fmu_path is not None:
            object.__setattr__(self, "fmu_path", Path(self.fmu_path))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(item) for item in self.output_times))
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(
            self,
            "parameter_overrides",
            MappingProxyType(dict(self.parameter_overrides)),
        )
        object.__setattr__(
            self,
            "start_value_overrides",
            MappingProxyType(dict(self.start_value_overrides)),
        )
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "preflight_command", tuple(self.preflight_command))

    @property
    def output_names(self) -> tuple[str, ...]:
        """Return the user-facing output variable names."""

        return tuple(variable.alias or variable.name for variable in self.variables)


@dataclass(frozen=True)
class ExternalSimulationBuilderGenerationRequest:
    """Request to plan or write one external builder-generated Python script."""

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
class ExternalSimulationBuilderGenerationPlan:
    """Plan for a request-oriented script derived from an external builder source."""

    source_path: Path
    generated_path: Path | None
    builder_name: str | None = None
    builder_kind: str | None = None
    request_preview: ExternalRequestPreview | None = None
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
class ExternalSimulationBuilderGenerationResult:
    """Result returned by external builder planning or writing."""

    requested_path: Path
    status: SimulationBuilderGenerationActionStatus
    failure_kind: SimulationBuilderGenerationFailureKind = (
        SimulationBuilderGenerationFailureKind.NONE
    )
    message: str = ""
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    plan: ExternalSimulationBuilderGenerationPlan | None = None
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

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


@dataclass(frozen=True)
class ExternalSimulationBuilderWidgetPlan:
    """Qt-independent plan for one external builder widget surface."""

    builder_kind: str
    builder_name: str
    source_path: Path | None
    generated_path: Path | None
    json_text: str
    request_preview: ExternalRequestPreview | None = None
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    generation_result: ExternalSimulationBuilderGenerationResult | None = None
    generation_available: bool = False
    overwrite: bool = False
    status_label: str = "draft"

    def __post_init__(self) -> None:
        if self.source_path is not None:
            object.__setattr__(self, "source_path", Path(self.source_path))
        if self.generated_path is not None:
            object.__setattr__(self, "generated_path", Path(self.generated_path))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

    @property
    def ok(self) -> bool:
        """Whether the widget plan is structurally valid."""

        return not any(item.severity == "error" for item in self.diagnostics)
