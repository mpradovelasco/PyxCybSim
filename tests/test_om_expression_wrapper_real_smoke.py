from __future__ import annotations

from pathlib import Path

import pytest

from experiments.tutorial import direct_om_analytic_expression_wrapper_demo as demo


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def test_direct_om_analytic_expression_wrapper_demo_passes_or_skips(
    tmp_path: Path,
    capsys,
) -> None:
    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "CLASSIFICATION=real direct OM analytic expression wrapper smoke" in out
    assert (
        "TUTORIAL_PATH=generated analytic wrapper artifact -> X9 review -> "
        "optional X10 runtime evidence"
    ) in out
    assert "ORIGINAL_MODELICA_CLASS=none_generated_standalone_wrapper" in out
    assert "SIMULATED_MODELICA_CLASS=GeneratedExpressionWrappers.AnalyticSignal" in out
    assert "X9_REVIEW_PASSED=true" in out
    assert "GENERATED_WRAPPER_REGISTERED=false" in out
    assert "EXPERIMENTSPEC_RUNTIME_CHANGED=false" in out
    assert (tmp_path / "x9_equivalence_report.json").is_file()
    assert (
        tmp_path
        / "generated_wrappers"
        / "GeneratedExpressionWrappers"
        / "package.mo"
    ).is_file()
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)
    if "RESULT=PASSED" in out:
        assert "RUNTIME_EVIDENCE_STATUS=passed" in out
        assert "GENERATED_PACKAGE_PATH=" in out
        assert "REPORT_PATH=" in out
        assert "RUNTIME_OUTPUT_MATCHED_X9=true" in out
        assert "WRAPPER_MODEL=GeneratedExpressionWrappers.AnalyticSignal" in out
        assert "MAX_ABSOLUTE_RUNTIME_DIFFERENCE=" in out
        assert (tmp_path / "x10_runtime_smoke_report.json").is_file()
    else:
        assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
        assert "RUNTIME_OUTPUT_MATCHED_X9=not_proven" in out
        assert "REASON=" in out


def test_direct_om_analytic_expression_wrapper_demo_skip_keeps_review_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    def skip_runtime(*args, **kwargs):
        raise demo.DemoSkip("forced unavailable runtime")

    monkeypatch.setattr(demo, "_create_checked_controller", skip_runtime)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "RESULT=SKIPPED" in out
    assert "X9_REVIEW_PASSED=true" in out
    assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
    assert "RUNTIME_OUTPUT_MATCHED_X9=not_proven" in out
    assert "forced unavailable runtime" in out
    assert (tmp_path / "x9_equivalence_report.json").is_file()
    assert (tmp_path / "x10_runtime_smoke_report.json").is_file()
