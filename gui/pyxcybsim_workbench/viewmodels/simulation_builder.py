"""Qt-independent viewmodels for simulation-builder workflows."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .diagnostics import WorkbenchDiagnostic


class GenerationArtifactRole(StrEnum):
    """Derived artifact roles planned from a simulation-builder source."""

    PYTHON_SCRIPT = "python_script"
    NOTEBOOK = "notebook"


@dataclass(frozen=True)
class SimulationBuilderSummary:
    """Compact summary for future builder panels."""

    name: str
    builder_kind: str
    schema_version: str
    model_label: str | None
    python_path: str
    notebook_path: str | None
    output_names: tuple[str, ...]
    dataset_count: int


@dataclass(frozen=True)
class SimulationBuilderAnalysis:
    """Result of parsing and structurally validating a builder source."""

    source_name: str | None
    spec: Any | None
    summary: SimulationBuilderSummary | None
    diagnostics: tuple[WorkbenchDiagnostic, ...]

    @property
    def ok(self) -> bool:
        """Whether the builder source has no error diagnostics."""

        return self.spec is not None and not any(item.severity == "error" for item in self.diagnostics)


@dataclass(frozen=True)
class GenerationArtifactPlan:
    """One planned generated artifact path without writing the artifact."""

    role: GenerationArtifactRole
    path: Path
    source_path: Path | None
    generated: bool = True
    required: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))
        if self.source_path is not None:
            object.__setattr__(self, "source_path", Path(self.source_path))


@dataclass(frozen=True)
class ScriptGenerationPlan:
    """Deterministic plan for future script/notebook generation."""

    builder_name: str
    builder_kind: str
    schema_version: str
    source_path: Path | None
    artifacts: tuple[GenerationArtifactPlan, ...]
    provenance: dict[str, Any]

    def __post_init__(self) -> None:
        if self.source_path is not None:
            object.__setattr__(self, "source_path", Path(self.source_path))
        object.__setattr__(self, "artifacts", tuple(self.artifacts))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def python_artifact(self) -> GenerationArtifactPlan:
        """Return the required Python script artifact plan."""

        for artifact in self.artifacts:
            if artifact.role is GenerationArtifactRole.PYTHON_SCRIPT:
                return artifact
        raise LookupError("ScriptGenerationPlan has no Python script artifact.")

    @property
    def notebook_artifact(self) -> GenerationArtifactPlan | None:
        """Return the optional notebook artifact plan when requested."""

        for artifact in self.artifacts:
            if artifact.role is GenerationArtifactRole.NOTEBOOK:
                return artifact
        return None
