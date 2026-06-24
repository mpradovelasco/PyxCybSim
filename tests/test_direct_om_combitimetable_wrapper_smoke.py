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
    assert "TUTORIAL_PATH=explicit wrapper/table dynamic input" in out
    assert "ORIGINAL_MODELICA_CLASS=none_standalone_wrapper_smoke" in out
    assert "SIMULATED_MODELICA_CLASS=CombiTimeTableSmoke.TableSignal" in out
    assert "WRAPPER_CLASS=CombiTimeTableSmoke.TableSignal" in out
    assert "REPORT_PATH=not_applicable_runtime_plot_only" in out
    assert ("RESULT=PASSED" in out) or ("RESULT=SKIPPED" in out)
    if "RESULT=PASSED" in out:
        assert "INPUT_TRAJECTORY_CONSUMPTION=true" in out
        assert "RUNTIME_EVIDENCE_STATUS=passed" in out
        assert "OUTPUT_CHANGED=true" in out
        assert "WRAPPER_MODEL=CombiTimeTableSmoke.TableSignal" in out
    else:
        assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
