from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.plugin_registry import (
    build_builtin_tool_registry,
    plan_tools_for_artifact,
    register_workbench_tool,
    summarize_tool_plan,
    summarize_tool_registry,
)
from gui.pyxcybsim_workbench.viewmodels.plugin_registry import (
    WorkbenchToolCapability,
    WorkbenchToolCategory,
    WorkbenchToolDescriptor,
    WorkbenchToolRegistry,
)

pytestmark = pytest.mark.sandbox


def test_builtin_tool_registry_is_deterministic_and_descriptor_only() -> None:
    registry = build_builtin_tool_registry()
    summary = dict(summarize_tool_registry(registry))

    assert registry.tool_count >= 12
    assert len(registry.tool_ids) == len(set(registry.tool_ids))
    assert not registry.diagnostics
    assert "source.preview" in registry.tool_ids
    assert "model.generate_from_spec" in registry.tool_ids
    assert "llm.prompt_assist" in registry.tool_ids
    assert "external.runtime_preflight" in registry.tool_ids
    assert summary["diagnostic_count"] == "0"

    preflight = next(tool for tool in registry.tools if tool.tool_id == "external.runtime_preflight")
    assert preflight.command[:7] == (
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "om_env",
        "python",
        "tools/agent/preflight_runtime.py",
    )


def test_duplicate_tool_ids_are_reported_without_overwriting() -> None:
    descriptor = WorkbenchToolDescriptor(
        tool_id="duplicate.demo",
        label="Duplicate Demo",
        category=WorkbenchToolCategory.SOURCE,
        capability_kind=WorkbenchToolCapability.PREVIEW_SOURCE,
    )

    registry = register_workbench_tool(WorkbenchToolRegistry(), descriptor)
    registry = register_workbench_tool(registry, descriptor)

    assert registry.tool_count == 1
    assert registry.diagnostics
    assert registry.diagnostics[0].code == "duplicate_tool_id"


def test_modelspec_plan_exposes_source_and_model_tools(tmp_path: Path) -> None:
    model_spec = tmp_path / "demo.modelspec"
    model_spec.write_text("MODEL demo\n", encoding="utf-8")

    plan = plan_tools_for_artifact(model_spec, project_root=tmp_path)

    assert plan.artifact_kind == "model_spec"
    assert plan.source_status == "source"
    assert "source.preview" in plan.compatible_tool_ids
    assert "source.edit" in plan.compatible_tool_ids
    assert "declarative.dsl_assist" in plan.compatible_tool_ids
    assert "model.generate_from_spec" in plan.compatible_tool_ids
    assert "llm.prompt_assist" in plan.compatible_tool_ids
    assert "experiment.generate_runner" not in plan.compatible_tool_ids


def test_generated_runner_plan_preserves_derived_artifact_boundary(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")

    plan = plan_tools_for_artifact(runner, project_root=tmp_path)

    assert plan.artifact_kind == "generated_experiment_runner"
    assert plan.source_status in {"generated", "stale_generated"}
    assert "source.preview" in plan.compatible_tool_ids
    assert "source.edit" not in plan.compatible_tool_ids
    assert "experiment.plan_notebook" in plan.compatible_tool_ids
    assert "llm.prompt_assist" in plan.compatible_tool_ids


def test_output_plan_exposes_result_summary_and_plot_recipe(tmp_path: Path) -> None:
    dataset = tmp_path / "outputs" / "dataset_long.csv"
    dataset.parent.mkdir()
    dataset.write_text("time,value\n0,1\n", encoding="utf-8")

    plan = plan_tools_for_artifact(dataset, project_root=tmp_path)
    summary = dict(summarize_tool_plan(plan))

    assert plan.artifact_kind == "dataset_output"
    assert plan.source_status == "output"
    assert "results.summarize" in plan.compatible_tool_ids
    assert "plots.recipe" in plan.compatible_tool_ids
    assert "llm.prompt_assist" in plan.compatible_tool_ids
    assert summary["compatible_tool_count"] == str(plan.compatible_tool_count)


def test_external_artifact_plan_exposes_commands_without_execution(tmp_path: Path) -> None:
    fmu = tmp_path / "model.fmu"
    modelica = tmp_path / "package.mo"
    fmu.write_text("", encoding="utf-8")
    modelica.write_text("", encoding="utf-8")

    fmu_plan = plan_tools_for_artifact(fmu, project_root=tmp_path)
    modelica_plan = plan_tools_for_artifact(modelica, project_root=tmp_path)

    fmu_preflight = next(
        item for item in fmu_plan.compatible_tools if item.tool_id == "external.runtime_preflight"
    )
    omedit = next(
        item for item in modelica_plan.compatible_tools if item.tool_id == "external.omedit_open"
    )

    assert fmu_plan.artifact_kind == "external_fmu"
    assert fmu_preflight.command[-1] == "fmu"
    assert "modelica" not in fmu_preflight.command
    assert modelica_plan.artifact_kind == "external_modelica"
    assert omedit.command[0] == "OMEdit"
    assert str(modelica) in omedit.command
