from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def test_w7_experimentspec_table_first_runtime_smoke_passes_or_skips(
    tmp_path: Path,
) -> None:
    demo = importlib.import_module(
        "experiments.tutorial.fake_first.external_expression_input_trajectory_wrapper_demo"
    )

    report = demo.run_runtime_smoke(output_dir=tmp_path)
    report_path = tmp_path / demo.RUNTIME_SMOKE_REPORT_FILENAME
    payload = json.loads(report_path.read_text(encoding="utf-8"))

    assert payload == report
    assert payload["phase"] == "External Layer vNext Phase W7"
    assert payload["entry_point"] == "run_external_experiment_spec"
    assert payload["classification"] == (
        "optional real OM .experimentspec table-first runtime smoke"
    )
    if payload["status"] == "skipped":
        pytest.skip(payload["skip_reason"])

    assert payload["status"] == "passed", payload.get("error") or payload.get("comparison")
    assert payload["w6_x5_x6_path"] == {
        "integration_phase": "External Layer vNext Phase W6",
        "materialization_phase": "External Layer vNext Phase X5",
        "binding_phase": "External Layer vNext Phase X6",
        "execution_policy": "table_first_explicit_wrapper",
    }
    assert payload["generated_modelica_source"] is False
    assert payload["generated_wrapper_auto_binding"] is False
    assert payload["wrapper_metadata"]["wrapper_class"] == "CombiTimeTableSmoke.TableSignal"
    assert payload["wrapper_metadata"]["simulated_modelica_class"] == (
        "CombiTimeTableSmoke.TableSignal"
    )
    assert payload["parameter_overrides"]["inputTableName"] == "u_in"
    assert payload["parameter_overrides"]["inputFileName"].endswith(
        "ExternalExpressionInputRuntimeSmoke_input_u_in.txt"
    )
    assert Path(payload["artifact_paths"]["table_file"]).is_file()
    assert payload["table_provenance"]["table_format"] == "modelica_text"
    assert payload["table_provenance"]["path"] == payload["artifact_paths"]["table_file"]
    assert payload["sampled_expected"]["times"] == payload["runtime_observed"]["times"]
    assert payload["runtime_expected"]["times"] == payload["runtime_observed"]["times"]
    assert len(payload["sampled_expected"]["values"]) == 25
    assert len(payload["runtime_expected"]["values"]) == 25
    assert len(payload["runtime_observed"]["values"]) == 25
    assert payload["comparison"]["passed"] is True
    assert payload["comparison"]["max_abs_error"] <= payload["abs_tolerance"]
    assert payload["comparison"]["max_rel_error"] <= payload["rel_tolerance"]
