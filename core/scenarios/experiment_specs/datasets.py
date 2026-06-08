"""Construct declared experiment dataset/export artifacts from backend outcomes."""

from __future__ import annotations

import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from types import MappingProxyType
from typing import Any

from .diagnostics import ExperimentSpecError
from .lowering import LoweredDatasetSpec, LoweredDatasetVariableSpec, LoweredExperiment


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
