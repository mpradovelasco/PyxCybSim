from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.scenarios.experiment_specs import run_experiment_spec
from gui.pyxcybsim_workbench.services.result_artifact_service import (
    extract_experiment_result_tables,
    index_experiment_result_artifacts,
    summarize_experiment_run_result,
    write_experiment_result_artifacts,
)
from gui.pyxcybsim_workbench.widgets.monitor_workspace import plan_monitor_workspace

pytestmark = pytest.mark.sandbox


INTERNAL_DATASET_SPEC = """\
EXPERIMENT: WorkbenchInternalExecution
VERSION: 1.0

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 4 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4]
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg label="Central amount"
"""


def test_result_artifact_service_indexes_existing_core_artifacts() -> None:
    result = run_experiment_spec(INTERNAL_DATASET_SPEC)

    index = index_experiment_result_artifacts(result)

    assert len(index.dataset_artifacts) == 1
    artifact = index.dataset_artifacts[0]
    assert artifact.category == "dataset"
    assert artifact.name == "observations"
    assert artifact.kind == "long"
    assert len(artifact.tables) == 1
    table = artifact.tables[0]
    assert table.key == "data"
    assert table.row_count == 8
    assert {"TIME", "VAR", "VALUE"} <= set(table.column_names)
    assert {"TIME", "VALUE"} <= set(table.numeric_column_names)
    assert index.metric_artifacts == ()
    assert index.summary_artifacts == ()


def test_result_summary_and_monitor_plan_are_qt_independent() -> None:
    result = run_experiment_spec(INTERNAL_DATASET_SPEC)

    summary = summarize_experiment_run_result(result, source_path="source.experimentspec")
    plan = plan_monitor_workspace(summary)

    assert summary.experiment_name == "WorkbenchInternalExecution"
    assert summary.source_path is not None
    assert summary.execution_backend == "run_study"
    assert summary.dataset_names == ("observations",)
    assert summary.metric_names == ()
    assert summary.summary_names == ()
    assert summary.artifact_index.all_artifacts
    assert plan.status_text == "Execution result loaded"
    assert plan.experiment_name == "WorkbenchInternalExecution"
    assert plan.artifact_count == 1
    assert plan.dataset_count == 1
    assert plan.metric_count == 0
    assert plan.summary_count == 0
    assert plan.plot_recipe_count == 1
    assert plan.plot_recipes[0].x_column == "TIME"
    assert plan.plot_recipes[0].y_columns == ("VALUE",)
    assert plan.dataset_artifacts[0].name == "observations"


def test_result_artifact_export_writes_materialized_tables(tmp_path) -> None:
    result = run_experiment_spec(INTERNAL_DATASET_SPEC)

    export = write_experiment_result_artifacts(result, output_dir=tmp_path / "exports")

    assert export.ok
    assert export.output_dir.exists()
    assert any(path.name == "manifest.json" for path in export.written_paths)
    assert any(path.suffix == ".csv" for path in export.written_paths)
    assert "Exported" in export.message


def test_result_artifact_tables_are_extractable_for_monitor_viewers(tmp_path) -> None:
    result = run_experiment_spec(INTERNAL_DATASET_SPEC)

    tables = extract_experiment_result_tables(result, max_rows=3)
    export = write_experiment_result_artifacts(
        result,
        output_dir=tmp_path / "json_exports",
        table_format="json",
    )

    assert tables
    assert tables[0].category == "dataset"
    assert tables[0].artifact_name == "observations"
    assert tables[0].table_key == "data"
    assert "TIME" in tables[0].columns
    assert len(tables[0].rows) == 3
    assert tables[0].truncated
    assert export.ok
    assert any(path.suffix == ".json" for path in export.written_paths)


def test_result_artifact_export_supports_category_formats(tmp_path) -> None:
    dataset = SimpleNamespace(
        tables={"data": {"TIME": [0, 1], "VALUE": [2.0, 3.0]}},
        provenance={},
    )
    metric = SimpleNamespace(
        table={"VALUE": [1.25, 2.5]},
        metadata={},
    )
    result = SimpleNamespace(
        spec=SimpleNamespace(name="WorkbenchSyntheticExport"),
        dataset_artifacts={"observations": dataset},
        metric_artifacts={"exposure": metric},
        summary_artifacts={},
        datasets={},
        metrics={},
        provenance={"execution_backend": "test"},
        outcomes=(),
        materialized_cases=(),
    )

    export = write_experiment_result_artifacts(
        result,
        output_dir=tmp_path / "formatted_exports",
        dataset_format="xlsx",
        metric_format="mat",
        summary_format="csv",
    )

    assert export.ok
    assert any(path.suffix == ".xlsx" for path in export.written_paths)
    assert any(path.suffix == ".mat" for path in export.written_paths)
    assert any(path.name == "manifest.json" for path in export.written_paths)


def test_result_artifact_export_treats_mapping_artifacts_as_tables(tmp_path) -> None:
    result = SimpleNamespace(
        spec=SimpleNamespace(name="WorkbenchMappingExport"),
        dataset_artifacts={"observations": {"TIME": [0, 1], "VALUE": [2.0, 3.0]}},
        metric_artifacts={},
        summary_artifacts={},
        datasets={},
        metrics={},
        provenance={"execution_backend": "test"},
        outcomes=(),
        materialized_cases=(),
    )

    export = write_experiment_result_artifacts(
        result,
        output_dir=tmp_path / "mapping_exports",
        dataset_format="xlsx",
    )

    assert export.ok
    assert any(path.suffix == ".xlsx" for path in export.written_paths)
    assert not any(path.suffix == ".txt" for path in export.written_paths)
