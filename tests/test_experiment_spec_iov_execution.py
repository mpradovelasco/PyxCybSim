from __future__ import annotations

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


def _simple_tmdd_iov_spec(
    *,
    seed: int = 222,
    mean: float = 0.0,
    sigma: float = 0.2,
    residual_seed: int | None = None,
    summaries: bool = False,
    population: bool = False,
) -> str:
    residual = ""
    if residual_seed is not None:
        residual = f"""

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = proportional
  sigma_prop = 0.10
  seed = {residual_seed}
"""
    summary_block = ""
    if summaries:
        summary_block = """

SUMMARIES:
summary ac_by_occasion:
  source = dataset observations
  variable = Ac
  value_column = VALUE
  group_by = [occasion]
  statistics = [n, mean]
"""
    study = """\
STUDY:
cohort nominal:
  overrides:
    CL = 0.25 L/day
  arms:
    arm structural:
      regimen = structural
"""
    population_block = ""
    if population:
        study = """\
STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural
"""
        population_block = """

POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  CL_pop = 0.25 L/day

random_effects:
  eta_CL ~ Normal(mean = 0, sd = 0.1)

parameters:
  CL = CL_pop * exp(eta_CL)
"""
    return f"""\
EXPERIMENT: SimpleTMDDIOV
VERSION: 1.0

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

TIME:
start = 0 day
end = 1 day
dt = 0.5 day

INITIAL:
Ac = 1 mg
R = 1 mg
Cplx = 0 mg

REGIMENS:
REGIMEN structural:

{study}
EXECUTION:
engine = lin
backend = serial
return_params = true

DATASETS:
dataset observations:
  kind = long
  meta_cols = [base_case_idx, occasion, occasion_index, occasion_start, occasion_end, occasion_time_unit, iov_eta.cl_iov, iov_factor.cl_iov, iov_seed.cl_iov]
  variables:
    Ac = state:Ac unit=mg
{population_block}{residual}
OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 7) day
    occ2 = [7, 14) day

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal({mean}, {sigma})
  transform = lognormal
  seed = {seed}
{summary_block}"""


def test_dynamic_iov_expands_cases_and_metadata_propagates_to_dataset() -> None:
    result = run_experiment_spec(_simple_tmdd_iov_spec(mean=0.0, sigma=0.0))
    table = result.datasets["observations"]

    assert len(result.materialized_cases) == 2
    assert [case.case_idx for case in result.materialized_cases] == [0, 1]
    assert [case.meta["base_case_idx"] for case in result.materialized_cases] == [0, 0]
    assert [case.meta["occasion"] for case in result.materialized_cases] == ["occ1", "occ2"]
    assert [case.meta["occasion_index"] for case in result.materialized_cases] == [0, 1]
    assert set(table["occasion"]) == {"occ1", "occ2"}
    assert set(table["base_case_idx"]) == {0}
    assert set(table["iov_eta.cl_iov"]) == {0.0}
    assert set(table["iov_factor.cl_iov"]) == {1.0}
    assert set(table["occasion_time_unit"]) == {"day"}
    assert table.groupby("CASE_IDX")["TIME"].apply(tuple).to_dict() == {
        0: (0.0, 0.5, 1.0),
        1: (0.0, 0.5, 1.0),
    }


def test_dynamic_iov_executes_with_v1_0_source_version() -> None:
    result = run_experiment_spec(
        _simple_tmdd_iov_spec(mean=0.0, sigma=0.0).replace("VERSION: 1.0", "VERSION: 1.0")
    )

    assert result.spec.version == "1.0"
    assert len(result.materialized_cases) == 2
    assert set(result.datasets["observations"]["occasion"]) == {"occ1", "occ2"}


def test_iov_case_expansion_is_reproducible_and_seed_sensitive() -> None:
    first = run_experiment_spec(_simple_tmdd_iov_spec(seed=222))
    second = run_experiment_spec(_simple_tmdd_iov_spec(seed=222))
    changed = run_experiment_spec(_simple_tmdd_iov_spec(seed=333))

    first_table = first.datasets["observations"]
    second_table = second.datasets["observations"]
    changed_table = changed.datasets["observations"]

    assert tuple(first_table["iov_eta.cl_iov"]) == tuple(second_table["iov_eta.cl_iov"])
    assert tuple(first_table["VALUE"]) == tuple(second_table["VALUE"])
    assert tuple(first_table["iov_eta.cl_iov"]) != tuple(changed_table["iov_eta.cl_iov"])


def test_iov_parameter_override_changes_trajectory_without_state_carryover() -> None:
    baseline = run_experiment_spec(_simple_tmdd_iov_spec(mean=0.0, sigma=0.0))
    shifted = run_experiment_spec(_simple_tmdd_iov_spec(mean=0.5, sigma=0.0))

    baseline_table = baseline.datasets["observations"]
    shifted_table = shifted.datasets["observations"]
    baseline_t1 = tuple(baseline_table.loc[baseline_table["TIME"] == 1.0, "VALUE"])
    shifted_t1 = tuple(shifted_table.loc[shifted_table["TIME"] == 1.0, "VALUE"])

    assert baseline_t1 != shifted_t1
    assert tuple(shifted_table.loc[shifted_table["TIME"] == 0.0, "VALUE"]) == pytest.approx(
        (1.0, 1.0)
    )


def test_iov_resolves_nominal_parameter_when_case_has_no_override() -> None:
    text = _simple_tmdd_iov_spec(mean=0.1, sigma=0.0).replace(
        """\
  overrides:
    CL = 0.25 L/day
""",
        "",
    )
    text = text.replace("target = parameter CL", "target = parameter Vc")

    result = run_experiment_spec(text)

    assert all("Vc" in case.overrides for case in result.materialized_cases)
    assert all("CL" not in case.overrides for case in result.materialized_cases)
    assert tuple(result.datasets["observations"]["iov_factor.cl_iov"].unique()) == pytest.approx(
        (1.1051709,)
    )


def test_iov_materialization_does_not_mutate_base_cases_or_lowered_spec() -> None:
    lowered = prepare_experiment(_simple_tmdd_iov_spec(mean=0.0, sigma=0.0))
    base_cases = materialize_experiment_cases(lowered)
    base_case = base_cases[0]
    expanded = materialize_iov_occasion_cases(lowered, base_cases)

    assert len(expanded) == 2
    assert base_case.case_idx == 0
    assert "occasion" not in base_case.meta
    assert "cl_iov" not in base_case.overrides
    with pytest.raises(TypeError):
        base_case.meta["occasion"] = "mutated"
    with pytest.raises(FrozenInstanceError):
        lowered.iov_effect_specs[0].seed = 999


def test_iov_population_expands_subject_cases_without_perturbing_population_draws() -> None:
    no_iov = prepare_experiment(
        _simple_tmdd_iov_spec(population=True).split("\nOCCASIONS:", maxsplit=1)[0]
    )
    with_iov = prepare_experiment(_simple_tmdd_iov_spec(population=True))
    no_iov_cases = materialize_experiment_cases(no_iov)
    with_iov_base_cases = materialize_experiment_cases(with_iov)
    result = run_experiment_spec(_simple_tmdd_iov_spec(population=True))

    assert [case.meta["subject_id"] for case in no_iov_cases] == [
        case.meta["subject_id"] for case in with_iov_base_cases
    ]
    assert [case.overrides["CL"] for case in no_iov_cases] == [
        case.overrides["CL"] for case in with_iov_base_cases
    ]
    assert len(result.materialized_cases) == 4
    assert tuple(result.datasets["observations"]["occasion"].unique()) == ("occ1", "occ2")
    assert set(result.datasets["observations"]["ID"]) == {1, 2}


def test_residual_rng_is_independent_from_iov_seed_and_clean_value_stays_clean() -> None:
    first = run_experiment_spec(_simple_tmdd_iov_spec(seed=222, residual_seed=12345))
    changed_iov = run_experiment_spec(_simple_tmdd_iov_spec(seed=333, residual_seed=12345))

    first_table = first.datasets["observations"]
    changed_table = changed_iov.datasets["observations"]

    assert tuple(first_table["EPS_PROP"]) == tuple(changed_table["EPS_PROP"])
    assert tuple(first_table["OBS_VALUE"]) != tuple(first_table["VALUE"])
    assert tuple(changed_table["OBS_VALUE"]) != tuple(changed_table["VALUE"])
    assert tuple(first_table["VALUE"]) != tuple(changed_table["VALUE"])


def test_summary_can_group_by_requested_occasion_metadata() -> None:
    result = run_experiment_spec(_simple_tmdd_iov_spec(mean=0.0, sigma=0.0, summaries=True))
    summary = result.summary_artifacts["ac_by_occasion"].data

    assert tuple(summary.columns) == ("occasion", "n", "mean")
    assert tuple(summary["occasion"]) == ("occ1", "occ2")
    assert tuple(summary["n"]) == (3, 3)


def test_lti_iov_execution_uses_materialized_case_bridge() -> None:
    text = """\
EXPERIMENT: LTIIOVGuard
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
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN structural:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial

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

    result = run_experiment_spec(text)

    assert result.provenance["execution_backend"] == "run_cases_lti_iov"
    assert len(result.materialized_cases) == 1
    assert result.materialized_cases[0].meta["occasion"] == "occ1"


def test_multiple_iov_occasion_sets_reject_before_execution() -> None:
    text = (
        _simple_tmdd_iov_spec()
        + """
occasion other:
  intervals:
    other1 = [0, 1) day

IOV:
effect extra_iov:
  target = parameter Vc
  occasion = other
  distribution = Normal(0, 0.1)
  transform = lognormal
  seed = 333
"""
    )
    # Rebuild with a second top-level IOV block is malformed; use a syntactically
    # valid text by inserting the second occasion and effect into the existing blocks.
    text = (
        _simple_tmdd_iov_spec()
        .replace(
            "IOV:\neffect cl_iov:",
            "occasion other:\n  intervals:\n    other1 = [0, 1) day\n\nIOV:\neffect cl_iov:",
        )
        .replace(
            "  seed = 222\n",
            "  seed = 222\n\neffect extra_iov:\n  target = parameter Vc\n  occasion = other\n  "
            "distribution = Normal(0, 0.1)\n  transform = lognormal\n  seed = 333\n",
        )
    )

    with pytest.raises(ExperimentSpecExecutionError, match="one occasion set"):
        run_experiment_spec(text)
