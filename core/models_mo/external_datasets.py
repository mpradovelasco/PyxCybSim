"""Pure tabular extraction helpers for external simulation outcomes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict
from typing import Any, Mapping

import pandas as pd

from .external_adapter import ExternalDiagnostic, ExternalSimulationOutcome, ExternalVariableRef


LONG_BASE_COLUMNS = (
    "CASE_IDX",
    "ID",
    "TIME",
    "VAR",
    "VALUE",
    "UNIT",
    "ROLE",
    "DESCRIPTION",
    "BACKEND",
    "MODEL",
)
WIDE_BASE_COLUMNS = ("CASE_IDX", "ID", "TIME")
RESERVED_COLUMNS = {
    "CASE_IDX",
    "ID",
    "TIME",
    "VAR",
    "VALUE",
    "UNIT",
    "ROLE",
    "DESCRIPTION",
    "BACKEND",
    "MODEL",
    "PROVENANCE",
    "MODEL_PROVENANCE",
    "DIAGNOSTICS",
}


class ExternalDatasetError(ValueError):
    """Raised when an external outcome cannot be extracted as a dataset."""


def external_outcome_to_long_dataframe(
    outcome: ExternalSimulationOutcome,
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None = None,
    case_idx: int = 0,
    case_id: Any | None = None,
    case_metadata: bool | Sequence[str] | str = False,
    include_provenance: bool = False,
    include_diagnostics: bool = False,
) -> pd.DataFrame:
    """Convert one external outcome to a long-form pandas DataFrame."""
    return external_outcomes_to_long_dataframe(
        (outcome,),
        variables=variables,
        case_ids=(case_id,) if case_id is not None else None,
        start_case_idx=case_idx,
        case_metadata=case_metadata,
        include_provenance=include_provenance,
        include_diagnostics=include_diagnostics,
    )


def external_outcomes_to_long_dataframe(
    outcomes: Sequence[ExternalSimulationOutcome],
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None = None,
    case_ids: Sequence[Any] | None = None,
    start_case_idx: int = 0,
    case_metadata: bool | Sequence[str] | str = False,
    include_provenance: bool = False,
    include_diagnostics: bool = False,
) -> pd.DataFrame:
    """Convert external outcomes to long-form ``(case, time, variable)`` rows."""
    _validate_case_ids(outcomes, case_ids)
    rows: list[dict[str, Any]] = []
    for offset, outcome in enumerate(outcomes):
        _validate_outcome_lengths(outcome)
        case_idx = start_case_idx + offset
        case_context = _case_context(outcome, case_idx=case_idx, case_id=_case_id_at(case_ids, offset))
        selected = _select_variables(outcome, variables=variables)
        for variable in selected:
            values = outcome.values[str(variable.name)]
            for time_value, value in zip(outcome.t, values):
                row = {
                    "CASE_IDX": case_idx,
                    "ID": case_context["case_id"],
                    "TIME": float(time_value),
                    "VAR": str(variable.name),
                    "VALUE": value,
                    "UNIT": variable.unit,
                    "ROLE": variable.role,
                    "DESCRIPTION": variable.description,
                    "BACKEND": outcome.backend_name,
                    "MODEL": outcome.model.name,
                }
                row.update(_metadata_columns(case_context["case_metadata"], case_metadata))
                if include_provenance:
                    row["PROVENANCE"] = dict(outcome.provenance)
                    row["MODEL_PROVENANCE"] = dict(outcome.model.provenance)
                if include_diagnostics:
                    row["DIAGNOSTICS"] = _diagnostics_payload(outcome.diagnostics)
                rows.append(row)
    return _dataframe(rows, columns=_long_columns(case_metadata, include_provenance, include_diagnostics))


def external_outcome_to_wide_dataframe(
    outcome: ExternalSimulationOutcome,
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None = None,
    case_idx: int = 0,
    case_id: Any | None = None,
    case_metadata: bool | Sequence[str] | str = False,
    include_units: bool = False,
    include_provenance: bool = False,
    include_diagnostics: bool = False,
) -> pd.DataFrame:
    """Convert one external outcome to a wide-form pandas DataFrame."""
    return external_outcomes_to_wide_dataframe(
        (outcome,),
        variables=variables,
        case_ids=(case_id,) if case_id is not None else None,
        start_case_idx=case_idx,
        case_metadata=case_metadata,
        include_units=include_units,
        include_provenance=include_provenance,
        include_diagnostics=include_diagnostics,
    )


def external_outcomes_to_wide_dataframe(
    outcomes: Sequence[ExternalSimulationOutcome],
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None = None,
    case_ids: Sequence[Any] | None = None,
    start_case_idx: int = 0,
    case_metadata: bool | Sequence[str] | str = False,
    include_units: bool = False,
    include_provenance: bool = False,
    include_diagnostics: bool = False,
) -> pd.DataFrame:
    """Convert external outcomes to wide-form ``(case, time)`` rows."""
    _validate_case_ids(outcomes, case_ids)
    rows: list[dict[str, Any]] = []
    observed_variable_order: list[str] = []
    for offset, outcome in enumerate(outcomes):
        _validate_outcome_lengths(outcome)
        case_idx = start_case_idx + offset
        case_context = _case_context(outcome, case_idx=case_idx, case_id=_case_id_at(case_ids, offset))
        selected = _select_variables(outcome, variables=variables)
        for variable in selected:
            name = str(variable.name)
            if name not in observed_variable_order:
                observed_variable_order.append(name)
        for sample_idx, time_value in enumerate(outcome.t):
            row = {
                "CASE_IDX": case_idx,
                "ID": case_context["case_id"],
                "TIME": float(time_value),
                "BACKEND": outcome.backend_name,
                "MODEL": outcome.model.name,
            }
            for variable in selected:
                name = str(variable.name)
                row[name] = outcome.values[name][sample_idx]
                if include_units:
                    row[f"{name}_UNIT"] = variable.unit
            row.update(_metadata_columns(case_context["case_metadata"], case_metadata))
            if include_provenance:
                row["PROVENANCE"] = dict(outcome.provenance)
                row["MODEL_PROVENANCE"] = dict(outcome.model.provenance)
            if include_diagnostics:
                row["DIAGNOSTICS"] = _diagnostics_payload(outcome.diagnostics)
            rows.append(row)
    return _dataframe(
        rows,
        columns=_wide_columns(
            observed_variable_order,
            case_metadata,
            include_units=include_units,
            include_provenance=include_provenance,
            include_diagnostics=include_diagnostics,
        ),
    )


def _select_variables(
    outcome: ExternalSimulationOutcome,
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None,
) -> tuple[ExternalVariableRef, ...]:
    by_name = {str(variable.name): variable for variable in outcome.variables}
    by_external_name = {variable.external_name: variable for variable in outcome.variables}
    normalized_variables = _normalize_variable_request(variables)
    if normalized_variables is None:
        selected = tuple(outcome.variables)
    else:
        selected_list: list[ExternalVariableRef] = []
        missing: list[str] = []
        for item in normalized_variables:
            variable = _resolve_variable(item, by_name=by_name, by_external_name=by_external_name)
            if variable is None:
                missing.append(item.external_name if isinstance(item, ExternalVariableRef) else str(item))
                continue
            selected_list.append(variable)
        if missing:
            raise ExternalDatasetError("Missing external outcome variable(s): " + ", ".join(sorted(missing)))
        selected = tuple(selected_list)

    for variable in selected:
        name = str(variable.name)
        if name not in outcome.values:
            raise ExternalDatasetError(f"External outcome does not contain values for variable {name!r}.")
    return selected


def _resolve_variable(
    item: str | ExternalVariableRef,
    *,
    by_name: Mapping[str, ExternalVariableRef],
    by_external_name: Mapping[str, ExternalVariableRef],
) -> ExternalVariableRef | None:
    if isinstance(item, ExternalVariableRef):
        return by_name.get(str(item.name)) or by_external_name.get(item.external_name)
    name = str(item)
    return by_name.get(name) or by_external_name.get(name)


def _normalize_variable_request(
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None,
) -> tuple[str | ExternalVariableRef, ...] | None:
    if variables is None:
        return None
    if isinstance(variables, (str, ExternalVariableRef)):
        return (variables,)
    return tuple(variables)


def _validate_outcome_lengths(outcome: ExternalSimulationOutcome) -> None:
    expected = len(outcome.t)
    for name, values in outcome.values.items():
        if len(values) != expected:
            raise ExternalDatasetError(
                f"External outcome variable {name!r} has {len(values)} samples, "
                f"expected {expected} to match the time vector."
            )


def _validate_case_ids(
    outcomes: Sequence[ExternalSimulationOutcome],
    case_ids: Sequence[Any] | None,
) -> None:
    if case_ids is not None and len(case_ids) != len(outcomes):
        raise ExternalDatasetError(
            f"case_ids length {len(case_ids)} does not match outcomes length {len(outcomes)}."
        )


def _case_id_at(case_ids: Sequence[Any] | None, offset: int) -> Any | None:
    if case_ids is None:
        return None
    return case_ids[offset]


def _case_context(
    outcome: ExternalSimulationOutcome,
    *,
    case_idx: int,
    case_id: Any | None,
) -> dict[str, Any]:
    spec_provenance = {}
    if outcome.spec is not None:
        spec_provenance.update(dict(outcome.spec.provenance))
    spec_provenance.update(dict(outcome.provenance.get("spec", {})))
    metadata = spec_provenance.get("case_metadata", {})
    if not isinstance(metadata, Mapping):
        metadata = {}
    normalized_metadata = {str(key): value for key, value in metadata.items()}
    resolved_case_id = case_id
    if resolved_case_id is None:
        resolved_case_id = spec_provenance.get("case_id", case_idx)
    return {
        "case_id": resolved_case_id,
        "case_metadata": normalized_metadata,
    }


def _metadata_columns(
    metadata: Mapping[str, Any],
    requested: bool | Sequence[str] | str,
) -> dict[str, Any]:
    if requested is True:
        keys = sorted(str(key) for key in metadata)
    elif requested is False:
        keys = []
    elif isinstance(requested, str):
        keys = [requested]
    else:
        keys = [str(key) for key in requested]
    reserved = RESERVED_COLUMNS.intersection(keys)
    if reserved:
        raise ExternalDatasetError(
            "Case metadata column(s) conflict with reserved external dataset columns: "
            + ", ".join(sorted(reserved))
        )
    return {key: metadata.get(key) for key in keys}


def _long_columns(
    case_metadata: bool | Sequence[str] | str,
    include_provenance: bool,
    include_diagnostics: bool,
) -> list[str]:
    columns = list(LONG_BASE_COLUMNS)
    columns.extend(_metadata_column_names(case_metadata))
    if include_provenance:
        columns.extend(["PROVENANCE", "MODEL_PROVENANCE"])
    if include_diagnostics:
        columns.append("DIAGNOSTICS")
    return columns


def _wide_columns(
    variables: Sequence[str],
    case_metadata: bool | Sequence[str] | str,
    *,
    include_units: bool,
    include_provenance: bool,
    include_diagnostics: bool,
) -> list[str]:
    columns = list(WIDE_BASE_COLUMNS)
    columns.extend(["BACKEND", "MODEL"])
    for variable in variables:
        columns.append(variable)
        if include_units:
            columns.append(f"{variable}_UNIT")
    columns.extend(_metadata_column_names(case_metadata))
    if include_provenance:
        columns.extend(["PROVENANCE", "MODEL_PROVENANCE"])
    if include_diagnostics:
        columns.append("DIAGNOSTICS")
    return columns


def _metadata_column_names(requested: bool | Sequence[str] | str) -> list[str]:
    if requested is True:
        return []
    if requested is False:
        return []
    if isinstance(requested, str):
        return [requested]
    return [str(key) for key in requested]


def _diagnostics_payload(diagnostics: Sequence[ExternalDiagnostic]) -> tuple[dict[str, Any], ...]:
    return tuple(asdict(diagnostic) for diagnostic in diagnostics)


def _dataframe(rows: list[dict[str, Any]], *, columns: Sequence[str]) -> pd.DataFrame:
    final_columns = list(columns)
    if not rows:
        return pd.DataFrame(columns=final_columns)
    extras = sorted({key for row in rows for key in row if key not in final_columns})
    final_columns.extend(extras)
    return pd.DataFrame.from_records(rows, columns=final_columns)


__all__ = [
    "ExternalDatasetError",
    "external_outcome_to_long_dataframe",
    "external_outcome_to_wide_dataframe",
    "external_outcomes_to_long_dataframe",
    "external_outcomes_to_wide_dataframe",
]
