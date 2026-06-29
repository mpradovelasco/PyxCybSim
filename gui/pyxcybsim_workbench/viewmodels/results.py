"""Qt-independent result artifact DTOs for Workbench Monitor views."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ResultTableSummary:
    """Lightweight metadata for one table-like object."""

    key: str
    row_count: int | None
    column_names: tuple[str, ...]
    shape: tuple[int, ...] | None = None
    numeric_column_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResultArtifactSummary:
    """Summary of an already-built result artifact."""

    category: str
    name: str
    kind: str
    tables: tuple[ResultTableSummary, ...]
    metadata_keys: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExperimentResultArtifactIndex:
    """Index of dataset, metric, and summary artifacts returned by core APIs."""

    dataset_artifacts: tuple[ResultArtifactSummary, ...] = ()
    metric_artifacts: tuple[ResultArtifactSummary, ...] = ()
    summary_artifacts: tuple[ResultArtifactSummary, ...] = ()

    @property
    def all_artifacts(self) -> tuple[ResultArtifactSummary, ...]:
        """Return every artifact in monitor display order."""

        return self.dataset_artifacts + self.metric_artifacts + self.summary_artifacts


@dataclass(frozen=True)
class ExperimentResultSummary:
    """Monitor-ready metadata for an executed internal experiment."""

    experiment_name: str
    source_path: Path | None
    execution_backend: str | None
    outcome_count: int
    materialized_case_count: int
    dataset_names: tuple[str, ...]
    metric_names: tuple[str, ...]
    summary_names: tuple[str, ...]
    provenance_keys: tuple[str, ...]
    artifact_index: ExperimentResultArtifactIndex
