"""Direct OpenModelica input trajectory preparation helpers.

This module prepares external, Modelica-oriented input trajectory artifacts.
It does not compile PyxCybSim dose events, rewrite Modelica sources, or claim
that a model consumed the generated files.
"""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

OMInputTrajectoryInterpolation = Literal["piecewise_constant"]
OMInputTrajectoryExtrapolation = Literal["hold", "error"]
OMInputTrajectoryBindingMode = Literal["table_file_parameter"]
OMInputTrajectoryFileOwnership = Literal["runtime_owned", "caller_owned"]
OMInputTrajectoryTableFormat = Literal["csv", "modelica_text"]

_SUPPORTED_INTERPOLATIONS: frozenset[str] = frozenset({"piecewise_constant"})
_SUPPORTED_EXTRAPOLATIONS: frozenset[str] = frozenset({"hold", "error"})
_SUPPORTED_BINDING_MODES: frozenset[str] = frozenset({"table_file_parameter"})
_SUPPORTED_TABLE_FORMATS: frozenset[str] = frozenset({"csv", "modelica_text"})
_SUPPORTED_UNIT_SOURCES: frozenset[str] = frozenset(
    {"request", "user", "external", "model", "metadata", "unknown"}
)
_MODELICA_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MODELICA_REFERENCE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")


class OMInputTrajectoryError(ValueError):
    """Raised when direct OM input trajectory preparation is invalid."""


@dataclass(frozen=True)
class OMInputTrajectoryPoint:
    """One scalar time/value sample for an OpenModelica input trajectory."""

    time: float
    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "time", _coerce_scalar_number(self.time, "time"))
        object.__setattr__(self, "value", _coerce_scalar_number(self.value, "value"))


@dataclass(frozen=True)
class OMInputTrajectoryBinding:
    """Explicit Modelica binding metadata for a prepared trajectory file."""

    modelica_binding: str
    mode: OMInputTrajectoryBindingMode = "table_file_parameter"
    table_name: str | None = None
    file_parameter_name: str | None = None
    table_name_parameter_name: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        binding = _require_modelica_reference(self.modelica_binding, "modelica_binding")
        mode = _require_supported(
            self.mode,
            supported=_SUPPORTED_BINDING_MODES,
            field_name="binding mode",
        )
        object.__setattr__(self, "modelica_binding", binding)
        object.__setattr__(self, "mode", mode)
        if self.table_name is not None:
            object.__setattr__(
                self,
                "table_name",
                _require_modelica_identifier(self.table_name, "table_name"),
            )
        if self.file_parameter_name is not None:
            object.__setattr__(
                self,
                "file_parameter_name",
                _require_modelica_reference(
                    self.file_parameter_name,
                    "file_parameter_name",
                ),
            )
        if self.table_name_parameter_name is not None:
            object.__setattr__(
                self,
                "table_name_parameter_name",
                _require_modelica_reference(
                    self.table_name_parameter_name,
                    "table_name_parameter_name",
                ),
            )
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class OMInputTrajectory:
    """A scalar direct-OM input trajectory prepared as an external table file."""

    trajectory_id: str
    modelica_binding: str
    time_values: Sequence[float]
    values: Sequence[float]
    interpolation: OMInputTrajectoryInterpolation = "piecewise_constant"
    extrapolation: OMInputTrajectoryExtrapolation = "hold"
    time_unit: str = ""
    value_unit: str = ""
    unit_source: str = "request"
    binding_mode: OMInputTrajectoryBindingMode = "table_file_parameter"
    table_name: str | None = None
    file_parameter_name: str | None = None
    table_name_parameter_name: str | None = None
    required: bool = True
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        trajectory_id = _require_safe_identifier(self.trajectory_id, "trajectory_id")
        modelica_binding = _require_modelica_reference(self.modelica_binding, "modelica_binding")
        interpolation = _require_supported(
            self.interpolation,
            supported=_SUPPORTED_INTERPOLATIONS,
            field_name="interpolation",
        )
        extrapolation = _require_supported(
            self.extrapolation,
            supported=_SUPPORTED_EXTRAPOLATIONS,
            field_name="extrapolation",
        )
        binding_mode = _require_supported(
            self.binding_mode,
            supported=_SUPPORTED_BINDING_MODES,
            field_name="binding mode",
        )
        time_unit = _require_non_empty_text(self.time_unit, "time_unit")
        value_unit = _require_non_empty_text(self.value_unit, "value_unit")
        unit_source = _require_supported(
            self.unit_source,
            supported=_SUPPORTED_UNIT_SOURCES,
            field_name="unit_source",
        )
        time_values = _coerce_scalar_sequence(self.time_values, "time_values")
        values = _coerce_scalar_sequence(self.values, "values")
        _validate_time_value_grid(time_values, values, trajectory_id=trajectory_id)
        table_name = (
            _derive_modelica_table_name(trajectory_id)
            if self.table_name is None
            else _require_modelica_identifier(self.table_name, "table_name")
        )
        file_parameter_name = (
            None
            if self.file_parameter_name is None
            else _require_modelica_reference(
                self.file_parameter_name,
                "file_parameter_name",
            )
        )
        table_name_parameter_name = (
            None
            if self.table_name_parameter_name is None
            else _require_modelica_reference(
                self.table_name_parameter_name,
                "table_name_parameter_name",
            )
        )

        object.__setattr__(self, "trajectory_id", trajectory_id)
        object.__setattr__(self, "modelica_binding", modelica_binding)
        object.__setattr__(self, "time_values", time_values)
        object.__setattr__(self, "values", values)
        object.__setattr__(self, "interpolation", interpolation)
        object.__setattr__(self, "extrapolation", extrapolation)
        object.__setattr__(self, "time_unit", time_unit)
        object.__setattr__(self, "value_unit", value_unit)
        object.__setattr__(self, "unit_source", unit_source)
        object.__setattr__(self, "binding_mode", binding_mode)
        object.__setattr__(self, "table_name", table_name)
        object.__setattr__(self, "file_parameter_name", file_parameter_name)
        object.__setattr__(self, "table_name_parameter_name", table_name_parameter_name)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def points(self) -> tuple[OMInputTrajectoryPoint, ...]:
        """Return trajectory samples as immutable point objects."""

        return tuple(
            OMInputTrajectoryPoint(time=time, value=value)
            for time, value in zip(self.time_values, self.values)
        )

    @property
    def binding(self) -> OMInputTrajectoryBinding:
        """Return explicit binding metadata for this trajectory."""

        return OMInputTrajectoryBinding(
            modelica_binding=self.modelica_binding,
            mode=self.binding_mode,
            table_name=self.table_name,
            file_parameter_name=self.file_parameter_name or self.modelica_binding,
            table_name_parameter_name=self.table_name_parameter_name,
            metadata={"trajectory_id": self.trajectory_id},
        )


@dataclass(frozen=True)
class OMInputTrajectoryFile:
    """Metadata for one generated direct-OM input trajectory table file."""

    trajectory_id: str
    modelica_binding: str
    binding_mode: OMInputTrajectoryBindingMode
    path: Path
    table_format: OMInputTrajectoryTableFormat
    table_name: str
    file_parameter_name: str | None
    table_name_parameter_name: str | None
    ownership: OMInputTrajectoryFileOwnership
    interpolation: OMInputTrajectoryInterpolation
    extrapolation: OMInputTrajectoryExtrapolation
    time_unit: str
    value_unit: str
    unit_source: str
    columns: tuple[str, str] = ("time", "value")
    prepared_only: bool = True
    consumed_by_model: bool = False
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like metadata suitable for request provenance."""

        return {
            "trajectory_id": self.trajectory_id,
            "modelica_binding": self.modelica_binding,
            "binding_mode": self.binding_mode,
            "path": str(self.path),
            "table_format": self.table_format,
            "table_name": self.table_name,
            "file_parameter_name": self.file_parameter_name,
            "table_name_parameter_name": self.table_name_parameter_name,
            "ownership": self.ownership,
            "interpolation": self.interpolation,
            "extrapolation": self.extrapolation,
            "time_unit": self.time_unit,
            "value_unit": self.value_unit,
            "unit_source": self.unit_source,
            "columns": list(self.columns),
            "prepared_only": self.prepared_only,
            "consumed_by_model": self.consumed_by_model,
            "provenance": dict(self.provenance),
        }


def validate_om_input_trajectory_time_domain(
    trajectory: OMInputTrajectory,
    *,
    start_time: float | None = None,
    stop_time: float | None = None,
) -> None:
    """Validate trajectory coverage against a requested simulation domain."""

    if start_time is None and stop_time is None:
        return
    if start_time is not None:
        start_time = _coerce_scalar_number(start_time, "start_time")
    if stop_time is not None:
        stop_time = _coerce_scalar_number(stop_time, "stop_time")
    if start_time is not None and stop_time is not None and stop_time < start_time:
        raise OMInputTrajectoryError("stop_time must be greater than or equal to start_time")
    if trajectory.extrapolation != "error":
        return
    first = trajectory.time_values[0]
    last = trajectory.time_values[-1]
    if start_time is not None and first > start_time:
        raise OMInputTrajectoryError(
            "trajectory "
            f"{trajectory.trajectory_id!r} uses extrapolation='error' but starts at "
            f"{first:g}, after requested start_time {start_time:g}"
        )
    if stop_time is not None and last < stop_time:
        raise OMInputTrajectoryError(
            "trajectory "
            f"{trajectory.trajectory_id!r} uses extrapolation='error' but ends at "
            f"{last:g}, before requested stop_time {stop_time:g}"
        )


def prepare_om_input_trajectory_files(
    trajectories: Sequence[OMInputTrajectory],
    *,
    directory: str | Path,
    case_id: str | None = None,
    case_index: int | None = None,
    file_stem: str | None = None,
    start_time: float | None = None,
    stop_time: float | None = None,
    ownership: OMInputTrajectoryFileOwnership = "runtime_owned",
    table_format: OMInputTrajectoryTableFormat = "csv",
) -> tuple[OMInputTrajectoryFile, ...]:
    """Validate and write deterministic table files for direct OM cases."""

    directory = Path(directory)
    _require_supported(
        ownership,
        supported=frozenset({"runtime_owned", "caller_owned"}),
        field_name="ownership",
    )
    table_format = _require_supported(
        table_format,
        supported=_SUPPORTED_TABLE_FORMATS,
        field_name="table_format",
    )
    _prepare_output_directory(directory)

    trajectory_tuple = tuple(trajectories)
    if not trajectory_tuple:
        return ()

    seen_ids: set[str] = set()
    seen_filenames: set[str] = set()
    files: list[OMInputTrajectoryFile] = []
    for trajectory in trajectory_tuple:
        if not isinstance(trajectory, OMInputTrajectory):
            raise OMInputTrajectoryError(
                "input trajectories must be OMInputTrajectory instances"
            )
        if trajectory.trajectory_id in seen_ids:
            raise OMInputTrajectoryError(
                f"duplicate trajectory_id {trajectory.trajectory_id!r}"
            )
        seen_ids.add(trajectory.trajectory_id)
        validate_om_input_trajectory_time_domain(
            trajectory,
            start_time=start_time,
            stop_time=stop_time,
        )
        filename = _trajectory_filename(
            trajectory,
            case_id=case_id,
            case_index=case_index,
            file_stem=file_stem,
            table_format=table_format,
        )
        if filename in seen_filenames:
            raise OMInputTrajectoryError(
                f"input trajectory filename collision for {filename!r}"
            )
        seen_filenames.add(filename)
        path = directory / filename
        if table_format == "csv":
            _write_trajectory_csv(path, trajectory)
        elif table_format == "modelica_text":
            _write_trajectory_modelica_text(path, trajectory)
        else:  # pragma: no cover - guarded by validation above
            raise OMInputTrajectoryError(f"unsupported table_format {table_format!r}")
        files.append(
            OMInputTrajectoryFile(
                trajectory_id=trajectory.trajectory_id,
                modelica_binding=trajectory.modelica_binding,
                binding_mode=trajectory.binding_mode,
                path=path,
                table_format=table_format,
                table_name=trajectory.table_name,
                file_parameter_name=trajectory.file_parameter_name or trajectory.modelica_binding,
                table_name_parameter_name=trajectory.table_name_parameter_name,
                ownership=ownership,
                interpolation=trajectory.interpolation,
                extrapolation=trajectory.extrapolation,
                time_unit=trajectory.time_unit,
                value_unit=trajectory.value_unit,
                unit_source=trajectory.unit_source,
                prepared_only=table_format == "csv",
                provenance={
                    "case_id": case_id,
                    "case_index": case_index,
                    "file_format": table_format,
                    "file_columns": ["time", "value"],
                    "trajectory_metadata": dict(trajectory.metadata),
                    "trajectory_provenance": dict(trajectory.provenance),
                    "table_name": trajectory.table_name,
                    "file_parameter_name": trajectory.file_parameter_name
                    or trajectory.modelica_binding,
                    "table_name_parameter_name": trajectory.table_name_parameter_name,
                    "phase": (
                        "External Layer vNext Phase 2B"
                        if table_format == "modelica_text"
                        else "External Layer vNext Phase 2"
                    ),
                    "prepared_only": table_format == "csv",
                    "runtime_parameter_overrides_ready": table_format == "modelica_text",
                    "consumed_by_model": False,
                    "modelica_source_modified": False,
                },
            )
        )
    return tuple(files)


def build_om_input_trajectory_parameter_overrides(
    files: Sequence[OMInputTrajectoryFile],
) -> dict[str, str]:
    """Build explicit wrapper parameter overrides for prepared table files."""

    overrides: dict[str, str] = {}
    for file in files:
        if not isinstance(file, OMInputTrajectoryFile):
            raise OMInputTrajectoryError(
                "input trajectory parameter overrides require OMInputTrajectoryFile objects"
            )
        if file.binding_mode != "table_file_parameter":
            raise OMInputTrajectoryError(
                f"unsupported input trajectory binding mode {file.binding_mode!r}"
            )
        if file.table_format != "modelica_text":
            raise OMInputTrajectoryError(
                "runtime wrapper parameter overrides require modelica_text table files"
            )
        file_parameter_name = _require_modelica_reference(
            file.file_parameter_name,
            "file_parameter_name",
        )
        _add_unique_override(
            overrides,
            file_parameter_name,
            _modelica_path_string(file.path),
            trajectory_id=file.trajectory_id,
        )
        if file.table_name_parameter_name is not None:
            table_name_parameter_name = _require_modelica_reference(
                file.table_name_parameter_name,
                "table_name_parameter_name",
            )
            _add_unique_override(
                overrides,
                table_name_parameter_name,
                file.table_name,
                trajectory_id=file.trajectory_id,
            )
    return overrides


def _coerce_scalar_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OMInputTrajectoryError(f"{field_name} must be a finite scalar number")
    number = float(value)
    if not math.isfinite(number):
        raise OMInputTrajectoryError(f"{field_name} must be finite")
    return number


def _coerce_scalar_sequence(values: Sequence[float], field_name: str) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)):
        raise OMInputTrajectoryError(f"{field_name} must be a sequence of scalar numbers")
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMInputTrajectoryError(
            f"{field_name} must be a sequence of scalar numbers"
        ) from exc
    return tuple(_coerce_scalar_number(value, field_name) for value in sequence)


def _validate_time_value_grid(
    time_values: tuple[float, ...],
    values: tuple[float, ...],
    *,
    trajectory_id: str,
) -> None:
    if not time_values:
        raise OMInputTrajectoryError(f"trajectory {trajectory_id!r} must not be empty")
    if len(time_values) != len(values):
        raise OMInputTrajectoryError(
            "trajectory "
            f"{trajectory_id!r} has {len(time_values)} time values and "
            f"{len(values)} values"
        )
    for previous, current in zip(time_values, time_values[1:]):
        if current <= previous:
            raise OMInputTrajectoryError(
                "trajectory "
                f"{trajectory_id!r} time grid must be strictly increasing; "
                f"found {previous:g} then {current:g}"
            )


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMInputTrajectoryError(f"{field_name} must be a non-empty string")
    return value.strip()


def _require_safe_identifier(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if "/" in text or "\\" in text or ".." in text:
        raise OMInputTrajectoryError(
            f"{field_name} must not contain path separators or '..'"
        )
    return text


def _require_modelica_identifier(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_IDENTIFIER.fullmatch(text):
        raise OMInputTrajectoryError(
            f"{field_name} must be a Modelica identifier"
        )
    return text


def _require_modelica_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_REFERENCE.fullmatch(text):
        raise OMInputTrajectoryError(
            f"{field_name} must be a Modelica parameter reference"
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
        raise OMInputTrajectoryError(f"unsupported {field_name} {value!r}; expected {choices}")
    return value


def _prepare_output_directory(directory: Path) -> None:
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OMInputTrajectoryError(
            f"failed to create input trajectory directory {directory}: {exc}"
        ) from exc
    if not directory.is_dir():
        raise OMInputTrajectoryError(
            f"input trajectory directory {directory} is not a directory"
        )


def _trajectory_filename(
    trajectory: OMInputTrajectory,
    *,
    case_id: str | None,
    case_index: int | None,
    file_stem: str | None,
    table_format: OMInputTrajectoryTableFormat,
) -> str:
    if file_stem:
        prefix = _slug(file_stem)
    elif case_index is not None and case_id:
        prefix = f"{case_index + 1:04d}_{_slug(case_id)}"
    elif case_index is not None:
        prefix = f"{case_index + 1:04d}_case"
    elif case_id:
        prefix = _slug(case_id)
    else:
        prefix = "case"
    suffix = ".txt" if table_format == "modelica_text" else ".csv"
    return f"{prefix}_input_{_slug(trajectory.trajectory_id)}{suffix}"


def _slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", value.strip()).strip("._-")
    if not slug:
        raise OMInputTrajectoryError(f"could not derive a safe filename from {value!r}")
    return slug


def _write_trajectory_csv(path: Path, trajectory: OMInputTrajectory) -> None:
    try:
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["time", "value"])
            for time, value in zip(trajectory.time_values, trajectory.values):
                writer.writerow([_format_float(time), _format_float(value)])
    except OSError as exc:
        raise OMInputTrajectoryError(
            f"failed to write input trajectory table {path}: {exc}"
        ) from exc


def _write_trajectory_modelica_text(path: Path, trajectory: OMInputTrajectory) -> None:
    lines = [
        "#1",
        f"double {trajectory.table_name}({len(trajectory.time_values)},2)",
    ]
    for time, value in zip(trajectory.time_values, trajectory.values):
        lines.append(f"{_format_float(time)} {_format_float(value)}")
    try:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:
        raise OMInputTrajectoryError(
            f"failed to write input trajectory table {path}: {exc}"
        ) from exc


def _derive_modelica_table_name(trajectory_id: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_]+", "_", trajectory_id.strip()).strip("_")
    if not text:
        raise OMInputTrajectoryError(
            f"could not derive a Modelica table name from {trajectory_id!r}"
        )
    if text[0].isdigit():
        text = f"u_{text}"
    return _require_modelica_identifier(text, "table_name")


def _modelica_path_string(path: Path) -> str:
    return str(Path(path).resolve()).replace("\\", "/")


def _add_unique_override(
    overrides: dict[str, str],
    key: str,
    value: str,
    *,
    trajectory_id: str,
) -> None:
    if key in overrides:
        raise OMInputTrajectoryError(
            "input trajectory parameter override collision for "
            f"{key!r} while preparing trajectory {trajectory_id!r}"
        )
    overrides[key] = value


def _format_float(value: float) -> str:
    return format(value, ".17g")


OMInputTrajectoryDiagnostic = dict[str, Any]


__all__ = [
    "OMInputTrajectory",
    "OMInputTrajectoryBinding",
    "OMInputTrajectoryBindingMode",
    "OMInputTrajectoryDiagnostic",
    "OMInputTrajectoryError",
    "OMInputTrajectoryExtrapolation",
    "OMInputTrajectoryFile",
    "OMInputTrajectoryFileOwnership",
    "OMInputTrajectoryInterpolation",
    "OMInputTrajectoryTableFormat",
    "OMInputTrajectoryPoint",
    "build_om_input_trajectory_parameter_overrides",
    "prepare_om_input_trajectory_files",
    "validate_om_input_trajectory_time_domain",
]
