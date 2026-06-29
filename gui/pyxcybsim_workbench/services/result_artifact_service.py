"""Describe in-memory experiment run artifacts without recomputing them."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..viewmodels.results import (
    ExperimentResultArtifactIndex,
    ExperimentResultSummary,
    ResultArtifactSummary,
    ResultTableSummary,
)


def describe_table_artifact_table(table: Any, *, key: str = "data") -> ResultTableSummary:
    """Return safe metadata for a table-like object."""

    shape = _shape_tuple(getattr(table, "shape", None))
    columns = _column_names(table)
    row_count = _row_count(table, shape=shape)
    return ResultTableSummary(
        key=key,
        row_count=row_count,
        column_names=columns,
        shape=shape,
        numeric_column_names=_numeric_column_names(table, columns=columns),
    )


def index_experiment_result_artifacts(result: Any) -> ExperimentResultArtifactIndex:
    """Index dataset, metric, and summary artifacts returned by core execution."""

    return ExperimentResultArtifactIndex(
        dataset_artifacts=tuple(
            _dataset_artifact_summary(name, artifact)
            for name, artifact in getattr(result, "dataset_artifacts", {}).items()
        ),
        metric_artifacts=tuple(
            _single_table_artifact_summary("metric", name, artifact, table_key="data")
            for name, artifact in getattr(result, "metric_artifacts", {}).items()
        ),
        summary_artifacts=tuple(
            _single_table_artifact_summary("summary", name, artifact, table_key="data")
            for name, artifact in getattr(result, "summary_artifacts", {}).items()
        ),
    )


def summarize_experiment_run_result(
    result: Any,
    *,
    source_path: str | Path | None = None,
) -> ExperimentResultSummary:
    """Create monitor-ready metadata from a core `ExperimentRunResult`."""

    artifact_index = index_experiment_result_artifacts(result)
    provenance = getattr(result, "provenance", {})
    return ExperimentResultSummary(
        experiment_name=getattr(getattr(result, "spec", None), "name", ""),
        source_path=None if source_path is None else Path(source_path),
        execution_backend=_mapping_get(provenance, "execution_backend"),
        outcome_count=len(getattr(result, "outcomes", ())),
        materialized_case_count=len(getattr(result, "materialized_cases", ())),
        dataset_names=tuple(getattr(result, "datasets", {}).keys()),
        metric_names=tuple(getattr(result, "metrics", {}).keys()),
        summary_names=tuple(getattr(result, "summary_artifacts", {}).keys()),
        provenance_keys=tuple(str(key) for key in getattr(provenance, "keys", lambda: ())()),
        artifact_index=artifact_index,
    )


def _dataset_artifact_summary(name: str, artifact: Any) -> ResultArtifactSummary:
    tables = getattr(artifact, "tables", {})
    provenance = getattr(artifact, "provenance", {})
    return ResultArtifactSummary(
        category="dataset",
        name=str(getattr(artifact, "name", name)),
        kind=str(getattr(artifact, "kind", "")),
        tables=tuple(
            describe_table_artifact_table(table, key=str(key))
            for key, table in tables.items()
        ),
        metadata_keys=tuple(str(key) for key in getattr(provenance, "keys", lambda: ())()),
    )


def _single_table_artifact_summary(
    category: str,
    name: str,
    artifact: Any,
    *,
    table_key: str,
) -> ResultArtifactSummary:
    metadata = getattr(artifact, "metadata", {})
    return ResultArtifactSummary(
        category=category,
        name=str(getattr(artifact, "name", name)),
        kind=str(getattr(artifact, "kind", "")),
        tables=(describe_table_artifact_table(getattr(artifact, table_key), key=table_key),),
        metadata_keys=tuple(str(key) for key in getattr(metadata, "keys", lambda: ())()),
    )


def _column_names(table: Any) -> tuple[str, ...]:
    columns = getattr(table, "columns", None)
    if columns is not None:
        return tuple(str(column) for column in columns)
    if isinstance(table, Mapping):
        return tuple(str(key) for key in table)
    return ()


def _shape_tuple(shape: Any) -> tuple[int, ...] | None:
    if shape is None:
        return None
    try:
        return tuple(int(item) for item in shape)
    except TypeError:
        return None


def _row_count(table: Any, *, shape: tuple[int, ...] | None) -> int | None:
    if shape:
        return shape[0]
    try:
        return len(table)
    except TypeError:
        return None


def _numeric_column_names(table: Any, *, columns: tuple[str, ...]) -> tuple[str, ...]:
    dtypes = getattr(table, "dtypes", None)
    if dtypes is not None:
        numeric: list[str] = []
        for column in columns:
            dtype = dtypes.get(column) if hasattr(dtypes, "get") else None
            if dtype is not None and _dtype_is_numeric(dtype):
                numeric.append(column)
        return tuple(numeric)
    if isinstance(table, Mapping):
        return tuple(
            column
            for column in columns
            if _mapping_values_are_numeric(table.get(column))
        )
    return ()


def _dtype_is_numeric(dtype: Any) -> bool:
    text = str(dtype).lower()
    return any(token in text for token in ("int", "float", "double"))


def _mapping_values_are_numeric(values: Any) -> bool:
    if values is None or isinstance(values, str | bytes | bytearray):
        return False
    try:
        iterator = iter(values)
    except TypeError:
        return False
    seen = False
    for value in iterator:
        if value is None:
            continue
        try:
            float(value)
        except (TypeError, ValueError):
            return False
        seen = True
    return seen


def _mapping_get(mapping: Any, key: str) -> str | None:
    if not hasattr(mapping, "get"):
        return None
    value = mapping.get(key)
    return None if value is None else str(value)
