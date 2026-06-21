"""Explicit dataset bridge for normalized external simulation outcomes.

This module is pure: it consumes PyxCybSim-owned external outcome contracts and
produces tabular data. It does not execute FMUs, call OpenModelica, or convert
external results into internal ``core.scenarios`` result objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

import pandas as pd

from core.ownSetting.units import convert_scalar_unit, normalize_unit_like

from .external_adapter import ExternalDiagnostic, ExternalSimulationOutcome, ExternalVariableRef
from .external_runner import ExternalBatchResult, ExternalFailedCase


BridgeUnitPolicy = Literal["preserve", "require_exact", "convert"]
BridgeFailurePolicy = Literal["exclude", "error", "diagnostics"]

BRIDGED_LONG_COLUMNS = (
    "CASE_IDX",
    "ID",
    "TIME",
    "VAR",
    "VALUE",
    "UNIT",
    "LABEL",
    "ROLE",
    "DESCRIPTION",
)
BRIDGED_FAILURE_COLUMNS = (
    "CASE_IDX",
    "ID",
    "ERROR_TYPE",
    "ERROR_MESSAGE",
    "MODEL",
    "BACKEND",
)

BRIDGED_RESERVED_COLUMNS = {
    "CASE_IDX",
    "ID",
    "TIME",
    "VAR",
    "VALUE",
    "UNIT",
    "LABEL",
    "ROLE",
    "DESCRIPTION",
    "ERROR_TYPE",
    "ERROR_MESSAGE",
    "MODEL",
    "BACKEND",
}


class ExternalDatasetBridgeError(ValueError):
    """Raised when an external outcome cannot be safely bridged to a table."""


@dataclass(frozen=True)
class ExternalVariableBridgeSpec:
    """Explicit mapping from one external variable to one bridged dataset variable."""

    external_name: str
    target_name: str
    role: str
    source_unit: str | None = None
    target_unit: str | None = None
    label: str | None = None
    description: str | None = None
    required: bool = True
    unit_policy: BridgeUnitPolicy = "preserve"
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.external_name or not self.external_name.strip():
            raise ValueError("ExternalVariableBridgeSpec.external_name must be non-empty.")
        if not self.target_name or not self.target_name.strip():
            raise ValueError("ExternalVariableBridgeSpec.target_name must be non-empty.")
        if not self.role or not self.role.strip():
            raise ValueError("ExternalVariableBridgeSpec.role must be non-empty.")
        if self.unit_policy not in {"preserve", "require_exact", "convert"}:
            raise ValueError("unit_policy must be 'preserve', 'require_exact', or 'convert'.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class ExternalTimeBridgeSpec:
    """Policy for mapping outcome time vectors to the bridged ``TIME`` column."""

    target_column: str = "TIME"
    source_unit: str | None = None
    target_unit: str | None = None
    require_finite: bool = True
    require_non_decreasing: bool = True
    allow_repeated_times: bool = True

    def __post_init__(self) -> None:
        if self.target_column != "TIME":
            raise ValueError("Phase 19 supports only target_column='TIME'.")
        if self.target_unit is not None and self.source_unit is None:
            raise ValueError("source_unit is required when target_unit is requested.")
        if self.target_unit is not None and self.target_unit != self.source_unit:
            raise ValueError("Phase 19 does not implement time unit conversion.")


@dataclass(frozen=True)
class ExternalIdentityBridgeSpec:
    """Policy for mapping external case identity to the bridged ``ID`` column."""

    id_from_metadata: str | None = None
    target_column: str = "ID"
    allow_case_idx_fallback: bool = False
    require_unique: bool = False

    def __post_init__(self) -> None:
        if self.target_column != "ID":
            raise ValueError("Phase 19 supports only target_column='ID'.")
        if self.id_from_metadata is not None and not self.id_from_metadata.strip():
            raise ValueError("id_from_metadata must be non-empty when provided.")


@dataclass(frozen=True)
class ExternalDatasetBridgeSpec:
    """Complete explicit mapping from external outcomes to a long dataset table."""

    variables: Sequence[ExternalVariableBridgeSpec]
    time: ExternalTimeBridgeSpec = field(default_factory=ExternalTimeBridgeSpec)
    identity: ExternalIdentityBridgeSpec = field(default_factory=ExternalIdentityBridgeSpec)
    metadata_columns: Sequence[str] = ()
    required_metadata_columns: Sequence[str] = ()
    failure_policy: BridgeFailurePolicy = "exclude"
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        variables = tuple(self.variables)
        if not variables:
            raise ExternalDatasetBridgeError("At least one explicit variable bridge mapping is required.")
        duplicate_targets = _duplicates(variable.target_name for variable in variables)
        if duplicate_targets:
            raise ExternalDatasetBridgeError(
                "Duplicate target variable name(s): " + ", ".join(sorted(duplicate_targets))
            )
        duplicate_external = _duplicates(variable.external_name for variable in variables)
        if duplicate_external:
            raise ExternalDatasetBridgeError(
                "Duplicate external variable name(s): " + ", ".join(sorted(duplicate_external))
            )
        if self.failure_policy not in {"exclude", "error", "diagnostics"}:
            raise ValueError("failure_policy must be 'exclude', 'error', or 'diagnostics'.")
        metadata_columns = tuple(str(column) for column in self.metadata_columns)
        required_metadata_columns = tuple(str(column) for column in self.required_metadata_columns)
        reserved = BRIDGED_RESERVED_COLUMNS.intersection(metadata_columns).union(
            BRIDGED_RESERVED_COLUMNS.intersection(required_metadata_columns)
        )
        if reserved:
            raise ExternalDatasetBridgeError(
                "Metadata column(s) conflict with reserved bridged dataset columns: "
                + ", ".join(sorted(reserved))
            )
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "metadata_columns", metadata_columns)
        object.__setattr__(self, "required_metadata_columns", required_metadata_columns)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalBridgedDatasetArtifact:
    """Structured bridge output that remains separate from scenario results."""

    long_dataframe: pd.DataFrame
    spec: ExternalDatasetBridgeSpec
    outcome_count: int
    failure_count: int = 0
    wide_dataframe: pd.DataFrame | None = None
    failures_dataframe: pd.DataFrame | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    diagnostics: tuple[ExternalDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcome_count", int(self.outcome_count))
        object.__setattr__(self, "failure_count", int(self.failure_count))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def external_outcome_to_bridged_long_dataframe(
    outcome: ExternalSimulationOutcome,
    spec: ExternalDatasetBridgeSpec,
    *,
    case_idx: int = 0,
) -> pd.DataFrame:
    """Bridge one external outcome to the canonical long time-series table."""
    return external_outcomes_to_bridged_long_dataframe((outcome,), spec, start_case_idx=case_idx)


def external_outcomes_to_bridged_long_dataframe(
    outcomes: Sequence[ExternalSimulationOutcome],
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
) -> pd.DataFrame:
    """Bridge external outcomes to a long table using explicit variable mappings."""
    rows: list[dict[str, Any]] = []
    seen_ids: set[Any] = set()
    for offset, outcome in enumerate(tuple(outcomes)):
        case_idx = start_case_idx + offset
        _validate_time_vector(outcome, spec.time)
        metadata = _case_metadata(outcome)
        _validate_required_metadata(metadata, spec.required_metadata_columns)
        case_id = _case_identity(outcome, spec.identity, case_idx=case_idx, metadata=metadata)
        if spec.identity.require_unique:
            if case_id in seen_ids:
                raise ExternalDatasetBridgeError(f"Duplicate bridged identity {case_id!r}.")
            seen_ids.add(case_id)
        rows.extend(_rows_for_outcome(outcome, spec=spec, case_idx=case_idx, case_id=case_id, metadata=metadata))
    return _dataframe(rows, columns=_long_columns(spec))


def external_batch_to_bridged_long_dataframe(
    batch: ExternalBatchResult,
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
) -> pd.DataFrame:
    """Bridge successful external batch outcomes to a long table."""
    if batch.failures and spec.failure_policy == "error":
        raise ExternalDatasetBridgeError(
            f"External batch contains {len(batch.failures)} failed case(s); "
            "set failure_policy='exclude' to bridge successes only."
        )
    return external_outcomes_to_bridged_long_dataframe(
        batch.outcomes,
        spec,
        start_case_idx=start_case_idx,
    )


def external_outcome_to_bridged_wide_dataframe(
    outcome: ExternalSimulationOutcome,
    spec: ExternalDatasetBridgeSpec,
    *,
    case_idx: int = 0,
    include_units: bool = True,
) -> pd.DataFrame:
    """Bridge one external outcome to a wide time-series table."""
    return external_outcomes_to_bridged_wide_dataframe(
        (outcome,),
        spec,
        start_case_idx=case_idx,
        include_units=include_units,
    )


def external_outcomes_to_bridged_wide_dataframe(
    outcomes: Sequence[ExternalSimulationOutcome],
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
    include_units: bool = True,
) -> pd.DataFrame:
    """Bridge external outcomes to a wide table using explicit variable mappings."""
    rows: list[dict[str, Any]] = []
    seen_ids: set[Any] = set()
    for offset, outcome in enumerate(tuple(outcomes)):
        case_idx = start_case_idx + offset
        _validate_time_vector(outcome, spec.time)
        metadata = _case_metadata(outcome)
        _validate_required_metadata(metadata, spec.required_metadata_columns)
        case_id = _case_identity(outcome, spec.identity, case_idx=case_idx, metadata=metadata)
        if spec.identity.require_unique:
            if case_id in seen_ids:
                raise ExternalDatasetBridgeError(f"Duplicate bridged identity {case_id!r}.")
            seen_ids.add(case_id)
        rows.extend(
            _wide_rows_for_outcome(
                outcome,
                spec=spec,
                case_idx=case_idx,
                case_id=case_id,
                metadata=metadata,
                include_units=include_units,
            )
        )
    return _dataframe(rows, columns=_wide_columns(spec, include_units=include_units))


def external_batch_to_bridged_wide_dataframe(
    batch: ExternalBatchResult,
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
    include_units: bool = True,
) -> pd.DataFrame:
    """Bridge successful external batch outcomes to a wide table."""
    if batch.failures and spec.failure_policy == "error":
        raise ExternalDatasetBridgeError(
            f"External batch contains {len(batch.failures)} failed case(s); "
            "set failure_policy='exclude' or 'diagnostics' to bridge successes only."
        )
    return external_outcomes_to_bridged_wide_dataframe(
        batch.outcomes,
        spec,
        start_case_idx=start_case_idx,
        include_units=include_units,
    )


def external_batch_failures_to_diagnostics_dataframe(
    batch: ExternalBatchResult,
    spec: ExternalDatasetBridgeSpec,
) -> pd.DataFrame:
    """Return an external-only diagnostics table for failed batch cases."""
    rows: list[dict[str, Any]] = []
    for failure in batch.failures:
        metadata = _failure_metadata(failure)
        _validate_required_metadata(metadata, spec.required_metadata_columns)
        case_id = _failure_identity(
            failure,
            spec.identity,
            metadata=metadata,
            allow_failure_policy_fallback=spec.failure_policy == "diagnostics",
        )
        row = {
            "CASE_IDX": failure.case_index,
            "ID": case_id,
            "ERROR_TYPE": failure.exception_type,
            "ERROR_MESSAGE": failure.error_message,
            "MODEL": _failure_model_name(failure),
            "BACKEND": _failure_backend_name(failure),
        }
        row.update({column: metadata.get(column) for column in spec.metadata_columns})
        rows.append(row)
    return _dataframe(rows, columns=_failure_columns(spec))


def external_outcomes_to_bridged_dataset_artifact(
    outcomes: Sequence[ExternalSimulationOutcome],
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
) -> ExternalBridgedDatasetArtifact:
    """Return a structured artifact for bridged external outcomes."""
    outcomes_tuple = tuple(outcomes)
    table = external_outcomes_to_bridged_long_dataframe(
        outcomes_tuple,
        spec,
        start_case_idx=start_case_idx,
    )
    diagnostics = tuple(diagnostic for outcome in outcomes_tuple for diagnostic in outcome.diagnostics)
    return ExternalBridgedDatasetArtifact(
        long_dataframe=table,
        spec=spec,
        outcome_count=len(outcomes_tuple),
        wide_dataframe=external_outcomes_to_bridged_wide_dataframe(
            outcomes_tuple,
            spec,
            start_case_idx=start_case_idx,
        ),
        metadata=_artifact_metadata(spec),
        diagnostics=diagnostics,
        provenance={
            "bridge_module": __name__,
            **dict(spec.provenance),
        },
    )


def external_batch_to_bridged_dataset_artifact(
    batch: ExternalBatchResult,
    spec: ExternalDatasetBridgeSpec,
    *,
    start_case_idx: int = 0,
) -> ExternalBridgedDatasetArtifact:
    """Return a structured artifact for successful outcomes in an external batch."""
    table = external_batch_to_bridged_long_dataframe(
        batch,
        spec,
        start_case_idx=start_case_idx,
    )
    diagnostics = tuple(batch.diagnostics) + tuple(
        diagnostic for outcome in batch.outcomes for diagnostic in outcome.diagnostics
    )
    failures_dataframe = (
        external_batch_failures_to_diagnostics_dataframe(batch, spec)
        if batch.failures and spec.failure_policy == "diagnostics"
        else None
    )
    return ExternalBridgedDatasetArtifact(
        long_dataframe=table,
        spec=spec,
        outcome_count=len(batch.outcomes),
        failure_count=len(batch.failures),
        wide_dataframe=external_batch_to_bridged_wide_dataframe(
            batch,
            spec,
            start_case_idx=start_case_idx,
        ),
        failures_dataframe=failures_dataframe,
        metadata=_artifact_metadata(spec),
        diagnostics=diagnostics,
        provenance={
            "bridge_module": __name__,
            "batch_id": batch.batch.batch_id,
            **dict(batch.provenance),
            **dict(spec.provenance),
        },
    )


def _rows_for_outcome(
    outcome: ExternalSimulationOutcome,
    *,
    spec: ExternalDatasetBridgeSpec,
    case_idx: int,
    case_id: Any,
    metadata: Mapping[str, Any],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    variable_refs = _variable_refs_by_external_name(outcome)
    for mapping in spec.variables:
        variable_ref = variable_refs.get(mapping.external_name)
        value_key = _value_key(outcome, mapping, variable_ref)
        if value_key is None:
            if mapping.required:
                raise ExternalDatasetBridgeError(
                    f"Missing required external variable {mapping.external_name!r}."
                )
            continue
        values = outcome.values[value_key]
        if len(values) != len(outcome.t):
            raise ExternalDatasetBridgeError(
                f"External variable {mapping.external_name!r} has {len(values)} samples, "
                f"expected {len(outcome.t)} to match the time vector."
            )
        converted_values, unit = _bridged_values_and_unit(mapping, variable_ref, values)
        for time_value, value in zip(outcome.t, converted_values):
            row = {
                "CASE_IDX": case_idx,
                "ID": case_id,
                "TIME": float(time_value),
                "VAR": mapping.target_name,
                "VALUE": value,
                "UNIT": unit,
                "LABEL": mapping.label or mapping.target_name,
                "ROLE": mapping.role,
                "DESCRIPTION": mapping.description
                if mapping.description is not None
                else (variable_ref.description if variable_ref is not None else None),
            }
            row.update({column: metadata.get(column) for column in spec.metadata_columns})
            rows.append(row)
    return rows


def _wide_rows_for_outcome(
    outcome: ExternalSimulationOutcome,
    *,
    spec: ExternalDatasetBridgeSpec,
    case_idx: int,
    case_id: Any,
    metadata: Mapping[str, Any],
    include_units: bool,
) -> list[dict[str, Any]]:
    variable_refs = _variable_refs_by_external_name(outcome)
    prepared: list[tuple[ExternalVariableBridgeSpec, tuple[Any, ...], str | None]] = []
    for mapping in spec.variables:
        variable_ref = variable_refs.get(mapping.external_name)
        value_key = _value_key(outcome, mapping, variable_ref)
        if value_key is None:
            if mapping.required:
                raise ExternalDatasetBridgeError(
                    f"Missing required external variable {mapping.external_name!r}."
                )
            continue
        values = outcome.values[value_key]
        if len(values) != len(outcome.t):
            raise ExternalDatasetBridgeError(
                f"External variable {mapping.external_name!r} has {len(values)} samples, "
                f"expected {len(outcome.t)} to match the time vector."
            )
        converted_values, unit = _bridged_values_and_unit(mapping, variable_ref, values)
        prepared.append((mapping, converted_values, unit))

    rows: list[dict[str, Any]] = []
    for sample_idx, time_value in enumerate(outcome.t):
        row = {
            "CASE_IDX": case_idx,
            "ID": case_id,
            "TIME": float(time_value),
        }
        for mapping, values, unit in prepared:
            row[mapping.target_name] = values[sample_idx]
            if include_units:
                row[f"{mapping.target_name}_UNIT"] = unit
        row.update({column: metadata.get(column) for column in spec.metadata_columns})
        rows.append(row)
    return rows


def _validate_time_vector(outcome: ExternalSimulationOutcome, spec: ExternalTimeBridgeSpec) -> None:
    if not outcome.t:
        raise ExternalDatasetBridgeError("External outcome is missing a time vector.")
    if spec.require_finite and any(not isfinite(float(value)) for value in outcome.t):
        raise ExternalDatasetBridgeError("External outcome time vector contains non-finite values.")
    if spec.require_non_decreasing:
        for previous, current in zip(outcome.t, outcome.t[1:]):
            if current < previous:
                raise ExternalDatasetBridgeError("External outcome time vector must be non-decreasing.")
            if current == previous and not spec.allow_repeated_times:
                raise ExternalDatasetBridgeError("External outcome time vector contains repeated times.")


def _case_identity(
    outcome: ExternalSimulationOutcome,
    spec: ExternalIdentityBridgeSpec,
    *,
    case_idx: int,
    metadata: Mapping[str, Any],
) -> Any:
    if spec.id_from_metadata is not None:
        for source in (metadata, _spec_provenance(outcome), outcome.provenance):
            if spec.id_from_metadata in source:
                value = source[spec.id_from_metadata]
                if value is None or value == "":
                    raise ExternalDatasetBridgeError(
                        f"Bridged identity metadata {spec.id_from_metadata!r} is empty."
                    )
                return value
    if spec.allow_case_idx_fallback:
        return case_idx
    raise ExternalDatasetBridgeError(
        "Missing bridged case identity; configure id_from_metadata or enable CASE_IDX fallback."
    )


def _case_metadata(outcome: ExternalSimulationOutcome) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    spec_provenance = _spec_provenance(outcome)
    case_metadata = spec_provenance.get("case_metadata", {})
    if isinstance(case_metadata, Mapping):
        metadata.update({str(key): value for key, value in case_metadata.items()})
    top_level_case_metadata = outcome.provenance.get("case_metadata", {})
    if isinstance(top_level_case_metadata, Mapping):
        metadata.update({str(key): value for key, value in top_level_case_metadata.items()})
    return metadata


def _spec_provenance(outcome: ExternalSimulationOutcome) -> Mapping[str, Any]:
    provenance: dict[str, Any] = {}
    if outcome.spec is not None:
        provenance.update(dict(outcome.spec.provenance))
    embedded = outcome.provenance.get("spec", {})
    if isinstance(embedded, Mapping):
        provenance.update(dict(embedded))
    return provenance


def _validate_required_metadata(metadata: Mapping[str, Any], required_columns: Sequence[str]) -> None:
    missing = [column for column in required_columns if column not in metadata]
    if missing:
        raise ExternalDatasetBridgeError(
            "Missing required metadata column(s): " + ", ".join(sorted(missing))
        )


def _variable_refs_by_external_name(outcome: ExternalSimulationOutcome) -> Mapping[str, ExternalVariableRef]:
    return MappingProxyType({variable.external_name: variable for variable in outcome.variables})


def _value_key(
    outcome: ExternalSimulationOutcome,
    mapping: ExternalVariableBridgeSpec,
    variable_ref: ExternalVariableRef | None,
) -> str | None:
    if variable_ref is not None:
        if str(variable_ref.name) in outcome.values:
            return str(variable_ref.name)
        if variable_ref.external_name in outcome.values:
            return variable_ref.external_name
    if mapping.external_name in outcome.values:
        return mapping.external_name
    return None


def _bridged_values_and_unit(
    mapping: ExternalVariableBridgeSpec,
    variable_ref: ExternalVariableRef | None,
    values: Sequence[Any],
) -> tuple[tuple[Any, ...], str | None]:
    actual_source = normalize_unit_like(variable_ref.unit if variable_ref is not None else None)
    declared_source = normalize_unit_like(mapping.source_unit)
    target_unit = normalize_unit_like(mapping.target_unit)

    if declared_source is not None and actual_source is not None and declared_source != actual_source:
        raise ExternalDatasetBridgeError(
            f"External variable {mapping.external_name!r} has source unit {actual_source!r}, "
            f"expected {declared_source!r}."
        )
    source_unit = actual_source if actual_source is not None else declared_source
    if mapping.unit_policy == "require_exact" and source_unit is None:
        raise ExternalDatasetBridgeError(
            f"External variable {mapping.external_name!r} has unknown source unit."
        )
    if mapping.unit_policy == "convert" and target_unit is None:
        raise ExternalDatasetBridgeError(
            f"Unit conversion for external variable {mapping.external_name!r} requires target_unit."
        )
    if target_unit is not None:
        if source_unit is None:
            raise ExternalDatasetBridgeError(
                f"Cannot target unit {target_unit!r} for external variable "
                f"{mapping.external_name!r} because source unit is unknown."
            )
        if target_unit == source_unit:
            return tuple(values), target_unit
        converted: list[Any] = []
        for value in values:
            try:
                converted_value, _ = convert_scalar_unit(
                    value,
                    src_unit=source_unit,
                    dst_unit=target_unit,
                    quantity_name=f"external variable {mapping.external_name}",
                )
            except Exception as exc:
                raise ExternalDatasetBridgeError(
                    f"Cannot convert external variable {mapping.external_name!r} "
                    f"from {source_unit!r} to {target_unit!r}: {exc}"
                ) from exc
            converted.append(converted_value)
        return tuple(converted), target_unit
    return tuple(values), source_unit


def _long_columns(spec: ExternalDatasetBridgeSpec) -> list[str]:
    return [*BRIDGED_LONG_COLUMNS, *spec.metadata_columns]


def _wide_columns(spec: ExternalDatasetBridgeSpec, *, include_units: bool) -> list[str]:
    columns = ["CASE_IDX", "ID", "TIME"]
    for mapping in spec.variables:
        columns.append(mapping.target_name)
        if include_units:
            columns.append(f"{mapping.target_name}_UNIT")
    columns.extend(spec.metadata_columns)
    return columns


def _failure_columns(spec: ExternalDatasetBridgeSpec) -> list[str]:
    return [*BRIDGED_FAILURE_COLUMNS, *spec.metadata_columns]


def _failure_metadata(failure: ExternalFailedCase) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    metadata.update({str(key): value for key, value in failure.metadata.items()})
    metadata.update({str(key): value for key, value in failure.case.case_metadata.items()})
    return metadata


def _failure_identity(
    failure: ExternalFailedCase,
    spec: ExternalIdentityBridgeSpec,
    *,
    metadata: Mapping[str, Any],
    allow_failure_policy_fallback: bool,
) -> Any:
    if spec.id_from_metadata is not None:
        for source in (metadata, failure.provenance, failure.case.provenance):
            if spec.id_from_metadata in source:
                value = source[spec.id_from_metadata]
                if value is None or value == "":
                    raise ExternalDatasetBridgeError(
                        f"Failed-case identity metadata {spec.id_from_metadata!r} is empty."
                    )
                return value
    if failure.case_id:
        return failure.case_id
    if spec.allow_case_idx_fallback or allow_failure_policy_fallback:
        return failure.case_index
    raise ExternalDatasetBridgeError(
        "Missing failed-case identity; configure id_from_metadata or enable CASE_IDX fallback."
    )


def _failure_model_name(failure: ExternalFailedCase) -> str | None:
    return failure.case.label or failure.case.case_id or failure.case.fmu_path.stem


def _failure_backend_name(failure: ExternalFailedCase) -> str | None:
    backend = failure.case.backend_options.get("backend")
    return None if backend is None else str(backend)


def _artifact_metadata(spec: ExternalDatasetBridgeSpec) -> dict[str, Any]:
    return {
        "table_shape": "long+wide",
        "unit_policy": tuple(
            {
                "external_name": mapping.external_name,
                "target_name": mapping.target_name,
                "source_unit": normalize_unit_like(mapping.source_unit),
                "target_unit": normalize_unit_like(mapping.target_unit),
                "unit_policy": mapping.unit_policy,
            }
            for mapping in spec.variables
        ),
        "failure_policy": spec.failure_policy,
    }


def _dataframe(rows: list[dict[str, Any]], *, columns: Sequence[str]) -> pd.DataFrame:
    return pd.DataFrame.from_records(rows, columns=list(columns))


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
    "ExternalBridgedDatasetArtifact",
    "ExternalDatasetBridgeError",
    "ExternalDatasetBridgeSpec",
    "ExternalIdentityBridgeSpec",
    "ExternalTimeBridgeSpec",
    "ExternalVariableBridgeSpec",
    "external_batch_failures_to_diagnostics_dataframe",
    "external_batch_to_bridged_dataset_artifact",
    "external_batch_to_bridged_long_dataframe",
    "external_batch_to_bridged_wide_dataframe",
    "external_outcome_to_bridged_long_dataframe",
    "external_outcome_to_bridged_wide_dataframe",
    "external_outcomes_to_bridged_dataset_artifact",
    "external_outcomes_to_bridged_long_dataframe",
    "external_outcomes_to_bridged_wide_dataframe",
]
