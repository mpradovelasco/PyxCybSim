"""Private helpers for direct OpenModelica variable metadata scaffolding."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal, Mapping, Protocol, Sequence


NormalizedOMUnitSource = Literal[
    "request",
    "openmodelica_metadata",
    "result_file_metadata",
    "modelica_si_fallback",
    "unknown",
]
LegacyOMUnitSource = Literal["user", "openmodelica", "modelica_si_default"]
OMMetadataSource = Literal["openmodelica_metadata", "unknown"]
DiagnosticSeverity = Literal["info", "warning", "error"]


_LEGACY_UNIT_SOURCE_MAP: Mapping[str, NormalizedOMUnitSource] = {
    "user": "request",
    "openmodelica": "openmodelica_metadata",
    "modelica_si_default": "modelica_si_fallback",
}
_NORMALIZED_UNIT_SOURCES = {
    "request",
    "openmodelica_metadata",
    "result_file_metadata",
    "modelica_si_fallback",
    "unknown",
}


class _OMControllerLike(Protocol):
    def send(
        self,
        expression: str,
        *,
        parsed: bool = True,
        false_is_error: bool = True,
    ) -> Any:
        ...


@dataclass(frozen=True)
class OMMetadataDiagnostic:
    """Diagnostic emitted by optional OM metadata scaffolding."""

    message: str
    severity: DiagnosticSeverity = "warning"
    command: str | None = None
    raw_result: Any = None
    source: str = "metadata"
    exception_type: str | None = None
    exception_message: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMVariableMetadata:
    """Best-effort metadata for one direct OM variable."""

    name: str
    unit: str | None = None
    unit_source: NormalizedOMUnitSource = "unknown"
    display_unit: str | None = None
    quantity: str | None = None
    description: str | None = None
    variability: str | None = None
    causality: str | None = None
    source: OMMetadataSource = "unknown"
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("OMVariableMetadata.name must be non-empty.")
        object.__setattr__(self, "unit_source", normalize_unit_source(self.unit_source))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMMetadataLookup:
    """Collection of optional metadata and non-fatal diagnostics."""

    variables: Mapping[str, OMVariableMetadata] = field(default_factory=dict)
    diagnostics: tuple[OMMetadataDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", MappingProxyType(dict(self.variables)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def normalize_unit_source(value: str | None) -> NormalizedOMUnitSource:
    """Normalize current and legacy direct OM unit-source values."""
    if value is None:
        return "unknown"
    text = str(value).strip()
    if text in _LEGACY_UNIT_SOURCE_MAP:
        return _LEGACY_UNIT_SOURCE_MAP[text]
    if text in _NORMALIZED_UNIT_SOURCES:
        return text  # type: ignore[return-value]
    raise ValueError(
        "unit_source must be one of 'request', 'openmodelica_metadata', "
        "'result_file_metadata', 'modelica_si_fallback', or 'unknown'."
    )


def query_openmodelica_variable_metadata(
    controller: _OMControllerLike,
    *,
    model_class: str,
    variable_names: Sequence[str],
) -> OMMetadataLookup:
    """Best-effort OpenModelica metadata query for fake-tested scaffolding.

    OpenModelica metadata for flattened variables is not reliable enough to be
    mandatory. This helper treats every failed or empty query as a warning and
    returns whatever small pieces can be recovered.
    """
    metadata: dict[str, OMVariableMetadata] = {}
    diagnostics: list[OMMetadataDiagnostic] = []

    for variable_name in tuple(str(name) for name in variable_names):
        fields: dict[str, str | None] = {}
        commands = {
            "unit": f"getComponentModifierValue({model_class}, {variable_name}.unit)",
            "display_unit": f"getComponentModifierValue({model_class}, {variable_name}.displayUnit)",
            "quantity": f"getComponentModifierValue({model_class}, {variable_name}.quantity)",
            "description": f"getComponentComment({model_class}, {variable_name})",
        }
        for field_name, command in commands.items():
            result = controller.send(command, parsed=True, false_is_error=False)
            diagnostics.extend(_diagnostics_from_result(result, command=command, variable_name=variable_name))
            fields[field_name] = _clean_metadata_value(getattr(result, "parsed_value", None))

        if any(value is not None for value in fields.values()):
            metadata[variable_name] = OMVariableMetadata(
                name=variable_name,
                unit=fields["unit"],
                unit_source="openmodelica_metadata" if fields["unit"] is not None else "unknown",
                display_unit=fields["display_unit"],
                quantity=fields["quantity"],
                description=fields["description"],
                source="openmodelica_metadata",
                provenance={"commands": commands},
            )

    return OMMetadataLookup(
        variables=metadata,
        diagnostics=tuple(diagnostics),
        provenance={"metadata_query_policy": "best_effort_openmodelica"},
    )


def _diagnostics_from_result(
    result: Any,
    *,
    command: str,
    variable_name: str,
) -> tuple[OMMetadataDiagnostic, ...]:
    diagnostics = []
    for diagnostic in getattr(result, "diagnostics", ()) or ():
        diagnostics.append(
            OMMetadataDiagnostic(
                message=str(getattr(diagnostic, "message", "OpenModelica metadata query failed.")),
                severity="warning",
                command=getattr(diagnostic, "expression", None) or command,
                raw_result=getattr(result, "raw_response", None),
                source="metadata",
                exception_type=getattr(diagnostic, "exception_type", None),
                exception_message=getattr(diagnostic, "exception_message", None),
                provenance={"variable": variable_name},
            )
        )
    return tuple(diagnostics)


def _clean_metadata_value(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip().strip('"').strip()
    if text in {"", '""'}:
        return None
    return text


__all__ = [
    "LegacyOMUnitSource",
    "NormalizedOMUnitSource",
    "OMMetadataDiagnostic",
    "OMMetadataLookup",
    "OMMetadataSource",
    "OMVariableMetadata",
    "normalize_unit_source",
    "query_openmodelica_variable_metadata",
]
