"""Versioned schema DTOs for Workbench simulation-builder sources."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic


SIMULATION_BUILDER_SCHEMA_VERSION = "0.1"
SIMULATION_BUILDER_SUFFIX = ".simulationbuilder.json"


class BuilderKind(StrEnum):
    """Supported advanced builder source categories."""

    BASIC_SIMULATION = "basic_simulation"
    SIMULATION_ENGINE = "simulation_engine"
    SWEEP_RUNNER = "sweep_runner"
    DOSING_DATASET = "dosing_dataset"
    STANDARD_STUDY = "standard_study"
    EXTERNAL_OM = "external_om"
    EXTERNAL_FMU = "external_fmu"


INTERNAL_BUILDER_KINDS = frozenset(
    {
        BuilderKind.BASIC_SIMULATION,
        BuilderKind.SIMULATION_ENGINE,
        BuilderKind.SWEEP_RUNNER,
        BuilderKind.DOSING_DATASET,
        BuilderKind.STANDARD_STUDY,
    }
)
EXTERNAL_BUILDER_KINDS = frozenset({BuilderKind.EXTERNAL_OM, BuilderKind.EXTERNAL_FMU})

_REQUIRED_MAPPING_SECTIONS = (
    "source",
    "model",
    "time",
    "parameters",
    "initial",
    "inputs",
    "execution",
    "generation",
)
_REQUIRED_TOP_LEVEL_KEYS = (
    "schema_version",
    "kind",
    "name",
    *_REQUIRED_MAPPING_SECTIONS,
    "outputs",
    "datasets",
)


@dataclass(frozen=True)
class SimulationBuilderGeneration:
    """Generated-artifact paths declared by a builder source."""

    python_path: str
    notebook_path: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "python_path", str(self.python_path))
        if self.notebook_path is not None:
            object.__setattr__(self, "notebook_path", str(self.notebook_path))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class SimulationBuilderSpec:
    """Immutable source DTO for one `*.simulationbuilder.json` artifact."""

    schema_version: str
    kind: BuilderKind
    name: str
    source: Mapping[str, Any]
    model: Mapping[str, Any]
    time: Mapping[str, Any]
    parameters: Mapping[str, Any]
    initial: Mapping[str, Any]
    inputs: Mapping[str, Any]
    outputs: tuple[str, ...]
    execution: Mapping[str, Any]
    datasets: tuple[Mapping[str, Any], ...]
    generation: SimulationBuilderGeneration
    study: Mapping[str, Any] | None = None
    sweep: Mapping[str, Any] | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        kind = self.kind if isinstance(self.kind, BuilderKind) else BuilderKind(str(self.kind))
        object.__setattr__(self, "kind", kind)
        for name in ("source", "model", "time", "parameters", "initial", "inputs", "execution"):
            object.__setattr__(self, name, _freeze_mapping(getattr(self, name)))
        object.__setattr__(self, "outputs", tuple(str(item) for item in self.outputs))
        object.__setattr__(
            self,
            "datasets",
            tuple(_freeze_mapping(item) for item in self.datasets),
        )
        if self.study is not None:
            object.__setattr__(self, "study", _freeze_mapping(self.study))
        if self.sweep is not None:
            object.__setattr__(self, "sweep", _freeze_mapping(self.sweep))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


def builder_spec_from_json_text(
    text: str,
    *,
    source_name: str | None = None,
) -> tuple[SimulationBuilderSpec | None, tuple[WorkbenchDiagnostic, ...]]:
    """Parse and validate builder JSON text without executing anything."""

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, (
            WorkbenchDiagnostic(
                severity="error",
                message=str(exc),
                stage=DiagnosticStage.PARSE,
                source_name=source_name,
                line=exc.lineno,
                column=exc.colno,
                raw_type=type(exc).__name__,
            ),
        )
    return builder_spec_from_mapping(raw, source_name=source_name)


def builder_spec_from_mapping(
    data: object,
    *,
    source_name: str | None = None,
) -> tuple[SimulationBuilderSpec | None, tuple[WorkbenchDiagnostic, ...]]:
    """Build a spec from a raw mapping after structural validation."""

    diagnostics = validate_builder_mapping(data, source_name=source_name)
    if any(item.severity == "error" for item in diagnostics):
        return None, diagnostics
    assert isinstance(data, Mapping)
    generation_data = data["generation"]
    assert isinstance(generation_data, Mapping)
    spec = SimulationBuilderSpec(
        schema_version=str(data["schema_version"]),
        kind=BuilderKind(str(data["kind"])),
        name=str(data["name"]),
        source=data["source"],
        model=data["model"],
        time=data["time"],
        parameters=data["parameters"],
        initial=data["initial"],
        inputs=data["inputs"],
        outputs=tuple(data["outputs"]),
        execution=data["execution"],
        datasets=tuple(data["datasets"]),
        generation=SimulationBuilderGeneration(
            python_path=str(generation_data["python_path"]),
            notebook_path=_optional_text(generation_data.get("notebook_path")),
            metadata=_mapping_or_empty(generation_data.get("metadata")),
        ),
        study=_optional_mapping(data.get("study")),
        sweep=_optional_mapping(data.get("sweep")),
        metadata=_mapping_or_empty(data.get("metadata")),
    )
    return spec, diagnostics


def validate_builder_mapping(
    data: object,
    *,
    source_name: str | None = None,
) -> tuple[WorkbenchDiagnostic, ...]:
    """Validate builder-source structure without importing models or executing runtimes."""

    diagnostics: list[WorkbenchDiagnostic] = []
    if not isinstance(data, Mapping):
        return (
            _diagnostic(
                "Simulation-builder source must be a JSON object.",
                section="ROOT",
                code="builder.root_type",
                source_name=source_name,
            ),
        )

    for key in _REQUIRED_TOP_LEVEL_KEYS:
        if key not in data:
            diagnostics.append(
                _diagnostic(
                    f"Missing required top-level key {key!r}.",
                    section="ROOT",
                    code=f"builder.missing.{key}",
                    source_name=source_name,
                )
            )

    version = data.get("schema_version")
    if version != SIMULATION_BUILDER_SCHEMA_VERSION:
        diagnostics.append(
            _diagnostic(
                f"Unsupported simulation-builder schema_version {version!r}; "
                f"expected {SIMULATION_BUILDER_SCHEMA_VERSION!r}.",
                section="SCHEMA",
                code="builder.schema_version",
                source_name=source_name,
            )
        )

    kind = _coerce_kind(data.get("kind"))
    if kind is None:
        diagnostics.append(
            _diagnostic(
                f"Unsupported builder kind {data.get('kind')!r}.",
                section="KIND",
                code="builder.kind",
                source_name=source_name,
            )
        )

    if not _non_empty_text(data.get("name")):
        diagnostics.append(
            _diagnostic(
                "Simulation-builder name must be a non-empty string.",
                section="NAME",
                code="builder.name",
                source_name=source_name,
            )
        )

    for section in _REQUIRED_MAPPING_SECTIONS:
        if section in data and not isinstance(data[section], Mapping):
            diagnostics.append(
                _diagnostic(
                    f"{section!r} must be a JSON object.",
                    section=section.upper(),
                    code=f"builder.{section}.type",
                    source_name=source_name,
                )
            )

    _validate_outputs(data.get("outputs"), diagnostics, source_name=source_name)
    _validate_datasets(data.get("datasets"), diagnostics, source_name=source_name)
    _validate_optional_mapping(data, "metadata", diagnostics, source_name=source_name)
    _validate_optional_mapping(data, "study", diagnostics, source_name=source_name)
    _validate_optional_mapping(data, "sweep", diagnostics, source_name=source_name)

    model = data.get("model")
    time = data.get("time")
    execution = data.get("execution")
    generation = data.get("generation")
    if isinstance(time, Mapping):
        _validate_time_grid(time, diagnostics, source_name=source_name)
    if isinstance(generation, Mapping):
        _validate_generation(generation, diagnostics, source_name=source_name)
    if kind is not None and isinstance(model, Mapping):
        _validate_kind_specific_model(kind, model, diagnostics, source_name=source_name)
    if kind is BuilderKind.SIMULATION_ENGINE and isinstance(execution, Mapping):
        if not _non_empty_text(execution.get("engine")):
            diagnostics.append(
                _diagnostic(
                    "simulation_engine builders must declare execution.engine.",
                    section="EXECUTION",
                    code="builder.execution.engine",
                    source_name=source_name,
                )
            )
    if kind is BuilderKind.SWEEP_RUNNER:
        if not isinstance(data.get("sweep"), Mapping):
            diagnostics.append(
                _diagnostic(
                    "sweep_runner builders must declare a sweep object.",
                    section="SWEEP",
                    code="builder.sweep.required",
                    source_name=source_name,
                )
            )
    if kind is BuilderKind.STANDARD_STUDY:
        if not isinstance(data.get("study"), Mapping):
            diagnostics.append(
                _diagnostic(
                    "standard_study builders must declare a study object.",
                    section="STUDY",
                    code="builder.study.required",
                    source_name=source_name,
                )
            )
    if kind is BuilderKind.DOSING_DATASET and _sequence_len(data.get("datasets")) == 0:
        diagnostics.append(
            _diagnostic(
                "dosing_dataset builders must declare at least one dataset.",
                section="DATASETS",
                code="builder.datasets.required",
                source_name=source_name,
            )
        )

    return tuple(diagnostics)


def builder_spec_to_mapping(spec: SimulationBuilderSpec) -> dict[str, Any]:
    """Convert a spec to deterministic JSON-compatible data."""

    data: dict[str, Any] = {
        "schema_version": spec.schema_version,
        "kind": spec.kind.value,
        "name": spec.name,
        "source": _jsonable(spec.source),
        "model": _jsonable(spec.model),
        "time": _jsonable(spec.time),
        "parameters": _jsonable(spec.parameters),
        "initial": _jsonable(spec.initial),
        "inputs": _jsonable(spec.inputs),
        "outputs": list(spec.outputs),
        "execution": _jsonable(spec.execution),
        "datasets": [_jsonable(item) for item in spec.datasets],
        "generation": {
            "python_path": spec.generation.python_path,
            **(
                {"notebook_path": spec.generation.notebook_path}
                if spec.generation.notebook_path is not None
                else {}
            ),
            "metadata": _jsonable(spec.generation.metadata),
        },
    }
    if spec.study is not None:
        data["study"] = _jsonable(spec.study)
    if spec.sweep is not None:
        data["sweep"] = _jsonable(spec.sweep)
    data["metadata"] = _jsonable(spec.metadata)
    return data


def builder_spec_to_json(spec: SimulationBuilderSpec) -> str:
    """Serialize a builder spec deterministically for source previews."""

    return json.dumps(builder_spec_to_mapping(spec), indent=2, ensure_ascii=True) + "\n"


def is_simulation_builder_path(path: str | Path) -> bool:
    """Return whether a path follows the builder source naming convention."""

    return str(Path(path).name).lower().endswith(SIMULATION_BUILDER_SUFFIX)


def is_internal_builder_kind(kind: BuilderKind | str) -> bool:
    """Return whether a builder kind targets internal PyxCybSim APIs."""

    return BuilderKind(str(kind)) in INTERNAL_BUILDER_KINDS


def is_external_builder_kind(kind: BuilderKind | str) -> bool:
    """Return whether a builder kind targets external model integration."""

    return BuilderKind(str(kind)) in EXTERNAL_BUILDER_KINDS


def _validate_outputs(
    value: object,
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    if not _is_sequence(value):
        diagnostics.append(
            _diagnostic(
                "'outputs' must be a JSON array of output names.",
                section="OUTPUTS",
                code="builder.outputs.type",
                source_name=source_name,
            )
        )
        return
    for item in value:
        if not _non_empty_text(item):
            diagnostics.append(
                _diagnostic(
                    "Output names must be non-empty strings.",
                    section="OUTPUTS",
                    code="builder.outputs.item",
                    source_name=source_name,
                )
            )


def _validate_datasets(
    value: object,
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    if not _is_sequence(value):
        diagnostics.append(
            _diagnostic(
                "'datasets' must be a JSON array of dataset objects.",
                section="DATASETS",
                code="builder.datasets.type",
                source_name=source_name,
            )
        )
        return
    for item in value:
        if not isinstance(item, Mapping):
            diagnostics.append(
                _diagnostic(
                    "Dataset entries must be JSON objects.",
                    section="DATASETS",
                    code="builder.datasets.item",
                    source_name=source_name,
                )
            )


def _validate_generation(
    generation: Mapping[str, Any],
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    python_path = generation.get("python_path")
    if not _non_empty_text(python_path):
        diagnostics.append(
            _diagnostic(
                "generation.python_path is required and must be a non-empty string.",
                section="GENERATION",
                code="builder.generation.python_path",
                source_name=source_name,
            )
        )
    elif not str(python_path).lower().endswith(".py"):
        diagnostics.append(
            _diagnostic(
                "generation.python_path must point to a .py artifact.",
                section="GENERATION",
                code="builder.generation.python_suffix",
                source_name=source_name,
            )
        )
    notebook_path = generation.get("notebook_path")
    if notebook_path is not None:
        if not _non_empty_text(notebook_path) or not str(notebook_path).lower().endswith(".ipynb"):
            diagnostics.append(
                _diagnostic(
                    "generation.notebook_path must point to an .ipynb artifact when declared.",
                    section="GENERATION",
                    code="builder.generation.notebook_suffix",
                    source_name=source_name,
                )
            )
    metadata = generation.get("metadata")
    if metadata is not None and not isinstance(metadata, Mapping):
        diagnostics.append(
            _diagnostic(
                "generation.metadata must be a JSON object when declared.",
                section="GENERATION",
                code="builder.generation.metadata",
                source_name=source_name,
            )
        )


def _validate_time_grid(
    time: Mapping[str, Any],
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    keys = set(time)
    has_explicit_times = bool(keys & {"times", "output_times"})
    has_start = bool(keys & {"start", "start_time"})
    has_stop = bool(keys & {"end", "stop", "stop_time"})
    has_step = bool(keys & {"dt", "step", "output_interval", "number_of_intervals"})
    if not (has_explicit_times or (has_start and has_stop and has_step)):
        diagnostics.append(
            _diagnostic(
                "time must declare either times/output_times or start/end plus dt/output_interval/number_of_intervals.",
                section="TIME",
                code="builder.time.grid",
                source_name=source_name,
            )
        )


def _validate_kind_specific_model(
    kind: BuilderKind,
    model: Mapping[str, Any],
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    if kind in INTERNAL_BUILDER_KINDS:
        has_module_factory = _non_empty_text(model.get("module")) and _non_empty_text(model.get("factory"))
        has_model_spec = _non_empty_text(model.get("model_spec_path"))
        has_model_id = _non_empty_text(model.get("model_id"))
        if not (has_module_factory or has_model_spec or has_model_id):
            diagnostics.append(
                _diagnostic(
                    "Internal builders require model.module + model.factory, model_spec_path, or model_id.",
                    section="MODEL",
                    code="builder.model.internal_reference",
                    source_name=source_name,
                )
            )
    elif kind is BuilderKind.EXTERNAL_OM:
        if not _non_empty_text(model.get("model_class")):
            diagnostics.append(
                _diagnostic(
                    "external_om builders require model.model_class.",
                    section="MODEL",
                    code="builder.model.om_class",
                    source_name=source_name,
                )
            )
    elif kind is BuilderKind.EXTERNAL_FMU and not _non_empty_text(model.get("fmu_path")):
        diagnostics.append(
            _diagnostic(
                "external_fmu builders require model.fmu_path.",
                section="MODEL",
                code="builder.model.fmu_path",
                source_name=source_name,
            )
        )


def _validate_optional_mapping(
    data: Mapping[str, Any],
    key: str,
    diagnostics: list[WorkbenchDiagnostic],
    *,
    source_name: str | None,
) -> None:
    if key in data and not isinstance(data[key], Mapping):
        diagnostics.append(
            _diagnostic(
                f"{key!r} must be a JSON object when declared.",
                section=key.upper(),
                code=f"builder.{key}.type",
                source_name=source_name,
            )
        )


def _diagnostic(
    message: str,
    *,
    section: str,
    code: str,
    source_name: str | None,
) -> WorkbenchDiagnostic:
    return WorkbenchDiagnostic(
        severity="error",
        message=message,
        stage=DiagnosticStage.VALIDATION,
        section=section,
        code=code,
        source_name=source_name,
        raw_type="SimulationBuilderValidation",
    )


def _coerce_kind(value: object) -> BuilderKind | None:
    try:
        return BuilderKind(str(value))
    except ValueError:
        return None


def _non_empty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_sequence(value: object) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray)


def _sequence_len(value: object) -> int:
    return len(value) if _is_sequence(value) else 0


def _optional_text(value: object) -> str | None:
    return None if value is None else str(value)


def _optional_mapping(value: object) -> Mapping[str, Any] | None:
    return None if value is None else _mapping_or_empty(value)


def _mapping_or_empty(value: object) -> Mapping[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _freeze_mapping(value: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType({str(key): _freeze_value(item) for key, item in dict(value).items()})


def _freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return _freeze_mapping(value)
    if _is_sequence(value):
        return tuple(_freeze_value(item) for item in value)
    return value


def _jsonable(value: Any) -> Any:
    if isinstance(value, BuilderKind):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if _is_sequence(value):
        return [_jsonable(item) for item in value]
    return value
