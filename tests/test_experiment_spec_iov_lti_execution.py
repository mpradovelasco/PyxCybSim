from __future__ import annotations

import re
from dataclasses import FrozenInstanceError

import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecExecutionError,
    materialize_experiment_cases,
    materialize_iov_occasion_cases,
    prepare_experiment,
    run_experiment_spec,
)

pytestmark = pytest.mark.sandbox


def _lti_iov_spec(
    *,
    seed: int = 222,
    mean: float = 0.0,
    sigma: float = 0.2,
    residual_seed: int | None = None,
    summaries: bool = False,
    metrics: bool = False,
    population: bool = False,
    dose_grid: bool = False,
    include_iov: bool = True,
) -> str:
    if population:
        study = """\
STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv
"""
        population_block = """

POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

random_effects:
  eta_CL ~ Normal(mean = 0, sd = 0.1)

parameters:
  CL = CL_pop * exp(eta_CL)
  Vc = Vc_pop
"""
    elif dose_grid:
        study = """\
STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

  grid dose:
    D = [30, 100] mg

  arms:
    arm IV:
      regimen = iv
      set dose tag iv to D
"""
        population_block = ""
    else:
        study = """\
STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

  arms:
    arm IV:
      regimen = iv
"""
        population_block = ""

    residual = ""
    if residual_seed is not None:
        residual = f"""

RESIDUAL_ERROR:
error cp_err:
  applies_to = dataset observations variable Cp
  kind = proportional
  sigma_prop = 0.10
  seed = {residual_seed}
"""

    metrics_block = ""
    if metrics:
        metrics_block = """

METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [occasion]
  unit = h*mg/L

metric cl_mom:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose_artifact = doses
  route = iv
  dose_interpretation = administered
  group_by = [occasion]
  unit = L/h

metric cl_matrix:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = extended
  group_by = [occasion]
  unit = L/h
"""

    summary_block = ""
    if summaries:
        summary_block = """

SUMMARIES:
summary auc_by_occasion:
  source = metric auc_cp
  group_by = [occasion]
  statistics = [n, mean]
"""

    iov_block = ""
    if include_iov:
        iov_block = f"""

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 7) h
    occ2 = [7, 14) h

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal({mean}, {sigma})
  transform = lognormal
  seed = {seed}
"""

    return f"""\
EXPERIMENT: LTIIOV
VERSION: 0.4

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
volume: L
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

{study}
EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

OUTPUTS:
variables:
  Cp:
    source = observable
    unit = mg/L

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [base_case_idx, occasion, occasion_index, occasion_start, occasion_end, occasion_time_unit, iov_eta.cl_iov, iov_factor.cl_iov, iov_seed.cl_iov, iov_target.cl_iov, dose_value, dose_unit, subject_id, population_seed, eta.eta_CL]
  sample_times = [0, 1, 4]
  variables:
    Cp = output:Cp unit=mg/L
    Ac = state:Ac unit=mg

dataset doses:
  kind = dose_events
  id_from_meta = arm
  meta_cols = [occasion, iov_eta.cl_iov, dose_value, dose_unit, subject_id]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
{population_block}{residual}{iov_block}{metrics_block}{summary_block}"""


def _drop_optional_meta_cols(text: str, *names: str) -> str:
    names_to_drop = set(names)

    def drop_from_list(match: re.Match[str]) -> str:
        items = [item.strip() for item in match.group(1).split(",")]
        kept = [item for item in items if item and item not in names_to_drop]
        return "[" + ", ".join(kept) + "]"

    return re.sub(r"\[([^\]]*)\]", drop_from_list, text)


def _base_lti_iov_spec(**kwargs: object) -> str:
    text = _drop_optional_meta_cols(
        _lti_iov_spec(**kwargs),
        "dose_value",
        "dose_unit",
        "subject_id",
        "population_seed",
        "eta.eta_CL",
    )
    if kwargs.get("include_iov") is False:
        text = _drop_optional_meta_cols(
            text,
            "base_case_idx",
            "occasion",
            "occasion_index",
            "occasion_start",
            "occasion_end",
            "occasion_time_unit",
            "iov_eta.cl_iov",
            "iov_factor.cl_iov",
            "iov_seed.cl_iov",
            "iov_target.cl_iov",
        )
        text = text.replace("meta_cols = []", "meta_cols = [arm]")
    return text


def test_lti_iov_executes_through_materialized_case_bridge(monkeypatch: pytest.MonkeyPatch) -> None:
    import core.scenarios.runners as runners
    import core.scenarios.study_api as study_api

    def forbidden(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("LTI IOV must not route through run_study or run_plan")

    monkeypatch.setattr(study_api, "run_study", forbidden)
    monkeypatch.setattr(runners, "run_plan", forbidden)

    result = run_experiment_spec(_base_lti_iov_spec(mean=0.0, sigma=0.0))
    table = result.datasets["observations"]

    assert result.provenance["execution_backend"] == "run_cases_lti_iov"
    assert len(result.outcomes) == 2
    assert len(result.materialized_cases) == 2
    assert [case.case_idx for case in result.materialized_cases] == [0, 1]
    assert [case.meta["base_case_idx"] for case in result.materialized_cases] == [0, 0]
    assert [case.meta["occasion"] for case in result.materialized_cases] == ["occ1", "occ2"]
    assert set(table["occasion"]) == {"occ1", "occ2"}
    assert set(table["iov_eta.cl_iov"]) == {0.0}
    assert set(table["iov_factor.cl_iov"]) == {1.0}
    assert set(table["iov_target.cl_iov"]) == {"CL"}


def test_lti_iov_metadata_reaches_dose_event_artifacts() -> None:
    result = run_experiment_spec(_base_lti_iov_spec(mean=0.0, sigma=0.0))
    doses = result.dataset_artifacts["doses"].tables["dose_events"]

    assert tuple(doses["occasion"]) == ("occ1", "occ2")
    assert tuple(doses["iov_eta.cl_iov"]) == pytest.approx((0.0, 0.0))


def test_lti_iov_seed_reproducible_and_seed_sensitive() -> None:
    first = run_experiment_spec(_base_lti_iov_spec(seed=222))
    second = run_experiment_spec(_base_lti_iov_spec(seed=222))
    changed = run_experiment_spec(_base_lti_iov_spec(seed=333))

    first_table = first.datasets["observations"]
    second_table = second.datasets["observations"]
    changed_table = changed.datasets["observations"]

    assert tuple(first_table["iov_eta.cl_iov"]) == tuple(second_table["iov_eta.cl_iov"])
    assert tuple(first_table["VALUE"]) == tuple(second_table["VALUE"])
    assert tuple(first_table["iov_eta.cl_iov"]) != tuple(changed_table["iov_eta.cl_iov"])


def test_lti_iov_parameter_override_changes_output_without_state_carryover() -> None:
    baseline = run_experiment_spec(_base_lti_iov_spec(mean=0.0, sigma=0.0))
    shifted = run_experiment_spec(_base_lti_iov_spec(mean=0.5, sigma=0.0))

    baseline_cp = baseline.datasets["observations"]
    shifted_cp = shifted.datasets["observations"]
    baseline_t4 = tuple(
        baseline_cp.loc[(baseline_cp["VAR"] == "Cp") & (baseline_cp["TIME"] == 4.0), "VALUE"]
    )
    shifted_t4 = tuple(
        shifted_cp.loc[(shifted_cp["VAR"] == "Cp") & (shifted_cp["TIME"] == 4.0), "VALUE"]
    )
    ac_t0 = shifted_cp.loc[(shifted_cp["VAR"] == "Ac") & (shifted_cp["TIME"] == 0.0)]

    assert baseline_t4 != shifted_t4
    assert tuple(ac_t0["VALUE"]) == pytest.approx((10.0, 10.0))


def test_lti_iov_does_not_mutate_base_cases_or_lowered_spec() -> None:
    lowered = prepare_experiment(_base_lti_iov_spec(mean=0.0, sigma=0.0))
    base_cases = materialize_experiment_cases(lowered)
    base_case = base_cases[0]
    expanded = materialize_iov_occasion_cases(lowered, base_cases)

    assert len(expanded) == 2
    assert "occasion" not in base_case.meta
    assert "CL" in base_case.overrides
    assert (
        base_case.overrides["CL"] != expanded[0].overrides["CL"]
        or expanded[0].meta["iov_eta.cl_iov"] == 0.0
    )
    with pytest.raises(TypeError):
        base_case.meta["occasion"] = "mutated"
    with pytest.raises(FrozenInstanceError):
        lowered.iov_effect_specs[0].seed = 999


def test_non_iov_lti_spec_keeps_ordinary_run_study_path() -> None:
    result = run_experiment_spec(_base_lti_iov_spec(include_iov=False))

    assert result.provenance["execution_backend"] == "run_study"
    assert len(result.outcomes) == 1
    assert "occasion" not in result.datasets["observations"].columns


def test_lti_iov_residual_error_applies_after_clean_dataset_construction() -> None:
    first = run_experiment_spec(_base_lti_iov_spec(seed=222, residual_seed=12345))
    changed_iov = run_experiment_spec(_base_lti_iov_spec(seed=333, residual_seed=12345))

    first_table = first.datasets["observations"]
    changed_table = changed_iov.datasets["observations"]
    targeted = first_table[first_table["VAR"] == "Cp"]

    assert "OBS_VALUE" in first_table.columns
    assert tuple(first_table["EPS_PROP"]) == tuple(changed_table["EPS_PROP"])
    assert tuple(targeted["OBS_VALUE"]) != tuple(targeted["VALUE"])
    assert tuple(first_table["VALUE"]) != tuple(changed_table["VALUE"])


def test_lti_iov_metrics_and_summaries_work_over_expanded_cases() -> None:
    result = run_experiment_spec(_base_lti_iov_spec(metrics=True, summaries=True))

    auc = result.metric_artifacts["auc_cp"].data
    moment = result.metric_artifacts["cl_mom"].data
    matrix = result.metric_artifacts["cl_matrix"].data
    summary = result.summary_artifacts["auc_by_occasion"].data

    assert tuple(auc["occasion"]) == ("occ1", "occ2")
    assert tuple(moment["occasion"]) == ("occ1", "occ2")
    assert tuple(matrix["occasion"]) == ("occ1", "occ2")
    assert tuple(summary["occasion"]) == ("occ1", "occ2")
    assert tuple(summary["n"]) == (1, 1)


def test_lti_iov_absolute_dose_grid_preserves_dose_metadata() -> None:
    text = _drop_optional_meta_cols(
        _lti_iov_spec(dose_grid=True, mean=0.0, sigma=0.0),
        "subject_id",
        "population_seed",
        "eta.eta_CL",
    )
    result = run_experiment_spec(text)
    table = result.datasets["observations"]
    doses = result.dataset_artifacts["doses"].tables["dose_events"]

    assert len(result.materialized_cases) == 4
    assert set(table["dose_value"]) == {30.0, 100.0}
    assert set(doses["dose_value"]) == {30.0, 100.0}
    assert set(table["occasion"]) == {"occ1", "occ2"}


def test_lti_iov_population_expands_subject_cases_without_perturbing_population_draws() -> None:
    no_iov = prepare_experiment(
        _drop_optional_meta_cols(
            _lti_iov_spec(population=True, include_iov=False),
            "dose_value",
            "dose_unit",
            "base_case_idx",
            "occasion",
            "occasion_index",
            "occasion_start",
            "occasion_end",
            "occasion_time_unit",
            "iov_eta.cl_iov",
            "iov_factor.cl_iov",
            "iov_seed.cl_iov",
            "iov_target.cl_iov",
        )
    )
    with_iov = prepare_experiment(
        _drop_optional_meta_cols(_lti_iov_spec(population=True), "dose_value", "dose_unit")
    )
    no_iov_cases = materialize_experiment_cases(no_iov)
    with_iov_base_cases = materialize_experiment_cases(with_iov)
    result = run_experiment_spec(
        _drop_optional_meta_cols(_lti_iov_spec(population=True), "dose_value", "dose_unit")
    )
    table = result.datasets["observations"]

    assert [case.meta["subject_id"] for case in no_iov_cases] == [
        case.meta["subject_id"] for case in with_iov_base_cases
    ]
    assert [case.overrides["CL"] for case in no_iov_cases] == [
        case.overrides["CL"] for case in with_iov_base_cases
    ]
    assert len(result.materialized_cases) == 4
    assert set(table["subject_id"]) == {1, 2}
    assert set(table["occasion"]) == {"occ1", "occ2"}


def test_lti_metrics_only_iov_rejects_with_clear_diagnostic() -> None:
    text = """\
EXPERIMENT: LTIIOVMetricsOnly
VERSION: 0.4

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: core

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

EXECUTION:
mode = metrics_only
engine = lin
backend = serial

METRICS:
metric cl_matrix:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L/h

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 1) h

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
"""

    with pytest.raises(ExperimentSpecExecutionError, match="metrics_only IOV is not supported"):
        run_experiment_spec(text)
