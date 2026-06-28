from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from scripts.experimentspec_generate import (
    classify_experiment_spec,
    generate_experiment_runner_source,
    main,
    write_experiment_runner,
)
from scripts.experimentspec_py_to_notebook import generate_notebook_document


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_SPEC = ROOT / "experiments" / "tutorial" / "external_experimentspec_single_run_example.experimentspec"
EXTERNAL_DEMO = (
    ROOT
    / "experiments"
    / "tutorial"
    / "fake_first"
    / "external_experimentspec_single_run_demo.py"
)
EXTERNAL_OM_REAL_DEMO = (
    ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_real_demo.py"
)
TASKS_JSON = ROOT / ".vscode" / "tasks.json"


INTERNAL_SPEC_TEXT = """\
EXPERIMENT: InternalToolingSmoke
VERSION: 1.0
"""


def _write_internal_spec(tmp_path: Path) -> Path:
    spec_path = tmp_path / "internal.experimentspec"
    spec_path.write_text(INTERNAL_SPEC_TEXT, encoding="utf-8")
    return spec_path


def _load_module(path: Path, name: str):
    module_spec = importlib.util.spec_from_file_location(name, path)
    assert module_spec is not None
    assert module_spec.loader is not None
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def test_tooling_classifies_internal_and_external_specs(tmp_path: Path) -> None:
    internal_spec = _write_internal_spec(tmp_path)

    assert classify_experiment_spec(internal_spec) == "internal"
    assert classify_experiment_spec(EXTERNAL_SPEC) == "external"


def test_internal_generation_still_uses_internal_runner_route(tmp_path: Path) -> None:
    internal_spec = _write_internal_spec(tmp_path)

    source = generate_experiment_runner_source(
        internal_spec,
        output_path=tmp_path / "internal.py",
    )

    assert "run_experiment_spec_file" in source
    assert "run_external_experiment_spec_file" not in source


def test_external_generation_uses_external_scaffold_not_internal_route(tmp_path: Path) -> None:
    source = generate_experiment_runner_source(
        EXTERNAL_SPEC,
        output_path=tmp_path / "external.py",
    )

    assert "run_external_experiment_spec_file" in source
    assert "prepare_external_experiment" in source
    assert "lower_external_experiment_spec" in source
    assert "def run(" in source
    assert "not dynamic solver inputs" in source
    assert "run_experiment_spec_file(SPEC_PATH)" not in source
    assert "lower_experiment_spec" not in source
    assert "prepare_experiment" not in source
    assert "materialize_experiment_cases" not in source
    assert "run_study" not in source
    assert "run_plan" not in source
    assert "run_cases" not in source


def test_external_include_lowering_stays_on_external_route(tmp_path: Path) -> None:
    source = generate_experiment_runner_source(
        EXTERNAL_SPEC,
        output_path=tmp_path / "external.py",
        include_lowering=True,
    )

    assert "run_external_experiment_spec_file" in source
    assert "prepare_external_experiment" in source
    assert "materialize_experiment_cases" not in source
    assert "prepare_experiment" not in source


def test_external_scaffold_imports_inert_and_requires_injection(tmp_path: Path) -> None:
    output_path = write_experiment_runner(EXTERNAL_SPEC, output_dir=tmp_path)

    module = _load_module(output_path, "generated_external_runner")

    assert module.SPEC_PATH == EXTERNAL_SPEC
    assert hasattr(module, "run")
    with pytest.raises(RuntimeError, match="Pass fmu_runner"):
        module.run()


def test_external_scaffold_runs_with_explicit_fake_runner_and_dose_tables(tmp_path: Path) -> None:
    output_path = write_experiment_runner(EXTERNAL_SPEC, output_dir=tmp_path)
    module = _load_module(output_path, "generated_external_runner_with_fake")
    demo = _load_module(EXTERNAL_DEMO, "external_experimentspec_single_run_demo_for_tooling")

    result = module.run(
        fmu_runner=demo.fake_fmu_runner,
        dose_tables=demo.build_tutorial_dose_tables(),
    )

    assert result.success
    assert result.outcome.backend_name == "fake-fmu"
    assert "pknca_tables" in result.export_artifacts


def test_external_cli_dry_run_prints_external_scaffold_without_writing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([str(EXTERNAL_SPEC), "--output-dir", str(tmp_path), "--dry-run"]) == 0

    output = capsys.readouterr().out
    assert "Would generate experiment runner" in output
    assert "run_external_experiment_spec_file" in output
    assert "run_experiment_spec_file(SPEC_PATH)" not in output
    assert not (tmp_path / EXTERNAL_SPEC.with_suffix(".py").name).exists()


def test_tutorial_demo_exposes_run_for_notebook_scaffold(tmp_path: Path) -> None:
    demo = _load_module(EXTERNAL_DEMO, "external_experimentspec_single_run_demo_entrypoint")
    document = generate_notebook_document(EXTERNAL_DEMO, output_path=tmp_path / "demo.ipynb")
    joined_source = "\n".join(str(cell["source"]) for cell in document["cells"])

    assert hasattr(demo, "run")
    assert "result = runner.run()" in joined_source


def test_external_real_notebook_mode_uses_real_driver_report_layout(tmp_path: Path) -> None:
    document = generate_notebook_document(
        EXTERNAL_OM_REAL_DEMO,
        output_path=tmp_path / "external_om_bicmpk_real_demo.ipynb",
        mode="external-real",
    )
    joined_source = "\n".join(str(cell["source"]) for cell in document["cells"])

    assert "runner.run_report()" in joined_source
    assert "REPORT_STATUS" in joined_source
    assert "dataset_artifact" in joined_source
    assert "export_artifacts" in joined_source
    assert "diagnostics" in joined_source
    assert "runner.run()" not in joined_source


def test_vscode_tasks_are_valid_and_include_external_tutorial_task() -> None:
    payload = json.loads(TASKS_JSON.read_text(encoding="utf-8"))
    labels = {task["label"]: task for task in payload["tasks"]}

    assert "PyxCybSim: experimentspec internal generate runner" in labels
    assert "PyxCybSim: experimentspec internal generate runner with lowering" in labels
    assert "PyxCybSim: experimentspec internal generate notebook" in labels
    assert "PyxCybSim: experimentspec external generate runner scaffold dry-run" in labels
    assert "PyxCybSim: experimentspec external run tutorial demo" in labels

    tutorial_task = labels["PyxCybSim: experimentspec external run tutorial demo"]
    args = tutorial_task["args"]
    assert "experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py" in args
    assert "run_experiment_spec_file" not in json.dumps(tutorial_task)
