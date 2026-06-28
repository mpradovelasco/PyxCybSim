"""Project artifact classification and registry services."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Iterable

from .source_status import SourceStatusInfo, classify_source_status, has_detached_suffix


class ArtifactKind(StrEnum):
    """Workbench artifact categories."""

    MODEL_SPEC = "model_spec"
    EXPERIMENT_SPEC = "experiment_spec"
    SIMULATION_BUILDER = "simulation_builder"
    GENERATED_MODEL_MODULE = "generated_model_module"
    GENERATED_EXPERIMENT_RUNNER = "generated_experiment_runner"
    GENERATED_SIMULATION_BUILDER_SCRIPT = "generated_simulation_builder_script"
    GENERATED_NOTEBOOK = "generated_notebook"
    DETACHED_PYTHON = "detached_python"
    DETACHED_NOTEBOOK = "detached_notebook"
    NOTEBOOK = "notebook"
    PYTHON = "python"
    DATASET_OUTPUT = "dataset_output"
    METRIC_OUTPUT = "metric_output"
    SUMMARY_OUTPUT = "summary_output"
    EXPORT_OUTPUT = "export_output"
    EXTERNAL_FMU = "external_fmu"
    EXTERNAL_MODELICA = "external_modelica"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ArtifactRecord:
    """Classified artifact entry."""

    path: Path
    relative_path: Path
    kind: ArtifactKind
    source_status: SourceStatusInfo


class ArtifactRegistry:
    """Scan and classify artifacts under a project root."""

    def __init__(self, project_root: Path) -> None:
        self.project_root = Path(project_root).resolve()

    def scan(self) -> list[ArtifactRecord]:
        """Return classified project files."""

        records: list[ArtifactRecord] = []
        for path in _iter_project_files(self.project_root):
            records.append(self.classify(path))
        return records

    def classify(self, path: Path) -> ArtifactRecord:
        """Classify a single project file."""

        resolved = Path(path).resolve()
        relative = _safe_relative_to(resolved, self.project_root)
        status = classify_source_status(resolved, project_root=self.project_root)
        return ArtifactRecord(
            path=resolved,
            relative_path=relative,
            kind=classify_artifact(resolved, project_root=self.project_root),
            source_status=status,
        )


def classify_artifact(path: Path, *, project_root: Path | None = None) -> ArtifactKind:
    """Classify a file path by Workbench artifact kind."""

    path = Path(path)
    name = path.name.lower()
    suffix = path.suffix.lower()
    stem = path.stem.lower()

    if name.endswith(".simulationbuilder.json"):
        return ArtifactKind.SIMULATION_BUILDER
    if suffix == ".modelspec":
        return ArtifactKind.MODEL_SPEC
    if suffix == ".experimentspec":
        return ArtifactKind.EXPERIMENT_SPEC
    if suffix == ".fmu":
        return ArtifactKind.EXTERNAL_FMU
    if suffix == ".mo" or name == "package.mo":
        return ArtifactKind.EXTERNAL_MODELICA
    if has_detached_suffix(path) and suffix == ".py":
        return ArtifactKind.DETACHED_PYTHON
    if has_detached_suffix(path) and suffix == ".ipynb":
        return ArtifactKind.DETACHED_NOTEBOOK
    if suffix == ".ipynb":
        if path.with_suffix(".py").exists():
            return ArtifactKind.GENERATED_NOTEBOOK
        return ArtifactKind.NOTEBOOK
    if suffix == ".py":
        if path.with_suffix(".experimentspec").exists():
            return ArtifactKind.GENERATED_EXPERIMENT_RUNNER
        if path.with_name(f"{path.stem}.simulationbuilder.json").exists():
            return ArtifactKind.GENERATED_SIMULATION_BUILDER_SCRIPT
        if _has_model_spec(path, project_root=project_root):
            return ArtifactKind.GENERATED_MODEL_MODULE
        return ArtifactKind.PYTHON
    if _is_metric_output(path):
        return ArtifactKind.METRIC_OUTPUT
    if _is_summary_output(path):
        return ArtifactKind.SUMMARY_OUTPUT
    if _is_dataset_output(path):
        return ArtifactKind.DATASET_OUTPUT
    if _is_export_output(path):
        return ArtifactKind.EXPORT_OUTPUT
    return ArtifactKind.UNKNOWN


def _iter_project_files(project_root: Path) -> Iterable[Path]:
    ignored_dirs = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "build", "dist"}
    for path in project_root.rglob("*"):
        if not path.is_file():
            continue
        if ignored_dirs & set(path.relative_to(project_root).parts):
            continue
        yield path


def _safe_relative_to(path: Path, root: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return Path(path.name)


def _has_model_spec(path: Path, *, project_root: Path | None) -> bool:
    if project_root is None:
        return False
    spec = Path(project_root) / "core" / "models_py" / "model_specs" / f"{path.stem}.modelspec"
    return spec.exists()


def _is_dataset_output(path: Path) -> bool:
    return _has_output_token(path, "dataset")


def _is_metric_output(path: Path) -> bool:
    return _has_output_token(path, "metric")


def _is_summary_output(path: Path) -> bool:
    return _has_output_token(path, "summary")


def _is_export_output(path: Path) -> bool:
    return _has_output_token(path, "export")


def _has_output_token(path: Path, token: str) -> bool:
    suffixes = {".csv", ".tsv", ".json", ".parquet", ".xlsx"}
    if path.suffix.lower() not in suffixes:
        return False
    values = [part.lower() for part in path.parts] + [path.stem.lower()]
    return any(token in value or f"{token}s" in value for value in values)

