"""Table-only PKNCA/NONMEM export helpers for external model outcomes."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
import json
from math import isfinite
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

import pandas as pd

from .external_exports import ExternalExportArtifact, ExternalExportManifest


PKExportSeverity = Literal["info", "warning", "error"]
PKMissingUnitPolicy = Literal["allow", "diagnostic", "error"]
EXTERNAL_PK_EXPORT_SCHEMA_ID = "pyxcybsim.external_pk_export"
EXTERNAL_PK_EXPORT_SCHEMA_VERSION = "1.0"
EXTERNAL_PK_EXPORT_TABLE_CONTRACT = "post_simulation_table_only"


class ExternalPKExportError(ValueError):
    """Raised when an external PK export table cannot be built safely."""

    def __init__(self, message: str, diagnostics: Sequence["ExternalPKExportDiagnostic"] = ()):
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


@dataclass(frozen=True)
class ExternalPKExportDiagnostic:
    """Structured diagnostic emitted by external PK export table builders."""

    code: str
    message: str
    severity: PKExportSeverity = "error"
    table: str | None = None
    column: str | None = None
    row: int | None = None
    subject_id: Any | None = None
    case_id: Any | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in {"info", "warning", "error"}:
            raise ValueError("severity must be 'info', 'warning', or 'error'.")
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalObservationMapping:
    """Explicit mapping from one bridged external variable to an export observation."""

    source_variable: str
    output_column: str = "CONC"
    analyte: str | None = None
    unit: str | None = None
    target_unit: str | None = None
    cmt: int | None = None
    label: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        source_variable = str(self.source_variable).strip()
        output_column = str(self.output_column).strip()
        if not source_variable:
            raise ValueError("ExternalObservationMapping.source_variable must be non-empty.")
        if not output_column:
            raise ValueError("ExternalObservationMapping.output_column must be non-empty.")
        if self.cmt is not None:
            cmt = int(self.cmt)
            if cmt < 0:
                raise ValueError("ExternalObservationMapping.cmt must be non-negative when provided.")
            object.__setattr__(self, "cmt", cmt)
        object.__setattr__(self, "source_variable", source_variable)
        object.__setattr__(self, "output_column", output_column)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class ExternalDoseTableSpec:
    """Column contract for an explicit external dose/event table."""

    id_column: str = "ID"
    time_column: str = "TIME"
    dose_column: str = "DOSE"
    amount_column: str = "AMT"
    rate_column: str | None = "RATE"
    duration_column: str | None = "DUR"
    cmt_column: str | None = "CMT"
    fixed_cmt: int | None = None
    event_id_column: str | None = "EVID"
    default_event_id: int = 1
    interval_column: str | None = "II"
    additional_column: str | None = "ADDL"
    steady_state_column: str | None = "SS"
    route_column: str | None = "ROUTE"
    formulation_column: str | None = "FORMULATION"
    time_unit_column: str | None = "TIME_UNIT"
    dose_unit_column: str | None = "DOSE_UNIT"
    amount_unit_column: str | None = "AMT_UNIT"
    rate_unit_column: str | None = "RATE_UNIT"
    duration_unit_column: str | None = "DUR_UNIT"
    metadata_columns: Sequence[str] = ()

    def __post_init__(self) -> None:
        for attr in ("id_column", "time_column"):
            value = str(getattr(self, attr)).strip()
            if not value:
                raise ValueError(f"ExternalDoseTableSpec.{attr} must be non-empty.")
            object.__setattr__(self, attr, value)
        for attr in (
            "dose_column",
            "amount_column",
            "rate_column",
            "duration_column",
            "cmt_column",
            "event_id_column",
            "interval_column",
            "additional_column",
            "steady_state_column",
            "route_column",
            "formulation_column",
            "time_unit_column",
            "dose_unit_column",
            "amount_unit_column",
            "rate_unit_column",
            "duration_unit_column",
        ):
            value = getattr(self, attr)
            if value is not None:
                value = str(value).strip()
                if not value:
                    raise ValueError(f"ExternalDoseTableSpec.{attr} must be non-empty when provided.")
            object.__setattr__(self, attr, value)
        if self.fixed_cmt is not None:
            fixed_cmt = int(self.fixed_cmt)
            if fixed_cmt < 0:
                raise ValueError("ExternalDoseTableSpec.fixed_cmt must be non-negative when provided.")
            object.__setattr__(self, "fixed_cmt", fixed_cmt)
        object.__setattr__(self, "default_event_id", int(self.default_event_id))
        object.__setattr__(self, "metadata_columns", tuple(str(item) for item in self.metadata_columns))


@dataclass(frozen=True)
class ExternalPKNCAExportSpec:
    """Specification for table-only external PKNCA concentration/dose export."""

    observation: ExternalObservationMapping
    dose: ExternalDoseTableSpec | None = field(default_factory=ExternalDoseTableSpec)
    id_column: str = "ID"
    time_column: str = "TIME"
    variable_column: str = "VAR"
    value_column: str = "VALUE"
    unit_column: str = "UNIT"
    concentration_column: str = "CONC"
    include_unit_columns: bool = True
    time_unit: str | None = None
    missing_unit_policy: PKMissingUnitPolicy = "allow"
    metadata_columns: Sequence[str] = ()
    allow_missing_dose: bool = False
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.observation, ExternalObservationMapping):
            raise TypeError("observation must be an ExternalObservationMapping.")
        if self.dose is not None and not isinstance(self.dose, ExternalDoseTableSpec):
            raise TypeError("dose must be an ExternalDoseTableSpec or None.")
        _validate_policy(self.missing_unit_policy)
        for attr in ("id_column", "time_column", "variable_column", "value_column", "unit_column", "concentration_column"):
            value = str(getattr(self, attr)).strip()
            if not value:
                raise ValueError(f"ExternalPKNCAExportSpec.{attr} must be non-empty.")
            object.__setattr__(self, attr, value)
        object.__setattr__(self, "metadata_columns", tuple(str(item) for item in self.metadata_columns))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalNONMEMExportSpec:
    """Specification for table-only external NONMEM-compatible dataset export."""

    observations: Sequence[ExternalObservationMapping]
    dose: ExternalDoseTableSpec | None = field(default_factory=ExternalDoseTableSpec)
    id_column: str = "ID"
    time_column: str = "TIME"
    variable_column: str = "VAR"
    value_column: str = "VALUE"
    unit_column: str = "UNIT"
    include_unit_columns: bool = True
    time_unit: str | None = None
    missing_unit_policy: PKMissingUnitPolicy = "allow"
    metadata_columns: Sequence[str] = ()
    require_cmt: bool = False
    allow_missing_dose: bool = False
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        observations = tuple(self.observations)
        if not observations:
            raise ValueError("ExternalNONMEMExportSpec requires at least one observation mapping.")
        if not all(isinstance(item, ExternalObservationMapping) for item in observations):
            raise TypeError("observations must contain ExternalObservationMapping objects.")
        duplicate_sources = _duplicates(item.source_variable for item in observations)
        if duplicate_sources:
            raise ValueError("Duplicate NONMEM observation source variable(s): " + ", ".join(sorted(duplicate_sources)))
        if self.dose is not None and not isinstance(self.dose, ExternalDoseTableSpec):
            raise TypeError("dose must be an ExternalDoseTableSpec or None.")
        _validate_policy(self.missing_unit_policy)
        for attr in ("id_column", "time_column", "variable_column", "value_column", "unit_column"):
            value = str(getattr(self, attr)).strip()
            if not value:
                raise ValueError(f"ExternalNONMEMExportSpec.{attr} must be non-empty.")
            object.__setattr__(self, attr, value)
        object.__setattr__(self, "observations", observations)
        object.__setattr__(self, "metadata_columns", tuple(str(item) for item in self.metadata_columns))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPKNCAExportArtifact:
    """In-memory table-only PKNCA export artifact."""

    concentration_table: pd.DataFrame
    dose_table: pd.DataFrame
    spec: ExternalPKNCAExportSpec
    diagnostics: tuple[ExternalPKExportDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalNONMEMExportArtifact:
    """In-memory table-only NONMEM-compatible export artifact."""

    events_table: pd.DataFrame
    spec: ExternalNONMEMExportSpec
    diagnostics: tuple[ExternalPKExportDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def build_external_pknca_tables(
    long_table: pd.DataFrame,
    spec: ExternalPKNCAExportSpec,
    *,
    dose_table: pd.DataFrame | None = None,
) -> ExternalPKNCAExportArtifact:
    """Build table-only PKNCA concentration and dose tables from external tables."""
    if not isinstance(spec, ExternalPKNCAExportSpec):
        raise TypeError("spec must be an ExternalPKNCAExportSpec.")
    long_df = _coerce_dataframe(long_table, table_name="long_table")
    _require_columns(
        long_df,
        (spec.id_column, spec.time_column, spec.variable_column, spec.value_column),
        table="long_table",
    )
    _require_columns(long_df, spec.metadata_columns, table="long_table")
    _validate_pknca_export_schema(spec)

    concentration = _pknca_concentration_table(long_df, spec)
    dose = _pknca_dose_table(dose_table, spec)
    diagnostics = _unit_diagnostics_from_table(
        concentration,
        unit_columns=("CONC_UNIT", "TIME_UNIT"),
        policy=spec.missing_unit_policy,
        table="pknca_concentration",
    ) + _unit_diagnostics_from_table(
        dose,
        unit_columns=("DOSE_UNIT", "TIME_UNIT"),
        policy=spec.missing_unit_policy,
        table="pknca_dose",
    )
    _raise_on_error_diagnostics(diagnostics)
    metadata = {
        **_base_pk_export_metadata("pknca"),
        "kind": "pknca",
        "observation_variable": spec.observation.source_variable,
        "dose_rows": int(len(dose)),
        "concentration_rows": int(len(concentration)),
        "table_only": True,
        "unit_conversion_performed": False,
        "tables": {
            "pknca_concentration": _table_schema_metadata(concentration),
            "pknca_dose": _table_schema_metadata(dose),
        },
    }
    provenance = {
        **dict(spec.provenance),
        "created_by": "core.models_mo.external_pk_exports",
        "schema_id": EXTERNAL_PK_EXPORT_SCHEMA_ID,
        "schema_version": EXTERNAL_PK_EXPORT_SCHEMA_VERSION,
        "source": "bridged_external_long_table",
    }
    return ExternalPKNCAExportArtifact(
        concentration_table=concentration,
        dose_table=dose,
        spec=spec,
        diagnostics=diagnostics,
        metadata=metadata,
        provenance=provenance,
    )


def build_external_nonmem_dataset(
    long_table: pd.DataFrame,
    spec: ExternalNONMEMExportSpec,
    *,
    dose_table: pd.DataFrame | None = None,
) -> ExternalNONMEMExportArtifact:
    """Build a table-only NONMEM-compatible event/observation dataset."""
    if not isinstance(spec, ExternalNONMEMExportSpec):
        raise TypeError("spec must be an ExternalNONMEMExportSpec.")
    long_df = _coerce_dataframe(long_table, table_name="long_table")
    _require_columns(
        long_df,
        (spec.id_column, spec.time_column, spec.variable_column, spec.value_column),
        table="long_table",
    )
    _require_columns(long_df, spec.metadata_columns, table="long_table")
    _validate_nonmem_export_schema(spec)

    observation_rows = [_nonmem_observation_rows(long_df, spec, mapping) for mapping in spec.observations]
    observations = pd.concat(observation_rows, ignore_index=True) if observation_rows else pd.DataFrame()
    dose = _nonmem_dose_rows(dose_table, spec)
    all_rows = pd.concat([dose, observations], ignore_index=True) if not dose.empty else observations.copy()
    columns = _nonmem_columns(spec, dose=dose, observations=observations)
    all_rows = _sort_events(_dataframe_with_columns(all_rows, columns))
    diagnostics = _unit_diagnostics_from_table(
        all_rows,
        unit_columns=tuple(
            column
            for column in (
                _nonmem_value_unit_column(spec),
                "TIME_UNIT",
                "AMT_UNIT",
                "RATE_UNIT",
                "DUR_UNIT",
            )
            if column in all_rows
        ),
        policy=spec.missing_unit_policy,
        table="nonmem_events",
        value_column_by_unit={_nonmem_value_unit_column(spec): _nonmem_value_column(spec)},
    )
    _raise_on_error_diagnostics(diagnostics)
    metadata = {
        **_base_pk_export_metadata("nonmem"),
        "kind": "nonmem",
        "observation_variables": [mapping.source_variable for mapping in spec.observations],
        "observation_value_column": _nonmem_value_column(spec),
        "event_rows": int(len(all_rows)),
        "dose_rows": int(len(dose)),
        "observation_rows": int(len(observations)),
        "table_only": True,
        "unit_conversion_performed": False,
        "tables": {
            "nonmem_events": _table_schema_metadata(all_rows),
        },
    }
    provenance = {
        **dict(spec.provenance),
        "created_by": "core.models_mo.external_pk_exports",
        "schema_id": EXTERNAL_PK_EXPORT_SCHEMA_ID,
        "schema_version": EXTERNAL_PK_EXPORT_SCHEMA_VERSION,
        "source": "bridged_external_long_table",
    }
    return ExternalNONMEMExportArtifact(
        events_table=all_rows,
        spec=spec,
        diagnostics=diagnostics,
        metadata=metadata,
        provenance=provenance,
    )


def write_external_pknca_export(
    artifact: ExternalPKNCAExportArtifact,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
    index: bool = False,
) -> ExternalPKNCAExportArtifact:
    """Write a table-only PKNCA artifact to deterministic CSV/JSON files."""
    paths = external_pk_export_paths(output_dir, kind="pknca")
    _check_overwrite(paths.values(), overwrite=overwrite)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    artifact.concentration_table.to_csv(paths["pknca_concentration"], index=index)
    artifact.dose_table.to_csv(paths["pknca_dose"], index=index)
    _write_json(_json_safe(_metadata_payload(artifact)), paths["metadata"])
    _write_json(_json_safe([asdict(item) for item in artifact.diagnostics]), paths["diagnostics"])
    manifest = ExternalExportManifest(
        output_dir=output_path,
        artifacts=(
            _table_artifact("pknca_concentration", paths["pknca_concentration"], artifact.concentration_table),
            _table_artifact("pknca_dose", paths["pknca_dose"], artifact.dose_table),
            ExternalExportArtifact("metadata", paths["metadata"], "json", description="External PK export metadata."),
            ExternalExportArtifact(
                "diagnostics",
                paths["diagnostics"],
                "json",
                description="External PK export diagnostics.",
            ),
            ExternalExportArtifact("manifest", paths["manifest"], "json", description="External PK export manifest."),
        ),
        table_format="csv",
        outcome_count=0,
        variables=(artifact.spec.observation.source_variable,),
        created_by="core.models_mo.external_pk_exports",
        provenance=artifact.provenance,
        diagnostics_summary=_diagnostics_summary(artifact.diagnostics),
    )
    _write_json(manifest.to_json_dict(), paths["manifest"])
    return ExternalPKNCAExportArtifact(
        concentration_table=artifact.concentration_table,
        dose_table=artifact.dose_table,
        spec=artifact.spec,
        diagnostics=artifact.diagnostics,
        metadata=artifact.metadata,
        provenance=artifact.provenance,
        manifest=manifest,
    )


def write_external_nonmem_export(
    artifact: ExternalNONMEMExportArtifact,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
    index: bool = False,
) -> ExternalNONMEMExportArtifact:
    """Write a table-only NONMEM-compatible artifact to deterministic files."""
    paths = external_pk_export_paths(output_dir, kind="nonmem")
    _check_overwrite(paths.values(), overwrite=overwrite)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    artifact.events_table.to_csv(paths["nonmem_events"], index=index)
    _write_json(_json_safe(_metadata_payload(artifact)), paths["metadata"])
    _write_json(_json_safe([asdict(item) for item in artifact.diagnostics]), paths["diagnostics"])
    manifest = ExternalExportManifest(
        output_dir=output_path,
        artifacts=(
            _table_artifact("nonmem_events", paths["nonmem_events"], artifact.events_table),
            ExternalExportArtifact("metadata", paths["metadata"], "json", description="External PK export metadata."),
            ExternalExportArtifact(
                "diagnostics",
                paths["diagnostics"],
                "json",
                description="External PK export diagnostics.",
            ),
            ExternalExportArtifact("manifest", paths["manifest"], "json", description="External PK export manifest."),
        ),
        table_format="csv",
        outcome_count=0,
        variables=tuple(mapping.source_variable for mapping in artifact.spec.observations),
        created_by="core.models_mo.external_pk_exports",
        provenance=artifact.provenance,
        diagnostics_summary=_diagnostics_summary(artifact.diagnostics),
    )
    _write_json(manifest.to_json_dict(), paths["manifest"])
    return ExternalNONMEMExportArtifact(
        events_table=artifact.events_table,
        spec=artifact.spec,
        diagnostics=artifact.diagnostics,
        metadata=artifact.metadata,
        provenance=artifact.provenance,
        manifest=manifest,
    )


def external_pk_export_paths(output_dir: str | Path, *, kind: Literal["pknca", "nonmem"]) -> dict[str, Path]:
    """Return deterministic Phase 26 external PK export paths."""
    root = Path(output_dir)
    common = {
        "metadata": root / "external_pk_export_metadata.json",
        "diagnostics": root / "external_pk_export_diagnostics.json",
        "manifest": root / "external_pk_export_manifest.json",
    }
    if kind == "pknca":
        return {
            "pknca_concentration": root / "pknca_concentration.csv",
            "pknca_dose": root / "pknca_dose.csv",
            **common,
        }
    if kind == "nonmem":
        return {
            "nonmem_events": root / "nonmem_events.csv",
            **common,
        }
    raise ValueError("kind must be 'pknca' or 'nonmem'.")


def _pknca_concentration_table(long_df: pd.DataFrame, spec: ExternalPKNCAExportSpec) -> pd.DataFrame:
    mapping = spec.observation
    rows = long_df[long_df[spec.variable_column].astype(str) == mapping.source_variable].copy()
    if rows.empty:
        _raise(
            "missing_observation_variable",
            f"No rows found for observation variable {mapping.source_variable!r}.",
            table="long_table",
            column=spec.variable_column,
        )
    rows["_TIME_VALUE"] = _finite_numeric(rows[spec.time_column], table="long_table", column=spec.time_column)
    rows["_OBS_VALUE"] = _finite_numeric(rows[spec.value_column], table="long_table", column=spec.value_column)
    units = _observation_units(rows, spec.unit_column, mapping=mapping, table="long_table")
    _validate_requested_unit(units, mapping=mapping, table="long_table")

    out = pd.DataFrame(
        {
            "ID": rows[spec.id_column].tolist(),
            "TIME": rows["_TIME_VALUE"].tolist(),
            spec.concentration_column: rows["_OBS_VALUE"].tolist(),
            "VAR": mapping.analyte or mapping.source_variable,
        }
    )
    if spec.include_unit_columns:
        out["CONC_UNIT"] = units
        out["TIME_UNIT"] = spec.time_unit
    for column in spec.metadata_columns:
        out[column] = rows[column].tolist()
    return _sort_by_id_time(out, columns=_pknca_concentration_columns(spec))


def _pknca_dose_table(dose_table: pd.DataFrame | None, spec: ExternalPKNCAExportSpec) -> pd.DataFrame:
    if dose_table is None:
        if spec.allow_missing_dose:
            return _dataframe_with_columns(pd.DataFrame(), _pknca_dose_columns(spec, include_optional=True))
        _raise("missing_dose_table", "PKNCA export requires an explicit dose table.", table="dose_table")
    if spec.dose is None:
        _raise("missing_dose_spec", "PKNCA dose table was provided, but spec.dose is None.", table="dose_table")
    dose_spec = spec.dose
    df = _coerce_dataframe(dose_table, table_name="dose_table")
    _require_columns(df, (dose_spec.id_column, dose_spec.time_column, dose_spec.dose_column), table="dose_table")
    _require_columns(df, dose_spec.metadata_columns, table="dose_table")
    time = _finite_numeric(df[dose_spec.time_column], table="dose_table", column=dose_spec.time_column)
    dose = _finite_numeric(df[dose_spec.dose_column], table="dose_table", column=dose_spec.dose_column)
    out = pd.DataFrame({"ID": df[dose_spec.id_column].tolist(), "TIME": time.tolist(), "DOSE": dose.tolist()})
    for source, target in (
        (dose_spec.rate_column, "RATE"),
        (dose_spec.duration_column, "DUR"),
        (dose_spec.route_column, "ROUTE"),
        (dose_spec.formulation_column, "FORMULATION"),
    ):
        if source is not None and source in df:
            out[target] = df[source].tolist()
    if spec.include_unit_columns:
        _copy_optional_column(df, out, dose_spec.time_unit_column, "TIME_UNIT")
        _copy_optional_column(df, out, dose_spec.dose_unit_column, "DOSE_UNIT")
        _copy_optional_column(df, out, dose_spec.rate_unit_column, "RATE_UNIT")
        _copy_optional_column(df, out, dose_spec.duration_unit_column, "DUR_UNIT")
    for column in spec.metadata_columns:
        if column in df:
            out[column] = df[column].tolist()
    for column in dose_spec.metadata_columns:
        out[column] = df[column].tolist()
    return _sort_by_id_time(out, columns=_pknca_dose_columns(spec, include_optional=True))


def _nonmem_observation_rows(
    long_df: pd.DataFrame,
    spec: ExternalNONMEMExportSpec,
    mapping: ExternalObservationMapping,
) -> pd.DataFrame:
    value_column = _nonmem_value_column(spec)
    unit_column = _nonmem_value_unit_column(spec)
    rows = long_df[long_df[spec.variable_column].astype(str) == mapping.source_variable].copy()
    if rows.empty:
        _raise(
            "missing_observation_variable",
            f"No rows found for observation variable {mapping.source_variable!r}.",
            table="long_table",
            column=spec.variable_column,
        )
    if spec.require_cmt and mapping.cmt is None:
        _raise(
            "missing_cmt_mapping",
            f"NONMEM observation variable {mapping.source_variable!r} requires an explicit CMT mapping.",
            table="long_table",
        )
    rows["_TIME_VALUE"] = _finite_numeric(rows[spec.time_column], table="long_table", column=spec.time_column)
    rows["_OBS_VALUE"] = _finite_numeric(rows[spec.value_column], table="long_table", column=spec.value_column)
    units = _observation_units(rows, spec.unit_column, mapping=mapping, table="long_table")
    _validate_requested_unit(units, mapping=mapping, table="long_table")
    out = pd.DataFrame(
        {
            "ID": rows[spec.id_column].tolist(),
            "TIME": rows["_TIME_VALUE"].tolist(),
            "EVID": 0,
            "MDV": 0,
            value_column: rows["_OBS_VALUE"].tolist(),
            "AMT": 0.0,
            "VAR": mapping.analyte or mapping.source_variable,
        }
    )
    if mapping.cmt is not None:
        out["CMT"] = mapping.cmt
    if spec.include_unit_columns:
        out[unit_column] = units
        out["TIME_UNIT"] = spec.time_unit
    for column in spec.metadata_columns:
        out[column] = rows[column].tolist()
    return out


def _nonmem_dose_rows(dose_table: pd.DataFrame | None, spec: ExternalNONMEMExportSpec) -> pd.DataFrame:
    if dose_table is None:
        if spec.allow_missing_dose:
            return pd.DataFrame()
        _raise("missing_dose_table", "NONMEM export requires an explicit dose table.", table="dose_table")
    if spec.dose is None:
        _raise("missing_dose_spec", "NONMEM dose table was provided, but spec.dose is None.", table="dose_table")
    dose_spec = spec.dose
    df = _coerce_dataframe(dose_table, table_name="dose_table")
    _require_columns(df, (dose_spec.id_column, dose_spec.time_column, dose_spec.amount_column), table="dose_table")
    _require_columns(df, dose_spec.metadata_columns, table="dose_table")
    if spec.require_cmt and dose_spec.fixed_cmt is None and (dose_spec.cmt_column is None or dose_spec.cmt_column not in df):
        _raise("missing_cmt_mapping", "NONMEM dose rows require explicit CMT mapping.", table="dose_table")
    time = _finite_numeric(df[dose_spec.time_column], table="dose_table", column=dose_spec.time_column)
    amount = _finite_numeric(df[dose_spec.amount_column], table="dose_table", column=dose_spec.amount_column)
    out = pd.DataFrame(
        {
            "ID": df[dose_spec.id_column].tolist(),
            "TIME": time.tolist(),
            "EVID": _event_ids(df, dose_spec),
            "MDV": 1,
            _nonmem_value_column(spec): pd.NA,
            "AMT": amount.tolist(),
        }
    )
    if dose_spec.fixed_cmt is not None:
        out["CMT"] = dose_spec.fixed_cmt
    elif dose_spec.cmt_column is not None and dose_spec.cmt_column in df:
        out["CMT"] = df[dose_spec.cmt_column].tolist()
    for source, target in (
        (dose_spec.rate_column, "RATE"),
        (dose_spec.duration_column, "DUR"),
        (dose_spec.interval_column, "II"),
        (dose_spec.additional_column, "ADDL"),
        (dose_spec.steady_state_column, "SS"),
        (dose_spec.route_column, "ROUTE"),
        (dose_spec.formulation_column, "FORMULATION"),
    ):
        if source is not None and source in df:
            out[target] = df[source].tolist()
    if spec.include_unit_columns:
        _copy_optional_column(df, out, dose_spec.time_unit_column, "TIME_UNIT")
        _copy_optional_column(df, out, dose_spec.amount_unit_column, "AMT_UNIT")
        _copy_optional_column(df, out, dose_spec.rate_unit_column, "RATE_UNIT")
        _copy_optional_column(df, out, dose_spec.duration_unit_column, "DUR_UNIT")
    for column in spec.metadata_columns:
        if column in df:
            out[column] = df[column].tolist()
    for column in dose_spec.metadata_columns:
        out[column] = df[column].tolist()
    return out


def _coerce_dataframe(value: pd.DataFrame, *, table_name: str) -> pd.DataFrame:
    if not isinstance(value, pd.DataFrame):
        _raise("invalid_table", f"{table_name} must be a pandas DataFrame.", table=table_name)
    return value.copy()


def _require_columns(df: pd.DataFrame, columns: Sequence[str | None], *, table: str) -> None:
    missing = [str(column) for column in columns if column is not None and str(column) not in df.columns]
    if missing:
        _raise(
            "missing_required_columns",
            f"{table} is missing required column(s): " + ", ".join(missing),
            table=table,
            column=", ".join(missing),
        )


def _finite_numeric(values: pd.Series, *, table: str, column: str) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    bad = numeric.map(lambda value: not isfinite(float(value)) if pd.notna(value) else True)
    if bool(bad.any()):
        first = int(values.index[bad][0])
        _raise(
            "non_finite_value",
            f"{table}.{column} contains non-finite or non-numeric values.",
            table=table,
            column=column,
            row=first,
        )
    return numeric.astype(float)


def _observation_units(
    rows: pd.DataFrame,
    unit_column: str,
    *,
    mapping: ExternalObservationMapping,
    table: str,
) -> list[str | None]:
    if mapping.unit is not None:
        return [mapping.unit] * len(rows)
    if unit_column in rows:
        return [_clean_unit(value) for value in rows[unit_column].tolist()]
    return [None] * len(rows)


def _validate_requested_unit(
    units: Sequence[str | None],
    *,
    mapping: ExternalObservationMapping,
    table: str,
) -> None:
    if mapping.target_unit is None:
        return
    known = {_clean_unit(unit) for unit in units if _clean_unit(unit) is not None}
    known.discard(None)
    if not known:
        return
    if known != {_clean_unit(mapping.target_unit)}:
        _raise(
            "unit_conversion_not_implemented",
            "External PK export does not convert observation units; source and target units must match.",
            table=table,
        )


def _unit_diagnostics_from_table(
    df: pd.DataFrame,
    *,
    unit_columns: Sequence[str],
    policy: PKMissingUnitPolicy,
    table: str,
    value_column_by_unit: Mapping[str, str] | None = None,
) -> tuple[ExternalPKExportDiagnostic, ...]:
    if policy == "allow":
        return ()
    diagnostics: list[ExternalPKExportDiagnostic] = []
    for column in unit_columns:
        if column not in df:
            diagnostics.append(
                ExternalPKExportDiagnostic(
                    code="missing_unit_column",
                    message=f"{table} is missing unit column {column!r}.",
                    severity="error" if policy == "error" else "warning",
                    table=table,
                    column=column,
                )
            )
            continue
        relevant = _unit_relevance_mask(df, column, value_column_by_unit=value_column_by_unit)
        missing = relevant & df[column].map(lambda value: _clean_unit(value) is None or _clean_unit(value) == "unknown")
        if bool(missing.any()):
            first = int(df.index[missing][0])
            diagnostics.append(
                ExternalPKExportDiagnostic(
                    code="missing_or_unknown_unit",
                    message=f"{table}.{column} contains missing or unknown units.",
                    severity="error" if policy == "error" else "warning",
                    table=table,
                    column=column,
                    row=first,
                )
            )
    return tuple(diagnostics)


def _unit_relevance_mask(
    df: pd.DataFrame,
    unit_column: str,
    *,
    value_column_by_unit: Mapping[str, str] | None = None,
) -> pd.Series:
    value_column_by_unit = {
        "CONC_UNIT": "CONC",
        "DV_UNIT": "DV",
        "DOSE_UNIT": "DOSE",
        "AMT_UNIT": "AMT",
        "RATE_UNIT": "RATE",
        "DUR_UNIT": "DUR",
        **dict(value_column_by_unit or {}),
    }
    value_column = value_column_by_unit.get(unit_column)
    if value_column is None or value_column not in df:
        return pd.Series([True] * len(df), index=df.index)
    relevant = df[value_column].notna()
    if unit_column in {"AMT_UNIT", "RATE_UNIT", "DUR_UNIT"} and "EVID" in df:
        relevant = relevant & (pd.to_numeric(df["EVID"], errors="coerce") != 0)
    return relevant


def _raise_on_error_diagnostics(diagnostics: Sequence[ExternalPKExportDiagnostic]) -> None:
    errors = tuple(item for item in diagnostics if item.severity == "error")
    if errors:
        raise ExternalPKExportError(errors[0].message, diagnostics=errors)


def _raise(
    code: str,
    message: str,
    *,
    table: str | None = None,
    column: str | None = None,
    row: int | None = None,
) -> None:
    diagnostic = ExternalPKExportDiagnostic(code=code, message=message, table=table, column=column, row=row)
    raise ExternalPKExportError(message, diagnostics=(diagnostic,))


def _copy_optional_column(source: pd.DataFrame, target: pd.DataFrame, source_column: str | None, target_column: str) -> None:
    if source_column is not None and source_column in source:
        target[target_column] = source[source_column].tolist()


def _event_ids(df: pd.DataFrame, spec: ExternalDoseTableSpec) -> list[int]:
    if spec.event_id_column is not None and spec.event_id_column in df:
        return [int(value) for value in df[spec.event_id_column].tolist()]
    return [int(spec.default_event_id)] * len(df)


def _pknca_concentration_columns(spec: ExternalPKNCAExportSpec) -> tuple[str, ...]:
    columns = ["ID", "TIME", spec.concentration_column, "VAR"]
    if spec.include_unit_columns:
        columns.extend(["CONC_UNIT", "TIME_UNIT"])
    columns.extend(spec.metadata_columns)
    return tuple(dict.fromkeys(columns))


def _pknca_dose_columns(spec: ExternalPKNCAExportSpec, *, include_optional: bool) -> tuple[str, ...]:
    columns = ["ID", "TIME", "DOSE"]
    if include_optional:
        columns.extend(["RATE", "DUR", "ROUTE", "FORMULATION"])
    if spec.include_unit_columns:
        columns.extend(["TIME_UNIT", "DOSE_UNIT", "RATE_UNIT", "DUR_UNIT"])
    columns.extend(spec.metadata_columns)
    if spec.dose is not None:
        columns.extend(spec.dose.metadata_columns)
    return tuple(dict.fromkeys(columns))


def _nonmem_columns(
    spec: ExternalNONMEMExportSpec,
    *,
    dose: pd.DataFrame,
    observations: pd.DataFrame,
) -> tuple[str, ...]:
    combined_columns = set(dose.columns).union(observations.columns)
    columns = ["ID", "TIME", "EVID", "MDV", _nonmem_value_column(spec), "AMT"]
    for column in ("RATE", "DUR", "CMT", "II", "ADDL", "SS", "ROUTE", "FORMULATION", "VAR"):
        if column in combined_columns:
            columns.append(column)
    if spec.include_unit_columns:
        for column in (_nonmem_value_unit_column(spec), "TIME_UNIT", "AMT_UNIT", "RATE_UNIT", "DUR_UNIT"):
            if column in combined_columns:
                columns.append(column)
    columns.extend(spec.metadata_columns)
    if spec.dose is not None:
        columns.extend(spec.dose.metadata_columns)
    return tuple(dict.fromkeys(columns))


def _sort_by_id_time(df: pd.DataFrame, *, columns: Sequence[str]) -> pd.DataFrame:
    out = _dataframe_with_columns(df, columns)
    if not out.empty:
        out = out.sort_values(["ID", "TIME"], kind="mergesort").reset_index(drop=True)
    return out


def _sort_events(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.reset_index(drop=True)
    return df.sort_values(["ID", "TIME", "EVID"], kind="mergesort").reset_index(drop=True)


def _dataframe_with_columns(df: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    out = df.copy()
    for column in columns:
        if column not in out:
            out[column] = pd.NA
    return out[list(columns)]


def _clean_unit(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _validate_policy(policy: str) -> None:
    if policy not in {"allow", "diagnostic", "error"}:
        raise ValueError("missing_unit_policy must be 'allow', 'diagnostic', or 'error'.")


def _validate_pknca_export_schema(spec: ExternalPKNCAExportSpec) -> None:
    concentration_reserved = ["ID", "TIME", "VAR"]
    if spec.include_unit_columns:
        concentration_reserved.extend(["CONC_UNIT", "TIME_UNIT"])
    _raise_if_column_collision(
        spec.concentration_column,
        concentration_reserved,
        table="pknca_concentration",
        role="concentration_column",
    )
    _raise_metadata_column_collisions(
        spec.metadata_columns,
        (*concentration_reserved, spec.concentration_column),
        table="pknca_concentration",
    )

    dose_reserved = ["ID", "TIME", "DOSE", "RATE", "DUR", "ROUTE", "FORMULATION"]
    if spec.include_unit_columns:
        dose_reserved.extend(["TIME_UNIT", "DOSE_UNIT", "RATE_UNIT", "DUR_UNIT"])
    _raise_metadata_column_collisions(spec.metadata_columns, dose_reserved, table="pknca_dose")
    if spec.dose is not None:
        _raise_metadata_column_collisions(spec.dose.metadata_columns, dose_reserved, table="pknca_dose")


def _validate_nonmem_export_schema(spec: ExternalNONMEMExportSpec) -> None:
    value_column = _nonmem_value_column(spec)
    unit_column = _nonmem_value_unit_column(spec)
    reserved = [
        "ID",
        "TIME",
        "EVID",
        "MDV",
        "AMT",
        "RATE",
        "DUR",
        "CMT",
        "II",
        "ADDL",
        "SS",
        "ROUTE",
        "FORMULATION",
        "VAR",
    ]
    if spec.include_unit_columns:
        reserved.extend([unit_column, "TIME_UNIT", "AMT_UNIT", "RATE_UNIT", "DUR_UNIT"])
    _raise_if_column_collision(
        value_column,
        reserved,
        table="nonmem_events",
        role="observation output_column",
    )
    _raise_metadata_column_collisions(
        spec.metadata_columns,
        (*reserved, value_column),
        table="nonmem_events",
    )
    if spec.dose is not None:
        _raise_metadata_column_collisions(
            spec.dose.metadata_columns,
            (*reserved, value_column),
            table="nonmem_events",
        )


def _nonmem_value_column(spec: ExternalNONMEMExportSpec) -> str:
    columns = tuple(dict.fromkeys(mapping.output_column for mapping in spec.observations))
    if len(columns) != 1:
        diagnostic = ExternalPKExportDiagnostic(
            code="ambiguous_observation_value_column",
            message="NONMEM export observations must share one output value column.",
            table="nonmem_events",
            column=", ".join(columns),
        )
        raise ExternalPKExportError(diagnostic.message, diagnostics=(diagnostic,))
    if columns == ("CONC",) and not any(
        mapping.metadata.get("nonmem_output_column_explicit") for mapping in spec.observations
    ):
        return "DV"
    return columns[0]


def _nonmem_value_unit_column(spec: ExternalNONMEMExportSpec) -> str:
    value_column = _nonmem_value_column(spec)
    return "DV_UNIT" if value_column == "DV" else f"{value_column}_UNIT"


def _raise_if_column_collision(
    column: str,
    reserved_columns: Sequence[str],
    *,
    table: str,
    role: str,
) -> None:
    if column in set(reserved_columns):
        _raise(
            "output_column_collision",
            f"{table} {role} {column!r} collides with a generated export column.",
            table=table,
            column=column,
        )


def _raise_metadata_column_collisions(
    metadata_columns: Sequence[str],
    generated_columns: Sequence[str],
    *,
    table: str,
) -> None:
    duplicates = _duplicates(metadata_columns)
    if duplicates:
        column = sorted(duplicates)[0]
        _raise(
            "duplicate_metadata_column",
            f"{table} metadata column {column!r} is declared more than once.",
            table=table,
            column=column,
        )
    generated = set(generated_columns)
    for column in metadata_columns:
        if column in generated:
            _raise(
                "metadata_column_collision",
                f"{table} metadata column {column!r} collides with a generated export column.",
                table=table,
                column=column,
            )


def _base_pk_export_metadata(kind: str) -> dict[str, Any]:
    return {
        "schema_id": EXTERNAL_PK_EXPORT_SCHEMA_ID,
        "schema_version": EXTERNAL_PK_EXPORT_SCHEMA_VERSION,
        "artifact_family": "external_pk_export",
        "table_contract": EXTERNAL_PK_EXPORT_TABLE_CONTRACT,
        "kind": kind,
        "external_tool_execution": False,
        "r_execution_performed": False,
        "nonmem_execution_performed": False,
        "dose_tables_used_as_solver_inputs": False,
    }


def _table_schema_metadata(table: pd.DataFrame) -> dict[str, Any]:
    return {
        "row_count": int(len(table)),
        "columns": tuple(str(column) for column in table.columns),
    }


def _duplicates(values: Sequence[str] | Any) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        text = str(value)
        if text in seen:
            duplicates.add(text)
        seen.add(text)
    return duplicates


def _check_overwrite(paths: Sequence[Path], *, overwrite: bool) -> None:
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        raise ExternalPKExportError("External PK export artifact(s) already exist: " + ", ".join(str(path) for path in existing))


def _table_artifact(logical_name: str, path: Path, table: pd.DataFrame) -> ExternalExportArtifact:
    return ExternalExportArtifact(
        logical_name=logical_name,
        path=path,
        kind="csv",
        row_count=int(len(table)),
        columns=tuple(str(column) for column in table.columns),
        description=f"External PK export table: {logical_name}.",
    )


def _metadata_payload(artifact: ExternalPKNCAExportArtifact | ExternalNONMEMExportArtifact) -> dict[str, Any]:
    return {
        "metadata": dict(artifact.metadata),
        "provenance": dict(artifact.provenance),
        "table_only": True,
    }


def _diagnostics_summary(diagnostics: Sequence[ExternalPKExportDiagnostic]) -> dict[str, Any]:
    severity_counts: dict[str, int] = {}
    for diagnostic in diagnostics:
        severity_counts[diagnostic.severity] = severity_counts.get(diagnostic.severity, 0) + 1
    return {"count": len(diagnostics), "severity_counts": severity_counts}


def _write_json(payload: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _json_safe(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return _json_safe(asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    return value


__all__ = [
    "ExternalDoseTableSpec",
    "ExternalNONMEMExportArtifact",
    "ExternalNONMEMExportSpec",
    "ExternalObservationMapping",
    "ExternalPKExportDiagnostic",
    "ExternalPKExportError",
    "ExternalPKNCAExportArtifact",
    "ExternalPKNCAExportSpec",
    "EXTERNAL_PK_EXPORT_SCHEMA_ID",
    "EXTERNAL_PK_EXPORT_SCHEMA_VERSION",
    "EXTERNAL_PK_EXPORT_TABLE_CONTRACT",
    "build_external_nonmem_dataset",
    "build_external_pknca_tables",
    "external_pk_export_paths",
    "write_external_nonmem_export",
    "write_external_pknca_export",
]
