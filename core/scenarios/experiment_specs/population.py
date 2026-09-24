"""Trusted, reproducible population materialization for ``.experimentspec``."""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from .diagnostics import ExperimentSpecError, ExperimentSpecValidationError
from .expressions import (
    BinaryExpr,
    CallExpr,
    ExperimentSpecExpressionError,
    ExprNode,
    QuantityExpr,
    UnaryExpr,
    evaluate_scalar_expr,
    parse_expr,
)
from .ir import DistributionDecl, DistributionKind, ExperimentSpec, ExpressionDecl
from .model_binding import validate_experiment_spec_model_bound
from .model_resolution import resolve_experiment_model_factory


class PopulationMaterializationError(ExperimentSpecError):
    """Raised when a validated population declaration cannot be materialized."""


@dataclass(frozen=True)
class PopulationSubject:
    """One immutable materialized population subject."""

    subject_id: int
    covariates: Mapping[str, Any]
    random_effects: Mapping[str, float]
    parameter_overrides: Mapping[str, Any]
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "covariates", _freeze_mapping(self.covariates))
        object.__setattr__(self, "random_effects", _freeze_mapping(self.random_effects))
        object.__setattr__(self, "parameter_overrides", _freeze_mapping(self.parameter_overrides))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class PopulationMaterialization:
    """Immutable deterministic population draws and their provenance."""

    n: int
    seed: int
    subjects: tuple[PopulationSubject, ...]
    theta: Mapping[str, Any]
    provenance: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "subjects", tuple(self.subjects))
        object.__setattr__(self, "theta", _freeze_mapping(self.theta))
        object.__setattr__(self, "provenance", _freeze_mapping(self.provenance))


def materialize_population(
    spec: ExperimentSpec,
    *,
    validate: bool = True,
) -> PopulationMaterialization:
    """Materialize reproducible population subjects without executing simulations."""

    if validate:
        report = validate_experiment_spec_model_bound(spec)
        if not report.ok:
            raise ExperimentSpecValidationError(
                f"Experiment specification has {len(report.errors)} validation error(s).",
                diagnostics=report.errors,
            )
    population = spec.population
    if population is None:
        raise PopulationMaterializationError(
            "POPULATION declaration is required for materialization."
        )
    if population.sampling is None:
        raise PopulationMaterializationError(
            "POPULATION.sampling with explicit n and seed is required for materialization."
        )
    n = population.sampling.n
    seed = population.sampling.seed
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise PopulationMaterializationError("Population sampling n must be a positive integer.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise PopulationMaterializationError("Population sampling seed must be an integer.")

    np = importlib.import_module("numpy")
    ureg = importlib.import_module("core.ownSetting.units").ureg
    rng = np.random.default_rng(seed)
    theta = {item.name: _source_value(item.value, ureg) for item in population.theta}
    covariate_sources = {item.name: item for item in population.covariates}
    covariate_declarations = {item.name: item for item in spec.covariates}
    missing_required = tuple(
        item.name
        for item in spec.covariates
        if item.required and item.name not in covariate_sources and item.default is None
    )
    if missing_required:
        raise PopulationMaterializationError(
            "Required covariate(s) lack a fixed value or distribution: "
            + ", ".join(missing_required)
            + "."
        )

    covariate_draws = {
        name: _materialize_covariate(
            name,
            covariate_sources.get(name),
            declaration.default,
            declaration.unit,
            n,
            rng,
            ureg,
        )
        for name, declaration in covariate_declarations.items()
        if name in covariate_sources or declaration.default is not None
    }
    random_draws = _materialize_random_effects(population.random_effects, n, rng, np)
    target_base_values = _population_target_base_values(spec)
    subjects: list[PopulationSubject] = []
    for index in range(n):
        covariates = {name: values[index] for name, values in covariate_draws.items()}
        random_effects = {name: values[index] for name, values in random_draws.items()}
        environment = {**theta, **covariates, **random_effects}
        overrides = {
            parameter.name: _ensure_finite_value(
                _validate_population_parameter_override(
                    parameter.name,
                    _evaluate_expression(parameter.expression, environment, ureg, np),
                    target_base_values,
                    ureg,
                ),
                f"population parameter {parameter.name!r}",
            )
            for parameter in population.parameters
        }
        subject_id = index + 1
        subjects.append(
            PopulationSubject(
                subject_id=subject_id,
                covariates=covariates,
                random_effects=random_effects,
                parameter_overrides=overrides,
                metadata={"subject_id": subject_id, "population_seed": seed},
            )
        )

    return PopulationMaterialization(
        n=n,
        seed=seed,
        subjects=tuple(subjects),
        theta=theta,
        provenance={
            "version": spec.version,
            "n": n,
            "seed": seed,
            "theta_names": tuple(theta),
            "covariate_names": tuple(covariate_draws),
            "random_effect_names": tuple(random_draws),
            "parameter_targets": tuple(item.name for item in population.parameters),
            "parameter_expressions": MappingProxyType(
                {item.name: item.expression.source for item in population.parameters}
            ),
            "distribution_summaries": tuple(
                (tuple(item.names), item.distribution.kind.value, tuple(item.distribution.args))
                for item in population.random_effects
            ),
            "covariate_source_summaries": tuple(
                (
                    item.name,
                    "fixed" if item.distribution is None else item.distribution.kind.value,
                )
                for item in population.covariates
            ),
        },
    )


def _materialize_covariate(
    name: str,
    source: Any,
    default: Any,
    unit_text: str | None,
    n: int,
    rng: Any,
    ureg: Any,
) -> tuple[Any, ...]:
    if source is None:
        values = tuple(_source_value(default, ureg) for _ in range(n))
    elif source.distribution is not None:
        values = _sample_distribution(source.distribution, n, rng, ureg, allow_units=True)
    elif source.value is not None:
        values = tuple(_source_value(source.value, ureg) for _ in range(n))
    else:
        raise PopulationMaterializationError(
            f"Population covariate {name!r} has neither a fixed value nor a distribution."
        )
    if unit_text is None:
        return values
    unit = ureg.parse_units(unit_text)
    converted: list[Any] = []
    for value in values:
        try:
            if not hasattr(value, "to"):
                raise ValueError("value is unitless")
            converted.append(value.to(unit))
        except Exception as exc:
            raise PopulationMaterializationError(
                f"Population covariate {name!r} value {value!r} is not compatible with "
                f"declared unit {unit_text!r}."
            ) from exc
    return tuple(converted)


def _materialize_random_effects(
    declarations: tuple[Any, ...], n: int, rng: Any, np: Any
) -> dict[str, tuple[float, ...]]:
    draws: dict[str, tuple[float, ...]] = {}
    for declaration in declarations:
        distribution = declaration.distribution
        if distribution.kind == DistributionKind.MVNORMAL:
            try:
                mean = np.asarray(distribution.args["mean"], dtype=float)
                covariance = np.asarray(distribution.args["covariance"], dtype=float)
                dimension = len(declaration.names)
                if mean.shape != (dimension,) or covariance.shape != (dimension, dimension):
                    raise ValueError("MVNormal dimensions do not match declared names")
                if not np.isfinite(mean).all() or not np.isfinite(covariance).all():
                    raise ValueError("MVNormal values must be finite")
                if not np.allclose(covariance, covariance.T, atol=1e-12):
                    raise ValueError("MVNormal covariance must be symmetric")
                if np.linalg.eigvalsh(covariance).min() < -1e-12:
                    raise ValueError("MVNormal covariance must be positive semidefinite")
                matrix = rng.multivariate_normal(
                    mean=mean,
                    cov=covariance,
                    size=n,
                )
            except Exception as exc:
                raise PopulationMaterializationError(
                    f"Could not sample MVNormal random effects {declaration.names!r}."
                ) from exc
            for column, name in enumerate(declaration.names):
                draws[name] = tuple(float(value) for value in matrix[:, column])
            continue
        values = _sample_distribution(distribution, n, rng, None, allow_units=False)
        draws[declaration.names[0]] = tuple(_dimensionless_float(value) for value in values)
    return draws


def _sample_distribution(
    distribution: DistributionDecl,
    n: int,
    rng: Any,
    ureg: Any,
    *,
    allow_units: bool,
) -> tuple[Any, ...]:
    args = distribution.args
    try:
        if distribution.kind == DistributionKind.NORMAL:
            return _sample_location_scale(
                args["mean"], args["sd"], n, rng.normal, ureg, allow_units
            )
        if distribution.kind == DistributionKind.LOGNORMAL:
            sigma = _dimensionless_float(args["sdlog"])
            if sigma <= 0:
                raise PopulationMaterializationError("LogNormal sdlog must be positive.")
            values = rng.lognormal(
                mean=_dimensionless_float(args["meanlog"]),
                sigma=sigma,
                size=n,
            )
            return tuple(float(value) for value in values)
        if distribution.kind == DistributionKind.UNIFORM:
            return _sample_location_scale(
                args["low"], args["high"], n, rng.uniform, ureg, allow_units, bounds=True
            )
        if distribution.kind == DistributionKind.CATEGORICAL:
            values = tuple(args["values"])
            probabilities = tuple(float(value) for value in args["probabilities"])
            if (
                not values
                or len(values) != len(probabilities)
                or any(not math.isfinite(value) or value < 0 for value in probabilities)
                or not math.isclose(sum(probabilities), 1.0, abs_tol=1e-9)
            ):
                raise PopulationMaterializationError(
                    "Categorical values and probabilities are invalid."
                )
            indices = rng.choice(
                len(values),
                size=n,
                p=probabilities,
            )
            return tuple(_source_value(values[int(index)], ureg) for index in indices)
    except PopulationMaterializationError:
        raise
    except Exception as exc:
        raise PopulationMaterializationError(
            f"Could not sample distribution {distribution.kind.value}."
        ) from exc
    raise PopulationMaterializationError(
        f"Distribution {distribution.kind.value} is not supported for scalar sampling."
    )


def _sample_location_scale(
    first: Any,
    second: Any,
    n: int,
    sampler: Any,
    ureg: Any,
    allow_units: bool,
    *,
    bounds: bool = False,
) -> tuple[Any, ...]:
    left = _source_value(first, ureg)
    right = _source_value(second, ureg)
    if hasattr(left, "to") or hasattr(right, "to"):
        if not allow_units or not hasattr(left, "to") or not hasattr(right, "to"):
            raise PopulationMaterializationError("Unit-bearing distribution arguments are invalid.")
        unit = left.units
        left_magnitude = float(left.to(unit).magnitude)
        right_magnitude = float(right.to(unit).magnitude)
        if bounds and right_magnitude <= left_magnitude:
            raise PopulationMaterializationError("Uniform high must be greater than low.")
        if not bounds and right_magnitude <= 0:
            raise PopulationMaterializationError("Normal sd must be positive.")
        sampled = (
            sampler(left_magnitude, right_magnitude, size=n)
            if bounds
            else sampler(loc=left_magnitude, scale=right_magnitude, size=n)
        )
        return tuple(ureg.Quantity(float(value), unit) for value in sampled)
    left_magnitude = _dimensionless_float(left)
    right_magnitude = _dimensionless_float(right)
    if bounds and right_magnitude <= left_magnitude:
        raise PopulationMaterializationError("Uniform high must be greater than low.")
    if not bounds and right_magnitude <= 0:
        raise PopulationMaterializationError("Normal sd must be positive.")
    sampled = (
        sampler(left_magnitude, right_magnitude, size=n)
        if bounds
        else sampler(loc=left_magnitude, scale=right_magnitude, size=n)
    )
    return tuple(float(value) for value in sampled)


def _source_value(value: Any, ureg: Any) -> Any:
    if not isinstance(value, str) or ureg is None:
        return value
    try:
        quantity = ureg.Quantity(value)
        return float(quantity.magnitude) if bool(quantity.dimensionless) else quantity
    except Exception:
        return value


def _dimensionless_float(value: Any) -> float:
    if hasattr(value, "dimensionless") and not bool(value.dimensionless):
        raise PopulationMaterializationError(f"Expected a dimensionless value, got {value!r}.")
    try:
        numeric = float(getattr(value, "magnitude", value))
        if not math.isfinite(numeric):
            raise ValueError("value is not finite")
        return numeric
    except Exception as exc:
        raise PopulationMaterializationError(
            f"Expected a finite dimensionless numeric value, got {value!r}."
        ) from exc


def _ensure_finite_value(value: Any, label: str) -> Any:
    magnitude = getattr(value, "magnitude", value)
    try:
        if not math.isfinite(float(magnitude)):
            raise ValueError("value is not finite")
    except Exception as exc:
        raise PopulationMaterializationError(f"Materialized {label} must be finite.") from exc
    return value


def _population_target_base_values(spec: ExperimentSpec) -> Mapping[str, Any]:
    population = spec.population
    if population is None:
        return MappingProxyType({})
    try:
        factory, _resolution = resolve_experiment_model_factory(spec)
        model = factory()
        params = getattr(model, "params", None)
    except Exception as exc:
        raise PopulationMaterializationError(
            f"Could not resolve nominal model parameters for population expressions: {exc}"
        ) from exc
    values: dict[str, Any] = {}
    for parameter in population.parameters:
        if params is None or not hasattr(params, parameter.name):
            raise PopulationMaterializationError(
                f"Population parameter target {parameter.name!r} could not be resolved "
                "to a nominal model parameter value."
            )
        values[parameter.name] = getattr(params, parameter.name)
    return MappingProxyType(values)


def _validate_population_parameter_override(
    parameter_name: str,
    value: Any,
    target_base_values: Mapping[str, Any],
    ureg: Any,
) -> Any:
    if parameter_name not in target_base_values:
        raise PopulationMaterializationError(
            f"Population parameter target {parameter_name!r} could not be resolved "
            "to a nominal model parameter value."
        )
    target = target_base_values[parameter_name]
    if hasattr(target, "to"):
        target_unit = target.units
        if hasattr(value, "to"):
            try:
                return value.to(target_unit)
            except Exception as exc:
                raise PopulationMaterializationError(
                    f"Population parameter {parameter_name!r} expression result "
                    f"{value!r} is not compatible with target unit {target_unit!r}."
                ) from exc
        try:
            numeric = _dimensionless_float(value)
        except PopulationMaterializationError as exc:
            raise PopulationMaterializationError(
                f"Population parameter {parameter_name!r} expression result "
                f"{value!r} cannot be interpreted as a magnitude in target unit "
                f"{target_unit!r}."
            ) from exc
        return ureg.Quantity(numeric, target_unit)
    if hasattr(value, "to"):
        if not bool(getattr(value, "dimensionless", False)):
            raise PopulationMaterializationError(
                f"Population parameter {parameter_name!r} is dimensionless/numeric, "
                f"but expression result {value!r} carries non-dimensionless units."
            )
        return _dimensionless_float(value)
    return value


def _evaluate_expression(
    expression: ExpressionDecl, environment: Mapping[str, Any], ureg: Any, _np: Any
) -> Any:
    source = expression.source.replace("^", "**")
    try:
        expr = parse_expr(source)
        unit_namespace = _unit_namespace_for_expression(expr, ureg)
        return evaluate_scalar_expr(expr, environment, unit_namespace=unit_namespace)
    except ExperimentSpecExpressionError as exc:
        raise PopulationMaterializationError(
            f"Could not evaluate population expression {expression.source!r}: {exc}"
        ) from exc


def _unit_namespace_for_expression(expr: ExprNode, ureg: Any) -> Mapping[str, Any]:
    units: dict[str, Any] = {}

    def visit(node: ExprNode) -> None:
        if isinstance(node, QuantityExpr):
            if node.unit not in units:
                units[node.unit] = _parse_population_expression_unit(node.unit, ureg)
            return
        if isinstance(node, UnaryExpr):
            visit(node.operand)
            return
        if isinstance(node, BinaryExpr):
            visit(node.left)
            visit(node.right)
            return
        if isinstance(node, CallExpr):
            for arg in node.args:
                visit(arg)
            return

    visit(expr)
    return MappingProxyType(units)


def _parse_population_expression_unit(unit_text: str, ureg: Any) -> Any:
    try:
        return ureg.parse_units(unit_text)
    except Exception as exc:
        raise ExperimentSpecExpressionError(
            f"population expression quantity unit {unit_text!r} is not recognized"
        ) from exc


def _freeze_mapping(value: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType({key: _freeze_value(item) for key, item in value.items()})


def _freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return _freeze_mapping(value)
    if isinstance(value, tuple | list):
        return tuple(_freeze_value(item) for item in value)
    return value


__all__ = [
    "PopulationMaterialization",
    "PopulationMaterializationError",
    "PopulationSubject",
    "materialize_population",
]
