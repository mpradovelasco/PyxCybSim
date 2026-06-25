"""Backend-neutral stochastic external population materialization."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from hashlib import sha256
from math import exp, isfinite, log
from pathlib import Path
import random
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from .external_adapter import ExternalDiagnostic, ExternalSimulationOutcome, ExternalVariableRef
from .external_population import ExternalCovariateSpec
from .external_runner import (
    ExternalBatchResult,
    ExternalBatchSpec,
    ExternalCaseRunner,
    ExternalCaseSpec,
    ExternalExecutionPolicy,
    ExternalFailedCase,
    run_external_batch,
    run_fmu_external_case,
)
from .om_external_runner import (
    OMExternalBatchResult,
    OMExternalBatchSpec,
    OMExternalCaseSpec,
    OMExternalExecutionPolicy,
    OMExternalFailedCase,
    OMExternalRunner,
    run_om_external_batch,
)
from .om_runtime import OMSimulationRequest, OMVariableRequest


RandomVariableKind = Literal["fixed", "normal", "lognormal", "uniform", "categorical"]
RuleKind = Literal["fixed", "direct", "multiply", "affine"]
ExternalStochasticExecutionBackend = Literal["fmu", "direct_om"]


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
class ExternalStochasticExecutionPlan:
    """Explicit fake-first execution plan for a materialized population."""

    materialization: ExternalPopulationMaterialization
    backend: ExternalStochasticExecutionBackend
    batch_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    fmu_require_exists: bool = True
    om_model_class: str | None = None
    om_variables: Sequence[OMVariableRequest | str] = ()
    om_time_unit: str | None = None
    om_working_directory_root: str | Path | None = None
    om_cybsim_package: str | Path | None = None
    om_load_cybsim: bool = True
    om_require_class_exists: bool = True
    om_query_variable_metadata: bool = False
    om_use_modelica_default_units: bool = False
    fmu_execution_policy: ExternalExecutionPolicy = field(default_factory=ExternalExecutionPolicy)
    om_execution_policy: OMExternalExecutionPolicy = field(default_factory=OMExternalExecutionPolicy)
    shared_backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.materialization, ExternalPopulationMaterialization):
            raise TypeError("materialization must be an ExternalPopulationMaterialization.")
        if not self.materialization.cases:
            raise ExternalStochasticPopulationError("External stochastic execution requires at least one case.")
        backend = str(self.backend).strip()
        if backend not in {"fmu", "direct_om"}:
            raise ExternalStochasticPopulationError(f"Unsupported stochastic execution backend: {self.backend!r}.")
        if backend == "fmu" and self.fmu_path is None:
            raise ExternalStochasticPopulationError("fmu_path is required for stochastic FMU execution.")
        if backend == "direct_om":
            if self.om_model_class is None or not str(self.om_model_class).strip():
                raise ExternalStochasticPopulationError(
                    "om_model_class is required for stochastic Direct OM execution."
                )
            if not self.om_variables:
                raise ExternalStochasticPopulationError(
                    "om_variables is required for stochastic Direct OM execution."
                )
            object.__setattr__(self, "om_model_class", str(self.om_model_class).strip())
        object.__setattr__(self, "backend", backend)
        if self.fmu_path is not None:
            object.__setattr__(self, "fmu_path", Path(self.fmu_path))
        if self.om_working_directory_root is not None:
            object.__setattr__(self, "om_working_directory_root", Path(self.om_working_directory_root))
        if self.om_cybsim_package is not None:
            object.__setattr__(self, "om_cybsim_package", Path(self.om_cybsim_package))
        object.__setattr__(self, "om_variables", tuple(self.om_variables))
        object.__setattr__(self, "shared_backend_options", MappingProxyType(dict(self.shared_backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalStochasticFailedCase:
    """Failed execution of one materialized stochastic external case."""

    case_index: int
    case_id: str
    materialized_case: ExternalPopulationCase
    backend: ExternalStochasticExecutionBackend
    exception_type: str
    error_message: str
    backend_case: ExternalCaseSpec | OMExternalCaseSpec | None = None
    diagnostics: tuple[ExternalDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "case_index", int(self.case_index))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalStochasticExecutionResult:
    """Structured stochastic execution result with successes and failures."""

    plan: ExternalStochasticExecutionPlan
    outcomes: tuple[ExternalSimulationOutcome, ...] = ()
    failures: tuple[ExternalStochasticFailedCase, ...] = ()
    case_order: tuple[str, ...] = ()
    diagnostics: tuple[ExternalDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcomes", tuple(self.outcomes))
        object.__setattr__(self, "failures", tuple(self.failures))
        if not self.case_order:
            object.__setattr__(self, "case_order", tuple(case.case_id for case in self.plan.materialization.cases))
        else:
            object.__setattr__(self, "case_order", tuple(self.case_order))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def ok(self) -> bool:
        """Whether every materialized case completed successfully."""
        return self.n_failed == 0 and self.n_success == self.n_cases

    @property
    def n_cases(self) -> int:
        """Number of materialized cases declared by the plan."""
        return len(self.plan.materialization.cases)

    @property
    def n_success(self) -> int:
        """Number of successful external outcomes."""
        return len(self.outcomes)

    @property
    def n_failed(self) -> int:
        """Number of failed materialized cases."""
        return len(self.failures)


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


def external_population_case_to_om_case(
    case: ExternalPopulationCase,
    *,
    model_class: str,
    variables: Sequence[OMVariableRequest | str],
    time_unit: str | None = None,
    use_modelica_default_units: bool = False,
    working_directory: str | Path | None = None,
    result_file_stem: str | None = None,
    cybsim_package: str | Path | None = None,
    load_cybsim: bool = True,
    require_class_exists: bool = True,
    query_variable_metadata: bool = False,
) -> OMExternalCaseSpec:
    """Map one materialized case to a direct OM case spec without execution."""
    return OMExternalCaseSpec(
        case_id=case.case_id,
        modelica_class=model_class,
        variables=variables,
        start_time=case.start_time,
        stop_time=case.stop_time,
        output_interval=case.output_interval,
        output_times=case.output_times,
        number_of_intervals=case.number_of_intervals,
        time_unit=time_unit,
        parameter_overrides=case.parameter_overrides,
        start_value_overrides=case.start_value_overrides,
        backend_options=case.backend_options,
        working_directory=working_directory,
        result_file_stem=result_file_stem,
        cybsim_package=cybsim_package,
        load_cybsim=load_cybsim,
        require_class_exists=require_class_exists,
        query_variable_metadata=query_variable_metadata,
        use_modelica_default_units=use_modelica_default_units,
        label=case.case_id,
        metadata=case.metadata,
        provenance=case.provenance,
    )


def external_stochastic_plan_to_fmu_batch(
    plan: ExternalStochasticExecutionPlan,
) -> ExternalBatchSpec:
    """Lower a stochastic execution plan to an explicit FMU batch."""
    _require_plan_backend(plan, "fmu")
    assert plan.fmu_path is not None
    cases = tuple(
        external_population_case_to_fmu_case(
            case,
            fmu_path=plan.fmu_path,
            require_exists=plan.fmu_require_exists,
        )
        for case in plan.materialization.cases
    )
    return ExternalBatchSpec(
        cases=cases,
        batch_id=plan.batch_id,
        label=plan.label,
        metadata=_plan_metadata(plan),
        provenance=_plan_provenance(plan),
        execution_policy=plan.fmu_execution_policy,
        shared_backend_options=plan.shared_backend_options,
    )


def external_stochastic_plan_to_om_batch(
    plan: ExternalStochasticExecutionPlan,
) -> OMExternalBatchSpec:
    """Lower a stochastic execution plan to an explicit Direct OM batch."""
    _require_plan_backend(plan, "direct_om")
    assert plan.om_model_class is not None
    cases = tuple(
        external_population_case_to_om_case(
            case,
            model_class=plan.om_model_class,
            variables=plan.om_variables,
            time_unit=plan.om_time_unit,
            use_modelica_default_units=plan.om_use_modelica_default_units,
            cybsim_package=plan.om_cybsim_package,
            load_cybsim=plan.om_load_cybsim,
            require_class_exists=plan.om_require_class_exists,
            query_variable_metadata=plan.om_query_variable_metadata,
        )
        for case in plan.materialization.cases
    )
    return OMExternalBatchSpec(
        cases=cases,
        batch_id=plan.batch_id,
        label=plan.label,
        working_directory_root=plan.om_working_directory_root,
        execution_policy=plan.om_execution_policy,
        shared_backend_options=plan.shared_backend_options,
        metadata=_plan_metadata(plan),
        provenance=_plan_provenance(plan),
    )


def run_external_stochastic_population(
    plan: ExternalStochasticExecutionPlan,
    *,
    fmu_runner: ExternalCaseRunner | None = None,
    om_runner: OMExternalRunner | None = None,
    om_backend: Any | None = None,
) -> ExternalStochasticExecutionResult:
    """Execute a materialized stochastic population through explicit runners."""
    if not isinstance(plan, ExternalStochasticExecutionPlan):
        raise TypeError("plan must be an ExternalStochasticExecutionPlan.")
    if plan.backend == "fmu":
        batch = external_stochastic_plan_to_fmu_batch(plan)
        case_by_id = _materialized_cases_by_id(plan)

        def run_case(external_case: ExternalCaseSpec) -> ExternalSimulationOutcome:
            run = fmu_runner or run_fmu_external_case
            outcome = run(external_case)
            materialized = case_by_id[str(external_case.case_id)]
            return _outcome_with_stochastic_case(
                outcome,
                plan=plan,
                case=materialized,
                backend="fmu",
            )

        return _stochastic_result_from_fmu_batch(
            plan,
            run_external_batch(batch, runner=run_case),
        )
    batch = external_stochastic_plan_to_om_batch(plan)
    case_by_id = _materialized_cases_by_id(plan)
    runner = None
    if om_runner is not None:

        def run_om_request(request: OMSimulationRequest) -> ExternalSimulationOutcome:
            outcome = om_runner(request)
            materialized = case_by_id[str(request.metadata["case_id"])]
            return _outcome_with_stochastic_case(
                outcome,
                plan=plan,
                case=materialized,
                backend="direct_om",
            )

        runner = run_om_request

    return _stochastic_result_from_om_batch(
        plan,
        run_om_external_batch(batch, runner=runner, backend=om_backend),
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


def _require_plan_backend(
    plan: ExternalStochasticExecutionPlan,
    backend: ExternalStochasticExecutionBackend,
) -> None:
    if not isinstance(plan, ExternalStochasticExecutionPlan):
        raise TypeError("plan must be an ExternalStochasticExecutionPlan.")
    if plan.backend != backend:
        raise ExternalStochasticPopulationError(
            f"Expected stochastic execution backend {backend!r}; got {plan.backend!r}."
        )


def _plan_metadata(plan: ExternalStochasticExecutionPlan) -> dict[str, Any]:
    return {
        **dict(plan.materialization.metadata),
        **dict(plan.metadata),
        "population_id": plan.materialization.population_id,
        "population_seed": plan.materialization.seed,
        "backend": plan.backend,
        "n_cases": len(plan.materialization.cases),
    }


def _plan_provenance(plan: ExternalStochasticExecutionPlan) -> dict[str, Any]:
    return {
        **dict(plan.materialization.provenance),
        **dict(plan.provenance),
        "population_id": plan.materialization.population_id,
        "population_seed": plan.materialization.seed,
        "backend": plan.backend,
        "stochastic_execution_phase": "External Layer vNext Phase 7",
        "execution_scope": "materialized_stochastic_population",
        "materialization_is_immutable": True,
    }


def _materialized_cases_by_id(
    plan: ExternalStochasticExecutionPlan,
) -> dict[str, ExternalPopulationCase]:
    return {case.case_id: case for case in plan.materialization.cases}


def _materialized_case_for_failure(
    plan: ExternalStochasticExecutionPlan,
    *,
    case_id: str | None,
    case_index: int,
) -> ExternalPopulationCase:
    if case_id is not None:
        case = _materialized_cases_by_id(plan).get(str(case_id))
        if case is not None:
            return case
    return plan.materialization.cases[int(case_index)]


def _outcome_with_stochastic_case(
    outcome: ExternalSimulationOutcome,
    *,
    plan: ExternalStochasticExecutionPlan,
    case: ExternalPopulationCase,
    backend: ExternalStochasticExecutionBackend,
) -> ExternalSimulationOutcome:
    case_metadata = _stochastic_case_metadata(case)
    provenance = dict(outcome.provenance)
    embedded_spec = provenance.get("spec", {})
    if isinstance(embedded_spec, Mapping):
        embedded_spec = dict(embedded_spec)
    else:
        embedded_spec = {}
    embedded_spec.setdefault("case_metadata", case_metadata)
    provenance.update(
        {
            "spec": embedded_spec,
            "case_id": case.case_id,
            "population_id": case.population_id,
            "subject_id": case.subject_id,
            "subject_index": case.subject_index,
            "population_seed": plan.materialization.seed,
            "subject_seed": case.subject_seed,
            "case_metadata": case_metadata,
            "stochastic_backend": backend,
            "stochastic_execution_phase": "External Layer vNext Phase 7",
        }
    )
    return replace(outcome, provenance=provenance)


def _stochastic_case_metadata(case: ExternalPopulationCase) -> dict[str, Any]:
    return {
        **dict(case.metadata),
        "population_id": case.population_id,
        "subject_id": case.subject_id,
        "subject_index": case.subject_index,
        "subject_seed": case.subject_seed,
        "case_id": case.case_id,
        "covariates": dict(case.covariates),
        "sampled_random_variables": dict(case.sampled_variables),
        "parameter_overrides": dict(case.parameter_overrides),
        "start_value_overrides": dict(case.start_value_overrides),
    }


def _stochastic_result_from_fmu_batch(
    plan: ExternalStochasticExecutionPlan,
    batch: ExternalBatchResult,
) -> ExternalStochasticExecutionResult:
    outcomes = tuple(
        _maybe_outcome_with_stochastic_case(outcome, plan=plan, backend="fmu")
        for outcome in batch.outcomes
    )
    failures = tuple(_stochastic_failure_from_fmu_failure(plan, failure) for failure in batch.failures)
    return ExternalStochasticExecutionResult(
        plan=plan,
        outcomes=outcomes,
        failures=failures,
        case_order=tuple(str(case_id) for case_id in batch.case_order),
        diagnostics=_result_diagnostics(batch.diagnostics, outcomes),
        metadata={
            **_plan_metadata(plan),
            "n_success": len(outcomes),
            "n_failed": len(failures),
        },
        provenance={
            **_plan_provenance(plan),
            **dict(batch.provenance),
            "backend_result_type": "ExternalBatchResult",
        },
    )


def _stochastic_result_from_om_batch(
    plan: ExternalStochasticExecutionPlan,
    batch: OMExternalBatchResult,
) -> ExternalStochasticExecutionResult:
    outcomes = tuple(
        _maybe_outcome_with_stochastic_case(outcome, plan=plan, backend="direct_om")
        for outcome in batch.outcomes
    )
    failures = tuple(_stochastic_failure_from_om_failure(plan, failure) for failure in batch.failed_cases)
    return ExternalStochasticExecutionResult(
        plan=plan,
        outcomes=outcomes,
        failures=failures,
        case_order=tuple(batch.case_order),
        diagnostics=tuple(_external_diagnostic_from_any(item) for item in batch.diagnostics),
        metadata={
            **_plan_metadata(plan),
            "n_success": len(outcomes),
            "n_failed": len(failures),
        },
        provenance={
            **_plan_provenance(plan),
            **dict(batch.provenance),
            "backend_result_type": "OMExternalBatchResult",
        },
    )


def _maybe_outcome_with_stochastic_case(
    outcome: ExternalSimulationOutcome,
    *,
    plan: ExternalStochasticExecutionPlan,
    backend: ExternalStochasticExecutionBackend,
) -> ExternalSimulationOutcome:
    case_id = _outcome_case_id(outcome)
    if case_id is None:
        return outcome
    case = _materialized_cases_by_id(plan).get(case_id)
    if case is None:
        return outcome
    return _outcome_with_stochastic_case(outcome, plan=plan, case=case, backend=backend)


def _outcome_case_id(outcome: ExternalSimulationOutcome) -> str | None:
    for source in (
        outcome.provenance,
        outcome.provenance.get("case_metadata", {}),
        outcome.provenance.get("spec", {}),
    ):
        if isinstance(source, Mapping) and source.get("case_id") is not None:
            return str(source["case_id"])
    return None


def _stochastic_failure_from_fmu_failure(
    plan: ExternalStochasticExecutionPlan,
    failure: ExternalFailedCase,
) -> ExternalStochasticFailedCase:
    case = _materialized_case_for_failure(
        plan,
        case_id=None if failure.case_id is None else str(failure.case_id),
        case_index=failure.case_index,
    )
    return ExternalStochasticFailedCase(
        case_index=failure.case_index,
        case_id=case.case_id,
        materialized_case=case,
        backend="fmu",
        backend_case=failure.case,
        exception_type=failure.exception_type,
        error_message=failure.error_message,
        diagnostics=tuple(failure.diagnostics),
        metadata={**_stochastic_case_metadata(case), **dict(failure.metadata)},
        provenance={
            **dict(case.provenance),
            **dict(failure.provenance),
            "stochastic_execution_phase": "External Layer vNext Phase 7",
            "stochastic_backend": "fmu",
        },
    )


def _stochastic_failure_from_om_failure(
    plan: ExternalStochasticExecutionPlan,
    failure: OMExternalFailedCase,
) -> ExternalStochasticFailedCase:
    case = _materialized_case_for_failure(
        plan,
        case_id=failure.case_id,
        case_index=failure.case_index,
    )
    return ExternalStochasticFailedCase(
        case_index=failure.case_index,
        case_id=case.case_id,
        materialized_case=case,
        backend="direct_om",
        backend_case=failure.case,
        exception_type=failure.exception_type,
        error_message=failure.error_message,
        diagnostics=tuple(_external_diagnostic_from_any(item) for item in failure.diagnostics),
        metadata={**_stochastic_case_metadata(case), **dict(failure.metadata), **dict(failure.case.metadata)},
        provenance={
            **dict(case.provenance),
            **dict(failure.provenance),
            "stochastic_execution_phase": "External Layer vNext Phase 7",
            "stochastic_backend": "direct_om",
        },
    )


def _result_diagnostics(
    batch_diagnostics: Sequence[Any],
    outcomes: Sequence[ExternalSimulationOutcome],
) -> tuple[ExternalDiagnostic, ...]:
    diagnostics = [_external_diagnostic_from_any(item) for item in batch_diagnostics]
    diagnostics.extend(diagnostic for outcome in outcomes for diagnostic in outcome.diagnostics)
    return tuple(diagnostics)


def _external_diagnostic_from_any(item: Any) -> ExternalDiagnostic:
    if isinstance(item, ExternalDiagnostic):
        return item
    severity = getattr(item, "severity", "error")
    if severity not in {"info", "warning", "error"}:
        severity = "error"
    return ExternalDiagnostic(
        message=str(getattr(item, "message", item)),
        severity=severity,
        backend=getattr(item, "backend", None),
        source=getattr(item, "source", None),
        exception_type=getattr(item, "exception_type", None),
        exception_message=getattr(item, "exception_message", None),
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
    "ExternalStochasticExecutionBackend",
    "ExternalStochasticExecutionPlan",
    "ExternalStochasticExecutionResult",
    "ExternalStochasticFailedCase",
    "ExternalStochasticPopulationError",
    "ExternalStochasticPopulationSpec",
    "external_population_case_to_fmu_case",
    "external_population_case_to_om_case",
    "external_population_case_to_om_request",
    "external_stochastic_plan_to_fmu_batch",
    "external_stochastic_plan_to_om_batch",
    "materialize_external_stochastic_population",
    "run_external_stochastic_population",
]
