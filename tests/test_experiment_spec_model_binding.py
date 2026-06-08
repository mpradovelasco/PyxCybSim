from __future__ import annotations

import subprocess
import sys
import types
from dataclasses import replace
from types import SimpleNamespace

import pytest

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
        version="0.2",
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
    static_error = replace(_valid_spec(), version="0.2")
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
