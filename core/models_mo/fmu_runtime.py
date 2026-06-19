"""Backend-neutral FMU metadata and runtime contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, Protocol

import zipfile
import xml.etree.ElementTree as ET


DiagnosticSeverity = Literal["info", "warning", "error"]


@dataclass(frozen=True)
class FMUDiagnostic:
    """Structured diagnostic emitted by FMU metadata/runtime helpers."""

    message: str
    severity: DiagnosticSeverity = "error"
    backend: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None


@dataclass(frozen=True)
class FMUVariableMetadata:
    """Backend-neutral description of one FMU variable."""

    name: str
    index: int
    value_reference: int | None = None
    causality: str | None = None
    variability: str | None = None
    initial: str | None = None
    variable_type: str | None = None
    unit: str | None = None
    description: str | None = None
    start: str | None = None


@dataclass(frozen=True)
class FMUModelMetadata:
    """Backend-neutral metadata for one inspected FMU artifact."""

    fmu_path: Path
    model_name: str | None
    fmi_version: str | None
    description: str | None = None
    generation_tool: str | None = None
    model_identifier: str | None = None
    default_start_time: float | None = None
    default_stop_time: float | None = None
    default_tolerance: float | None = None
    default_step_size: float | None = None
    variables: tuple[FMUVariableMetadata, ...] = ()
    has_model_exchange: bool | None = None
    has_co_simulation: bool | None = None
    has_scheduled_execution: bool | None = None
    provenance: Mapping[str, str] = field(default_factory=dict)
    inspection_source: str = "xml"
    diagnostics: tuple[FMUDiagnostic, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "fmu_path", Path(self.fmu_path))
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class FMURuntimeCapabilities:
    """Capabilities exposed by one FMU runtime backend."""

    backend_name: str
    supported_fmi_versions: tuple[str, ...] = ()
    supports_model_exchange: bool | None = None
    supports_co_simulation: bool | None = None
    supports_scheduled_execution: bool | None = False
    can_inspect_metadata: bool = False
    can_simulate: bool = False
    dependency_available: bool | None = None
    diagnostics: tuple[FMUDiagnostic, ...] = ()


@dataclass(frozen=True)
class FMUSimulationRequest:
    """Backend-neutral request to simulate one FMU artifact."""

    fmu_path: Path
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: tuple[float, ...] | None = None
    start_values: Mapping[str, Any] = field(default_factory=dict)
    input_trajectories: Mapping[str, Any] = field(default_factory=dict)
    output_variables: tuple[str, ...] = ()
    backend: str = "fmpy"
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    label: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "fmu_path", Path(self.fmu_path))
        object.__setattr__(self, "start_time", float(self.start_time))
        object.__setattr__(self, "stop_time", float(self.stop_time))
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        object.__setattr__(self, "start_values", MappingProxyType(dict(self.start_values)))
        object.__setattr__(self, "input_trajectories", MappingProxyType(dict(self.input_trajectories)))
        object.__setattr__(self, "output_variables", tuple(self.output_variables))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))


@dataclass(frozen=True)
class FMUSimulationResult:
    """Backend-neutral normalized result for one FMU simulation."""

    time: tuple[float, ...]
    variables: Mapping[str, tuple[Any, ...]]
    backend_name: str
    fmu_path: Path
    request: FMUSimulationRequest
    metadata: FMUModelMetadata | None = None
    diagnostics: tuple[FMUDiagnostic, ...] = ()
    success: bool = True
    provenance: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "time", tuple(float(t) for t in self.time))
        object.__setattr__(
            self,
            "variables",
            MappingProxyType({name: tuple(values) for name, values in self.variables.items()}),
        )
        object.__setattr__(self, "fmu_path", Path(self.fmu_path))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


class FMURuntimeBackend(Protocol):
    """Small runtime protocol for single-FMU metadata and simulation backends."""

    @property
    def capabilities(self) -> FMURuntimeCapabilities:
        ...

    def inspect_metadata(self, fmu_path: str | Path) -> FMUModelMetadata:
        ...

    def simulate(self, request: FMUSimulationRequest) -> FMUSimulationResult:
        ...


def read_model_description_xml(fmu_path: str | Path) -> str:
    """Read ``modelDescription.xml`` from an FMU without optional FMI backends."""
    with zipfile.ZipFile(Path(fmu_path), "r") as zf:
        return zf.read("modelDescription.xml").decode("utf-8", errors="replace")


def inspect_fmu_xml(fmu_path: str | Path) -> FMUModelMetadata:
    """Inspect FMU metadata from ``modelDescription.xml`` only."""
    fmu_path = Path(fmu_path)
    root = ET.fromstring(read_model_description_xml(fmu_path))
    ns = _namespace(root)

    model_exchange = root.find(f"{ns}ModelExchange")
    co_simulation = root.find(f"{ns}CoSimulation")
    scheduled_execution = root.find(f"{ns}ScheduledExecution")
    default_experiment = root.find(f"{ns}DefaultExperiment")
    variables_parent = root.find(f"{ns}ModelVariables")

    model_identifier = _first_present(
        _attr(model_exchange, "modelIdentifier"),
        _attr(co_simulation, "modelIdentifier"),
        _attr(scheduled_execution, "modelIdentifier"),
    )

    variables: list[FMUVariableMetadata] = []
    if variables_parent is not None:
        for index, scalar in enumerate(variables_parent.findall(f"{ns}ScalarVariable")):
            type_element = _first_child_element(scalar)
            variables.append(
                FMUVariableMetadata(
                    name=scalar.attrib.get("name", ""),
                    index=index,
                    value_reference=_to_int(scalar.attrib.get("valueReference")),
                    causality=scalar.attrib.get("causality"),
                    variability=scalar.attrib.get("variability"),
                    initial=scalar.attrib.get("initial"),
                    variable_type=_strip_namespace(type_element.tag) if type_element is not None else None,
                    unit=_attr(type_element, "unit"),
                    description=scalar.attrib.get("description"),
                    start=_attr(type_element, "start"),
                )
            )

    return FMUModelMetadata(
        fmu_path=fmu_path,
        model_name=root.attrib.get("modelName"),
        fmi_version=root.attrib.get("fmiVersion"),
        description=root.attrib.get("description"),
        generation_tool=root.attrib.get("generationTool"),
        model_identifier=model_identifier,
        default_start_time=_to_float(_attr(default_experiment, "startTime")),
        default_stop_time=_to_float(_attr(default_experiment, "stopTime")),
        default_tolerance=_to_float(_attr(default_experiment, "tolerance")),
        default_step_size=_to_float(_attr(default_experiment, "stepSize")),
        variables=tuple(variables),
        has_model_exchange=model_exchange is not None,
        has_co_simulation=co_simulation is not None,
        has_scheduled_execution=scheduled_execution is not None,
        provenance={"fmu_path": str(fmu_path), "source": "modelDescription.xml"},
        inspection_source="xml",
    )


class FMPyRuntimeBackend:
    """Single-FMU runtime backend implemented with FMPy."""

    backend_name = "fmpy"

    @property
    def capabilities(self) -> FMURuntimeCapabilities:
        available = True
        diagnostics: tuple[FMUDiagnostic, ...] = ()
        try:
            self._require_fmpy()
        except ModuleNotFoundError as exc:
            available = False
            diagnostics = (
                FMUDiagnostic(
                    message=str(exc),
                    backend=self.backend_name,
                    exception_type=type(exc).__name__,
                    exception_message=str(exc),
                ),
            )
        return FMURuntimeCapabilities(
            backend_name=self.backend_name,
            supported_fmi_versions=("1.0", "2.0", "3.0"),
            supports_model_exchange=True,
            supports_co_simulation=True,
            supports_scheduled_execution=False,
            can_inspect_metadata=available,
            can_simulate=available,
            dependency_available=available,
            diagnostics=diagnostics,
        )

    def inspect_metadata(self, fmu_path: str | Path) -> FMUModelMetadata:
        """Return XML metadata with FMPy availability recorded as provenance."""
        self._require_fmpy()
        xml_metadata = inspect_fmu_xml(fmu_path)
        provenance = dict(xml_metadata.provenance)
        provenance["backend"] = self.backend_name
        return FMUModelMetadata(
            fmu_path=xml_metadata.fmu_path,
            model_name=xml_metadata.model_name,
            fmi_version=xml_metadata.fmi_version,
            description=xml_metadata.description,
            generation_tool=xml_metadata.generation_tool,
            model_identifier=xml_metadata.model_identifier,
            default_start_time=xml_metadata.default_start_time,
            default_stop_time=xml_metadata.default_stop_time,
            default_tolerance=xml_metadata.default_tolerance,
            default_step_size=xml_metadata.default_step_size,
            variables=xml_metadata.variables,
            has_model_exchange=xml_metadata.has_model_exchange,
            has_co_simulation=xml_metadata.has_co_simulation,
            has_scheduled_execution=xml_metadata.has_scheduled_execution,
            provenance=provenance,
            inspection_source=self.backend_name,
            diagnostics=xml_metadata.diagnostics,
        )

    def simulate(self, request: FMUSimulationRequest) -> FMUSimulationResult:
        """Simulate one FMU with FMPy and normalize the structured-array result."""
        fmpy = self._require_fmpy()
        if request.input_trajectories:
            raise NotImplementedError(
                "FMPy input trajectory normalization is reserved for a later FMU runtime phase."
            )

        step_size = request.output_interval
        if step_size is None:
            step_size = request.backend_options.get("step_size")
        if step_size is None and request.output_times is not None and len(request.output_times) > 1:
            step_size = request.output_times[1] - request.output_times[0]

        kwargs: dict[str, Any] = {
            "filename": str(request.fmu_path),
            "start_time": request.start_time,
            "stop_time": request.stop_time,
            "output": list(request.output_variables) if request.output_variables else None,
            "start_values": dict(request.start_values),
        }
        if step_size is not None:
            kwargs["step_size"] = float(step_size)

        allowed_options = {
            "solver",
            "relative_tolerance",
            "absolute_tolerance",
            "debug_logging",
            "fmi_type",
            "output_interval",
            "record_events",
            "validate",
            "visible",
        }
        for key, value in request.backend_options.items():
            if key in allowed_options and value is not None:
                kwargs[key] = value

        try:
            raw_result = fmpy.simulate_fmu(**kwargs)
        except TypeError:
            for key in ("fmi_type", "absolute_tolerance", "debug_logging", "validate", "visible"):
                kwargs.pop(key, None)
            raw_result = fmpy.simulate_fmu(**kwargs)
        metadata = inspect_fmu_xml(request.fmu_path)
        time, variables = _normalize_structured_result(raw_result)
        return FMUSimulationResult(
            time=time,
            variables=variables,
            backend_name=self.backend_name,
            fmu_path=request.fmu_path,
            request=request,
            metadata=metadata,
            provenance={"backend": self.backend_name, "source": "fmpy.simulate_fmu"},
            success=True,
        )

    @staticmethod
    def _require_fmpy() -> Any:
        try:
            import fmpy
        except Exception as exc:
            raise ModuleNotFoundError(
                "FMPy is required for FMPy-backed FMU runtime operations. "
                "Install with 'conda install -c conda-forge fmpy' or enable the PyxCybSim fmi extra."
            ) from exc
        return fmpy


def simulate_fmu_with_fmpy(request: FMUSimulationRequest) -> FMUSimulationResult:
    """Convenience wrapper for the first concrete optional FMU runtime backend."""
    return FMPyRuntimeBackend().simulate(request)


def _normalize_structured_result(result: Any) -> tuple[tuple[float, ...], dict[str, tuple[Any, ...]]]:
    names = getattr(getattr(result, "dtype", None), "names", None)
    if not names or "time" not in names:
        raise ValueError("FMPy simulation result must be a structured array with a 'time' field.")
    time = tuple(float(value) for value in result["time"])
    variables = {name: tuple(result[name]) for name in names if name != "time"}
    return time, variables


def _namespace(element: ET.Element) -> str:
    if element.tag.startswith("{"):
        return element.tag.split("}")[0] + "}"
    return ""


def _strip_namespace(tag: str) -> str:
    return tag.split("}", 1)[1] if tag.startswith("{") else tag


def _first_child_element(element: ET.Element) -> ET.Element | None:
    for child in element:
        return child
    return None


def _attr(element: ET.Element | None, name: str) -> str | None:
    if element is None:
        return None
    return element.attrib.get(name)


def _first_present(*values: str | None) -> str | None:
    for value in values:
        if value:
            return value
    return None


def _to_float(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _to_int(value: str | None) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError:
        return None


__all__ = [
    "FMPyRuntimeBackend",
    "FMUDiagnostic",
    "FMUModelMetadata",
    "FMURuntimeBackend",
    "FMURuntimeCapabilities",
    "FMUSimulationRequest",
    "FMUSimulationResult",
    "FMUVariableMetadata",
    "inspect_fmu_xml",
    "read_model_description_xml",
    "simulate_fmu_with_fmpy",
]
