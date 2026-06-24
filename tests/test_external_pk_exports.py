from __future__ import annotations

import builtins
import importlib
import json
import sys

import pandas as pd
import pytest

from core.models_mo.external_pk_exports import (
    EXTERNAL_PK_EXPORT_SCHEMA_ID,
    EXTERNAL_PK_EXPORT_SCHEMA_VERSION,
    ExternalDoseTableSpec,
    ExternalNONMEMExportSpec,
    ExternalObservationMapping,
    ExternalPKExportError,
    ExternalPKNCAExportSpec,
    build_external_nonmem_dataset,
    build_external_pknca_tables,
    external_pk_export_paths,
    write_external_nonmem_export,
    write_external_pknca_export,
)

pytestmark = pytest.mark.sandbox


def _long_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "CASE_IDX": [0, 0, 0, 1, 1, 1, 0, 1],
            "ID": ["S1", "S1", "S1", "S2", "S2", "S2", "S1", "S2"],
            "TIME": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0, 1.0, 1.0],
            "VAR": ["central_conc", "central_conc", "central_conc", "central_conc", "central_conc", "central_conc", "effect", "effect"],
            "VALUE": [1.0, 0.7, 0.3, 2.0, 1.3, 0.8, 10.0, 12.0],
            "UNIT": ["mg/L", "mg/L", "mg/L", "mg/L", "mg/L", "mg/L", "score", "score"],
            "population_id": ["pop-a"] * 8,
            "subject_id": ["S1", "S1", "S1", "S2", "S2", "S2", "S1", "S2"],
            "case_id": ["S1__case-001", "S1__case-001", "S1__case-001", "S2__case-001", "S2__case-001", "S2__case-001", "S1__case-001", "S2__case-001"],
            "covariate.WT": [60.0, 60.0, 60.0, 70.0, 70.0, 70.0, 60.0, 70.0],
            "seed": [123, 123, 123, 123, 123, 123, 123, 123],
            "BACKEND": ["fake"] * 8,
            "MODEL": ["Demo.Model"] * 8,
        }
    )


def _dose_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1", "S2"],
            "TIME": [0.0, 0.0],
            "DOSE": [100.0, 150.0],
            "AMT": [100.0, 150.0],
            "RATE": [0.0, 0.0],
            "DUR": [0.0, 0.0],
            "CMT": [1, 1],
            "ROUTE": ["iv", "iv"],
            "FORMULATION": ["solution", "solution"],
            "TIME_UNIT": ["h", "h"],
            "DOSE_UNIT": ["mg", "mg"],
            "AMT_UNIT": ["mg", "mg"],
            "RATE_UNIT": ["mg/h", "mg/h"],
            "DUR_UNIT": ["h", "h"],
            "population_id": ["pop-a", "pop-a"],
            "subject_id": ["S1", "S2"],
            "case_id": ["S1__case-001", "S2__case-001"],
            "covariate.WT": [60.0, 70.0],
        }
    )


def test_external_pk_exports_imports_without_runtime_or_scenario_modules(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_pk_exports",
        "core.scenarios",
        "core.models_r",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("external PK exports attempted to import core.scenarios")
        if name == "core.models_r" or name.startswith("core.models_r."):
            raise AssertionError("external PK exports attempted to import core.models_r")
        if name in {"fmpy", "OMPython"} or name.startswith(("fmpy.", "OMPython.")):
            raise AssertionError(f"external PK exports attempted optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_pk_exports")


def test_pknca_tables_use_explicit_observation_and_dose_sources():
    spec = ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping("central_conc", unit="mg/L", target_unit="mg/L"),
        time_unit="h",
        metadata_columns=("population_id", "subject_id", "case_id", "covariate.WT"),
        missing_unit_policy="error",
    )

    artifact = build_external_pknca_tables(_long_table(), spec, dose_table=_dose_table())

    assert list(artifact.concentration_table.columns) == [
        "ID",
        "TIME",
        "CONC",
        "VAR",
        "CONC_UNIT",
        "TIME_UNIT",
        "population_id",
        "subject_id",
        "case_id",
        "covariate.WT",
    ]
    assert artifact.concentration_table["ID"].tolist() == ["S1", "S1", "S1", "S2", "S2", "S2"]
    assert artifact.concentration_table["CONC"].tolist() == [1.0, 0.7, 0.3, 2.0, 1.3, 0.8]
    assert artifact.concentration_table["CONC_UNIT"].unique().tolist() == ["mg/L"]
    assert artifact.concentration_table["TIME_UNIT"].unique().tolist() == ["h"]

    assert list(artifact.dose_table.columns) == [
        "ID",
        "TIME",
        "DOSE",
        "RATE",
        "DUR",
        "ROUTE",
        "FORMULATION",
        "TIME_UNIT",
        "DOSE_UNIT",
        "RATE_UNIT",
        "DUR_UNIT",
        "population_id",
        "subject_id",
        "case_id",
        "covariate.WT",
    ]
    assert artifact.dose_table["DOSE"].tolist() == [100.0, 150.0]
    assert artifact.metadata["table_only"] is True
    assert artifact.metadata["schema_id"] == EXTERNAL_PK_EXPORT_SCHEMA_ID
    assert artifact.metadata["schema_version"] == EXTERNAL_PK_EXPORT_SCHEMA_VERSION
    assert artifact.metadata["table_contract"] == "post_simulation_table_only"
    assert artifact.metadata["external_tool_execution"] is False
    assert artifact.metadata["dose_tables_used_as_solver_inputs"] is False
    assert artifact.metadata["unit_conversion_performed"] is False
    assert artifact.metadata["tables"]["pknca_concentration"]["columns"] == tuple(
        artifact.concentration_table.columns
    )
    assert artifact.provenance["schema_id"] == EXTERNAL_PK_EXPORT_SCHEMA_ID
    assert artifact.diagnostics == ()


def test_nonmem_dataset_uses_explicit_observation_dose_and_cmt_mappings():
    spec = ExternalNONMEMExportSpec(
        observations=(
            ExternalObservationMapping("central_conc", unit="mg/L", target_unit="mg/L", cmt=2),
            ExternalObservationMapping("effect", unit="score", cmt=3),
        ),
        time_unit="h",
        require_cmt=True,
        metadata_columns=("population_id", "subject_id", "case_id", "covariate.WT"),
        missing_unit_policy="error",
    )

    artifact = build_external_nonmem_dataset(_long_table(), spec, dose_table=_dose_table())
    table = artifact.events_table

    assert list(table.columns) == [
        "ID",
        "TIME",
        "EVID",
        "MDV",
        "DV",
        "AMT",
        "RATE",
        "DUR",
        "CMT",
        "ROUTE",
        "FORMULATION",
        "VAR",
        "DV_UNIT",
        "TIME_UNIT",
        "AMT_UNIT",
        "RATE_UNIT",
        "DUR_UNIT",
        "population_id",
        "subject_id",
        "case_id",
        "covariate.WT",
    ]
    assert table["EVID"].tolist().count(1) == 2
    assert table["EVID"].tolist().count(0) == 8
    assert table.loc[table["EVID"] == 0, "MDV"].unique().tolist() == [0]
    assert table.loc[table["EVID"] == 1, "MDV"].unique().tolist() == [1]
    assert set(table.loc[table["VAR"] == "central_conc", "CMT"].dropna().astype(int)) == {2}
    assert set(table.loc[table["VAR"] == "effect", "CMT"].dropna().astype(int)) == {3}
    assert table.loc[table["EVID"] == 1, "AMT"].tolist() == [100.0, 150.0]
    assert artifact.metadata["table_only"] is True
    assert artifact.metadata["schema_id"] == EXTERNAL_PK_EXPORT_SCHEMA_ID
    assert artifact.metadata["observation_value_column"] == "DV"
    assert artifact.metadata["tables"]["nonmem_events"]["columns"] == tuple(table.columns)


def test_nonmem_does_not_invent_cmt_when_mapping_is_absent():
    spec = ExternalNONMEMExportSpec(
        observations=(ExternalObservationMapping("central_conc"),),
        dose=ExternalDoseTableSpec(cmt_column=None),
        allow_missing_dose=True,
        require_cmt=False,
    )

    artifact = build_external_nonmem_dataset(_long_table(), spec)

    assert "CMT" not in artifact.events_table.columns


def test_missing_cmt_mapping_is_rejected_when_required():
    spec = ExternalNONMEMExportSpec(
        observations=(ExternalObservationMapping("central_conc"),),
        allow_missing_dose=True,
        require_cmt=True,
    )

    with pytest.raises(ExternalPKExportError, match="requires an explicit CMT"):
        build_external_nonmem_dataset(_long_table(), spec)


def test_missing_observation_and_dose_sources_are_rejected():
    pknca_spec = ExternalPKNCAExportSpec(observation=ExternalObservationMapping("missing"))
    with pytest.raises(ExternalPKExportError, match="No rows found"):
        build_external_pknca_tables(_long_table(), pknca_spec, dose_table=_dose_table())

    pknca_no_dose = ExternalPKNCAExportSpec(observation=ExternalObservationMapping("central_conc"))
    with pytest.raises(ExternalPKExportError, match="requires an explicit dose table"):
        build_external_pknca_tables(_long_table(), pknca_no_dose)

    nonmem_no_dose = ExternalNONMEMExportSpec(observations=(ExternalObservationMapping("central_conc", cmt=1),))
    with pytest.raises(ExternalPKExportError, match="requires an explicit dose table"):
        build_external_nonmem_dataset(_long_table(), nonmem_no_dose)


def test_export_builders_reject_generated_column_collisions():
    pknca_spec = ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping("central_conc"),
        concentration_column="TIME",
        allow_missing_dose=True,
    )
    with pytest.raises(ExternalPKExportError, match="collides with a generated export column") as pknca_error:
        build_external_pknca_tables(_long_table(), pknca_spec)
    assert pknca_error.value.diagnostics[0].code == "output_column_collision"

    nonmem_spec = ExternalNONMEMExportSpec(
        observations=(ExternalObservationMapping("central_conc", output_column="TIME"),),
        allow_missing_dose=True,
    )
    with pytest.raises(ExternalPKExportError, match="collides with a generated export column") as nonmem_error:
        build_external_nonmem_dataset(_long_table(), nonmem_spec)
    assert nonmem_error.value.diagnostics[0].code == "output_column_collision"


def test_nonmem_export_uses_declared_observation_value_column():
    spec = ExternalNONMEMExportSpec(
        observations=(ExternalObservationMapping("central_conc", output_column="OBS", cmt=2),),
        allow_missing_dose=True,
        require_cmt=True,
        time_unit="h",
        missing_unit_policy="error",
    )

    artifact = build_external_nonmem_dataset(_long_table(), spec)

    assert "OBS" in artifact.events_table.columns
    assert "DV" not in artifact.events_table.columns
    assert "OBS_UNIT" in artifact.events_table.columns
    assert artifact.events_table["OBS"].tolist() == [1.0, 0.7, 0.3, 2.0, 1.3, 0.8]
    assert artifact.metadata["observation_value_column"] == "OBS"
    assert artifact.metadata["tables"]["nonmem_events"]["columns"] == tuple(artifact.events_table.columns)


def test_validation_rejects_non_finite_time_value_and_dose():
    bad_time = _long_table()
    bad_time.loc[0, "TIME"] = float("nan")
    spec = ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping("central_conc"),
        allow_missing_dose=True,
    )
    with pytest.raises(ExternalPKExportError, match="non-finite"):
        build_external_pknca_tables(bad_time, spec)

    bad_value = _long_table()
    bad_value["VALUE"] = bad_value["VALUE"].astype(object)
    bad_value.loc[1, "VALUE"] = "not-a-number"
    with pytest.raises(ExternalPKExportError, match="non-finite"):
        build_external_pknca_tables(bad_value, spec)

    bad_dose = _dose_table()
    bad_dose.loc[0, "DOSE"] = float("nan")
    with pytest.raises(ExternalPKExportError, match="non-finite"):
        build_external_pknca_tables(_long_table(), ExternalPKNCAExportSpec(ExternalObservationMapping("central_conc")), dose_table=bad_dose)


def test_unit_policy_can_emit_diagnostics_or_errors():
    table = _long_table()
    table.loc[0, "UNIT"] = None
    warning_spec = ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping("central_conc"),
        allow_missing_dose=True,
        include_unit_columns=True,
        missing_unit_policy="diagnostic",
    )

    artifact = build_external_pknca_tables(table, warning_spec)

    assert artifact.diagnostics[0].code == "missing_or_unknown_unit"
    assert artifact.diagnostics[0].severity == "warning"

    error_spec = ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping("central_conc"),
        allow_missing_dose=True,
        include_unit_columns=True,
        missing_unit_policy="error",
    )
    with pytest.raises(ExternalPKExportError, match="missing or unknown units"):
        build_external_pknca_tables(table, error_spec)


def test_file_artifacts_are_deterministic_and_table_only(tmp_path):
    pknca = build_external_pknca_tables(
        _long_table(),
        ExternalPKNCAExportSpec(
            observation=ExternalObservationMapping("central_conc", unit="mg/L"),
            time_unit="h",
        ),
        dose_table=_dose_table(),
    )
    written_pknca = write_external_pknca_export(pknca, tmp_path / "pknca")

    assert written_pknca.manifest is not None
    assert (tmp_path / "pknca" / "pknca_concentration.csv").is_file()
    assert (tmp_path / "pknca" / "pknca_dose.csv").is_file()
    assert (tmp_path / "pknca" / "external_pk_export_manifest.json").is_file()
    payload = json.loads((tmp_path / "pknca" / "external_pk_export_manifest.json").read_text(encoding="utf-8"))
    assert payload["created_by"] == "core.models_mo.external_pk_exports"
    assert payload["artifacts"][0]["logical_name"] == "pknca_concentration"

    nonmem = build_external_nonmem_dataset(
        _long_table(),
        ExternalNONMEMExportSpec(
            observations=(ExternalObservationMapping("central_conc", unit="mg/L", cmt=2),),
            time_unit="h",
            require_cmt=True,
        ),
        dose_table=_dose_table(),
    )
    written_nonmem = write_external_nonmem_export(nonmem, tmp_path / "nonmem")

    assert written_nonmem.manifest is not None
    assert (tmp_path / "nonmem" / "nonmem_events.csv").is_file()
    paths = external_pk_export_paths(tmp_path / "nonmem", kind="nonmem")
    assert paths["nonmem_events"] == tmp_path / "nonmem" / "nonmem_events.csv"
