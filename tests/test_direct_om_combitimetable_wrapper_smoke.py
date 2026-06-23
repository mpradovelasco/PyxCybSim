from __future__ import annotations

import importlib

import pytest


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def test_direct_om_combitimetable_wrapper_demo_passes_or_skips(tmp_path, capsys):
    demo = importlib.import_module(
        "experiments.tutorial.direct_om_combitimetable_wrapper_demo"
    )

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "CLASSIFICATION=real direct OM CombiTimeTable input trajectory smoke" in out
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)
    if "RESULT=PASSED" in out:
        assert "INPUT_TRAJECTORY_CONSUMPTION=true" in out
        assert "OUTPUT_CHANGED=true" in out
        assert "WRAPPER_MODEL=CombiTimeTableSmoke.TableSignal" in out
