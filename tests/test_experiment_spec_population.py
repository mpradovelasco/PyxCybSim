from __future__ import annotations

import sys
import types
from dataclasses import FrozenInstanceError, replace
from types import SimpleNamespace

import pytest

from core.scenarios.experiment_specs import (
    CovariateDecl,
    DistributionDecl,
    DistributionKind,
    ExperimentSpecParseError,
    ExpressionDecl,
    ModelRefDecl,
    PopulationDecl,
    PopulationMaterializationError,
    PopulationParameterDecl,
    RandomEffectDecl,
    ThetaDecl,
    lower_experiment_spec,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox


POPULATION_SPEC = """\
EXPERIMENT: TwoCompDepotPopulationSketch
VERSION: 0.2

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

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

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

COVARIATES:
WT:
  unit = kg
  required = true

AGE:
  unit = year
  required = false
  default = 50 year
  description = "Age at baseline"

POPULATION:
theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

random_effects:
  eta_KA ~ Normal(mean = 0, sd = 0.2)
  eta_F ~ LogNormal(meanlog = 0, sdlog = 0.1)
  eta_U ~ Uniform(low = 0, high = 1)
  eta_CAT ~ Categorical(values = [low, high], probabilities = [0.4, 0.6])
  eta_CL, eta_Vc ~ MVNormal(
    mean = [0, 0],
    covariance = [[0.04, 0.01],
                  [0.01, 0.09]]
  )

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
  Vc = Vc_pop * exp(eta_Vc)
"""


def _valid_spec():
    return parse_experiment_spec(POPULATION_SPEC, source_name="population.experimentspec")


def _messages(spec) -> tuple[str, ...]:
    return tuple(issue.message for issue in validate_experiment_spec(spec).errors)


def _bound_messages(spec) -> tuple[str, ...]:
    return tuple(issue.message for issue in validate_experiment_spec_model_bound(spec).errors)


def _with_random_effect(spec, effect: RandomEffectDecl):
    population = replace(spec.population, random_effects=(effect,))
    return replace(spec, population=population)


def test_population_ir_is_immutable_and_contains_no_executable_objects() -> None:
    raw_args = {"mean": [0, 0], "covariance": [[1, 0], [0, 1]]}
    raw_default = [50, 60]
    raw_theta = [1, 2]
    distribution = DistributionDecl(DistributionKind.MVNORMAL, raw_args)
    population = PopulationDecl(
        theta=(ThetaDecl("CL_pop", raw_theta),),
        random_effects=(RandomEffectDecl(["eta_CL", "eta_Vc"], distribution),),  # type: ignore[arg-type]
        parameters=(PopulationParameterDecl("CL", ExpressionDecl("CL_pop", ["CL_pop"])),),  # type: ignore[arg-type]
    )
    covariate = CovariateDecl("WT", default=raw_default)
    raw_args["mean"].append(1)
    raw_default.append(70)
    raw_theta.append(3)

    assert distribution.args["mean"] == (0, 0)
    assert distribution.args["covariance"] == ((1, 0), (0, 1))
    assert covariate.default == (50, 60)
    assert population.theta[0].value == (1, 2)
    assert population.random_effects[0].names == ("eta_CL", "eta_Vc")
    assert population.parameters[0].expression.referenced_names == ("CL_pop",)
    assert not callable(population.parameters[0].expression)
    with pytest.raises(TypeError):
        distribution.args["mean"] = ()  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        population.theta = ()  # type: ignore[misc]


def test_parser_preserves_covariate_population_and_distribution_order() -> None:
    spec = _valid_spec()

    assert tuple(item.name for item in spec.covariates) == ("WT", "AGE")
    assert spec.covariates[0] == CovariateDecl("WT", unit="kg", required=True)
    assert spec.covariates[1].default == "50 year"
    assert spec.covariates[1].description == "Age at baseline"
    assert spec.population is not None
    assert tuple(item.name for item in spec.population.theta) == ("CL_pop", "Vc_pop")
    assert tuple(item.distribution.kind for item in spec.population.random_effects) == (
        DistributionKind.NORMAL,
        DistributionKind.LOGNORMAL,
        DistributionKind.UNIFORM,
        DistributionKind.CATEGORICAL,
        DistributionKind.MVNORMAL,
    )
    mvnormal = spec.population.random_effects[-1]
    assert mvnormal.names == ("eta_CL", "eta_Vc")
    assert mvnormal.distribution.args["mean"] == (0, 0)
    assert mvnormal.distribution.args["covariance"] == ((0.04, 0.01), (0.01, 0.09))
    assert tuple(item.name for item in spec.population.parameters) == ("CL", "Vc")
    assert spec.population.parameters[0].expression.source.endswith("exp(eta_CL)")
    assert spec.population.parameters[0].expression.referenced_names == (
        "CL_pop",
        "WT",
        "kg",
        "exp",
        "eta_CL",
    )


def test_parser_accepts_scalar_distribution_positional_arguments() -> None:
    text = (
        POPULATION_SPEC.replace("Normal(mean = 0, sd = 0.2)", "Normal(0, 0.2)")
        .replace("LogNormal(meanlog = 0, sdlog = 0.1)", "LogNormal(0, 0.1)")
        .replace("Uniform(low = 0, high = 1)", "Uniform(0, 1)")
        .replace(
            "Categorical(values = [low, high], probabilities = [0.4, 0.6])",
            "Categorical([low, high], [0.4, 0.6])",
        )
    )

    spec = parse_experiment_spec(text)

    assert spec.population.random_effects[0].distribution.args == {"mean": 0, "sd": 0.2}
    assert spec.population.random_effects[3].distribution.args["values"] == ("low", "high")


@pytest.mark.parametrize("version", ["0.1", "0.1.1"])
def test_pre_v0_2_versions_reject_population_sections(version: str) -> None:
    text = POPULATION_SPEC.replace("VERSION: 0.2", f"VERSION: {version}")

    with pytest.raises(ExperimentSpecParseError, match=r"COVARIATES.*v0\.2.*not supported"):
        parse_experiment_spec(text)


def test_v0_2_accepts_v0_1_1_absolute_dose_assignment_syntax() -> None:
    text = POPULATION_SPEC.replace(
        "cohort nominal:\n  arms:",
        "cohort nominal:\n  grid dose:\n    D = [30, 100] mg\n\n  arms:",
    ).replace("      regimen = iv", "      regimen = iv\n      set dose tag iv to D")

    spec = parse_experiment_spec(text)

    assert spec.study.cohorts[0].arms[0].dose_assignments[0].symbol == "D"
    assert validate_experiment_spec(spec).ok


@pytest.mark.parametrize(
    ("needle", "replacement", "message"),
    [
        ("AGE:", "WT:", "Duplicate covariate name WT"),
        ("  Vc_pop = 10 L", "  CL_pop = 10 L", "Duplicate declaration for CL_pop"),
        ("  eta_F ~", "  eta_KA ~", "Duplicate random-effect name eta_KA"),
        ("  Vc = Vc_pop", "  CL = Vc_pop", "Duplicate declaration for CL"),
    ],
)
def test_parser_rejects_duplicate_population_names(
    needle: str, replacement: str, message: str
) -> None:
    with pytest.raises(ExperimentSpecParseError, match=message):
        parse_experiment_spec(POPULATION_SPEC.replace(needle, replacement, 1))


@pytest.mark.parametrize(
    "source",
    [
        "lambda x: x",
        "eval(CL_pop)",
        "exec(CL_pop)",
        "import os",
        "callable(CL_pop)",
        "danger(CL_pop)",
        "CL_pop.real",
    ],
)
def test_parser_rejects_executable_population_expression_syntax(source: str) -> None:
    text = POPULATION_SPEC.replace(
        "CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)",
        f"CL = {source}",
    )

    with pytest.raises(
        ExperimentSpecParseError,
        match="not supported|unsupported|callable-like|may contain",
    ):
        parse_experiment_spec(text)


def test_valid_v0_2_population_sketch_passes_static_validation() -> None:
    report = validate_experiment_spec(_valid_spec())

    assert report.ok
    assert report.issues == ()


@pytest.mark.parametrize(
    ("kind", "args", "message"),
    [
        (DistributionKind.NORMAL, {"mean": 0, "sd": 0}, "Normal sd"),
        (DistributionKind.LOGNORMAL, {"meanlog": 0, "sdlog": -1}, "LogNormal sdlog"),
        (DistributionKind.UNIFORM, {"low": 1, "high": 1}, "Uniform high"),
        (
            DistributionKind.CATEGORICAL,
            {"values": ("a", "b"), "probabilities": (1.0,)},
            "same length",
        ),
        (
            DistributionKind.CATEGORICAL,
            {"values": ("a", "b"), "probabilities": (0.2, 0.2)},
            "sum to 1",
        ),
    ],
)
def test_scalar_distribution_constraints_are_validated(
    kind: DistributionKind, args: dict[str, object], message: str
) -> None:
    effect = RandomEffectDecl(("eta",), DistributionDecl(kind, args))

    assert any(message in item for item in _messages(_with_random_effect(_valid_spec(), effect)))


@pytest.mark.parametrize(
    ("names", "mean", "covariance", "message"),
    [
        (("eta1", "eta2"), (0,), ((1, 0), (0, 1)), "mean dimension"),
        (("eta1", "eta2"), (0, 0), ((1, 0),), "square matrix"),
        (("eta1", "eta2"), (0, 0), ((1, 0.5), (0, 1)), "symmetric"),
        (("eta1", "eta2"), (0, 0), ((1, 2), (2, 1)), "positive semidefinite"),
        (("eta1",), (0,), ((1,),), "at least two"),
    ],
)
def test_mvnormal_shape_symmetry_and_psd_are_validated(
    names: tuple[str, ...],
    mean: tuple[float, ...],
    covariance: tuple[tuple[float, ...], ...],
    message: str,
) -> None:
    effect = RandomEffectDecl(
        names,
        DistributionDecl(
            DistributionKind.MVNORMAL,
            {"mean": mean, "covariance": covariance},
        ),
    )

    assert any(message in item for item in _messages(_with_random_effect(_valid_spec(), effect)))


def test_population_expression_names_and_functions_are_statically_restricted() -> None:
    spec = _valid_spec()
    unknown = PopulationParameterDecl(
        "CL", ExpressionDecl("CL_pop * MISSING", ("CL_pop", "MISSING"))
    )
    disallowed = PopulationParameterDecl(
        "Vc", ExpressionDecl("danger(Vc_pop)", ("danger", "Vc_pop"))
    )
    population = replace(spec.population, parameters=(unknown, disallowed))
    messages = _messages(replace(spec, population=population))

    assert any("unknown name(s): MISSING" in message for message in messages)
    assert any("disallowed function 'danger'" in message for message in messages)


def test_population_name_collisions_and_duplicate_etas_are_rejected() -> None:
    spec = _valid_spec()
    collision = replace(spec.population.theta[0], name="WT")
    duplicate_effect = RandomEffectDecl(
        ("eta_CL", "eta_CL"),
        DistributionDecl(
            DistributionKind.MVNORMAL,
            {"mean": (0, 0), "covariance": ((1, 0), (0, 1))},
        ),
    )
    population = replace(spec.population, theta=(collision,), random_effects=(duplicate_effect,))
    messages = _messages(replace(spec, population=population))

    assert any("collides with a covariate" in message for message in messages)
    assert any("Duplicate random-effect name 'eta_CL'" in message for message in messages)


def test_static_validator_version_gates_manually_constructed_population_ir() -> None:
    spec = replace(_valid_spec(), version="0.1.1")

    assert any("require .experimentspec VERSION: 0.2" in item for item in _messages(spec))


def test_static_validator_rejects_reserved_covariate_name_and_callable_theta() -> None:
    spec = _valid_spec()
    population = replace(spec.population, theta=(ThetaDecl("bad", lambda: 1),))
    messages = _messages(
        replace(
            spec,
            covariates=(CovariateDecl("__experiment_root__"),),
            population=population,
        )
    )

    assert any("__experiment_root__" in item and "reserved" in item for item in messages)
    assert any("cannot store a callable" in item for item in messages)


def test_model_bound_population_targets_known_two_comp_parameters() -> None:
    spec = _valid_spec()
    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.contract is not None
    assert {"CL", "Vc", "Q", "Vp", "ka"} <= set(report.contract.parameter_names)
    assert tuple(item.name for item in spec.population.parameters) == ("CL", "Vc")


def test_model_bound_population_accepts_parameter_subset() -> None:
    spec = _valid_spec()
    population = replace(spec.population, parameters=(spec.population.parameters[0],))

    report = validate_experiment_spec_model_bound(replace(spec, population=population))

    assert report.ok


def test_model_bound_population_rejects_unknown_parameter_target_with_contract_context() -> None:
    spec = _valid_spec()
    unknown = replace(spec.population.parameters[0], name="CLX")
    population = replace(spec.population, parameters=(unknown, *spec.population.parameters[1:]))

    messages = _bound_messages(replace(spec, population=population))

    assert any(
        "Population parameter target 'CLX'" in message
        and "core.models_py.models.two_comp_depot" in message
        and "make_model" in message
        and "extended" in message
        and "Available parameters include" in message
        for message in messages
    )


def test_model_bound_population_rejects_source_name_collision_with_model_parameter() -> None:
    spec = _valid_spec()
    collision = replace(spec.population.theta[0], name="CL")
    expression = replace(
        spec.population.parameters[0].expression,
        source="CL * (WT / 70 kg)^0.75 * exp(eta_CL)",
        referenced_names=("CL", "WT", "kg", "exp", "eta_CL"),
    )
    parameter = replace(spec.population.parameters[0], expression=expression)
    population = replace(
        spec.population,
        theta=(collision, *spec.population.theta[1:]),
        parameters=(parameter, *spec.population.parameters[1:]),
    )

    assert any(
        "collide with model parameter names" in message and "CL" in message
        for message in _bound_messages(replace(spec, population=population))
    )


def test_model_bound_population_requires_discoverable_parameter_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = "tests.fake_population_model_without_params"
    module = types.ModuleType(module_name)
    module.make_model = lambda: SimpleNamespace(
        name="NoParams",
        params=None,
        state_names=("Ac", "Ap", "Adep"),
        input_names=("u_c",),
        output_names=("Cp",),
    )
    monkeypatch.setitem(sys.modules, module_name, module)
    spec = replace(
        _valid_spec(),
        model=ModelRefDecl(module_name, "make_model", "extended"),
    )

    messages = _bound_messages(spec)

    assert any(
        "does not expose parameter names required for v0.2" in message for message in messages
    )


def test_population_static_error_prevents_model_import(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _valid_spec()
    invalid = PopulationParameterDecl(
        "CL",
        ExpressionDecl("CL_pop * MISSING", ("CL_pop", "MISSING")),
    )
    spec = replace(
        spec,
        model=ModelRefDecl("tests.must_not_import_population", "make_model", "extended"),
        population=replace(spec.population, parameters=(invalid,)),
    )
    imported: list[str] = []

    def fail_import(name: str):
        imported.append(name)
        raise AssertionError("model import should not occur")

    monkeypatch.setattr(
        "core.scenarios.experiment_specs.model_binding.importlib.import_module",
        fail_import,
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert imported == []
    assert any("MISSING" in issue.message for issue in report.static_report.errors)


@pytest.mark.parametrize("validate", [True, False])
def test_population_specs_without_sampling_are_rejected_before_lowering(validate: bool) -> None:
    with pytest.raises(PopulationMaterializationError, match="sampling"):
        lower_experiment_spec(_valid_spec(), validate=validate)


def test_population_specs_are_rejected_before_run_study(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("population experiment reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(PopulationMaterializationError, match="sampling"):
        run_experiment_spec(_valid_spec())


def test_deterministic_v0_2_without_population_can_lower_and_execute() -> None:
    spec = replace(_valid_spec(), covariates=(), population=None)

    lowered = lower_experiment_spec(spec)
    result = run_experiment_spec(spec)

    assert lowered.spec.version == "0.2"
    assert result.outcomes
