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
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResultArtifactTableData:
    """Small, display-ready table extracted from an already-materialized artifact."""

    category: str
    artifact_name: str
    table_key: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    truncated: bool = False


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
        outcome_count=getattr(result, "outcome_count", len(getattr(result, "outcomes", ()))),
        materialized_case_count=getattr(result, "materialized_case_count", len(getattr(result, "materialized_cases", ()))),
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
    table_format: str = "csv",
    dataset_format: str | None = None,
    metric_format: str | None = None,
    summary_format: str | None = None,
) -> ResultArtifactExport:
    """Write already-materialized result artifacts for user inspection."""

    target_dir = Path(output_dir)
    fallback_format = _normalize_table_format(table_format)
    formats = {
        "dataset": _normalize_table_format(dataset_format or fallback_format),
        "metric": _normalize_table_format(metric_format or fallback_format),
        "summary": _normalize_table_format(summary_format or fallback_format),
    }
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return ResultArtifactExport(False, target_dir, message=f"Could not create export folder: {exc}")

    written: list[Path] = []
    warnings: list[str] = []
    for category, artifacts in (
        ("dataset", getattr(result, "dataset_artifacts", {})),
        ("metric", getattr(result, "metric_artifacts", {})),
        ("summary", getattr(result, "summary_artifacts", {})),
    ):
        for name, artifact in artifacts.items():
            for path, warning in _write_single_artifact(
                target_dir,
                category,
                str(name),
                artifact,
                table_format=formats[category],
            ):
                written.append(path)
                if warning:
                    warnings.append(warning)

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
                "table_formats": formats,
                "warnings": warnings,
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    written.append(manifest)
    return ResultArtifactExport(
        not warnings,
        target_dir,
        tuple(written),
        (
            f"Exported {len(written)} result artifact file(s) to {target_dir}."
            if not warnings
            else f"Exported with {len(warnings)} warning(s) to {target_dir}."
        ),
        tuple(warnings),
    )


def extract_experiment_result_tables(
    result: Any,
    *,
    max_rows: int = 500,
) -> tuple[ResultArtifactTableData, ...]:
    """Extract display-ready rows from already-materialized result artifacts."""

    tables: list[ResultArtifactTableData] = []
    for category, artifacts in (
        ("dataset", getattr(result, "dataset_artifacts", {})),
        ("metric", getattr(result, "metric_artifacts", {})),
        ("summary", getattr(result, "summary_artifacts", {})),
    ):
        for name, artifact in artifacts.items():
            for table_key, table in _iter_artifact_tables(artifact):
                columns, rows, truncated = _table_preview_rows(table, max_rows=max_rows)
                tables.append(
                    ResultArtifactTableData(
                        category=category,
                        artifact_name=str(name),
                        table_key=str(table_key),
                        columns=columns,
                        rows=rows,
                        truncated=truncated,
                    )
                )
    return tuple(tables)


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
    *,
    table_format: str,
) -> list[tuple[Path, str | None]]:
    written: list[tuple[Path, str | None]] = []
    artifact_tables = tuple(_iter_artifact_tables(artifact))
    if artifact_tables:
        for key, table in artifact_tables:
            written.append(
                _write_table(
                    output_dir,
                    category,
                    name,
                    str(key),
                    table,
                    table_format=table_format,
                )
            )
        return written
    payload_path = output_dir / f"{_safe_name(category)}__{_safe_name(name)}.txt"
    payload_path.write_text(str(artifact), encoding="utf-8")
    written.append((payload_path, None))
    return written


def _write_table(
    output_dir: Path,
    category: str,
    name: str,
    key: str,
    table: Any,
    *,
    table_format: str,
) -> tuple[Path, str | None]:
    base = output_dir / f"{_safe_name(category)}__{_safe_name(name)}__{_safe_name(key)}"
    if table_format == "csv" and hasattr(table, "to_csv"):
        path = base.with_suffix(".csv")
        table.to_csv(path, index=False)
        return path, None
    if table_format == "csv":
        path = base.with_suffix(".csv")
        _table_to_dataframe(table).to_csv(path, index=False)
        return path, None
    if table_format == "xlsx":
        path = base.with_suffix(".xlsx")
        try:
            _table_to_dataframe(table).to_excel(path, index=False)
        except Exception as exc:  # pragma: no cover - depends on optional Excel engine
            fallback = base.with_suffix(".json")
            fallback = _write_json_table(fallback, table)
            return fallback, f"XLSX export fallback for {name}:{key}: {exc}"
        return path, None
    if table_format == "mat":
        path = base.with_suffix(".mat")
        try:
            _write_mat_table(path, table)
        except Exception as exc:  # pragma: no cover - defensive optional scipy boundary
            fallback = base.with_suffix(".json")
            fallback = _write_json_table(fallback, table)
            return fallback, f"MAT export fallback for {name}:{key}: {exc}"
        return path, None
    path = base.with_suffix(".json")
    path = _write_json_table(path, table)
    return path, None


def _write_json_table(path: Path, table: Any) -> Path:
    try:
        payload = table.to_dict(orient="records") if hasattr(table, "to_dict") else table
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        return path
    except TypeError:
        fallback = path.with_suffix(".txt")
        fallback.write_text(str(table), encoding="utf-8")
        return fallback


def _table_to_dataframe(table: Any) -> Any:
    import pandas as pd

    if hasattr(table, "to_csv") and hasattr(table, "columns"):
        return table
    records = _table_records(table)
    columns = _columns_from_records(records, table)
    return pd.DataFrame((dict(record) for record in records), columns=list(columns))


def _write_mat_table(path: Path, table: Any) -> None:
    from scipy.io import savemat

    records = _table_records(table)
    columns = _columns_from_records(records, table)
    payload: dict[str, list[Any]] = { _mat_key(column): [] for column in columns }
    for record in records:
        for column in columns:
            payload[_mat_key(column)].append(record.get(column))
    savemat(path, payload)


def _normalize_table_format(value: str | None) -> str:
    text = str(value or "csv").lower().strip()
    if text in {"csv", "json", "xlsx", "mat"}:
        return text
    return "csv"


def _mat_key(value: str) -> str:
    cleaned = "".join(char if char.isalnum() else "_" for char in str(value).strip())
    if not cleaned:
        return "value"
    if cleaned[0].isdigit():
        cleaned = f"v_{cleaned}"
    return cleaned


def _iter_artifact_tables(artifact: Any) -> tuple[tuple[str, Any], ...]:
    tables = getattr(artifact, "tables", None)
    if isinstance(tables, Mapping):
        return tuple((str(key), table) for key, table in tables.items())
    data = getattr(artifact, "data", None)
    if data is not None:
        return (("data", data),)
    table = getattr(artifact, "table", None)
    if table is not None:
        return (("table", table),)
    if isinstance(artifact, Mapping):
        return (("data", artifact),)
    if isinstance(artifact, list | tuple):
        return (("data", artifact),)
    return ()


def _table_preview_rows(
    table: Any,
    *,
    max_rows: int,
) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...], bool]:
    records = _table_records(table)
    columns = _columns_from_records(records, table)
    rows: list[tuple[str, ...]] = []
    truncated = False
    for index, record in enumerate(records):
        if index >= max_rows:
            truncated = True
            break
        rows.append(tuple("" if record.get(column) is None else str(record.get(column)) for column in columns))
    return columns, tuple(rows), truncated


def _table_records(table: Any) -> tuple[Mapping[str, Any], ...]:
    if hasattr(table, "to_dict"):
        try:
            records = table.to_dict(orient="records")
            if isinstance(records, list):
                return tuple(record for record in records if isinstance(record, Mapping))
        except TypeError:
            pass
    if isinstance(table, Mapping):
        if _mapping_is_columnar(table):
            keys = tuple(str(key) for key in table)
            values = tuple(tuple(table[key]) for key in table)
            return tuple(
                {key: values[column_index][row_index] for column_index, key in enumerate(keys)}
                for row_index in range(min(len(column_values) for column_values in values))
            )
        return ({str(key): value for key, value in table.items()},)
    if isinstance(table, list | tuple):
        if all(isinstance(item, Mapping) for item in table):
            return tuple({str(key): value for key, value in item.items()} for item in table)
        return tuple({"value": item} for item in table)
    return ({"value": str(table)},)


def _mapping_is_columnar(mapping: Mapping[Any, Any]) -> bool:
    if not mapping:
        return False
    for value in mapping.values():
        if value is None or isinstance(value, str | bytes | bytearray):
            return False
        try:
            iter(value)
            len(value)
        except TypeError:
            return False
    return True


def _columns_from_records(records: tuple[Mapping[str, Any], ...], table: Any) -> tuple[str, ...]:
    columns = _column_names(table)
    if columns:
        return columns
    ordered: list[str] = []
    for record in records:
        for key in record:
            if key not in ordered:
                ordered.append(str(key))
    return tuple(ordered)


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
    tables = _iter_artifact_tables(artifact)
    if not tables:
        tables = ((table_key, artifact),)
    return ResultArtifactSummary(
        category=category,
        name=str(getattr(artifact, "name", name)),
        kind=str(getattr(artifact, "kind", "")),
        tables=tuple(
            describe_table_artifact_table(table, key=key)
            for key, table in tables
        ),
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
