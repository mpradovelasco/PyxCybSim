from __future__ import annotations

import builtins
import importlib
import json
import sys
from types import SimpleNamespace

import pandas as pd
import pytest

from core.models_mo.external_pk_exports import (
    ExternalObservationMapping,
    ExternalPKNCAExportArtifact,
    ExternalPKNCAExportSpec,
    build_external_pknca_tables,
    write_external_pknca_export,
)
from core.models_mo.external_pknca_execution import (
    ExternalPKNCAExecutionError,
    ExternalPKNCAExecutionResult,
    ExternalPKNCAExecutionSpec,
    ExternalPKNCAFailedExecution,
    ExternalPKNCARuntimeSpec,
    external_pknca_execution_paths,
    prepare_external_pknca_execution_request,
    run_external_pknca_execution,
    write_external_pknca_execution,
)

pytestmark = pytest.mark.sandbox


def _long_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1", "S1", "S1", "S2", "S2", "S2"],
            "TIME": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0],
            "VAR": ["central_conc"] * 6,
            "VALUE": [1.0, 0.7, 0.3, 2.0, 1.3, 0.8],
            "UNIT": ["mg/L"] * 6,
            "subject_id": ["S1", "S1", "S1", "S2", "S2", "S2"],
            "case_id": ["S1__case-001", "S1__case-001", "S1__case-001", "S2__case-001", "S2__case-001", "S2__case-001"],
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
            "ROUTE": ["iv", "iv"],
            "FORMULATION": ["solution", "solution"],
            "TIME_UNIT": ["h", "h"],
            "DOSE_UNIT": ["mg", "mg"],
            "RATE_UNIT": ["mg/h", "mg/h"],
            "DUR_UNIT": ["h", "h"],
            "subject_id": ["S1", "S2"],
            "case_id": ["S1__case-001", "S2__case-001"],
        }
    )


def _artifact() -> ExternalPKNCAExportArtifact:
    return build_external_pknca_tables(
        _long_table(),
        ExternalPKNCAExportSpec(
            observation=ExternalObservationMapping("central_conc", unit="mg/L", target_unit="mg/L"),
            time_unit="h",
            metadata_columns=("subject_id", "case_id"),
            missing_unit_policy="error",
        ),
        dose_table=_dose_table(),
    )


def _execution_spec() -> ExternalPKNCAExecutionSpec:
    return ExternalPKNCAExecutionSpec(
        metrics={
            "fake_auclast": ("auclast",),
            "fake_cmax": ("cmax",),
        },
        interval_metadata={"start": 0.0, "end": "inf", "source": "unit-test"},
        route_assumptions={"route": "iv", "source": "dose table metadata"},
        provenance={"phase": "9"},
    )


def test_external_pknca_execution_imports_without_optional_runtime_modules(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_pknca_execution",
        "core.models_r",
        "core.scenarios",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "core.models_r" or name.startswith("core.models_r."):
            raise AssertionError("external PKNCA execution attempted to import core.models_r")
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("external PKNCA execution attempted to import core.scenarios")
        if name in {"fmpy", "OMPython"} or name.startswith(("fmpy.", "OMPython.")):
            raise AssertionError(f"external PKNCA execution attempted optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_pknca_execution")


def test_fake_first_execution_preserves_input_artifact_and_builds_separate_result():
    artifact = _artifact()
    original_metadata = dict(artifact.metadata)

    result = run_external_pknca_execution(artifact, _execution_spec())

    assert isinstance(result, ExternalPKNCAExecutionResult)
    assert dict(artifact.metadata) == original_metadata
    assert result.metadata["schema_id"] == "pyxcybsim.external_pknca_execution"
    assert result.metadata["execution_backend"] == "fake"
    assert result.metadata["external_tool_execution"] is False
    assert result.metadata["r_execution_performed"] is False
    assert result.metadata["fake_execution_performed"] is True
    assert result.metadata["nonmem_execution_performed"] is False
    assert result.metadata["input_artifact_mutated"] is False
    assert result.metadata["unit_conversion_performed"] is False
    assert result.metadata["input_table_contract"] == "post_simulation_table_only"
    assert set(result.request.input_table_checksums) == {"pknca_concentration", "pknca_dose"}
    assert result.raw_results["PPTESTCD"].tolist()[:5] == ["auclast", "cmax", "tmax", "dose.count", "dose.first"]
    assert result.metrics_wide is not None
    assert result.metrics_wide["ID"].tolist() == ["S1", "S2"]
    assert result.metrics_wide["fake_auclast"].tolist() == [3.0, 3.0]
    assert result.metadata["interval_metadata"]["source"] == "unit-test"
    assert result.metadata["route_assumptions"]["route"] == "iv"


def test_manifest_backed_input_reference_is_preserved(tmp_path):
    written_input = write_external_pknca_export(_artifact(), tmp_path / "input")

    request = prepare_external_pknca_execution_request(written_input, _execution_spec())

    assert request.input_manifest_reference["present"] is True
    assert request.input_manifest_reference["created_by"] == "core.models_mo.external_pk_exports"
    assert [item["logical_name"] for item in request.input_manifest_reference["artifacts"]][:2] == [
        "pknca_concentration",
        "pknca_dose",
    ]


def test_execution_result_files_are_deterministic_and_separate(tmp_path):
    result = run_external_pknca_execution(_artifact(), _execution_spec())

    written = write_external_pknca_execution(result, tmp_path / "execution")

    assert isinstance(written, ExternalPKNCAExecutionResult)
    assert written.manifest is not None
    paths = external_pknca_execution_paths(tmp_path / "execution")
    assert paths["raw_results"].is_file()
    assert paths["metrics_wide"].is_file()
    assert paths["metadata"].is_file()
    assert paths["diagnostics"].is_file()
    assert paths["manifest"].is_file()

    payload = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    assert payload["created_by"] == "core.models_mo.external_pknca_execution"
    assert [item["logical_name"] for item in payload["artifacts"]] == [
        "pknca_raw_results",
        "pknca_metrics_wide",
        "metadata",
        "diagnostics",
        "manifest",
    ]
    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    assert metadata["input_artifact_mutated"] is False
    assert metadata["input_table_checksums"]["pknca_concentration"]["sha256"]


def test_invalid_table_only_input_contract_is_rejected():
    artifact = _artifact()
    bad = ExternalPKNCAExportArtifact(
        concentration_table=artifact.concentration_table,
        dose_table=artifact.dose_table,
        spec=artifact.spec,
        metadata={**dict(artifact.metadata), "table_contract": "wrong"},
        provenance=artifact.provenance,
    )

    with pytest.raises(ExternalPKNCAExecutionError, match="table_contract") as exc_info:
        prepare_external_pknca_execution_request(bad, _execution_spec())

    assert exc_info.value.diagnostics[0].code == "invalid_input_contract"


def test_custom_runner_results_and_failures_are_structured_without_r_runtime(tmp_path):
    def custom_runner(request):
        return SimpleNamespace(
            raw_results=pd.DataFrame(
                {
                    "ID": ["S1"],
                    "PPTESTCD": ["auclast"],
                    "PPORRES": [42.0],
                    "exclude": [""],
                }
            )
        )

    result = run_external_pknca_execution(
        _artifact(),
        ExternalPKNCAExecutionSpec(metrics={"fake_auclast": ("auclast",)}),
        runner=custom_runner,
    )

    assert isinstance(result, ExternalPKNCAExecutionResult)
    assert result.metadata["execution_backend"] == "custom_runner"
    assert result.metrics_wide is not None
    assert result.metrics_wide["fake_auclast"].tolist() == [42.0]

    def failing_runner(_request):
        raise RuntimeError("synthetic boom")

    failure = run_external_pknca_execution(_artifact(), _execution_spec(), runner=failing_runner)

    assert isinstance(failure, ExternalPKNCAFailedExecution)
    assert failure.metadata["execution_status"] == "failed"
    assert failure.metadata["r_execution_performed"] is False
    assert failure.diagnostics[0].code == "runner_failed"

    written_failure = write_external_pknca_execution(failure, tmp_path / "failure")
    assert isinstance(written_failure, ExternalPKNCAFailedExecution)
    failure_paths = external_pknca_execution_paths(
        tmp_path / "failure",
        include_raw_results=False,
        include_metrics_wide=False,
    )
    assert failure_paths["manifest"].is_file()
    assert not (tmp_path / "failure" / "pknca_raw_results.csv").exists()


def test_real_pknca_client_path_is_explicit_and_preflighted(monkeypatch):
    not_enabled = run_external_pknca_execution(
        _artifact(),
        ExternalPKNCAExecutionSpec(runtime=ExternalPKNCARuntimeSpec(backend="pknca_client")),
    )
    assert isinstance(not_enabled, ExternalPKNCAFailedExecution)
    assert not_enabled.diagnostics[0].code == "real_runtime_not_enabled"

    module = importlib.import_module("core.models_mo.external_pknca_execution")
    real_find_spec = module.importlib.util.find_spec

    def fake_find_spec(name):
        if name == "rpy2":
            return None
        return real_find_spec(name)

    monkeypatch.setattr(module.importlib.util, "find_spec", fake_find_spec)
    missing_rpy2 = run_external_pknca_execution(
        _artifact(),
        ExternalPKNCAExecutionSpec(
            runtime=ExternalPKNCARuntimeSpec(
                backend="pknca_client",
                allow_real_execution=True,
            )
        ),
    )

    assert isinstance(missing_rpy2, ExternalPKNCAFailedExecution)
    assert missing_rpy2.diagnostics[0].code == "rpy2_unavailable"
