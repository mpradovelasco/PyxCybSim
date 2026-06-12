from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

import core.scenarios.experiment_specs as experiment_specs

pytestmark = pytest.mark.sandbox


ROOT = Path(__file__).resolve().parents[1]
TUTORIAL_DIR = ROOT / "experiments" / "tutorial"

EXAMPLES = (
    "01_lti_fixed_dose_datasets",
    "02_lti_population_iov_summary",
    "03_dynamic_nonlinear_baseline",
    "04_dynamic_population_residual_summary",
    "05_dynamic_exports_pknca_nonmem",
    "06_safe_population_expressions",
)

GENERIC_NOTEBOOK_CELL_TYPES = [
    "markdown",
    "markdown",
    "code",
    "code",
    "code",
    "code",
    "code",
    "code",
    "code",
    "code",
    "markdown",
]

DIDACTIC_NOTEBOOK_CELL_TYPES = [
    "markdown",
    "markdown",
    "code",
    "code",
    "markdown",
    "code",
    "markdown",
    "code",
    "code",
    "code",
    "code",
    "code",
    "code",
    "code",
    "markdown",
]


def _import_runner(path: Path, *, suffix: str = "") -> ModuleType:
    module_name = f"tutorial_{path.stem}{suffix}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _artifact_table(result: Any, artifact_name: str, table_name: str = "data") -> Any:
    return result.dataset_artifacts[artifact_name].tables[table_name]


def _read_notebook(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _runner_has_didactic_lowering_helpers(path: Path) -> bool:
    source = path.read_text(encoding="utf-8")
    return all(
        marker in source
        for marker in (
            "def prepare(",
            "def print_lowering_summary(",
            "def materialize_cases_preview(",
        )
    )


@pytest.mark.parametrize("name", EXAMPLES)
def test_tutorial_examples_have_colocated_source_runner_and_notebook(name: str) -> None:
    spec_path = TUTORIAL_DIR / f"{name}.experimentspec"
    runner_path = TUTORIAL_DIR / f"{name}.py"
    notebook_path = TUTORIAL_DIR / f"{name}.ipynb"

    assert spec_path.exists()
    assert runner_path.exists()
    assert notebook_path.exists()
    assert "VERSION: 1.0" in spec_path.read_text(encoding="utf-8")


def test_tutorial_does_not_use_nested_experiment_specs_folder() -> None:
    assert not (TUTORIAL_DIR / "experiment_specs").exists()


@pytest.mark.parametrize("name", EXAMPLES)
def test_generated_tutorial_runners_are_import_inert(
    name: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner_path = TUTORIAL_DIR / f"{name}.py"

    def forbidden_run(_path: Path) -> object:
        raise AssertionError("runner import executed the experiment")

    monkeypatch.setattr(experiment_specs, "run_experiment_spec_file", forbidden_run)

    module = _import_runner(runner_path, suffix="_inert")

    assert (TUTORIAL_DIR / f"{name}.experimentspec").resolve() == module.SPEC_PATH
    assert module.run_experiment_spec_file is forbidden_run
    assert callable(module.run)


@pytest.mark.parametrize("name", EXAMPLES)
def test_generated_tutorial_notebooks_are_clean_scaffolds(name: str) -> None:
    notebook = _read_notebook(TUTORIAL_DIR / f"{name}.ipynb")
    runner_path = TUTORIAL_DIR / f"{name}.py"
    cells = notebook["cells"]
    has_didactic_lowering = _runner_has_didactic_lowering_helpers(runner_path)

    assert notebook["nbformat"] == 4
    assert [cell["cell_type"] for cell in cells] == (
        DIDACTIC_NOTEBOOK_CELL_TYPES if has_didactic_lowering else GENERIC_NOTEBOOK_CELL_TYPES
    )
    if has_didactic_lowering:
        assert "Pre-execution lowering" in cells[4]["source"]
        assert "runner.prepare()" in cells[5]["source"]
        assert "runner.print_lowering_summary(lowered)" in cells[5]["source"]
        assert "Materialized cases" in cells[6]["source"]
        assert "runner.materialize_cases_preview(lowered, limit=5)" in cells[7]["source"]
        assert "result = runner.run()" in cells[8]["source"]
    else:
        assert "result = runner.run()" in cells[4]["source"]
    for cell in cells:
        if cell["cell_type"] == "code":
            assert cell["execution_count"] is None
            assert cell["outputs"] == []


@pytest.mark.parametrize("name", EXAMPLES)
def test_tutorial_examples_run_successfully(name: str) -> None:
    result = _import_runner(TUTORIAL_DIR / f"{name}.py", suffix="_run").run()

    assert result.outcomes
    assert "observations" in result.datasets
    assert "observations" in result.dataset_artifacts
    assert not result.datasets["observations"].empty


def test_lti_fixed_dose_example_covers_datasets_dose_artifacts_and_metrics() -> None:
    result = _import_runner(TUTORIAL_DIR / "01_lti_fixed_dose_datasets.py").run()
    observations = result.datasets["observations"]

    assert {"Cp", "Ac"} <= set(observations["VAR"])
    assert {"original_arm", "dose_value", "dose_unit"} <= set(observations.columns)
    assert "doses" in result.dataset_artifacts
    assert {"auc_cp", "cmax_cp", "tmax_cp"} <= set(result.metric_artifacts)


def test_lti_population_iov_example_covers_occasion_metadata_and_summaries() -> None:
    result = _import_runner(TUTORIAL_DIR / "02_lti_population_iov_summary.py").run()
    observations = result.datasets["observations"]

    assert {"subject_id", "occasion", "occasion_index"} <= set(observations.columns)
    assert {"eta.eta_CL", "iov_eta.cl_iov", "iov_factor.cl_iov"} <= set(observations.columns)
    assert observations["occasion"].notna().all()
    assert {"cp_by_occasion", "auc_by_occasion"} <= set(result.summary_artifacts)
    assert "auc_cp" in result.metric_artifacts


def test_dynamic_baseline_example_covers_dynamic_dataset_and_metrics() -> None:
    result = _import_runner(TUTORIAL_DIR / "03_dynamic_nonlinear_baseline.py").run()
    observations = result.datasets["observations"]

    assert {"Ac", "R", "Cplx"} <= set(observations["VAR"])
    assert {"auc_ac", "cmax_ac"} <= set(result.metric_artifacts)


def test_dynamic_population_residual_example_covers_observed_values_and_summaries() -> None:
    result = _import_runner(TUTORIAL_DIR / "04_dynamic_population_residual_summary.py").run()
    observations = result.datasets["observations"]

    assert {"subject_id", "eta.eta_CL"} <= set(observations.columns)
    assert "OBS_VALUE" in observations.columns
    assert observations["OBS_VALUE"].notna().all()
    assert {"ac_clean_by_subject", "ac_observed_by_subject"} <= set(result.summary_artifacts)


def test_dynamic_exports_example_covers_pknca_and_nonmem_table_artifacts() -> None:
    result = _import_runner(TUTORIAL_DIR / "05_dynamic_exports_pknca_nonmem.py").run()

    assert {"dyn_events", "pknca_clean", "pknca_observed", "nonmem"} <= set(
        result.dataset_artifacts
    )
    assert set(result.dataset_artifacts["pknca_clean"].tables) == {"conc", "dose"}
    assert set(result.dataset_artifacts["pknca_observed"].tables) == {"conc", "dose"}
    assert set(result.dataset_artifacts["nonmem"].tables) == {"events"}
    assert "OBS_VALUE" in _artifact_table(result, "observations").columns


def test_safe_population_expression_example_materializes_deterministically() -> None:
    first = _import_runner(TUTORIAL_DIR / "06_safe_population_expressions.py").run()
    second = _import_runner(
        TUTORIAL_DIR / "06_safe_population_expressions.py",
        suffix="_repeat",
    ).run()

    first_obs = first.datasets["observations"]
    second_obs = second.datasets["observations"]

    assert {"subject_id", "covariate.WT", "eta.eta_CL"} <= set(first_obs.columns)
    assert first_obs["subject_id"].nunique() == 3
    assert first_obs[["ID", "TIME", "VAR", "VALUE"]].equals(
        second_obs[["ID", "TIME", "VAR", "VALUE"]]
    )
    assert "cp_by_subject" in first.summary_artifacts
