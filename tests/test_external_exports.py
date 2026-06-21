from __future__ import annotations

import builtins
import importlib
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

from core.models_mo.external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalSimulationSpec,
    ExternalVariableRef,
)
from core.models_mo.external_exports import (
    ExternalExportError,
    ExternalExportManifest,
    export_external_outcome_tables,
    export_external_outcomes,
    external_export_paths,
)
from core.models_mo.external_datasets import ExternalDatasetError

pytestmark = pytest.mark.sandbox


def _outcome(
    *,
    case_id: str = "case-001",
    arm: str = "A",
    scale: float = 1.0,
) -> ExternalSimulationOutcome:
    fmu_path = Path(f"{case_id}.fmu")
    model = ExternalModelRef(
        name="Demo.Model",
        backend_family="fmu",
        artifact_path=fmu_path,
        provenance={"model_source": "synthetic", "artifact": fmu_path},
    )
    spec = ExternalSimulationSpec(
        model=model,
        start_time=0.0,
        stop_time=1.0,
        requested_outputs=("x", "k"),
        backend_name="fake-fmpy",
        provenance={
            "case_id": case_id,
            "case_metadata": {"arm": arm, "cohort": "C1"},
            "case_source": "unit-test",
        },
    )
    return ExternalSimulationOutcome(
        t=(0.0, 0.5, 1.0),
        values={
            "x": (1.0 * scale, 0.8 * scale, 0.6 * scale),
            "k": (0.1, 0.1, 0.1),
        },
        variables=(
            ExternalVariableRef(
                external_name="x",
                name="x",
                role="output",
                unit="mol",
                description="amount",
            ),
            ExternalVariableRef(
                external_name="k",
                name="k",
                role="parameter",
                unit="1/s",
                description="rate constant",
            ),
        ),
        model=model,
        backend_name="fake-fmpy",
        diagnostics=(
            ExternalDiagnostic(message="synthetic warning", severity="warning", backend="fake"),
        ),
        provenance={
            "backend": "fake-fmpy",
            "fmu_path": str(fmu_path),
            "spec": dict(spec.provenance),
            "path_value": fmu_path,
        },
        spec=spec,
    )


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_external_export_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_exports",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("export helper import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("export helper import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_exports")


def test_export_external_outcomes_writes_long_csv_and_manifest(tmp_path):
    manifest = export_external_outcomes(
        (_outcome(),),
        tmp_path,
        variables=("x",),
        case_metadata=("arm",),
        provenance={"export_label": "unit-test"},
    )

    assert isinstance(manifest, ExternalExportManifest)
    assert [artifact.logical_name for artifact in manifest.artifacts] == [
        "long",
        "metadata",
        "diagnostics",
        "manifest",
    ]
    assert manifest.outcome_count == 1
    assert manifest.variables == ("x",)
    assert manifest.provenance["export_label"] == "unit-test"

    long_path = tmp_path / "external_long.csv"
    manifest_path = tmp_path / "external_manifest.json"
    assert long_path.is_file()
    assert manifest_path.is_file()

    df = pd.read_csv(long_path)
    assert df["VAR"].tolist() == ["x", "x", "x"]
    assert df["VALUE"].tolist() == [1.0, 0.8, 0.6]
    assert df["UNIT"].unique().tolist() == ["mol"]
    assert df["arm"].unique().tolist() == ["A"]

    payload = _read_json(manifest_path)
    assert payload["created_by"] == "core.models_mo.external_exports"
    assert payload["artifacts"][0]["logical_name"] == "long"
    assert payload["artifacts"][0]["row_count"] == 3
    assert payload["variables"] == ["x"]


def test_export_external_outcomes_writes_wide_csv_metadata_and_diagnostics(tmp_path):
    manifest = export_external_outcomes(
        (_outcome(case_id="case-001"), _outcome(case_id="case-002", arm="B", scale=2.0)),
        tmp_path,
        variables=("k", "x"),
        case_metadata=True,
        include_wide=True,
        overwrite=True,
    )

    assert [artifact.logical_name for artifact in manifest.artifacts] == [
        "long",
        "wide",
        "metadata",
        "diagnostics",
        "manifest",
    ]
    assert manifest.include_wide is True
    assert manifest.variables == ("k", "x")

    wide_df = pd.read_csv(tmp_path / "external_wide.csv")
    assert list(wide_df.columns) == [
        "CASE_IDX",
        "ID",
        "TIME",
        "BACKEND",
        "MODEL",
        "k",
        "k_UNIT",
        "x",
        "x_UNIT",
        "arm",
        "cohort",
    ]
    assert wide_df["ID"].tolist() == ["case-001", "case-001", "case-001", "case-002", "case-002", "case-002"]
    assert wide_df["x"].tolist() == [1.0, 0.8, 0.6, 2.0, 1.6, 1.2]

    metadata = _read_json(tmp_path / "external_metadata.json")
    assert metadata["outcomes"][0]["case_id"] == "case-001"
    assert metadata["outcomes"][0]["model"]["artifact_path"] == "case-001.fmu"
    assert metadata["outcomes"][0]["variables"][0]["unit"] == "mol"
    assert metadata["outcomes"][0]["provenance"]["path_value"] == "case-001.fmu"

    diagnostics = _read_json(tmp_path / "external_diagnostics.json")
    assert diagnostics[0]["case_id"] == "case-001"
    assert diagnostics[0]["diagnostic"]["message"] == "synthetic warning"

    manifest_payload = _read_json(tmp_path / "external_manifest.json")
    assert manifest_payload["diagnostics_summary"] == {
        "count": 2,
        "severity_counts": {"warning": 2},
    }


def test_export_external_outcome_tables_writes_existing_dataframes(tmp_path):
    long_df = pd.DataFrame(
        {
            "CASE_IDX": [0],
            "ID": ["A"],
            "TIME": [0.0],
            "VAR": ["x"],
            "VALUE": [1.0],
        }
    )
    wide_df = pd.DataFrame({"CASE_IDX": [0], "ID": ["A"], "TIME": [0.0], "x": [1.0]})

    manifest = export_external_outcome_tables(
        tmp_path,
        long_df=long_df,
        wide_df=wide_df,
        metadata={"source": "prebuilt"},
        diagnostics=[],
        outcome_count=1,
    )

    assert manifest.variables == ("x",)
    assert pd.read_csv(tmp_path / "external_long.csv")["VALUE"].tolist() == [1.0]
    assert pd.read_csv(tmp_path / "external_wide.csv")["x"].tolist() == [1.0]
    assert _read_json(tmp_path / "external_metadata.json") == {"source": "prebuilt"}


def test_export_paths_are_deterministic(tmp_path):
    paths = external_export_paths(tmp_path, include_wide=True)

    assert paths == {
        "long": tmp_path / "external_long.csv",
        "metadata": tmp_path / "external_metadata.json",
        "diagnostics": tmp_path / "external_diagnostics.json",
        "manifest": tmp_path / "external_manifest.json",
        "wide": tmp_path / "external_wide.csv",
    }


def test_export_refuses_overwrite_unless_requested(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path)

    with pytest.raises(ExternalExportError, match="already exists"):
        export_external_outcomes((_outcome(),), tmp_path)

    manifest = export_external_outcomes((_outcome(),), tmp_path, overwrite=True)

    assert manifest.outcome_count == 1


def test_export_missing_variable_and_unsupported_format_are_clear(tmp_path):
    with pytest.raises(ExternalDatasetError, match="Missing external outcome variable"):
        export_external_outcomes((_outcome(),), tmp_path / "missing", variables=("missing",))

    with pytest.raises(ExternalExportError, match="Unsupported external export table format"):
        export_external_outcomes((_outcome(),), tmp_path / "bad-format", table_format="xlsx")  # type: ignore[arg-type]


def test_export_does_not_mutate_input_outcome(tmp_path):
    outcome = _outcome()
    before_values = dict(outcome.values)
    before_provenance = dict(outcome.provenance)

    export_external_outcomes((outcome,), tmp_path, variables=("x",), include_wide=True)

    assert dict(outcome.values) == before_values
    assert dict(outcome.provenance) == before_provenance
