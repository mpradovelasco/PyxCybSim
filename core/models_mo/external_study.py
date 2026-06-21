"""Pure external study/case builders for Modelica/FMU workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from .external_adapter import ExternalVariableRef
from .external_runner import ExternalBatchSpec, ExternalCaseSpec, ExternalExecutionPolicy


@dataclass(frozen=True)
class ExternalParameterSet:
    """Named external parameter override set."""

    name: str | None = None
    values: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", MappingProxyType(dict(self.values)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalStartValueSet:
    """Named external start-value override set."""

    name: str | None = None
    values: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", MappingProxyType(dict(self.values)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalCaseDefinition:
    """Inert definition for one external case before execution exists."""

    case_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float | None = None
    stop_time: float | None = None
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    parameter_set: str | ExternalParameterSet | None = None
    start_value_set: str | ExternalStartValueSet | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    requested_outputs: Sequence[str | ExternalVariableRef] | None = None
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    require_exists: bool | None = None

    def __post_init__(self) -> None:
        if self.output_interval is not None and self.output_times is not None:
            raise ExternalStudyBuildError("Provide at most one of output_interval or output_times.")
        if self.start_time is not None and self.stop_time is not None and float(self.stop_time) < float(self.start_time):
            raise ExternalStudyBuildError("External case definition stop_time must be greater than or equal to start_time.")
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "requested_outputs", _normalize_optional_outputs(self.requested_outputs))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalStudyDefinition:
    """Programmatic definition for an external FMU study-like batch."""

    study_id: str | None = None
    label: str | None = None
    fmu_path: str | Path | None = None
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    requested_outputs: Sequence[str | ExternalVariableRef] = ()
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    case_definitions: Sequence[ExternalCaseDefinition] = ()
    parameter_sets: Sequence[ExternalParameterSet] = ()
    start_value_sets: Sequence[ExternalStartValueSet] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    execution_policy: ExternalExecutionPolicy = field(default_factory=ExternalExecutionPolicy)
    require_exists: bool = True

    def __post_init__(self) -> None:
        start_time = float(self.start_time)
        stop_time = float(self.stop_time)
        if stop_time < start_time:
            raise ExternalStudyBuildError("External study stop_time must be greater than or equal to start_time.")
        if self.output_interval is not None and self.output_times is not None:
            raise ExternalStudyBuildError("Provide at most one of output_interval or output_times.")

        case_definitions = tuple(self.case_definitions)
        for definition in case_definitions:
            if not isinstance(definition, ExternalCaseDefinition):
                raise TypeError("ExternalStudyDefinition.case_definitions must contain ExternalCaseDefinition objects.")
        parameter_sets = tuple(self.parameter_sets)
        for parameter_set in parameter_sets:
            if not isinstance(parameter_set, ExternalParameterSet):
                raise TypeError("ExternalStudyDefinition.parameter_sets must contain ExternalParameterSet objects.")
        start_value_sets = tuple(self.start_value_sets)
        for start_value_set in start_value_sets:
            if not isinstance(start_value_set, ExternalStartValueSet):
                raise TypeError("ExternalStudyDefinition.start_value_sets must contain ExternalStartValueSet objects.")

        _validate_unique_set_names(parameter_sets, "parameter set")
        _validate_unique_set_names(start_value_sets, "start-value set")
        object.__setattr__(self, "start_time", start_time)
        object.__setattr__(self, "stop_time", stop_time)
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        object.__setattr__(self, "requested_outputs", _normalize_outputs(self.requested_outputs))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "case_definitions", case_definitions)
        object.__setattr__(self, "parameter_sets", parameter_sets)
        object.__setattr__(self, "start_value_sets", start_value_sets)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


class ExternalStudyBuildError(ValueError):
    """Raised when external study definitions cannot be lowered to cases."""


def external_case_definition_to_case(
    definition: ExternalCaseDefinition,
    *,
    study: ExternalStudyDefinition | None = None,
) -> ExternalCaseSpec:
    """Build one ``ExternalCaseSpec`` from a pure external case definition."""
    if not isinstance(definition, ExternalCaseDefinition):
        raise TypeError("definition must be an ExternalCaseDefinition.")
    parameter_sets = _parameter_sets_by_name(study.parameter_sets if study is not None else ())
    start_value_sets = _start_value_sets_by_name(study.start_value_sets if study is not None else ())
    return _build_case(definition, study=study, parameter_sets=parameter_sets, start_value_sets=start_value_sets)


def external_study_to_cases(study: ExternalStudyDefinition) -> tuple[ExternalCaseSpec, ...]:
    """Build deterministic external cases from a study definition."""
    if not isinstance(study, ExternalStudyDefinition):
        raise TypeError("study must be an ExternalStudyDefinition.")
    parameter_sets = _parameter_sets_by_name(study.parameter_sets)
    start_value_sets = _start_value_sets_by_name(study.start_value_sets)
    definitions = study.case_definitions or _grid_case_definitions(study)
    cases = tuple(
        _build_case(definition, study=study, parameter_sets=parameter_sets, start_value_sets=start_value_sets)
        for definition in definitions
    )
    _validate_unique_case_ids(cases)
    return cases


def external_study_to_batch(study: ExternalStudyDefinition) -> ExternalBatchSpec:
    """Build an external batch spec from a pure external study definition."""
    cases = external_study_to_cases(study)
    return ExternalBatchSpec(
        cases=cases,
        batch_id=study.study_id,
        label=study.label,
        metadata=study.metadata,
        provenance=study.provenance,
        execution_policy=study.execution_policy,
        shared_backend_options=study.backend_options,
        shared_requested_outputs=study.requested_outputs,
    )


def _build_case(
    definition: ExternalCaseDefinition,
    *,
    study: ExternalStudyDefinition | None,
    parameter_sets: Mapping[str, ExternalParameterSet],
    start_value_sets: Mapping[str, ExternalStartValueSet],
) -> ExternalCaseSpec:
    parameter_set = _resolve_parameter_set(definition.parameter_set, parameter_sets)
    start_value_set = _resolve_start_value_set(definition.start_value_set, start_value_sets)
    fmu_path = definition.fmu_path if definition.fmu_path is not None else (study.fmu_path if study is not None else None)
    if fmu_path is None:
        raise ExternalStudyBuildError("FMU path is required for an external case definition.")

    start_time = definition.start_time if definition.start_time is not None else (study.start_time if study is not None else 0.0)
    stop_time = definition.stop_time if definition.stop_time is not None else (study.stop_time if study is not None else 1.0)
    output_interval = definition.output_interval if definition.output_interval is not None else (study.output_interval if study else None)
    output_times = definition.output_times if definition.output_times is not None else (study.output_times if study else None)
    if definition.output_times is not None:
        output_interval = None
    if output_interval is not None and output_times is not None:
        raise ExternalStudyBuildError("Provide at most one of output_interval or output_times after applying defaults.")

    parameter_overrides = {
        **(dict(study.parameter_overrides) if study is not None else {}),
        **(dict(parameter_set.values) if parameter_set is not None else {}),
        **dict(definition.parameter_overrides),
    }
    start_value_overrides = {
        **(dict(study.start_value_overrides) if study is not None else {}),
        **(dict(start_value_set.values) if start_value_set is not None else {}),
        **dict(definition.start_value_overrides),
    }
    requested_outputs = (
        definition.requested_outputs
        if definition.requested_outputs is not None
        else (study.requested_outputs if study is not None else ())
    )
    backend_options = {
        **(dict(study.backend_options) if study is not None else {}),
        **dict(definition.backend_options),
    }
    metadata = {
        **(dict(study.metadata) if study is not None else {}),
        **(dict(parameter_set.metadata) if parameter_set is not None else {}),
        **(dict(start_value_set.metadata) if start_value_set is not None else {}),
        **dict(definition.metadata),
    }
    provenance = {
        **(dict(study.provenance) if study is not None else {}),
        **(dict(parameter_set.provenance) if parameter_set is not None else {}),
        **(dict(start_value_set.provenance) if start_value_set is not None else {}),
        **dict(definition.provenance),
    }
    _add_named_source(provenance, "study_id", study.study_id if study is not None else None)
    _add_named_source(provenance, "parameter_set", parameter_set.name if parameter_set is not None else None)
    _add_named_source(provenance, "start_value_set", start_value_set.name if start_value_set is not None else None)

    return ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id=definition.case_id,
        label=definition.label,
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        output_times=output_times,
        requested_outputs=requested_outputs,
        parameter_overrides=parameter_overrides,
        start_value_overrides=start_value_overrides,
        backend_options=backend_options,
        case_metadata=metadata,
        provenance=provenance,
        require_exists=definition.require_exists if definition.require_exists is not None else (study.require_exists if study else True),
    )


def _grid_case_definitions(study: ExternalStudyDefinition) -> tuple[ExternalCaseDefinition, ...]:
    parameter_sets: tuple[ExternalParameterSet | None, ...] = study.parameter_sets or (None,)
    start_value_sets: tuple[ExternalStartValueSet | None, ...] = study.start_value_sets or (None,)
    definitions: list[ExternalCaseDefinition] = []
    for index, (parameter_set, start_value_set) in enumerate(product(parameter_sets, start_value_sets), start=1):
        parts = [study.study_id or "external-study"]
        if parameter_set is not None and parameter_set.name:
            parts.append(parameter_set.name)
        if start_value_set is not None and start_value_set.name:
            parts.append(start_value_set.name)
        if len(parts) == 1:
            parts.append(f"case-{index:03d}")
        case_id = "__".join(_slug(part) for part in parts)
        label_parts = [
            part
            for part in (
                study.label or study.study_id,
                parameter_set.name if parameter_set is not None else None,
                start_value_set.name if start_value_set is not None else None,
            )
            if part
        ]
        definitions.append(
            ExternalCaseDefinition(
                case_id=case_id,
                label=" / ".join(label_parts) if label_parts else case_id,
                parameter_set=parameter_set,
                start_value_set=start_value_set,
            )
        )
    return tuple(definitions)


def _resolve_parameter_set(
    value: str | ExternalParameterSet | None,
    by_name: Mapping[str, ExternalParameterSet],
) -> ExternalParameterSet | None:
    if value is None or isinstance(value, ExternalParameterSet):
        return value
    try:
        return by_name[value]
    except KeyError as exc:
        raise ExternalStudyBuildError(f"Unknown external parameter set: {value}") from exc


def _resolve_start_value_set(
    value: str | ExternalStartValueSet | None,
    by_name: Mapping[str, ExternalStartValueSet],
) -> ExternalStartValueSet | None:
    if value is None or isinstance(value, ExternalStartValueSet):
        return value
    try:
        return by_name[value]
    except KeyError as exc:
        raise ExternalStudyBuildError(f"Unknown external start-value set: {value}") from exc


def _parameter_sets_by_name(parameter_sets: Sequence[ExternalParameterSet]) -> Mapping[str, ExternalParameterSet]:
    return MappingProxyType({item.name: item for item in parameter_sets if item.name is not None})


def _start_value_sets_by_name(start_value_sets: Sequence[ExternalStartValueSet]) -> Mapping[str, ExternalStartValueSet]:
    return MappingProxyType({item.name: item for item in start_value_sets if item.name is not None})


def _validate_unique_set_names(items: Sequence[ExternalParameterSet | ExternalStartValueSet], label: str) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for item in items:
        if item.name is None:
            continue
        if item.name in seen:
            duplicates.add(item.name)
        seen.add(item.name)
    if duplicates:
        raise ExternalStudyBuildError(f"Duplicate external {label} name(s): " + ", ".join(sorted(duplicates)))


def _validate_unique_case_ids(cases: Sequence[ExternalCaseSpec]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for case in cases:
        if case.case_id is None:
            continue
        if case.case_id in seen:
            duplicates.add(case.case_id)
        seen.add(case.case_id)
    if duplicates:
        raise ExternalStudyBuildError("Duplicate external case id(s): " + ", ".join(sorted(duplicates)))


def _normalize_optional_outputs(
    value: Sequence[str | ExternalVariableRef] | None,
) -> tuple[str | ExternalVariableRef, ...] | None:
    if value is None:
        return None
    return _normalize_outputs(value)


def _normalize_outputs(value: Sequence[str | ExternalVariableRef]) -> tuple[str | ExternalVariableRef, ...]:
    if isinstance(value, (str, bytes)):
        raise ExternalStudyBuildError("requested_outputs must be a sequence of names, not a single string.")
    return tuple(value)


def _add_named_source(provenance: dict[str, Any], key: str, value: str | None) -> None:
    if value is not None:
        provenance.setdefault(key, value)


def _slug(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in {"-", "_"} else "-" for ch in str(value)).strip("-") or "item"


__all__ = [
    "ExternalCaseDefinition",
    "ExternalParameterSet",
    "ExternalStartValueSet",
    "ExternalStudyBuildError",
    "ExternalStudyDefinition",
    "external_case_definition_to_case",
    "external_study_to_batch",
    "external_study_to_cases",
]
