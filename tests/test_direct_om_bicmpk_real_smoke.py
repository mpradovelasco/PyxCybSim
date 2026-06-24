from __future__ import annotations

import importlib

import pytest


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def test_direct_om_bicmpk_dose_override_demo_passes_or_skips(tmp_path, capsys):
    demo = importlib.import_module("experiments.tutorial.direct_om_bicmpk_dose_override_demo")

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "CLASSIFICATION=real direct OM scalar override smoke" in out
    assert "TUTORIAL_PATH=scalar parameter override" in out
    assert "WRAPPER_CLASS=none" in out
    assert "REPORT_PATH=not_applicable_scalar_override_demo" in out
    assert "INPUT_TRAJECTORY_CONSUMPTION=false" in out
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)
    if "RESULT=PASSED" in out:
        assert "RUNTIME_EVIDENCE_STATUS=passed" in out
    else:
        assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
