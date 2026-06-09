from __future__ import annotations

import subprocess
import sys
from dataclasses import replace
from types import MappingProxyType

import numpy as np
import pytest

from core.models_py.linmodels import LinModel
from core.scenarios.dose_events import DoseEvent
from core.scenarios.engines.simulation_manager import SimSpec
from core.scenarios.experiment_specs import (
    ExperimentSpecLoweringError,
    ExperimentSpecValidationError,
    GridDecl,
    InitialStateDecl,
    LoweredDatasetSpec,
    LoweredDatasetVariableSpec,
    LoweredExperiment,
    LoweredOutputSpec,
    lower_experiment_spec,
    parse_experiment_spec,
)
from core.scenarios.experiment_specs.ir import StudyDecl
from core.scenarios.input_options import InputOptions
from core.scenarios.runners import RunnerSpec
from core.scenarios.study_api import ArmSpec, ExecutionPolicy, RegimenSpec, StudyPlan

pytestmark = pytest.mark.sandbox


SPEC_TEXT = """\
EXPERIMENT: TwoCompDepotLowering
VERSION: 0.1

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
end = 24 h
dt = 0.25 h

INITIAL:
Ac = 3 mg
Ap = 2 mg
Adep = 1 mg

INPUT_OPTIONS:
bolus_mode = state_jump
default_bolus_dt = 1e-3 h

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=1 mg, ii=12 h, addl=3, ss=false, tag=iv)

REGIMEN depot:
  bolus(time=0 h, cmt=Adep, amt=1 mg, tag=ev)

REGIMEN infusion:
  infusion(time=1 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h

  grid dose:
    D = [30, 100, 300] mg

  arms:
    arm IV:
      regimen = iv
      scale tag iv by D

    arm EV:
      regimen = depot
      scale tag ev by D

    arm INF:
      regimen = infusion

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

  Adep:
    source = state
    source_name = Adep
    unit = mg

DATASETS:
long:
  variables = [Cp, Adep]
  include_failed = false
  include_dose_events = true

META:
purpose = lowering_contract
"""


def _spec():
    return parse_experiment_spec(SPEC_TEXT, source_name="lowering.experimentspec")


def _lowered() -> LoweredExperiment:
    return lower_experiment_spec(_spec())


def _cohort_level(lowered: LoweredExperiment):
    return lowered.study_plan.levels[0]


def _design_level(lowered: LoweredExperiment):
    return _cohort_level(lowered).children[0]


def _arms_level(lowered: LoweredExperiment):
    return _design_level(lowered).children[0]


def _arm_specs(lowered: LoweredExperiment) -> tuple[ArmSpec, ...]:
    return tuple(_arms_level(lowered).payload.values)


def test_canonical_spec_lowers_to_existing_runtime_specifications() -> None:
    lowered = _lowered()

    assert isinstance(lowered, LoweredExperiment)
    assert isinstance(lowered.model, LinModel)
    assert isinstance(lowered.sim_spec, SimSpec)
    assert isinstance(lowered.runner_spec, RunnerSpec)
    assert isinstance(lowered.study_plan, StudyPlan)
    assert isinstance(lowered.input_options, InputOptions)
    assert lowered.model_contract.state_names == ("Ac", "Ap", "Adep")


def test_time_vector_preserves_values_endpoint_and_units() -> None:
    time = _lowered().sim_spec.t

    assert str(time.units) == "hour"
    assert len(time) == 97
    assert np.allclose(time.magnitude[[0, 1, -1]], [0.0, 0.25, 24.0])


def test_initial_state_vector_follows_contract_state_order() -> None:
    lowered = _lowered()

    assert lowered.model_contract.state_names == ("Ac", "Ap", "Adep")
    assert str(lowered.sim_spec.A0.units) == "milligram"
    assert np.allclose(lowered.sim_spec.A0.magnitude, [3.0, 2.0, 1.0])


def test_missing_initial_state_zero_policy_is_explicit() -> None:
    spec = replace(
        _spec(),
        initial=InitialStateDecl({"Ac": "3 mg", "Ap": "2 mg"}, missing_state_policy="zero"),
    )

    lowered = lower_experiment_spec(spec)

    assert np.allclose(lowered.sim_spec.A0.magnitude, [3.0, 2.0, 0.0])


def test_missing_initial_state_error_policy_fails_lowering() -> None:
    spec = replace(_spec(), initial=InitialStateDecl({"Ac": "3 mg", "Ap": "2 mg"}))

    with pytest.raises(ExperimentSpecLoweringError, match="Adep.*missing"):
        lower_experiment_spec(spec)


def test_input_options_lower_to_existing_policy() -> None:
    options = _lowered().input_options

    assert options.bolus_mode == "state_jump"
    assert options.default_bolus_dt == pytest.approx(1e-3)


def test_bolus_targets_lower_to_one_based_state_indices() -> None:
    arms = _arm_specs(_lowered())
    iv_event = arms[0].regimen.events[0]
    depot_event = arms[1].regimen.events[0]

    assert isinstance(iv_event, DoseEvent)
    assert isinstance(depot_event, DoseEvent)
    assert iv_event.cmt == 1
    assert depot_event.cmt == 3
    assert (iv_event.time_unit, iv_event.amt_unit) == ("h", "mg")


def test_infusion_and_repetition_fields_are_preserved() -> None:
    arms = _arm_specs(_lowered())
    bolus = arms[0].regimen.events[0]
    infusion = arms[2].regimen.events[0]

    assert (bolus.ii, bolus.addl, bolus.ss, bolus.tag) == (12.0, 3, False, "iv")
    assert (infusion.time, infusion.rate, infusion.tinf, infusion.tag) == (
        1.0,
        10.0,
        6.0,
        "inf",
    )
    assert (infusion.time_unit, infusion.rate_unit) == ("h", "mg/h")


def test_regimen_arm_grid_and_cohort_order_are_preserved() -> None:
    lowered = _lowered()
    arm_specs = _arm_specs(lowered)
    design_values = _design_level(lowered).payload.values

    assert tuple(level.name for level in lowered.study_plan.levels) == ("nominal",)
    assert _design_level(lowered).name == "dose"
    assert tuple(value.value for value in design_values) == (30.0, 100.0, 300.0)
    assert tuple(arm.name for arm in arm_specs) == ("IV", "EV", "INF")
    assert tuple(arm.regimen.label for arm in arm_specs) == ("iv", "depot", "infusion")
    assert all(isinstance(arm.regimen, RegimenSpec) for arm in arm_specs)


def test_parameter_grid_order_and_quantity_values_are_preserved() -> None:
    spec = _spec()
    cohort = spec.study.cohorts[0]
    grids = (
        GridDecl("clearance", "CL", ("1 L/h", "2 L/h")),
        *cohort.grids,
    )

    lowered = lower_experiment_spec(
        replace(spec, study=replace(spec.study, cohorts=(replace(cohort, grids=grids),)))
    )
    clearance = _cohort_level(lowered).children[0]
    dose = clearance.children[0]

    assert (clearance.name, dose.name) == ("clearance", "dose")
    assert tuple(str(value.units) for value in clearance.payload.values["CL"]) == (
        "liter / hour",
        "liter / hour",
    )


def test_multiple_cohorts_are_wrapped_in_neutral_synthetic_root() -> None:
    spec = _spec()
    nominal = spec.study.cohorts[0]
    alternate = replace(nominal, name="alternate")
    multi = replace(spec, study=StudyDecl(cohorts=(nominal, alternate)))

    lowered = lower_experiment_spec(multi)
    root = lowered.study_plan.levels[0]

    assert root.name == "__experiment_root__"
    assert root.kind == "cohort"
    assert root.payload.overrides == {}
    assert root.payload.regimen is None
    assert root.payload.meta == {"_experimentspec_synthetic_root": True}
    assert tuple(child.name for child in root.children) == ("nominal", "alternate")
    assert lowered.spec is multi
    assert tuple(cohort.name for cohort in multi.study.cohorts) == ("nominal", "alternate")
    assert lowered.provenance["synthetic_root_used"] is True
    assert lowered.provenance["synthetic_root_name"] == "__experiment_root__"
    assert lowered.provenance["top_level_user_cohorts"] == ("nominal", "alternate")


def test_single_cohort_is_not_wrapped_in_synthetic_root() -> None:
    lowered = _lowered()

    assert tuple(level.name for level in lowered.study_plan.levels) == ("nominal",)
    assert lowered.provenance["synthetic_root_used"] is False
    assert lowered.provenance["synthetic_root_name"] is None
    assert lowered.provenance["top_level_user_cohorts"] == ("nominal",)


def test_multiple_cohorts_are_wrapped_when_validation_is_bypassed() -> None:
    spec = _spec()
    nominal = spec.study.cohorts[0]
    alternate = replace(nominal, name="alternate")
    multi = replace(spec, study=StudyDecl(cohorts=(nominal, alternate)))

    lowered = lower_experiment_spec(multi, validate=False)

    assert lowered.study_plan.levels[0].name == "__experiment_root__"


def test_reserved_synthetic_root_name_is_rejected_when_validation_is_bypassed() -> None:
    spec = _spec()
    reserved = replace(spec.study.cohorts[0], name="__experiment_root__")

    with pytest.raises(ExperimentSpecLoweringError, match="__experiment_root__.*reserved"):
        lower_experiment_spec(
            replace(spec, study=StudyDecl(cohorts=(reserved,))),
            validate=False,
        )


def test_symbolic_dose_scaling_is_deferred_to_existing_study_metadata() -> None:
    lowered = _lowered()
    design = _design_level(lowered)
    arms = _arms_level(lowered)
    _, design_meta = design.payload.map_value(design.payload.values[1], {})
    _, arm_meta = arms.payload.map_value(arms.payload.values[0], design_meta)

    assert arm_meta["dose_scale_by_tag_therapy"] == {"iv": 100.0}
    assert "dose_events_therapy" in arm_meta


def test_fixed_dose_arms_use_backend_detectable_arm_level() -> None:
    spec = _spec()
    cohort = spec.study.cohorts[0]
    fixed_arms = tuple(replace(arm, scales={}) for arm in cohort.arms)
    fixed = replace(
        spec,
        study=replace(spec.study, cohorts=(replace(cohort, grids=(), arms=fixed_arms),)),
    )

    lowered = lower_experiment_spec(fixed)
    arms = _cohort_level(lowered).children[0]

    assert arms.kind == "arms"


def test_execution_policy_runner_and_sim_specs_are_structural_only() -> None:
    lowered = _lowered()
    execution = lowered.study_plan.execution

    assert isinstance(execution, ExecutionPolicy)
    assert execution.group_by == "regimen"
    assert execution.compile_inputs_from == "dose_events"
    assert lowered.runner_spec.backend == "serial"
    assert lowered.runner_spec.variant == "extended"
    assert lowered.sim_spec.u == (0.0, 0.0)
    assert lowered.sim_spec.state_jumps is None


def test_output_and_dataset_specs_are_metadata_only() -> None:
    lowered = _lowered()

    assert lowered.output_specs == (
        LoweredOutputSpec("Cp", "observable", "Cp", "mg/L"),
        LoweredOutputSpec("Adep", "state", "Adep", "mg"),
    )
    assert lowered.dataset_specs == (
        LoweredDatasetSpec(
            name="long",
            kind="long",
            variables=(
                LoweredDatasetVariableSpec("Cp", "output", ("Cp",), "mg/L"),
                LoweredDatasetVariableSpec("Adep", "state", ("Adep",), "mg"),
            ),
            id_from_meta="subject_id",
            meta_cols=(),
            sample_times=None,
            sample_time_unit="h",
            tol=0.0,
            interp="linear",
            include_failed=False,
            include_dose_events=True,
        ),
    )
    assert not any(hasattr(item, "extractor") for item in lowered.output_specs)
    assert not any(hasattr(item, "dataframe") for item in lowered.dataset_specs)


def test_declarative_dataset_lowering_is_ordered_and_contains_no_user_callable() -> None:
    text = SPEC_TEXT.replace(
        """\
DATASETS:
long:
  variables = [Cp, Adep]
  include_failed = false
  include_dose_events = true
""",
        """\
DATASETS:
dataset observations:
  sample_times = [0, 4, 8]
  variables:
    Cp_obs = output:Cp unit=mg/L
    systemic = state_sum:Ac,Ap unit=mg
""",
    )

    lowered = lower_experiment_spec(parse_experiment_spec(text))
    dataset = lowered.dataset_specs[0]

    assert dataset.name == "observations"
    assert dataset.sample_times == (0.0, 4.0, 8.0)
    assert dataset.sample_time_unit == "h"
    assert tuple(variable.name for variable in dataset.variables) == ("Cp_obs", "systemic")
    assert lowered.provenance["dataset_names"] == ("observations",)
    assert lowered.provenance["dataset_sample_time_unit"] == "h"
    assert not any(
        callable(value) for variable in dataset.variables for value in vars(variable).values()
    )


def test_provenance_is_present_and_immutable() -> None:
    provenance = _lowered().provenance

    assert isinstance(provenance, MappingProxyType)
    assert provenance["experiment_name"] == "TwoCompDepotLowering"
    assert provenance["source_name"] == "lowering.experimentspec"
    assert provenance["model_variant"] == "extended"
    assert provenance["compile_inputs_from"] == "dose_events"
    assert provenance["return_params"] is True
    with pytest.raises(TypeError):
        provenance["engine"] = "other"


def test_lowering_surfaces_model_bound_validation_diagnostics() -> None:
    invalid = replace(_spec(), initial=InitialStateDecl({"BadState": "0 mg"}))

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        lower_experiment_spec(invalid)

    assert exc_info.value.diagnostics
    assert any("BadState" in issue.message for issue in exc_info.value.diagnostics)


def test_lowering_does_not_execute_or_compile_or_build_datasets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("forbidden execution path called during lowering")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)
    monkeypatch.setattr("core.scenarios.runners.run_plan", forbidden)
    monkeypatch.setattr("core.scenarios.runners.run_cases", forbidden)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_inputs", forbidden)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_from_events", forbidden)
    monkeypatch.setattr("core.scenarios.study_compile.compile_study_to_sweep_plan", forbidden)
    monkeypatch.setattr("core.scenarios.datasets.outcomes_to_long_dataframe", forbidden)
    monkeypatch.setattr("core.metrics.moments.auc", forbidden)

    lowered = _lowered()

    assert isinstance(lowered, LoweredExperiment)


def test_referenced_model_is_imported_only_when_lowering_is_called() -> None:
    code = (
        "import sys; import core.scenarios.experiment_specs as e; "
        "name='core.models_py.models.two_comp_depot'; "
        "before=name in sys.modules; "
        f"spec=e.parse_experiment_spec({SPEC_TEXT!r}); "
        "e.lower_experiment_spec(spec); after=name in sys.modules; "
        "raise SystemExit(0 if not before and after else 1)"
    )

    result = subprocess.run([sys.executable, "-c", code], check=False)

    assert result.returncode == 0
