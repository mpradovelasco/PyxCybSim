from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from core.models_mo.om_model_knowledge import BICMPK_DESCRIPTOR_ID, BICMPK_MODELICA_CLASS
from core.scenarios.experiment_specs import (
    parse_experiment_spec_file,
    prepare_external_experiment,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_single_run.experimentspec"
SCAFFOLD_PATH = ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_single_run.py"
DRIVER_MODULE = "experiments.tutorial.bicmpk.external_om_bicmpk_real_demo"
SCAFFOLD_MODULE = "experiments.tutorial.bicmpk.external_om_bicmpk_single_run"
SELECTED_VARIABLE = "central.c[lvchems.MD]"
SELECTED_ALIAS = "central_MD"


def test_real_bicmpk_experimentspec_files_exist() -> None:
    assert SPEC_PATH.exists()
    assert SCAFFOLD_PATH.exists()


def test_real_bicmpk_experimentspec_prepares_and_binds_model_knowledge() -> None:
    spec = parse_experiment_spec_file(SPEC_PATH)

    assert spec.version == "1.1"
    assert spec.external is not None
    assert spec.external.model.backend.value == "openmodelica"
    assert spec.external.model.model_knowledge_id == BICMPK_DESCRIPTOR_ID
    assert validate_experiment_spec(spec).ok
    assert validate_experiment_spec_model_bound(spec).ok

    lowered = prepare_external_experiment(spec)
    assert lowered.model.model_id == "bicmpk_direct_om"
    assert lowered.model.model_class == BICMPK_MODELICA_CLASS
    assert lowered.model.model_knowledge_id == BICMPK_DESCRIPTOR_ID
    assert lowered.runtime.start_time == 0.0
    assert lowered.runtime.stop_time == 86400.0
    assert lowered.runtime.number_of_intervals == 100
    assert lowered.runtime.parameter_overrides == {"desk.Dose.m": "1.0"}
    assert lowered.variables[0].source == SELECTED_VARIABLE
    assert lowered.variables[0].output_name == SELECTED_ALIAS
    assert lowered.variables[0].unit_source == "unknown"


def test_generated_scaffold_requires_explicit_om_runner() -> None:
    scaffold = importlib.import_module(SCAFFOLD_MODULE)

    with pytest.raises(RuntimeError, match="Pass om_runner"):
        scaffold.run(build_dataset=False, build_exports=False)


def test_real_driver_skips_cleanly_when_ompython_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    driver = importlib.import_module(DRIVER_MODULE)
    helper = importlib.import_module("core.models_mo.external_real_driver")
    monkeypatch.setattr(
        helper,
        "_module_available",
        lambda name: False if name == "OMPython" else True,
    )

    assert driver.main([]) == 0
    output = capsys.readouterr().out
    assert "RESULT=SKIPPED" in output
    assert "OMPython is not importable" in output


def test_real_driver_exposes_notebook_and_cli_entry_points(monkeypatch: pytest.MonkeyPatch) -> None:
    driver = importlib.import_module(DRIVER_MODULE)
    sentinel = object()

    monkeypatch.setattr(driver, "run_report_from_scaffold", lambda scaffold, *, options: sentinel)

    assert callable(driver.run_real)
    assert callable(driver.run_report)
    assert callable(driver.run)
    assert callable(driver.main)
    assert driver.run_report() is sentinel
    assert driver.run() is sentinel


def test_generated_scaffold_remains_policy_free() -> None:
    text = SCAFFOLD_PATH.read_text(encoding="utf-8")

    assert "Generated external runner scaffold" in text
    assert "external_real_driver" not in text
    assert "OMSessionController.create_real" not in text
