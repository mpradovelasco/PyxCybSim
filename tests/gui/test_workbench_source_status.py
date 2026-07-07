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
    NODE_KIND_FOLDER,
    NODE_KIND_PROJECT,
    NODE_RELATIVE_PATH_ROLE,
    NODE_KIND_ROLE,
    artifact_path_from_item,
    build_project_tree_plan,
    node_kind_from_item,
    node_relative_path_from_item,
)
from gui.pyxcybsim_workbench.widgets.source_editor import (
    SourceOpenTarget,
    plan_source_editor,
    plan_source_opening,
)
from gui.pyxcybsim_workbench.widgets.info_panel import plan_info_for_selection
from gui.pyxcybsim_workbench.services.workspace_routing import (
    WorkspaceTarget,
    plan_workspace_opening,
)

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
    runner.write_text("# generated runner\n", encoding="utf-8")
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
    models = tmp_path / "pyxcybsim" / "models" / "models_py"
    specs = tmp_path / "pyxcybsim" / "models" / "models_py"
    models.mkdir(parents=True)
    specs.mkdir(parents=True, exist_ok=True)
    module = models / "two_comp.py"
    spec = specs / "two_comp.modelspec"
    module.write_text("# generated\n", encoding="utf-8")
    spec.write_text("MODEL two_comp\n", encoding="utf-8")

    assert classify_artifact(module, project_root=tmp_path) is ArtifactKind.GENERATED_MODEL_MODULE
    assert classify_source_status(module, project_root=tmp_path).source_path == spec


def test_classifies_gui_python_by_path_without_importing(tmp_path: Path) -> None:
    gui_module = tmp_path / "gui" / "pyxcybsim_workbench" / "main_window.py"
    gui_module.parent.mkdir(parents=True)
    gui_module.write_text("raise RuntimeError('must not import')\n", encoding="utf-8")

    assert classify_artifact(gui_module, project_root=tmp_path) is ArtifactKind.GUI_SOURCE_MODULE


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


def test_source_opening_plan_matrix_for_authoritative_sources(tmp_path: Path) -> None:
    paths = (
        tmp_path / "demo.modelspec",
        tmp_path / "demo.experimentspec",
        tmp_path / "demo.simulationbuilder.json",
    )
    for path in paths:
        path.write_text("source text\n", encoding="utf-8")

    plans = [plan_source_opening(path) for path in paths]

    assert all(plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW for plan in plans)
    assert all(plan.editor_plan.editable for plan in plans)
    assert all(not plan.read_only_recommended for plan in plans)
    assert all(plan.external_open_available for plan in plans)
    assert all(plan.authoritative_source_path is None for plan in plans)


def test_workspace_routing_sends_authoritative_specs_to_primary_workspaces(
    tmp_path: Path,
) -> None:
    model_spec = tmp_path / "demo.modelspec"
    experiment_spec = tmp_path / "demo.experimentspec"
    builder = tmp_path / "demo.simulationbuilder.json"
    for path in (model_spec, experiment_spec, builder):
        path.write_text("source text\n", encoding="utf-8")

    assert plan_workspace_opening(model_spec).target is WorkspaceTarget.MODEL
    assert plan_workspace_opening(experiment_spec).target is WorkspaceTarget.EXPERIMENT
    assert plan_workspace_opening(builder).target is WorkspaceTarget.BUILDER


def test_workspace_routing_uses_generated_python_provenance(tmp_path: Path) -> None:
    experiments = tmp_path / "experiments" / "tutorial"
    models = tmp_path / "pyxcybsim" / "models" / "models_py"
    specs = tmp_path / "pyxcybsim" / "models" / "models_py"
    experiments.mkdir(parents=True)
    models.mkdir(parents=True)
    specs.mkdir(parents=True, exist_ok=True)
    experiment_spec = experiments / "case.experimentspec"
    experiment_runner = experiments / "case.py"
    model_spec = specs / "two_comp.modelspec"
    model_module = models / "two_comp.py"
    experiment_spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    experiment_runner.write_text("# generated runner\n", encoding="utf-8")
    model_spec.write_text("MODEL two_comp\n", encoding="utf-8")
    model_module.write_text("# generated model\n", encoding="utf-8")

    runner_plan = plan_workspace_opening(experiment_runner, project_root=tmp_path)
    module_plan = plan_workspace_opening(model_module, project_root=tmp_path)

    assert runner_plan.target is WorkspaceTarget.EXPERIMENT
    assert runner_plan.source_opening.authoritative_source_path == experiment_spec
    assert module_plan.target is WorkspaceTarget.MODEL
    assert module_plan.source_opening.authoritative_source_path == model_spec


def test_workspace_routing_sends_generated_experiment_notebook_to_experiment(
    tmp_path: Path,
) -> None:
    experiment_spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    notebook = tmp_path / "case.ipynb"
    experiment_spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")
    notebook.write_text("{}", encoding="utf-8")

    plan = plan_workspace_opening(notebook, project_root=tmp_path)

    assert plan.target is WorkspaceTarget.EXPERIMENT
    assert plan.source_opening.authoritative_source_path == runner


def test_workspace_routing_sends_user_notebooks_to_experiment(
    tmp_path: Path,
) -> None:
    notebook = tmp_path / "SimulationManager_LinModel.ipynb"
    notebook.write_text("{}", encoding="utf-8")

    plan = plan_workspace_opening(notebook, project_root=tmp_path)

    assert plan.target is WorkspaceTarget.EXPERIMENT
    assert plan.source_opening.editor_plan.notebook_editable


def test_info_panel_selection_does_not_claim_document_opened(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")

    plan = plan_info_for_selection(
        label=spec.name,
        node_kind=NODE_KIND_ARTIFACT,
        relative_path=Path("case.experimentspec"),
        artifact_path=spec,
        project_root=tmp_path,
    )

    assert plan.target_text == "planned: experiment"
    assert plan.opened_text == "not opened"
    assert "Selected only" in plan.message


def test_workspace_routing_sends_model_python_modules_to_model(
    tmp_path: Path,
) -> None:
    module = tmp_path / "pyxcybsim" / "models" / "models_py" / "custom_model.py"
    module.parent.mkdir(parents=True)
    module.write_text("# user model module\n", encoding="utf-8")

    plan = plan_workspace_opening(module, project_root=tmp_path)

    assert plan.target is WorkspaceTarget.MODEL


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
                    "module": "models.models_py.two_comp_depot",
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

    assert classify_artifact(script) is ArtifactKind.GENERATED_SIMULATION_BUILDER_SCRIPT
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


def test_source_opening_plan_protects_generated_artifacts(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    notebook = tmp_path / "case.ipynb"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")
    notebook.write_text("{}", encoding="utf-8")

    runner_plan = plan_source_opening(runner)
    notebook_plan = plan_source_opening(notebook)

    assert runner_plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW
    assert runner_plan.read_only_recommended
    assert runner_plan.authoritative_source_path == spec
    assert "Generated artifact" in runner_plan.message
    assert notebook_plan.default_target is SourceOpenTarget.EXTERNAL_RECOMMENDED
    assert notebook_plan.read_only_recommended
    assert notebook_plan.authoritative_source_path == runner


def test_source_editor_plan_marks_generated_model_origin(tmp_path: Path) -> None:
    models = tmp_path / "pyxcybsim" / "models" / "models_py"
    specs = tmp_path / "pyxcybsim" / "models" / "models_py"
    models.mkdir(parents=True)
    specs.mkdir(parents=True, exist_ok=True)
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


def test_model_python_with_matching_spec_is_not_generated_without_provenance(
    tmp_path: Path,
) -> None:
    models = tmp_path / "pyxcybsim" / "models" / "models_py"
    specs = tmp_path / "pyxcybsim" / "models" / "models_py"
    models.mkdir(parents=True)
    specs.mkdir(parents=True, exist_ok=True)
    module = models / "custom_model.py"
    spec = specs / "custom_model.modelspec"
    module.write_text("# user-owned model module\n", encoding="utf-8")
    spec.write_text("MODEL custom_model\n", encoding="utf-8")

    default_plan = plan_source_editor(module, project_root=tmp_path)
    advanced_plan = plan_source_editor(
        module,
        project_root=tmp_path,
        allow_unknown_python_edit=True,
    )

    assert classify_artifact(module, project_root=tmp_path) is ArtifactKind.PYTHON
    assert classify_source_status(module, project_root=tmp_path).status is SourceStatus.UNKNOWN
    assert not default_plan.editable
    assert advanced_plan.editable
    assert advanced_plan.save_allowed


def test_source_editor_plan_allows_detached_artifact(tmp_path: Path) -> None:
    detached = tmp_path / "case__detached.py"
    detached.write_text("# detached\n", encoding="utf-8")

    plan = plan_source_editor(detached)

    assert plan.source_status.status is SourceStatus.DETACHED
    assert plan.editable
    assert plan.llm_assistance_available


def test_source_opening_plan_recommends_external_for_notebooks(tmp_path: Path) -> None:
    detached_script = tmp_path / "case__detached.py"
    detached_notebook = tmp_path / "case__detached.ipynb"
    user_notebook = tmp_path / "analysis.ipynb"
    detached_script.write_text("# detached\n", encoding="utf-8")
    detached_notebook.write_text("{}", encoding="utf-8")
    user_notebook.write_text("{}", encoding="utf-8")

    script_plan = plan_source_opening(detached_script)
    detached_notebook_plan = plan_source_opening(detached_notebook)
    notebook_plan = plan_source_opening(user_notebook)

    assert script_plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW
    assert script_plan.external_edit_recommended
    assert not script_plan.read_only_recommended
    assert detached_notebook_plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW
    assert detached_notebook_plan.external_edit_recommended
    assert not detached_notebook_plan.read_only_recommended
    assert detached_notebook_plan.editor_plan.editable
    assert detached_notebook_plan.editor_plan.notebook_editable
    assert "Notebook preview" in detached_notebook_plan.editor_plan.text
    assert '"cells"' not in detached_notebook_plan.editor_plan.text
    assert notebook_plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW
    assert not notebook_plan.read_only_recommended
    assert notebook_plan.editor_plan.editable
    assert notebook_plan.editor_plan.notebook_editable


def test_source_editor_plan_summarizes_notebook_without_raw_json(tmp_path: Path) -> None:
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {
                    "kernelspec": {"display_name": "Python 3"},
                    "language_info": {"name": "python"},
                },
                "cells": [
                    {"cell_type": "markdown", "source": ["# Analysis\n"]},
                    {"cell_type": "code", "source": ["print('hello')\n"]},
                ],
            }
        ),
        encoding="utf-8",
    )

    plan = plan_source_editor(notebook)

    assert plan.editable
    assert plan.notebook_editable
    assert plan.read_only_reason == ""
    assert "Notebook preview (read-only)" in plan.text
    assert "Cells: 2" in plan.text
    assert "\"cells\"" not in plan.text


def test_source_opening_plan_marks_outputs_and_external_artifacts_inspect_only(
    tmp_path: Path,
) -> None:
    output = tmp_path / "outputs" / "dataset_long.csv"
    fmu = tmp_path / "model.fmu"
    package = tmp_path / "package.mo"
    output.parent.mkdir()
    output.write_text("time,value\n", encoding="utf-8")
    fmu.write_text("", encoding="utf-8")
    package.write_text("", encoding="utf-8")

    output_plan = plan_source_opening(output)
    fmu_plan = plan_source_opening(fmu)
    package_plan = plan_source_opening(package)

    assert output_plan.default_target is SourceOpenTarget.INSPECT_ONLY
    assert output_plan.read_only_recommended
    assert output_plan.editor_plan.read_only_reason == "output artifact"
    assert fmu_plan.default_target is SourceOpenTarget.INSPECT_ONLY
    assert fmu_plan.read_only_recommended
    assert package_plan.default_target is SourceOpenTarget.INSPECT_ONLY
    assert package_plan.read_only_recommended


def test_source_opening_plan_previews_unknown_python_without_editing(tmp_path: Path) -> None:
    script = tmp_path / "scratch.py"
    script.write_text("print('hello')\n", encoding="utf-8")

    plan = plan_source_opening(script)
    advanced_plan = plan_source_opening(script, allow_unknown_python_edit=True)

    assert plan.default_target is SourceOpenTarget.EMBEDDED_PREVIEW
    assert plan.artifact_kind is ArtifactKind.PYTHON
    assert plan.editor_plan.source_status.status is SourceStatus.UNKNOWN
    assert not plan.editor_plan.editable
    assert plan.read_only_recommended
    assert advanced_plan.editor_plan.editable
    assert not advanced_plan.read_only_recommended


def test_inspector_read_only_plan_overrides_editable_policy(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.widgets.source_editor import (
        force_inspector_read_only_plan,
        plan_source_editor,
    )

    script = tmp_path / "scratch.py"
    notebook = tmp_path / "analysis.ipynb"
    script.write_text("print('hello')\n", encoding="utf-8")
    notebook.write_text('{"nbformat": 4, "metadata": {}, "cells": []}', encoding="utf-8")

    editable_python = plan_source_editor(script, allow_unknown_python_edit=True)
    editable_notebook = plan_source_editor(notebook)
    inspector_python = force_inspector_read_only_plan(editable_python)
    inspector_notebook = force_inspector_read_only_plan(editable_notebook)

    assert editable_python.editable
    assert editable_notebook.notebook_editable
    assert not inspector_python.editable
    assert not inspector_python.save_allowed
    assert "Inspector is read-only" in inspector_python.read_only_reason
    assert not inspector_notebook.editable
    assert not inspector_notebook.notebook_editable
    assert not inspector_notebook.save_allowed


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

    rows = build_project_tree_rows(project_root=tmp_path, show_all=True)
    labels = {row.source_status.status: row.status_label for row in rows}

    assert labels[SourceStatus.SOURCE] == "source"
    assert labels[SourceStatus.OUTPUT] == "output"
    assert labels[SourceStatus.EXTERNAL_ARTIFACT] == "external"
    assert labels[SourceStatus.UNKNOWN] == "unknown"
    assert any(row.status_label in {"generated", "stale-generated"} for row in rows)


def test_project_tree_plan_groups_artifacts_by_folder(tmp_path: Path) -> None:
    experiments = tmp_path / "experiments" / "tutorial" / "demo"
    models = tmp_path / "pyxcybsim" / "models" / "models_py"
    outputs = tmp_path / "experiments" / "tutorial" / "demo" / "outputs"
    experiments.mkdir(parents=True)
    models.mkdir(parents=True)
    outputs.mkdir(parents=True)
    (experiments / "case.experimentspec").write_text("EXPERIMENT case\n", encoding="utf-8")
    (experiments / "case.py").write_text("# generated\n", encoding="utf-8")
    (models / "two_comp.modelspec").write_text("MODEL: two_comp\n", encoding="utf-8")
    (outputs / "dataset_long.csv").write_text("time,value\n", encoding="utf-8")

    root = build_project_tree_plan(project_root=tmp_path)

    assert root.node_kind == NODE_KIND_PROJECT
    assert root.label == tmp_path.name
    top_level = {child.label: child for child in root.children}
    assert set(top_level) == {"experiments", "pyxcybsim"}
    assert all(child.node_kind == NODE_KIND_FOLDER for child in root.children)

    tutorial = top_level["experiments"].children[0]
    assert tutorial.relative_path == Path("experiments") / "tutorial"
    demo = tutorial.children[0]
    assert demo.relative_path == Path("experiments") / "tutorial" / "demo"
    demo_artifacts = [child for child in demo.children if child.is_artifact]
    output_folder = [child for child in demo.children if child.label == "outputs"][0]

    assert [artifact.label for artifact in demo_artifacts] == [
        "case.experimentspec",
        "case.py",
    ]
    assert [child.label for child in output_folder.children] == ["dataset_long.csv"]
    assert all(artifact.row is not None for artifact in demo_artifacts)
    assert all(folder.row is None for folder in root.children)


def test_project_tree_plan_keeps_artifact_roles_on_leaves_only(tmp_path: Path) -> None:
    source_dir = tmp_path / "experiments" / "tutorial"
    source_dir.mkdir(parents=True)
    spec = source_dir / "case.experimentspec"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")

    root = build_project_tree_plan(project_root=tmp_path)
    folder = root.children[0]
    tutorial = folder.children[0]
    artifact = tutorial.children[0]

    assert folder.node_kind == NODE_KIND_FOLDER
    assert folder.row is None
    assert tutorial.node_kind == NODE_KIND_FOLDER
    assert tutorial.row is None
    assert artifact.node_kind == NODE_KIND_ARTIFACT
    assert artifact.row is not None
    assert artifact.row.path == spec.resolve()
    assert artifact.row.relative_path == Path("experiments") / "tutorial" / "case.experimentspec"


def test_artifact_path_from_item_ignores_non_artifact_rows(tmp_path: Path) -> None:
    root_item = _FakeTreeItem({NODE_KIND_ROLE: NODE_KIND_PROJECT})
    folder_item = _FakeTreeItem(
        {
            NODE_KIND_ROLE: NODE_KIND_FOLDER,
            NODE_RELATIVE_PATH_ROLE: "experiments",
            ARTIFACT_PATH_ROLE: str(tmp_path / "case.experimentspec"),
        }
    )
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
    assert artifact_path_from_item(folder_item) is None
    assert artifact_path_from_item(untyped_item) is None
    assert artifact_path_from_item(artifact_item) == artifact_path
    assert node_kind_from_item(folder_item) == NODE_KIND_FOLDER
    assert node_relative_path_from_item(folder_item) == Path("experiments")
