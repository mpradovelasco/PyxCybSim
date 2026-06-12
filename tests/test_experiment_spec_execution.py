from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    ExperimentRunResult,
    ExperimentSpecDatasetError,
    ExperimentSpecExecutionError,
    ExperimentSpecValidationError,
    ExperimentSummaryArtifact,
    LoweredExperiment,
    parse_experiment_spec,
    prepare_experiment,
    run_experiment_spec,
    run_experiment_spec_file,
)
from core.scenarios.runners import FailedCase, ResultCase

pytestmark = pytest.mark.sandbox


FIXED_DOSE_SPEC = """\
EXPERIMENT: TwoCompFixedDoseExecution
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
"""


SCALED_DOSE_SPEC = FIXED_DOSE_SPEC.replace(
    "  arms:\n",
    "  grid dose:\n    D = [30, 100] mg\n\n  arms:\n",
).replace(
    "      regimen = iv\n",
    "      regimen = iv\n      scale tag iv by D\n",
)

MULTI_ROOT_SPEC = FIXED_DOSE_SPEC.replace(
    """\
STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv
""",
    """\
STUDY:
cohort healthy:
  overrides:
    CL = 1.2 L/h

  arms:
    arm IV:
      regimen = iv

cohort impaired:
  overrides:
    CL = 0.6 L/h

  arms:
    arm IV:
      regimen = iv
""",
)

DATASET_SPEC = (
    FIXED_DOSE_SPEC
    + """\

DATASETS:
dataset observations:
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 0.5, 2, 4]
  interp = linear
  tol = 1e-9
  variables:
    Cp_obs = output:Cp unit=mg/L label="Central concentration"
    Ac_state = state:Ac unit=mg label="Central amount"

dataset amounts:
  id_from_meta = arm
  meta_cols = [cohort, arm]
  sample_times = [0, 0.5, 4]
  interp = zoh
  variables:
    A_systemic = state_sum:Ac,Ap unit=mg label="Systemic amount"
"""
)

MULTI_ROOT_DATASET_SPEC = (
    MULTI_ROOT_SPEC
    + """\

DATASETS:
dataset observations:
  id_from_meta = arm
  meta_cols = [cohort, arm]
  sample_times = [0, 2, 4]
  variables:
    Ac_state = state:Ac unit=mg
"""
)

LEGACY_DATASET_SPEC = (
    FIXED_DOSE_SPEC
    + """\

OUTPUTS:
variables:
  Cp:
    source = observable
    unit = mg/L
  Ac:
    source = state
    unit = mg

DATASETS:
long:
  variables = [Cp, Ac]
  include_failed = false
"""
)


def _spec():
    return parse_experiment_spec(FIXED_DOSE_SPEC, source_name="fixed.experimentspec")


def test_prepare_accepts_ir_and_text_without_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("prepare_experiment executed the study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    from_ir = prepare_experiment(_spec())
    from_text = prepare_experiment(FIXED_DOSE_SPEC, source_name="text.experimentspec")

    assert isinstance(from_ir, LoweredExperiment)
    assert isinstance(from_text, LoweredExperiment)
    assert from_text.spec.source_name == "text.experimentspec"


def test_prepare_rejects_invalid_spec_before_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("invalid experiment reached execution")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(ExperimentSpecValidationError):
        prepare_experiment(replace(_spec(), version="9.9"))


def test_real_fixed_dose_experiment_executes_through_existing_backend() -> None:
    result = run_experiment_spec(_spec())

    assert isinstance(result, ExperimentRunResult)
    assert result.outcomes
    assert all(isinstance(outcome, ResultCase) for outcome in result.outcomes)
    assert not any(isinstance(outcome, FailedCase) for outcome in result.outcomes)
    outcome = result.outcomes[0]
    assert len(outcome.result.t) == 5
    assert np.isfinite(outcome.result.A.magnitude).all()
    assert outcome.case.meta["dose_events"][0].cmt == 1
    assert outcome.case.meta["dose_events"][0].amt == pytest.approx(10.0)
    assert outcome.case.meta["dose_input_options"].bolus_mode == "state_jump"
    assert outcome.case.meta["experimentspec_provenance"]["experiment_name"] == result.spec.name
    assert result.datasets == {}


def test_declared_datasets_are_constructed_from_existing_outcomes() -> None:
    result = run_experiment_spec(DATASET_SPEC)

    assert tuple(result.datasets) == ("observations", "amounts")
    observations = result.datasets["observations"]
    amounts = result.datasets["amounts"]
    assert tuple(observations["VAR"].unique()) == ("Cp_obs", "Ac_state")
    assert tuple(amounts["VAR"].unique()) == ("A_systemic",)
    assert set(observations["cohort"]) == {"nominal"}
    assert set(observations["arm"]) == {"IV"}
    assert set(observations["regimen"]) == {"iv"}
    assert np.isfinite(observations["VALUE"]).all()
    assert np.isfinite(amounts["VALUE"]).all()
    assert set(observations["UNIT"]) == {"milligram / liter", "milligram"}
    assert set(amounts["UNIT"]) == {"milligram"}
    assert tuple(observations["TIME"].unique()) == (0.0, 0.5, 2.0, 4.0)
    assert tuple(amounts["TIME"].unique()) == (0.0, 0.5, 4.0)
    systemic = amounts.loc[amounts["VAR"] == "A_systemic"].set_index("TIME")["VALUE"]
    assert systemic.loc[0.5] == pytest.approx(systemic.loc[0.0])


def test_legacy_dataset_grammar_constructs_declared_outputs() -> None:
    result = run_experiment_spec(LEGACY_DATASET_SPEC)

    assert tuple(result.datasets) == ("long",)
    assert tuple(result.datasets["long"]["VAR"].unique()) == ("Cp", "Ac")


def test_observable_extractor_requires_explicit_model_observable() -> None:
    text = DATASET_SPEC.replace("output:Cp", "output:Cp_inferred")

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        run_experiment_spec(text)

    assert any("unknown observable" in issue.message for issue in exc_info.value.diagnostics)


def test_multi_root_dataset_preserves_user_cohorts_and_hides_synthetic_root() -> None:
    result = run_experiment_spec(MULTI_ROOT_DATASET_SPEC)
    dataframe = result.datasets["observations"]

    assert set(dataframe["cohort"]) == {"healthy", "impaired"}
    assert "__experiment_root__" not in dataframe.columns
    assert (
        not dataframe.astype(str)
        .apply(lambda column: column.str.contains("__experiment_root__", regex=False).any())
        .any()
    )


def test_missing_metadata_column_raises_dataset_error() -> None:
    text = DATASET_SPEC.replace(
        "meta_cols = [cohort, arm, regimen]",
        "meta_cols = [cohort, missing_key]",
    )

    with pytest.raises(ExperimentSpecDatasetError, match="missing_key"):
        run_experiment_spec(text)


def test_incompatible_dataset_target_unit_raises_dataset_error() -> None:
    text = DATASET_SPEC.replace("Ac_state = state:Ac unit=mg", "Ac_state = state:Ac unit=h")

    with pytest.raises(ExperimentSpecDatasetError, match="Ac_state|dataset 'observations'"):
        run_experiment_spec(text)


def test_real_multi_root_experiment_executes_through_existing_backend() -> None:
    result = run_experiment_spec(MULTI_ROOT_SPEC)

    assert result.lowered.provenance["synthetic_root_used"] is True
    assert len(result.outcomes) == 2
    assert all(isinstance(outcome, ResultCase) for outcome in result.outcomes)
    assert not any(isinstance(outcome, FailedCase) for outcome in result.outcomes)

    cohort_names = {
        next(name for name, _, _ in outcome.case.meta["path"] if name in {"healthy", "impaired"})
        for outcome in result.outcomes
    }
    assert cohort_names == {"healthy", "impaired"}
    for outcome in result.outcomes:
        path_names = tuple(name for name, _, _ in outcome.case.meta["path"])
        assert path_names[0] == "__experiment_root__"
        assert path_names[1] in cohort_names
        assert outcome.case.meta["_experimentspec_synthetic_root"] is True
        assert outcome.case.meta["dose_events"][0].cmt == 1
        assert outcome.case.meta["dose_events"][0].amt == pytest.approx(10.0)
        assert outcome.case.meta["dose_input_options"].bolus_mode == "state_jump"
        assert np.isfinite(outcome.result.A.magnitude).all()
    assert result.lowered.study_plan.execution.compile_inputs_from == "dose_events"
    assert result.lowered.study_plan.execution.group_by == "regimen"


def test_run_experiment_spec_file_executes_utf8_file(tmp_path) -> None:
    path = tmp_path / "fixed.experimentspec"
    path.write_text(FIXED_DOSE_SPEC, encoding="utf-8")

    result = run_experiment_spec_file(path)

    assert result.spec.source_name == str(path)
    assert result.outcomes


def test_facade_calls_run_study_with_lowered_objects(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    sentinel = object()

    def fake_run_study(model, study, sim_spec, runner_spec, **kwargs):
        captured.update(
            model=model,
            study=study,
            sim_spec=sim_spec,
            runner_spec=runner_spec,
            kwargs=kwargs,
        )
        return [sentinel]

    monkeypatch.setattr("core.scenarios.study_api.run_study", fake_run_study)

    result = run_experiment_spec(_spec())

    assert result.outcomes == (sentinel,)
    assert captured["model"] is result.lowered.model
    assert captured["study"] is result.lowered.study_plan
    assert captured["sim_spec"] is result.lowered.sim_spec
    assert captured["runner_spec"] is result.lowered.runner_spec
    assert captured["kwargs"]["return_params"] is True


def test_lowered_fixed_dose_study_exposes_backend_dose_metadata() -> None:
    from core.scenarios.study_compile import (
        build_case_preprocessor,
        compile_study_to_sweep_plan,
    )
    from core.scenarios.sweeps import generate_cases

    lowered = prepare_experiment(_spec())
    plan = compile_study_to_sweep_plan(lowered.study_plan)
    cases = generate_cases(plan)
    preprocessor = build_case_preprocessor(lowered.study_plan)

    assert preprocessor is not None
    processed = preprocessor(cases)
    assert processed[0].meta["dose_events"][0].cmt == 1
    assert processed[0].meta["dose_input_options"].bolus_mode == "state_jump"
    assert lowered.study_plan.execution.compile_inputs_from == "dose_events"
    assert lowered.study_plan.execution.group_by == "regimen"


def test_symbolic_dose_scaling_is_rejected_before_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("scaled experiment reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(ExperimentSpecExecutionError, match="Symbolic dose scaling.*not executable"):
        run_experiment_spec(SCALED_DOSE_SPEC)


def test_backend_failure_is_wrapped_with_execution_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args, **kwargs):
        raise RuntimeError("backend refused study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", fail)

    with pytest.raises(ExperimentSpecExecutionError, match="run_study.*backend refused study"):
        run_experiment_spec(_spec())


def test_result_snapshots_outcomes_and_provenance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("core.scenarios.study_api.run_study", lambda *args, **kwargs: [object()])

    result = run_experiment_spec(_spec())

    assert isinstance(result.outcomes, tuple)
    assert isinstance(result.provenance, MappingProxyType)
    assert result.provenance["execution_backend"] == "run_study"
    with pytest.raises(TypeError):
        result.provenance["execution_backend"] = "other"


def test_facade_does_not_call_parallel_or_postprocessing_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("forbidden parallel or postprocessing path called")

    monkeypatch.setattr("core.scenarios.study_api.run_study", lambda *args, **kwargs: [object()])
    monkeypatch.setattr("core.scenarios.runners.run_plan", forbidden)
    monkeypatch.setattr("core.scenarios.runners.run_cases", forbidden)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_inputs", forbidden)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_from_events", forbidden)
    monkeypatch.setattr("core.scenarios.datasets.outcomes_to_long_dataframe", forbidden)
    monkeypatch.setattr("core.metrics.moments.auc", forbidden)

    assert run_experiment_spec(_spec()).outcomes


def test_residual_error_execution_applies_after_clean_dataset_construction() -> None:
    text = """\
EXPERIMENT: ResidualExecutionGuard
VERSION: 1.0

MODEL:
module: core.models_py.models.straubeNL
factory: make_model
kind: nonlinear

UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
MD = 0 mol
MR = 0 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = depot

EXECUTION:
engine = lin
backend = serial

DATASETS:
dataset observations:
  kind = long
  variables:
    Depot = state:Depot unit=mol

RESIDUAL_ERROR:
error depot_err:
  applies_to = dataset observations variable Depot
  kind = proportional
  sigma_prop = 0.10
  seed = 12345
"""

    result = run_experiment_spec(text)
    table = result.datasets["observations"]

    assert {"OBS_VALUE", "OBS_UNIT", "RESIDUAL_MODEL", "RESIDUAL_SEED", "EPS_PROP"} <= set(
        table.columns
    )
    assert tuple(table["VALUE"]) != tuple(table["OBS_VALUE"])
    assert set(table["OBS_UNIT"]) == {"mol"}
    assert set(table["RESIDUAL_MODEL"]) == {"depot_err"}


def test_population_summary_constructs_clean_dataset_summary() -> None:
    text = (
        DATASET_SPEC.replace("VERSION: 1.0", "VERSION: 1.0")
        + """\

SUMMARIES:
summary cp_profile_summary:
  source = dataset observations
  variable = Cp_obs
  value_column = VALUE
  group_by = [TIME, arm]
  statistics = [n, mean, sd, median, p05, p95]
"""
    )

    result = run_experiment_spec(text)
    artifact = result.summary_artifacts["cp_profile_summary"]
    summary = artifact.data
    source = result.datasets["observations"]
    expected = source[source["VAR"] == "Cp_obs"].groupby(["TIME", "arm"], sort=False, dropna=False)[
        "VALUE"
    ]

    assert isinstance(artifact, ExperimentSummaryArtifact)
    assert tuple(result.summary_artifacts) == ("cp_profile_summary",)
    assert tuple(summary.columns) == ("TIME", "arm", "n", "mean", "sd", "median", "p05", "p95")
    assert tuple(summary["TIME"]) == tuple(expected.mean().reset_index()["TIME"])
    assert tuple(summary["n"]) == tuple(int(value) for value in expected.count())
    assert tuple(summary["mean"]) == pytest.approx(tuple(expected.mean()))
    assert tuple(summary["sd"].fillna(-1.0)) == pytest.approx(tuple(expected.std().fillna(-1.0)))
    assert tuple(summary["median"]) == pytest.approx(tuple(expected.median()))
    assert tuple(summary["p05"]) == pytest.approx(tuple(expected.quantile(0.05)))
    assert tuple(summary["p95"]) == pytest.approx(tuple(expected.quantile(0.95)))
    assert "OBS_VALUE" not in source.columns


def test_population_summary_constructs_observed_dataset_summary() -> None:
    text = """\
EXPERIMENT: ObservedSummary
VERSION: 1.0

MODEL:
module: core.models_py.models.straubeNL
factory: make_model
kind: nonlinear

UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
MD = 0 mol
MR = 0 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = depot

EXECUTION:
engine = lin
backend = serial

DATASETS:
dataset observations:
  kind = long
  variables:
    Depot = state:Depot unit=mol

RESIDUAL_ERROR:
error depot_err:
  applies_to = dataset observations variable Depot
  kind = proportional
  sigma_prop = 0.10
  seed = 12345

SUMMARIES:
summary observed_depot_summary:
  source = dataset observations
  variable = Depot
  value_column = OBS_VALUE
  group_by = [TIME]
  statistics = [n, mean]
"""

    result = run_experiment_spec(text)
    summary = result.summary_artifacts["observed_depot_summary"].data
    source = result.datasets["observations"]
    expected = source.groupby(["TIME"], sort=False, dropna=False)["OBS_VALUE"]

    assert tuple(summary.columns) == ("TIME", "n", "mean")
    assert tuple(summary["n"]) == tuple(int(value) for value in expected.count())
    assert tuple(summary["mean"]) == pytest.approx(tuple(expected.mean()))
    assert tuple(source["VALUE"]) != tuple(source["OBS_VALUE"])


def test_population_summary_constructs_metric_summary_without_recomputing_metric() -> None:
    text = (
        DATASET_SPEC.replace("VERSION: 1.0", "VERSION: 1.0")
        + """\

METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp_obs
  group_by = [arm]
  unit = h*mg/L

SUMMARIES:
summary auc_summary:
  source = metric auc_cp
  group_by = [metric]
  statistics = [n, mean, sd]
"""
    )

    result = run_experiment_spec(text)
    metric_table = result.metric_artifacts["auc_cp"].data.copy(deep=True)
    summary = result.summary_artifacts["auc_summary"].data
    expected = metric_table.groupby(["metric"], sort=False, dropna=False)["value"]

    assert tuple(summary.columns) == ("metric", "n", "mean", "sd")
    assert tuple(summary["metric"]) == ("auc_cp",)
    assert tuple(summary["n"]) == tuple(int(value) for value in expected.count())
    assert tuple(summary["mean"]) == pytest.approx(tuple(expected.mean()))
    assert tuple(summary["sd"].fillna(-1.0)) == pytest.approx(tuple(expected.std().fillna(-1.0)))
    assert result.metric_artifacts["auc_cp"].data.equals(metric_table)


def test_dynamic_iov_execution_no_longer_rejects_accepted_occasion_as_case_specs() -> None:
    text = """\
EXPERIMENT: IOVExecutionGuard
VERSION: 1.0

MODEL:
module: core.models_py.models.straubeNL
factory: make_model
kind: nonlinear

UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
MD = 0 mol
MR = 0 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = depot

EXECUTION:
engine = lin
backend = serial

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 1) h

IOV:
effect f_iov:
  target = parameter F
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
"""

    result = run_experiment_spec(text)

    assert len(result.materialized_cases) == 1
    assert result.materialized_cases[0].meta["occasion"] == "occ1"
    assert "F" in result.materialized_cases[0].overrides


def test_population_summary_execution_no_longer_rejects_accepted_summaries() -> None:
    text = """\
EXPERIMENT: SummaryExecutionGuard
VERSION: 1.0

MODEL:
module: core.models_py.models.straubeNL
factory: make_model
kind: nonlinear

UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
MD = 0 mol
MR = 0 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = depot

EXECUTION:
engine = lin
backend = serial

DATASETS:
dataset observations:
  kind = long
  variables:
    Depot = state:Depot unit=mol

SUMMARIES:
summary depot_summary:
  source = dataset observations
  variable = Depot
  group_by = [TIME]
  statistics = [n, mean]
"""

    result = run_experiment_spec(text)

    assert tuple(result.summary_artifacts) == ("depot_summary",)
    assert tuple(result.summary_artifacts["depot_summary"].data.columns) == (
        "TIME",
        "n",
        "mean",
    )
