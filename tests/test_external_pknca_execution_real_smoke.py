from __future__ import annotations

import json

import pandas as pd
import pytest

from core.models_mo.external_pk_exports import (
    ExternalObservationMapping,
    ExternalPKNCAExportSpec,
    build_external_pknca_tables,
    write_external_pknca_export,
)
from core.models_mo.external_pknca_execution import (
    ExternalPKNCAExecutionResult,
    ExternalPKNCAExecutionSpec,
    ExternalPKNCAFailedExecution,
    ExternalPKNCARuntimeSpec,
    external_pknca_execution_paths,
    run_external_pknca_execution,
    write_external_pknca_execution,
)
from tools.agent.preflight_runtime import check_pknca, check_r, check_rpy2

pytestmark = pytest.mark.r


def _long_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1", "S1", "S1", "S1"],
            "TIME": [0.0, 1.0, 2.0, 4.0],
            "VAR": ["central_conc"] * 4,
            "VALUE": [0.0, 1.8, 1.0, 0.25],
            "UNIT": ["mg/L"] * 4,
            "subject_id": ["S1"] * 4,
            "case_id": ["S1__phase-11r"] * 4,
        }
    )


def _dose_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1"],
            "TIME": [0.0],
            "DOSE": [100.0],
            "AMT": [100.0],
            "ROUTE": ["extravascular"],
            "TIME_UNIT": ["h"],
            "DOSE_UNIT": ["mg"],
            "subject_id": ["S1"],
            "case_id": ["S1__phase-11r"],
        }
    )


def _artifact(tmp_path):
    artifact = build_external_pknca_tables(
        _long_table(),
        ExternalPKNCAExportSpec(
            observation=ExternalObservationMapping(
                "central_conc",
                unit="mg/L",
                target_unit="mg/L",
            ),
            time_unit="h",
            metadata_columns=("subject_id", "case_id"),
            missing_unit_policy="error",
        ),
        dose_table=_dose_table(),
    )
    return write_external_pknca_export(artifact, tmp_path / "input")


def _real_spec() -> ExternalPKNCAExecutionSpec:
    return ExternalPKNCAExecutionSpec(
        runtime=ExternalPKNCARuntimeSpec(
            backend="pknca_client",
            allow_real_execution=True,
            auto_install=False,
        ),
        metrics={
            "AUClast": ("auclast",),
            "Cmax": ("cmax",),
            "Tmax": ("tmax",),
        },
        interval_metadata={"start": 0.0, "end": "runtime_default", "source": "phase-11r-smoke"},
        route_assumptions={"route": "extravascular", "source": "dose table metadata"},
        provenance={"phase": "11R", "runtime_smoke": True},
    )


def _skip_if_preflight_unavailable() -> None:
    checks = [*check_r(), *check_rpy2(), *check_pknca()]
    failures = [item for item in checks if not item.ok]
    if failures:
        detail = "; ".join(f"{item.name}: {item.detail}" for item in failures)
        pytest.skip(f"R/rpy2/PKNCA preflight unavailable: {detail}")


def test_external_pknca_real_client_smoke_writes_separate_execution_artifact(tmp_path):
    _skip_if_preflight_unavailable()

    artifact = _artifact(tmp_path)
    original_metadata = dict(artifact.metadata)

    execution = run_external_pknca_execution(artifact, _real_spec())

    if isinstance(execution, ExternalPKNCAFailedExecution):
        diagnostics = [
            {
                "code": item.code,
                "message": item.message,
                "provenance": dict(item.provenance),
            }
            for item in execution.diagnostics
        ]
        pytest.fail(f"Real PKNCAClient smoke failed after successful preflight: {diagnostics}")

    assert isinstance(execution, ExternalPKNCAExecutionResult)
    assert dict(artifact.metadata) == original_metadata
    assert execution.metadata["execution_backend"] == "pknca_client"
    assert execution.metadata["external_tool_execution"] is True
    assert execution.metadata["r_execution_performed"] is True
    assert execution.metadata["fake_execution_performed"] is False
    assert execution.metadata["nonmem_execution_performed"] is False
    assert execution.metadata["input_artifact_mutated"] is False
    assert execution.metadata["unit_conversion_performed"] is False
    assert execution.metadata["input_manifest_reference"]["present"] is True
    assert set(execution.request.input_table_checksums) == {"pknca_concentration", "pknca_dose"}
    assert not execution.raw_results.empty
    assert {"PPTESTCD", "PPORRES"}.issubset(execution.raw_results.columns)

    written = write_external_pknca_execution(execution, tmp_path / "execution")
    assert isinstance(written, ExternalPKNCAExecutionResult)
    assert written.manifest is not None
    paths = external_pknca_execution_paths(tmp_path / "execution")
    assert paths["raw_results"].is_file()
    assert paths["metadata"].is_file()
    assert paths["diagnostics"].is_file()
    assert paths["manifest"].is_file()

    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    assert metadata["execution_backend"] == "pknca_client"
    assert metadata["r_execution_performed"] is True
    assert metadata["input_artifact_mutated"] is False
