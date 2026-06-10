"""Construct declared experiment dataset/export artifacts from backend outcomes."""

from __future__ import annotations

import hashlib
import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from types import MappingProxyType
from typing import Any

from .diagnostics import ExperimentSpecError
from .lowering import (
    LoweredDatasetSpec,
    LoweredDatasetVariableSpec,
    LoweredExperiment,
    LoweredResidualErrorSpec,
)


class ExperimentSpecDatasetError(ExperimentSpecError):
    """Raised when a declared dataset artifact cannot be constructed."""


@dataclass(frozen=True)
class ExperimentDatasetArtifact:
    """One named dataset/export artifact containing one or more tables.

    Stable v0.1 table keys are ``data`` for long datasets, ``dose_events`` for
    dose-event tables, ``events`` for NONMEM-compatible tables, and
    ``conc``/``dose`` for PKNCA-compatible input tables.
    """

    name: str
    kind: str
    tables: Mapping[str, Any]
    provenance: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "tables", MappingProxyType(dict(self.tables)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def build_experiment_dataset_artifacts(
    lowered: LoweredExperiment,
    outcomes: Sequence[Any],
) -> Mapping[str, ExperimentDatasetArtifact]:
    """Build all declared artifacts deterministically in declaration order."""

    if lowered.dynamic_runtime is not None:
        return _build_dynamic_dataset_artifacts(lowered, outcomes)

    datasets_api = importlib.import_module("core.scenarios.datasets")
    artifacts: dict[str, ExperimentDatasetArtifact] = {}
    long_tables: dict[str, Any] = {}
    for dataset in lowered.dataset_specs:
        try:
            prepared = _prepare_outcome_metadata(
                outcomes,
                dataset,
                lowered.provenance["top_level_user_cohorts"],
            )
            tables = _build_tables(dataset, lowered, prepared, long_tables, datasets_api)
            artifact = ExperimentDatasetArtifact(
                name=dataset.name,
                kind=dataset.kind,
                tables=tables,
                provenance={
                    "experiment_name": lowered.spec.name,
                    "dataset_name": dataset.name,
                    "dataset_kind": dataset.kind,
                    "table_keys": tuple(tables),
                    "observations": dataset.observations,
                    "sample_time_unit": dataset.sample_time_unit,
                    "dose_time_unit": dataset.dose_time_unit,
                    "dose_amount_unit": dataset.dose_amount_unit,
                    "dose_rate_unit": dataset.dose_rate_unit,
                    "include_unit_cols": dataset.include_unit_cols,
                    "synthetic_root_used": lowered.provenance["synthetic_root_used"],
                    "synthetic_root_name": lowered.provenance["synthetic_root_name"],
                    "top_level_user_cohorts": lowered.provenance["top_level_user_cohorts"],
                },
            )
            artifacts[dataset.name] = artifact
            if dataset.kind == "long":
                long_tables[dataset.name] = artifact.tables["data"]
        except Exception as exc:
            dependency = (
                f" depending on {dataset.observations!r}"
                if dataset.observations is not None
                else ""
            )
            raise ExperimentSpecDatasetError(
                f"Could not construct dataset {dataset.name!r} of kind {dataset.kind!r}{dependency} "
                f"for experiment {lowered.spec.name!r}: {exc}"
            ) from exc
    return MappingProxyType(artifacts)


def _build_dynamic_dataset_artifacts(
    lowered: LoweredExperiment,
    outcomes: Sequence[Any],
) -> Mapping[str, ExperimentDatasetArtifact]:
    artifacts: dict[str, ExperimentDatasetArtifact] = {}
    for dataset in lowered.dataset_specs:
        try:
            if dataset.kind == "long":
                table = _dynamic_long_table(dataset, outcomes)
                table = _apply_residual_errors_to_long_table(lowered, dataset, table)
                tables = {"data": table}
            elif dataset.kind == "dynamic_events":
                table = _dynamic_events_table(lowered, dataset, outcomes)
                tables = {"dynamic_events": table}
            elif dataset.kind == "pknca_tables":
                tables = _dynamic_pknca_tables(dataset, artifacts)
            elif dataset.kind == "nonmem_events":
                tables = {"events": _dynamic_nonmem_events_table(dataset, artifacts)}
            else:
                raise ExperimentSpecDatasetError(
                    "Dynamic datasets support kind 'long', kind 'dynamic_events', "
                    "kind 'pknca_tables', and kind 'nonmem_events'; "
                    f"dataset {dataset.name!r} has kind {dataset.kind!r}."
                )
            artifacts[dataset.name] = ExperimentDatasetArtifact(
                name=dataset.name,
                kind=dataset.kind,
                tables=tables,
                provenance={
                    "experiment_name": lowered.spec.name,
                    "dataset_name": dataset.name,
                    "dataset_kind": dataset.kind,
                    "table_keys": tuple(tables),
                    "observations": dataset.observations,
                    "events": dataset.events,
                    "value_column": dataset.value_column,
                    "sample_time_unit": dataset.sample_time_unit,
                    "dose_time_unit": dataset.dose_time_unit,
                    "dose_amount_unit": dataset.dose_amount_unit,
                    "dose_rate_unit": dataset.dose_rate_unit,
                    "include_unit_cols": dataset.include_unit_cols,
                    "dynamic_runtime": lowered.dynamic_runtime.model_kind.value,
                },
            )
        except Exception as exc:
            raise ExperimentSpecDatasetError(
                f"Could not construct dynamic dataset {dataset.name!r} of kind "
                f"{dataset.kind!r} for experiment {lowered.spec.name!r}: {exc}"
            ) from exc
    return MappingProxyType(artifacts)


def _dynamic_long_table(dataset: LoweredDatasetSpec, outcomes: Sequence[Any]) -> Any:
    pandas = importlib.import_module("pandas")
    rows: list[dict[str, Any]] = []
    for outcome in outcomes:
        _require_dynamic_outcome(outcome)
        t_src = _dynamic_time_values(outcome, dataset.sample_time_unit)
        t_req = _dynamic_sample_times(dataset, t_src)
        base = _dynamic_base_row(dataset, outcome)
        for variable in dataset.variables:
            values, unit = _dynamic_variable_values(variable, outcome)
            sampled_values = _dynamic_sample_values(
                dataset,
                outcome,
                t_src,
                values,
                t_req,
            )
            for value, time_value in zip(sampled_values, t_req, strict=True):
                row = dict(base)
                row.update(
                    {
                        "TIME": float(time_value),
                        "VAR": variable.name,
                        "VALUE": float(value),
                        "UNIT": unit,
                        "LABEL": variable.label,
                    }
                )
                rows.append(row)
    columns = ["CASE_IDX", "ID", "TIME", "VAR", "VALUE", "UNIT", "LABEL", *dataset.meta_cols]
    return pandas.DataFrame.from_records(rows, columns=columns)


def _dynamic_events_table(
    lowered: LoweredExperiment,
    dataset: LoweredDatasetSpec,
    outcomes: Sequence[Any],
) -> Any:
    pandas = importlib.import_module("pandas")
    runtime = lowered.dynamic_runtime
    if runtime is None:
        raise ExperimentSpecDatasetError(
            "Dynamic event artifacts require a lowered nonlinear/hybrid runtime contract."
        )
    columns = [
        "CASE_IDX",
        "ID",
        "EVENT_IDX",
        "EVENT_KIND",
        "TIME",
        "TIME_UNIT",
        "TARGET_KIND",
        "TARGET",
        "AMOUNT",
        "AMOUNT_UNIT",
        "RATE",
        "RATE_UNIT",
        "DURATION",
        "DURATION_UNIT",
        "END_TIME",
        "TAG",
        "SOURCE",
        "SOURCE_REGIMEN",
        "SOURCE_EVENT",
        "SOURCE_ORDER",
        "REPEAT_INDEX",
        *dataset.meta_cols,
    ]
    rows: list[dict[str, Any]] = []
    for outcome in outcomes:
        _require_dynamic_outcome(outcome)
        base = _dynamic_base_row(dataset, outcome)
        events = tuple(
            sorted(
                (
                    *(
                        _dynamic_state_jump_event_row(
                            jump,
                            lowered=lowered,
                            dataset=dataset,
                        )
                        for jump in runtime.dynamic_state_jumps
                        if _dynamic_event_applies_to_outcome(jump, outcome)
                    ),
                    *(
                        _dynamic_infusion_event_row(
                            event,
                            lowered=lowered,
                            dataset=dataset,
                        )
                        for event in runtime.dynamic_input.infusions
                        if _dynamic_event_applies_to_outcome(event, outcome)
                    ),
                ),
                key=_dynamic_event_sort_key,
            )
        )
        for event_idx, event in enumerate(events):
            row = dict(base)
            row["EVENT_IDX"] = event_idx
            row.update(event)
            rows.append(row)
    return pandas.DataFrame.from_records(rows, columns=columns)


def _dynamic_state_jump_event_row(
    jump: Any,
    *,
    lowered: LoweredExperiment,
    dataset: LoweredDatasetSpec,
) -> dict[str, Any]:
    provenance = dict(jump.provenance)
    return {
        "EVENT_KIND": "state_jump",
        "TIME": float(jump.time),
        "TIME_UNIT": dataset.sample_time_unit,
        "TARGET_KIND": "state",
        "TARGET": jump.target_state,
        "AMOUNT": float(jump.amount),
        "AMOUNT_UNIT": lowered.spec.units.amount,
        "RATE": None,
        "RATE_UNIT": None,
        "DURATION": None,
        "DURATION_UNIT": None,
        "END_TIME": None,
        "TAG": provenance.get("tag"),
        "SOURCE": "regimen" if provenance.get("source") == "regimen" else "dynamic_state_jump",
        "SOURCE_REGIMEN": provenance.get("regimen"),
        "SOURCE_EVENT": provenance.get("event", jump.name),
        "SOURCE_ORDER": provenance.get("source_order"),
        "REPEAT_INDEX": provenance.get("repeat_index", 0),
    }


def _dynamic_infusion_event_row(
    event: Any,
    *,
    lowered: LoweredExperiment,
    dataset: LoweredDatasetSpec,
) -> dict[str, Any]:
    provenance = dict(event.provenance)
    return {
        "EVENT_KIND": "infusion",
        "TIME": float(event.start),
        "TIME_UNIT": dataset.sample_time_unit,
        "TARGET_KIND": "input",
        "TARGET": event.input_name,
        "AMOUNT": None if event.amount is None else float(event.amount),
        "AMOUNT_UNIT": lowered.spec.units.amount,
        "RATE": float(event.rate),
        "RATE_UNIT": lowered.spec.units.input,
        "DURATION": float(event.duration),
        "DURATION_UNIT": dataset.sample_time_unit,
        "END_TIME": float(event.end),
        "TAG": provenance.get("tag"),
        "SOURCE": "regimen" if provenance.get("source") == "regimen" else "dynamic_input_infusion",
        "SOURCE_REGIMEN": provenance.get("regimen"),
        "SOURCE_EVENT": provenance.get("event", event.name),
        "SOURCE_ORDER": provenance.get("source_order"),
        "REPEAT_INDEX": provenance.get("repeat_index", 0),
    }


def _dynamic_event_sort_key(row: Mapping[str, Any]) -> tuple[float, int, int, str, str]:
    source_order = row["SOURCE_ORDER"]
    repeat_index = row["REPEAT_INDEX"]
    return (
        float(row["TIME"]),
        int(source_order) if source_order is not None else 0,
        int(repeat_index) if repeat_index is not None else 0,
        str(row["EVENT_KIND"]),
        str(row["SOURCE_EVENT"]),
    )


def _dynamic_event_applies_to_outcome(event: Any, outcome: Any) -> bool:
    provenance = getattr(event, "provenance", {})
    if provenance.get("source") != "regimen":
        return True
    return provenance.get("regimen") == outcome.meta.get("regimen")


def _dynamic_pknca_tables(
    dataset: LoweredDatasetSpec,
    artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> Mapping[str, Any]:
    pandas = importlib.import_module("pandas")
    observations = _dynamic_observation_source(dataset, artifacts)
    events = _dynamic_event_source(dataset, artifacts)
    event_rows = _iter_dynamic_export_events(dataset, events)
    rows = _dynamic_selected_observation_rows(
        dataset,
        observations,
        variable=dataset.conc_var,
        value_label="conc_var",
    )
    _require_columns(rows, ("ID", "TIME", dataset.value_column, *dataset.meta_cols))
    conc = rows[["ID", "TIME", dataset.value_column, *dataset.meta_cols]].copy()
    conc = conc.rename(columns={dataset.value_column: "CONC"})
    conc = conc[["ID", "TIME", "CONC", *dataset.meta_cols]]
    dose_rows = [_dynamic_pknca_dose_row(dataset, event) for event in event_rows]
    base_cols = ["ID", "TIME", "DOSE", "RATE", "DUR"]
    if dataset.include_unit_cols:
        base_cols += ["TIME_UNIT", "DOSE_UNIT", "RATE_UNIT", "DUR_UNIT"]
    dose = pandas.DataFrame.from_records(dose_rows, columns=[*base_cols, *dataset.meta_cols])
    if not dose.empty:
        dose = dose.sort_values(["ID", "TIME"], kind="mergesort").reset_index(drop=True)
    return {"conc": conc.reset_index(drop=True), "dose": dose}


def _dynamic_nonmem_events_table(
    dataset: LoweredDatasetSpec,
    artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> Any:
    pandas = importlib.import_module("pandas")
    observations = _dynamic_observation_source(dataset, artifacts)
    events = _dynamic_event_source(dataset, artifacts)
    rows = _dynamic_selected_observation_rows(
        dataset,
        observations,
        variable=dataset.obs_var,
        value_label="obs_var",
    )
    _require_columns(rows, ("ID", "TIME", dataset.value_column, *dataset.meta_cols))
    obs = rows[["ID", "TIME", dataset.value_column, *dataset.meta_cols]].copy()
    obs["EVID"] = 0
    obs["AMT"] = 0.0
    obs["DV"] = obs[dataset.value_column].astype(float)
    obs["MDV"] = 0
    obs["CMT"] = 0
    obs["RATE"] = 0.0
    obs["DUR"] = 0.0
    obs["II"] = pandas.NA
    obs["ADDL"] = pandas.NA
    obs["SS"] = pandas.NA
    if dataset.include_unit_cols:
        obs["TIME_UNIT"] = pandas.NA
        obs["AMT_UNIT"] = pandas.NA
        obs["RATE_UNIT"] = pandas.NA
        obs["DUR_UNIT"] = pandas.NA
    if dataset.include_tag:
        obs["TAG"] = ""
    obs = obs[_dynamic_nonmem_columns(dataset)]
    event_rows = _iter_dynamic_export_events(dataset, events)
    _require_dynamic_target_cmt_matches(dataset, event_rows)
    dose = pandas.DataFrame.from_records(
        [_dynamic_nonmem_dose_row(dataset, event) for event in event_rows],
        columns=_dynamic_nonmem_columns(dataset),
    )
    combined = pandas.concat([dose, obs], ignore_index=True)
    return combined.sort_values(["ID", "TIME", "EVID"], kind="mergesort").reset_index(drop=True)


def _dynamic_observation_source(
    dataset: LoweredDatasetSpec,
    artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> Any:
    if not dataset.observations:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} requires observations."
        )
    artifact = artifacts.get(dataset.observations)
    if artifact is None:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} references observations "
            f"{dataset.observations!r}, but no earlier artifact with that name was built."
        )
    if artifact.kind != "long" or "data" not in artifact.tables:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} observations source "
            f"{dataset.observations!r} must be an earlier long dataset."
        )
    return artifact.tables["data"]


def _dynamic_event_source(
    dataset: LoweredDatasetSpec,
    artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> Any:
    if not dataset.events:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} requires events = <dynamic_events dataset>."
        )
    artifact = artifacts.get(dataset.events)
    if artifact is None:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} references events "
            f"{dataset.events!r}, but no earlier artifact with that name was built."
        )
    if artifact.kind != "dynamic_events" or "dynamic_events" not in artifact.tables:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} events source {dataset.events!r} "
            "must be an earlier dynamic_events artifact."
        )
    return artifact.tables["dynamic_events"]


def _dynamic_selected_observation_rows(
    dataset: LoweredDatasetSpec,
    observations: Any,
    *,
    variable: str | None,
    value_label: str,
) -> Any:
    if not variable:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} requires {value_label}."
        )
    _require_columns(observations, ("VAR", dataset.value_column))
    rows = observations[observations["VAR"] == variable].copy()
    if rows.empty:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} found no rows for {value_label}={variable!r}."
        )
    return rows


def _iter_dynamic_export_events(
    dataset: LoweredDatasetSpec, events: Any
) -> list[Mapping[str, Any]]:
    required = (
        "ID",
        "TIME",
        "EVENT_KIND",
        "TARGET",
        "AMOUNT",
        "RATE",
        "DURATION",
        "TIME_UNIT",
        "AMOUNT_UNIT",
        "RATE_UNIT",
        "DURATION_UNIT",
        *dataset.meta_cols,
    )
    _require_columns(events, required)
    rows = events.sort_values(["ID", "TIME", "EVENT_IDX"], kind="mergesort")
    return [dict(row) for _, row in rows.iterrows()]


def _dynamic_pknca_dose_row(
    dataset: LoweredDatasetSpec,
    event: Mapping[str, Any],
) -> dict[str, Any]:
    q = _dynamic_export_event_quantities(dataset, event, cmt=1)
    row = {
        "ID": event["ID"],
        "TIME": float(q["TIME"]),
        "DOSE": _required_export_quantity(q["DOSE"], dataset=dataset, column="DOSE"),
        "RATE": 0.0 if q["RATE"] is None else float(q["RATE"]),
        "DUR": 0.0 if q["DUR"] is None else float(q["DUR"]),
        **{key: event.get(key) for key in dataset.meta_cols},
    }
    if dataset.include_unit_cols:
        row.update(
            {
                "TIME_UNIT": q["TIME_UNIT"],
                "DOSE_UNIT": q["DOSE_UNIT"],
                "RATE_UNIT": q["RATE_UNIT"],
                "DUR_UNIT": q["DUR_UNIT"],
            }
        )
    return row


def _dynamic_nonmem_dose_row(
    dataset: LoweredDatasetSpec,
    event: Mapping[str, Any],
) -> dict[str, Any]:
    target = str(event["TARGET"])
    if target not in dataset.target_cmt:
        raise ExperimentSpecDatasetError(
            f"Dynamic NONMEM dataset {dataset.name!r} has no target_cmt mapping "
            f"for dynamic event target {target!r}; CMT is not inferred."
        )
    q = _dynamic_export_event_quantities(dataset, event, cmt=int(dataset.target_cmt[target]))
    row = {
        "ID": event["ID"],
        "TIME": float(q["TIME"]),
        "EVID": 1,
        "AMT": _required_export_quantity(q["AMT"], dataset=dataset, column="AMT"),
        "DV": 0.0,
        "MDV": 1,
        "CMT": int(dataset.target_cmt[target]),
        "RATE": 0.0 if q["RATE"] is None else float(q["RATE"]),
        "DUR": 0.0 if q["DUR"] is None else float(q["DUR"]),
        "II": None,
        "ADDL": None,
        "SS": None,
        **{key: event.get(key) for key in dataset.meta_cols},
    }
    if dataset.include_tag:
        row["TAG"] = "" if event.get("TAG") is None else str(event.get("TAG"))
    if dataset.include_unit_cols:
        row.update(
            {
                "TIME_UNIT": q["TIME_UNIT"],
                "AMT_UNIT": q["AMT_UNIT"],
                "RATE_UNIT": q["RATE_UNIT"],
                "DUR_UNIT": q["DUR_UNIT"],
            }
        )
    return row


def _require_dynamic_target_cmt_matches(
    dataset: LoweredDatasetSpec,
    events: Sequence[Mapping[str, Any]],
) -> None:
    event_targets = {str(event["TARGET"]) for event in events}
    missing = tuple(sorted(target for target in event_targets if target not in dataset.target_cmt))
    if missing:
        raise ExperimentSpecDatasetError(
            f"Dynamic NONMEM dataset {dataset.name!r} is missing target_cmt mapping "
            f"for dynamic event target(s): {', '.join(missing)}."
        )
    unused = tuple(sorted(target for target in dataset.target_cmt if target not in event_targets))
    if unused:
        raise ExperimentSpecDatasetError(
            f"Dynamic NONMEM dataset {dataset.name!r} target_cmt references target(s) "
            f"not present in dynamic event rows: {', '.join(unused)}."
        )


def _dynamic_nonmem_columns(dataset: LoweredDatasetSpec) -> list[str]:
    columns = [
        "ID",
        "TIME",
        "EVID",
        "AMT",
        "DV",
        "MDV",
        "CMT",
        "RATE",
        "DUR",
        "II",
        "ADDL",
        "SS",
    ]
    if dataset.include_tag:
        columns.append("TAG")
    if dataset.include_unit_cols:
        columns.extend(["TIME_UNIT", "AMT_UNIT", "RATE_UNIT", "DUR_UNIT"])
    columns.extend(dataset.meta_cols)
    return columns


def _dynamic_export_event_quantities(
    dataset: LoweredDatasetSpec,
    event: Mapping[str, Any],
    *,
    cmt: int,
) -> Mapping[str, Any]:
    dose_events = importlib.import_module("core.scenarios.dose_events")
    datasets_api = importlib.import_module("core.scenarios.datasets")
    amount = event.get("AMOUNT")
    if amount is None:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} cannot export event target "
            f"{event.get('TARGET')!r} at TIME={event.get('TIME')!r}: AMOUNT is missing."
        )
    rate = event.get("RATE")
    duration = event.get("DURATION")
    dose_event = dose_events.DoseEvent(
        time=float(event["TIME"]),
        cmt=int(cmt),
        amt=float(amount),
        rate=None if rate is None else float(rate),
        tinf=None if duration is None else float(duration),
        tag=event.get("TAG"),
        time_unit=event.get("TIME_UNIT"),
        amt_unit=event.get("AMOUNT_UNIT"),
        rate_unit=event.get("RATE_UNIT"),
    )
    dose_spec = datasets_api.DoseSpec(
        time_unit=dataset.dose_time_unit,
        dose_unit=dataset.dose_amount_unit,
        rate_unit=dataset.dose_rate_unit,
        include_unit_cols=dataset.include_unit_cols,
    )
    return datasets_api._export_dose_event_quantities(dose_event, dose_spec=dose_spec)


def _required_export_quantity(value: Any, *, dataset: LoweredDatasetSpec, column: str) -> float:
    if value is None:
        raise ExperimentSpecDatasetError(
            f"Dynamic export dataset {dataset.name!r} could not populate required "
            f"{column} value from dynamic event rows."
        )
    return float(value)


def _require_columns(table: Any, columns: Sequence[str | None]) -> None:
    missing = tuple(column for column in columns if column and column not in table.columns)
    if missing:
        raise ExperimentSpecDatasetError(
            f"Required source column(s) are missing for dynamic export: {', '.join(missing)}."
        )


def _require_dynamic_outcome(outcome: Any) -> None:
    from .dynamic import DynamicRunOutcome

    if not isinstance(outcome, DynamicRunOutcome):
        raise ExperimentSpecDatasetError(
            f"Dynamic dataset extraction expected DynamicRunOutcome, got {type(outcome).__name__}."
        )


def _dynamic_time_values(outcome: Any, unit: str) -> Any:
    np = importlib.import_module("numpy")
    times = outcome.t
    if hasattr(times, "to"):
        times = times.to(unit).magnitude
    return np.asarray(times, dtype=float)


def _dynamic_sample_times(dataset: LoweredDatasetSpec, t_src: Any) -> Any:
    np = importlib.import_module("numpy")
    if dataset.sample_times is None:
        return t_src
    requested = np.asarray(tuple(dataset.sample_times), dtype=float)
    if requested.size and (requested[0] < t_src[0] or requested[-1] > t_src[-1]):
        raise ExperimentSpecDatasetError(
            f"Dynamic dataset {dataset.name!r} sample_times must lie within the executed "
            "time grid; extrapolation is not supported in v0.4 phase 8."
        )
    return requested


def _dynamic_sample_values(
    dataset: LoweredDatasetSpec,
    outcome: Any,
    t_src: Any,
    values: Any,
    t_req: Any,
) -> Any:
    np = importlib.import_module("numpy")
    source = np.asarray(values, dtype=float)
    requested = np.asarray(t_req, dtype=float)
    if requested.size == 0:
        return requested
    exact = _dynamic_exact_sample_values(dataset, t_src, source, requested)
    if exact is not None:
        return exact
    if not dataset.interp_explicit or dataset.interp != "linear":
        raise ExperimentSpecDatasetError(
            f"Dynamic dataset {dataset.name!r} sample_times must be a subset of the "
            "executed time grid unless interp = linear is declared; extrapolation is not "
            "supported."
        )
    return _dynamic_linear_interpolate_values(dataset, outcome, t_src, source, requested)


def _dynamic_exact_sample_values(
    dataset: LoweredDatasetSpec, t_src: Any, values: Any, t_req: Any
) -> Any:
    np = importlib.import_module("numpy")
    sampled: list[float] = []
    indices: list[int] = []
    tolerance = max(float(dataset.tol), 1e-12)
    for value in t_req:
        matches = np.where(np.abs(t_src - value) <= tolerance)[0]
        if matches.size != 1:
            return None
        indices.append(int(matches[0]))
    sampled.extend(float(values[index]) for index in indices)
    return np.asarray(sampled, dtype=float)


def _dynamic_linear_interpolate_values(
    dataset: LoweredDatasetSpec,
    outcome: Any,
    t_src: Any,
    values: Any,
    t_req: Any,
) -> Any:
    np = importlib.import_module("numpy")
    sampled: list[float] = []
    tolerance = max(float(dataset.tol), 1e-12)
    discontinuities = tuple(float(value) for value in outcome.discontinuity_times)
    for time_value in t_req:
        exact_matches = np.where(np.abs(t_src - time_value) <= tolerance)[0]
        if exact_matches.size == 1:
            sampled.append(float(values[int(exact_matches[0])]))
            continue
        right = int(np.searchsorted(t_src, time_value, side="right"))
        left = right - 1
        if left < 0 or right >= len(t_src):
            raise ExperimentSpecDatasetError(
                f"Dynamic dataset {dataset.name!r} sample_times must lie within the executed "
                "time grid; extrapolation is not supported in v0.4 phase 8."
            )
        left_time = float(t_src[left])
        right_time = float(t_src[right])
        blocked = tuple(
            jump_time
            for jump_time in discontinuities
            if left_time + tolerance < jump_time <= right_time + tolerance
        )
        if blocked:
            raise ExperimentSpecDatasetError(
                f"Dynamic dataset {dataset.name!r} cannot interpolate sample time "
                f"{float(time_value):g} across state discontinuity at {blocked[0]:g}; "
                "pre-jump values are not available in v0.4 phase 8."
            )
        fraction = (float(time_value) - left_time) / (right_time - left_time)
        sampled.append(
            float(values[left]) + fraction * (float(values[right]) - float(values[left]))
        )
    return np.asarray(sampled, dtype=float)


def _dynamic_base_row(dataset: LoweredDatasetSpec, outcome: Any) -> dict[str, Any]:
    missing = tuple(key for key in dataset.meta_cols if key not in outcome.meta)
    if missing:
        raise ExperimentSpecDatasetError(
            "Requested metadata column(s) are unavailable after dynamic execution: "
            f"{', '.join(missing)}"
        )
    return {
        "CASE_IDX": outcome.case_idx,
        "ID": outcome.meta.get(dataset.id_from_meta, outcome.case_idx),
        **{key: outcome.meta[key] for key in dataset.meta_cols},
    }


def _dynamic_variable_values(
    variable: LoweredDatasetVariableSpec,
    outcome: Any,
) -> tuple[Any, str | None]:
    np = importlib.import_module("numpy")
    if variable.source_kind == "output":
        observable = variable.refs[0] if variable.refs else variable.name
        if observable not in outcome.outputs:
            raise ExperimentSpecDatasetError(
                f"Dynamic observable {observable!r} is not available for dataset extraction "
                "because the DynamicRunOutcome does not include that output trajectory."
            )
        values = outcome.outputs[observable]
        unit: str | None = outcome.output_units.get(observable)
        if hasattr(values, "to"):
            if variable.target_unit is not None:
                values = values.to(variable.target_unit)
            unit = str(values.units)
            values = values.magnitude
        elif variable.target_unit is not None:
            raise ExperimentSpecDatasetError(
                f"Dynamic observable trajectory for {observable!r} is unitless but target "
                f"unit {variable.target_unit!r} was declared."
            )
        values = np.asarray(values, dtype=float)
        if values.ndim != 1:
            raise ExperimentSpecDatasetError(
                f"Dynamic observable {observable!r} trajectory must be one-dimensional; "
                f"got shape {values.shape}."
            )
        return values, (variable.target_unit or unit)
    if variable.source_kind != "state":
        raise ExperimentSpecDatasetError(
            "Dynamic datasets support state:<name> and output:<name> variables only "
            "in v0.4 phase 7; "
            f"variable {variable.name!r} uses {variable.source_kind!r}."
        )
    state = variable.refs[0]
    if state not in outcome.state_names:
        raise ExperimentSpecDatasetError(
            f"Dynamic dataset variable {variable.name!r} references unknown state {state!r}. "
            f"Available states: {', '.join(outcome.state_names)}."
        )
    index = outcome.state_names.index(state)
    values = outcome.A[:, index]
    unit: str | None = None
    if hasattr(values, "to"):
        if variable.target_unit is not None:
            values = values.to(variable.target_unit)
        unit = str(values.units)
        values = values.magnitude
    elif variable.target_unit is not None:
        raise ExperimentSpecDatasetError(
            f"Dynamic state trajectory for {state!r} is unitless but target unit "
            f"{variable.target_unit!r} was declared."
        )
    return np.asarray(values, dtype=float), (variable.target_unit or unit)


def build_experiment_datasets(
    lowered: LoweredExperiment,
    outcomes: Sequence[Any],
) -> Mapping[str, Any]:
    """Return the stage-7 compatibility mapping of long datasets to DataFrames."""

    artifacts = build_experiment_dataset_artifacts(lowered, outcomes)
    return MappingProxyType(
        {
            name: artifact.tables["data"]
            for name, artifact in artifacts.items()
            if artifact.kind == "long"
        }
    )


def _build_tables(
    dataset: LoweredDatasetSpec,
    lowered: LoweredExperiment,
    outcomes: Sequence[Any],
    long_tables: Mapping[str, Any],
    datasets_api: Any,
) -> Mapping[str, Any]:
    dose_spec = datasets_api.DoseSpec(
        time_unit=dataset.dose_time_unit,
        dose_unit=dataset.dose_amount_unit,
        rate_unit=dataset.dose_rate_unit,
        include_unit_cols=dataset.include_unit_cols,
    )
    if dataset.kind == "long":
        vars = tuple(
            _to_var_spec(item, lowered, datasets_api.VarSpec) for item in dataset.variables
        )
        table = datasets_api.outcomes_to_long_dataframe(
            outcomes,
            vars=vars,
            id_from_meta=dataset.id_from_meta,
            meta_cols=dataset.meta_cols,
            sample_times=dataset.sample_times,
            tol=dataset.tol,
            interp=dataset.interp,
            include_failed=dataset.include_failed,
        )
        table = _apply_residual_errors_to_long_table(lowered, dataset, table)
        return {"data": table}
    if dataset.kind == "dose_events":
        return {"dose_events": _dose_event_table(dataset, outcomes, datasets_api, dose_spec)}
    observations = long_tables[dataset.observations]
    if dataset.kind == "nonmem_events":
        return {
            "events": datasets_api.to_nonmem_events(
                observations,
                outcomes,
                obs_var=dataset.obs_var,
                id_col=dataset.id_col,
                time_col=dataset.time_col,
                meta_cols=dataset.meta_cols,
                include_tag=dataset.include_tag,
                require_exportable_regimen=dataset.require_exportable_regimen,
                expand_addl=dataset.expand_addl,
                dose_spec=dose_spec,
                include_unit_cols=dataset.include_unit_cols,
            )
        }
    if dataset.kind == "pknca_tables":
        return datasets_api.to_pknca_tables(
            observations,
            outcomes,
            conc_var=dataset.conc_var,
            id_col=dataset.id_col,
            time_col=dataset.time_col,
            meta_cols=dataset.meta_cols,
            require_exportable_regimen=dataset.require_exportable_regimen,
            dose_spec=dose_spec,
            include_unit_cols=dataset.include_unit_cols,
        )
    raise ExperimentSpecDatasetError(f"Unsupported lowered dataset kind {dataset.kind!r}.")


def _apply_residual_errors_to_long_table(
    lowered: LoweredExperiment,
    dataset: LoweredDatasetSpec,
    table: Any,
) -> Any:
    residuals = tuple(
        residual
        for residual in lowered.residual_error_specs
        if residual.target_dataset == dataset.name
    )
    if not residuals:
        return table
    if dataset.kind != "long":
        raise ExperimentSpecDatasetError(
            f"RESIDUAL_ERROR declarations can target only long datasets; "
            f"dataset {dataset.name!r} has kind {dataset.kind!r}."
        )
    residual_by_var: dict[str, LoweredResidualErrorSpec] = {}
    for residual in residuals:
        previous = residual_by_var.setdefault(residual.target_variable, residual)
        if previous is not residual:
            raise ExperimentSpecDatasetError(
                f"Multiple RESIDUAL_ERROR declarations target dataset {dataset.name!r} "
                f"variable {residual.target_variable!r}; only one residual model per "
                "dataset variable is supported."
            )
    missing = [name for name in residual_by_var if name not in set(table["VAR"])]
    if missing:
        raise ExperimentSpecDatasetError(
            f"RESIDUAL_ERROR target variable(s) are absent from built dataset "
            f"{dataset.name!r}: {', '.join(missing)}."
        )

    observed = table.copy()
    observed["OBS_VALUE"] = observed["VALUE"]
    observed["OBS_UNIT"] = observed["UNIT"] if "UNIT" in observed.columns else None
    observed["RESIDUAL_MODEL"] = None
    observed["RESIDUAL_SEED"] = None
    observed["EPS_ADD"] = None
    observed["EPS_PROP"] = None
    observed["EPS_LOG"] = None

    for row_index, row in observed.iterrows():
        variable = str(row["VAR"])
        residual = residual_by_var.get(variable)
        if residual is None:
            continue
        clean_value = float(row["VALUE"])
        if not _is_finite_number(clean_value):
            raise ExperimentSpecDatasetError(
                f"RESIDUAL_ERROR {residual.name!r} cannot be applied to non-finite "
                f"VALUE in dataset {dataset.name!r} variable {variable!r}."
            )
        effective_seed = _residual_row_seed(residual, dataset, row, row_index)
        eps_add, eps_prop, eps_log, obs_value = _residual_observed_value(
            residual,
            dataset=dataset,
            variable=variable,
            clean_value=clean_value,
            effective_seed=effective_seed,
        )
        observed.at[row_index, "OBS_VALUE"] = obs_value
        observed.at[row_index, "OBS_UNIT"] = row["UNIT"] if "UNIT" in observed.columns else None
        observed.at[row_index, "RESIDUAL_MODEL"] = residual.name
        observed.at[row_index, "RESIDUAL_SEED"] = effective_seed
        observed.at[row_index, "EPS_ADD"] = eps_add
        observed.at[row_index, "EPS_PROP"] = eps_prop
        observed.at[row_index, "EPS_LOG"] = eps_log
    return observed


def _residual_observed_value(
    residual: LoweredResidualErrorSpec,
    *,
    dataset: LoweredDatasetSpec,
    variable: str,
    clean_value: float,
    effective_seed: int,
) -> tuple[float | None, float | None, float | None, float]:
    np = importlib.import_module("numpy")
    rng = np.random.default_rng(effective_seed)
    if residual.kind == "none":
        return None, None, None, clean_value
    if residual.kind == "additive":
        eps_add = float(rng.normal(0.0, float(residual.sigma_add)))
        return eps_add, None, None, clean_value + eps_add
    if residual.kind == "proportional":
        eps_prop = float(rng.normal(0.0, float(residual.sigma_prop)))
        return None, eps_prop, None, clean_value * (1.0 + eps_prop)
    if residual.kind == "combined":
        eps_add = float(rng.normal(0.0, float(residual.sigma_add)))
        eps_prop = float(rng.normal(0.0, float(residual.sigma_prop)))
        return eps_add, eps_prop, None, clean_value + eps_add + clean_value * eps_prop
    if residual.kind == "lognormal":
        if clean_value <= 0.0:
            raise ExperimentSpecDatasetError(
                f"RESIDUAL_ERROR {residual.name!r} with kind 'lognormal' requires "
                f"positive clean VALUE for dataset {dataset.name!r} variable {variable!r}."
            )
        eps_log = float(rng.normal(0.0, float(residual.sigma_log)))
        return None, None, eps_log, float(clean_value * np.exp(eps_log))
    raise ExperimentSpecDatasetError(f"Unsupported lowered RESIDUAL_ERROR kind {residual.kind!r}.")


def _residual_row_seed(
    residual: LoweredResidualErrorSpec,
    dataset: LoweredDatasetSpec,
    row: Any,
    row_index: Any,
) -> int:
    base_seed = residual.seed if residual.seed is not None else 0
    parts = (
        str(base_seed),
        residual.name,
        dataset.name,
        residual.target_variable,
        _stable_seed_part(row.get("CASE_IDX")),
        _stable_seed_part(row.get("ID")),
        _stable_seed_part(row.get("TIME")),
        _stable_seed_part(row_index),
    )
    payload = "\x1f".join(parts).encode("utf-8")
    digest = hashlib.blake2b(payload, digest_size=8).digest()
    return int.from_bytes(digest, byteorder="little", signed=False) & ((1 << 63) - 1)


def _stable_seed_part(value: Any) -> str:
    if value is None:
        return "<none>"
    return repr(value)


def _is_finite_number(value: float) -> bool:
    np = importlib.import_module("numpy")
    return bool(np.isfinite(value))


def _dose_event_table(
    dataset: LoweredDatasetSpec,
    outcomes: Sequence[Any],
    datasets_api: Any,
    dose_spec: Any,
) -> Any:
    pandas = importlib.import_module("pandas")
    runners = importlib.import_module("core.scenarios.runners")
    dose_events = importlib.import_module("core.scenarios.dose_events")
    columns = [
        "ID",
        "TIME",
        "EVID",
        "CMT",
        "AMT",
        "RATE",
        "DUR",
        "II",
        "ADDL",
        "SS",
        "TAG",
        *dataset.meta_cols,
    ]
    if dataset.include_unit_cols:
        columns.extend(["TIME_UNIT", "AMT_UNIT", "RATE_UNIT", "DUR_UNIT"])
    rows: list[dict[str, Any]] = []
    for case_index, outcome in enumerate(outcomes):
        if not isinstance(outcome, runners.ResultCase):
            continue
        identifier = outcome.case.meta.get(dataset.id_from_meta, case_index)
        for event in datasets_api.extract_case_events(outcome):
            if not isinstance(event, dose_events.DoseEvent):
                raise ValueError("Only finite DoseEvent records are exportable in v0.1.")
            # No public standalone dose-event export helper exists. Keep this private
            # conversion dependency localized so it can be replaced in one place.
            values = datasets_api._export_dose_event_quantities(event, dose_spec=dose_spec)
            row = {
                "ID": identifier,
                "TIME": values["TIME"],
                "EVID": event.evid,
                "CMT": event.cmt,
                "AMT": values["AMT"],
                "RATE": values["RATE"],
                "DUR": values["DUR"],
                "II": values["II"],
                "ADDL": event.addl,
                "SS": event.ss,
                "TAG": event.tag,
                **{key: outcome.case.meta[key] for key in dataset.meta_cols},
            }
            if dataset.include_unit_cols:
                row.update(
                    {
                        "TIME_UNIT": values["TIME_UNIT"],
                        "AMT_UNIT": values["AMT_UNIT"],
                        "RATE_UNIT": values["RATE_UNIT"],
                        "DUR_UNIT": values["DUR_UNIT"],
                    }
                )
            rows.append(row)
    return pandas.DataFrame.from_records(rows, columns=columns)


def _to_var_spec(
    variable: LoweredDatasetVariableSpec, lowered: LoweredExperiment, VarSpec: Any
) -> Any:
    state_names = lowered.model_contract.state_names
    if variable.source_kind == "state":
        extractor = partial(
            _extract_states,
            indices=(state_names.index(variable.refs[0]),),
            require_unit=variable.target_unit is not None,
        )
    elif variable.source_kind == "state_sum":
        extractor = partial(
            _extract_states,
            indices=tuple(state_names.index(ref) for ref in variable.refs),
            require_unit=variable.target_unit is not None,
        )
    elif variable.source_kind == "output":
        extractor = partial(
            _extract_observable,
            model=lowered.model,
            variant=lowered.model_contract.variant,
            observable=variable.refs[0],
            require_unit=variable.target_unit is not None,
        )
    else:
        raise ExperimentSpecDatasetError(
            f"Unsupported lowered dataset extractor {variable.source_kind!r}."
        )
    return VarSpec(
        name=variable.name,
        extractor=extractor,
        target_unit=variable.target_unit,
        label=variable.label,
    )


def _extract_states(
    t: Any,
    result: Any,
    *,
    indices: tuple[int, ...],
    require_unit: bool,
) -> Any:
    if require_unit and not hasattr(result.A, "units"):
        raise ValueError("State trajectory is unitless but a target unit was declared.")
    values = result.A[:, indices[0]]
    for index in indices[1:]:
        values = values + result.A[:, index]
    return values


def _extract_observable(
    t: Any,
    result: Any,
    *,
    model: Any,
    variant: str | None,
    observable: str,
    require_unit: bool,
) -> Any:
    system = model.build(**dict(result.job.overrides or {}))
    if variant == "core":
        system = system.core()
    elif variant == "extended":
        system = system.extended()
    meta = system.mats.meta or {}
    Cs = meta.get("Cs") or {}
    if observable not in Cs:
        raise KeyError(f"Observable {observable!r} is unavailable in the selected model variant.")
    magnitudes = getattr(result.A, "magnitude", result.A)
    values = (Cs[observable] @ magnitudes.T).reshape(-1)
    unit = (meta.get("observable_units") or {}).get(observable)
    if unit is None:
        if require_unit:
            raise ValueError(
                f"Observable {observable!r} has no trusted source unit but a target unit was declared."
            )
        return values
    ureg = importlib.import_module("core.ownSetting.units").ureg
    return ureg.Quantity(values, unit)


def _prepare_outcome_metadata(
    outcomes: Sequence[Any],
    dataset: LoweredDatasetSpec,
    user_cohorts: Sequence[str],
) -> tuple[Any, ...]:
    runners = importlib.import_module("core.scenarios.runners")
    sweeps = importlib.import_module("core.scenarios.sweeps")
    prepared: list[Any] = []
    for outcome in outcomes:
        if not isinstance(outcome, runners.ResultCase):
            prepared.append(outcome)
            continue
        meta = dict(outcome.case.meta)
        if "cohort" in dataset.meta_cols and "cohort" not in meta:
            meta["cohort"] = _cohort_from_path(meta.get("path", ()), user_cohorts)
        if "regimen" in dataset.meta_cols and "regimen" not in meta:
            meta["regimen"] = meta.get("therapy_regimen_label") or meta.get("cohort_regimen_label")
        missing = tuple(key for key in dataset.meta_cols if key not in meta or meta[key] is None)
        if missing:
            raise KeyError(
                f"Requested metadata column(s) are unavailable after execution: {', '.join(missing)}"
            )
        case = sweeps.Case(overrides=dict(outcome.case.overrides), meta=meta)
        prepared.append(replace(outcome, case=case))
    return tuple(prepared)


def _cohort_from_path(path: Sequence[Any], user_cohorts: Sequence[str]) -> str | None:
    names = set(user_cohorts)
    for entry in path:
        if isinstance(entry, tuple) and entry and entry[0] in names:
            return str(entry[0])
    return None


__all__ = [
    "ExperimentDatasetArtifact",
    "ExperimentSpecDatasetError",
    "build_experiment_dataset_artifacts",
    "build_experiment_datasets",
]
