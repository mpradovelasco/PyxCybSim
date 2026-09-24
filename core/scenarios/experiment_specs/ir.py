"""Immutable source-level IR for declarative experiment specifications.

The declarations in this module preserve user intent without resolving units,
importing models, validating semantics, or constructing runtime scenario
objects.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType

type DeclaredValue = object


def _empty_mapping() -> Mapping[str, DeclaredValue]:
    return MappingProxyType({})


def _freeze_mapping(value: Mapping[str, DeclaredValue]) -> Mapping[str, DeclaredValue]:
    """Take a shallow immutable snapshot of a declaration mapping."""

    return MappingProxyType(dict(value))


class ExperimentEngine(StrEnum):
    """Execution engine requested by an experiment declaration."""

    LIN = "lin"


class ExternalBackendKind(StrEnum):
    """Supported external model backends for declarative external specs."""

    FMU = "fmu"
    OPENMODELICA = "openmodelica"


class ExecutionMode(StrEnum):
    """Experiment execution mode requested by a declaration."""

    SIMULATION = "simulation"
    METRICS_ONLY = "metrics_only"


class ModelKind(StrEnum):
    """Declared model dynamics family for an experiment reference."""

    LINEAR = "linear"
    NONLINEAR = "nonlinear"
    HYBRID = "hybrid"


class DynamicInputKind(StrEnum):
    """Supported declarative dynamic input descriptions."""

    ZERO = "zero"
    CONSTANT = "constant"
    PIECEWISE_CONSTANT = "piecewise_constant"
    INFUSION = "infusion"


class ResidualErrorKind(StrEnum):
    """Supported declarative residual-error forms."""

    NONE = "none"
    ADDITIVE = "additive"
    PROPORTIONAL = "proportional"
    COMBINED = "combined"
    LOGNORMAL = "lognormal"


class IOVDistributionKind(StrEnum):
    """Supported declarative IOV distribution families."""

    NORMAL = "Normal"


class IOVTransformKind(StrEnum):
    """Supported declarative IOV parameter transforms."""

    LOGNORMAL = "lognormal"


class DoseEventKind(StrEnum):
    """Supported source-level dose event forms."""

    BOLUS = "bolus"
    INFUSION = "infusion"


class TimeGridKind(StrEnum):
    """Supported source-level time grid forms."""

    RANGE = "range"
    VALUES = "values"


class OutputSourceKind(StrEnum):
    """Supported sources for declared output variables."""

    OBSERVABLE = "observable"
    STATE = "state"


class DatasetSourceKind(StrEnum):
    """Supported declarative dataset extractor families."""

    OUTPUT = "output"
    STATE = "state"
    STATE_SUM = "state_sum"


class MetricKind(StrEnum):
    """Supported declarative metric request names."""

    AUC = "auc"
    AUMC = "aumc"
    CMAX = "cmax"
    TMAX = "tmax"
    CLAST = "clast"
    VSS_MATRIX = "vss_matrix"
    VZ_TERMINAL_MATRIX = "vz_terminal_matrix"
    CL_MATRIX = "cl_matrix"
    CLZ_MATRIX = "clz_matrix"
    MRT_MATRIX = "mrt_matrix"
    CL_MOMENTS = "cl_moments"
    VSS_MOMENTS = "vss_moments"
    MRT_MOMENTS = "mrt_moments"
    VCLZ_MOMENTS = "vclz_moments"


class MetricSourceKind(StrEnum):
    """Supported declarative metric source families."""

    DATASET = "dataset"
    MODEL = "model"
    ARTIFACT = "artifact"


class SummarySourceKind(StrEnum):
    """Supported declarative population-summary source families."""

    DATASET = "dataset"
    METRIC = "metric"


class SummaryStatisticKind(StrEnum):
    """Supported population-summary statistic names."""

    N = "n"
    MEAN = "mean"
    SD = "sd"
    MEDIAN = "median"
    P05 = "p05"
    P95 = "p95"


class DoseAssignmentKind(StrEnum):
    """Supported absolute dose assignment forms."""

    SET_AMOUNT = "set_amount"


class DistributionKind(StrEnum):
    """Supported source-level population distribution families."""

    NORMAL = "Normal"
    LOGNORMAL = "LogNormal"
    UNIFORM = "Uniform"
    CATEGORICAL = "Categorical"
    MVNORMAL = "MVNormal"


@dataclass(frozen=True)
class ExternalModelRefDecl:
    """Reference to an external model artifact or Modelica class."""

    backend: ExternalBackendKind
    model_id: str | None = None
    model_knowledge_id: str | None = None
    fmu_path: str | None = None
    model_class: str | None = None
    package_path: str | None = None
    library_paths: tuple[str, ...] = ()
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "library_paths", tuple(self.library_paths))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalRuntimeDecl:
    """External runtime settings retained without executing a backend."""

    start_time: DeclaredValue | None = None
    stop_time: DeclaredValue | None = None
    number_of_intervals: DeclaredValue | None = None
    output_interval: DeclaredValue | None = None
    time_unit: str | None = None
    tolerance: DeclaredValue | None = None
    solver: str | None = None
    result_file: str | None = None
    result_format: str | None = None
    variable_filter: str | None = None
    working_directory: str | None = None
    timeout_seconds: DeclaredValue | None = None
    cleanup_policy: str | None = None
    query_variable_metadata: bool = False
    parameter_overrides: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    start_value_overrides: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    backend_options: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "parameter_overrides", _freeze_mapping(self.parameter_overrides))
        object.__setattr__(
            self, "start_value_overrides", _freeze_mapping(self.start_value_overrides)
        )
        object.__setattr__(self, "backend_options", _freeze_mapping(self.backend_options))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalVariableDecl:
    """Requested external variable declaration."""

    name: str
    source: str
    alias: str | None = None
    role: str = "observable"
    required: bool = True
    unit: str | None = None
    unit_source: str | None = None
    description: str | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalDoseSourceDecl:
    """Explicit external dose/event source for table-only exports."""

    name: str
    source: str = "table"
    table: str | None = None
    file: str | None = None
    id_column: str = "ID"
    time_column: str = "TIME"
    amount_column: str = "AMT"
    cmt_column: str | None = None
    unit: str | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalPKExportDecl:
    """Table-only external PKNCA/NONMEM export declaration."""

    name: str
    kind: str
    observation_variable: str | None = None
    dose_source: str | None = None
    concentration_column: str = "CONC"
    dv_column: str = "DV"
    cmt: DeclaredValue | None = None
    require_cmt: bool = False
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalInputTrajectoryDecl:
    """Inert external expression-input trajectory declaration."""

    target: str
    expression: ExpressionDecl
    kind: str
    sample: str
    interpolation: str
    extrapolation: str
    wrapper_spec_id: str | None = None
    source_unit: str | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ExternalExperimentDecl:
    """Explicit external branch for VERSION 1.1+ declarations."""

    model: ExternalModelRefDecl
    runtime: ExternalRuntimeDecl
    variables: tuple[ExternalVariableDecl, ...]
    dose_sources: tuple[ExternalDoseSourceDecl, ...] = ()
    exports: tuple[ExternalPKExportDecl, ...] = ()
    input_trajectories: tuple[ExternalInputTrajectoryDecl, ...] = ()
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "dose_sources", tuple(self.dose_sources))
        object.__setattr__(self, "exports", tuple(self.exports))
        object.__setattr__(self, "input_trajectories", tuple(self.input_trajectories))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class ModelRefDecl:
    """Reference to an existing model factory."""

    module: str
    factory: str
    variant: str | None = None
    kind: ModelKind | None = None


@dataclass(frozen=True)
class UnitContextDecl:
    """Default units declared by an experiment source."""

    time: str
    amount: str
    input: str
    volume: str | None = None
    concentration: str | None = None


@dataclass(frozen=True)
class TimeGridDecl:
    """Range or explicit-values simulation time declaration."""

    kind: TimeGridKind
    start: DeclaredValue | None = None
    end: DeclaredValue | None = None
    dt: DeclaredValue | None = None
    values: tuple[DeclaredValue, ...] = ()
    unit: str | None = None
    include_end: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", tuple(self.values))


@dataclass(frozen=True)
class InitialStateDecl:
    """Declared initial state values and missing-state policy."""

    values: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    missing_state_policy: str = "error"

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", _freeze_mapping(self.values))


@dataclass(frozen=True)
class InputOptionsDecl:
    """Source-level dose input conversion options."""

    bolus_mode: str
    default_bolus_duration: DeclaredValue | None = None


@dataclass(frozen=True)
class DynamicInfusionDecl:
    """Declarative finite infusion into one named dynamic input channel."""

    name: str
    input: str
    start: DeclaredValue
    duration: DeclaredValue
    amount: DeclaredValue | None = None
    rate: DeclaredValue | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class DynamicStateJumpDecl:
    """Declarative additive jump into one named dynamic state."""

    name: str
    target_state: str
    time: DeclaredValue
    amount: DeclaredValue
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class DynamicInputDecl:
    """Declarative external dynamic input retained without callables."""

    kind: DynamicInputKind
    values: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    value_units: Mapping[str, str | None] = field(default_factory=_empty_mapping)
    times: tuple[DeclaredValue, ...] = ()
    time_unit: str | None = None
    infusions: tuple[DynamicInfusionDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", _freeze_declared_mapping(self.values))
        object.__setattr__(self, "value_units", MappingProxyType(dict(self.value_units)))
        object.__setattr__(self, "times", tuple(_freeze_declared(value) for value in self.times))
        object.__setattr__(self, "infusions", tuple(self.infusions))


@dataclass(frozen=True)
class DoseEventDecl:
    """Source-level bolus or finite-infusion event."""

    kind: DoseEventKind
    time: DeclaredValue
    name: str | None = None
    target_state: str | None = None
    input: str | None = None
    target: str | int | None = None
    cmt: str | int | None = None
    amount: DeclaredValue | None = None
    rate: DeclaredValue | None = None
    duration: DeclaredValue | None = None
    ii: DeclaredValue | None = None
    addl: int | None = None
    ss: bool | int | None = None
    tag: str | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class RegimenDecl:
    """Named dose regimen with events in declaration order."""

    name: str
    events: tuple[DoseEventDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "events", tuple(self.events))


@dataclass(frozen=True)
class ParameterOverrideDecl:
    """Deterministic parameter override."""

    parameter: str
    value: DeclaredValue


@dataclass(frozen=True)
class GridDecl:
    """Ordered deterministic values for a parameter or symbolic variable."""

    name: str
    parameter: str
    values: tuple[DeclaredValue, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", tuple(self.values))


@dataclass(frozen=True)
class DoseAssignmentDecl:
    """Assign one declared absolute amount to one tagged bolus event."""

    tag: str
    symbol: str
    kind: DoseAssignmentKind = DoseAssignmentKind.SET_AMOUNT


@dataclass(frozen=True)
class ArmDecl:
    """Named study arm referencing a regimen."""

    name: str
    regimen: str
    scales: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    dose_assignments: tuple[DoseAssignmentDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "scales", _freeze_mapping(self.scales))
        object.__setattr__(self, "dose_assignments", tuple(self.dose_assignments))


@dataclass(frozen=True)
class CohortDecl:
    """Deterministic cohort declarations in source order."""

    name: str
    overrides: tuple[ParameterOverrideDecl, ...] = ()
    grids: tuple[GridDecl, ...] = ()
    arms: tuple[ArmDecl, ...] = ()
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "overrides", tuple(self.overrides))
        object.__setattr__(self, "grids", tuple(self.grids))
        object.__setattr__(self, "arms", tuple(self.arms))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class StudyDecl:
    """Study cohorts in declaration order."""

    cohorts: tuple[CohortDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "cohorts", tuple(self.cohorts))


@dataclass(frozen=True)
class ExecutionDecl:
    """Requested execution policy, without runtime objects."""

    engine: ExperimentEngine
    mode: ExecutionMode = ExecutionMode.SIMULATION
    backend: str = "serial"
    group_by: str | None = None
    compile_inputs_from: str = "dose_events"
    return_params: bool = False


@dataclass(frozen=True)
class VariableOutputDecl:
    """Named observable or state requested as output."""

    name: str
    source_kind: OutputSourceKind
    source_name: str
    unit: str | None = None


@dataclass(frozen=True)
class OutputDecl:
    """Output sampling and variable declarations."""

    sample_policy: str = "simulation_grid"
    variables: tuple[VariableOutputDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", tuple(self.variables))


@dataclass(frozen=True)
class DatasetVariableDecl:
    """Declarative, non-executable dataset variable extractor."""

    name: str
    source_kind: DatasetSourceKind
    refs: tuple[str, ...] = ()
    target_unit: str | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "refs", tuple(self.refs))


@dataclass(frozen=True)
class DatasetDecl:
    """Declarative dataset or export-artifact request."""

    name: str
    kind: str = "long"
    variables: tuple[DatasetVariableDecl | str, ...] = ()
    id_from_meta: str = "subject_id"
    meta_cols: tuple[str, ...] = ()
    sample_times: tuple[float, ...] | None = None
    tol: float = 0.0
    interp: str = "linear"
    interp_explicit: bool = False
    include_failed: bool = False
    include_dose_events: bool = False
    observations: str | None = None
    events: str | None = None
    obs_var: str | None = None
    conc_var: str | None = None
    value_column: str = "VALUE"
    id_col: str = "ID"
    time_col: str = "TIME"
    target_cmt: Mapping[str, int] = field(default_factory=_empty_mapping)
    include_tag: bool = True
    expand_addl: bool = False
    require_exportable_regimen: bool = True
    dose_time_unit: str | None = None
    dose_amount_unit: str | None = None
    dose_rate_unit: str | None = None
    include_unit_cols: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "meta_cols", tuple(self.meta_cols))
        object.__setattr__(self, "target_cmt", _freeze_mapping(self.target_cmt))
        if self.sample_times is not None:
            object.__setattr__(self, "sample_times", tuple(self.sample_times))


@dataclass(frozen=True)
class MetricSourceDecl:
    """Declarative source reference for a metric request."""

    source_type: MetricSourceKind
    name: str | None = None


@dataclass(frozen=True)
class MetricDecl:
    """Declarative, inert metric request retained without executable bindings."""

    name: str
    kind: MetricKind
    source: MetricSourceDecl
    options: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    group_by: tuple[str, ...] = ()
    unit: str | None = None
    label: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "options", _freeze_metric_options(self.options))
        object.__setattr__(self, "group_by", tuple(self.group_by))


@dataclass(frozen=True)
class SummaryDecl:
    """Declarative population-summary request retained without computation."""

    name: str
    source_kind: SummarySourceKind
    source_name: str
    variable: str | None = None
    value_column: str | None = None
    group_by: tuple[str, ...] = ()
    statistics: tuple[SummaryStatisticKind, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "group_by", tuple(self.group_by))
        object.__setattr__(self, "statistics", tuple(self.statistics))


@dataclass(frozen=True)
class ResidualErrorTargetDecl:
    """Dataset variable selected for future residual-error application."""

    dataset: str
    variable: str


@dataclass(frozen=True)
class ResidualErrorDecl:
    """Declarative residual-error model retained without RNG state."""

    name: str
    target: ResidualErrorTargetDecl
    kind: ResidualErrorKind
    sigma_add: DeclaredValue | None = None
    sigma_prop: DeclaredValue | None = None
    sigma_log: DeclaredValue | None = None
    seed: DeclaredValue | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    @property
    def applies_to_dataset(self) -> str:
        """Dataset name targeted by this residual-error declaration."""

        return self.target.dataset

    @property
    def applies_to_variable(self) -> str:
        """Dataset variable targeted by this residual-error declaration."""

        return self.target.variable

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class OccasionIntervalDecl:
    """One labeled source-level occasion interval."""

    label: str
    start: DeclaredValue
    end: DeclaredValue
    unit: str | None = None


@dataclass(frozen=True)
class OccasionDecl:
    """Declarative occasion set retained without execution semantics."""

    name: str
    intervals: tuple[OccasionIntervalDecl, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "intervals", tuple(self.intervals))


@dataclass(frozen=True)
class IOVDistributionDecl:
    """Source-level IOV distribution declaration without RNG state."""

    kind: IOVDistributionKind
    mean: DeclaredValue
    sigma: DeclaredValue


@dataclass(frozen=True)
class IOVEffectDecl:
    """Declarative inter-occasion variability effect retained inertly."""

    name: str
    target_kind: str
    target_name: str
    occasion: str
    distribution: IOVDistributionDecl
    transform: IOVTransformKind
    seed: DeclaredValue | None = None
    metadata: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class CovariateDecl:
    """Source-level covariate declaration without subject values."""

    name: str
    unit: str | None = None
    required: bool = False
    default: DeclaredValue | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "default", _freeze_declared(self.default))


@dataclass(frozen=True)
class ThetaDecl:
    """Named fixed population value."""

    name: str
    value: DeclaredValue

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _freeze_declared(self.value))


@dataclass(frozen=True)
class DistributionDecl:
    """Immutable source-level distribution declaration."""

    kind: DistributionKind
    args: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "args",
            MappingProxyType({key: _freeze_declared(value) for key, value in self.args.items()}),
        )


@dataclass(frozen=True)
class RandomEffectDecl:
    """One scalar or correlated group of named random effects."""

    names: tuple[str, ...]
    distribution: DistributionDecl

    def __post_init__(self) -> None:
        object.__setattr__(self, "names", tuple(self.names))


@dataclass(frozen=True)
class ExpressionDecl:
    """Inert source expression plus lexically referenced names."""

    source: str
    referenced_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "referenced_names", tuple(self.referenced_names))


@dataclass(frozen=True)
class PopulationParameterDecl:
    """Named population parameter function retained as source text."""

    name: str
    expression: ExpressionDecl


@dataclass(frozen=True)
class PopulationSamplingDecl:
    """Explicit reproducible population materialization settings."""

    n: int
    seed: int


@dataclass(frozen=True)
class PopulationCovariateDecl:
    """Fixed or distributed source for one declared covariate."""

    name: str
    value: DeclaredValue | None = None
    distribution: DistributionDecl | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _freeze_declared(self.value))


@dataclass(frozen=True)
class PopulationDecl:
    """Population declarations in source order."""

    theta: tuple[ThetaDecl, ...] = ()
    random_effects: tuple[RandomEffectDecl, ...] = ()
    parameters: tuple[PopulationParameterDecl, ...] = ()
    sampling: PopulationSamplingDecl | None = None
    covariates: tuple[PopulationCovariateDecl, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "theta", tuple(self.theta))
        object.__setattr__(self, "covariates", tuple(self.covariates))
        object.__setattr__(self, "random_effects", tuple(self.random_effects))
        object.__setattr__(self, "parameters", tuple(self.parameters))


@dataclass(frozen=True)
class ExperimentSpec:
    """Top-level immutable declaration for one simulation experiment."""

    name: str
    version: str
    model: ModelRefDecl | None = None
    units: UnitContextDecl | None = None
    time: TimeGridDecl | None = None
    initial: InitialStateDecl | None = None
    regimens: tuple[RegimenDecl, ...] = ()
    study: StudyDecl | None = None
    execution: ExecutionDecl | None = None
    input_options: InputOptionsDecl | None = None
    dynamic_input: DynamicInputDecl | None = None
    dynamic_state_jumps: tuple[DynamicStateJumpDecl, ...] = ()
    outputs: OutputDecl | None = None
    datasets: tuple[DatasetDecl, ...] = ()
    metrics: tuple[MetricDecl, ...] = ()
    summaries: tuple[SummaryDecl, ...] = ()
    residual_errors: tuple[ResidualErrorDecl, ...] = ()
    occasions: tuple[OccasionDecl, ...] = ()
    iov_effects: tuple[IOVEffectDecl, ...] = ()
    meta: Mapping[str, DeclaredValue] = field(default_factory=_empty_mapping)
    source_name: str | None = None
    covariates: tuple[CovariateDecl, ...] = ()
    population: PopulationDecl | None = None
    external: ExternalExperimentDecl | None = None
    #: Absolute path of the file this declaration was read from, fixed when it
    #: was read (``source_name`` keeps the path exactly as given). ``None`` for
    #: text parsed without a file.
    source_path: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "regimens", tuple(self.regimens))
        object.__setattr__(self, "dynamic_state_jumps", tuple(self.dynamic_state_jumps))
        object.__setattr__(self, "datasets", tuple(self.datasets))
        object.__setattr__(self, "metrics", tuple(self.metrics))
        object.__setattr__(self, "summaries", tuple(self.summaries))
        object.__setattr__(self, "residual_errors", tuple(self.residual_errors))
        object.__setattr__(self, "occasions", tuple(self.occasions))
        object.__setattr__(self, "iov_effects", tuple(self.iov_effects))
        object.__setattr__(self, "covariates", tuple(self.covariates))
        object.__setattr__(self, "meta", _freeze_mapping(self.meta))


def _freeze_declared(value: DeclaredValue) -> DeclaredValue:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_declared(item) for key, item in value.items()})
    if isinstance(value, tuple | list):
        return tuple(_freeze_declared(item) for item in value)
    return value


def _freeze_declared_mapping(
    value: Mapping[str, DeclaredValue],
) -> Mapping[str, DeclaredValue]:
    return MappingProxyType({key: _freeze_declared(item) for key, item in value.items()})


def _freeze_metric_options(value: Mapping[str, DeclaredValue]) -> Mapping[str, DeclaredValue]:
    frozen = {key: _freeze_metric_value(item) for key, item in value.items()}
    return MappingProxyType(frozen)


def _freeze_metric_value(value: DeclaredValue) -> DeclaredValue:
    if callable(value):
        raise TypeError("Metric declarations cannot store callables.")
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_metric_value(item) for key, item in value.items()})
    if isinstance(value, tuple | list):
        return tuple(_freeze_metric_value(item) for item in value)
    return value


__all__ = [
    "ArmDecl",
    "CohortDecl",
    "CovariateDecl",
    "DatasetDecl",
    "DatasetSourceKind",
    "DatasetVariableDecl",
    "DistributionDecl",
    "DistributionKind",
    "DoseAssignmentDecl",
    "DoseAssignmentKind",
    "DoseEventDecl",
    "DoseEventKind",
    "DynamicInputDecl",
    "DynamicInfusionDecl",
    "DynamicInputKind",
    "DynamicStateJumpDecl",
    "ExecutionDecl",
    "ExecutionMode",
    "ExternalBackendKind",
    "ExternalDoseSourceDecl",
    "ExternalExperimentDecl",
    "ExternalInputTrajectoryDecl",
    "ExternalModelRefDecl",
    "ExternalPKExportDecl",
    "ExternalRuntimeDecl",
    "ExternalVariableDecl",
    "ExperimentEngine",
    "ExperimentSpec",
    "ExpressionDecl",
    "GridDecl",
    "InitialStateDecl",
    "InputOptionsDecl",
    "IOVDistributionDecl",
    "IOVDistributionKind",
    "IOVEffectDecl",
    "IOVTransformKind",
    "MetricDecl",
    "MetricKind",
    "MetricSourceDecl",
    "MetricSourceKind",
    "ModelKind",
    "ModelRefDecl",
    "OccasionDecl",
    "OccasionIntervalDecl",
    "OutputDecl",
    "OutputSourceKind",
    "ParameterOverrideDecl",
    "PopulationDecl",
    "PopulationCovariateDecl",
    "PopulationParameterDecl",
    "PopulationSamplingDecl",
    "RandomEffectDecl",
    "RegimenDecl",
    "ResidualErrorDecl",
    "ResidualErrorKind",
    "ResidualErrorTargetDecl",
    "StudyDecl",
    "SummaryDecl",
    "SummarySourceKind",
    "SummaryStatisticKind",
    "TimeGridDecl",
    "TimeGridKind",
    "ThetaDecl",
    "UnitContextDecl",
    "VariableOutputDecl",
]
