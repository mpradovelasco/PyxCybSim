from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecLoweringError,
    lower_experiment_spec,
    lower_external_experiment_spec,
    parse_experiment_spec_file,
    prepare_external_experiment,
    validate_experiment_spec,
)


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "experiments" / "tutorial" / "external_experimentspec_single_run_example.experimentspec"
DEMO_PATH = (
    ROOT
    / "experiments"
    / "tutorial"
    / "fake_first"
    / "external_experimentspec_single_run_demo.py"
)


def _load_demo_module():
    module_spec = importlib.util.spec_from_file_location("external_experimentspec_single_run_demo", DEMO_PATH)
    assert module_spec is not None
    assert module_spec.loader is not None
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def test_tutorial_external_experimentspec_file_exists() -> None:
    assert SPEC_PATH.exists()
    assert DEMO_PATH.exists()


def test_tutorial_external_experimentspec_parses_and_validates() -> None:
    spec = parse_experiment_spec_file(SPEC_PATH)

    assert spec.version == "1.1"
    assert spec.external is not None
    assert spec.external.model.backend.value == "fmu"
    assert spec.external.exports[0].kind == "pknca"
    assert validate_experiment_spec(spec).ok


def test_tutorial_external_experimentspec_prepares_and_lowers() -> None:
    spec = parse_experiment_spec_file(SPEC_PATH)

    prepared = prepare_external_experiment(spec)
    lowered = lower_external_experiment_spec(spec)

    assert prepared.model.backend.value == "fmu"
    assert lowered.runtime.output_interval == 1.0
    assert lowered.variables[0].output_name == "central_concentration"
    assert lowered.exports[0].name == "pknca_tables"


def test_tutorial_demo_fake_runner_is_deterministic() -> None:
    demo = _load_demo_module()

    result = demo.run_fake_demo()

    assert result.success
    assert result.outcome.backend_name == "fake-fmu"
    assert result.dataset_artifact is not None
    long_df = result.dataset_artifact.long_dataframe
    assert long_df["VAR"].tolist() == ["central_concentration"] * 3
    assert long_df["VALUE"].tolist() == [1.0, 0.72, 0.42]
    assert long_df["ID"].tolist() == ["TUTORIAL_001"] * 3

    export = result.export_artifacts["pknca_tables"]
    assert export.metadata["table_only"] is True
    assert export.concentration_table["CONC"].tolist() == [1.0, 0.72, 0.42]
    assert export.dose_table["DOSE"].tolist() == [100.0]


def test_tutorial_demo_main_runs_fake_first(capsys: pytest.CaptureFixture[str]) -> None:
    demo = _load_demo_module()

    assert demo.main() == 0
    output = capsys.readouterr().out
    assert "External .experimentspec single-run tutorial" in output
    assert "- runner backend: fake-fmu" in output
    assert "- success: True" in output


def test_internal_lowering_still_rejects_external_tutorial_spec() -> None:
    spec = parse_experiment_spec_file(SPEC_PATH)

    with pytest.raises(ExperimentSpecLoweringError, match="External"):
        lower_experiment_spec(spec)
