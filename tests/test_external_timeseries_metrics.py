from __future__ import annotations

import builtins
import importlib
import sys

import numpy as np
import pandas as pd
import pytest

from core.models_mo.external_dataset_bridge import (
    ExternalBridgedDatasetArtifact,
    ExternalDatasetBridgeSpec,
    ExternalIdentityBridgeSpec,
    ExternalVariableBridgeSpec,
)
from core.models_mo.external_timeseries_metrics import (
    ExternalMetricArtifact,
    ExternalMetricError,
    ExternalMetricSpec,
    ExternalMetricVariableSpec,
    ExternalTimeSeriesAnalysisSpec,
    build_external_metric_artifact,
    compute_external_metric_table,
    compute_external_timeseries_metrics,
)

pytestmark = pytest.mark.sandbox


def _long_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "CASE_IDX": 0,
                "ID": "case-001",
                "TIME": 0.0,
                "VAR": "CENTRAL",
                "VALUE": 1.0,
                "UNIT": "nmol",
                "LABEL": "Central",
                "ROLE": "observable",
                "DESCRIPTION": "central-like output",
                "arm": "A",
            },
            {
                "CASE_IDX": 0,
                "ID": "case-001",
                "TIME": 0.5,
                "VAR": "CENTRAL",
                "VALUE": 4.0,
                "UNIT": "nmol",
                "LABEL": "Central",
                "ROLE": "observable",
                "DESCRIPTION": "central-like output",
                "arm": "A",
            },
            {
                "CASE_IDX": 0,
                "ID": "case-001",
                "TIME": 1.0,
                "VAR": "CENTRAL",
                "VALUE": 2.0,
                "UNIT": "nmol",
                "LABEL": "Central",
                "ROLE": "observable",
                "DESCRIPTION": "central-like output",
                "arm": "A",
            },
            {
                "CASE_IDX": 0,
                "ID": "case-001",
                "TIME": 0.0,
                "VAR": "SENSOR",
                "VALUE": -1.0,
                "UNIT": "mV",
                "LABEL": "Sensor",
                "ROLE": "sensor",
                "DESCRIPTION": "sensor signal",
                "arm": "A",
            },
            {
                "CASE_IDX": 0,
                "ID": "case-001",
                "TIME": 1.0,
                "VAR": "SENSOR",
                "VALUE": 3.0,
                "UNIT": "mV",
                "LABEL": "Sensor",
                "ROLE": "sensor",
                "DESCRIPTION": "sensor signal",
                "arm": "A",
            },
            {
                "CASE_IDX": 1,
                "ID": "case-002",
                "TIME": 0.0,
                "VAR": "CENTRAL",
                "VALUE": 2.0,
                "UNIT": "nmol",
                "LABEL": "Central",
                "ROLE": "observable",
                "DESCRIPTION": "central-like output",
                "arm": "B",
            },
            {
                "CASE_IDX": 1,
                "ID": "case-002",
                "TIME": 1.0,
                "VAR": "CENTRAL",
                "VALUE": 6.0,
                "UNIT": "nmol",
                "LABEL": "Central",
                "ROLE": "observable",
                "DESCRIPTION": "central-like output",
                "arm": "B",
            },
        ]
    )


def _metric_spec(
    *,
    metrics: tuple[str, ...] = (
        "final_value",
        "min_value",
        "max_value",
        "time_of_min",
        "time_of_max",
        "range",
        "mean_value",
        "auc_trapezoidal",
    ),
    variables: tuple[str, ...] = ("CENTRAL",),
    metadata_columns: tuple[str, ...] = ("arm",),
    missing_policy: str = "error",
    time_unit: str | None = "h",
) -> ExternalTimeSeriesAnalysisSpec:
    return ExternalTimeSeriesAnalysisSpec(
        metrics=tuple(ExternalMetricSpec(name=metric) for metric in metrics),
        variables=tuple(
            ExternalMetricVariableSpec(
                target_name=variable,
                role="observable" if variable == "CENTRAL" else "sensor",
            )
            for variable in variables
        ),
        metadata_columns=metadata_columns,
        missing_policy=missing_policy,  # type: ignore[arg-type]
        time_unit=time_unit,
        provenance={"test": "external_metrics"},
    )


def _artifact(table: pd.DataFrame | None = None) -> ExternalBridgedDatasetArtifact:
    bridge_spec = ExternalDatasetBridgeSpec(
        variables=(
            ExternalVariableBridgeSpec(external_name="x", target_name="CENTRAL", role="observable"),
        ),
        identity=ExternalIdentityBridgeSpec(id_from_metadata="ID"),
    )
    return ExternalBridgedDatasetArtifact(
        long_dataframe=_long_table() if table is None else table,
        spec=bridge_spec,
        outcome_count=2,
        provenance={"bridge": "unit-test"},
    )


def test_external_timeseries_metrics_imports_without_runtime_or_scenario_modules(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_timeseries_metrics",
        "core.scenarios",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("external metrics import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("external metrics import attempted to import OMPython")
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("external metrics import attempted to import core.scenarios")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_timeseries_metrics")


def test_long_dataframe_input_computes_required_metrics_for_one_case_and_variable():
    df = _long_table()[_long_table()["CASE_IDX"] == 0].query("VAR == 'CENTRAL'")
    result = compute_external_metric_table(df, _metric_spec())

    assert list(result.columns) == [
        "CASE_IDX",
        "ID",
        "METRIC",
        "VAR",
        "VALUE",
        "UNIT",
        "STATUS",
        "MESSAGE",
        "arm",
    ]
    values = dict(zip(result["METRIC"], result["VALUE"]))
    units = dict(zip(result["METRIC"], result["UNIT"]))

    assert values["final_value"] == 2.0
    assert values["min_value"] == 1.0
    assert values["max_value"] == 4.0
    assert values["time_of_min"] == 0.0
    assert values["time_of_max"] == 0.5
    assert values["range"] == 3.0
    assert values["mean_value"] == pytest.approx(7.0 / 3.0)
    assert values["auc_trapezoidal"] == pytest.approx(2.75)
    assert units["final_value"] == "nmol"
    assert units["range"] == "nmol"
    assert units["time_of_max"] == "h"
    assert units["auc_trapezoidal"] == "nmol*h"
    assert result["STATUS"].unique().tolist() == ["ok"]
    assert result["MESSAGE"].unique().tolist() == [""]
    assert result["arm"].unique().tolist() == ["A"]


def test_artifact_input_returns_structured_metric_artifact():
    artifact = build_external_metric_artifact(_artifact(), _metric_spec(metrics=("max_value",)))

    assert isinstance(artifact, ExternalMetricArtifact)
    assert artifact.result_dataframe["METRIC"].tolist() == ["max_value", "max_value"]
    assert artifact.result_dataframe["ID"].tolist() == ["case-001", "case-002"]
    assert artifact.metadata["metric_names"] == ("max_value",)
    assert artifact.metadata["source_outcome_count"] == 2
    assert artifact.provenance["bridge"] == "unit-test"
    assert artifact.provenance["test"] == "external_metrics"


def test_compute_external_timeseries_metrics_alias_returns_artifact():
    artifact = compute_external_timeseries_metrics(_artifact(), _metric_spec(metrics=("min_value",)))

    assert isinstance(artifact, ExternalMetricArtifact)
    assert artifact.result_dataframe["METRIC"].tolist() == ["min_value", "min_value"]


def test_multiple_variables_and_cases_are_deterministically_ordered():
    spec = _metric_spec(metrics=("final_value", "max_value"), variables=("CENTRAL", "SENSOR"))

    result = compute_external_metric_table(_long_table(), spec)

    assert result[["CASE_IDX", "ID", "VAR", "METRIC"]].values.tolist() == [
        [0, "case-001", "CENTRAL", "final_value"],
        [0, "case-001", "CENTRAL", "max_value"],
        [0, "case-001", "SENSOR", "final_value"],
        [0, "case-001", "SENSOR", "max_value"],
        [1, "case-002", "CENTRAL", "final_value"],
        [1, "case-002", "CENTRAL", "max_value"],
    ]


def test_repeated_times_are_allowed_with_stable_row_order():
    table = pd.DataFrame(
        [
            {"CASE_IDX": 0, "ID": "case", "TIME": 0.0, "VAR": "X", "VALUE": 2.0, "UNIT": "u"},
            {"CASE_IDX": 0, "ID": "case", "TIME": 0.0, "VAR": "X", "VALUE": 4.0, "UNIT": "u"},
            {"CASE_IDX": 0, "ID": "case", "TIME": 1.0, "VAR": "X", "VALUE": 3.0, "UNIT": "u"},
        ]
    )
    spec = _metric_spec(
        metrics=("final_value", "time_of_max", "auc_trapezoidal"),
        variables=("X",),
        metadata_columns=(),
    )

    result = compute_external_metric_table(table, spec)
    values = dict(zip(result["METRIC"], result["VALUE"]))

    assert values["final_value"] == 3.0
    assert values["time_of_max"] == 0.0
    assert values["auc_trapezoidal"] == pytest.approx(3.5)


def test_required_columns_unknown_metric_and_missing_variable_are_rejected():
    with pytest.raises(ExternalMetricError, match="Missing required bridged metric column"):
        compute_external_metric_table(_long_table().drop(columns=["VALUE"]), _metric_spec())

    with pytest.raises(ExternalMetricError, match="Unsupported external metric"):
        ExternalMetricSpec(name="clearance")

    with pytest.raises(ExternalMetricError, match="references missing variable"):
        compute_external_metric_table(
            _long_table(),
            ExternalTimeSeriesAnalysisSpec(metrics=(ExternalMetricSpec(name="max_value", variables=("MISSING",)),)),
        )


def test_nonfinite_and_nonmonotone_time_are_rejected():
    bad_time = _long_table().copy()
    bad_time.loc[0, "TIME"] = np.nan
    with pytest.raises(ExternalMetricError, match="TIME contains non-finite"):
        compute_external_metric_table(bad_time, _metric_spec())

    nonmonotone = _long_table().copy()
    nonmonotone.loc[1, "TIME"] = -1.0
    with pytest.raises(ExternalMetricError, match="non-decreasing"):
        compute_external_metric_table(nonmonotone, _metric_spec())


def test_missing_value_policy_error_emits_diagnostic_rows_and_drop_computes():
    table = _long_table()[_long_table()["CASE_IDX"] == 0].query("VAR == 'CENTRAL'").copy()
    table.loc[1, "VALUE"] = np.nan

    error_result = compute_external_metric_table(table, _metric_spec(metrics=("max_value",)))
    assert error_result.iloc[0]["STATUS"] == "error"
    assert "non-finite" in error_result.iloc[0]["MESSAGE"]
    assert np.isnan(error_result.iloc[0]["VALUE"])

    drop_result = compute_external_metric_table(
        table,
        _metric_spec(metrics=("max_value", "auc_trapezoidal"), missing_policy="drop"),
    )
    assert drop_result["STATUS"].tolist() == ["ok", "ok"]
    assert drop_result.loc[drop_result["METRIC"] == "max_value", "VALUE"].iloc[0] == 2.0
    assert drop_result.loc[drop_result["METRIC"] == "auc_trapezoidal", "VALUE"].iloc[0] == pytest.approx(1.5)


def test_metadata_and_unit_validation_are_explicit():
    with pytest.raises(ExternalMetricError, match="Missing requested metric metadata"):
        compute_external_metric_table(_long_table(), _metric_spec(metadata_columns=("missing_meta",)))

    heterogeneous = _long_table().copy()
    heterogeneous.loc[1, "UNIT"] = "mol"
    with pytest.raises(ExternalMetricError, match="heterogeneous units"):
        compute_external_metric_table(heterogeneous, _metric_spec())

    with pytest.raises(ExternalMetricError, match="expected 'mol'"):
        compute_external_metric_table(
            _long_table(),
            ExternalTimeSeriesAnalysisSpec(
                metrics=(ExternalMetricSpec(name="max_value"),),
                variables=(ExternalMetricVariableSpec(target_name="CENTRAL", required_unit="mol"),),
            ),
        )


def test_auc_unit_policy_is_deterministic_when_units_are_partial_or_missing():
    table = _long_table()[_long_table()["CASE_IDX"] == 0].query("VAR == 'CENTRAL'").copy()

    no_time_unit = compute_external_metric_table(
        table,
        _metric_spec(metrics=("auc_trapezoidal",), time_unit=None),
    )
    assert no_time_unit.iloc[0]["UNIT"] == "nmol*time"

    no_value_unit_table = table.copy()
    no_value_unit_table["UNIT"] = None
    time_only = compute_external_metric_table(
        no_value_unit_table,
        _metric_spec(metrics=("auc_trapezoidal",), time_unit="h"),
    )
    assert time_only.iloc[0]["UNIT"] == "value*h"

    no_units = compute_external_metric_table(
        no_value_unit_table,
        _metric_spec(metrics=("auc_trapezoidal",), time_unit=None),
    )
    assert no_units.iloc[0]["UNIT"] is None


def test_no_direct_scenario_result_conversion_or_runtime_calls():
    result = compute_external_metric_table(_long_table(), _metric_spec(metrics=("final_value",)))

    assert "RunOutcome" not in repr(result)
    assert "SimResult" not in repr(result)
    assert "FailedCase" not in repr(result)
    assert "FMPy" not in repr(result)
