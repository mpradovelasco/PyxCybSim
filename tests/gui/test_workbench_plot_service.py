from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.plot_service import (
    build_monitor_plot_plan,
    classify_plot_figure_status,
    plan_plot_recipe_for_artifact,
    summarize_plot_recipe,
    write_plot_figure,
)
from gui.pyxcybsim_workbench.viewmodels.plots import (
    PlotFigureStatus,
    PlotKind,
    PlotRenderFailureKind,
    PlotRenderStatus,
)
from gui.pyxcybsim_workbench.viewmodels.results import (
    ExperimentResultArtifactIndex,
    ExperimentResultSummary,
    ResultArtifactSummary,
    ResultTableSummary,
)

pytestmark = pytest.mark.sandbox


def test_plot_recipe_plan_infers_long_dataset_columns(tmp_path: Path) -> None:
    table = tmp_path / "observations.csv"
    table.write_text(
        "ID,TIME,VAR,VALUE,arm\n"
        "S1,0,Cp,0.0,IV\n"
        "S1,1,Cp,1.0,IV\n"
        "S1,0,Ac,10.0,IV\n",
        encoding="utf-8",
    )

    result = plan_plot_recipe_for_artifact(table)

    assert result.status is PlotRenderStatus.PLANNED
    assert result.plan is not None
    assert result.plan.output_status is PlotFigureStatus.MISSING
    recipe = result.plan.recipe
    assert recipe is not None
    assert recipe.source_path == table
    assert recipe.output_path == tmp_path / "observations.png"
    assert recipe.plot_kind is PlotKind.PROFILE
    assert recipe.x_column == "TIME"
    assert recipe.y_columns == ("VALUE",)
    assert recipe.group_by == ("VAR", "ID", "arm")
    assert dict(summarize_plot_recipe(recipe))["plot_kind"] == "profile"


def test_plot_recipe_plan_protects_existing_output(tmp_path: Path) -> None:
    table = tmp_path / "observations.csv"
    figure = tmp_path / "observations.png"
    table.write_text("TIME,VALUE\n0,0\n1,1\n", encoding="utf-8")
    figure.write_text("existing\n", encoding="utf-8")

    result = plan_plot_recipe_for_artifact(table)

    assert result.status is PlotRenderStatus.PLANNED
    assert result.plan is not None
    assert result.plan.output_status is PlotFigureStatus.OVERWRITE_REQUIRED
    assert result.plan.overwrite_required
    assert classify_plot_figure_status(table, figure) in {
        PlotFigureStatus.CURRENT,
        PlotFigureStatus.STALE,
    }


def test_write_plot_figure_is_explicit_and_backend_optional(tmp_path: Path) -> None:
    table = tmp_path / "observations.csv"
    table.write_text("TIME,VALUE\n0,0\n1,1\n", encoding="utf-8")
    planned = plan_plot_recipe_for_artifact(table)
    assert planned.plan is not None
    assert planned.plan.recipe is not None

    written = write_plot_figure(planned.plan.recipe)

    assert written.status in {PlotRenderStatus.WRITTEN, PlotRenderStatus.SKIPPED}
    if written.status is PlotRenderStatus.WRITTEN:
        assert planned.plan.recipe.output_path is not None
        assert planned.plan.recipe.output_path.exists()
    else:
        assert written.failure_kind is PlotRenderFailureKind.BACKEND_UNAVAILABLE


def test_plot_recipe_plan_reports_missing_or_unplottable_sources(tmp_path: Path) -> None:
    missing = plan_plot_recipe_for_artifact(tmp_path / "missing.csv")
    assert missing.status is PlotRenderStatus.FAILED
    assert missing.failure_kind is PlotRenderFailureKind.MISSING_SOURCE

    text = tmp_path / "notes.txt"
    text.write_text("not,a,result\n", encoding="utf-8")
    unsupported = plan_plot_recipe_for_artifact(text)
    assert unsupported.status is PlotRenderStatus.FAILED
    assert unsupported.failure_kind is PlotRenderFailureKind.UNSUPPORTED_SOURCE

    categorical = tmp_path / "categorical.csv"
    categorical.write_text("ID,VAR\nS1,Cp\n", encoding="utf-8")
    no_numeric = plan_plot_recipe_for_artifact(categorical)
    assert no_numeric.status is PlotRenderStatus.FAILED
    assert no_numeric.failure_kind is PlotRenderFailureKind.NO_NUMERIC_VALUES


def test_monitor_plot_plan_uses_result_artifact_summaries() -> None:
    summary = _summary_with_dataset_table()

    plan = build_monitor_plot_plan(summary)

    assert plan.recipe_count == 1
    recipe = plan.recipes[0]
    assert recipe.source_path is None
    assert recipe.table_key == "observations:data"
    assert recipe.plot_kind is PlotKind.PROFILE
    assert recipe.x_column == "TIME"
    assert recipe.y_columns == ("VALUE",)


def _summary_with_dataset_table() -> ExperimentResultSummary:
    table = ResultTableSummary(
        key="data",
        row_count=4,
        column_names=("ID", "TIME", "VAR", "VALUE"),
        shape=(4, 4),
        numeric_column_names=("TIME", "VALUE"),
    )
    artifact = ResultArtifactSummary(
        category="dataset",
        name="observations",
        kind="long",
        tables=(table,),
    )
    return ExperimentResultSummary(
        experiment_name="demo",
        source_path=None,
        execution_backend="run_study",
        outcome_count=1,
        materialized_case_count=1,
        dataset_names=("observations",),
        metric_names=(),
        summary_names=(),
        provenance_keys=(),
        artifact_index=ExperimentResultArtifactIndex(dataset_artifacts=(artifact,)),
    )
