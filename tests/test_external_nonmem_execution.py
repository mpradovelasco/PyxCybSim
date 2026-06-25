from __future__ import annotations

import builtins
import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from core.models_mo.external_nonmem_execution import (
    ExternalNONMEMExecutionError,
    ExternalNONMEMExecutionResult,
    ExternalNONMEMExecutionSpec,
    ExternalNONMEMFailedExecution,
    ExternalNONMEMRuntimeSpec,
    external_nonmem_execution_paths,
    load_external_nonmem_export_artifact,
    parse_nonmem_listing_diagnostics,
    parse_nonmem_results_fixture,
    prepare_external_nonmem_execution_request,
    run_external_nonmem_execution,
    write_external_nonmem_execution,
)
from core.models_mo.external_pk_exports import (
    ExternalDoseTableSpec,
    ExternalNONMEMExportArtifact,
    ExternalNONMEMExportSpec,
    ExternalObservationMapping,
    build_external_nonmem_dataset,
    write_external_nonmem_export,
)

pytestmark = pytest.mark.sandbox

FIXTURES = Path(__file__).parent / "fixtures"


def _long_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1", "S1", "S1", "S2", "S2", "S2"],
            "TIME": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0],
            "VAR": ["central_conc"] * 6,
            "VALUE": [1.0, 0.7, 0.3, 2.0, 1.3, 0.8],
            "UNIT": ["mg/L"] * 6,
            "subject_id": ["S1", "S1", "S1", "S2", "S2", "S2"],
            "case_id": [
                "S1__case-001",
                "S1__case-001",
                "S1__case-001",
                "S2__case-001",
                "S2__case-001",
                "S2__case-001",
            ],
        }
    )


def _dose_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1", "S2"],
            "TIME": [0.0, 0.0],
            "AMT": [100.0, 150.0],
            "RATE": [0.0, 0.0],
            "DUR": [0.0, 0.0],
            "CMT": [1, 1],
            "TIME_UNIT": ["h", "h"],
            "AMT_UNIT": ["mg", "mg"],
            "RATE_UNIT": ["mg/h", "mg/h"],
            "DUR_UNIT": ["h", "h"],
            "subject_id": ["S1", "S2"],
            "case_id": ["S1__case-001", "S2__case-001"],
        }
    )


def _artifact() -> ExternalNONMEMExportArtifact:
    return build_external_nonmem_dataset(
        _long_table(),
        ExternalNONMEMExportSpec(
            observations=(ExternalObservationMapping("central_conc", unit="mg/L", target_unit="mg/L", cmt=2),),
            dose=ExternalDoseTableSpec(dose_column="DOSE"),
            time_unit="h",
            require_cmt=True,
            metadata_columns=("subject_id", "case_id"),
            missing_unit_policy="error",
        ),
        dose_table=_dose_table(),
    )


def _execution_spec() -> ExternalNONMEMExecutionSpec:
    return ExternalNONMEMExecutionSpec(
        run_name="phase11_fake_nonmem",
        model_name="fixture_control_stream",
        control_stream_name="caller_owned_template.ctl",
        parser_metadata={"fixture_family": "phase11"},
        control_stream_provenance={"ownership": "caller_owned_reference"},
        provenance={"phase": "11"},
    )


def test_external_nonmem_execution_imports_without_optional_runtime_modules(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_nonmem_execution",
        "core.models_r",
        "core.scenarios",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "core.models_r" or name.startswith("core.models_r."):
            raise AssertionError("external NONMEM execution attempted to import core.models_r")
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("external NONMEM execution attempted to import core.scenarios")
        if name in {"fmpy", "OMPython"} or name.startswith(("fmpy.", "OMPython.")):
            raise AssertionError(f"external NONMEM execution attempted optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_nonmem_execution")


def test_fake_first_execution_preserves_input_artifact_and_builds_separate_result():
    artifact = _artifact()
    original_metadata = dict(artifact.metadata)

    result = run_external_nonmem_execution(artifact, _execution_spec())

    assert isinstance(result, ExternalNONMEMExecutionResult)
    assert dict(artifact.metadata) == original_metadata
    assert result.metadata["schema_id"] == "pyxcybsim.external_nonmem_execution"
    assert result.metadata["execution_backend"] == "fake"
    assert result.metadata["external_tool_execution"] is False
    assert result.metadata["nonmem_execution_performed"] is False
    assert result.metadata["fake_execution_performed"] is True
    assert result.metadata["r_execution_performed"] is False
    assert result.metadata["input_artifact_mutated"] is False
    assert result.metadata["unit_conversion_performed"] is False
    assert result.metadata["input_table_contract"] == "post_simulation_table_only"
    assert set(result.request.input_table_checksums) == {"nonmem_events"}
    assert result.request.prepared_argument_vector == ()
    assert result.raw_results["PARAM"].tolist()[:2] == ["n_observations", "max_observation"]
    assert result.metadata["control_stream_provenance"]["ownership"] == "caller_owned_reference"


def test_manifest_backed_input_reference_is_preserved(tmp_path):
    written_input = write_external_nonmem_export(_artifact(), tmp_path / "input")

    request = prepare_external_nonmem_execution_request(written_input, _execution_spec())

    assert request.input_manifest_reference["present"] is True
    assert request.input_manifest_reference["created_by"] == "core.models_mo.external_pk_exports"
    assert request.input_manifest_reference["artifacts"][0]["logical_name"] == "nonmem_events"

    loaded = load_external_nonmem_export_artifact(tmp_path / "input")
    loaded_request = prepare_external_nonmem_execution_request(loaded, _execution_spec())
    assert loaded_request.input_manifest_reference["present"] is True
    assert loaded_request.input_table_checksums["nonmem_events"]["sha256"]


def test_execution_result_files_are_deterministic_and_separate(tmp_path):
    result = run_external_nonmem_execution(_artifact(), _execution_spec())

    written = write_external_nonmem_execution(result, tmp_path / "execution")

    assert isinstance(written, ExternalNONMEMExecutionResult)
    assert written.manifest is not None
    paths = external_nonmem_execution_paths(tmp_path / "execution")
    assert paths["raw_results"].is_file()
    assert paths["metadata"].is_file()
    assert paths["diagnostics"].is_file()
    assert paths["manifest"].is_file()

    payload = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    assert payload["created_by"] == "core.models_mo.external_nonmem_execution"
    assert [item["logical_name"] for item in payload["artifacts"]] == [
        "nonmem_raw_results",
        "metadata",
        "diagnostics",
        "manifest",
    ]
    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    assert metadata["input_artifact_mutated"] is False
    assert metadata["input_table_checksums"]["nonmem_events"]["sha256"]


def test_invalid_table_only_input_contract_is_rejected():
    artifact = _artifact()
    bad = ExternalNONMEMExportArtifact(
        events_table=artifact.events_table,
        spec=artifact.spec,
        metadata={**dict(artifact.metadata), "table_contract": "wrong"},
        provenance=artifact.provenance,
    )

    with pytest.raises(ExternalNONMEMExecutionError, match="table_contract") as exc_info:
        prepare_external_nonmem_execution_request(bad, _execution_spec())

    assert exc_info.value.diagnostics[0].code == "invalid_input_contract"


def test_custom_runner_results_and_failures_are_structured_without_runtime(tmp_path):
    def custom_runner(_request):
        return SimpleNamespace(
            raw_results=pd.DataFrame(
                {
                    "ID": ["S1"],
                    "PARAM": ["THETA1"],
                    "VALUE": [42.0],
                    "SOURCE": ["custom"],
                }
            )
        )

    result = run_external_nonmem_execution(_artifact(), _execution_spec(), runner=custom_runner)

    assert isinstance(result, ExternalNONMEMExecutionResult)
    assert result.metadata["execution_backend"] == "custom_runner"
    assert result.raw_results["VALUE"].tolist() == [42.0]

    def failing_runner(_request):
        raise RuntimeError("synthetic NONMEM failure")

    failure = run_external_nonmem_execution(_artifact(), _execution_spec(), runner=failing_runner)

    assert isinstance(failure, ExternalNONMEMFailedExecution)
    assert failure.metadata["execution_status"] == "failed"
    assert failure.metadata["nonmem_execution_performed"] is False
    assert failure.diagnostics[0].code == "runner_failed"

    written_failure = write_external_nonmem_execution(failure, tmp_path / "failure")
    assert isinstance(written_failure, ExternalNONMEMFailedExecution)
    failure_paths = external_nonmem_execution_paths(tmp_path / "failure", include_raw_results=False)
    assert failure_paths["manifest"].is_file()
    assert not (tmp_path / "failure" / "nonmem_raw_results.csv").exists()


def test_fixture_first_result_and_listing_parsers():
    parsed = parse_nonmem_results_fixture(FIXTURES / "nonmem_success_table.csv")

    assert parsed["PARAM"].tolist() == ["THETA1", "OMEGA11", "THETA1"]
    assert parsed["VALUE"].tolist() == [1.25, 0.05, 1.35]

    diagnostics = parse_nonmem_listing_diagnostics(FIXTURES / "nonmem_failure_listing.txt")

    assert [item.code for item in diagnostics] == ["listing_warning", "listing_error", "listing_error"]
    assert diagnostics[-1].severity == "error"


def test_runtime_spec_rejects_real_execution_policy():
    with pytest.raises(ValueError, match="does not allow real NONMEM execution"):
        ExternalNONMEMRuntimeSpec(allow_real_execution=True)
