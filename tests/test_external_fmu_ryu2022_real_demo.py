from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from core.models_mo.fmu_runtime import inspect_fmu_xml
from core.scenarios.experiment_specs import (
    parse_experiment_spec_file,
    prepare_external_experiment,
    validate_experiment_spec,
)


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "experiments" / "tutorial" / "ryu2022" / "external_fmu_ryu2022_single_run.experimentspec"
SCAFFOLD_PATH = ROOT / "experiments" / "tutorial" / "ryu2022" / "external_fmu_ryu2022_single_run.py"
DRIVER_MODULE = "experiments.tutorial.ryu2022.external_fmu_ryu2022_real_demo"
SCAFFOLD_MODULE = "experiments.tutorial.ryu2022.external_fmu_ryu2022_single_run"
SELECTED_VARIABLE = "Arterial.m[lvchems.ALFNIL]"


def test_real_ryu2022_experimentspec_files_exist() -> None:
    assert SPEC_PATH.exists()
    assert SCAFFOLD_PATH.exists()


def test_real_ryu2022_experimentspec_prepares_and_matches_fmu_metadata() -> None:
    spec = parse_experiment_spec_file(SPEC_PATH)

    assert spec.version == "1.1"
    assert spec.external is not None
    assert spec.external.model.backend.value == "fmu"
    assert validate_experiment_spec(spec).ok

    lowered = prepare_external_experiment(spec)
    assert lowered.model.model_id == "ryu2022_fullmod_fmu"
    assert lowered.runtime.start_time == 0.0
    assert lowered.runtime.stop_time == 720.0
    assert lowered.runtime.output_interval == 240.0
    assert lowered.variables[0].source == SELECTED_VARIABLE
    assert lowered.variables[0].output_name == "arterial_alfnil_mass"

    fmu_path = ROOT / lowered.model.fmu_path
    metadata = inspect_fmu_xml(fmu_path)
    variables = {variable.name: variable for variable in metadata.variables}
    assert SELECTED_VARIABLE in variables
    assert variables[SELECTED_VARIABLE].variable_type == "Real"
    assert variables[SELECTED_VARIABLE].unit == "kg"


def test_generated_scaffold_requires_explicit_fmu_runner() -> None:
    scaffold = importlib.import_module(SCAFFOLD_MODULE)

    with pytest.raises(RuntimeError, match="Pass fmu_runner"):
        scaffold.run(build_dataset=False, build_exports=False)


def test_real_driver_skips_cleanly_when_fmpy_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    driver = importlib.import_module(DRIVER_MODULE)
    helper = importlib.import_module("core.models_mo.external_real_driver")
    monkeypatch.setattr(
        helper,
        "_module_available",
        lambda name: False if name == "fmpy" else True,
    )

    assert driver.main([]) == 0
    output = capsys.readouterr().out
    assert "RESULT=SKIPPED" in output
    assert "FMPy is not importable" in output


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
    assert "run_fmu_external" not in text
