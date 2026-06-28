from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.artifact_registry import ArtifactKind, classify_artifact
from gui.pyxcybsim_workbench.services.source_status import SourceStatus, classify_source_status

pytestmark = pytest.mark.sandbox


def test_classifies_declarative_sources_and_simulation_builder(tmp_path: Path) -> None:
    model_spec = tmp_path / "demo.modelspec"
    experiment_spec = tmp_path / "demo.experimentspec"
    builder = tmp_path / "demo.simulationbuilder.json"

    for path in (model_spec, experiment_spec, builder):
        path.write_text("", encoding="utf-8")

    assert classify_artifact(model_spec) is ArtifactKind.MODEL_SPEC
    assert classify_source_status(model_spec).status is SourceStatus.SOURCE
    assert classify_artifact(experiment_spec) is ArtifactKind.EXPERIMENT_SPEC
    assert classify_source_status(experiment_spec).status is SourceStatus.SOURCE
    assert classify_artifact(builder) is ArtifactKind.SIMULATION_BUILDER
    assert classify_source_status(builder).status is SourceStatus.SOURCE


def test_classifies_generated_runner_and_staleness(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    runner.write_text("# runner\n", encoding="utf-8")
    spec.write_text("EXPERIMENT demo\n", encoding="utf-8")

    info = classify_source_status(runner)

    assert classify_artifact(runner) is ArtifactKind.GENERATED_EXPERIMENT_RUNNER
    assert info.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
    assert info.source_path == spec


def test_classifies_detached_python_and_notebook(tmp_path: Path) -> None:
    script = tmp_path / "case__detached.py"
    notebook = tmp_path / "case__detached.ipynb"
    script.write_text("", encoding="utf-8")
    notebook.write_text("{}", encoding="utf-8")

    assert classify_artifact(script) is ArtifactKind.DETACHED_PYTHON
    assert classify_source_status(script).status is SourceStatus.DETACHED
    assert classify_artifact(notebook) is ArtifactKind.DETACHED_NOTEBOOK
    assert classify_source_status(notebook).status is SourceStatus.DETACHED


def test_classifies_outputs_and_external_artifacts(tmp_path: Path) -> None:
    dataset = tmp_path / "outputs" / "dataset_long.csv"
    metric = tmp_path / "metrics" / "auc_metrics.csv"
    fmu = tmp_path / "model.fmu"
    package = tmp_path / "package.mo"
    dataset.parent.mkdir()
    metric.parent.mkdir()
    for path in (dataset, metric, fmu, package):
        path.write_text("", encoding="utf-8")

    assert classify_artifact(dataset) is ArtifactKind.DATASET_OUTPUT
    assert classify_source_status(dataset).status is SourceStatus.OUTPUT
    assert classify_artifact(metric) is ArtifactKind.METRIC_OUTPUT
    assert classify_artifact(fmu) is ArtifactKind.EXTERNAL_FMU
    assert classify_source_status(fmu).status is SourceStatus.EXTERNAL_ARTIFACT
    assert classify_artifact(package) is ArtifactKind.EXTERNAL_MODELICA


def test_classifies_generated_model_module_from_project_root(tmp_path: Path) -> None:
    models = tmp_path / "core" / "models_py" / "models"
    specs = tmp_path / "core" / "models_py" / "model_specs"
    models.mkdir(parents=True)
    specs.mkdir(parents=True)
    module = models / "two_comp.py"
    spec = specs / "two_comp.modelspec"
    module.write_text("# generated\n", encoding="utf-8")
    spec.write_text("MODEL two_comp\n", encoding="utf-8")

    assert classify_artifact(module, project_root=tmp_path) is ArtifactKind.GENERATED_MODEL_MODULE
    assert classify_source_status(module, project_root=tmp_path).source_path == spec
