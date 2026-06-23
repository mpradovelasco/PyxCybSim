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
    assert "INPUT_TRAJECTORY_CONSUMPTION=false" in out
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)
