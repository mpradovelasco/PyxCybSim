"""Construct declared population-summary artifacts from completed run outputs."""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from .datasets import ExperimentDatasetArtifact
from .diagnostics import ExperimentSpecError
from .lowering import LoweredSummarySpec
from .metrics import ExperimentMetricArtifact


class ExperimentSpecSummaryError(ExperimentSpecError):
    """Raised when declared population summaries cannot be constructed."""


@dataclass(frozen=True)
class ExperimentSummaryArtifact:
    """One executed population-summary table plus provenance metadata."""

    name: str
    kind: str
    data: Any
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


def build_experiment_summary_artifacts(
    summary_specs: Sequence[LoweredSummarySpec],
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
) -> Mapping[str, ExperimentSummaryArtifact]:
    """Compute declared summaries from already-built dataset and metric artifacts."""

    artifacts: dict[str, ExperimentSummaryArtifact] = {}
    for summary in summary_specs:
        if summary.source_kind == "dataset":
            artifacts[summary.name] = _build_dataset_summary(
                summary,
                dataset_artifacts,
            )
            continue
        if summary.source_kind == "metric":
            artifacts[summary.name] = _build_metric_summary(
                summary,
                metric_artifacts,
            )
            continue
        raise ExperimentSpecSummaryError(
            f"Summary {summary.name!r} has unsupported source kind {summary.source_kind!r}."
        )
    return MappingProxyType(artifacts)


def _build_dataset_summary(
    summary: LoweredSummarySpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> ExperimentSummaryArtifact:
    artifact = dataset_artifacts.get(summary.source_name)
    if artifact is None:
        raise ExperimentSpecSummaryError(
            f"Summary {summary.name!r} references dataset {summary.source_name!r}, "
            "but no built dataset artifact with that name exists."
        )
    if artifact.kind != "long" or "data" not in artifact.tables:
        raise ExperimentSpecSummaryError(
            f"Summary {summary.name!r} references dataset {summary.source_name!r} of "
            f"kind {artifact.kind!r}; expected an already built long dataset."
        )
    table = artifact.tables["data"]
    _require_columns(
        summary,
        table,
        ("VAR", summary.value_column, *summary.group_by),
        source_label=f"dataset {summary.source_name!r}",
    )
    filtered = table[table["VAR"] == summary.variable]
    result = _summary_table(summary, filtered, value_column=summary.value_column)
    return ExperimentSummaryArtifact(
        name=summary.name,
        kind="summary",
        data=result,
        metadata={
            "summary_name": summary.name,
            "source_kind": summary.source_kind,
            "source_name": summary.source_name,
            "variable": summary.variable,
            "value_column": summary.value_column,
            "group_by": summary.group_by,
            "statistics": summary.statistics,
        },
    )


def _build_metric_summary(
    summary: LoweredSummarySpec,
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
) -> ExperimentSummaryArtifact:
    artifact = metric_artifacts.get(summary.source_name)
    if artifact is None:
        raise ExperimentSpecSummaryError(
            f"Summary {summary.name!r} references metric {summary.source_name!r}, "
            "but no built metric artifact with that name exists."
        )
    table = artifact.data
    _require_columns(
        summary,
        table,
        ("value", *summary.group_by),
        source_label=f"metric {summary.source_name!r}",
    )
    result = _summary_table(summary, table, value_column="value")
    return ExperimentSummaryArtifact(
        name=summary.name,
        kind="summary",
        data=result,
        metadata={
            "summary_name": summary.name,
            "source_kind": summary.source_kind,
            "source_name": summary.source_name,
            "value_column": "value",
            "group_by": summary.group_by,
            "statistics": summary.statistics,
        },
    )


def _require_columns(
    summary: LoweredSummarySpec,
    table: Any,
    columns: Sequence[str | None],
    *,
    source_label: str,
) -> None:
    missing = tuple(column for column in columns if column and column not in table.columns)
    if missing:
        raise ExperimentSpecSummaryError(
            f"Summary {summary.name!r} on {source_label} requires missing column(s): "
            f"{', '.join(missing)}."
        )


def _summary_table(summary: LoweredSummarySpec, table: Any, *, value_column: str) -> Any:
    pandas = importlib.import_module("pandas")
    rows: list[dict[str, Any]] = []
    for group_values, group_table in _iter_groups(table, summary.group_by):
        values = pandas.to_numeric(group_table[value_column], errors="coerce")
        finite = values[values.map(lambda value: math.isfinite(float(value)))]
        row = dict(group_values)
        row.update(_summary_statistics(finite, summary.statistics))
        rows.append(row)
    columns = [*summary.group_by, *summary.statistics]
    return pandas.DataFrame.from_records(rows, columns=columns)


def _iter_groups(table: Any, group_by: tuple[str, ...]) -> tuple[tuple[dict[str, Any], Any], ...]:
    grouped = table.groupby(list(group_by), sort=False, dropna=False)
    groups: list[tuple[dict[str, Any], Any]] = []
    for key, group in grouped:
        key_values = key if isinstance(key, tuple) else (key,)
        groups.append((dict(zip(group_by, key_values, strict=True)), group))
    return tuple(groups)


def _summary_statistics(values: Any, statistics: tuple[str, ...]) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    for statistic in statistics:
        if statistic == "n":
            stats[statistic] = int(values.count())
        elif statistic == "mean":
            stats[statistic] = float(values.mean()) if values.count() else math.nan
        elif statistic == "sd":
            stats[statistic] = float(values.std()) if values.count() else math.nan
        elif statistic == "median":
            stats[statistic] = float(values.median()) if values.count() else math.nan
        elif statistic == "p05":
            stats[statistic] = float(values.quantile(0.05)) if values.count() else math.nan
        elif statistic == "p95":
            stats[statistic] = float(values.quantile(0.95)) if values.count() else math.nan
        else:
            raise ExperimentSpecSummaryError(
                f"Unsupported summary statistic {statistic!r} reached execution."
            )
    return stats


__all__ = [
    "ExperimentSpecSummaryError",
    "ExperimentSummaryArtifact",
    "build_experiment_summary_artifacts",
]
