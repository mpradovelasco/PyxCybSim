"""Deterministic Direct OM wrapper artifact generation.

This module renders small, approved Modelica wrapper packages from structured
data. It does not translate expressions to Modelica, mutate CybSim/user source,
register wrappers, execute OpenModelica, or compile scenario inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from .om_wrapper_registry import OMWrapperResultMapping


OMGeneratedWrapperInterpolation = Literal["piecewise_constant"]
OMGeneratedWrapperExtrapolation = Literal["hold"]

WRAPPER_GENERATOR_VERSION = "pyxcybsim-om-wrapper-generation-v1"

_SUPPORTED_INTERPOLATIONS: frozenset[str] = frozenset({"piecewise_constant"})
_SUPPORTED_EXTRAPOLATIONS: frozenset[str] = frozenset({"hold"})
_MODELICA_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$"
)
_MODELICA_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class OMWrapperGenerationError(ValueError):
    """Raised when a deterministic wrapper generation request is invalid."""


@dataclass(frozen=True)
class OMCombiTimeTableWrapperGenerationSpec:
    """Structured source data for one generated CombiTimeTable wrapper package."""

    spec_id: str
    wrapper_class: str
    table_name: str
    columns: Sequence[int]
    file_parameter_name: str = "inputFileName"
    table_name_parameter_name: str = "inputTableName"
    table_component_name: str = "table"
    output_variable: str = "y"
    interpolation: OMGeneratedWrapperInterpolation = "piecewise_constant"
    extrapolation: OMGeneratedWrapperExtrapolation = "hold"
    result_mappings: Sequence[OMWrapperResultMapping] = ()
    relative_package_dir: str | Path | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        spec_id = _require_safe_id(self.spec_id, "spec_id")
        package_name, model_name = _split_generated_wrapper_class(
            self.wrapper_class
        )
        table_name = _require_modelica_identifier(self.table_name, "table_name")
        file_parameter_name = _require_modelica_identifier(
            self.file_parameter_name,
            "file_parameter_name",
        )
        table_name_parameter_name = _require_modelica_identifier(
            self.table_name_parameter_name,
            "table_name_parameter_name",
        )
        table_component_name = _require_modelica_identifier(
            self.table_component_name,
            "table_component_name",
        )
        output_variable = _require_modelica_identifier(
            self.output_variable,
            "output_variable",
        )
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
        columns = _coerce_single_data_column(self.columns)
        result_mappings = _coerce_result_mappings(
            self.result_mappings,
            output_variable=output_variable,
        )
        relative_package_dir = _optional_relative_package_dir(
            self.relative_package_dir,
            default_package_name=package_name,
        )

        object.__setattr__(self, "spec_id", spec_id)
        object.__setattr__(self, "wrapper_class", f"{package_name}.{model_name}")
        object.__setattr__(self, "table_name", table_name)
        object.__setattr__(self, "columns", columns)
        object.__setattr__(self, "file_parameter_name", file_parameter_name)
        object.__setattr__(
            self,
            "table_name_parameter_name",
            table_name_parameter_name,
        )
        object.__setattr__(self, "table_component_name", table_component_name)
        object.__setattr__(self, "output_variable", output_variable)
        object.__setattr__(self, "interpolation", interpolation)
        object.__setattr__(self, "extrapolation", extrapolation)
        object.__setattr__(self, "result_mappings", result_mappings)
        object.__setattr__(self, "relative_package_dir", relative_package_dir)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def package_name(self) -> str:
        """Return the generated top-level Modelica package name."""

        return self.wrapper_class.split(".", maxsplit=1)[0]

    @property
    def model_name(self) -> str:
        """Return the generated Modelica model name inside the package."""

        return self.wrapper_class.split(".", maxsplit=1)[1]

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like metadata for the generation source spec."""

        return {
            "spec_id": self.spec_id,
            "wrapper_class": self.wrapper_class,
            "package_name": self.package_name,
            "model_name": self.model_name,
            "table_source_type": "combitimetable",
            "table_name": self.table_name,
            "columns": list(self.columns),
            "file_parameter_name": self.file_parameter_name,
            "table_name_parameter_name": self.table_name_parameter_name,
            "table_component_name": self.table_component_name,
            "output_variable": self.output_variable,
            "interpolation": self.interpolation,
            "extrapolation": self.extrapolation,
            "result_mappings": [
                mapping.to_metadata() for mapping in self.result_mappings
            ],
            "relative_package_dir": self.relative_package_dir.as_posix(),
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class GeneratedOMWrapperPackageArtifact:
    """Generic metadata for one generated wrapper package artifact."""

    output_root: Path
    wrapper_source_path: Path
    manifest_path: Path
    checksum_sha256: str
    generated_files: Sequence[Path]
    source_spec_metadata: Mapping[str, Any]
    generator_version: str
    phase: str
    generated_wrapper: bool = True
    generated_modelica_source: bool = True
    modelica_source_modified: bool = False
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_root", Path(self.output_root))
        object.__setattr__(self, "wrapper_source_path", Path(self.wrapper_source_path))
        object.__setattr__(self, "manifest_path", Path(self.manifest_path))
        object.__setattr__(
            self,
            "generated_files",
            tuple(Path(p) for p in self.generated_files),
        )
        object.__setattr__(
            self,
            "source_spec_metadata",
            MappingProxyType(dict(self.source_spec_metadata)),
        )
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    def to_metadata(self) -> dict[str, Any]:
        """Return deterministic, JSON-like artifact metadata."""

        return {
            "generator_version": self.generator_version,
            "phase": self.phase,
            "generated_wrapper": self.generated_wrapper,
            "generated_modelica_source": self.generated_modelica_source,
            "modelica_source_modified": self.modelica_source_modified,
            "wrapper_source_path": _metadata_path(self.wrapper_source_path),
            "manifest_path": _metadata_path(self.manifest_path),
            "generated_files": [_metadata_path(path) for path in self.generated_files],
            "checksum_sha256": self.checksum_sha256,
            "source_spec": dict(self.source_spec_metadata),
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class GeneratedOMWrapperArtifact:
    """Metadata for one generated wrapper package artifact."""

    spec: OMCombiTimeTableWrapperGenerationSpec
    output_root: Path
    wrapper_source_path: Path
    manifest_path: Path
    checksum_sha256: str
    generated_files: Sequence[Path]
    generator_version: str = WRAPPER_GENERATOR_VERSION
    generated_wrapper: bool = True
    generated_modelica_source: bool = True
    modelica_source_modified: bool = False
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_root", Path(self.output_root))
        object.__setattr__(self, "wrapper_source_path", Path(self.wrapper_source_path))
        object.__setattr__(self, "manifest_path", Path(self.manifest_path))
        object.__setattr__(
            self,
            "generated_files",
            tuple(Path(p) for p in self.generated_files),
        )
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    def to_metadata(self) -> dict[str, Any]:
        """Return deterministic, JSON-like artifact metadata."""

        return {
            "generator_version": self.generator_version,
            "generated_wrapper": self.generated_wrapper,
            "generated_modelica_source": self.generated_modelica_source,
            "modelica_source_modified": self.modelica_source_modified,
            "wrapper_source_path": _metadata_path(self.wrapper_source_path),
            "manifest_path": _metadata_path(self.manifest_path),
            "generated_files": [_metadata_path(path) for path in self.generated_files],
            "checksum_sha256": self.checksum_sha256,
            "source_spec": self.spec.to_metadata(),
            "provenance": dict(self.provenance),
        }


def render_combitimetable_wrapper_package(
    spec: OMCombiTimeTableWrapperGenerationSpec,
) -> str:
    """Render deterministic Modelica source for one approved wrapper spec."""

    if not isinstance(spec, OMCombiTimeTableWrapperGenerationSpec):
        raise OMWrapperGenerationError(
            "spec must be an OMCombiTimeTableWrapperGenerationSpec"
        )
    column = spec.columns[0]
    lines = [
        "within;",
        "",
        f"package {spec.package_name}",
        f"  \"Generated PyxCybSim Direct OM wrapper ({WRAPPER_GENERATOR_VERSION}).\"",
        "",
        f"  model {spec.model_name}",
        f"    \"Expose CombiTimeTable column {column} as {spec.output_variable}.\"",
        f"    parameter String {spec.file_parameter_name} = \"\";",
        f"    parameter String {spec.table_name_parameter_name} = \"{spec.table_name}\";",
        f"    Modelica.Blocks.Sources.CombiTimeTable {spec.table_component_name}(",
        "      tableOnFile=true,",
        "      table=[0, 0; 1, 0],",
        f"      fileName={spec.file_parameter_name},",
        f"      tableName={spec.table_name_parameter_name},",
        f"      columns={{{column}}},",
        "      smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,",
        "      extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint,",
        "      verboseRead=false);",
        f"    output Real {spec.output_variable};",
        "  equation",
        f"    {spec.output_variable} = {spec.table_component_name}.y[1];",
        f"  end {spec.model_name};",
        f"end {spec.package_name};",
        "",
    ]
    return "\n".join(lines)


def write_generated_wrapper_package_artifact(
    *,
    source_text: str,
    output_root: str | Path,
    relative_package_dir: str | Path | None,
    source_spec_metadata: Mapping[str, Any],
    generator_version: str,
    phase: str,
    overwrite: bool = False,
    provenance: Mapping[str, Any] | None = None,
    default_package_name: str = "GeneratedWrappers",
) -> GeneratedOMWrapperPackageArtifact:
    """Write generated Modelica source and manifest under a controlled root."""

    if not isinstance(source_text, str) or not source_text.strip():
        raise OMWrapperGenerationError("source_text must be a non-empty string")
    if not isinstance(source_spec_metadata, Mapping):
        raise OMWrapperGenerationError("source_spec_metadata must be a mapping")
    generator_version = _require_non_empty_text(
        generator_version,
        "generator_version",
    )
    phase = _require_non_empty_text(phase, "phase")

    root = _prepare_output_root(output_root)
    relative_dir = _optional_relative_package_dir(
        relative_package_dir,
        default_package_name=default_package_name,
    )
    package_dir = _resolve_inside_output_root(root, relative_dir)
    package_path = _resolve_inside_output_root(package_dir, "package.mo")
    manifest_path = _resolve_inside_output_root(package_dir, "package.manifest.json")
    checksum = hashlib.sha256(source_text.encode("utf-8")).hexdigest()

    artifact = GeneratedOMWrapperPackageArtifact(
        output_root=root,
        wrapper_source_path=package_path,
        manifest_path=manifest_path,
        checksum_sha256=checksum,
        generated_files=(package_path, manifest_path),
        source_spec_metadata=dict(source_spec_metadata),
        generator_version=generator_version,
        phase=phase,
        provenance=dict(provenance or {}),
    )
    manifest_text = json.dumps(artifact.to_metadata(), indent=2, sort_keys=True) + "\n"

    _ensure_text_write_allowed(package_path, source_text, overwrite=overwrite)
    _ensure_text_write_allowed(manifest_path, manifest_text, overwrite=overwrite)

    package_dir.mkdir(parents=True, exist_ok=True)
    _write_text_if_changed(package_path, source_text)
    _write_text_if_changed(manifest_path, manifest_text)
    return artifact


def generate_combitimetable_wrapper_package(
    spec: OMCombiTimeTableWrapperGenerationSpec,
    *,
    output_root: str | Path,
    overwrite: bool = False,
) -> GeneratedOMWrapperArtifact:
    """Write a deterministic generated wrapper package under ``output_root``."""

    if not isinstance(spec, OMCombiTimeTableWrapperGenerationSpec):
        raise OMWrapperGenerationError(
            "spec must be an OMCombiTimeTableWrapperGenerationSpec"
        )
    source_text = render_combitimetable_wrapper_package(spec)
    package_artifact = write_generated_wrapper_package_artifact(
        source_text=source_text,
        output_root=output_root,
        relative_package_dir=spec.relative_package_dir,
        default_package_name=spec.package_name,
        source_spec_metadata=spec.to_metadata(),
        generator_version=WRAPPER_GENERATOR_VERSION,
        phase="External Layer vNext Phase W4",
        overwrite=overwrite,
        provenance={
            "phase": "External Layer vNext Phase W4",
            "artifact_policy": "caller_supplied_controlled_output_root",
            "existing_modelica_source_modified": False,
        },
    )
    return GeneratedOMWrapperArtifact(
        spec=spec,
        output_root=package_artifact.output_root,
        wrapper_source_path=package_artifact.wrapper_source_path,
        manifest_path=package_artifact.manifest_path,
        checksum_sha256=package_artifact.checksum_sha256,
        generated_files=package_artifact.generated_files,
        provenance=package_artifact.provenance,
    )


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMWrapperGenerationError(f"{field_name} must be a non-empty string")
    return value.strip()


def _require_safe_id(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if "/" in text or "\\" in text or ".." in text:
        raise OMWrapperGenerationError(
            f"{field_name} must not contain path separators or '..'"
        )
    return text


def _require_modelica_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_REFERENCE.fullmatch(text):
        raise OMWrapperGenerationError(f"{field_name} must be a Modelica reference")
    return text


def _require_modelica_identifier(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_IDENTIFIER.fullmatch(text):
        raise OMWrapperGenerationError(f"{field_name} must be a Modelica identifier")
    return text


def _split_generated_wrapper_class(value: object) -> tuple[str, str]:
    wrapper_class = _require_modelica_reference(value, "wrapper_class")
    parts = wrapper_class.split(".")
    if len(parts) != 2:
        raise OMWrapperGenerationError(
            "wrapper_class must be a two-part generated package reference "
            "like 'GeneratedWrappers.TableSignal'"
        )
    return parts[0], parts[1]


def _require_supported(
    value: object,
    *,
    supported: frozenset[str],
    field_name: str,
) -> str:
    if not isinstance(value, str) or value not in supported:
        choices = ", ".join(sorted(supported))
        raise OMWrapperGenerationError(
            f"unsupported {field_name} {value!r}; expected {choices}"
        )
    return value


def _coerce_single_data_column(values: Sequence[int]) -> tuple[int, ...]:
    if isinstance(values, (str, bytes)):
        raise OMWrapperGenerationError("columns must be a sequence of integers")
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMWrapperGenerationError(
            "columns must be a sequence of integers"
        ) from exc
    if len(sequence) != 1:
        raise OMWrapperGenerationError(
            "W4 CombiTimeTable wrapper generation supports exactly one output column"
        )
    column = sequence[0]
    if isinstance(column, bool) or not isinstance(column, int) or column < 2:
        raise OMWrapperGenerationError(
            "columns must contain one positive data-column index >= 2"
        )
    return (column,)


def _coerce_result_mappings(
    values: Sequence[OMWrapperResultMapping],
    *,
    output_variable: str,
) -> tuple[OMWrapperResultMapping, ...]:
    if not values:
        return (OMWrapperResultMapping(output_variable, output_alias=output_variable),)
    if isinstance(values, (str, bytes)):
        raise OMWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        ) from exc
    if len(sequence) != 1:
        raise OMWrapperGenerationError(
            "W4 CombiTimeTable wrapper generation supports one result mapping"
        )
    mapping = sequence[0]
    if not isinstance(mapping, OMWrapperResultMapping):
        raise OMWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        )
    if mapping.modelica_variable != output_variable:
        raise OMWrapperGenerationError(
            "result_mappings must target the generated output_variable"
        )
    return sequence


def _optional_relative_package_dir(
    value: str | Path | None,
    *,
    default_package_name: str,
) -> Path:
    if value is None:
        return Path(default_package_name)
    path = Path(value)
    if path.is_absolute():
        raise OMWrapperGenerationError("relative_package_dir must be relative")
    if any(part in {"", ".", ".."} for part in path.parts):
        raise OMWrapperGenerationError(
            "relative_package_dir must not contain '.', '..', or empty parts"
        )
    return path


def _prepare_output_root(value: str | Path) -> Path:
    path = Path(value)
    if path.exists() and not path.is_dir():
        raise OMWrapperGenerationError(f"wrapper output root {path} is not a directory")
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OMWrapperGenerationError(
            f"failed to create wrapper output root {path}: {exc}"
        ) from exc
    if not path.is_dir():
        raise OMWrapperGenerationError(f"wrapper output root {path} is not a directory")
    return path.resolve(strict=False)


def _resolve_inside_output_root(root: Path, child: str | Path) -> Path:
    child_path = Path(child)
    if child_path.is_absolute():
        raise OMWrapperGenerationError("generated wrapper paths must be relative")
    candidate = (root / child_path).resolve(strict=False)
    if not _is_relative_to(candidate, root):
        raise OMWrapperGenerationError(
            "generated wrapper path escapes the caller-supplied output root"
        )
    return candidate


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _ensure_text_write_allowed(path: Path, text: str, *, overwrite: bool) -> None:
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if existing == text:
            return
        if not overwrite:
            raise OMWrapperGenerationError(
                f"generated wrapper artifact already exists with different content: {path}"
            )


def _write_text_if_changed(path: Path, text: str) -> None:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.write_text(text, encoding="utf-8", newline="\n")


def _metadata_path(path: Path) -> str:
    return path.as_posix()


__all__ = [
    "GeneratedOMWrapperPackageArtifact",
    "GeneratedOMWrapperArtifact",
    "OMCombiTimeTableWrapperGenerationSpec",
    "OMGeneratedWrapperExtrapolation",
    "OMGeneratedWrapperInterpolation",
    "OMWrapperGenerationError",
    "WRAPPER_GENERATOR_VERSION",
    "generate_combitimetable_wrapper_package",
    "render_combitimetable_wrapper_package",
    "write_generated_wrapper_package_artifact",
]
