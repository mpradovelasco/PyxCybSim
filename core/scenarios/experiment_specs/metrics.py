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
            )
            continue
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} with source "
            f"{_source_label(metric)!r} is not executable in .experimentspec "
            "v0.3 phase 3B; supported metrics are dataset/profile metrics "
            "auc, aumc, cmax, tmax, clast with source = dataset <long_dataset> "
            "and Matrix/LTI metrics vss_matrix, vz_terminal_matrix, cl_matrix, "
            "clz_matrix, mrt_matrix with source = model."
        )
    return MappingProxyType(artifacts)


def _build_dataset_metric_artifact(
    metric: LoweredMetricSpec,
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> ExperimentMetricArtifact:
    dataset_name = metric.source_name
    dataset_artifact = dataset_artifacts.get(str(dataset_name))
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
    if "data" not in dataset_artifact.tables:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} references dataset "
            f"{dataset_name!r}, but the built artifact has no 'data' table."
        )
    table = _compute_dataset_metric(metric, dataset_artifact.tables["data"])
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
        },
    )


def _build_matrix_metric_artifact(
    metric: LoweredMetricSpec,
    *,
    lowered: LoweredExperiment | None,
    outcomes: Sequence[Any],
) -> ExperimentMetricArtifact:
    if lowered is None:
        raise ExperimentSpecMetricError(
            f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} requires lowered "
            "experiment context for case-specific matrix reconstruction."
        )
    table = _compute_matrix_metric(metric, lowered, outcomes)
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
        },
    )


def _compute_matrix_metric(
    metric: LoweredMetricSpec,
    lowered: LoweredExperiment,
    outcomes: Sequence[Any],
) -> Any:
    pandas = importlib.import_module("pandas")
    numpy = importlib.import_module("numpy")
    ltimetrics = importlib.import_module("core.metrics.ltimetrics")

    _require_lti_metric_eligible(metric, lowered)
    rows: list[dict[str, Any]] = []
    meta_columns: list[str] = []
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
        row = _case_row(metric, case, case_idx=case_idx)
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
) -> Mapping[str, Any]:
    """Return the compatibility mapping of metric name to result DataFrame."""

    artifacts = build_experiment_metric_artifacts(
        metric_specs,
        dataset_artifacts,
        lowered=lowered,
        outcomes=outcomes,
    )
    return MappingProxyType({name: artifact.data for name, artifact in artifacts.items()})


def is_executable_dataset_metric(metric: LoweredMetricSpec) -> bool:
    """Return whether a lowered metric is an executable dataset/profile metric."""

    return metric.kind in _SUPPORTED_DATASET_METRICS and metric.source_type == "dataset"


def is_executable_matrix_metric(metric: LoweredMetricSpec) -> bool:
    """Return whether a lowered metric is an executable Matrix/LTI metric."""

    return metric.kind in _SUPPORTED_MATRIX_METRICS and metric.source_type == "model"


def unsupported_metric_names(metric_specs: Sequence[LoweredMetricSpec]) -> tuple[str, ...]:
    """Return names of metric families phase 3B must reject before backend execution."""

    return tuple(
        metric.name
        for metric in metric_specs
        if not (is_executable_dataset_metric(metric) or is_executable_matrix_metric(metric))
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


def _compute_dataset_metric(metric: LoweredMetricSpec, table: Any) -> Any:
    pandas = importlib.import_module("pandas")
    variable = _option_string(metric, "variable")
    if variable is None:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} requires option 'variable'."
        )
    time_col = _option_string(metric, "time_col") or "TIME"
    value_col = _option_string(metric, "value_col") or "VALUE"
    id_col = _option_string(metric, "id_col") or "ID"
    required = ("VAR", time_col, value_col, id_col, *metric.group_by)
    missing = tuple(column for column in required if column not in table.columns)
    if missing:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} on dataset {metric.source_name!r} "
            f"requires missing column(s): {', '.join(missing)}."
        )

    filtered = table[table["VAR"] == variable]
    groups = _iter_groups(filtered, metric.group_by)
    rows: list[dict[str, Any]] = []
    for group_values, group_table in groups:
        points = _finite_profile_points(metric, group_table, time_col=time_col, value_col=value_col)
        value = _metric_value(metric, points)
        row = dict(group_values)
        row.update(
            {"metric": metric.name, "kind": metric.kind, "value": value, "unit": metric.unit}
        )
        rows.append(row)
    columns = [*metric.group_by, "metric", "kind", "value", "unit"]
    return pandas.DataFrame.from_records(rows, columns=columns)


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


def _metric_value(metric: LoweredMetricSpec, points: tuple[tuple[float, float], ...]) -> float:
    if metric.kind in {"auc", "aumc"}:
        if len(points) < 2:
            raise ExperimentSpecMetricError(
                f"Metric {metric.name!r} kind {metric.kind!r} requires at least two "
                "finite observations per group."
            )
        if metric.kind == "auc":
            return sum(
                0.5 * (left[1] + right[1]) * (right[0] - left[0])
                for left, right in zip(points, points[1:], strict=False)
            )
        return sum(
            0.5 * (left[0] * left[1] + right[0] * right[1]) * (right[0] - left[0])
            for left, right in zip(points, points[1:], strict=False)
        )
    if not points:
        raise ExperimentSpecMetricError(
            f"Metric {metric.name!r} kind {metric.kind!r} requires at least one finite "
            "observation per group."
        )
    if metric.kind == "cmax":
        return max(value for _, value in points)
    if metric.kind == "tmax":
        maximum = max(value for _, value in points)
        return next(time for time, value in points if value == maximum)
    if metric.kind == "clast":
        return points[-1][1]
    raise ExperimentSpecMetricError(
        f"Metric {metric.name!r} kind {metric.kind!r} is not an executable dataset/profile "
        "metric in v0.3 phase 3B."
    )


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
        auc, aumc = ltimetrics.AUC_AUMC_impulse_matrix(
            K, B, central_volume, central_idx=central_idx, j=input_index
        )
        if not math.isfinite(auc) or abs(auc) <= 1e-12:
            raise ExperimentSpecMetricError(
                f"Matrix/LTI metric {metric.name!r} kind {metric.kind!r} cannot compute "
                f"MRT because impulse AUC is non-finite or zero ({auc!r})."
            )
        value = float(aumc / auc)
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
        f"Metric {metric.name!r} kind {metric.kind!r} is not an executable Matrix/LTI "
        "metric in v0.3 phase 3B."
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
    "unsupported_matrix_option_names",
    "unsupported_metric_names",
]
