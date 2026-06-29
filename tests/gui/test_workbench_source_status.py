import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.artifact_registry import ArtifactKind, classify_artifact
from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
    BuilderKind,
)
from gui.pyxcybsim_workbench.services.external_simulation_builder_service import (
    draft_external_simulation_builder_source,
)
from gui.pyxcybsim_workbench.services.source_status import (
    SourceStatus,
    SourceStatusInfo,
    classify_source_status,
)
from gui.pyxcybsim_workbench.widgets.project_tree import build_project_tree_rows, source_status_label
from gui.pyxcybsim_workbench.widgets.project_tree import (
    ARTIFACT_PATH_ROLE,
    NODE_KIND_ARTIFACT,
    NODE_KIND_PROJECT,
    NODE_KIND_ROLE,
    artifact_path_from_item,
)
from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_editor

pytestmark = pytest.mark.sandbox


class _FakeTreeItem:
    def __init__(self, values: dict[int, object]) -> None:
        self._values = values

    def data(self, _column: int, role: int) -> object:
        return self._values.get(role)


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


def test_source_status_labels_are_distinguishable() -> None:
    labels = {status: source_status_label(SourceStatusInfo(status)) for status in SourceStatus}

    assert len(set(labels.values())) == len(SourceStatus)
    assert labels[SourceStatus.STALE_GENERATED] == "stale-generated"
    assert labels[SourceStatus.EXTERNAL_ARTIFACT] == "external"


def test_source_editor_plan_allows_authoritative_sources(tmp_path: Path) -> None:
    paths = (
        tmp_path / "demo.modelspec",
        tmp_path / "demo.experimentspec",
        tmp_path / "demo.simulationbuilder.json",
    )
    for path in paths:
        path.write_text("source text\n", encoding="utf-8")

    plans = [plan_source_editor(path) for path in paths]

    assert all(plan.source_status.status is SourceStatus.SOURCE for plan in plans)
    assert all(plan.editable for plan in plans)
    assert all(plan.read_only_reason == "" for plan in plans)
    assert all(plan.llm_assistance_available for plan in plans)
    assert plans[0].generation_available
    assert not plans[0].experiment_runner_generation_available
    assert not plans[1].generation_available
    assert plans[1].experiment_runner_generation_available
    assert not plans[2].generation_available
    assert not plans[2].experiment_runner_generation_available
    assert plans[2].simulation_builder_generation_available
    assert not plans[2].external_simulation_builder_generation_available


def test_source_editor_plan_marks_external_simulation_builder_sources(tmp_path: Path) -> None:
    builder = tmp_path / "external.simulationbuilder.json"
    builder.write_text(
        draft_external_simulation_builder_source(
            BuilderKind.EXTERNAL_OM,
            name="external",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    plan = plan_source_editor(builder)

    assert plan.editable
    assert plan.simulation_builder_generation_available
    assert plan.external_simulation_builder_generation_available


def test_source_status_uses_declared_builder_generation_path(tmp_path: Path) -> None:
    builder = tmp_path / "demo.simulationbuilder.json"
    script = tmp_path / "generated_demo.py"
    builder.write_text(
        json.dumps(
            {
                "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
                "kind": "basic_simulation",
                "name": "demo",
                "source": {},
                "model": {
                    "module": "core.models_py.models.two_comp_depot",
                    "factory": "make_model",
                },
                "time": {"start": 0.0, "end": 1.0, "dt": 1.0},
                "parameters": {},
                "initial": {"Ac": 0.0},
                "inputs": {"events": []},
                "outputs": ["Cp"],
                "execution": {"engine": "lin"},
                "datasets": [],
                "generation": {"python_path": "generated_demo.py"},
                "metadata": {},
            }
        ),
        encoding="utf-8",
    )
    script.write_text("# generated\n", encoding="utf-8")

    info = classify_source_status(script)
    plan = plan_source_editor(script)

    assert classify_artifact(script) is ArtifactKind.PYTHON
    assert info.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
    assert info.source_path == builder
    assert not plan.editable
    assert plan.generated_from_path == builder
    assert plan.llm_assistance_available


def test_source_editor_plan_protects_generated_artifacts(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    notebook = tmp_path / "case.ipynb"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")
    notebook.write_text("{}", encoding="utf-8")

    runner_plan = plan_source_editor(runner)
    notebook_plan = plan_source_editor(notebook)

    assert runner_plan.source_status.status in {
        SourceStatus.GENERATED,
        SourceStatus.STALE_GENERATED,
    }
    assert not runner_plan.editable
    assert runner_plan.read_only_reason == "generated artifact"
    assert runner_plan.llm_assistance_available
    assert runner_plan.notebook_generation_available
    assert notebook_plan.source_status.status in {
        SourceStatus.GENERATED,
        SourceStatus.STALE_GENERATED,
    }
    assert not notebook_plan.editable
    assert not notebook_plan.notebook_generation_available


def test_source_editor_plan_marks_generated_model_origin(tmp_path: Path) -> None:
    models = tmp_path / "core" / "models_py" / "models"
    specs = tmp_path / "core" / "models_py" / "model_specs"
    models.mkdir(parents=True)
    specs.mkdir(parents=True)
    module = models / "two_comp.py"
    spec = specs / "two_comp.modelspec"
    module.write_text("# generated\n", encoding="utf-8")
    spec.write_text("MODEL: two_comp\n", encoding="utf-8")

    module_plan = plan_source_editor(module, project_root=tmp_path)
    spec_plan = plan_source_editor(spec, project_root=tmp_path)

    assert module_plan.generated_from_path == spec
    assert not module_plan.editable
    assert module_plan.read_only_reason == "generated artifact"
    assert spec_plan.generation_available


def test_source_editor_plan_allows_detached_artifact(tmp_path: Path) -> None:
    detached = tmp_path / "case__detached.py"
    detached.write_text("# detached\n", encoding="utf-8")

    plan = plan_source_editor(detached)

    assert plan.source_status.status is SourceStatus.DETACHED
    assert plan.editable
    assert plan.llm_assistance_available


def test_project_tree_rows_preserve_artifact_status_labels(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    output = tmp_path / "outputs" / "dataset_long.csv"
    fmu = tmp_path / "model.fmu"
    unknown = tmp_path / "notes.custom"
    output.parent.mkdir()
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")
    output.write_text("time,value\n", encoding="utf-8")
    fmu.write_text("", encoding="utf-8")
    unknown.write_text("", encoding="utf-8")

    rows = build_project_tree_rows(project_root=tmp_path)
    labels = {row.source_status.status: row.status_label for row in rows}

    assert labels[SourceStatus.SOURCE] == "source"
    assert labels[SourceStatus.OUTPUT] == "output"
    assert labels[SourceStatus.EXTERNAL_ARTIFACT] == "external"
    assert labels[SourceStatus.UNKNOWN] == "unknown"
    assert any(row.status_label in {"generated", "stale-generated"} for row in rows)


def test_artifact_path_from_item_ignores_non_artifact_rows(tmp_path: Path) -> None:
    root_item = _FakeTreeItem({NODE_KIND_ROLE: NODE_KIND_PROJECT})
    untyped_item = _FakeTreeItem({ARTIFACT_PATH_ROLE: str(tmp_path / "case.experimentspec")})
    artifact_path = tmp_path / "case.experimentspec"
    artifact_item = _FakeTreeItem(
        {
            NODE_KIND_ROLE: NODE_KIND_ARTIFACT,
            ARTIFACT_PATH_ROLE: str(artifact_path),
        }
    )

    assert artifact_path_from_item(None) is None
    assert artifact_path_from_item(root_item) is None
    assert artifact_path_from_item(untyped_item) is None
    assert artifact_path_from_item(artifact_item) == artifact_path
