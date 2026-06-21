"""Pure generic metrics for bridged external time-series tables.

This module consumes external dataset bridge artifacts or bridged long
DataFrames. It does not execute simulations and does not convert external data
into internal ``core.scenarios`` result objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

import numpy as np
import pandas as pd

from .external_dataset_bridge import ExternalBridgedDatasetArtifact


MetricName = Literal[
    "final_value",
    "min_value",
    "max_value",
    "time_of_min",
    "time_of_max",
    "range",
    "mean_value",
    "auc_trapezoidal",
]
MissingPolicy = Literal["error", "drop"]
RepeatedTimePolicy = Literal["allow"]

SUPPORTED_EXTERNAL_METRICS: tuple[str, ...] = (
    "final_value",
    "min_value",
    "max_value",
    "time_of_min",
    "time_of_max",
    "range",
    "mean_value",
    "auc_trapezoidal",
)

METRIC_RESULT_COLUMNS = (
    "CASE_IDX",
    "ID",
    "METRIC",
    "VAR",
    "VALUE",
    "UNIT",
    "STATUS",
    "MESSAGE",
)

REQUIRED_LONG_COLUMNS = ("CASE_IDX", "ID", "TIME", "VAR", "VALUE", "UNIT")


class ExternalMetricError(ValueError):
    """Raised when external bridged data cannot be analyzed safely."""


@dataclass(frozen=True)
class ExternalMetricVariableSpec:
    """One bridged target variable that may be used by external metrics."""

    target_name: str
    role: str = "unknown"
    required_unit: str | None = None
    required: bool = True
    label: str | None = None
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not str(self.target_name).strip():
            raise ValueError("ExternalMetricVariableSpec.target_name must be non-empty.")
        if not str(self.role).strip():
            raise ValueError("ExternalMetricVariableSpec.role must be non-empty.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class ExternalMetricSpec:
    """Specification for one generic time-series metric."""

    name: MetricName | str
    variables: Sequence[str] = ()
    missing_policy: MissingPolicy | None = None
    parameters: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.name not in SUPPORTED_EXTERNAL_METRICS:
            raise ExternalMetricError(f"Unsupported external metric {self.name!r}.")
        variables = tuple(str(variable) for variable in self.variables)
        if any(not variable.strip() for variable in variables):
            raise ValueError("ExternalMetricSpec.variables must not contain empty names.")
        policy = self.missing_policy
        if policy is not None and policy not in {"error", "drop"}:
            raise ValueError("missing_policy must be 'error', 'drop', or None.")
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "parameters", MappingProxyType(dict(self.parameters)))


@dataclass(frozen=True)
class ExternalTimeSeriesAnalysisSpec:
    """Complete pure analysis specification for bridged external time series."""

    metrics: Sequence[ExternalMetricSpec]
    variables: Sequence[ExternalMetricVariableSpec] = ()
    metadata_columns: Sequence[str] = ()
    time_unit: str | None = None
    missing_policy: MissingPolicy = "error"
    repeated_time_policy: RepeatedTimePolicy = "allow"
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        metrics = tuple(self.metrics)
        if not metrics:
            raise ExternalMetricError("At least one external metric must be requested.")
        for metric in metrics:
            if not isinstance(metric, ExternalMetricSpec):
                raise TypeError("metrics must contain ExternalMetricSpec objects.")
        variables = tuple(self.variables)
        duplicate_vars = _duplicates(variable.target_name for variable in variables)
        if duplicate_vars:
            raise ExternalMetricError(
                "Duplicate external metric variable spec(s): " + ", ".join(sorted(duplicate_vars))
            )
        if self.missing_policy not in {"error", "drop"}:
            raise ValueError("missing_policy must be 'error' or 'drop'.")
        if self.repeated_time_policy != "allow":
            raise ValueError("Phase 22A supports only repeated_time_policy='allow'.")
        metadata_columns = tuple(str(column) for column in self.metadata_columns)
        reserved = set(METRIC_RESULT_COLUMNS).intersection(metadata_columns)
        if reserved:
            raise ExternalMetricError(
                "Metadata column(s) conflict with reserved metric result columns: "
                + ", ".join(sorted(reserved))
            )
        object.__setattr__(self, "metrics", metrics)
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "metadata_columns", metadata_columns)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalMetricResult:
    """One tabular external metric result."""

    case_idx: Any
    identity: Any
    metric: str
    var: str
    value: float | None
    unit: str | None
    status: str = "ok"
    message: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalMetricDiagnostic:
    """Structured diagnostic emitted while analyzing bridged external tables."""

    severity: str
    metric: str | None = None
    var: str | None = None
    case_idx: Any = None
    identity: Any = None
    message: str = ""
    source_column: str | None = None
    source_row: int | None = None
    exception_type: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalMetricArtifact:
    """Structured output of a pure external time-series metric run."""

    result_dataframe: pd.DataFrame
    spec: ExternalTimeSeriesAnalysisSpec
    diagnostics: tuple[ExternalMetricDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def compute_external_metric_table(
    data: ExternalBridgedDatasetArtifact | pd.DataFrame,
    spec: ExternalTimeSeriesAnalysisSpec,
) -> pd.DataFrame:
    """Compute generic metrics from bridged external long-form time-series data."""
    table = _coerce_long_dataframe(data)
    _validate_long_table(table, spec)
    result_rows: list[dict[str, Any]] = []

    working = table.copy()
    working["__row_order"] = np.arange(len(working), dtype=int)
    sorted_table = working.sort_values(
        ["CASE_IDX", "ID", "VAR", "TIME", "__row_order"],
        kind="mergesort",
    )

    variable_specs = {variable.target_name: variable for variable in spec.variables}
    grouped = sorted_table.groupby(["CASE_IDX", "ID", "VAR"], sort=False, dropna=False)
    groups = {(case_idx, identity, var): group for (case_idx, identity, var), group in grouped}

    for key, group in groups.items():
        case_idx, identity, var = key
        variable_spec = variable_specs.get(var)
        metadata = _metadata_for_group(group, spec)
        for metric in spec.metrics:
            if var not in _metric_variables(metric, spec, sorted_table):
                continue
            result_rows.append(
                _metric_row(
                    group,
                    metric,
                    variable_spec=variable_spec,
                    case_idx=case_idx,
                    identity=identity,
                    var=var,
                    time_unit=spec.time_unit,
                    missing_policy=metric.missing_policy or spec.missing_policy,
                    metadata=metadata,
                )
            )

    return pd.DataFrame.from_records(result_rows, columns=_result_columns(spec))


def build_external_metric_artifact(
    data: ExternalBridgedDatasetArtifact | pd.DataFrame,
    spec: ExternalTimeSeriesAnalysisSpec,
) -> ExternalMetricArtifact:
    """Compute metrics and return a structured external metric artifact."""
    result_table = compute_external_metric_table(data, spec)
    source_provenance: dict[str, Any] = {"metrics_module": __name__}
    diagnostics: tuple[ExternalMetricDiagnostic, ...] = ()
    metadata: dict[str, Any] = {
        "metric_names": tuple(metric.name for metric in spec.metrics),
        "time_unit": spec.time_unit,
        "missing_policy": spec.missing_policy,
        "repeated_time_policy": spec.repeated_time_policy,
    }
    if isinstance(data, ExternalBridgedDatasetArtifact):
        source_provenance.update(dict(data.provenance))
        metadata["source_outcome_count"] = data.outcome_count
        metadata["source_failure_count"] = data.failure_count
        diagnostics = tuple(
            ExternalMetricDiagnostic(
                severity=getattr(diagnostic, "severity", "info"),
                message=getattr(diagnostic, "message", str(diagnostic)),
                provenance={"source": "external_bridge"},
            )
            for diagnostic in data.diagnostics
        )
    source_provenance.update(dict(spec.provenance))
    return ExternalMetricArtifact(
        result_dataframe=result_table,
        spec=spec,
        diagnostics=diagnostics,
        metadata=metadata,
        provenance=source_provenance,
    )


def compute_external_timeseries_metrics(
    data: ExternalBridgedDatasetArtifact | pd.DataFrame,
    spec: ExternalTimeSeriesAnalysisSpec,
) -> ExternalMetricArtifact:
    """Alias for building a structured external metric artifact."""
    return build_external_metric_artifact(data, spec)


def _coerce_long_dataframe(data: ExternalBridgedDatasetArtifact | pd.DataFrame) -> pd.DataFrame:
    if isinstance(data, ExternalBridgedDatasetArtifact):
        return data.long_dataframe.copy()
    if isinstance(data, pd.DataFrame):
        return data.copy()
    raise ExternalMetricError(
        "External metrics require an ExternalBridgedDatasetArtifact or bridged long DataFrame."
    )


def _validate_long_table(table: pd.DataFrame, spec: ExternalTimeSeriesAnalysisSpec) -> None:
    missing_columns = [column for column in REQUIRED_LONG_COLUMNS if column not in table.columns]
    if missing_columns:
        raise ExternalMetricError(
            "Missing required bridged metric column(s): " + ", ".join(missing_columns)
        )
    missing_metadata = [column for column in spec.metadata_columns if column not in table.columns]
    if missing_metadata:
        raise ExternalMetricError(
            "Missing requested metric metadata column(s): " + ", ".join(missing_metadata)
        )
    if not np.all(np.isfinite(pd.to_numeric(table["TIME"], errors="coerce").to_numpy(dtype=float))):
        raise ExternalMetricError("External metric input TIME contains non-finite values.")

    working = table.copy()
    working["__row_order"] = np.arange(len(working), dtype=int)
    for (case_idx, identity, var), group in working.groupby(["CASE_IDX", "ID", "VAR"], sort=False, dropna=False):
        times = pd.to_numeric(group["TIME"], errors="coerce").to_numpy(dtype=float)
        if np.any(np.diff(times) < 0.0):
            raise ExternalMetricError(
                f"External metric input TIME must be non-decreasing for "
                f"CASE_IDX={case_idx!r}, ID={identity!r}, VAR={var!r}."
            )
        units = _non_null_unique(group["UNIT"])
        if len(units) > 1:
            raise ExternalMetricError(
                f"External metric input has heterogeneous units for "
                f"CASE_IDX={case_idx!r}, ID={identity!r}, VAR={var!r}: {units!r}."
            )

    available_vars = {str(value) for value in table["VAR"].dropna().unique().tolist()}
    for variable in spec.variables:
        if variable.required and variable.target_name not in available_vars:
            raise ExternalMetricError(f"Required metric variable {variable.target_name!r} is missing from the table.")
    for metric in spec.metrics:
        for variable in metric.variables:
            if variable not in available_vars:
                raise ExternalMetricError(f"Metric {metric.name!r} references missing variable {variable!r}.")


def _metric_variables(
    metric: ExternalMetricSpec,
    spec: ExternalTimeSeriesAnalysisSpec,
    table: pd.DataFrame,
) -> tuple[str, ...]:
    if metric.variables:
        return tuple(metric.variables)
    if spec.variables:
        return tuple(variable.target_name for variable in spec.variables)
    return tuple(str(value) for value in table["VAR"].drop_duplicates().tolist())


def _metric_row(
    group: pd.DataFrame,
    metric: ExternalMetricSpec,
    *,
    variable_spec: ExternalMetricVariableSpec | None,
    case_idx: Any,
    identity: Any,
    var: str,
    time_unit: str | None,
    missing_policy: MissingPolicy,
    metadata: Mapping[str, Any],
) -> dict[str, Any]:
    unit = _group_unit(group)
    if variable_spec is not None and variable_spec.required_unit is not None and unit != variable_spec.required_unit:
        raise ExternalMetricError(
            f"Metric variable {var!r} has unit {unit!r}, expected {variable_spec.required_unit!r}."
        )

    times = pd.to_numeric(group["TIME"], errors="coerce").to_numpy(dtype=float)
    values = pd.to_numeric(group["VALUE"], errors="coerce").to_numpy(dtype=float)
    finite_values = np.isfinite(values)
    if not np.all(finite_values):
        if missing_policy == "drop":
            times = times[finite_values]
            values = values[finite_values]
        else:
            return _error_row(
                metric.name,
                case_idx=case_idx,
                identity=identity,
                var=var,
                unit=unit,
                message="External metric input VALUE contains non-finite values.",
                metadata=metadata,
            )
    if values.size == 0:
        return _error_row(
            metric.name,
            case_idx=case_idx,
            identity=identity,
            var=var,
            unit=unit,
            message="External metric trajectory is empty after missing-data handling.",
            metadata=metadata,
        )

    value, result_unit = _compute_metric_value(metric.name, times, values, value_unit=unit, time_unit=time_unit)
    row = {
        "CASE_IDX": case_idx,
        "ID": identity,
        "METRIC": metric.name,
        "VAR": var,
        "VALUE": value,
        "UNIT": result_unit,
        "STATUS": "ok",
        "MESSAGE": "",
    }
    row.update(metadata)
    return row


def _compute_metric_value(
    metric_name: str,
    times: np.ndarray,
    values: np.ndarray,
    *,
    value_unit: str | None,
    time_unit: str | None,
) -> tuple[float, str | None]:
    if metric_name == "final_value":
        return float(values[-1]), value_unit
    if metric_name == "min_value":
        return float(np.min(values)), value_unit
    if metric_name == "max_value":
        return float(np.max(values)), value_unit
    if metric_name == "time_of_min":
        return float(times[int(np.argmin(values))]), time_unit
    if metric_name == "time_of_max":
        return float(times[int(np.argmax(values))]), time_unit
    if metric_name == "range":
        return float(np.max(values) - np.min(values)), value_unit
    if metric_name == "mean_value":
        return float(np.mean(values)), value_unit
    if metric_name == "auc_trapezoidal":
        return _trapezoidal_auc(times, values), _auc_unit(value_unit, time_unit)
    raise ExternalMetricError(f"Unsupported external metric {metric_name!r}.")


def _trapezoidal_auc(times: np.ndarray, values: np.ndarray) -> float:
    if times.size < 2:
        return 0.0
    return float(np.sum((times[1:] - times[:-1]) * (values[1:] + values[:-1]) * 0.5))


def _auc_unit(value_unit: str | None, time_unit: str | None) -> str | None:
    if value_unit and time_unit:
        return f"{value_unit}*{time_unit}"
    if value_unit:
        return f"{value_unit}*time"
    if time_unit:
        return f"value*{time_unit}"
    return None


def _error_row(
    metric_name: str,
    *,
    case_idx: Any,
    identity: Any,
    var: str,
    unit: str | None,
    message: str,
    metadata: Mapping[str, Any],
) -> dict[str, Any]:
    row = {
        "CASE_IDX": case_idx,
        "ID": identity,
        "METRIC": metric_name,
        "VAR": var,
        "VALUE": np.nan,
        "UNIT": unit,
        "STATUS": "error",
        "MESSAGE": message,
    }
    row.update(metadata)
    return row


def _metadata_for_group(group: pd.DataFrame, spec: ExternalTimeSeriesAnalysisSpec) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for column in spec.metadata_columns:
        values = group[column].drop_duplicates().tolist()
        if len(values) > 1:
            raise ExternalMetricError(
                f"Metric metadata column {column!r} has multiple values within one case/variable group."
            )
        metadata[column] = values[0] if values else None
    return metadata


def _group_unit(group: pd.DataFrame) -> str | None:
    units = _non_null_unique(group["UNIT"])
    if len(units) > 1:
        raise ExternalMetricError(f"External metric input has heterogeneous units: {units!r}.")
    return units[0] if units else None


def _non_null_unique(values: pd.Series) -> list[str]:
    output: list[str] = []
    for value in values.tolist():
        if value is None or pd.isna(value):
            continue
        text = str(value)
        if text not in output:
            output.append(text)
    return output


def _result_columns(spec: ExternalTimeSeriesAnalysisSpec) -> list[str]:
    return [*METRIC_RESULT_COLUMNS, *spec.metadata_columns]


def _duplicates(values: Sequence[str] | Any) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        text = str(value)
        if text in seen:
            duplicates.add(text)
        seen.add(text)
    return duplicates


__all__ = [
    "ExternalMetricArtifact",
    "ExternalMetricDiagnostic",
    "ExternalMetricError",
    "ExternalMetricResult",
    "ExternalMetricSpec",
    "ExternalMetricVariableSpec",
    "ExternalTimeSeriesAnalysisSpec",
    "SUPPORTED_EXTERNAL_METRICS",
    "build_external_metric_artifact",
    "compute_external_metric_table",
    "compute_external_timeseries_metrics",
]
