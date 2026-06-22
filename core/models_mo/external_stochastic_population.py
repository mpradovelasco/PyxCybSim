"""Backend-neutral stochastic external population materialization."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from math import exp, isfinite, log
from pathlib import Path
import random
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from .external_adapter import ExternalVariableRef
from .external_population import ExternalCovariateSpec
from .external_runner import ExternalCaseSpec
from .om_runtime import OMSimulationRequest, OMVariableRequest


RandomVariableKind = Literal["fixed", "normal", "lognormal", "uniform", "categorical"]
RuleKind = Literal["fixed", "direct", "multiply", "affine"]


class ExternalStochasticPopulationError(ValueError):
    """Raised when stochastic external population materialization fails."""


@dataclass(frozen=True)
class ExternalPopulationSamplingSpec:
    """Sampling policy for backend-neutral stochastic external populations."""

    n_subjects: int
    seed: int
    subject_id_prefix: str | None = None
    subject_ids: Sequence[str] = ()
    policy_version: str = "phase24"

    def __post_init__(self) -> None:
        if isinstance(self.n_subjects, bool) or int(self.n_subjects) < 1:
            raise ExternalStochasticPopulationError("n_subjects must be a positive integer.")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ExternalStochasticPopulationError("seed must be an integer.")
        subject_ids = tuple(str(item) for item in self.subject_ids)
        if subject_ids and len(subject_ids) != int(self.n_subjects):
            raise ExternalStochasticPopulationError("subject_ids length must match n_subjects.")
        _validate_unique(subject_ids, "subject_id")
        if any(not item.strip() for item in subject_ids):
            raise ExternalStochasticPopulationError("subject_ids must be non-empty.")
        object.__setattr__(self, "n_subjects", int(self.n_subjects))
        object.__setattr__(self, "subject_ids", subject_ids)


@dataclass(frozen=True)
class ExternalRandomVariable:
    """Declarative random variable for stochastic external populations."""

    name: str
    kind: RandomVariableKind
    parameters: Mapping[str, Any] = field(default_factory=dict)
    unit: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        name = str(self.name).strip()
        if not name:
            raise ExternalStochasticPopulationError("ExternalRandomVariable.name must be non-empty.")
        if self.kind not in {"fixed", "normal", "lognormal", "uniform", "categorical"}:
            raise ExternalStochasticPopulationError(f"Unknown random variable kind: {self.kind!r}.")
        params = dict(self.parameters)
        _validate_random_variable(self.kind, params, name=name)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "parameters", MappingProxyType(params))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalParameterRule:
    """Safe materialization rule for one parameter override."""

    target: str
    kind: RuleKind = "direct"
    source: str | None = None
    value: Any = None
    factor: float = 1.0
    offset: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_rule(self, label="parameter")


@dataclass(frozen=True)
class ExternalStartValueRule:
    """Safe materialization rule for one start-value override."""

    target: str
    kind: RuleKind = "direct"
    source: str | None = None
    value: Any = None
    factor: float = 1.0
    offset: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_rule(self, label="start-value")


@dataclass(frozen=True)
class ExternalPopulationSubject:
    """One materialized stochastic external population subject."""

    population_id: str
    subject_id: str
    subject_index: int
    subject_seed: int
    covariates: Mapping[str, Any]
    sampled_variables: Mapping[str, Any]
    parameter_overrides: Mapping[str, Any]
    start_value_overrides: Mapping[str, Any]
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "covariates", MappingProxyType(dict(self.covariates)))
        object.__setattr__(self, "sampled_variables", MappingProxyType(dict(self.sampled_variables)))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPopulationCase:
    """Backend-neutral materialized case row before external request mapping."""

    population_id: str
    subject_id: str
    subject_index: int
    subject_seed: int
    case_id: str
    covariates: Mapping[str, Any]
    sampled_variables: Mapping[str, Any]
    parameter_overrides: Mapping[str, Any]
    start_value_overrides: Mapping[str, Any]
    start_time: float
    stop_time: float
    output_interval: float | None = None
    output_times: tuple[float, ...] | None = None
    number_of_intervals: int | None = None
    requested_outputs: tuple[str | ExternalVariableRef, ...] = ()
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "covariates", MappingProxyType(dict(self.covariates)))
        object.__setattr__(self, "sampled_variables", MappingProxyType(dict(self.sampled_variables)))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPopulationMaterialization:
    """Immutable stochastic external population materialization."""

    population_id: str
    seed: int
    subjects: tuple[ExternalPopulationSubject, ...]
    cases: tuple[ExternalPopulationCase, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "subjects", tuple(self.subjects))
        object.__setattr__(self, "cases", tuple(self.cases))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    def case_table_records(self) -> tuple[Mapping[str, Any], ...]:
        """Return JSON-friendly subject/case table records."""
        return tuple(
            MappingProxyType(
                {
                    "population_id": case.population_id,
                    "subject_id": case.subject_id,
                    "subject_index": case.subject_index,
                    "subject_seed": case.subject_seed,
                    "case_id": case.case_id,
                    "covariates": dict(case.covariates),
                    "sampled_variables": dict(case.sampled_variables),
                    "parameter_overrides": dict(case.parameter_overrides),
                    "start_value_overrides": dict(case.start_value_overrides),
                    "metadata": dict(case.metadata),
                    "provenance": dict(case.provenance),
                }
            )
            for case in self.cases
        )


@dataclass(frozen=True)
class ExternalStochasticPopulationSpec:
    """Backend-neutral stochastic external population declaration."""

    population_id: str
    sampling: ExternalPopulationSamplingSpec
    covariates: Sequence[ExternalCovariateSpec] = ()
    covariate_values: Mapping[str, Any] = field(default_factory=dict)
    covariate_table: Sequence[Mapping[str, Any]] = ()
    random_variables: Sequence[ExternalRandomVariable] = ()
    parameter_rules: Sequence[ExternalParameterRule] = ()
    start_value_rules: Sequence[ExternalStartValueRule] = ()
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    number_of_intervals: int | None = None
    requested_outputs: Sequence[str | ExternalVariableRef] = ()
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        population_id = str(self.population_id).strip()
        if not population_id:
            raise ExternalStochasticPopulationError("population_id must be non-empty.")
        if not isinstance(self.sampling, ExternalPopulationSamplingSpec):
            raise TypeError("sampling must be an ExternalPopulationSamplingSpec.")
        start_time = float(self.start_time)
        stop_time = float(self.stop_time)
        if not isfinite(start_time) or not isfinite(stop_time) or stop_time < start_time:
            raise ExternalStochasticPopulationError("start_time/stop_time must be finite and ordered.")
        grid_count = sum(
            value is not None
            for value in (self.output_interval, self.output_times, self.number_of_intervals)
        )
        if grid_count > 1:
            raise ExternalStochasticPopulationError(
                "Provide at most one of output_interval, output_times, or number_of_intervals."
            )
        covariates = tuple(self.covariates)
        random_variables = tuple(self.random_variables)
        parameter_rules = tuple(self.parameter_rules)
        start_value_rules = tuple(self.start_value_rules)
        _validate_unique((item.name for item in covariates), "covariate")
        _validate_unique((item.name for item in random_variables), "random variable")
        _validate_unique((item.target for item in parameter_rules), "parameter rule target")
        _validate_unique((item.target for item in start_value_rules), "start-value rule target")
        covariate_table = tuple(MappingProxyType(dict(row)) for row in self.covariate_table)
        if covariate_table and len(covariate_table) != self.sampling.n_subjects:
            raise ExternalStochasticPopulationError("covariate_table length must match n_subjects.")
        object.__setattr__(self, "population_id", population_id)
        object.__setattr__(self, "covariates", covariates)
        object.__setattr__(self, "covariate_values", MappingProxyType(dict(self.covariate_values)))
        object.__setattr__(self, "covariate_table", covariate_table)
        object.__setattr__(self, "random_variables", random_variables)
        object.__setattr__(self, "parameter_rules", parameter_rules)
        object.__setattr__(self, "start_value_rules", start_value_rules)
        object.__setattr__(self, "start_time", start_time)
        object.__setattr__(self, "stop_time", stop_time)
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        if self.number_of_intervals is not None:
            object.__setattr__(self, "number_of_intervals", int(self.number_of_intervals))
        object.__setattr__(self, "requested_outputs", tuple(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def materialize_external_stochastic_population(
    spec: ExternalStochasticPopulationSpec,
) -> ExternalPopulationMaterialization:
    """Materialize stochastic external subjects and case rows without execution."""
    if not isinstance(spec, ExternalStochasticPopulationSpec):
        raise TypeError("spec must be an ExternalStochasticPopulationSpec.")
    subjects: list[ExternalPopulationSubject] = []
    cases: list[ExternalPopulationCase] = []
    subject_ids = _subject_ids(spec)
    covariate_specs = {covariate.name: covariate for covariate in spec.covariates}
    for index, subject_id in enumerate(subject_ids, start=1):
        subject_seed = _stable_seed(spec.sampling.seed, spec.population_id, index, "subject")
        covariates = _covariates_for_subject(spec, index=index, covariate_specs=covariate_specs)
        sampled = {
            variable.name: _draw_random_variable(
                variable,
                seed=_stable_seed(spec.sampling.seed, spec.population_id, index, variable.name),
            )
            for variable in spec.random_variables
        }
        environment = {**covariates, **sampled}
        parameter_overrides = _materialize_rules(spec.parameter_rules, environment, label="parameter")
        start_value_overrides = _materialize_rules(spec.start_value_rules, environment, label="start-value")
        case_id = f"{subject_id}__case-001"
        metadata = _metadata_for_case(
            spec,
            subject_id=subject_id,
            subject_index=index,
            subject_seed=subject_seed,
            case_id=case_id,
            covariates=covariates,
            sampled=sampled,
            parameter_overrides=parameter_overrides,
            start_value_overrides=start_value_overrides,
        )
        provenance = {
            **dict(spec.provenance),
            "population_id": spec.population_id,
            "population_seed": spec.sampling.seed,
            "sampling_policy_version": spec.sampling.policy_version,
            "subject_id": subject_id,
            "subject_index": index,
            "subject_seed": subject_seed,
            "case_id": case_id,
            "random_stream_policy": "sha256(population_seed,population_id,subject_index,variable_name)",
            "materialization_phase": "phase24",
        }
        subject = ExternalPopulationSubject(
            population_id=spec.population_id,
            subject_id=subject_id,
            subject_index=index,
            subject_seed=subject_seed,
            covariates=covariates,
            sampled_variables=sampled,
            parameter_overrides=parameter_overrides,
            start_value_overrides=start_value_overrides,
            metadata=metadata,
            provenance=provenance,
        )
        case = ExternalPopulationCase(
            population_id=spec.population_id,
            subject_id=subject_id,
            subject_index=index,
            subject_seed=subject_seed,
            case_id=case_id,
            covariates=covariates,
            sampled_variables=sampled,
            parameter_overrides=parameter_overrides,
            start_value_overrides=start_value_overrides,
            start_time=spec.start_time,
            stop_time=spec.stop_time,
            output_interval=spec.output_interval,
            output_times=spec.output_times,
            number_of_intervals=spec.number_of_intervals,
            requested_outputs=spec.requested_outputs,
            backend_options=spec.backend_options,
            metadata=metadata,
            provenance=provenance,
        )
        subjects.append(subject)
        cases.append(case)
    return ExternalPopulationMaterialization(
        population_id=spec.population_id,
        seed=spec.sampling.seed,
        subjects=tuple(subjects),
        cases=tuple(cases),
        metadata=spec.metadata,
        provenance={
            **dict(spec.provenance),
            "population_id": spec.population_id,
            "population_seed": spec.sampling.seed,
            "n_subjects": spec.sampling.n_subjects,
            "sampling_policy_version": spec.sampling.policy_version,
            "materialization_phase": "phase24",
        },
    )


def external_population_case_to_fmu_case(
    case: ExternalPopulationCase,
    *,
    fmu_path: str | Path,
    require_exists: bool = True,
) -> ExternalCaseSpec:
    """Map one materialized case to an FMU-oriented external case spec."""
    return ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id=case.case_id,
        label=case.case_id,
        start_time=case.start_time,
        stop_time=case.stop_time,
        output_interval=case.output_interval,
        output_times=case.output_times,
        requested_outputs=case.requested_outputs,
        parameter_overrides=case.parameter_overrides,
        start_value_overrides=case.start_value_overrides,
        backend_options=case.backend_options,
        case_metadata=case.metadata,
        provenance=case.provenance,
        require_exists=require_exists,
    )


def external_population_case_to_om_request(
    case: ExternalPopulationCase,
    *,
    model_class: str,
    variables: Sequence[OMVariableRequest | str],
    time_unit: str | None = None,
    use_modelica_default_units: bool = False,
    working_directory: str | Path | None = None,
    result_prefix: str | None = None,
    cybsim_package: str | Path | None = None,
    load_cybsim: bool = True,
    require_class_exists: bool = True,
    query_variable_metadata: bool = False,
) -> OMSimulationRequest:
    """Map one materialized case to one direct OM request without execution."""
    grid_count = sum(
        value is not None
        for value in (case.output_times, case.number_of_intervals, case.output_interval)
    )
    if grid_count != 1:
        raise ExternalStochasticPopulationError(
            "OM request mapping requires exactly one output grid on the materialized case."
        )
    return OMSimulationRequest(
        model_class=model_class,
        variables=variables,
        start_time=case.start_time,
        stop_time=case.stop_time,
        output_times=case.output_times,
        number_of_intervals=case.number_of_intervals,
        output_interval=case.output_interval,
        time_unit=time_unit,
        use_modelica_default_units=use_modelica_default_units,
        parameter_overrides=case.parameter_overrides,
        start_value_overrides=case.start_value_overrides,
        simulation_options=case.backend_options,
        working_directory=working_directory,
        result_prefix=result_prefix,
        cybsim_package=cybsim_package,
        load_cybsim=load_cybsim,
        require_class_exists=require_class_exists,
        query_variable_metadata=query_variable_metadata,
        metadata=case.metadata,
        provenance=case.provenance,
        label=case.case_id,
    )


def _validate_random_variable(kind: str, params: Mapping[str, Any], *, name: str) -> None:
    if kind == "fixed":
        if "value" not in params:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} requires parameter 'value'.")
        return
    if kind == "normal":
        _require_finite(params, "mean", name=name)
        sd = _require_finite(params, "sd", name=name)
        if sd < 0:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} sd must be non-negative.")
        return
    if kind == "lognormal":
        median = _require_finite(params, "median", name=name)
        sigma = _require_finite(params, "sigma", name=name)
        if median <= 0:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} median must be positive.")
        if sigma < 0:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} sigma must be non-negative.")
        return
    if kind == "uniform":
        low = _require_finite(params, "low", name=name)
        high = _require_finite(params, "high", name=name)
        if high <= low:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} requires high > low.")
        return
    if kind == "categorical":
        categories = tuple(params.get("categories", ()))
        probabilities = tuple(params.get("probabilities", ()))
        if not categories:
            raise ExternalStochasticPopulationError(f"Random variable {name!r} categories must be non-empty.")
        if probabilities and len(probabilities) != len(categories):
            raise ExternalStochasticPopulationError(
                f"Random variable {name!r} probabilities length must match categories."
            )
        if probabilities:
            probs = tuple(float(item) for item in probabilities)
            if any((not isfinite(item)) or item < 0 for item in probs):
                raise ExternalStochasticPopulationError(
                    f"Random variable {name!r} probabilities must be finite and non-negative."
                )
            if sum(probs) <= 0:
                raise ExternalStochasticPopulationError(
                    f"Random variable {name!r} probabilities sum must be positive."
                )


def _require_finite(params: Mapping[str, Any], key: str, *, name: str) -> float:
    if key not in params:
        raise ExternalStochasticPopulationError(f"Random variable {name!r} requires parameter {key!r}.")
    value = float(params[key])
    if not isfinite(value):
        raise ExternalStochasticPopulationError(f"Random variable {name!r} parameter {key!r} must be finite.")
    return value


def _validate_rule(rule: ExternalParameterRule | ExternalStartValueRule, *, label: str) -> None:
    target = str(rule.target).strip()
    if not target:
        raise ExternalStochasticPopulationError(f"{label} rule target must be non-empty.")
    if rule.kind not in {"fixed", "direct", "multiply", "affine"}:
        raise ExternalStochasticPopulationError(f"Unknown {label} rule kind: {rule.kind!r}.")
    if rule.kind == "fixed":
        if rule.source is not None:
            raise ExternalStochasticPopulationError(f"Fixed {label} rule must not set source.")
    elif not rule.source or not str(rule.source).strip():
        raise ExternalStochasticPopulationError(f"{label} rule {target!r} requires a source.")
    if rule.kind in {"multiply", "affine"}:
        if not isfinite(float(rule.factor)) or not isfinite(float(rule.offset)):
            raise ExternalStochasticPopulationError(f"{label} rule {target!r} factor/offset must be finite.")
    object.__setattr__(rule, "target", target)
    if rule.source is not None:
        object.__setattr__(rule, "source", str(rule.source).strip())
    object.__setattr__(rule, "factor", float(rule.factor))
    object.__setattr__(rule, "offset", float(rule.offset))
    object.__setattr__(rule, "metadata", MappingProxyType(dict(rule.metadata)))
    object.__setattr__(rule, "provenance", MappingProxyType(dict(rule.provenance)))


def _subject_ids(spec: ExternalStochasticPopulationSpec) -> tuple[str, ...]:
    if spec.sampling.subject_ids:
        return tuple(spec.sampling.subject_ids)
    prefix = spec.sampling.subject_id_prefix or spec.population_id
    return tuple(f"{prefix}__subject-{index:03d}" for index in range(1, spec.sampling.n_subjects + 1))


def _covariates_for_subject(
    spec: ExternalStochasticPopulationSpec,
    *,
    index: int,
    covariate_specs: Mapping[str, ExternalCovariateSpec],
) -> dict[str, Any]:
    covariates = {
        name: covariate.default
        for name, covariate in covariate_specs.items()
        if covariate.default is not None
    }
    covariates.update(dict(spec.covariate_values))
    if spec.covariate_table:
        covariates.update(dict(spec.covariate_table[index - 1]))
    missing = [
        name
        for name, covariate in covariate_specs.items()
        if covariate.required and name not in covariates
    ]
    if missing:
        raise ExternalStochasticPopulationError(
            f"Missing required covariate(s) for subject {index}: " + ", ".join(sorted(missing))
        )
    return covariates


def _draw_random_variable(variable: ExternalRandomVariable, *, seed: int) -> Any:
    rng = random.Random(seed)
    params = variable.parameters
    if variable.kind == "fixed":
        return params["value"]
    if variable.kind == "normal":
        return _finite_draw(variable.name, rng.gauss(float(params["mean"]), float(params["sd"])))
    if variable.kind == "lognormal":
        return _finite_draw(variable.name, rng.lognormvariate(log(float(params["median"])), float(params["sigma"])))
    if variable.kind == "uniform":
        return _finite_draw(variable.name, rng.uniform(float(params["low"]), float(params["high"])))
    categories = tuple(params["categories"])
    probabilities = tuple(params.get("probabilities", ()))
    if not probabilities:
        return categories[rng.randrange(len(categories))]
    total = sum(float(item) for item in probabilities)
    threshold = rng.random() * total
    cumulative = 0.0
    for category, probability in zip(categories, probabilities, strict=True):
        cumulative += float(probability)
        if threshold <= cumulative:
            return category
    return categories[-1]


def _finite_draw(name: str, value: float) -> float:
    if not isfinite(value):
        raise ExternalStochasticPopulationError(f"Random variable {name!r} produced a non-finite value.")
    return float(value)


def _materialize_rules(
    rules: Sequence[ExternalParameterRule | ExternalStartValueRule],
    environment: Mapping[str, Any],
    *,
    label: str,
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for rule in rules:
        if rule.kind == "fixed":
            value = rule.value
        else:
            if rule.source not in environment:
                raise ExternalStochasticPopulationError(
                    f"{label} rule {rule.target!r} references missing source {rule.source!r}."
                )
            value = environment[str(rule.source)]
            if rule.kind in {"multiply", "affine"}:
                if not isinstance(value, int | float) or not isfinite(float(value)):
                    raise ExternalStochasticPopulationError(
                        f"{label} rule {rule.target!r} requires a finite numeric source."
                    )
                value = float(value) * rule.factor
                if rule.kind == "affine":
                    value += rule.offset
        if isinstance(value, float) and not isfinite(value):
            raise ExternalStochasticPopulationError(f"{label} rule {rule.target!r} produced a non-finite value.")
        result[rule.target] = value
    return result


def _metadata_for_case(
    spec: ExternalStochasticPopulationSpec,
    *,
    subject_id: str,
    subject_index: int,
    subject_seed: int,
    case_id: str,
    covariates: Mapping[str, Any],
    sampled: Mapping[str, Any],
    parameter_overrides: Mapping[str, Any],
    start_value_overrides: Mapping[str, Any],
) -> dict[str, Any]:
    metadata = {
        **dict(spec.metadata),
        "population_id": spec.population_id,
        "subject_id": subject_id,
        "subject_index": subject_index,
        "population_seed": spec.sampling.seed,
        "subject_seed": subject_seed,
        "case_id": case_id,
        "covariates": dict(covariates),
        "sampled_random_variables": dict(sampled),
        "parameter_overrides": dict(parameter_overrides),
        "start_value_overrides": dict(start_value_overrides),
    }
    for name, value in covariates.items():
        metadata[f"covariate.{name}"] = value
    for name, value in sampled.items():
        metadata[f"rv.{name}"] = value
    for name, value in parameter_overrides.items():
        metadata[f"parameter.{name}"] = value
    for name, value in start_value_overrides.items():
        metadata[f"start_value.{name}"] = value
    return metadata


def _stable_seed(*parts: Any) -> int:
    text = "\x1f".join(str(part) for part in parts)
    digest = sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big", signed=False)


def _validate_unique(values: Sequence[str] | Any, label: str) -> None:
    seen: set[str] = set()
    duplicates: list[str] = []
    for value in tuple(str(item) for item in values):
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    if duplicates:
        raise ExternalStochasticPopulationError(f"Duplicate {label}(s): " + ", ".join(sorted(set(duplicates))))


__all__ = [
    "ExternalParameterRule",
    "ExternalPopulationCase",
    "ExternalPopulationMaterialization",
    "ExternalPopulationSamplingSpec",
    "ExternalPopulationSubject",
    "ExternalRandomVariable",
    "ExternalStartValueRule",
    "ExternalStochasticPopulationError",
    "ExternalStochasticPopulationSpec",
    "external_population_case_to_fmu_case",
    "external_population_case_to_om_request",
    "materialize_external_stochastic_population",
]
