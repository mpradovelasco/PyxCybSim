from __future__ import annotations

import inspect
import sys
from dataclasses import replace
from types import MappingProxyType, SimpleNamespace

import pytest

import core.scenarios.experiment_specs.population as population_module
from core.scenarios.experiment_specs import (
    DistributionDecl,
    DistributionKind,
    ExperimentSpecExecutionError,
    ExpressionDecl,
    ModelRefDecl,
    PopulationDecl,
    PopulationMaterialization,
    PopulationMaterializationError,
    PopulationParameterDecl,
    PopulationSubject,
    RandomEffectDecl,
    ThetaDecl,
    lower_experiment_spec,
    materialize_population,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
)

pytestmark = pytest.mark.sandbox


MATERIALIZATION_SPEC = """\
EXPERIMENT: TwoCompDepotPopulationMaterialization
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
end = 4 h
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

POPULATION:
sampling:
  n = 4
  seed = 12345

theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

covariates:
  WT ~ Normal(mean = 70 kg, sd = 10 kg)
  AGE = 50 year

random_effects:
  eta_CL, eta_Vc ~ MVNormal(
    mean = [0, 0],
    covariance = [[0.04, 0.01],
                  [0.01, 0.09]]
  )

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
  Vc = Vc_pop * (WT / 70 kg)^1.0 * exp(eta_Vc)
"""


def _spec():
    return parse_experiment_spec(MATERIALIZATION_SPEC)


def _snapshot(materialization: PopulationMaterialization) -> tuple[tuple[float, ...], ...]:
    return tuple(
        (
            float(subject.covariates["WT"].to("kg").magnitude),
            subject.random_effects["eta_CL"],
            subject.random_effects["eta_Vc"],
            float(subject.parameter_overrides["CL"].to("L/h").magnitude),
            float(subject.parameter_overrides["Vc"].to("L").magnitude),
        )
        for subject in materialization.subjects
    )


def test_population_decl_preserves_phase_one_positional_field_order() -> None:
    theta = (ThetaDecl("CL_pop", "1 L/h"),)
    effects = (
        RandomEffectDecl(
            ("eta_CL",), DistributionDecl(DistributionKind.NORMAL, {"mean": 0, "sd": 1})
        ),
    )
    parameters = (PopulationParameterDecl("CL", ExpressionDecl("CL_pop")),)

    population = PopulationDecl(theta, effects, parameters)

    assert population.theta == theta
    assert population.random_effects == effects
    assert population.parameters == parameters
    assert population.sampling is None
    assert population.covariates == ()


def test_population_sampling_and_covariate_sources_parse_in_order() -> None:
    population = _spec().population

    assert population is not None
    assert population.sampling.n == 4
    assert population.sampling.seed == 12345
    assert tuple(item.name for item in population.covariates) == ("WT", "AGE")
    assert population.covariates[0].distribution.args == {"mean": "70 kg", "sd": "10 kg"}
    assert population.covariates[1].value == "50 year"
    assert validate_experiment_spec(_spec()).ok


@pytest.mark.parametrize(
    ("needle", "replacement", "message"),
    [
        ("  n = 4", "  n = 0", "positive integer"),
        ("  seed = 12345", "  seed = no_seed", "Expected an integer"),
    ],
)
def test_population_sampling_rejects_invalid_values(
    needle: str, replacement: str, message: str
) -> None:
    text = MATERIALIZATION_SPEC.replace(needle, replacement)

    if "no_seed" in replacement:
        with pytest.raises(Exception, match=message):
            parse_experiment_spec(text)
    else:
        report = validate_experiment_spec(parse_experiment_spec(text))
        assert any(message in issue.message for issue in report.errors)


def test_materialization_is_reproducible_and_subject_order_is_stable() -> None:
    first = materialize_population(_spec())
    second = materialize_population(_spec())
    changed = materialize_population(
        replace(
            _spec(),
            population=replace(
                _spec().population,
                sampling=replace(_spec().population.sampling, seed=54321),
            ),
        )
    )

    assert _snapshot(first) == _snapshot(second)
    assert _snapshot(first) != _snapshot(changed)
    assert tuple(subject.subject_id for subject in first.subjects) == (1, 2, 3, 4)
    assert all(subject.metadata["population_seed"] == 12345 for subject in first.subjects)


def test_materialization_preserves_units_fixed_covariates_and_correlated_eta_names() -> None:
    materialization = materialize_population(_spec())

    assert tuple(materialization.subjects[0].random_effects) == ("eta_CL", "eta_Vc")
    assert all(subject.covariates["WT"].check("[mass]") for subject in materialization.subjects)
    assert all(
        subject.covariates["AGE"].to("year").magnitude == 50 for subject in materialization.subjects
    )
    assert all(
        subject.parameter_overrides["CL"].check("[volume] / [time]")
        for subject in materialization.subjects
    )
    assert all(
        subject.parameter_overrides["Vc"].check("[volume]") for subject in materialization.subjects
    )


def test_categorical_covariate_sampling_is_reproducible() -> None:
    text = MATERIALIZATION_SPEC.replace(
        "AGE = 50 year",
        "AGE ~ Categorical(values = [40 year, 60 year], probabilities = [0.25, 0.75])",
    )

    first = materialize_population(parse_experiment_spec(text))
    second = materialize_population(parse_experiment_spec(text))

    assert tuple(subject.covariates["AGE"] for subject in first.subjects) == tuple(
        subject.covariates["AGE"] for subject in second.subjects
    )


def test_lognormal_and_uniform_covariate_sampling_is_supported() -> None:
    text = MATERIALIZATION_SPEC.replace(
        """\
AGE:
  unit = year
  required = false
""",
        """\
AGE:
  unit = year
  required = false

BIO:
  required = false

SCORE:
  required = false
""",
    ).replace(
        "  AGE = 50 year",
        """\
  AGE = 50 year
  BIO ~ LogNormal(meanlog = 0, sdlog = 0.1)
  SCORE ~ Uniform(low = 2, high = 5)""",
    )

    materialization = materialize_population(parse_experiment_spec(text))

    assert all(subject.covariates["BIO"] > 0 for subject in materialization.subjects)
    assert all(2 <= subject.covariates["SCORE"] < 5 for subject in materialization.subjects)


def test_required_covariate_without_source_is_rejected_by_materialization() -> None:
    text = MATERIALIZATION_SPEC.replace("  WT ~ Normal(mean = 70 kg, sd = 10 kg)\n", "")

    with pytest.raises(PopulationMaterializationError, match="Required covariate.*WT"):
        materialize_population(parse_experiment_spec(text))


def test_incompatible_covariate_units_are_rejected() -> None:
    text = MATERIALIZATION_SPEC.replace("70 kg, sd = 10 kg", "70 h, sd = 10 h")

    with pytest.raises(PopulationMaterializationError, match="WT.*not compatible"):
        materialize_population(parse_experiment_spec(text))


@pytest.mark.parametrize(
    "expression",
    [
        "CL_pop.real",
        "CL_pop[0]",
        "danger(CL_pop)",
    ],
)
def test_safe_expression_evaluator_rejects_unsupported_syntax_when_validation_is_bypassed(
    expression: str,
) -> None:
    spec = _spec()
    parameter = replace(
        spec.population.parameters[0],
        expression=ExpressionDecl(expression, ()),
    )
    population = replace(
        spec.population,
        parameters=(parameter, *spec.population.parameters[1:]),
    )

    with pytest.raises(PopulationMaterializationError, match="unsupported|not allowed"):
        materialize_population(replace(spec, population=population), validate=False)


def test_safe_expression_evaluator_supports_all_approved_functions() -> None:
    spec = _spec()
    parameter = replace(
        spec.population.parameters[0],
        expression=ExpressionDecl(
            "CL_pop * max(0.5, min(2, clip(exp(log(sqrt(4))), 0.5, 2)))",
            ("CL_pop", "max", "min", "clip", "exp", "log", "sqrt"),
        ),
    )
    population = replace(spec.population, parameters=(parameter,))

    materialization = materialize_population(replace(spec, population=population))

    assert all(
        subject.parameter_overrides["CL"].to("L/h").magnitude == pytest.approx(2.4)
        for subject in materialization.subjects
    )


def test_population_expression_converts_compatible_result_to_target_unit() -> None:
    spec = _spec()
    parameter = replace(
        spec.population.parameters[0],
        expression=ExpressionDecl("1200 mL/h", ()),
    )
    population = replace(spec.population, parameters=(parameter,))

    materialization = materialize_population(replace(spec, population=population))

    assert all(
        subject.parameter_overrides["CL"].to("L/h").magnitude == pytest.approx(1.2)
        for subject in materialization.subjects
    )


def test_population_numeric_expression_for_unit_target_uses_target_unit() -> None:
    spec = _spec()
    parameter = replace(
        spec.population.parameters[0],
        expression=ExpressionDecl("1.5", ()),
    )
    population = replace(spec.population, parameters=(parameter,))

    materialization = materialize_population(replace(spec, population=population))

    assert all(
        subject.parameter_overrides["CL"].to("L/h").magnitude == pytest.approx(1.5)
        for subject in materialization.subjects
    )


@pytest.mark.parametrize(
    ("target", "expression", "message"),
    [
        ("CL", "70 kg", "not compatible"),
        ("Vc", "1 mg/L", "not compatible"),
        ("CL", "exp(WT)", "dimensionless"),
        ("CL", "min(1 kg, 2 L)", "incompatible"),
        ("CL", "clip(1 kg, 0 L, 2 L)", "incompatible"),
    ],
)
def test_population_expression_rejects_dimensionally_invalid_results(
    target: str,
    expression: str,
    message: str,
) -> None:
    spec = _spec()
    index = 0 if target == "CL" else 1
    parameter = replace(
        spec.population.parameters[index],
        expression=ExpressionDecl(expression, ()),
    )
    parameters = list(spec.population.parameters)
    parameters[index] = parameter
    population = replace(spec.population, parameters=tuple(parameters))

    with pytest.raises(PopulationMaterializationError, match=message):
        materialize_population(replace(spec, population=population), validate=False)


def test_population_expression_rejects_unknown_target_when_validation_is_bypassed() -> None:
    spec = _spec()
    parameter = replace(spec.population.parameters[0], name="UNKNOWN")
    population = replace(spec.population, parameters=(parameter,))

    with pytest.raises(PopulationMaterializationError, match="UNKNOWN.*nominal"):
        materialize_population(replace(spec, population=population), validate=False)


def test_population_expression_rejects_unit_result_for_dimensionless_target(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = "tests.fake_dimensionless_population_model"
    module = SimpleNamespace(
        make_model=lambda: SimpleNamespace(params=SimpleNamespace(F=1.0)),
    )
    monkeypatch.setitem(sys.modules, module_name, module)
    spec = _spec()
    population = replace(
        spec.population,
        parameters=(PopulationParameterDecl("F", ExpressionDecl("1 kg", ())),),
    )

    with pytest.raises(PopulationMaterializationError, match="dimensionless|numeric"):
        materialize_population(
            replace(
                spec,
                model=ModelRefDecl(module_name, "make_model", "extended"),
                population=population,
            ),
            validate=False,
        )


def test_population_expression_evaluator_uses_experiment_expression_interpreter() -> None:
    source = inspect.getsource(population_module)

    assert "ast.parse" not in source
    assert "eval(" not in source
    assert "exec(" not in source
    assert "evaluate_scalar_expr" in source


def test_materialized_subjects_and_provenance_are_immutable_snapshots() -> None:
    spec = _spec()
    materialization = materialize_population(spec)
    subject = materialization.subjects[0]

    assert isinstance(subject, PopulationSubject)
    assert isinstance(subject.covariates, MappingProxyType)
    assert isinstance(subject.random_effects, MappingProxyType)
    assert isinstance(subject.parameter_overrides, MappingProxyType)
    assert isinstance(materialization.provenance, MappingProxyType)
    assert materialization.provenance["seed"] == 12345
    assert materialization.provenance["parameter_targets"] == ("CL", "Vc")
    assert materialization.provenance["covariate_source_summaries"] == (
        ("WT", "Normal"),
        ("AGE", "fixed"),
    )
    assert spec.population.covariates[0].distribution.args["mean"] == "70 kg"
    with pytest.raises(TypeError):
        subject.parameter_overrides["CL"] = 0  # type: ignore[index]


def test_lowering_attaches_population_materialization_without_executing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("population lowering reached execution")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    lowered = lower_experiment_spec(_spec())

    assert lowered.population_materialization is not None
    assert lowered.population_materialization.n == 4
    assert lowered.provenance["population_materialized"] is True


def test_lowering_validate_false_still_rejects_impossible_materialization() -> None:
    spec = _spec()
    population = replace(spec.population, sampling=None)

    with pytest.raises(PopulationMaterializationError, match="sampling"):
        lower_experiment_spec(replace(spec, population=population), validate=False)


def test_population_execution_reaches_existing_run_study_after_successful_lowering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reached = False

    def forbidden(*args, **kwargs):
        nonlocal reached
        reached = True
        raise AssertionError("population experiment reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(ExperimentSpecExecutionError, match="run_study"):
        run_experiment_spec(_spec())
    assert reached is True
