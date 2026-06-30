"""Describe in-memory experiment run artifacts without recomputing them."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..viewmodels.results import (
    ExperimentResultArtifactIndex,
    ExperimentResultSummary,
    ResultArtifactSummary,
    ResultTableSummary,
)


@dataclass(frozen=True)
class ResultArtifactExport:
    """Result of explicitly exporting already-materialized run artifacts."""

    ok: bool
    output_dir: Path
    written_paths: tuple[Path, ...] = ()
    message: str = ""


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


def write_experiment_result_artifacts(
    result: Any,
    *,
    output_dir: str | Path,
) -> ResultArtifactExport:
    """Write already-materialized result artifacts for user inspection."""

    target_dir = Path(output_dir)
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return ResultArtifactExport(False, target_dir, message=f"Could not create export folder: {exc}")

    written: list[Path] = []
    for category, artifacts in (
        ("dataset", getattr(result, "dataset_artifacts", {})),
        ("metric", getattr(result, "metric_artifacts", {})),
        ("summary", getattr(result, "summary_artifacts", {})),
    ):
        for name, artifact in artifacts.items():
            written.extend(_write_single_artifact(target_dir, category, str(name), artifact))

    manifest = target_dir / "manifest.json"
    summary = summarize_experiment_run_result(result)
    manifest.write_text(
        json.dumps(
            {
                "experiment_name": summary.experiment_name,
                "execution_backend": summary.execution_backend,
                "outcome_count": summary.outcome_count,
                "materialized_case_count": summary.materialized_case_count,
                "dataset_names": summary.dataset_names,
                "metric_names": summary.metric_names,
                "summary_names": summary.summary_names,
                "provenance_keys": summary.provenance_keys,
                "written_paths": [str(path) for path in written],
                "storage_policy": "exported_on_explicit_user_action",
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    written.append(manifest)
    return ResultArtifactExport(
        True,
        target_dir,
        tuple(written),
        f"Exported {len(written)} result artifact file(s) to {target_dir}.",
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


def _write_single_artifact(
    output_dir: Path,
    category: str,
    name: str,
    artifact: Any,
) -> list[Path]:
    written: list[Path] = []
    tables = getattr(artifact, "tables", None)
    if isinstance(tables, Mapping):
        for key, table in tables.items():
            written.append(_write_table(output_dir, category, name, str(key), table))
        return written
    data = getattr(artifact, "data", None)
    if data is not None:
        written.append(_write_table(output_dir, category, name, "data", data))
        return written
    table = getattr(artifact, "table", None)
    if table is not None:
        written.append(_write_table(output_dir, category, name, "table", table))
        return written
    payload_path = output_dir / f"{_safe_name(category)}__{_safe_name(name)}.txt"
    payload_path.write_text(str(artifact), encoding="utf-8")
    written.append(payload_path)
    return written


def _write_table(output_dir: Path, category: str, name: str, key: str, table: Any) -> Path:
    base = output_dir / f"{_safe_name(category)}__{_safe_name(name)}__{_safe_name(key)}"
    if hasattr(table, "to_csv"):
        path = base.with_suffix(".csv")
        table.to_csv(path, index=False)
        return path
    path = base.with_suffix(".json")
    try:
        payload = table.to_dict(orient="records") if hasattr(table, "to_dict") else table
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    except TypeError:
        path = base.with_suffix(".txt")
        path.write_text(str(table), encoding="utf-8")
    return path


def _safe_name(value: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in value.strip())
    return cleaned or "artifact"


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
