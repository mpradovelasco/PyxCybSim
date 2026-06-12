from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from core.scenarios.experiment_specs import (
    lower_experiment_spec,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)
from core.scenarios.runners import FailedCase, ResultCase

pytestmark = pytest.mark.sandbox


SMOKE_SPEC = """\
EXPERIMENT: TwoCompDepotV1Smoke
VERSION: 1.0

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
end = 24 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv_30:
  bolus(time=0 h, cmt=Ac, amt=30 mg, tag=iv_30)

REGIMEN iv_100:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv_100)

REGIMEN depot_30:
  bolus(time=0 h, cmt=Adep, amt=30 mg, tag=depot_30)

REGIMEN depot_100:
  bolus(time=0 h, cmt=Adep, amt=100 mg, tag=depot_100)

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L
    Q = 2.5 L/h
    Vp = 20 L
    ka = 0.8 1/h

  arms:
    arm IV_30:
      regimen = iv_30

    arm IV_100:
      regimen = iv_100

    arm DEPOT_30:
      regimen = depot_30

    arm DEPOT_100:
      regimen = depot_100

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

OUTPUTS:
sample = simulation_grid

variables:
  Cp:
    source = observable
    unit = mg/L

  Ac:
    source = state
    unit = mg

  A_total:
    source = observable
    unit = mg

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4, 8, 12, 24]
  interp = linear
  tol = 1e-9
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg label="Central amount"
    A_systemic = state_sum:Ac,Ap unit=mg label="Systemic amount"
    A_total = output:A_total unit=mg label="Total model amount"

META:
purpose = canonical_v1_smoke
"""


def test_canonical_v1_0_smoke_example_exercises_full_pipeline() -> None:
    text = SMOKE_SPEC
    assert "scale tag" not in text.lower()
    assert "set dose tag" not in text.lower()
    assert "state_total" not in text

    spec = parse_experiment_spec(text, source_name="v1_smoke.experimentspec")

    assert spec.model.module == "core.models_py.models.two_comp_depot"
    assert spec.model.factory == "make_model"
    assert spec.model.variant == "extended"
    assert tuple(regimen.name for regimen in spec.regimens) == (
        "iv_30",
        "iv_100",
        "depot_30",
        "depot_100",
    )
    assert tuple(arm.name for arm in spec.study.cohorts[0].arms) == (
        "IV_30",
        "IV_100",
        "DEPOT_30",
        "DEPOT_100",
    )
    assert spec.study.cohorts[0].grids == ()
    assert all(not arm.scales for arm in spec.study.cohorts[0].arms)
    assert all(not arm.dose_assignments for arm in spec.study.cohorts[0].arms)
    assert spec.outputs is not None
    assert tuple(variable.name for variable in spec.outputs.variables) == ("Cp", "Ac", "A_total")
    assert tuple(dataset.name for dataset in spec.datasets) == ("observations",)
    assert spec.datasets[0].kind == "long"

    static_report = validate_experiment_spec(spec)
    assert static_report.ok

    bound_report = validate_experiment_spec_model_bound(spec)
    assert bound_report.ok
    assert bound_report.static_report.ok
    assert bound_report.contract is not None
    assert bound_report.contract.state_names == ("Ac", "Ap", "Adep")
    assert bound_report.contract.input_names == ("u_c", "u_dep")
    assert bound_report.contract.observable_names == ("Cp", "A_total")
    assert bound_report.contract.variant == "extended"

    lowered = lower_experiment_spec(spec)
    assert lowered.model_contract.state_names == ("Ac", "Ap", "Adep")
    assert lowered.model_contract.input_names == ("u_c", "u_dep")
    assert lowered.model_contract.observable_names == ("Cp", "A_total")
    assert lowered.study_plan.execution.compile_inputs_from == "dose_events"
    assert lowered.study_plan.execution.group_by == "regimen"
    assert lowered.provenance["compile_inputs_from"] == "dose_events"
    assert lowered.provenance["group_by"] == "regimen"

    result = run_experiment_spec(text, source_name="v1_smoke.experimentspec")

    assert result.spec.source_name == "v1_smoke.experimentspec"
    assert tuple(result.datasets) == ("observations",)
    assert tuple(result.dataset_artifacts) == ("observations",)
    assert result.outcomes
    assert all(isinstance(outcome, ResultCase) for outcome in result.outcomes)
    assert not any(isinstance(outcome, FailedCase) for outcome in result.outcomes)

    ac_cmt = bound_report.contract.state_names.index("Ac") + 1
    adep_cmt = bound_report.contract.state_names.index("Adep") + 1
    cmt_values: set[int] = set()
    amt_values: set[float] = set()

    for outcome in result.outcomes:
        time_values = getattr(outcome.result.t, "magnitude", outcome.result.t)
        state_values = getattr(outcome.result.A, "magnitude", outcome.result.A)
        assert np.isfinite(time_values).all()
        assert np.isfinite(state_values).all()
        assert outcome.case.meta["dose_events"]
        assert outcome.case.meta["dose_input_options"].bolus_mode == "state_jump"
        event = outcome.case.meta["dose_events"][0]
        cmt_values.add(int(event.cmt))
        amt_values.add(float(event.amt))

    assert cmt_values == {ac_cmt, adep_cmt}
    assert amt_values == {30.0, 100.0}

    observations = result.datasets["observations"]

    assert isinstance(observations, pd.DataFrame)
    assert not observations.empty
    assert {"ID", "TIME", "VAR", "VALUE", "UNIT", "cohort", "arm", "regimen"} <= set(
        observations.columns
    )
    assert set(observations["VAR"].unique()) == {"Cp", "Ac", "A_systemic", "A_total"}
    assert set(observations["cohort"]) == {"nominal"}
    assert set(observations["arm"]) == {"IV_30", "IV_100", "DEPOT_30", "DEPOT_100"}
    assert set(observations["regimen"]) == {"iv_30", "iv_100", "depot_30", "depot_100"}
    assert np.isfinite(observations["TIME"]).all()
    assert np.isfinite(observations["VALUE"]).all()
    assert "__experiment_root__" not in observations.columns
    assert not observations.astype(str).eq("__experiment_root__").any().any()


def test_canonical_v1_0_smoke_example_avoids_side_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("forbidden side path called")

    monkeypatch.setattr("core.scenarios.datasets.to_nonmem_events", forbidden)
    monkeypatch.setattr("core.scenarios.datasets.to_pknca_tables", forbidden)
    monkeypatch.setattr("core.scenarios.datasets.export_dataset", forbidden)
    monkeypatch.setattr("pandas.DataFrame.to_csv", forbidden)
    monkeypatch.setattr("pandas.DataFrame.to_excel", forbidden)
    monkeypatch.setattr("core.metrics.moments.auc", forbidden)
    monkeypatch.setattr("core.metrics.moments.aumc", forbidden)

    result = run_experiment_spec(SMOKE_SPEC)

    assert result.outcomes
    assert tuple(result.datasets) == ("observations",)
    assert tuple(result.dataset_artifacts) == ("observations",)
