"""Pure external model adapter contracts for Modelica/FMU results."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, Protocol, Sequence

from .fmu_runtime import FMUModelMetadata, FMUSimulationResult, FMUVariableMetadata


DiagnosticSeverity = Literal["info", "warning", "error"]
ExternalModelFamily = Literal["fmu", "openmodelica", "external"]
ExternalVariableRole = Literal["time", "state", "output", "input", "parameter", "local", "unknown"]


@dataclass(frozen=True)
class ExternalDiagnostic:
    """Backend-neutral diagnostic preserved by external result adapters."""

    message: str
    severity: DiagnosticSeverity = "error"
    backend: str | None = None
    source: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None


@dataclass(frozen=True)
class ExternalModelRef:
    """Reference to an external model artifact or class without execution behavior."""

    name: str
    backend_family: ExternalModelFamily = "external"
    artifact_path: Path | None = None
    source_model_name: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("External model name must be non-empty.")
        if self.backend_family not in {"fmu", "openmodelica", "external"}:
            raise ValueError("backend_family must be 'fmu', 'openmodelica', or 'external'.")
        if self.artifact_path is not None:
            object.__setattr__(self, "artifact_path", Path(self.artifact_path))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalVariableRef:
    """Normalized reference to one external model variable."""

    external_name: str
    name: str | None = None
    role: ExternalVariableRole = "unknown"
    unit: str | None = None
    description: str | None = None
    value_reference: int | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)
    required: bool = True

    def __post_init__(self) -> None:
        if not self.external_name or not self.external_name.strip():
            raise ValueError("External variable name must be non-empty.")
        if self.name is None:
            object.__setattr__(self, "name", self.external_name)
        if self.role not in {"time", "state", "output", "input", "parameter", "local", "unknown"}:
            raise ValueError(
                "role must be one of 'time', 'state', 'output', 'input', "
                "'parameter', 'local', or 'unknown'."
            )
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalSimulationSpec:
    """Inert external simulation specification before scenario execution exists."""

    model: ExternalModelRef
    start_time: float
    stop_time: float
    requested_outputs: tuple[str | ExternalVariableRef, ...] = ()
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_name: str = "fmpy"
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "start_time", float(self.start_time))
        object.__setattr__(self, "stop_time", float(self.stop_time))
        object.__setattr__(self, "requested_outputs", tuple(self.requested_outputs))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalSimulationOutcome:
    """Normalized external model outcome suitable for future scenario adapters."""

    t: tuple[float, ...]
    values: Mapping[str, tuple[Any, ...]]
    variables: tuple[ExternalVariableRef, ...]
    model: ExternalModelRef
    backend_name: str
    diagnostics: tuple[ExternalDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)
    success: bool = True
    metadata: FMUModelMetadata | None = None
    spec: ExternalSimulationSpec | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "t", tuple(float(t) for t in self.t))
        normalized_values = {name: tuple(values) for name, values in self.values.items()}
        object.__setattr__(self, "values", MappingProxyType(normalized_values))
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        expected_len = len(self.t)
        for name, values in self.values.items():
            if len(values) != expected_len:
                raise ValueError(
                    f"External variable {name!r} has {len(values)} samples, "
                    f"expected {expected_len} to match the time vector."
                )

    @property
    def units(self) -> Mapping[str, str | None]:
        """Return normalized variable units keyed by PyxCybSim-facing name."""
        return MappingProxyType({str(variable.name): variable.unit for variable in self.variables})


class ExternalAdapterError(RuntimeError):
    """Raised when a backend result cannot be adapted into a valid external outcome."""

    def __init__(self, message: str, diagnostics: Sequence[ExternalDiagnostic] = ()):
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


class ExternalResultAdapter(Protocol):
    """Protocol for pure result adapters."""

    def from_fmu_result(
        self,
        result: FMUSimulationResult,
        spec: ExternalSimulationSpec | None = None,
        *,
        requested_outputs: Sequence[str | ExternalVariableRef] | None = None,
    ) -> ExternalSimulationOutcome:
        ...


class DefaultExternalResultAdapter:
    """Default pure adapter from PyxCybSim FMU results to external outcomes."""

    def from_fmu_result(
        self,
        result: FMUSimulationResult,
        spec: ExternalSimulationSpec | None = None,
        *,
        requested_outputs: Sequence[str | ExternalVariableRef] | None = None,
    ) -> ExternalSimulationOutcome:
        """Convert a successful ``FMUSimulationResult`` to an external outcome."""
        diagnostics = tuple(_diagnostic_from_fmu(item) for item in result.diagnostics)
        if not result.success:
            raise ExternalAdapterError(
                "Cannot adapt unsuccessful FMU simulation result.",
                diagnostics=diagnostics,
            )

        metadata = result.metadata
        model = _model_ref_from_fmu_result(result, spec=spec)
        requested = tuple(requested_outputs if requested_outputs is not None else (spec.requested_outputs if spec else ()))
        selected = _select_variables(
            result.variables,
            metadata=metadata,
            requested_outputs=requested,
        )
        variables = tuple(selected.values())
        values = {str(variable.name): tuple(result.variables[variable.external_name]) for variable in variables}

        provenance: dict[str, Any] = {
            "backend": result.backend_name,
            "fmu_path": str(result.fmu_path),
        }
        provenance.update(dict(result.provenance))
        if spec is not None:
            provenance["spec"] = dict(spec.provenance)
        if metadata is not None:
            provenance["metadata_source"] = metadata.inspection_source
            provenance["metadata"] = dict(metadata.provenance)

        return ExternalSimulationOutcome(
            t=result.time,
            values=values,
            variables=variables,
            model=model,
            backend_name=result.backend_name,
            diagnostics=diagnostics,
            provenance=provenance,
            success=True,
            metadata=metadata,
            spec=spec,
        )


def external_model_ref_from_fmu_metadata(metadata: FMUModelMetadata) -> ExternalModelRef:
    """Create an inert external model reference from FMU metadata."""
    provenance = {
        "fmu_path": str(metadata.fmu_path),
        "inspection_source": metadata.inspection_source,
        **dict(metadata.provenance),
    }
    return ExternalModelRef(
        name=metadata.model_name or metadata.fmu_path.stem,
        backend_family="fmu",
        artifact_path=metadata.fmu_path,
        source_model_name=metadata.model_name,
        provenance=provenance,
    )


def external_variable_ref_from_fmu_metadata(variable: FMUVariableMetadata) -> ExternalVariableRef:
    """Create an inert external variable reference from FMU variable metadata."""
    return ExternalVariableRef(
        external_name=variable.name,
        name=variable.name,
        role=_role_from_fmu_variable(variable),
        unit=variable.unit,
        description=variable.description,
        value_reference=variable.value_reference,
        provenance={
            "source": "fmu_metadata",
            "index": variable.index,
            "causality": variable.causality,
            "variability": variable.variability,
            "initial": variable.initial,
            "variable_type": variable.variable_type,
        },
    )


def external_outcome_from_fmu_result(
    result: FMUSimulationResult,
    spec: ExternalSimulationSpec | None = None,
    *,
    requested_outputs: Sequence[str | ExternalVariableRef] | None = None,
) -> ExternalSimulationOutcome:
    """Convenience pure conversion from FMU runtime result to external outcome."""
    return DefaultExternalResultAdapter().from_fmu_result(
        result,
        spec=spec,
        requested_outputs=requested_outputs,
    )


def _model_ref_from_fmu_result(
    result: FMUSimulationResult,
    *,
    spec: ExternalSimulationSpec | None,
) -> ExternalModelRef:
    if spec is not None:
        return spec.model
    if result.metadata is not None:
        return external_model_ref_from_fmu_metadata(result.metadata)
    return ExternalModelRef(
        name=result.fmu_path.stem,
        backend_family="fmu",
        artifact_path=result.fmu_path,
        provenance={"fmu_path": str(result.fmu_path), **dict(result.provenance)},
    )


def _select_variables(
    result_variables: Mapping[str, tuple[Any, ...]],
    *,
    metadata: FMUModelMetadata | None,
    requested_outputs: Sequence[str | ExternalVariableRef],
) -> Mapping[str, ExternalVariableRef]:
    metadata_by_name = {variable.name: variable for variable in metadata.variables} if metadata else {}
    if requested_outputs:
        selected: dict[str, ExternalVariableRef] = {}
        missing_required: list[str] = []
        for item in requested_outputs:
            variable_ref = _resolve_requested_variable(item, metadata_by_name)
            if variable_ref.external_name not in result_variables:
                if variable_ref.required:
                    missing_required.append(variable_ref.external_name)
                continue
            selected[variable_ref.external_name] = variable_ref
        if missing_required:
            raise ExternalAdapterError(
                "Missing requested external variable(s): " + ", ".join(sorted(missing_required))
            )
        return MappingProxyType(selected)

    selected = {}
    for name in result_variables:
        fmu_variable = metadata_by_name.get(name)
        if fmu_variable is not None:
            selected[name] = external_variable_ref_from_fmu_metadata(fmu_variable)
        else:
            selected[name] = ExternalVariableRef(external_name=name, name=name)
    return MappingProxyType(selected)


def _resolve_requested_variable(
    item: str | ExternalVariableRef,
    metadata_by_name: Mapping[str, FMUVariableMetadata],
) -> ExternalVariableRef:
    if isinstance(item, ExternalVariableRef):
        return item
    fmu_variable = metadata_by_name.get(item)
    if fmu_variable is not None:
        return external_variable_ref_from_fmu_metadata(fmu_variable)
    return ExternalVariableRef(external_name=item, name=item)


def _role_from_fmu_variable(variable: FMUVariableMetadata) -> ExternalVariableRole:
    causality = (variable.causality or "").lower()
    if causality == "input":
        return "input"
    if causality == "parameter":
        return "parameter"
    if causality == "output":
        return "output"
    if causality in {"local", "calculatedparameter", "independent"}:
        return "local"
    return "unknown"


def _diagnostic_from_fmu(diagnostic: Any) -> ExternalDiagnostic:
    return ExternalDiagnostic(
        message=str(getattr(diagnostic, "message", diagnostic)),
        severity=getattr(diagnostic, "severity", "error"),
        backend=getattr(diagnostic, "backend", None),
        source="fmu_runtime",
        exception_type=getattr(diagnostic, "exception_type", None),
        exception_message=getattr(diagnostic, "exception_message", None),
    )


__all__ = [
    "DefaultExternalResultAdapter",
    "ExternalAdapterError",
    "ExternalDiagnostic",
    "ExternalModelRef",
    "ExternalResultAdapter",
    "ExternalSimulationOutcome",
    "ExternalSimulationSpec",
    "ExternalVariableRef",
    "external_model_ref_from_fmu_metadata",
    "external_outcome_from_fmu_result",
    "external_variable_ref_from_fmu_metadata",
]
