from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.models_mo.om_runtime import OMSimulationResult
from experiments.tutorial import (
    direct_om_reviewed_expression_wrapper_binding_demo as demo,
)


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def test_direct_om_reviewed_binding_demo_passes_or_skips(
    tmp_path: Path,
    capsys,
) -> None:
    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert (
        "CLASSIFICATION=real direct OM reviewed analytic wrapper binding smoke"
        in out
    )
    assert (
        "TUTORIAL_PATH=generated analytic wrapper artifact -> X9 review -> "
        "X11 reviewed binding -> optional X12 runtime evidence"
    ) in out
    assert "ORIGINAL_MODELICA_CLASS=none_generated_standalone_wrapper" in out
    assert "SIMULATED_MODELICA_CLASS=GeneratedExpressionWrappers.AnalyticSignal" in out
    assert "X9_REVIEW_PASSED=true" in out
    assert "X11_BINDING_PREPARED=true" in out
    assert "GENERATED_WRAPPER_REGISTERED=false" in out
    assert "EXPERIMENTSPEC_RUNTIME_CHANGED=false" in out
    assert (tmp_path / "x9_equivalence_report.json").is_file()
    assert (
        tmp_path
        / "generated_wrappers"
        / "GeneratedExpressionWrappers"
        / "package.mo"
    ).is_file()
    assert (tmp_path / demo.X12_REPORT_FILENAME).is_file()
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)

    payload = _read_x12_report(tmp_path)
    assert payload["phase"] == "External Layer vNext Phase X12"
    assert payload["x11_binding_prepared"] is True
    assert payload["direct_om_request_prepared"] is True
    assert payload["generated_wrapper_registered"] is False
    assert payload["experimentspec_runtime_changed"] is False
    assert payload["x11_request"]["model_class"] == demo.WRAPPER_MODEL_CLASS

    if "RESULT=PASSED" in out:
        assert "RUNTIME_EVIDENCE_STATUS=passed" in out
        assert "GENERATED_PACKAGE_PATH=" in out
        assert "REPORT_PATH=" in out
        assert "RUNTIME_OUTPUT_MATCHED_X9=true" in out
        assert "WRAPPER_MODEL=GeneratedExpressionWrappers.AnalyticSignal" in out
        assert "MAX_ABSOLUTE_RUNTIME_DIFFERENCE=" in out
        assert payload["status"] == "passed"
        assert payload["runtime_output_matched_x9"] is True
        assert payload["runtime"]["runtime_values"]
    else:
        assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
        assert "RUNTIME_OUTPUT_MATCHED_X9=not_proven" in out
        assert "REASON=" in out
        assert payload["status"] == "skipped"
        assert payload["backend_runtime_invoked"] is False


def test_direct_om_reviewed_binding_demo_fake_pass_report_shape(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    def fake_runtime(prepared):
        request = prepared.binding.request
        return OMSimulationResult(
            model_class=request.model_class,
            time=tuple(prepared.review_report.modelica_time_values),
            outputs={
                demo.OUTPUT_VARIABLE: tuple(prepared.review_report.table_values),
            },
            variable_requests=tuple(request.variables),
            request=request,
            result_file=tmp_path / "fake_result.mat",
            working_directory=tmp_path / "om_work",
            provenance={
                **dict(request.provenance),
                "openmodelica_version": "fake-openmodelica",
            },
        )

    monkeypatch.setattr(demo, "_run_runtime_smoke", fake_runtime)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "RESULT=PASSED" in out
    assert "X11_BINDING_PREPARED=true" in out
    assert "RUNTIME_EVIDENCE_STATUS=passed" in out
    assert "RUNTIME_OUTPUT_MATCHED_X9=true" in out

    payload = _read_x12_report(tmp_path)
    assert payload["status"] == "passed"
    assert payload["backend_runtime_invoked"] is True
    assert payload["runtime_output_matched_x9"] is True
    assert payload["runtime"]["runtime_values"] == payload["runtime"]["expected_values"]
    assert payload["runtime"]["openmodelica_version"] == "fake-openmodelica"
    assert payload["x11_binding"]["phase"] == "External Layer vNext Phase X11"
    assert payload["x11_binding"]["backend_runtime_invoked"] is False


def test_direct_om_reviewed_binding_demo_skip_keeps_review_and_binding_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    def skip_runtime():
        raise demo.DemoSkip("forced unavailable runtime")

    monkeypatch.setattr(demo, "_create_checked_backend", skip_runtime)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "RESULT=SKIPPED" in out
    assert "X9_REVIEW_PASSED=true" in out
    assert "X11_BINDING_PREPARED=true" in out
    assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
    assert "RUNTIME_OUTPUT_MATCHED_X9=not_proven" in out
    assert "forced unavailable runtime" in out
    assert (tmp_path / "x9_equivalence_report.json").is_file()
    assert (tmp_path / demo.X12_REPORT_FILENAME).is_file()

    payload = _read_x12_report(tmp_path)
    assert payload["status"] == "skipped"
    assert payload["reason"] == "forced unavailable runtime"
    assert payload["x11_binding_prepared"] is True
    assert payload["backend_runtime_invoked"] is False
    assert payload["x11_binding"]["direct_om_request_prepared"] is True


def _read_x12_report(output_dir: Path) -> dict:
    return json.loads((output_dir / demo.X12_REPORT_FILENAME).read_text())
