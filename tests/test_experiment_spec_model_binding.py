from __future__ import annotations

import subprocess
import sys
import types
from dataclasses import replace
from types import SimpleNamespace

import pytest

from core.models_mo.om_model_knowledge import (
    BICMPK_DESCRIPTOR_ID,
    BICMPK_MODELICA_CLASS,
    OMModelIdentity,
    OMModelKnowledgeCatalog,
    OMModelKnowledgeDescriptor,
    OMModelTargetCapability,
    OMModelVariableDescriptor,
)
from core.scenarios.experiment_specs import (
    ExperimentSpecValidationError,
    InitialStateDecl,
    ModelRefDecl,
    OutputDecl,
    OutputSourceKind,
    ParameterOverrideDecl,
    ResolvedModelContract,
    VariableOutputDecl,
    parse_experiment_spec,
    raise_for_invalid_experiment_spec_model_bound,
    resolve_model_contract,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox


VALID_SPEC_TEXT = """\
EXPERIMENT: TwoCompDepotBoundValidation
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
end = 24 h
dt = 0.25 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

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
    unit = mg

DATASETS:
long:
  variables = [Cp, Adep]
  include_failed = false
  include_dose_events = true
"""


VALID_EXTERNAL_OM_V12_INPUT_SPEC = """\
EXPERIMENT: ExternalExpressionInput
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 h
  stop_time = 24 h
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
unit = mg/h
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(time / 1 h))
"""


def _valid_spec():
    return parse_experiment_spec(VALID_SPEC_TEXT, source_name="bound.experimentspec")


def _messages(spec) -> tuple[str, ...]:
    return tuple(issue.message for issue in validate_experiment_spec_model_bound(spec).errors)


def test_valid_spec_resolves_and_model_bound_validation_is_ok() -> None:
    spec = _valid_spec()

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.static_report.ok
    assert report.contract is not None
    assert report.issues == ()
    raise_for_invalid_experiment_spec_model_bound(spec)


def test_external_expression_input_wrapper_spec_validates_without_internal_contract() -> None:
    spec = parse_experiment_spec(VALID_EXTERNAL_OM_V12_INPUT_SPEC)

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.static_report.ok
    assert report.contract is None


def test_external_expression_input_missing_wrapper_spec_is_model_bound_error() -> None:
    spec = parse_experiment_spec(VALID_EXTERNAL_OM_V12_INPUT_SPEC)
    assert spec.external is not None
    trajectory = spec.external.input_trajectories[0]
    bad = replace(
        spec,
        external=replace(
            spec.external,
            input_trajectories=(replace(trajectory, wrapper_spec_id=None),),
        ),
    )

    assert any("requires wrapper_spec_id" in message for message in _messages(bad))


def test_external_expression_input_unknown_wrapper_spec_is_model_bound_error() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "wrapper_spec_id = combitimetable_smoke.table_signal",
        "wrapper_spec_id = missing.wrapper",
        1,
    )

    assert any("unknown wrapper_spec_id" in message for message in _messages(parse_experiment_spec(text)))


def test_external_expression_input_target_must_match_wrapper_contract() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace("  u_in = ", "  other_input = ", 1)

    assert any("target 'other_input' is not known" in message for message in _messages(parse_experiment_spec(text)))


def test_external_expression_input_wrapper_model_class_must_match_contract() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "model_class = CombiTimeTableSmoke.TableSignal",
        "model_class = Other.Wrapper",
        1,
    )

    assert any(
        "but EXTERNAL_MODEL declares 'Other.Wrapper'" in message
        for message in _messages(parse_experiment_spec(text))
    )


def _bicmpk_external_spec(
    *,
    model_knowledge_id: str | None = BICMPK_DESCRIPTOR_ID,
    model_class: str = BICMPK_MODELICA_CLASS,
    variable_source: str = "central.c[lvchems.MD]",
    runtime_block: str = "",
) -> str:
    knowledge_line = (
        "" if model_knowledge_id is None else f"  model_knowledge_id = {model_knowledge_id}\n"
    )
    return f"""\
EXPERIMENT: ExternalBiCmpK
VERSION: 1.1

EXTERNAL_MODEL:
  backend = direct_om
  model_class = {model_class}
{knowledge_line}  package_path = CybSim/package.mo

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1
  number_of_intervals = 1
{runtime_block}
EXTERNAL_VARIABLES:
variable central:
  source = {variable_source}
  alias = central_concentration
  role = observable
  required = true
"""


def test_external_model_knowledge_id_accepts_known_descriptor_and_result_source() -> None:
    report = validate_experiment_spec_model_bound(
        parse_experiment_spec(_bicmpk_external_spec())
    )

    assert report.ok
    assert report.contract is None


def test_external_model_knowledge_id_rejects_unknown_descriptor() -> None:
    messages = _messages(
        parse_experiment_spec(_bicmpk_external_spec(model_knowledge_id="missing.descriptor"))
    )

    assert any("unknown descriptor_id 'missing.descriptor'" in message for message in messages)


def test_external_model_knowledge_id_rejects_model_class_mismatch() -> None:
    messages = _messages(
        parse_experiment_spec(_bicmpk_external_spec(model_class="Other.Model"))
    )

    assert any(
        f"descriptor {BICMPK_DESCRIPTOR_ID!r} describes modelica_class" in message
        and "Other.Model" in message
        for message in messages
    )


def test_external_model_knowledge_rejects_unknown_output_source() -> None:
    messages = _messages(
        parse_experiment_spec(_bicmpk_external_spec(variable_source="unknown.result"))
    )

    assert any(
        "is not a known result/output in model knowledge descriptor" in message
        and "unknown.result" in message
        for message in messages
    )


def test_external_model_knowledge_accepts_known_scalar_parameter_override() -> None:
    spec = parse_experiment_spec(
        _bicmpk_external_spec(runtime_block="  parameters:\n    desk.Dose.m = 100\n")
    )

    assert validate_experiment_spec_model_bound(spec).ok


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("desk.Dose.oV", "source_observed_value"),
        ("desk.Dose.miV", "desk.Dose.m"),
        ("unknown.parameter", "not described by model knowledge descriptor"),
    ],
)
def test_external_model_knowledge_rejects_non_binding_parameter_targets(
    target: str,
    expected: str,
) -> None:
    text = _bicmpk_external_spec(runtime_block=f"  parameters:\n    {target} = 100\n")

    assert any(expected in message for message in _messages(parse_experiment_spec(text)))


def test_external_model_knowledge_does_not_make_generated_wrappers_bindings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.models_mo import om_model_knowledge

    descriptor = OMModelKnowledgeDescriptor(
        descriptor_id="generated.demo",
        identity=OMModelIdentity(
            modelica_class="Generated.Demo",
            source_family="generated_artifact",
            source_ownership="caller_generated_artifact",
        ),
        variables=(
            OMModelVariableDescriptor("y", role="result"),
        ),
        capabilities=(
            OMModelTargetCapability(
                target="generated.y",
                capability_kind="reviewed_generated_wrapper_candidate",
                binding_family="future_reviewed_generated_wrapper",
                runtime_ready=False,
                generated_wrapper_eligible=True,
            ),
        ),
        generated_wrapper_eligible=True,
    )
    monkeypatch.setattr(
        om_model_knowledge,
        "default_om_model_knowledge_catalog",
        lambda: OMModelKnowledgeCatalog({"generated.demo": descriptor}),
    )
    text = """\
EXPERIMENT: GeneratedWrapperCandidate
VERSION: 1.1

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = Generated.Demo
  model_knowledge_id = generated.demo

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1
  number_of_intervals = 1
  parameters:
    generated.y = 1

EXTERNAL_VARIABLES:
variable y:
  source = y
"""

    messages = _messages(parse_experiment_spec(text))

    assert any(
        "generated-wrapper eligibility is not automatic experimentspec binding" in message
        for message in messages
    )


def test_resolve_model_contract_preserves_known_extended_contract() -> None:
    contract = resolve_model_contract(_valid_spec())

    assert isinstance(contract, ResolvedModelContract)
    assert contract.module == "core.models_py.models.two_comp_depot"
    assert contract.factory == "make_model"
    assert contract.variant == "extended"
    assert contract.model_name == "TwoCompDepot"
    assert contract.model_type == "core.models_py.linmodels.LinModel"
    assert contract.lin_compatible
    assert contract.state_names == ("Ac", "Ap", "Adep")
    assert contract.input_names == ("u_c", "u_dep")
    assert contract.output_names == ("Cp", "A_total")
    assert contract.observable_names == ("Cp", "A_total")
    assert {"CL", "Vc", "Q", "Vp", "ka"} <= set(contract.parameter_names)
    assert contract.meta["variant"] == "extended"


def _dynamic_residual_spec(residual_block: str, *, dataset_block: str | None = None):
    dataset_text = (
        dataset_block
        or """DATASETS:
dataset observations:
  kind = long
  variables:
    Depot = state:Depot unit=mol
"""
    )
    return parse_experiment_spec(
        f"""\
EXPERIMENT: ResidualBinding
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

{dataset_text}

RESIDUAL_ERROR:
{residual_block}
"""
    )


def test_residual_error_model_bound_accepts_known_dataset_variable_and_units() -> None:
    spec = _dynamic_residual_spec(
        """error depot_err:
  applies_to = dataset observations variable Depot
  kind = combined
  sigma_add = 0.01 mol
  sigma_prop = 0.10
  seed = 123
"""
    )

    assert validate_experiment_spec_model_bound(spec).ok


def test_residual_error_model_bound_rejects_unknown_dataset() -> None:
    spec = _dynamic_residual_spec(
        """error depot_err:
  applies_to = dataset missing variable Depot
  kind = proportional
  sigma_prop = 0.10
"""
    )

    assert any("unknown dataset" in item for item in _messages(spec))


def test_residual_error_model_bound_rejects_unknown_variable() -> None:
    spec = _dynamic_residual_spec(
        """error depot_err:
  applies_to = dataset observations variable Missing
  kind = proportional
  sigma_prop = 0.10
"""
    )

    assert any("unknown variable" in item for item in _messages(spec))


def test_residual_error_model_bound_rejects_dynamic_events_target() -> None:
    spec = _dynamic_residual_spec(
        """error events_err:
  applies_to = dataset events variable Depot
  kind = proportional
  sigma_prop = 0.10
""",
        dataset_block="""DATASETS:
dataset events:
  kind = dynamic_events
""",
    )

    assert any("dynamic_events" in item for item in _messages(spec))


def test_residual_error_model_bound_rejects_additive_incompatible_unit() -> None:
    spec = _dynamic_residual_spec(
        """error depot_err:
  applies_to = dataset observations variable Depot
  kind = additive
  sigma_add = 1 h
"""
    )

    assert any("sigma_add" in item and "expected unit" in item for item in _messages(spec))


@pytest.mark.parametrize("field", ("sigma_prop", "sigma_log"))
def test_residual_error_model_bound_rejects_dimensionless_sigma_with_unit(field: str) -> None:
    kind = "proportional" if field == "sigma_prop" else "lognormal"
    spec = _dynamic_residual_spec(
        f"""error depot_err:
  applies_to = dataset observations variable Depot
  kind = {kind}
  {field} = 0.10 mol
"""
    )

    assert any(field in item and "dimensionless" in item for item in _messages(spec))


def _dynamic_iov_spec(target: str):
    return parse_experiment_spec(
        f"""\
EXPERIMENT: IOVBinding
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
  target = parameter {target}
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
"""
    )


def test_iov_model_bound_accepts_known_parameter_target() -> None:
    assert validate_experiment_spec_model_bound(_dynamic_iov_spec("F")).ok


def test_iov_model_bound_rejects_unknown_parameter_target() -> None:
    messages = _messages(_dynamic_iov_spec("MissingParameter"))

    assert any(
        "IOV effect 'f_iov' target parameter 'MissingParameter' is not a parameter" in item
        for item in messages
    )


@pytest.mark.parametrize("target", ("Depot", "u_c", "Cp"))
def test_iov_model_bound_does_not_fallback_to_state_input_or_observable(target: str) -> None:
    messages = _messages(_dynamic_iov_spec(target))

    assert any(f"target parameter '{target}' is not a parameter" in item for item in messages)


def _dynamic_summary_spec(
    summary_block: str,
    *,
    dataset_block: str | None = None,
    residual_block: str = "",
    metrics_block: str = "",
):
    dataset_text = (
        dataset_block
        or """DATASETS:
dataset observations:
  kind = long
  meta_cols = [arm]
  variables:
    Depot = state:Depot unit=mol
"""
    )
    residual_text = f"\nRESIDUAL_ERROR:\n{residual_block}" if residual_block else ""
    metrics_text = f"\nMETRICS:\n{metrics_block}" if metrics_block else ""
    return parse_experiment_spec(
        f"""\
EXPERIMENT: SummaryBinding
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

{dataset_text}{metrics_text}{residual_text}

SUMMARIES:
{summary_block}
"""
    )


def test_summary_model_bound_accepts_long_dataset_variable_and_grouping() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset observations
  variable = Depot
  group_by = [TIME, arm]
  statistics = [n, mean]
"""
    )

    assert validate_experiment_spec_model_bound(spec).ok


def test_summary_model_bound_rejects_unknown_dataset() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset missing
  variable = Depot
  group_by = [TIME]
  statistics = [n]
"""
    )

    assert any("unknown dataset" in item for item in _messages(spec))


def test_summary_model_bound_rejects_non_long_dataset() -> None:
    spec = _dynamic_summary_spec(
        """summary event_summary:
  source = dataset events
  variable = Depot
  group_by = [TIME]
  statistics = [n]
""",
        dataset_block="""DATASETS:
dataset events:
  kind = dynamic_events
""",
    )

    assert any("dynamic_events" in item for item in _messages(spec))


def test_summary_model_bound_rejects_unknown_dataset_variable() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset observations
  variable = Missing
  group_by = [TIME]
  statistics = [n]
"""
    )

    assert any("unknown variable" in item for item in _messages(spec))


def test_summary_model_bound_rejects_unknown_dataset_group_by_column() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset observations
  variable = Depot
  group_by = [missing_column]
  statistics = [n]
"""
    )

    assert any("group_by column 'missing_column'" in item for item in _messages(spec))


def test_summary_model_bound_rejects_observed_value_without_residual_error() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset observations
  variable = Depot
  value_column = OBS_VALUE
  group_by = [TIME]
  statistics = [n]
"""
    )

    assert any("requires a matching RESIDUAL_ERROR" in item for item in _messages(spec))


def test_summary_model_bound_accepts_observed_value_with_matching_residual_error() -> None:
    spec = _dynamic_summary_spec(
        """summary depot_summary:
  source = dataset observations
  variable = Depot
  value_column = OBS_VALUE
  group_by = [TIME]
  statistics = [n]
""",
        residual_block="""error depot_err:
  applies_to = dataset observations variable Depot
  kind = proportional
  sigma_prop = 0.10
""",
    )

    assert validate_experiment_spec_model_bound(spec).ok


def test_summary_model_bound_rejects_unknown_metric() -> None:
    spec = _dynamic_summary_spec(
        """summary auc_summary:
  source = metric missing
  group_by = [CASE_IDX]
  statistics = [n]
"""
    )

    assert any("unknown metric" in item for item in _messages(spec))


def test_summary_model_bound_accepts_known_metric_summary() -> None:
    spec = _dynamic_summary_spec(
        """summary auc_summary:
  source = metric auc_depot
  group_by = [CASE_IDX]
  statistics = [n, mean]
""",
        metrics_block="""metric auc_depot:
  kind = auc
  source = dataset observations
  variable = Depot
  group_by = [CASE_IDX, ID]
""",
    )

    assert validate_experiment_spec_model_bound(spec).ok


@pytest.mark.parametrize(
    ("model_ref", "message"),
    [
        (ModelRefDecl("missing.experiment.model", "make_model", "extended"), "Could not import"),
        (
            ModelRefDecl("core.models_py.models.two_comp_depot", "missing_factory", "extended"),
            "was not found",
        ),
    ],
)
def test_unknown_module_or_factory_is_reported(model_ref: ModelRefDecl, message: str) -> None:
    report = validate_experiment_spec_model_bound(replace(_valid_spec(), model=model_ref))

    assert not report.ok
    assert report.contract is None
    assert any(message in issue.message for issue in report.errors)


def test_non_callable_factory_attribute_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = "tests.fake_experiment_non_callable"
    module = types.ModuleType(module_name)
    module.make_model = 42
    monkeypatch.setitem(sys.modules, module_name, module)

    report = validate_experiment_spec_model_bound(
        replace(_valid_spec(), model=ModelRefDecl(module_name, "make_model", "extended"))
    )

    assert any("is not callable" in issue.message for issue in report.errors)


def test_factory_exception_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = "tests.fake_experiment_factory_error"
    module = types.ModuleType(module_name)

    def make_model():
        raise RuntimeError("factory failure")

    module.make_model = make_model
    monkeypatch.setitem(sys.modules, module_name, module)

    report = validate_experiment_spec_model_bound(
        replace(_valid_spec(), model=ModelRefDecl(module_name, "make_model", "extended"))
    )

    assert any("factory failure" in issue.message for issue in report.errors)


def test_lin_engine_rejects_non_lin_model(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = "tests.fake_experiment_non_lin"
    module = types.ModuleType(module_name)
    module.make_model = lambda: SimpleNamespace(
        name="NotLinear",
        params=SimpleNamespace(CL=1.0),
        state_names=("Ac", "Ap", "Adep"),
        input_names=("u_c",),
        output_names=("Cp", "A_total"),
    )
    monkeypatch.setitem(sys.modules, module_name, module)
    spec = replace(_valid_spec(), model=ModelRefDecl(module_name, "make_model", "extended"))

    report = validate_experiment_spec_model_bound(spec)

    assert report.contract is not None
    assert any("requires a LinModel-compatible model" in issue.message for issue in report.errors)


def test_unknown_initial_state_is_rejected() -> None:
    spec = replace(_valid_spec(), initial=InitialStateDecl({"Afoo": "0 mg"}))

    assert any("Initial state 'Afoo' is not a state" in message for message in _messages(spec))


def test_unknown_dose_target_is_rejected() -> None:
    spec = _valid_spec()
    event = replace(spec.regimens[0].events[0], cmt="Afoo")
    regimen = replace(spec.regimens[0], events=(event,))

    assert any(
        "Dose target 'Afoo' in regimen 'iv' is not a state" in message
        for message in _messages(replace(spec, regimens=(regimen,)))
    )


@pytest.mark.parametrize(
    ("source_kind", "source_name", "message"),
    [
        (OutputSourceKind.OBSERVABLE, "Cp_wrong", "unknown observable 'Cp_wrong'"),
        (OutputSourceKind.STATE, "Afoo", "unknown state 'Afoo'"),
    ],
)
def test_unknown_output_source_is_rejected(
    source_kind: OutputSourceKind, source_name: str, message: str
) -> None:
    spec = _valid_spec()
    output = VariableOutputDecl("bad", source_kind, source_name)

    assert any(
        message in item
        for item in _messages(replace(spec, outputs=OutputDecl(variables=(output,)), datasets=()))
    )


def test_unknown_parameter_override_is_rejected_when_discoverable() -> None:
    spec = _valid_spec()
    cohort = spec.study.cohorts[0]
    invalid = replace(
        spec,
        study=replace(
            spec.study,
            cohorts=(replace(cohort, overrides=(ParameterOverrideDecl("CLX", "1 L/h"),)),),
        ),
    )

    assert any("overrides unknown parameter 'CLX'" in message for message in _messages(invalid))


def test_core_variant_resolves_core_names_and_accepts_core_spec() -> None:
    spec = _valid_spec()
    core_spec = replace(
        spec,
        model=replace(spec.model, variant="core"),
        initial=InitialStateDecl({"Ac": "0 mg", "Ap": "0 mg"}),
        outputs=OutputDecl(
            variables=(
                VariableOutputDecl("Cp", OutputSourceKind.OBSERVABLE, "Cp"),
                VariableOutputDecl("Ac", OutputSourceKind.STATE, "Ac"),
            )
        ),
        datasets=(),
    )

    report = validate_experiment_spec_model_bound(core_spec)

    assert report.ok
    assert report.contract is not None
    assert report.contract.state_names == ("Ac", "Ap")
    assert report.contract.input_names == ("u_c",)
    assert report.contract.observable_names == ("Cp", "A_total")


def test_core_variant_rejects_extended_only_state() -> None:
    spec = replace(_valid_spec(), model=replace(_valid_spec().model, variant="core"))

    messages = _messages(spec)

    assert any("Initial state 'Adep' is not a state of variant 'core'" in item for item in messages)
    assert any("unknown state 'Adep'" in item for item in messages)


@pytest.mark.parametrize("variant", [None, "other"])
def test_missing_or_unsupported_variant_is_rejected(variant: str | None) -> None:
    spec = replace(_valid_spec(), model=replace(_valid_spec().model, variant=variant))

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert report.contract is None
    assert any("variant" in issue.message.lower() for issue in report.errors)


def test_static_errors_prevent_model_import(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = replace(
        _valid_spec(),
        version="9.9",
        model=ModelRefDecl("tests.must_not_import", "make_model", "extended"),
    )
    imported: list[str] = []

    def fail_import(name: str):
        imported.append(name)
        raise AssertionError("model import should not occur")

    monkeypatch.setattr(
        "core.scenarios.experiment_specs.model_binding.importlib.import_module", fail_import
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert report.contract is None
    assert imported == []
    assert report.static_report.errors
    assert report.issues == ()


def test_report_combines_static_and_bound_diagnostics() -> None:
    static_error = replace(_valid_spec(), version="9.9")
    static_report = validate_experiment_spec_model_bound(static_error)
    bound_report = validate_experiment_spec_model_bound(
        replace(
            _valid_spec(),
            model=ModelRefDecl("missing.experiment.model", "make_model", "extended"),
        )
    )

    assert static_report.errors == static_report.static_report.errors
    assert bound_report.static_report.ok
    assert bound_report.issues
    assert bound_report.errors == tuple(
        issue for issue in bound_report.issues if issue.severity.value == "error"
    )


def test_raise_helper_carries_model_bound_diagnostics() -> None:
    spec = replace(
        _valid_spec(),
        model=ModelRefDecl("missing.experiment.model", "make_model", "extended"),
    )

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        raise_for_invalid_experiment_spec_model_bound(spec)

    assert exc_info.value.diagnostics
    assert exc_info.value.diagnostic is exc_info.value.diagnostics[0]
    assert exc_info.value.diagnostic.span is not None
    assert exc_info.value.diagnostic.span.start.source_name == "bound.experimentspec"


def test_resolve_model_contract_raises_with_diagnostics_on_resolution_error() -> None:
    spec = replace(
        _valid_spec(),
        model=ModelRefDecl("missing.experiment.model", "make_model", "extended"),
    )

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        resolve_model_contract(spec)

    assert exc_info.value.diagnostics


def test_referenced_model_modules_are_not_imported_by_package_import() -> None:
    code = (
        "import sys; import core.scenarios.experiment_specs; "
        "forbidden=('core.models_py.models.two_comp_depot','core.models_py.specs'); "
        "raise SystemExit(1 if any(any(name.startswith(p) for p in forbidden) "
        "for name in sys.modules) else 0)"
    )

    result = subprocess.run([sys.executable, "-c", code], check=False)

    assert result.returncode == 0
