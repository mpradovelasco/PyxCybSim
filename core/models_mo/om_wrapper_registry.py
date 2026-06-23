"""Inert Direct OM wrapper contract registry.

This module records explicit Modelica wrapper contracts for future external
input binding. It does not execute OpenModelica, generate Modelica source, or
compile PyxCybSim scenario inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence


OMWrapperBindingKind = Literal[
    "scalar_parameter_override",
    "explicit_table_file_wrapper",
    "unsupported",
]
OMWrapperTableSourceType = Literal["none", "combitimetable"]
OMWrapperInterpolationIntent = Literal["none", "piecewise_constant"]
OMWrapperExtrapolationIntent = Literal["none", "hold", "error"]

_SUPPORTED_BINDING_KINDS: frozenset[str] = frozenset(
    {"scalar_parameter_override", "explicit_table_file_wrapper", "unsupported"}
)
_SUPPORTED_TABLE_SOURCE_TYPES: frozenset[str] = frozenset({"none", "combitimetable"})
_SUPPORTED_INTERPOLATION_INTENTS: frozenset[str] = frozenset(
    {"none", "piecewise_constant"}
)
_SUPPORTED_EXTRAPOLATION_INTENTS: frozenset[str] = frozenset(
    {"none", "hold", "error"}
)
_MODELICA_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$"
)
_MODELICA_VARIABLE_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z0-9_.]+])?"
    r"(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z0-9_.]+])?)*$"
)
_MODELICA_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID = "combitimetable_smoke.table_signal"
COMBITIMETABLE_SMOKE_WRAPPER_CLASS = "CombiTimeTableSmoke.TableSignal"
COMBITIMETABLE_SMOKE_WRAPPER_SOURCE = Path(
    "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo"
)


class OMWrapperRegistryError(ValueError):
    """Raised when a Direct OM wrapper registry contract is invalid."""


@dataclass(frozen=True)
class OMWrapperResultMapping:
    """Mapping from a Modelica result variable to a PyxCybSim-facing alias."""

    modelica_variable: str
    output_alias: str | None = None
    role: str = "output"
    unit: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        modelica_variable = _require_modelica_variable_reference(
            self.modelica_variable,
            "modelica_variable",
        )
        output_alias = (
            None
            if self.output_alias is None
            else _require_safe_alias(self.output_alias, "output_alias")
        )
        role = _require_non_empty_text(self.role, "role")
        unit = None if self.unit is None else _require_non_empty_text(self.unit, "unit")
        object.__setattr__(self, "modelica_variable", modelica_variable)
        object.__setattr__(self, "output_alias", output_alias)
        object.__setattr__(self, "role", role)
        object.__setattr__(self, "unit", unit)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def output_name(self) -> str:
        """Return the alias used by downstream result extraction."""

        return self.output_alias or self.modelica_variable

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like provenance for this result mapping."""

        return {
            "modelica_variable": self.modelica_variable,
            "output_alias": self.output_alias,
            "role": self.role,
            "unit": self.unit,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class OMWrapperSpec:
    """One inert Direct OM wrapper or override binding contract."""

    spec_id: str
    binding_kind: OMWrapperBindingKind
    original_modelica_class: str | None
    simulated_modelica_class: str | None = None
    wrapper_class: str | None = None
    wrapper_source_path: str | Path | None = None
    target_input: str | None = None
    table_source_type: OMWrapperTableSourceType = "none"
    file_parameter_name: str | None = None
    table_name_parameter_name: str | None = None
    table_name: str | None = None
    columns: Sequence[int] = ()
    scaling: Mapping[str, Any] = field(default_factory=dict)
    interpolation: OMWrapperInterpolationIntent = "none"
    extrapolation: OMWrapperExtrapolationIntent = "none"
    result_mappings: Sequence[OMWrapperResultMapping] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)
    generated_wrapper: bool = False
    diagnostic: str | None = None

    def __post_init__(self) -> None:
        spec_id = _require_safe_id(self.spec_id, "spec_id")
        binding_kind = _require_supported(
            self.binding_kind,
            supported=_SUPPORTED_BINDING_KINDS,
            field_name="binding_kind",
        )
        if self.generated_wrapper:
            raise OMWrapperRegistryError(
                "generated Modelica wrappers are not supported by the W1 registry"
            )
        table_source_type = _require_supported(
            self.table_source_type,
            supported=_SUPPORTED_TABLE_SOURCE_TYPES,
            field_name="table_source_type",
        )
        interpolation = _require_supported(
            self.interpolation,
            supported=_SUPPORTED_INTERPOLATION_INTENTS,
            field_name="interpolation",
        )
        extrapolation = _require_supported(
            self.extrapolation,
            supported=_SUPPORTED_EXTRAPOLATION_INTENTS,
            field_name="extrapolation",
        )
        original_modelica_class = _optional_modelica_reference(
            self.original_modelica_class,
            "original_modelica_class",
        )
        simulated_modelica_class = _optional_modelica_reference(
            self.simulated_modelica_class,
            "simulated_modelica_class",
        )
        wrapper_class = _optional_modelica_reference(self.wrapper_class, "wrapper_class")
        wrapper_source_path = _optional_wrapper_source_path(self.wrapper_source_path)
        target_input = _optional_modelica_variable_reference(
            self.target_input,
            "target_input",
        )
        file_parameter_name = _optional_modelica_reference(
            self.file_parameter_name,
            "file_parameter_name",
        )
        table_name_parameter_name = _optional_modelica_reference(
            self.table_name_parameter_name,
            "table_name_parameter_name",
        )
        table_name = _optional_modelica_identifier(self.table_name, "table_name")
        columns = _coerce_columns(self.columns)
        result_mappings = _coerce_result_mappings(self.result_mappings)
        diagnostic = (
            None
            if self.diagnostic is None
            else _require_non_empty_text(self.diagnostic, "diagnostic")
        )

        if binding_kind == "scalar_parameter_override":
            if original_modelica_class is None:
                raise OMWrapperRegistryError(
                    "scalar override specs require original_modelica_class"
                )
            if simulated_modelica_class is None:
                simulated_modelica_class = original_modelica_class
            if simulated_modelica_class != original_modelica_class:
                raise OMWrapperRegistryError(
                    "scalar override specs must simulate the original Modelica class"
                )
            if wrapper_class is not None or wrapper_source_path is not None:
                raise OMWrapperRegistryError(
                    "scalar override specs must not declare a wrapper class or source"
                )
            if target_input is None:
                raise OMWrapperRegistryError(
                    "scalar override specs require target_input"
                )
            if table_source_type != "none" or file_parameter_name is not None:
                raise OMWrapperRegistryError(
                    "scalar override specs must not declare table-file parameters"
                )
            if table_name_parameter_name is not None or table_name is not None or columns:
                raise OMWrapperRegistryError(
                    "scalar override specs must not declare table names or columns"
                )
            if interpolation != "none" or extrapolation != "none":
                raise OMWrapperRegistryError(
                    "scalar override specs must not declare table interpolation"
                )

        elif binding_kind == "explicit_table_file_wrapper":
            if wrapper_class is None:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require wrapper_class"
                )
            if simulated_modelica_class is None:
                simulated_modelica_class = wrapper_class
            if simulated_modelica_class != wrapper_class:
                raise OMWrapperRegistryError(
                    "explicit wrapper simulated_modelica_class must match wrapper_class"
                )
            if original_modelica_class == simulated_modelica_class:
                raise OMWrapperRegistryError(
                    "explicit wrapper specs must distinguish original and simulated classes"
                )
            if wrapper_source_path is None:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require wrapper_source_path"
                )
            if target_input is None:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require target_input"
                )
            if table_source_type != "combitimetable":
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs currently require table_source_type='combitimetable'"
                )
            if file_parameter_name is None:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require file_parameter_name"
                )
            if table_name_parameter_name is None:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require table_name_parameter_name"
                )
            if not columns:
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require at least one table column"
                )
            if interpolation == "none" or extrapolation == "none":
                raise OMWrapperRegistryError(
                    "explicit table-file wrapper specs require interpolation and extrapolation intent"
                )

        elif binding_kind == "unsupported":
            if original_modelica_class is None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs require original_modelica_class"
                )
            if target_input is None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs require target_input"
                )
            if diagnostic is None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs require diagnostic"
                )
            if simulated_modelica_class is not None or wrapper_class is not None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs must not declare simulated or wrapper classes"
                )
            if wrapper_source_path is not None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs must not declare wrapper_source_path"
                )
            if table_source_type != "none" or file_parameter_name is not None:
                raise OMWrapperRegistryError(
                    "unsupported binding specs must not declare table-file parameters"
                )
            if table_name_parameter_name is not None or table_name is not None or columns:
                raise OMWrapperRegistryError(
                    "unsupported binding specs must not declare table names or columns"
                )
            if interpolation != "none" or extrapolation != "none":
                raise OMWrapperRegistryError(
                    "unsupported binding specs must not declare table interpolation"
                )

        object.__setattr__(self, "spec_id", spec_id)
        object.__setattr__(self, "binding_kind", binding_kind)
        object.__setattr__(self, "original_modelica_class", original_modelica_class)
        object.__setattr__(self, "simulated_modelica_class", simulated_modelica_class)
        object.__setattr__(self, "wrapper_class", wrapper_class)
        object.__setattr__(self, "wrapper_source_path", wrapper_source_path)
        object.__setattr__(self, "target_input", target_input)
        object.__setattr__(self, "table_source_type", table_source_type)
        object.__setattr__(self, "file_parameter_name", file_parameter_name)
        object.__setattr__(self, "table_name_parameter_name", table_name_parameter_name)
        object.__setattr__(self, "table_name", table_name)
        object.__setattr__(self, "columns", columns)
        object.__setattr__(self, "scaling", MappingProxyType(dict(self.scaling)))
        object.__setattr__(self, "interpolation", interpolation)
        object.__setattr__(self, "extrapolation", extrapolation)
        object.__setattr__(self, "result_mappings", result_mappings)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "diagnostic", diagnostic)

    @property
    def simulates_original_class(self) -> bool:
        """Whether Direct OM should simulate the original class directly."""

        return (
            self.original_modelica_class is not None
            and self.simulated_modelica_class == self.original_modelica_class
        )

    @property
    def uses_wrapper_class(self) -> bool:
        """Whether Direct OM should simulate an explicit wrapper class."""

        return self.wrapper_class is not None

    @property
    def runtime_ready(self) -> bool:
        """Whether this spec describes an executable lower-level binding shape."""

        return self.binding_kind in {
            "scalar_parameter_override",
            "explicit_table_file_wrapper",
        }

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like provenance for this inert wrapper spec."""

        return {
            "spec_id": self.spec_id,
            "binding_kind": self.binding_kind,
            "original_modelica_class": self.original_modelica_class,
            "simulated_modelica_class": self.simulated_modelica_class,
            "wrapper_class": self.wrapper_class,
            "wrapper_source_path": None
            if self.wrapper_source_path is None
            else self.wrapper_source_path.as_posix(),
            "target_input": self.target_input,
            "table_source_type": self.table_source_type,
            "file_parameter_name": self.file_parameter_name,
            "table_name_parameter_name": self.table_name_parameter_name,
            "table_name": self.table_name,
            "columns": list(self.columns),
            "scaling": dict(self.scaling),
            "interpolation": self.interpolation,
            "extrapolation": self.extrapolation,
            "result_mappings": [
                mapping.to_metadata() for mapping in self.result_mappings
            ],
            "generated_wrapper": self.generated_wrapper,
            "diagnostic": self.diagnostic,
            "runtime_ready": self.runtime_ready,
            "simulates_original_class": self.simulates_original_class,
            "uses_wrapper_class": self.uses_wrapper_class,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class OMWrapperRegistry:
    """Immutable collection of inert Direct OM wrapper specs."""

    specs: Mapping[str, OMWrapperSpec] = field(default_factory=dict)

    def __post_init__(self) -> None:
        normalized: dict[str, OMWrapperSpec] = {}
        for key, spec in self.specs.items():
            if not isinstance(spec, OMWrapperSpec):
                raise OMWrapperRegistryError(
                    "OMWrapperRegistry entries must be OMWrapperSpec instances"
                )
            spec_id = _require_safe_id(key, "registry key")
            if spec_id != spec.spec_id:
                raise OMWrapperRegistryError(
                    f"registry key {spec_id!r} does not match spec_id {spec.spec_id!r}"
                )
            if spec_id in normalized:
                raise OMWrapperRegistryError(f"duplicate wrapper spec_id {spec_id!r}")
            normalized[spec_id] = spec
        object.__setattr__(self, "specs", MappingProxyType(normalized))

    def get(self, spec_id: str) -> OMWrapperSpec | None:
        """Return a wrapper spec by ID, if registered."""

        return self.specs.get(_require_safe_id(spec_id, "spec_id"))

    def require(self, spec_id: str) -> OMWrapperSpec:
        """Return a wrapper spec by ID or raise a registry error."""

        spec = self.get(spec_id)
        if spec is None:
            raise OMWrapperRegistryError(f"unknown wrapper spec_id {spec_id!r}")
        return spec

    def with_spec(self, spec: OMWrapperSpec) -> OMWrapperRegistry:
        """Return a new registry with one additional spec."""

        if spec.spec_id in self.specs:
            raise OMWrapperRegistryError(
                f"duplicate wrapper spec_id {spec.spec_id!r}"
            )
        return OMWrapperRegistry({**dict(self.specs), spec.spec_id: spec})

    def find_by_simulated_class(self, modelica_class: str) -> tuple[OMWrapperSpec, ...]:
        """Return registered specs that simulate the given Modelica class."""

        modelica_class = _require_modelica_reference(modelica_class, "modelica_class")
        return tuple(
            spec
            for spec in self.specs.values()
            if spec.simulated_modelica_class == modelica_class
        )


def scalar_parameter_override_spec(
    *,
    spec_id: str,
    modelica_class: str,
    parameter_name: str,
    result_mappings: Sequence[OMWrapperResultMapping] = (),
    provenance: Mapping[str, Any] | None = None,
) -> OMWrapperSpec:
    """Build an inert spec for direct scalar parameter/start overrides."""

    return OMWrapperSpec(
        spec_id=spec_id,
        binding_kind="scalar_parameter_override",
        original_modelica_class=modelica_class,
        simulated_modelica_class=modelica_class,
        target_input=parameter_name,
        result_mappings=result_mappings,
        provenance=dict(provenance or {}),
    )


def explicit_table_file_wrapper_spec(
    *,
    spec_id: str,
    wrapper_class: str,
    wrapper_source_path: str | Path,
    target_input: str,
    file_parameter_name: str,
    table_name_parameter_name: str,
    columns: Sequence[int],
    original_modelica_class: str | None = None,
    table_name: str | None = None,
    result_mappings: Sequence[OMWrapperResultMapping] = (),
    scaling: Mapping[str, Any] | None = None,
    interpolation: OMWrapperInterpolationIntent = "piecewise_constant",
    extrapolation: OMWrapperExtrapolationIntent = "hold",
    provenance: Mapping[str, Any] | None = None,
) -> OMWrapperSpec:
    """Build an inert spec for an explicit CombiTimeTable wrapper class."""

    return OMWrapperSpec(
        spec_id=spec_id,
        binding_kind="explicit_table_file_wrapper",
        original_modelica_class=original_modelica_class,
        simulated_modelica_class=wrapper_class,
        wrapper_class=wrapper_class,
        wrapper_source_path=wrapper_source_path,
        target_input=target_input,
        table_source_type="combitimetable",
        file_parameter_name=file_parameter_name,
        table_name_parameter_name=table_name_parameter_name,
        table_name=table_name,
        columns=columns,
        scaling=dict(scaling or {}),
        interpolation=interpolation,
        extrapolation=extrapolation,
        result_mappings=result_mappings,
        provenance=dict(provenance or {}),
    )


def unsupported_dynamic_target_spec(
    *,
    spec_id: str,
    modelica_class: str,
    target_input: str,
    diagnostic: str,
    provenance: Mapping[str, Any] | None = None,
) -> OMWrapperSpec:
    """Build an inert spec documenting an unsupported dynamic target."""

    return OMWrapperSpec(
        spec_id=spec_id,
        binding_kind="unsupported",
        original_modelica_class=modelica_class,
        target_input=target_input,
        diagnostic=diagnostic,
        provenance=dict(provenance or {}),
    )


def combitimetable_smoke_wrapper_spec() -> OMWrapperSpec:
    """Return the built-in explicit wrapper spec proven by the Phase 2C smoke."""

    return explicit_table_file_wrapper_spec(
        spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
        wrapper_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        wrapper_source_path=COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
        target_input="table.y[1]",
        file_parameter_name="inputFileName",
        table_name_parameter_name="inputTableName",
        table_name="u_in",
        columns=(2,),
        result_mappings=(OMWrapperResultMapping("y", output_alias="y"),),
        provenance={
            "phase": "External Layer vNext Phase W1",
            "source_wrapper_phase": "External Layer vNext Phase 2C",
            "input_trajectory_consumption": "real_openmodelica_optional_smoke",
            "generated_modelica_source": False,
        },
    )


def default_om_wrapper_registry() -> OMWrapperRegistry:
    """Return the default inert registry for built-in Direct OM wrapper specs."""

    spec = combitimetable_smoke_wrapper_spec()
    return OMWrapperRegistry({spec.spec_id: spec})


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMWrapperRegistryError(f"{field_name} must be a non-empty string")
    return value.strip()


def _require_safe_id(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if "/" in text or "\\" in text or ".." in text:
        raise OMWrapperRegistryError(
            f"{field_name} must not contain path separators or '..'"
        )
    return text


def _require_supported(
    value: object,
    *,
    supported: frozenset[str],
    field_name: str,
) -> str:
    if not isinstance(value, str) or value not in supported:
        choices = ", ".join(sorted(supported))
        raise OMWrapperRegistryError(
            f"unsupported {field_name} {value!r}; expected {choices}"
        )
    return value


def _require_modelica_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_REFERENCE.fullmatch(text):
        raise OMWrapperRegistryError(
            f"{field_name} must be a Modelica reference"
        )
    return text


def _optional_modelica_reference(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    return _require_modelica_reference(value, field_name)


def _require_modelica_variable_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_VARIABLE_REFERENCE.fullmatch(text):
        raise OMWrapperRegistryError(
            f"{field_name} must be a Modelica variable reference"
        )
    return text


def _optional_modelica_variable_reference(
    value: object,
    field_name: str,
) -> str | None:
    if value is None:
        return None
    return _require_modelica_variable_reference(value, field_name)


def _optional_modelica_identifier(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_IDENTIFIER.fullmatch(text):
        raise OMWrapperRegistryError(
            f"{field_name} must be a Modelica identifier"
        )
    return text


def _require_safe_alias(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_IDENTIFIER.fullmatch(text):
        raise OMWrapperRegistryError(
            f"{field_name} must be a simple identifier"
        )
    return text


def _optional_wrapper_source_path(value: str | Path | None) -> Path | None:
    if value is None:
        return None
    path = Path(value)
    if path.is_absolute():
        raise OMWrapperRegistryError("wrapper_source_path must be repository-relative")
    if any(part == ".." for part in path.parts):
        raise OMWrapperRegistryError("wrapper_source_path must not contain '..'")
    normalized = path.as_posix()
    if not normalized.startswith("core/models_mo/wrappers/"):
        raise OMWrapperRegistryError(
            "wrapper_source_path must live under core/models_mo/wrappers/"
        )
    return path


def _coerce_columns(values: Sequence[int]) -> tuple[int, ...]:
    if isinstance(values, (str, bytes)):
        raise OMWrapperRegistryError("columns must be a sequence of positive integers")
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMWrapperRegistryError(
            "columns must be a sequence of positive integers"
        ) from exc
    columns: list[int] = []
    for value in sequence:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise OMWrapperRegistryError(
                "columns must be positive integer column indexes"
            )
        columns.append(value)
    return tuple(columns)


def _coerce_result_mappings(
    values: Sequence[OMWrapperResultMapping],
) -> tuple[OMWrapperResultMapping, ...]:
    if isinstance(values, (str, bytes)):
        raise OMWrapperRegistryError(
            "result_mappings must be OMWrapperResultMapping instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMWrapperRegistryError(
            "result_mappings must be OMWrapperResultMapping instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMWrapperResultMapping):
            raise OMWrapperRegistryError(
                "result_mappings must be OMWrapperResultMapping instances"
            )
    return sequence


__all__ = [
    "COMBITIMETABLE_SMOKE_WRAPPER_CLASS",
    "COMBITIMETABLE_SMOKE_WRAPPER_SOURCE",
    "COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID",
    "OMWrapperBindingKind",
    "OMWrapperExtrapolationIntent",
    "OMWrapperInterpolationIntent",
    "OMWrapperRegistry",
    "OMWrapperRegistryError",
    "OMWrapperResultMapping",
    "OMWrapperSpec",
    "OMWrapperTableSourceType",
    "combitimetable_smoke_wrapper_spec",
    "default_om_wrapper_registry",
    "explicit_table_file_wrapper_spec",
    "scalar_parameter_override_spec",
    "unsupported_dynamic_target_spec",
]
