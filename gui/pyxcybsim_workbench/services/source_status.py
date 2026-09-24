"""Source-status classification for Workbench artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from core.models_py.specs.provenance import (
    read_generated_model_provenance,
    resolve_generated_model_source,
)

DETACHED_SUFFIX = "__detached"


class SourceStatus(StrEnum):
    """High-level source ownership status for an artifact."""

    SOURCE = "source"
    GENERATED = "generated"
    STALE_GENERATED = "stale_generated"
    DETACHED = "detached"
    OUTPUT = "output"
    EXTERNAL_ARTIFACT = "external_artifact"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class SourceStatusInfo:
    """Result of source-status classification."""

    status: SourceStatus
    source_path: Path | None = None
    reason: str = ""

    @property
    def is_editable_source(self) -> bool:
        """Whether this artifact is an authoritative editable source."""

        return self.status in {SourceStatus.SOURCE, SourceStatus.DETACHED}


def has_detached_suffix(path: Path) -> bool:
    """Return whether the file name follows the Workbench detached suffix policy."""

    return DETACHED_SUFFIX in path.stem


def infer_generated_source(path: Path, *, project_root: Path | None = None) -> Path | None:
    """Infer a generated artifact source without importing or executing it."""

    path = Path(path)
    if path.suffix.lower() == ".py":
        if read_generated_model_provenance(path) is not None:
            # A module carrying the model codegen provenance header is a model
            # module: it is generated only when that header, anchored to this
            # very file, names an existing .modelspec -- wherever it sits in the
            # project -- and never a runner or builder script. A copy or move is
            # not generated, even beside a same-stem .modelspec.
            return resolve_generated_model_source(
                path, display_roots=() if project_root is None else (project_root,)
            )
        for candidate in (
            path.with_suffix(".experimentspec"),
        ):
            if candidate.exists() and _has_generated_python_header(path):
                return candidate
        builder = path.with_name(f"{path.stem}.simulationbuilder.json")
        if builder.exists() and _has_generated_python_header(path):
            return builder
        builder_source = _builder_source_for_generated_script(path, project_root=project_root)
        if builder_source is not None:
            return builder_source
        # Modules without that header keep the historical models/models_py pairing.
        model_spec = _model_spec_for_module(path, project_root=project_root)
        if model_spec is not None and model_spec.exists() and _has_generated_python_header(path):
            return model_spec
    if path.suffix.lower() == ".ipynb":
        script = path.with_suffix(".py")
        if script.exists() and infer_generated_source(script, project_root=project_root) is not None:
            return script
        builder = path.with_name(f"{path.stem}.simulationbuilder.json")
        if builder.exists():
            return builder
    return None


def classify_source_status(path: Path, *, project_root: Path | None = None) -> SourceStatusInfo:
    """Classify the source status of a path conservatively."""

    path = Path(path)
    suffix = path.suffix.lower()
    if has_detached_suffix(path):
        return SourceStatusInfo(SourceStatus.DETACHED, reason="detached suffix")
    if suffix in {".modelspec", ".experimentspec"} or path.name.endswith(".simulationbuilder.json"):
        return SourceStatusInfo(SourceStatus.SOURCE, reason="declarative source")
    if _looks_like_output(path):
        return SourceStatusInfo(SourceStatus.OUTPUT, reason="result or export artifact")
    if _looks_like_external_artifact(path):
        return SourceStatusInfo(SourceStatus.EXTERNAL_ARTIFACT, reason="external runtime artifact")
    if _looks_like_standard_source(path):
        return SourceStatusInfo(SourceStatus.SOURCE, reason="standard editable source file")
    if _looks_like_standard_data_or_document(path):
        return SourceStatusInfo(SourceStatus.OUTPUT, reason="standard data or document file")

    source = infer_generated_source(path, project_root=project_root)
    if source is not None:
        if _is_stale_generated(path, source):
            return SourceStatusInfo(SourceStatus.STALE_GENERATED, source, "source is newer")
        return SourceStatusInfo(SourceStatus.GENERATED, source, "generated from adjacent source")

    return SourceStatusInfo(SourceStatus.UNKNOWN, reason="no source policy matched")


def _model_spec_for_module(path: Path, *, project_root: Path | None) -> Path | None:
    if project_root is not None:
        try:
            relative = path.resolve().relative_to(Path(project_root).resolve())
        except ValueError:
            relative = path
        parts = tuple(part.lower() for part in relative.parts)
        if len(parts) >= 3 and parts[:2] == ("models", "models_py"):
            return (
                Path(project_root)
                / "models"
                / "models_py"
                / f"{path.stem}.modelspec"
            )
        return None

    parts = tuple(part.lower() for part in path.parts)
    if len(parts) < 3:
        return None

    model_root_index = next(
        (
            index
            for index in range(len(parts) - 1)
            if parts[index : index + 2] == ("models", "models_py")
        ),
        None,
    )
    if model_root_index is None:
        return None
    prefix = Path(*path.parts[: model_root_index + 2])
    if path.is_absolute() and not str(prefix):
        return None
    return prefix / f"{path.stem}.modelspec"


def _has_generated_python_header(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")[:4096].lower()
    except OSError:
        return False
    generated_tokens = (
        "generated",
        "auto-generated",
        "autogenerated",
        "do not edit",
        "regenerate",
    )
    return any(token in text for token in generated_tokens)


def _builder_source_for_generated_script(path: Path, *, project_root: Path | None) -> Path | None:
    candidates = list(path.parent.glob("*.simulationbuilder.json"))
    if project_root is not None and not candidates:
        candidates = list(Path(project_root).glob("*.simulationbuilder.json"))
    for candidate in candidates:
        if _declares_generated_python(candidate, path, project_root=project_root):
            return candidate
    return None


def _declares_generated_python(
    builder_path: Path,
    generated_path: Path,
    *,
    project_root: Path | None,
) -> bool:
    try:
        data = json.loads(builder_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    generation = data.get("generation")
    if not isinstance(generation, dict):
        return False
    python_path = generation.get("python_path")
    if not isinstance(python_path, str) or not python_path:
        return False
    declared = Path(python_path)
    if not declared.is_absolute():
        declared = (Path(project_root) / declared) if project_root is not None else builder_path.parent / declared
    try:
        return declared.resolve() == generated_path.resolve()
    except OSError:
        return declared.absolute() == generated_path.absolute()


def _is_stale_generated(path: Path, source: Path) -> bool:
    if not path.exists() or not source.exists():
        return False
    return source.stat().st_mtime > path.stat().st_mtime


def _looks_like_output(path: Path) -> bool:
    lower_parts = {part.lower() for part in path.parts}
    output_dirs = {"output", "outputs", "result", "results", "exports", "datasets", "metrics", "summaries"}
    if lower_parts & output_dirs:
        return path.suffix.lower() in {".csv", ".tsv", ".parquet", ".xlsx", ".json", ".pkl", ".png", ".svg"}
    stem = path.stem.lower()
    return any(token in stem for token in ("dataset", "metrics", "summary", "export")) and path.suffix.lower() in {
        ".csv",
        ".tsv",
        ".parquet",
        ".xlsx",
        ".json",
    }


def _looks_like_external_artifact(path: Path) -> bool:
    suffix = path.suffix.lower()
    if suffix == ".fmu":
        return True
    if suffix == ".mo":
        return True
    return path.name.lower() == "package.mo"


def _looks_like_standard_source(path: Path) -> bool:
    return path.suffix.lower() in {".r", ".rmd", ".md", ".rst", ".tex", ".txt", ".toml", ".yaml", ".yml"}


def _looks_like_standard_data_or_document(path: Path) -> bool:
    return path.suffix.lower() in {
        ".xlsx",
        ".xls",
        ".ods",
        ".csv",
        ".tsv",
        ".parquet",
        ".pkl",
        ".mat",
        ".h5",
        ".hdf5",
        ".pdf",
        ".docx",
        ".pptx",
        ".png",
        ".jpg",
        ".jpeg",
        ".svg",
        ".gif",
        ".bmp",
        ".tif",
        ".tiff",
    }
