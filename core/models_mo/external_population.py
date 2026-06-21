"""Pure external population and ensemble expansion helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from .external_adapter import ExternalVariableRef
from .external_runner import ExternalBatchSpec, ExternalExecutionPolicy, ExternalCaseSpec
from .external_study import (
    ExternalCaseDefinition,
    external_case_definition_to_case,
    external_study_to_batch,
    ExternalStudyDefinition,
)


BuildMode = Literal["enumerated", "provided_samples"]
OverrideTargetKind = Literal["parameter", "start_value", "input", "backend_option", "metadata"]


@dataclass(frozen=True)
class ExternalPopulationBuildPolicy:
    """Pure build policy for deterministic external population expansion."""

    mode: BuildMode = "enumerated"
    seed: int | None = None
    preserve_order: bool = True
    duplicate_id_policy: Literal["error"] = "error"
    missing_covariate_policy: Literal["error", "use_default"] = "error"
    policy_version: str = "phase17"

    def __post_init__(self) -> None:
        if self.mode not in {"enumerated", "provided_samples"}:
            raise ExternalPopulationBuildError("Phase 17 supports only enumerated or provided_samples build modes.")
        if not self.preserve_order:
            raise ExternalPopulationBuildError("Phase 17 external population expansion requires preserve_order=True.")
        if self.duplicate_id_policy != "error":
            raise ExternalPopulationBuildError("Phase 17 supports only duplicate_id_policy='error'.")
        if self.missing_covariate_policy not in {"error", "use_default"}:
            raise ExternalPopulationBuildError("missing_covariate_policy must be 'error' or 'use_default'.")


@dataclass(frozen=True)
class ExternalCovariateSpec:
    """Neutral descriptor for a population covariate or member attribute."""

    name: str
    unit: str | None = None
    value_type: str | None = None
    default: Any | None = None
    required: bool = False
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name or not str(self.name).strip():
            raise ExternalPopulationBuildError("External covariate name must be non-empty.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalRandomVariableSpec:
    """Design-only descriptor for explicitly provided future perturbations."""

    name: str
    target_kind: OverrideTargetKind
    target_name: str
    samples: Sequence[Any] = ()
    unit: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name or not str(self.name).strip():
            raise ExternalPopulationBuildError("External random variable name must be non-empty.")
        if self.target_kind not in {"parameter", "start_value", "input", "backend_option", "metadata"}:
            raise ExternalPopulationBuildError(
                "target_kind must be parameter, start_value, input, backend_option, or metadata."
            )
        if not self.target_name or not str(self.target_name).strip():
            raise ExternalPopulationBuildError("External random variable target_name must be non-empty.")
        object.__setattr__(self, "samples", tuple(self.samples))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalReplicateSpec:
    """Deterministic replicate or provided-sample row for one external member."""

    replicate_id: str | None = None
    sample_id: str | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    case_overrides: ExternalCaseDefinition | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.replicate_id, "replicate_id", allow_none=True)
        _validate_identifier(self.sample_id, "sample_id", allow_none=True)
        if self.case_overrides is not None and not isinstance(self.case_overrides, ExternalCaseDefinition):
            raise TypeError("ExternalReplicateSpec.case_overrides must be an ExternalCaseDefinition.")
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalEnsembleMemberSpec:
    """Neutral external ensemble member declaration."""

    member_id: str
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float | None = None
    stop_time: float | None = None
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    requested_outputs: Sequence[str | ExternalVariableRef] | None = None
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    replicates: Sequence[ExternalReplicateSpec] = ()
    case_overrides: ExternalCaseDefinition | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.member_id, "member_id")
        if self.output_interval is not None and self.output_times is not None:
            raise ExternalPopulationBuildError("Provide at most one of output_interval or output_times.")
        if self.start_time is not None and self.stop_time is not None and float(self.stop_time) < float(self.start_time):
            raise ExternalPopulationBuildError("External ensemble member stop_time must be greater than or equal to start_time.")
        if self.case_overrides is not None and not isinstance(self.case_overrides, ExternalCaseDefinition):
            raise TypeError("ExternalEnsembleMemberSpec.case_overrides must be an ExternalCaseDefinition.")
        replicates = tuple(self.replicates)
        for replicate in replicates:
            if not isinstance(replicate, ExternalReplicateSpec):
                raise TypeError("ExternalEnsembleMemberSpec.replicates must contain ExternalReplicateSpec objects.")
        _validate_unique_replicates(replicates, source_id=self.member_id)
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "requested_outputs", _normalize_optional_outputs(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "replicates", replicates)
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))


@dataclass(frozen=True)
class ExternalSubjectSpec:
    """Population-specific subject declaration.

    ``member_id`` remains the neutral identity used by generated cases. When it
    is omitted, ``subject_id`` is used as the member identity.
    """

    subject_id: str
    member_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float | None = None
    stop_time: float | None = None
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    requested_outputs: Sequence[str | ExternalVariableRef] | None = None
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    covariates: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    replicates: Sequence[ExternalReplicateSpec] = ()
    case_overrides: ExternalCaseDefinition | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.subject_id, "subject_id")
        _validate_identifier(self.member_id, "member_id", allow_none=True)
        if self.output_interval is not None and self.output_times is not None:
            raise ExternalPopulationBuildError("Provide at most one of output_interval or output_times.")
        if self.start_time is not None and self.stop_time is not None and float(self.stop_time) < float(self.start_time):
            raise ExternalPopulationBuildError("External subject stop_time must be greater than or equal to start_time.")
        if self.case_overrides is not None and not isinstance(self.case_overrides, ExternalCaseDefinition):
            raise TypeError("ExternalSubjectSpec.case_overrides must be an ExternalCaseDefinition.")
        replicates = tuple(self.replicates)
        for replicate in replicates:
            if not isinstance(replicate, ExternalReplicateSpec):
                raise TypeError("ExternalSubjectSpec.replicates must contain ExternalReplicateSpec objects.")
        _validate_unique_replicates(replicates, source_id=self.subject_id)
        object.__setattr__(self, "member_id", self.member_id or self.subject_id)
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "requested_outputs", _normalize_optional_outputs(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "covariates", MappingProxyType(dict(self.covariates)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "replicates", replicates)
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))


@dataclass(frozen=True)
class ExternalEnsembleSpec:
    """Pure external ensemble declaration that lowers to case definitions."""

    ensemble_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    requested_outputs: Sequence[str | ExternalVariableRef] = ()
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    members: Sequence[ExternalEnsembleMemberSpec] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    build_policy: ExternalPopulationBuildPolicy = field(default_factory=ExternalPopulationBuildPolicy)
    execution_policy: ExternalExecutionPolicy = field(default_factory=ExternalExecutionPolicy)
    require_exists: bool = True

    def __post_init__(self) -> None:
        _validate_base_times(self.start_time, self.stop_time, self.output_interval, self.output_times)
        members = tuple(self.members)
        if not members:
            raise ExternalPopulationBuildError("ExternalEnsembleSpec requires at least one member.")
        for member in members:
            if not isinstance(member, ExternalEnsembleMemberSpec):
                raise TypeError("ExternalEnsembleSpec.members must contain ExternalEnsembleMemberSpec objects.")
        _validate_unique_ids((member.member_id for member in members), "external ensemble member")
        object.__setattr__(self, "start_time", float(self.start_time))
        object.__setattr__(self, "stop_time", float(self.stop_time))
        object.__setattr__(self, "output_interval", None if self.output_interval is None else float(self.output_interval))
        object.__setattr__(self, "output_times", None if self.output_times is None else tuple(float(t) for t in self.output_times))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "requested_outputs", _normalize_outputs(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "members", members)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPopulationSpec:
    """Population-specific external declaration that lowers to case definitions."""

    population_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    requested_outputs: Sequence[str | ExternalVariableRef] = ()
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    subjects: Sequence[ExternalSubjectSpec] = ()
    covariates: Sequence[ExternalCovariateSpec] = ()
    random_variables: Sequence[ExternalRandomVariableSpec] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    build_policy: ExternalPopulationBuildPolicy = field(default_factory=ExternalPopulationBuildPolicy)
    execution_policy: ExternalExecutionPolicy = field(default_factory=ExternalExecutionPolicy)
    require_exists: bool = True

    def __post_init__(self) -> None:
        _validate_base_times(self.start_time, self.stop_time, self.output_interval, self.output_times)
        subjects = tuple(self.subjects)
        if not subjects:
            raise ExternalPopulationBuildError("ExternalPopulationSpec requires at least one subject.")
        for subject in subjects:
            if not isinstance(subject, ExternalSubjectSpec):
                raise TypeError("ExternalPopulationSpec.subjects must contain ExternalSubjectSpec objects.")
        _validate_unique_ids((subject.subject_id for subject in subjects), "external population subject")

        covariates = tuple(self.covariates)
        for covariate in covariates:
            if not isinstance(covariate, ExternalCovariateSpec):
                raise TypeError("ExternalPopulationSpec.covariates must contain ExternalCovariateSpec objects.")
        _validate_unique_ids((covariate.name for covariate in covariates), "external covariate")

        random_variables = tuple(self.random_variables)
        for random_variable in random_variables:
            if not isinstance(random_variable, ExternalRandomVariableSpec):
                raise TypeError(
                    "ExternalPopulationSpec.random_variables must contain ExternalRandomVariableSpec objects."
                )
        _validate_unique_ids((random_variable.name for random_variable in random_variables), "external random variable")

        object.__setattr__(self, "start_time", float(self.start_time))
        object.__setattr__(self, "stop_time", float(self.stop_time))
        object.__setattr__(self, "output_interval", None if self.output_interval is None else float(self.output_interval))
        object.__setattr__(self, "output_times", None if self.output_times is None else tuple(float(t) for t in self.output_times))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "requested_outputs", _normalize_outputs(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "subjects", subjects)
        object.__setattr__(self, "covariates", covariates)
        object.__setattr__(self, "random_variables", random_variables)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


class ExternalPopulationBuildError(ValueError):
    """Raised when external population or ensemble definitions cannot be lowered."""


def external_ensemble_to_case_definitions(
    ensemble: ExternalEnsembleSpec,
) -> tuple[ExternalCaseDefinition, ...]:
    """Expand an explicit external ensemble into deterministic case definitions."""
    if not isinstance(ensemble, ExternalEnsembleSpec):
        raise TypeError("ensemble must be an ExternalEnsembleSpec.")
    definitions = tuple(
        _case_definition_from_source(
            source_kind="ensemble",
            owner=ensemble,
            source=member,
            source_index=index,
            owner_id=ensemble.ensemble_id,
            source_id=member.member_id,
            subject_id=None,
            member_id=member.member_id,
        )
        for index, member in enumerate(_expanded_members(ensemble.members), start=1)
    )
    _validate_unique_case_definition_ids(definitions)
    return definitions


def external_population_to_case_definitions(
    population: ExternalPopulationSpec,
) -> tuple[ExternalCaseDefinition, ...]:
    """Expand an explicit external population into deterministic case definitions."""
    if not isinstance(population, ExternalPopulationSpec):
        raise TypeError("population must be an ExternalPopulationSpec.")
    definitions = []
    source_index = 1
    covariate_defaults = _covariate_defaults(population)
    for subject in population.subjects:
        covariates = _subject_covariates(population, subject, covariate_defaults)
        for source in _expanded_subjects(subject, covariates):
            definitions.append(
                _case_definition_from_source(
                    source_kind="population",
                    owner=population,
                    source=source,
                    source_index=source_index,
                    owner_id=population.population_id,
                    source_id=subject.subject_id,
                    subject_id=subject.subject_id,
                    member_id=str(subject.member_id),
                )
            )
            source_index += 1
    definitions_tuple = tuple(definitions)
    _validate_unique_case_definition_ids(definitions_tuple)
    return definitions_tuple


def external_ensemble_to_cases(ensemble: ExternalEnsembleSpec) -> tuple[ExternalCaseSpec, ...]:
    """Expand an ensemble directly to external case specs without execution."""
    return tuple(external_case_definition_to_case(definition) for definition in external_ensemble_to_case_definitions(ensemble))


def external_population_to_cases(population: ExternalPopulationSpec) -> tuple[ExternalCaseSpec, ...]:
    """Expand a population directly to external case specs without execution."""
    return tuple(external_case_definition_to_case(definition) for definition in external_population_to_case_definitions(population))


def external_ensemble_to_batch(ensemble: ExternalEnsembleSpec) -> ExternalBatchSpec:
    """Expand an ensemble to an external batch spec without execution."""
    study = ExternalStudyDefinition(
        study_id=ensemble.ensemble_id,
        label=ensemble.label,
        fmu_path=ensemble.fmu_path,
        start_time=ensemble.start_time,
        stop_time=ensemble.stop_time,
        output_interval=ensemble.output_interval,
        output_times=ensemble.output_times,
        requested_outputs=ensemble.requested_outputs,
        parameter_overrides=ensemble.parameter_overrides,
        start_value_overrides=ensemble.start_value_overrides,
        backend_options=ensemble.backend_options,
        case_definitions=external_ensemble_to_case_definitions(ensemble),
        metadata=ensemble.metadata,
        provenance=ensemble.provenance,
        execution_policy=ensemble.execution_policy,
        require_exists=ensemble.require_exists,
    )
    return external_study_to_batch(study)


def external_population_to_batch(population: ExternalPopulationSpec) -> ExternalBatchSpec:
    """Expand a population to an external batch spec without execution."""
    study = ExternalStudyDefinition(
        study_id=population.population_id,
        label=population.label,
        fmu_path=population.fmu_path,
        start_time=population.start_time,
        stop_time=population.stop_time,
        output_interval=population.output_interval,
        output_times=population.output_times,
        requested_outputs=population.requested_outputs,
        parameter_overrides=population.parameter_overrides,
        start_value_overrides=population.start_value_overrides,
        backend_options=population.backend_options,
        case_definitions=external_population_to_case_definitions(population),
        metadata=population.metadata,
        provenance=population.provenance,
        execution_policy=population.execution_policy,
        require_exists=population.require_exists,
    )
    return external_study_to_batch(study)


@dataclass(frozen=True)
class _ExpandedSource:
    member_id: str
    label: str | None
    fmu_path: str | Path | None
    start_time: float | None
    stop_time: float | None
    output_interval: float | None
    output_times: tuple[float, ...] | None
    parameter_overrides: Mapping[str, Any]
    start_value_overrides: Mapping[str, Any]
    requested_outputs: tuple[str | ExternalVariableRef, ...] | None
    backend_options: Mapping[str, Any]
    metadata: Mapping[str, Any]
    provenance: Mapping[str, Any]
    replicate_id: str | None = None
    sample_id: str | None = None
    case_overrides: ExternalCaseDefinition | None = None


def _expanded_members(members: Sequence[ExternalEnsembleMemberSpec]) -> tuple[_ExpandedSource, ...]:
    expanded: list[_ExpandedSource] = []
    for member in members:
        if member.replicates:
            for idx, replicate in enumerate(member.replicates, start=1):
                _ensure_case_override_not_ambiguous(member.case_overrides, replicate.case_overrides, member.member_id)
                expanded.append(_expanded_source_from_member(member, replicate=replicate, replicate_index=idx))
        else:
            expanded.append(_expanded_source_from_member(member, replicate=None, replicate_index=None))
    return tuple(expanded)


def _expanded_subjects(subject: ExternalSubjectSpec, covariates: Mapping[str, Any]) -> tuple[_ExpandedSource, ...]:
    expanded: list[_ExpandedSource] = []
    if subject.replicates:
        for idx, replicate in enumerate(subject.replicates, start=1):
            _ensure_case_override_not_ambiguous(subject.case_overrides, replicate.case_overrides, subject.subject_id)
            expanded.append(_expanded_source_from_subject(subject, covariates, replicate=replicate, replicate_index=idx))
    else:
        expanded.append(_expanded_source_from_subject(subject, covariates, replicate=None, replicate_index=None))
    return tuple(expanded)


def _expanded_source_from_member(
    member: ExternalEnsembleMemberSpec,
    *,
    replicate: ExternalReplicateSpec | None,
    replicate_index: int | None,
) -> _ExpandedSource:
    return _ExpandedSource(
        member_id=member.member_id,
        label=member.label,
        fmu_path=member.fmu_path,
        start_time=member.start_time,
        stop_time=member.stop_time,
        output_interval=member.output_interval,
        output_times=member.output_times,
        parameter_overrides=_merge_maps(member.parameter_overrides, replicate.parameter_overrides if replicate else {}),
        start_value_overrides=_merge_maps(member.start_value_overrides, replicate.start_value_overrides if replicate else {}),
        requested_outputs=member.requested_outputs,
        backend_options=_merge_maps(member.backend_options, replicate.backend_options if replicate else {}),
        metadata=_merge_maps(member.metadata, replicate.metadata if replicate else {}),
        provenance=_merge_maps(member.provenance, replicate.provenance if replicate else {}),
        replicate_id=_replicate_id(replicate, replicate_index),
        sample_id=replicate.sample_id if replicate else None,
        case_overrides=(replicate.case_overrides if replicate and replicate.case_overrides else member.case_overrides),
    )


def _expanded_source_from_subject(
    subject: ExternalSubjectSpec,
    covariates: Mapping[str, Any],
    *,
    replicate: ExternalReplicateSpec | None,
    replicate_index: int | None,
) -> _ExpandedSource:
    metadata = {"covariates": dict(covariates), **dict(subject.metadata)}
    return _ExpandedSource(
        member_id=str(subject.member_id),
        label=subject.label,
        fmu_path=subject.fmu_path,
        start_time=subject.start_time,
        stop_time=subject.stop_time,
        output_interval=subject.output_interval,
        output_times=subject.output_times,
        parameter_overrides=_merge_maps(subject.parameter_overrides, replicate.parameter_overrides if replicate else {}),
        start_value_overrides=_merge_maps(subject.start_value_overrides, replicate.start_value_overrides if replicate else {}),
        requested_outputs=subject.requested_outputs,
        backend_options=_merge_maps(subject.backend_options, replicate.backend_options if replicate else {}),
        metadata=_merge_maps(metadata, replicate.metadata if replicate else {}),
        provenance=_merge_maps(subject.provenance, replicate.provenance if replicate else {}),
        replicate_id=_replicate_id(replicate, replicate_index),
        sample_id=replicate.sample_id if replicate else None,
        case_overrides=(replicate.case_overrides if replicate and replicate.case_overrides else subject.case_overrides),
    )


def _case_definition_from_source(
    *,
    source_kind: Literal["ensemble", "population"],
    owner: ExternalEnsembleSpec | ExternalPopulationSpec,
    source: _ExpandedSource,
    source_index: int,
    owner_id: str | None,
    source_id: str,
    subject_id: str | None,
    member_id: str,
) -> ExternalCaseDefinition:
    case_overrides = source.case_overrides
    trace = _trace_payload(
        source_kind=source_kind,
        owner_id=owner_id,
        subject_id=subject_id,
        member_id=member_id,
        replicate_id=source.replicate_id,
        sample_id=source.sample_id,
        source_index=source_index,
        build_policy=owner.build_policy,
    )
    case_id = _case_override(case_overrides, "case_id") or _generated_case_id(
        source_kind=source_kind,
        owner_id=owner_id,
        source_id=source_id,
        member_id=member_id,
        replicate_id=source.replicate_id,
        sample_id=source.sample_id,
        source_index=source_index,
    )
    label = _case_override(case_overrides, "label") or source.label or case_id
    fmu_path = _case_override(case_overrides, "fmu_path") or source.fmu_path or owner.fmu_path
    if fmu_path is None:
        raise ExternalPopulationBuildError("FMU path is required for generated external population/ensemble cases.")

    output_times = _case_override(case_overrides, "output_times")
    output_interval = _case_override(case_overrides, "output_interval")
    if output_times is None:
        output_times = source.output_times if source.output_times is not None else owner.output_times
    if output_interval is None and output_times is None:
        output_interval = source.output_interval if source.output_interval is not None else owner.output_interval
    if output_times is not None:
        output_interval = None

    return ExternalCaseDefinition(
        case_id=case_id,
        label=label,
        fmu_path=fmu_path,
        start_time=_first_not_none(_case_override(case_overrides, "start_time"), source.start_time, owner.start_time),
        stop_time=_first_not_none(_case_override(case_overrides, "stop_time"), source.stop_time, owner.stop_time),
        output_interval=output_interval,
        output_times=output_times,
        parameter_overrides=_merge_maps(
            owner.parameter_overrides,
            source.parameter_overrides,
            _case_mapping(case_overrides, "parameter_overrides"),
        ),
        start_value_overrides=_merge_maps(
            owner.start_value_overrides,
            source.start_value_overrides,
            _case_mapping(case_overrides, "start_value_overrides"),
        ),
        requested_outputs=_first_not_none(
            _case_override(case_overrides, "requested_outputs"),
            source.requested_outputs,
            owner.requested_outputs,
        ),
        backend_options=_merge_maps(
            owner.backend_options,
            source.backend_options,
            _case_mapping(case_overrides, "backend_options"),
        ),
        metadata=_merge_maps(owner.metadata, source.metadata, _case_mapping(case_overrides, "metadata"), trace),
        provenance=_merge_maps(owner.provenance, source.provenance, _case_mapping(case_overrides, "provenance"), trace),
        require_exists=(
            _case_override(case_overrides, "require_exists")
            if _case_override(case_overrides, "require_exists") is not None
            else owner.require_exists
        ),
    )


def _trace_payload(
    *,
    source_kind: Literal["ensemble", "population"],
    owner_id: str | None,
    subject_id: str | None,
    member_id: str,
    replicate_id: str | None,
    sample_id: str | None,
    source_index: int,
    build_policy: ExternalPopulationBuildPolicy,
) -> dict[str, Any]:
    trace: dict[str, Any] = {
        "source_kind": source_kind,
        "member_id": member_id,
        "source_index": source_index,
        "build_policy": build_policy.mode,
        "population_builder_version": build_policy.policy_version,
    }
    if source_kind == "population" and owner_id is not None:
        trace["population_id"] = owner_id
    if source_kind == "ensemble" and owner_id is not None:
        trace["ensemble_id"] = owner_id
    if subject_id is not None:
        trace["subject_id"] = subject_id
    if replicate_id is not None:
        trace["replicate_id"] = replicate_id
    if sample_id is not None:
        trace["sample_id"] = sample_id
    if build_policy.seed is not None:
        trace["build_seed"] = build_policy.seed
    return trace


def _covariate_defaults(population: ExternalPopulationSpec) -> dict[str, Any]:
    defaults = {}
    for covariate in population.covariates:
        if covariate.default is not None:
            defaults[covariate.name] = covariate.default
    return defaults


def _subject_covariates(
    population: ExternalPopulationSpec,
    subject: ExternalSubjectSpec,
    defaults: Mapping[str, Any],
) -> Mapping[str, Any]:
    covariates = {**dict(defaults), **dict(subject.covariates)}
    missing = [
        covariate.name
        for covariate in population.covariates
        if covariate.required and covariate.name not in covariates
    ]
    if missing and population.build_policy.missing_covariate_policy == "error":
        raise ExternalPopulationBuildError(
            f"Missing required covariate(s) for subject {subject.subject_id}: " + ", ".join(sorted(missing))
        )
    return MappingProxyType(covariates)


def _merge_maps(*items: Mapping[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for item in items:
        merged.update(dict(item))
    return merged


def _case_mapping(case_overrides: ExternalCaseDefinition | None, attr: str) -> Mapping[str, Any]:
    if case_overrides is None:
        return {}
    value = getattr(case_overrides, attr)
    return {} if value is None else dict(value)


def _case_override(case_overrides: ExternalCaseDefinition | None, attr: str) -> Any:
    if case_overrides is None:
        return None
    return getattr(case_overrides, attr)


def _first_not_none(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def _replicate_id(replicate: ExternalReplicateSpec | None, index: int | None) -> str | None:
    if replicate is None:
        return None
    if replicate.replicate_id is not None:
        return replicate.replicate_id
    if replicate.sample_id is not None:
        return f"replicate-{index:03d}" if index is not None else "replicate-001"
    return f"replicate-{index:03d}" if index is not None else None


def _generated_case_id(
    *,
    source_kind: Literal["ensemble", "population"],
    owner_id: str | None,
    source_id: str,
    member_id: str,
    replicate_id: str | None,
    sample_id: str | None,
    source_index: int,
) -> str:
    parts = [owner_id or source_kind, source_id]
    if source_kind == "population" and member_id != source_id:
        parts.append(member_id)
    if replicate_id is not None:
        parts.append(replicate_id)
    if sample_id is not None:
        parts.append(sample_id)
    if replicate_id is None and sample_id is None:
        parts.append(f"case-{source_index:03d}")
    return "__".join(_slug(part) for part in parts)


def _ensure_case_override_not_ambiguous(
    source_case: ExternalCaseDefinition | None,
    replicate_case: ExternalCaseDefinition | None,
    source_id: str,
) -> None:
    if source_case is not None and replicate_case is not None:
        raise ExternalPopulationBuildError(
            f"Case overrides are ambiguous for {source_id!r}; provide them on either the member/subject or replicate."
        )


def _validate_base_times(
    start_time: float,
    stop_time: float,
    output_interval: float | None,
    output_times: Sequence[float] | None,
) -> None:
    if float(stop_time) < float(start_time):
        raise ExternalPopulationBuildError("External population/ensemble stop_time must be greater than or equal to start_time.")
    if output_interval is not None and output_times is not None:
        raise ExternalPopulationBuildError("Provide at most one of output_interval or output_times.")


def _validate_identifier(value: str | None, label: str, *, allow_none: bool = False) -> None:
    if value is None and allow_none:
        return
    if value is None or not str(value).strip():
        raise ExternalPopulationBuildError(f"{label} must be non-empty.")


def _validate_unique_ids(values: Sequence[str] | Any, label: str) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        normalized = str(value)
        if normalized in seen:
            duplicates.add(normalized)
        seen.add(normalized)
    if duplicates:
        raise ExternalPopulationBuildError(f"Duplicate {label} id/name(s): " + ", ".join(sorted(duplicates)))


def _validate_unique_replicates(replicates: Sequence[ExternalReplicateSpec], *, source_id: str) -> None:
    seen: set[tuple[str | None, str | None]] = set()
    duplicates: set[str] = set()
    for index, replicate in enumerate(replicates, start=1):
        key = (replicate.replicate_id or f"replicate-{index:03d}", replicate.sample_id)
        if key in seen:
            duplicates.add(" / ".join(part for part in key if part) or f"replicate-{index:03d}")
        seen.add(key)
    if duplicates:
        raise ExternalPopulationBuildError(
            f"Duplicate replicate/sample declaration(s) for {source_id}: " + ", ".join(sorted(duplicates))
        )


def _validate_unique_case_definition_ids(definitions: Sequence[ExternalCaseDefinition]) -> None:
    ids = [definition.case_id for definition in definitions if definition.case_id is not None]
    _validate_unique_ids(ids, "generated external case")


def _normalize_optional_outputs(
    value: Sequence[str | ExternalVariableRef] | None,
) -> tuple[str | ExternalVariableRef, ...] | None:
    if value is None:
        return None
    return _normalize_outputs(value)


def _normalize_outputs(value: Sequence[str | ExternalVariableRef]) -> tuple[str | ExternalVariableRef, ...]:
    if isinstance(value, (str, bytes)):
        raise ExternalPopulationBuildError("requested_outputs must be a sequence of names, not a single string.")
    return tuple(value)


def _slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in {"-", "_"} else "-" for ch in str(value)).strip("-") or "item"


__all__ = [
    "ExternalCovariateSpec",
    "ExternalEnsembleMemberSpec",
    "ExternalEnsembleSpec",
    "ExternalPopulationBuildError",
    "ExternalPopulationBuildPolicy",
    "ExternalPopulationSpec",
    "ExternalRandomVariableSpec",
    "ExternalReplicateSpec",
    "ExternalSubjectSpec",
    "external_ensemble_to_batch",
    "external_ensemble_to_case_definitions",
    "external_ensemble_to_cases",
    "external_population_to_batch",
    "external_population_to_case_definitions",
    "external_population_to_cases",
]
