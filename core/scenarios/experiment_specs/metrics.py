"""Execute declarative metrics from completed ``.experimentspec`` runs."""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, fields, is_dataclass, replace
from types import MappingProxyType
from typing import Any

from .datasets import ExperimentDatasetArtifact
from .diagnostics import ExperimentSpecError
from .ir import ExperimentEngine
from .lowering import LoweredExperiment, LoweredMetricSpec

_SUPPORTED_DATASET_METRICS = frozenset({"auc", "aumc", "cmax", "tmax", "clast"})
_SUPPORTED_MATRIX_METRICS = frozenset(
    {"vss_matrix", "vz_terminal_matrix", "cl_matrix", "clz_matrix", "mrt_matrix"}
)
_SUPPORTED_MOMENT_METRICS = frozenset({"cl_moments", "vss_moments", "mrt_moments", "vclz_moments"})
_DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS = frozenset({"cl_moments", "vss_moments", "mrt_moments"})
_DYNAMIC_EXPLICIT_VCLZ_METRICS = frozenset({"vclz_moments"})
_MATRIX_METRICS_REQUIRING_INPUT = frozenset({"vss_matrix", "cl_matrix", "mrt_matrix"})
_UNSUPPORTED_MATRIX_OPTIONS = frozenset(
    {"absorption_input", "depot", "depot_state", "flip_flop", "ka"}
)
_SCALAR_META_TYPES = (str, int, float, bool, type(None))


class ExperimentSpecMetricError(ExperimentSpecError):
    """Raised when declared metrics cannot be executed from built datasets."""


@dataclass(frozen=True)
class ExperimentMetricArtifact:
    """One executed metric result table plus provenance metadata."""

    name: str
    kind: str
    data: Any
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


def build_experiment_metric_artifacts(
    metric_specs: Sequence[LoweredMetricSpec],
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    *,
    lowered: LoweredExperiment | None = None,
    outcomes: Sequence[Any] = (),
    materialized_cases: Sequence[Any] = (),
) -> Mapping[str, ExperimentMetricArtifact]:
    """Compute supported metrics after backend execution and dataset construction."""

    artifacts: dict[str, ExperimentMetricArtifact] = {}
    for metric in metric_specs:
        if is_executable_dataset_metric(metric):
            artifacts[metric.name] = _build_dataset_metric_artifact(metric, dataset_artifacts)
            continue
        if is_executable_matrix_metric(metric):
            artifacts[metric.name] = _build_matrix_metric_artifact(
                metric,
                lowered=lowered,
                outcomes=outcomes,
                materialized_cases=materialized_cases,
            )
            continue
        if is_executable_moment_metric(metric):
            if (
                lowered is not None
                and lowered.dynamic_runtime is not None
                and metric.kind
                in _DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS | _DYNAMIC_EXPLICIT_VCLZ_METRICS
            ):
                artifacts[metric.name] = _build_dynamic_moment_metric_artifact(
                    metric, dataset_artifacts, lowered
                )
            else:
                artifacts[metric.name] = _build_moment_metric_artifact(
                    metric, dataset_artifacts, artifacts
                )
            continue
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} with source "
            f"{_source_label(metric)!r} is not executable in .experimentspec "
            "V1.0; supported metrics are dataset/profile metrics "
            "auc, aumc, cmax, tmax, clast with source = dataset <long_dataset> "
            "and Matrix/LTI metrics vss_matrix, vz_terminal_matrix, cl_matrix, "
            "clz_matrix, mrt_matrix with source = model, plus restricted moment "
            "metrics cl_moments, vss_moments, and vclz_moments with source = "
            "dataset <long_dataset>."
        )
    return MappingProxyType(artifacts)


def _build_dataset_metric_artifact(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> ExperimentMetricArtifact:
    dataset_name = metric.source_name
    dataset_key = str(dataset_name)
    dataset_artifact = dataset_artifacts.get(dataset_key)
    if dataset_artifact is None:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} references dataset "
            f"{dataset_name!r}, but no built dataset artifact with that name exists."
        )
    if dataset_artifact.kind != "long":
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} references dataset "
            f"{dataset_name!r} of kind {dataset_artifact.kind!r}; expected kind 'long'."
        )
    table_key = "data"
    if table_key not in dataset_artifact.tables:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} references dataset "
            f"{dataset_name!r}, but the built artifact has no 'data' table."
        )
    table, profile_metadata = _compute_dataset_metric(metric, dataset_artifact.tables[table_key])
    return ExperimentMetricArtifact(
        name=metric.name,
        kind=metric.kind,
        data=table,
        metadata={
            "metric_name": metric.name,
            "metric_kind": metric.kind,
            "source_type": metric.source_type,
            "source_name": metric.source_name,
            "unit": metric.unit,
            "group_by": metric.group_by,
            # These are keys in the owning result, with no snapshot of the input rows.
            "source_reference": MappingProxyType({
                "scope": "owning_result",
                "reference_kind": "nominal",
                "dataset_name": dataset_key,
                "table_key": table_key,
            }),
            "unit_status": "declared" if metric.unit is not None else "unknown",
            **profile_metadata,
        },
    )


def _build_matrix_metric_artifact(
    metric: LoweredMetricSpec,
    *,
    lowered: LoweredExperiment | None,
    outcomes: Sequence[Any],
    materialized_cases: Sequence[Any],
) -> ExperimentMetricArtifact:
    if lowered is None:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requires lowered "
            "experiment context for case-specific matrix reconstruction."
        )
    table = _compute_matrix_metric(
        metric,
        lowered,
        outcomes=outcomes,
        materialized_cases=materialized_cases,
    )
    return ExperimentMetricArtifact(
        name=metric.name,
        kind=metric.kind,
        data=table,
        metadata={
            "metric_name": metric.name,
            "metric_kind": metric.kind,
            "source_type": metric.source_type,
            "source_name": metric.source_name,
            "unit": metric.unit,
            "group_by": metric.group_by,
            **({
                "estimand": "MRT_y,system",
                "integration_method": "structural_impulse",
                "actual_horizon": (0.0, float("inf")),
                "input_correction": None,
                "observable": _metric_observable(metric, system=None),
                "input_identity": _option_string(metric, "input"),
                "compatibility_path": "mrt_matrix:MRT_observable_matrix",
            } if metric.kind == "mrt_matrix" else {}),
        },
    )


def _build_moment_metric_artifact(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
) -> ExperimentMetricArtifact:
    dataset_name = metric.source_name
    dataset_artifact = dataset_artifacts.get(str(dataset_name))
    if dataset_artifact is None:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r}, but no built dataset artifact with that name exists."
        )
    if dataset_artifact.kind != "long":
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r} of kind {dataset_artifact.kind!r}; expected kind 'long'."
        )
    if "data" not in dataset_artifact.tables:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r}, but the built artifact has no 'data' table."
        )
    table = _compute_moment_metric(
        metric,
        dataset_artifact.tables["data"],
        dataset_artifacts,
        metric_artifacts,
    )
    return ExperimentMetricArtifact(
        name=metric.name,
        kind=metric.kind,
        data=table,
        metadata={
            "metric_name": metric.name,
            "metric_kind": metric.kind,
            "source_type": metric.source_type,
            "source_name": metric.source_name,
            "unit": metric.unit,
            "group_by": metric.group_by,
            "dose_artifact": _option_string(metric, "dose_artifact"),
            "dose_interpretation": _dose_interpretation(metric),
            "tail": False,
        },
    )


def _build_dynamic_moment_metric_artifact(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    lowered: LoweredExperiment,
) -> ExperimentMetricArtifact:
    if metric.kind == "vclz_moments":
        return _build_dynamic_vclz_moment_metric_artifact(metric, dataset_artifacts, lowered)
    dataset_name = metric.source_name
    dataset_artifact = dataset_artifacts.get(str(dataset_name))
    if dataset_artifact is None:
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r}, but no built dataset artifact with that name exists."
        )
    if dataset_artifact.kind != "long":
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r} of kind {dataset_artifact.kind!r}; expected kind 'long'."
        )
    if "data" not in dataset_artifact.tables:
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} references profile "
            f"dataset {dataset_name!r}, but the built artifact has no 'data' table."
        )
    dose = _explicit_dynamic_metric_dose(metric, lowered)
    table = _compute_dynamic_moment_metric(metric, dataset_artifact.tables["data"], dose)
    return ExperimentMetricArtifact(
        name=metric.name,
        kind=metric.kind,
        data=table,
        metadata={
            "metric_name": metric.name,
            "metric_kind": metric.kind,
            "source_type": metric.source_type,
            "source_name": metric.source_name,
            "unit": metric.unit,
            "group_by": metric.group_by,
            "dose": dose.amount,
            "dose_unit": dose.unit,
            "dose_source": "explicit",
            "tail": False,
            "estimand": {
                "mrt_moments": "MRT_y", "cl_moments": "dose/AUC",
                "vss_moments": "dose*AUMC/AUC^2",
            }[metric.kind],
            "integration_method": "trapezoid",
            "actual_horizon": table.attrs["actual_horizon"],
            "input_correction": None,
            "observable": _metric_concentration_variable(metric),
            "input_identity": "explicit_dose",
            "compatibility_path": "_legacy_dynamic_moments",
        },
    )


def _build_dynamic_vclz_moment_metric_artifact(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    lowered: LoweredExperiment,
) -> ExperimentMetricArtifact:
    moments = importlib.import_module("core.metrics.moments")
    source_name = str(metric.source_name)
    reference_name = _dataset_source_option(metric, "reference_source")
    source_table = _long_data_table(metric, dataset_artifacts, source_name, label="source")
    reference_table = _long_data_table(
        metric, dataset_artifacts, reference_name, label="reference_source"
    )
    table = _compute_dynamic_vclz_moment_metric(
        metric,
        moments,
        source_table,
        reference_table,
        lowered,
        source_name=source_name,
        reference_name=reference_name,
    )
    return ExperimentMetricArtifact(
        name=metric.name,
        kind=metric.kind,
        data=table,
        metadata={
            "metric_name": metric.name,
            "metric_kind": metric.kind,
            "source_type": metric.source_type,
            "source_name": metric.source_name,
            "reference_source": reference_name,
            "unit": metric.unit,
            "group_by": metric.group_by,
            "reference_group_by": _option_strings(metric, "reference_group_by"),
            "dose_source": "explicit",
            "reference_dose_source": "explicit",
            "tail": False,
        },
    )


def _compute_matrix_metric(
    metric: LoweredMetricSpec,
    lowered: LoweredExperiment,
    *,
    outcomes: Sequence[Any],
    materialized_cases: Sequence[Any],
) -> Any:
    pandas = importlib.import_module("pandas")
    numpy = importlib.import_module("numpy")
    ltimetrics = importlib.import_module("core.metrics.ltimetrics")

    _require_lti_metric_eligible(metric, lowered)
    rows: list[dict[str, Any]] = []
    meta_columns: list[str] = []
    cases = _matrix_metric_cases(metric, outcomes=outcomes, materialized_cases=materialized_cases)
    for case_idx, case in enumerate(cases):
        try:
            system = _case_linear_system(metric, lowered, case)
            K = numpy.asarray(system.mats.K, dtype=float)
            B = numpy.asarray(system.mats.B, dtype=float)
            central = _central_observable(metric, system)
            input_index = (
                _input_index(metric, system)
                if metric.kind in _MATRIX_METRICS_REQUIRING_INPUT
                else None
            )
            value = _matrix_metric_value(
                metric,
                ltimetrics,
                K=K,
                B=B,
                central_idx=central.central_idx,
                central_volume=central.volume,
                input_index=input_index,
            )
        except ExperimentSpecMetricError:
            raise
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} failed for "
                f"case index {case_idx} ({_case_label(case)}), variant "
                f"{_metric_variant(metric, lowered)!r}, observable "
                f"{_metric_observable(metric, system=None)!r}, input "
                f"{_option_string(metric, 'input')!r}: {exc}"
            ) from exc
        row = _case_row(metric, case, case_idx=getattr(case, "case_idx", case_idx))
        for column in row:
            if column not in meta_columns:
                meta_columns.append(column)
        row.update(
            {"metric": metric.name, "kind": metric.kind, "value": value, "unit": metric.unit}
        )
        rows.append(row)

    columns = [*meta_columns, "metric", "kind", "value", "unit"]
    return pandas.DataFrame.from_records(rows, columns=columns)


def build_experiment_metrics(
    metric_specs: Sequence[LoweredMetricSpec],
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    *,
    lowered: LoweredExperiment | None = None,
    outcomes: Sequence[Any] = (),
    materialized_cases: Sequence[Any] = (),
) -> Mapping[str, Any]:
    """Return the compatibility mapping of metric name to result DataFrame."""

    artifacts = build_experiment_metric_artifacts(
        metric_specs,
        dataset_artifacts,
        lowered=lowered,
        outcomes=outcomes,
        materialized_cases=materialized_cases,
    )
    return MappingProxyType({name: artifact.data for name, artifact in artifacts.items()})


def is_executable_dataset_metric(metric: LoweredMetricSpec) -> bool:
    """Return whether a lowered metric is an executable dataset/profile metric."""

    return metric.kind in _SUPPORTED_DATASET_METRICS and metric.source_type == "dataset"


def is_executable_matrix_metric(metric: LoweredMetricSpec) -> bool:
    """Return whether a lowered metric is an executable Matrix/LTI metric."""

    return metric.kind in _SUPPORTED_MATRIX_METRICS and metric.source_type == "model"


def is_executable_moment_metric(metric: LoweredMetricSpec) -> bool:
    """Return whether a lowered metric is an executable restricted moment metric."""

    return metric.kind in _SUPPORTED_MOMENT_METRICS and metric.source_type == "dataset"


def unsupported_metric_names(metric_specs: Sequence[LoweredMetricSpec]) -> tuple[str, ...]:
    """Return names of metric families phase 3C.2 must reject before backend execution."""

    return tuple(
        metric.name
        for metric in metric_specs
        if not (
            is_executable_dataset_metric(metric)
            or is_executable_matrix_metric(metric)
            or is_executable_moment_metric(metric)
        )
    )


def unsupported_matrix_option_names(metric_specs: Sequence[LoweredMetricSpec]) -> tuple[str, ...]:
    """Return matrix metrics using options intentionally unsupported in phase 3B."""

    unsupported: list[str] = []
    for metric in metric_specs:
        if not is_executable_matrix_metric(metric):
            continue
        if _UNSUPPORTED_MATRIX_OPTIONS.intersection(metric.options):
            unsupported.append(metric.name)
    return tuple(unsupported)


def _matrix_metric_cases(
    metric: LoweredMetricSpec,
    *,
    outcomes: Sequence[Any],
    materialized_cases: Sequence[Any],
) -> tuple[Any, ...]:
    if materialized_cases:
        if outcomes and len(outcomes) != len(materialized_cases):
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} received "
                f"{len(materialized_cases)} materialized case(s) but {len(outcomes)} "
                "backend outcome(s)."
            )
        return tuple(materialized_cases)
    cases: list[Any] = []
    for case_idx, outcome in enumerate(outcomes):
        case = getattr(outcome, "case", None)
        if case is None:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} cannot identify "
                f"case metadata for outcome index {case_idx}."
            )
        if not hasattr(outcome, "result"):
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} cannot be computed "
                f"for failed outcome at case index {case_idx}."
            )
        cases.append(case)
    return tuple(cases)


def _compute_dataset_metric(
    metric: LoweredMetricSpec, table: Any
) -> tuple[Any, dict[str, Any]]:
    pandas = importlib.import_module("pandas")
    variable = _option_string(metric, "variable")
    if variable is None:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} requires option 'variable'."
        )
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    id_col = _option_string(metric, "id_col") or "ID"
    variable_column = "VAR"
    required = (variable_column, time_col, value_col, id_col, *metric.group_by)
    missing = tuple(column for column in required if column not in table.columns)
    if missing:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} on dataset {metric.source_name!r} "
            f"requires missing column(s): {', '.join(missing)}."
        )

    filtered = table[table[variable_column] == variable]
    groups = _iter_groups(filtered, metric.group_by)
    rows: list[dict[str, Any]] = []
    method = None
    for group_values, group_table in groups:
        points = _finite_profile_points(metric, group_table, time_col=time_col, value_col=value_col)
        value, method = _metric_value(metric, points)
        row = dict(group_values)
        row.update(
            {"metric": metric.name, "kind": metric.kind, "value": value, "unit": metric.unit}
        )
        rows.append(row)
    columns = [*metric.group_by, "metric", "kind", "value", "unit"]
    result = pandas.DataFrame.from_records(rows, columns=columns)
    effective_options = {
        "variable": variable,
        "time_col": time_col,
        "value_col": value_col,
        "id_col": id_col,
    }
    metadata = {
        "declared_input_options": MappingProxyType({
            name: metric.options[name] for name in effective_options if name in metric.options
        }),
        "effective_options": MappingProxyType(effective_options),
        "variable_column": variable_column,
        "id_role": "required_column",
        "observation_rules": (
            "select_variable",
            "retain_finite_numeric_time_value_pairs",
            "sort_by_time_ascending",
            "reject_duplicate_finite_times_within_group",
        ),
    }
    if method is not None:
        metadata["calculation_method"] = method
    return result, metadata


def _iter_groups(table: Any, group_by: tuple[str, ...]) -> tuple[tuple[dict[str, Any], Any], ...]:
    if not group_by:
        return (({}, table),)
    grouped = table.groupby(list(group_by), sort=False, dropna=False)
    groups: list[tuple[dict[str, Any], Any]] = []
    for key, group in grouped:
        key_values = key if isinstance(key, tuple) else (key,)
        groups.append((dict(zip(group_by, key_values, strict=True)), group))
    return tuple(groups)


def _finite_profile_points(
    metric: LoweredMetricSpec,
    table: Any,
    *,
    time_col: str,
    value_col: str,
) -> tuple[tuple[float, float], ...]:
    points: list[tuple[float, float]] = []
    for _, row in table.iterrows():
        try:
            time = float(row[time_col])
            value = float(row[value_col])
        except (TypeError, ValueError):
            continue
        if math.isfinite(time) and math.isfinite(value):
            points.append((time, value))
    points.sort(key=lambda item: item[0])
    for left, right in zip(points, points[1:], strict=False):
        if left[0] == right[0]:
            raise ExperimentSpecMetricError(
                f"Metric {metric.name!r} kind {metric.kind!r} on dataset "
                f"{metric.source_name!r} variable {_option_string(metric, 'variable')!r} "
                f"has duplicate finite time {left[0]!r} within one group."
            )
    return tuple(points)


def _metric_value(
    metric: LoweredMetricSpec, points: tuple[tuple[float, float], ...]
) -> tuple[float, str]:
    if metric.kind in {"auc", "aumc"}:
        if len(points) < 2:
            raise ExperimentSpecMetricError(
                f"Metric {metric.name!r} kind {metric.kind!r} requires at least two "
                "finite observations per group."
            )
        if metric.kind == "auc":
            value = sum(
                0.5 * (left[1] + right[1]) * (right[0] - left[0])
                for left, right in zip(points, points[1:], strict=False)
            )
            return value, "trapezoid_observed_values"
        value = sum(
            0.5 * (left[0] * left[1] + right[0] * right[1]) * (right[0] - left[0])
            for left, right in zip(points, points[1:], strict=False)
        )
        return value, "trapezoid_observed_time_weighted_values"
    if not points:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} requires at least one finite "
            "observation per group."
        )
    if metric.kind == "cmax":
        return max(value for _, value in points), "maximum_sampled_value"
    if metric.kind == "tmax":
        maximum = max(value for _, value in points)
        time = next(time for time, value in points if value == maximum)
        return time, "earliest_time_of_maximum_sampled_value"
    if metric.kind == "clast":
        return points[-1][1], "last_finite_value_in_time_order"
    raise ExperimentSpecMetricError(
        f"Metric {metric.name!r} kind {metric.kind!r} is not an executable dataset/profile metric."
    )


def _compute_moment_metric(
    metric: LoweredMetricSpec,
    table: Any,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
) -> Any:
    pandas = importlib.import_module("pandas")
    moments = importlib.import_module("core.metrics.moments")

    if metric.kind == "vclz_moments":
        return _compute_vclz_moment_metric(metric, moments, dataset_artifacts, metric_artifacts)

    variable = _metric_concentration_variable(metric)
    if variable is None:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} requires option "
            "'variable' or 'concentration_variable'."
        )
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    id_col = _option_string(metric, "id_col") or "ID"
    dose_artifact_name = _option_string(metric, "dose_artifact")
    if dose_artifact_name is None:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} requires option "
            "'dose_artifact' naming a declared dose_events artifact."
        )
    dose_table = _dose_events_table(metric, dataset_artifacts, dose_artifact_name)
    dose_amount_col = _option_string(metric, "dose_amount_col") or "AMT"
    if dose_amount_col not in dose_table.columns:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} dose artifact "
            f"{dose_artifact_name!r} is missing dose amount column {dose_amount_col!r}."
        )
    if _moment_tail_requested(metric):
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} uses observed-profile "
            "moment integration in phase 3C.1; terminal tail extrapolation is not supported."
        )
    if metric.kind == "vss_moments":
        _require_systemic_vss_profile(metric)

    group_by = _moment_group_by(metric, table)
    required = ("VAR", time_col, value_col, id_col, *group_by)
    missing = tuple(column for column in required if column not in table.columns)
    if missing:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} on dataset "
            f"{metric.source_name!r} requires missing column(s): {', '.join(missing)}."
        )

    filtered = table[table["VAR"] == variable]
    groups = _iter_groups(filtered, group_by)
    rows: list[dict[str, Any]] = []
    for group_values, group_table in groups:
        points = _finite_profile_points(metric, group_table, time_col=time_col, value_col=value_col)
        if len(points) < 2:
            raise ExperimentSpecMetricError(
                f"Moment metric {metric.name!r} kind {metric.kind!r} on dataset "
                f"{metric.source_name!r} variable {variable!r} requires at least two "
                "finite observations per profile."
            )
        dose = _match_single_dose(
            metric,
            dose_table,
            group_values,
            group_table,
            dose_amount_col=dose_amount_col,
        )
        try:
            value = _moment_metric_value(metric, moments, points, dose.amount)
        except ExperimentSpecMetricError:
            raise
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"Moment metric {metric.name!r} kind {metric.kind!r} failed for dataset "
                f"{metric.source_name!r} variable {variable!r} profile "
                f"{_profile_label(group_values)}: {exc}"
            ) from exc
        row = dict(group_values)
        row.update(
            {
                "metric": metric.name,
                "kind": metric.kind,
                "value": value,
                "unit": metric.unit,
                "dose": dose.amount,
                "dose_unit": dose.unit,
                "dose_interpretation": _dose_interpretation(metric),
                "route": _route_label(metric),
                "profile_variable": variable,
            }
        )
        rows.append(row)
    columns = [
        *group_by,
        "metric",
        "kind",
        "value",
        "unit",
        "dose",
        "dose_unit",
        "dose_interpretation",
        "route",
        "profile_variable",
    ]
    return pandas.DataFrame.from_records(rows, columns=columns)


def _compute_dynamic_moment_metric(
    metric: LoweredMetricSpec,
    table: Any,
    dose: _MatchedDose,
) -> Any:
    pandas = importlib.import_module("pandas")
    variable = _metric_concentration_variable(metric)
    if variable is None:
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} requires option "
            "'variable'."
        )
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    id_col = _option_string(metric, "id_col") or "ID"
    group_by = _dynamic_moment_group_by(metric, table)
    required = ("VAR", time_col, value_col, id_col, *group_by)
    missing = tuple(column for column in required if column not in table.columns)
    if missing:
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} on dataset "
            f"{metric.source_name!r} requires missing column(s): {', '.join(missing)}."
        )

    filtered = table[table["VAR"] == variable]
    groups = _iter_groups(filtered, group_by)
    rows: list[dict[str, Any]] = []
    horizons: list[dict[str, Any]] = []
    for group_values, group_table in groups:
        points = _finite_profile_points(metric, group_table, time_col=time_col, value_col=value_col)
        if len(points) < 2:
            raise ExperimentSpecMetricError(
                f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} on dataset "
                f"{metric.source_name!r} variable {variable!r} requires at least two finite "
                "observations per profile."
            )
        try:
            value = _dynamic_moment_value(metric, dose.amount, points)
        except ValueError as exc:
            raise ExperimentSpecMetricError(
                f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} on dataset "
                f"{metric.source_name!r} variable {variable!r} {exc}"
            ) from exc
        horizons.append({"group": dict(group_values), "start": points[0][0], "end": points[-1][0]})
        row = dict(group_values)
        row.update(
            {
                "metric": metric.name,
                "kind": metric.kind,
                "value": value,
                "unit": metric.unit,
                "dose": dose.amount,
                "dose_unit": dose.unit,
                "dose_source": "explicit",
                "profile_variable": variable,
            }
        )
        rows.append(row)
    columns = [
        *group_by,
        "metric",
        "kind",
        "value",
        "unit",
        "dose",
        "dose_unit",
        "dose_source",
        "profile_variable",
    ]
    result = pandas.DataFrame.from_records(rows, columns=columns)
    result.attrs["actual_horizon"] = tuple(horizons)
    return result


def _dynamic_moment_group_by(metric: LoweredMetricSpec, table: Any) -> tuple[str, ...]:
    groups = list(metric.group_by)
    for fallback in ("CASE_IDX", "ID"):
        if fallback in table.columns and fallback not in groups:
            groups.append(fallback)
    return tuple(groups)


def _dynamic_moment_value(
    metric: LoweredMetricSpec,
    dose: float,
    points: tuple[tuple[float, float], ...],
) -> float:
    if metric.kind in _DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS:
        moments = importlib.import_module("core.metrics.moments")
        values = moments._legacy_dynamic_moments(
            tuple(point[0] for point in points), tuple(point[1] for point in points), dose)
        return values[("cl_moments", "mrt_moments", "vss_moments").index(metric.kind)]
    raise ExperimentSpecMetricError(
        f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} is not supported "
        "in v0.7 phase 1."
    )


def _compute_dynamic_vclz_moment_metric(
    metric: LoweredMetricSpec,
    moments: Any,
    source_table: Any,
    reference_table: Any,
    lowered: LoweredExperiment,
    *,
    source_name: str,
    reference_name: str,
) -> Any:
    pandas = importlib.import_module("pandas")
    numpy = importlib.import_module("numpy")
    variable = _option_string(metric, "variable")
    reference_variable = _option_string_any(metric, "reference_variable")
    if variable is None or reference_variable is None:
        raise ExperimentSpecMetricError(
            f"Dynamic vclz_moments metric {metric.name!r} requires variable and reference_variable."
        )
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    source_group_by = tuple(metric.group_by) or _default_dynamic_pair_group_by(
        source_table, reference_table
    )
    reference_group_by = _option_strings(metric, "reference_group_by") or source_group_by
    if len(source_group_by) != len(reference_group_by):
        raise ExperimentSpecMetricError(
            f"Dynamic vclz_moments metric {metric.name!r} requires source group_by and "
            "reference_group_by to have the same length for one-to-one pairing."
        )
    source_filtered = _filtered_profile_table(
        metric,
        source_table,
        variable=variable,
        prefix="source",
        time_col=time_col,
        value_col=value_col,
        group_by=source_group_by,
    )
    reference_filtered = _filtered_profile_table(
        metric,
        reference_table,
        variable=reference_variable,
        prefix="reference",
        time_col=time_col,
        value_col=value_col,
        group_by=reference_group_by,
    )
    source_groups = _groups_by_key(source_filtered, source_group_by)
    reference_groups = _groups_by_key(reference_filtered, reference_group_by)
    if set(source_groups) != set(reference_groups):
        missing_source = tuple(key for key in reference_groups if key not in source_groups)
        missing_reference = tuple(key for key in source_groups if key not in reference_groups)
        raise ExperimentSpecMetricError(
            f"Dynamic vclz_moments metric {metric.name!r} cannot pair source/reference "
            "profiles one-to-one; missing source group(s): "
            f"{missing_source}; missing reference group(s): {missing_reference}."
        )
    clz = _explicit_metric_quantity(metric, lowered, "clz", _clearance_unit(lowered))
    dose = _explicit_dynamic_metric_dose(metric, lowered)
    reference_dose = _explicit_metric_quantity(
        metric, lowered, "reference_dose", lowered.spec.units.amount
    )
    vss_ref = None
    if _option_string_any(metric, "vss_ref") is not None:
        vss_ref = _explicit_metric_quantity(metric, lowered, "vss_ref", _volume_unit(lowered))
    kwargs = _dynamic_vclz_kwargs(metric, lowered, clz=clz.amount, vss_ref=vss_ref)
    rows: list[dict[str, Any]] = []
    for key, source_group in source_groups.items():
        reference_group = reference_groups[key]
        group_values = dict(zip(source_group_by, key, strict=True)) if source_group_by else {}
        source_points = _finite_profile_points(
            metric, source_group, time_col=time_col, value_col=value_col
        )
        reference_points = _finite_profile_points(
            metric, reference_group, time_col=time_col, value_col=value_col
        )
        if len(source_points) < 3 or len(reference_points) < 3:
            raise ExperimentSpecMetricError(
                f"Dynamic vclz_moments metric {metric.name!r} profile "
                f"{_profile_label(group_values)} requires at least three finite source "
                "and reference observations."
            )
        try:
            result = moments.VCLz_moments(
                numpy.asarray([time for time, _ in reference_points], dtype=float),
                numpy.asarray([value for _, value in reference_points], dtype=float),
                numpy.asarray([time for time, _ in source_points], dtype=float),
                numpy.asarray([value for _, value in source_points], dtype=float),
                **kwargs,
            )
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"Dynamic vclz_moments metric {metric.name!r} failed for profile "
                f"{_profile_label(group_values)}: {exc}"
            ) from exc
        value, clz_used, flipflop, sensitivity, info = _unpack_vclz_result(result)
        if not math.isfinite(value) or value <= 0.0:
            raise ExperimentSpecMetricError(
                f"Dynamic vclz_moments metric {metric.name!r} produced non-physical "
                f"value {value!r} for profile {_profile_label(group_values)}."
            )
        row = dict(group_values)
        row.update(
            {
                "metric": metric.name,
                "kind": metric.kind,
                "value": value,
                "unit": metric.unit,
                "source_dataset": source_name,
                "reference_dataset": reference_name,
                "variable": variable,
                "reference_variable": reference_variable,
                "dose": dose.amount,
                "dose_unit": dose.unit,
                "reference_dose": reference_dose.amount,
                "reference_dose_unit": reference_dose.unit,
                "CLz": float(clz_used),
                "CLz_unit": clz.unit,
                "Vss_ref": None if vss_ref is None else vss_ref.amount,
                "Vss_ref_unit": None if vss_ref is None else vss_ref.unit,
                "vss_anchor_mode": _vss_anchor_mode(metric),
                "flipflop": bool(flipflop),
                "lambda_z_reference": _info_float(info, "lambda_z_iv"),
                "lambda_z_source": _info_float(info, "lambda_z_ev"),
                "eta_used": _info_float(info, "eta_used"),
                "theta_z": _info_float(info, "theta_z"),
                "depot_shape_used": info.get("depot_shape_used") if info else None,
                "tail_quality": info.get("tail_quality_class") if info else None,
                "sensitivity_vz": None if sensitivity is None else sensitivity.get("Vz"),
            }
        )
        rows.append(row)
    columns = [
        *source_group_by,
        "metric",
        "kind",
        "value",
        "unit",
        "source_dataset",
        "reference_dataset",
        "variable",
        "reference_variable",
        "dose",
        "dose_unit",
        "reference_dose",
        "reference_dose_unit",
        "CLz",
        "CLz_unit",
        "Vss_ref",
        "Vss_ref_unit",
        "vss_anchor_mode",
        "flipflop",
        "lambda_z_reference",
        "lambda_z_source",
        "eta_used",
        "theta_z",
        "depot_shape_used",
        "tail_quality",
        "sensitivity_vz",
    ]
    return pandas.DataFrame.from_records(rows, columns=columns)


def _default_dynamic_pair_group_by(source_table: Any, reference_table: Any) -> tuple[str, ...]:
    return tuple(
        column
        for column in ("CASE_IDX", "ID")
        if column in source_table.columns and column in reference_table.columns
    )


@dataclass(frozen=True)
class _MatchedDose:
    amount: float
    unit: str | None


def _explicit_dynamic_metric_dose(
    metric: LoweredMetricSpec,
    lowered: LoweredExperiment,
) -> _MatchedDose:
    return _explicit_metric_quantity(metric, lowered, "dose", lowered.spec.units.amount)


def _explicit_metric_quantity(
    metric: LoweredMetricSpec,
    lowered: LoweredExperiment,
    option_name: str,
    target_unit: str,
    *,
    allow_zero: bool = False,
) -> _MatchedDose:
    raw = _option_value_any(metric, option_name)
    if not isinstance(raw, str) or not raw.strip():
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} requires explicit "
            f"scalar option {option_name!r} with a unit."
        )
    units = importlib.import_module("core.ownSetting.units")
    unit = units.ureg.parse_units(target_unit)
    try:
        quantity = units.ureg.Quantity(raw)
        if bool(getattr(quantity, "dimensionless", False)):
            raise ValueError(f"{option_name} is unitless")
        amount = float(quantity.to(unit).magnitude)
    except Exception as exc:
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} option "
            f"{option_name!r} value {raw!r} is not convertible to unit {target_unit!r}: {exc}"
        ) from exc
    if not math.isfinite(amount) or amount < 0.0 or (amount == 0.0 and not allow_zero):
        sign = "non-negative" if allow_zero else "finite and positive"
        raise ExperimentSpecMetricError(
            f"Dynamic moment metric {metric.name!r} kind {metric.kind!r} option "
            f"{option_name!r} must be {sign}."
        )
    return _MatchedDose(amount=amount, unit=target_unit)


def _dynamic_vclz_kwargs(
    metric: LoweredMetricSpec,
    lowered: LoweredExperiment,
    *,
    clz: float,
    vss_ref: _MatchedDose | None,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "CLz": clz,
        "Vss_ref": None if vss_ref is None else vss_ref.amount,
        "vss_anchor_mode": _vss_anchor_mode(metric),
        "return_info": True,
        "sensitivity_analysis": _option_bool_any(metric, "sensitivity_analysis", default=False),
        "min_terminal_points": int(_option_float_any(metric, "min_terminal_points", default=3.0)),
        "r2_min": _option_float_any(metric, "r2_min", default=0.8),
        "require_monotonic_terminal": _option_bool_any(
            metric, "require_monotonic_terminal", default=True
        ),
        "flipflop_rtol": _option_float_any(metric, "flipflop_rtol", default=0.05),
        "fallback_to_vss": _option_bool_any(metric, "fallback_to_vss", default=False),
        "enforce_vz_ge_vss": _option_bool_any(metric, "enforce_vz_ge_vss", default=False),
    }
    depot_effective_dose = _option_string_any(metric, "depot_effective_dose")
    if depot_effective_dose is not None:
        kwargs["depot_effective_dose"] = _explicit_metric_quantity(
            metric, lowered, "depot_effective_dose", lowered.spec.units.amount
        ).amount
    depot_t_abs = _option_string_any(metric, "depot_t_abs")
    if depot_t_abs is not None:
        kwargs["depot_t_abs"] = _explicit_metric_quantity(
            metric, lowered, "depot_t_abs", lowered.spec.units.time
        ).amount
    depot_t_lag = _option_string_any(metric, "depot_t_lag")
    if depot_t_lag is not None:
        kwargs["depot_t_lag"] = _explicit_metric_quantity(
            metric, lowered, "depot_t_lag", lowered.spec.units.time, allow_zero=True
        ).amount
    depot_eta = _option_string_any(metric, "depot_eta")
    if depot_eta is not None:
        try:
            eta = float(depot_eta)
        except ValueError as exc:
            raise ExperimentSpecMetricError(
                f"Dynamic vclz_moments metric {metric.name!r} depot_eta must be numeric."
            ) from exc
        if not math.isfinite(eta) or eta <= 0.0:
            raise ExperimentSpecMetricError(
                f"Dynamic vclz_moments metric {metric.name!r} depot_eta must be finite "
                "and positive."
            )
        kwargs["depot_eta"] = eta
    depot_shape = _option_string_any(metric, "depot_shape")
    if depot_shape is not None:
        kwargs["depot_shape"] = depot_shape
    return kwargs


def _dose_events_table(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    dose_artifact_name: str,
) -> Any:
    artifact = dataset_artifacts.get(dose_artifact_name)
    if artifact is None:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} references dose_artifact "
            f"{dose_artifact_name!r}, but no built dataset artifact with that name exists."
        )
    if artifact.kind != "dose_events":
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} dose_artifact "
            f"{dose_artifact_name!r} has kind {artifact.kind!r}; expected 'dose_events'."
        )
    if "dose_events" not in artifact.tables:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} dose_artifact "
            f"{dose_artifact_name!r} has no 'dose_events' table."
        )
    return artifact.tables["dose_events"]


def _moment_group_by(metric: LoweredMetricSpec, table: Any) -> tuple[str, ...]:
    groups: list[str] = list(metric.group_by)
    for fallback in ("CASE_IDX", "ID"):
        if fallback in table.columns and fallback not in groups:
            groups.insert(0, fallback)
            break
    return tuple(groups)


def _match_single_dose(
    metric: LoweredMetricSpec,
    dose_table: Any,
    group_values: Mapping[str, Any],
    group_table: Any,
    *,
    dose_amount_col: str,
) -> _MatchedDose:
    selector = None
    match_keys: list[str] = []
    profile_first = group_table.iloc[0]
    candidates = dict(group_values)
    for key in ("ID", "arm", "regimen", "cohort", "subject_id"):
        if key not in candidates and key in group_table.columns:
            candidates[key] = profile_first[key]
    for key, value in candidates.items():
        if key not in dose_table.columns or key == "CASE_IDX":
            continue
        current = dose_table[key] == value
        selector = current if selector is None else selector & current
        match_keys.append(key)
    if selector is None:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} cannot match profile "
            f"{_profile_label(group_values)} to dose artifact rows; no shared metadata "
            "columns are available."
        )
    matches = dose_table[selector]
    if matches.empty:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} found no dose row for "
            f"profile {_profile_label(group_values)} using match column(s): "
            f"{', '.join(match_keys)}."
        )
    if len(matches) != 1:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} found {len(matches)} "
            f"dose rows for profile {_profile_label(group_values)}; multiple-dose "
            "profiles are not supported in phase 3C.1."
        )
    row = matches.iloc[0]
    try:
        amount = float(row[dose_amount_col])
    except (TypeError, ValueError) as exc:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} dose amount column "
            f"{dose_amount_col!r} for profile {_profile_label(group_values)} must be numeric."
        ) from exc
    if not math.isfinite(amount) or amount <= 0.0:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} dose amount for "
            f"profile {_profile_label(group_values)} must be finite and positive."
        )
    unit_col = _option_string(metric, "dose_unit_col") or "AMT_UNIT"
    unit = str(row[unit_col]) if unit_col in matches.columns and row[unit_col] is not None else None
    return _MatchedDose(amount=amount, unit=unit)


def _moment_metric_value(
    metric: LoweredMetricSpec,
    moments: Any,
    points: tuple[tuple[float, float], ...],
    dose: float,
) -> float:
    numpy = importlib.import_module("numpy")
    t = numpy.asarray([time for time, _ in points], dtype=float)
    c = numpy.asarray([value for _, value in points], dtype=float)
    kwargs = {
        "tail": False,
        "bioavailability": _option_float(metric, "bioavailability", default=1.0),
        "iv_bolus": _option_bool(metric, "iv_bolus", default=False),
    }
    if metric.kind == "cl_moments":
        value = moments.CL_moments(t, c, dose, **kwargs)
    elif metric.kind == "vss_moments":
        value = moments.Vss_moments(
            t,
            c,
            dose,
            t_inf=_option_float(metric, "t_inf", default=0.0),
            **kwargs,
        )[0]
    else:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} is not executable "
            "through the CL/Vss moment adapter."
        )
    value = float(value)
    if not math.isfinite(value) or value <= 0.0:
        raise ExperimentSpecMetricError(
            f"Moment metric {metric.name!r} kind {metric.kind!r} produced non-physical "
            f"value {value!r}."
        )
    return value


def _metric_concentration_variable(metric: LoweredMetricSpec) -> str | None:
    return (
        _option_string(metric, "variable")
        or _option_string(metric, "concentration_variable")
        or _option_string(metric, "concentration")
    )


def _moment_tail_requested(metric: LoweredMetricSpec) -> bool:
    return _option_bool(metric, "tail", default=False)


def _require_systemic_vss_profile(metric: LoweredMetricSpec) -> None:
    route = (_route_label(metric) or "").lower()
    dose_interpretation = _dose_interpretation(metric).lower()
    if route in {"iv", "systemic"} or dose_interpretation in {"systemic", "iv"}:
        return
    raise ExperimentSpecMetricError(
        f"vss_moments metric {metric.name!r} requires an unambiguous systemic/IV profile "
        "or explicitly supported dose/profile declaration; extravascular or ambiguous "
        "profiles are not supported in phase 3C.1."
    )


def _route_label(metric: LoweredMetricSpec) -> str | None:
    return _option_string(metric, "route")


def _dose_interpretation(metric: LoweredMetricSpec) -> str:
    return _option_string(metric, "dose_interpretation") or "administered"


def _profile_label(group_values: Mapping[str, Any]) -> str:
    if not group_values:
        return "<ungrouped>"
    return ", ".join(f"{key}={value!r}" for key, value in group_values.items())


def _compute_vclz_moment_metric(
    metric: LoweredMetricSpec,
    moments: Any,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
) -> Any:
    pandas = importlib.import_module("pandas")
    numpy = importlib.import_module("numpy")

    iv_dataset_name = _option_string_any(metric, "iv_dataset")
    ev_dataset_name = _option_string_any(metric, "ev_dataset")
    iv_variable = _option_string_any(metric, "iv_variable")
    ev_variable = _option_string_any(metric, "ev_variable")
    if not all((iv_dataset_name, ev_dataset_name, iv_variable, ev_variable)):
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} requires iv_dataset, iv_variable, "
            "ev_dataset, and ev_variable declarations."
        )
    iv_table = _long_data_table(metric, dataset_artifacts, str(iv_dataset_name), label="iv_dataset")
    ev_table = _long_data_table(metric, dataset_artifacts, str(ev_dataset_name), label="ev_dataset")
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    group_by = tuple(metric.group_by)

    iv_filtered = _filtered_profile_table(
        metric,
        iv_table,
        variable=str(iv_variable),
        prefix="iv",
        time_col=time_col,
        value_col=value_col,
        group_by=group_by,
    )
    ev_filtered = _filtered_profile_table(
        metric,
        ev_table,
        variable=str(ev_variable),
        prefix="ev",
        time_col=time_col,
        value_col=value_col,
        group_by=group_by,
    )
    iv_groups = _groups_by_key(iv_filtered, group_by)
    ev_groups = _groups_by_key(ev_filtered, group_by)
    if set(iv_groups) != set(ev_groups):
        missing_iv = tuple(key for key in ev_groups if key not in iv_groups)
        missing_ev = tuple(key for key in iv_groups if key not in ev_groups)
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} cannot pair IV/EV profiles one-to-one; "
            f"missing IV group(s): {missing_iv}; missing EV group(s): {missing_ev}."
        )

    vss_anchor_mode = _vss_anchor_mode(metric)
    rows: list[dict[str, Any]] = []
    for key, iv_group in iv_groups.items():
        ev_group = ev_groups[key]
        group_values = dict(zip(group_by, key, strict=True)) if group_by else {}
        iv_points = _finite_profile_points(metric, iv_group, time_col=time_col, value_col=value_col)
        ev_points = _finite_profile_points(metric, ev_group, time_col=time_col, value_col=value_col)
        if len(iv_points) < 3 or len(ev_points) < 3:
            raise ExperimentSpecMetricError(
                f"vclz_moments metric {metric.name!r} profile {_profile_label(group_values)} "
                "requires at least three finite IV and EV observations for terminal fitting."
            )
        clz, clz_source = _dependency_metric_value(
            metric,
            metric_artifacts,
            option_name="CLz_source",
            allowed_kinds={"clz_matrix"},
            group_values=group_values,
        )
        vss_ref = None
        vss_ref_source = None
        if vss_anchor_mode != "off" or _option_string_any(metric, "Vss_ref_source"):
            vss_ref, vss_ref_source = _dependency_metric_value(
                metric,
                metric_artifacts,
                option_name="Vss_ref_source",
                allowed_kinds={"vss_matrix", "vss_moments"},
                group_values=group_values,
            )

        kwargs = _vclz_kwargs(metric, clz=clz, vss_ref=vss_ref, vss_anchor_mode=vss_anchor_mode)
        try:
            result = moments.VCLz_moments(
                numpy.asarray([time for time, _ in iv_points], dtype=float),
                numpy.asarray([value for _, value in iv_points], dtype=float),
                numpy.asarray([time for time, _ in ev_points], dtype=float),
                numpy.asarray([value for _, value in ev_points], dtype=float),
                **kwargs,
            )
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"vclz_moments metric {metric.name!r} failed for profile "
                f"{_profile_label(group_values)}: {exc}"
            ) from exc
        value, clz_used, flipflop, sensitivity, info = _unpack_vclz_result(result)
        if not math.isfinite(value) or value <= 0.0:
            raise ExperimentSpecMetricError(
                f"vclz_moments metric {metric.name!r} produced non-physical value {value!r} "
                f"for profile {_profile_label(group_values)}."
            )
        row = dict(group_values)
        row.update(
            {
                "metric": metric.name,
                "kind": metric.kind,
                "value": value,
                "unit": metric.unit,
                "iv_dataset": iv_dataset_name,
                "ev_dataset": ev_dataset_name,
                "iv_variable": iv_variable,
                "ev_variable": ev_variable,
                "CLz": float(clz_used),
                "CLz_source": clz_source,
                "Vss_ref": None if vss_ref is None else float(vss_ref),
                "Vss_ref_source": vss_ref_source,
                "vss_anchor_mode": vss_anchor_mode,
                "flipflop": bool(flipflop),
                "lambda_z_iv": _info_float(info, "lambda_z_iv"),
                "lambda_z_ev": _info_float(info, "lambda_z_ev"),
                "eta_used": _info_float(info, "eta_used"),
                "theta_z": _info_float(info, "theta_z"),
                "depot_shape_used": info.get("depot_shape_used") if info else None,
                "tail_quality": info.get("tail_quality_class") if info else None,
                "sensitivity_vz": None if sensitivity is None else sensitivity.get("Vz"),
            }
        )
        rows.append(row)
    columns = [
        *group_by,
        "metric",
        "kind",
        "value",
        "unit",
        "iv_dataset",
        "ev_dataset",
        "iv_variable",
        "ev_variable",
        "CLz",
        "CLz_source",
        "Vss_ref",
        "Vss_ref_source",
        "vss_anchor_mode",
        "flipflop",
        "lambda_z_iv",
        "lambda_z_ev",
        "eta_used",
        "theta_z",
        "depot_shape_used",
        "tail_quality",
        "sensitivity_vz",
    ]
    return pandas.DataFrame.from_records(rows, columns=columns)


def _long_data_table(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
    dataset_name: str,
    *,
    label: str,
) -> Any:
    artifact = dataset_artifacts.get(dataset_name)
    if artifact is None:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {label} references unknown built dataset "
            f"{dataset_name!r}."
        )
    if artifact.kind != "long" or "data" not in artifact.tables:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {label} {dataset_name!r} must be a "
            "built long dataset with a 'data' table."
        )
    return artifact.tables["data"]


def _filtered_profile_table(
    metric: LoweredMetricSpec,
    table: Any,
    *,
    variable: str,
    prefix: str,
    time_col: str,
    value_col: str,
    group_by: tuple[str, ...],
) -> Any:
    required = ("VAR", time_col, value_col, *group_by)
    missing = tuple(column for column in required if column not in table.columns)
    if missing:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {prefix.upper()} profile requires "
            f"missing column(s): {', '.join(missing)}."
        )
    filtered = table[table["VAR"] == variable]
    for column, value in _filter_options(metric, prefix).items():
        if column not in filtered.columns:
            raise ExperimentSpecMetricError(
                f"vclz_moments metric {metric.name!r} {prefix}_filter column {column!r} "
                "is not available in the profile dataset."
            )
        filtered = filtered[filtered[column].astype(str) == str(value)]
    if filtered.empty:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {prefix.upper()} profile filter "
            f"matched no rows for variable {variable!r}."
        )
    return filtered


def _groups_by_key(table: Any, group_by: tuple[str, ...]) -> dict[tuple[Any, ...], Any]:
    if not group_by:
        return {(): table}
    return {
        tuple(group_values.values()): group for group_values, group in _iter_groups(table, group_by)
    }


def _dependency_metric_value(
    metric: LoweredMetricSpec,
    metric_artifacts: Mapping[str, ExperimentMetricArtifact],
    *,
    option_name: str,
    allowed_kinds: set[str],
    group_values: Mapping[str, Any],
) -> tuple[float, str]:
    source = _metric_source_option(metric, option_name)
    if source is None:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} requires {option_name} = metric <name>."
        )
    artifact = metric_artifacts.get(source)
    if artifact is None:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {option_name} references metric {source!r}, "
            "but it has not been computed. Declare dependency metrics earlier in METRICS."
        )
    if artifact.kind not in allowed_kinds:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {option_name} references metric "
            f"{source!r} of kind {artifact.kind!r}; expected one of {_available(tuple(allowed_kinds))}."
        )
    table = artifact.data
    matches = table
    for column, value in group_values.items():
        if column in matches.columns:
            matches = matches[matches[column] == value]
    filter_prefix = option_name.removesuffix("_source")
    for column, value in _filter_options(metric, filter_prefix).items():
        if column not in matches.columns:
            raise ExperimentSpecMetricError(
                f"vclz_moments metric {metric.name!r} {option_name} filter column "
                f"{column!r} is not available in dependency metric {source!r}."
            )
        matches = matches[matches[column].astype(str) == str(value)]
    if matches.empty:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {option_name} found no matching row "
            f"in dependency metric {source!r} for profile {_profile_label(group_values)}."
        )
    if len(matches) != 1:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {option_name} found {len(matches)} "
            f"matching rows in dependency metric {source!r} for profile "
            f"{_profile_label(group_values)}; dependency results must be unique."
        )
    value = float(matches.iloc[0]["value"])
    if not math.isfinite(value) or value <= 0.0:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} {option_name} dependency metric "
            f"{source!r} has non-physical value {value!r}."
        )
    return value, source


def _vclz_kwargs(
    metric: LoweredMetricSpec,
    *,
    clz: float,
    vss_ref: float | None,
    vss_anchor_mode: str,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "CLz": clz,
        "Vss_ref": vss_ref,
        "vss_anchor_mode": vss_anchor_mode,
        "return_info": True,
        "sensitivity_analysis": _option_bool_any(metric, "sensitivity_analysis", default=False),
        "min_terminal_points": int(_option_float_any(metric, "min_terminal_points", default=3.0)),
        "r2_min": _option_float_any(metric, "r2_min", default=0.8),
        "require_monotonic_terminal": _option_bool_any(
            metric, "require_monotonic_terminal", default=True
        ),
        "flipflop_rtol": _option_float_any(metric, "flipflop_rtol", default=0.05),
        "fallback_to_vss": _option_bool_any(metric, "fallback_to_vss", default=False),
        "enforce_vz_ge_vss": _option_bool_any(metric, "enforce_vz_ge_vss", default=False),
    }
    for option_name in ("depot_effective_dose", "depot_eta", "depot_t_abs", "depot_t_lag"):
        value = _option_string_any(metric, option_name)
        if value is not None:
            kwargs[option_name] = _option_float_any(metric, option_name, default=0.0)
    depot_shape = _option_string_any(metric, "depot_shape")
    if depot_shape is not None:
        kwargs["depot_shape"] = depot_shape
    return kwargs


def _unpack_vclz_result(
    result: Any,
) -> tuple[float, float, bool, Mapping[str, Any] | None, dict[str, Any]]:
    if len(result) == 5:
        value, clz_used, flipflop, sensitivity, info = result
        return float(value), float(clz_used), bool(flipflop), sensitivity, dict(info)
    if len(result) == 4:
        value, clz_used, flipflop, info = result
        return float(value), float(clz_used), bool(flipflop), None, dict(info)
    value, clz_used, flipflop = result
    return float(value), float(clz_used), bool(flipflop), None, {}


def _vss_anchor_mode(metric: LoweredMetricSpec) -> str:
    mode = _option_string_any(metric, "vss_anchor_mode") or "off"
    if mode not in {"off", "diagnostic", "classify"}:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} vss_anchor_mode must be one of "
            "'off', 'diagnostic', or 'classify'."
        )
    return mode


def _metric_source_option(metric: LoweredMetricSpec, option_name: str) -> str | None:
    raw = _option_string_any(metric, option_name)
    if raw is None:
        return None
    parts = raw.split()
    if len(parts) == 2 and parts[0] == "metric" and parts[1].strip():
        return parts[1]
    raise ExperimentSpecMetricError(
        f"vclz_moments metric {metric.name!r} option {option_name!r} must use "
        "'metric <name>' syntax."
    )


def _dataset_source_option(metric: LoweredMetricSpec, option_name: str) -> str:
    raw = _option_string_any(metric, option_name)
    if raw is None:
        raise ExperimentSpecMetricError(
            f"vclz_moments metric {metric.name!r} requires {option_name} = dataset <name>."
        )
    parts = raw.split()
    if len(parts) == 2 and parts[0] == "dataset" and parts[1].strip():
        return parts[1]
    raise ExperimentSpecMetricError(
        f"vclz_moments metric {metric.name!r} option {option_name!r} must use "
        "'dataset <name>' syntax."
    )


def _filter_options(metric: LoweredMetricSpec, prefix: str) -> dict[str, str]:
    prefix_norm = prefix.lower()
    out: dict[str, str] = {}
    direct = _option_string_any(metric, f"{prefix_norm}_filter")
    if direct:
        if ":" not in direct:
            raise ExperimentSpecMetricError(
                f"Metric {metric.name!r} option {prefix_norm}_filter must use column:value syntax."
            )
        column, value = direct.split(":", 1)
        out[column.strip()] = value.strip()
    for key, value in metric.options.items():
        key_text = str(key)
        key_norm = key_text.lower()
        marker = f"{prefix_norm}_filter_"
        if key_norm.startswith(marker):
            column = key_text[len(marker) :]
            if not column:
                raise ExperimentSpecMetricError(
                    f"Metric {metric.name!r} option {key_text!r} has an empty filter column."
                )
            out[column] = str(value)
    return out


def _info_float(info: Mapping[str, Any], key: str) -> float | None:
    if not info or key not in info:
        return None
    try:
        value = float(info[key])
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


@dataclass(frozen=True)
class _CentralObservable:
    central_idx: int
    volume: float


def _require_lti_metric_eligible(metric: LoweredMetricSpec, lowered: LoweredExperiment) -> None:
    engine = lowered.spec.execution.engine
    engine_value = engine.value if isinstance(engine, ExperimentEngine) else str(engine)
    if engine_value != ExperimentEngine.LIN.value:
        raise _non_lti_error(metric)
    linmodels = importlib.import_module("core.models_py.linmodels")
    if not isinstance(lowered.model, linmodels.LinModel):
        raise _non_lti_error(metric)


def _case_linear_system(metric: LoweredMetricSpec, lowered: LoweredExperiment, case: Any) -> Any:
    overrides = _model_parameter_overrides(lowered.model, getattr(case, "overrides", {}) or {})
    try:
        system = lowered.model.build(**overrides)
        variant = _metric_variant(metric, lowered)
        if variant == "core":
            system = system.core()
        elif variant == "extended":
            system = system.extended()
        else:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requests "
                f"unsupported variant {variant!r}; expected 'core' or 'extended'."
            )
        system = _apply_B_override(metric, lowered, system)
    except ExperimentSpecMetricError:
        raise
    except Exception as exc:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requires a "
            "linear/LTI model with accessible K/B matrices; nonlinear or hybrid "
            "experiments are not supported by this metric family."
        ) from exc
    _require_matrices(metric, system)
    return system


def _apply_B_override(metric: LoweredMetricSpec, lowered: LoweredExperiment, system: Any) -> Any:
    B_override = getattr(lowered.sim_spec, "B_override", None)
    if B_override is None:
        return system
    numpy = importlib.import_module("numpy")
    B_eff = numpy.asarray(B_override, dtype=float)
    if B_eff.ndim == 1:
        B_eff = B_eff.reshape(-1, 1)
    if B_eff.shape[0] != system.mats.K.shape[0]:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} cannot apply "
            f"B_override with shape {B_eff.shape}; expected first dimension "
            f"{system.mats.K.shape[0]} for variant {_metric_variant(metric, lowered)!r}."
        )
    meta = dict(system.mats.meta or {})
    meta["_B_override"] = True
    return replace(system, mats=replace(system.mats, B=B_eff, meta=meta))


def _require_matrices(metric: LoweredMetricSpec, system: Any) -> None:
    mats = getattr(system, "mats", None)
    if mats is None or getattr(mats, "K", None) is None or getattr(mats, "B", None) is None:
        raise _non_lti_error(metric)
    if len(getattr(mats.K, "shape", ())) != 2 or len(getattr(mats.B, "shape", ())) != 2:
        raise _non_lti_error(metric)


def _central_observable(metric: LoweredMetricSpec, system: Any) -> _CentralObservable:
    observable = _metric_observable(metric, system=system)
    if observable != "Cp":
        raise ExperimentSpecMetricError(
            f"Matrix metric {metric.name!r} currently supports only the central "
            f"concentration observable; observable {observable!r} is not supported "
            "for execution in phase 3B."
        )
    Cs = (system.mats.meta or {}).get("Cs") or {}
    C = Cs.get(observable)
    if C is None:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} references "
            f"observable {observable!r}, but the selected model variant does not expose "
            "an observable row for it."
        )
    numpy = importlib.import_module("numpy")
    row = numpy.asarray(C, dtype=float).reshape(-1)
    nonzero = numpy.flatnonzero(numpy.abs(row) > 1e-12)
    if len(nonzero) != 1:
        raise ExperimentSpecMetricError(
            f"Matrix metric {metric.name!r} currently supports only the central "
            f"concentration observable; observable {observable!r} is not supported "
            "for execution in phase 3B."
        )
    central_idx0 = int(nonzero[0])
    coefficient = float(row[central_idx0])
    if not math.isfinite(coefficient) or coefficient <= 0.0:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} could not resolve "
            f"a positive central concentration coefficient for observable {observable!r}."
        )
    return _CentralObservable(central_idx=central_idx0 + 1, volume=1.0 / coefficient)


def _input_index(metric: LoweredMetricSpec, system: Any) -> int:
    input_names = tuple((system.mats.meta or {}).get("input_names") or ())
    input_name = _option_string(metric, "input")
    if input_name is None:
        if len(input_names) == 1:
            return 1
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requires option "
            "'input' because the selected model variant has multiple input channels."
        )
    if input_name not in input_names:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} references unknown "
            f"input {input_name!r}. Available inputs: {_available(input_names)}."
        )
    return input_names.index(input_name) + 1


def _matrix_metric_value(
    metric: LoweredMetricSpec,
    ltimetrics: Any,
    *,
    K: Any,
    B: Any,
    central_idx: int,
    central_volume: float,
    input_index: int | None,
) -> float:
    if metric.kind == "vss_matrix":
        return float(
            ltimetrics.Vss_general_matrix(
                K, B, central_volume, central_idx=central_idx, j=input_index
            )
        )
    if metric.kind == "cl_matrix":
        return float(
            ltimetrics.CL_general_matrix(
                K, B, central_volume, central_idx=central_idx, j=input_index
            )
        )
    if metric.kind == "mrt_matrix":
        auc, _ = ltimetrics.AUC_AUMC_impulse_matrix(
            K, B, central_volume, central_idx=central_idx, j=input_index
        )
        if not math.isfinite(auc) or abs(auc) <= 1e-12:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} cannot compute "
                f"MRT because impulse AUC is non-finite or zero ({auc!r})."
            )
        value = float(ltimetrics.MRT_observable_matrix(
            K, B, central_volume, central_idx=central_idx, j=input_index
        ))
        if not math.isfinite(value) or value <= 0.0:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} produced "
                f"non-physical MRT {value!r}."
            )
        return value
    if metric.kind == "clz_matrix":
        return float(ltimetrics.CLz_general_matrix(K, central_volume, central_idx=central_idx))
    if metric.kind == "vz_terminal_matrix":
        return float(ltimetrics.Vz_no_flipflop_matrix(K, central_volume, central_idx=central_idx))
    raise ExperimentSpecMetricError(
        f"Metric {metric.name!r} kind {metric.kind!r} is not an executable Matrix/LTI metric."
    )


def _model_parameter_overrides(model: Any, overrides: Mapping[str, Any]) -> dict[str, Any]:
    params = getattr(model, "params", None)
    if is_dataclass(params):
        parameter_names = {field.name for field in fields(params)}
    else:
        parameter_names = set(getattr(params, "__dict__", {}))
    return {name: value for name, value in overrides.items() if name in parameter_names}


def _metric_variant(metric: LoweredMetricSpec, lowered: LoweredExperiment) -> str:
    return _option_string(metric, "variant") or str(lowered.model_contract.variant)


def _metric_observable(metric: LoweredMetricSpec, system: Any | None) -> str:
    observable = _option_string(metric, "observable")
    if observable:
        return observable
    if system is not None:
        names = tuple(((system.mats.meta or {}).get("Cs") or {}).keys())
        if "Cp" in names:
            return "Cp"
    return "Cp"


def _case_row(metric: LoweredMetricSpec, case: Any, *, case_idx: int) -> dict[str, Any]:
    meta = _case_metadata_with_aliases(getattr(case, "meta", {}) or {})
    row: dict[str, Any] = {"CASE_IDX": case_idx}
    if metric.group_by:
        for column in metric.group_by:
            if column == "CASE_IDX":
                continue
            if column not in meta:
                raise ExperimentSpecMetricError(
                    f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requested "
                    f"group_by metadata column {column!r}, but it is not available for "
                    f"case index {case_idx}. Available metadata: {_available(tuple(meta))}."
                )
            row[column] = meta[column]
        return row
    for key, value in meta.items():
        if key == "experimentspec_provenance":
            continue
        if isinstance(value, _SCALAR_META_TYPES):
            row[key] = value
    return row


def _case_metadata_with_aliases(meta: Mapping[str, Any]) -> dict[str, Any]:
    aliased = dict(meta)
    if "regimen" not in aliased:
        if "therapy_regimen_label" in aliased:
            aliased["regimen"] = aliased["therapy_regimen_label"]
        elif "therapy" in aliased:
            aliased["regimen"] = aliased["therapy"]
    if "cohort" not in aliased:
        label = aliased.get("label")
        if isinstance(label, str) and "/" in label:
            aliased["cohort"] = label.split("/", 1)[0]
    return aliased


def _case_label(case: Any) -> str:
    meta = _case_metadata_with_aliases(getattr(case, "meta", {}) or {})
    parts = [
        f"{key}={value!r}" for key, value in meta.items() if isinstance(value, _SCALAR_META_TYPES)
    ]
    return ", ".join(parts) if parts else "no scalar case metadata"


def _non_lti_error(metric: LoweredMetricSpec) -> ExperimentSpecMetricError:
    return ExperimentSpecMetricError(
        f"Matrix/LTI metric {metric.name!r} requires a linear/LTI model with accessible "
        "K/B matrices; nonlinear or hybrid experiments are not supported by this metric family."
    )


def _available(names: Sequence[str]) -> str:
    return ", ".join(repr(name) for name in names) if names else "<none>"


def _option_string(metric: LoweredMetricSpec, option_name: str) -> str | None:
    value = metric.options.get(option_name)
    return value if isinstance(value, str) and value.strip() else None


def _option_value_any(metric: LoweredMetricSpec, option_name: str) -> Any:
    option_norm = option_name.lower()
    for key, value in metric.options.items():
        if str(key).lower() == option_norm:
            return value
    return None


def _option_string_any(metric: LoweredMetricSpec, option_name: str) -> str | None:
    value = _option_value_any(metric, option_name)
    return value if isinstance(value, str) and value.strip() else None


def _option_strings(metric: LoweredMetricSpec, option_name: str) -> tuple[str, ...]:
    value = _option_value_any(metric, option_name)
    if isinstance(value, str) and value.strip():
        return (value,)
    if isinstance(value, tuple | list):
        return tuple(str(item) for item in value if isinstance(item, str) and item.strip())
    return ()


def _clearance_unit(lowered: LoweredExperiment) -> str:
    return f"{_volume_unit(lowered)}/{lowered.spec.units.time}"


def _volume_unit(lowered: LoweredExperiment) -> str:
    return lowered.spec.units.volume or "L"


def _option_float(metric: LoweredMetricSpec, option_name: str, *, default: float) -> float:
    value = metric.options.get(option_name)
    return _parse_option_float(metric, option_name, value, default=default)


def _option_float_any(metric: LoweredMetricSpec, option_name: str, *, default: float) -> float:
    value = _option_value_any(metric, option_name)
    return _parse_option_float(metric, option_name, value, default=default)


def _parse_option_float(
    metric: LoweredMetricSpec,
    option_name: str,
    value: Any,
    *,
    default: float,
) -> float:
    if value is None:
        return default
    if isinstance(value, bool):
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} option {option_name!r} must be numeric."
        )
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} option {option_name!r} must be numeric."
        ) from exc
    if not math.isfinite(parsed):
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} option {option_name!r} must be finite."
        )
    return parsed


def _option_bool(metric: LoweredMetricSpec, option_name: str, *, default: bool) -> bool:
    value = metric.options.get(option_name)
    return _parse_option_bool(metric, option_name, value, default=default)


def _option_bool_any(metric: LoweredMetricSpec, option_name: str, *, default: bool) -> bool:
    value = _option_value_any(metric, option_name)
    return _parse_option_bool(metric, option_name, value, default=default)


def _parse_option_bool(
    metric: LoweredMetricSpec,
    option_name: str,
    value: Any,
    *,
    default: bool,
) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0"}:
            return False
    raise ExperimentSpecMetricError(
        f"Metric {metric.name!r} kind {metric.kind!r} option {option_name!r} must be boolean."
    )


def _source_label(metric: LoweredMetricSpec) -> str:
    return (
        metric.source_type
        if metric.source_name is None
        else f"{metric.source_type} {metric.source_name}"
    )


__all__ = [
    "ExperimentMetricArtifact",
    "ExperimentSpecMetricError",
    "build_experiment_metric_artifacts",
    "build_experiment_metrics",
    "is_executable_dataset_metric",
    "is_executable_matrix_metric",
    "is_executable_moment_metric",
    "unsupported_matrix_option_names",
    "unsupported_metric_names",
]
