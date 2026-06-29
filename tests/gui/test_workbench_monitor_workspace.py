import pytest

from gui.pyxcybsim_workbench.viewmodels.results import (
    ExperimentResultArtifactIndex,
    ExperimentResultSummary,
    ResultArtifactSummary,
    ResultTableSummary,
)
from gui.pyxcybsim_workbench.widgets.monitor_workspace import plan_monitor_workspace

pytestmark = pytest.mark.sandbox


def test_monitor_workspace_plan_surfaces_plot_recipe_previews() -> None:
    table = ResultTableSummary(
        key="data",
        row_count=8,
        column_names=("ID", "TIME", "VAR", "VALUE", "arm"),
        shape=(8, 5),
        numeric_column_names=("TIME", "VALUE"),
    )
    artifact = ResultArtifactSummary(
        category="dataset",
        name="observations",
        kind="long",
        tables=(table,),
    )
    summary = ExperimentResultSummary(
        experiment_name="WorkbenchInternalExecution",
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

    plan = plan_monitor_workspace(summary)

    assert plan.status_text == "Execution result loaded"
    assert plan.artifact_count == 1
    assert plan.dataset_count == 1
    assert plan.plot_recipe_count == 1
    assert plan.plot_recipes[0].table_key == "observations:data"
    assert plan.plot_recipes[0].x_column == "TIME"
    assert plan.plot_recipes[0].y_columns == ("VALUE",)
