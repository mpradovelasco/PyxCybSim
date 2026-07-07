"""Project artifact classification and registry services."""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .source_status import (
    SourceStatusInfo,
    classify_source_status,
    has_detached_suffix,
    infer_generated_source,
)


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
    GUI_SOURCE_MODULE = "gui_source_module"
    PYTHON = "python"
    DATASET_OUTPUT = "dataset_output"
    METRIC_OUTPUT = "metric_output"
    SUMMARY_OUTPUT = "summary_output"
    EXPORT_OUTPUT = "export_output"
    R_SOURCE = "r_source"
    SPREADSHEET = "spreadsheet"
    DATA_FILE = "data_file"
    DOCUMENT = "document"
    IMAGE = "image"
    TEXT_FILE = "text_file"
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

    def __init__(self, project_root: Path, *, show_all: bool = False) -> None:
        self.project_root = Path(project_root).resolve()
        self.show_all = show_all

    def scan(
        self,
        *,
        show_all: bool | None = None,
        scan_scope: str = "fast",
    ) -> list[ArtifactRecord]:
        """Return classified project files."""

        effective_show_all = self.show_all if show_all is None else show_all
        normalized_scope = scan_scope.strip().lower()
        records: list[ArtifactRecord] = []
        for path in iter_project_artifact_paths(
            self.project_root,
            show_all=effective_show_all,
            scan_scope=normalized_scope,
        ):
            record = self.classify(path)
            if (
                not effective_show_all
                and normalized_scope == "standard"
                and not _is_standard_workflow_record(record)
            ):
                continue
            records.append(record)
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


def iter_project_artifact_paths(
    project_root: Path,
    *,
    show_all: bool = False,
    scan_scope: str = "fast",
    scan_roots: Iterable[str | Path] | None = None,
) -> Iterable[Path]:
    """Yield project files that are candidates for Workbench artifact classification."""

    root = Path(project_root).resolve()
    normalized_scope = scan_scope.strip().lower()
    if scan_roots is None:
        yield from _iter_project_files(
            root,
            show_all=show_all,
            scan_scope=normalized_scope,
        )
        return

    for raw_scan_root in scan_roots:
        scan_root = Path(raw_scan_root)
        if not scan_root.is_absolute():
            scan_root = root / scan_root
        try:
            resolved = scan_root.resolve()
        except OSError:
            resolved = scan_root.absolute()
        if not _is_within_project(resolved, root):
            continue
        if _is_regular_file(resolved):
            if _is_candidate_file_visible(
                resolved,
                project_root=root,
                show_all=show_all,
                scan_scope=normalized_scope,
            ):
                yield resolved
            continue
        if not resolved.exists() or not resolved.is_dir():
            continue
        if resolved == root:
            yield from _iter_root_level_candidate_files(root, show_all=show_all)
            continue
        if not _is_candidate_scan_root_visible(
            resolved,
            project_root=root,
            show_all=show_all,
            scan_scope=normalized_scope,
        ):
            continue
        yield from _walk_project_files(resolved, project_root=root, show_all=show_all)


def classify_artifact(path: Path, *, project_root: Path | None = None) -> ArtifactKind:
    """Classify a file path by Workbench artifact kind."""

    path = Path(path)
    name = path.name.lower()
    suffix = path.suffix.lower()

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
        source = infer_generated_source(path, project_root=project_root)
        if source is not None:
            return ArtifactKind.GENERATED_NOTEBOOK
        return ArtifactKind.NOTEBOOK
    if suffix == ".py":
        source = infer_generated_source(path, project_root=project_root)
        if source is not None and source.suffix.lower() == ".experimentspec":
            return ArtifactKind.GENERATED_EXPERIMENT_RUNNER
        if source is not None and source.name.lower().endswith(".simulationbuilder.json"):
            return ArtifactKind.GENERATED_SIMULATION_BUILDER_SCRIPT
        if source is not None and source.suffix.lower() == ".modelspec":
            return ArtifactKind.GENERATED_MODEL_MODULE
        if _is_gui_source_module(path, project_root=project_root):
            return ArtifactKind.GUI_SOURCE_MODULE
        return ArtifactKind.PYTHON
    if _is_metric_output(path):
        return ArtifactKind.METRIC_OUTPUT
    if _is_summary_output(path):
        return ArtifactKind.SUMMARY_OUTPUT
    if _is_dataset_output(path):
        return ArtifactKind.DATASET_OUTPUT
    if _is_export_output(path):
        return ArtifactKind.EXPORT_OUTPUT
    standard_kind = _classify_standard_known_file(path)
    if standard_kind is not None:
        return standard_kind
    return ArtifactKind.UNKNOWN


SOURCE_RELEVANT_ROOTS = frozenset(
    {"core", "doc", "experiments", "gui", "pyxcybsim", "scripts", "tests", "tools"}
)
STANDARD_WORKFLOW_ROOTS = (
    ("experiments",),
    ("pyxcybsim", "models", "models_py"),
    (".pyxcybsim",),
)
ADVANCED_WORKFLOW_ROOTS = (
    ("core",),
    ("experiments",),
    ("pyxcybsim",),
    ("scripts",),
    ("tools",),
    (".pyxcybsim",),
)
SOURCE_RELEVANT_FILES = frozenset({"AGENTS.md", "pyproject.toml", "README.md"})
IGNORED_DIR_NAMES = frozenset(
    {
        ".git",
        ".ipynb_checkpoints",
        ".mypy_cache",
        ".pytest_cache",
        ".pytest_tmp",
        ".pytest_tmp_selection",
        ".ruff_cache",
        "__pycache__",
        "build",
        "dist",
    }
)
IGNORED_ROOT_PREFIXES = (
    ("artifacts", "sources_bundles"),
    ("notes", "agent-runs"),
)


def _iter_project_files(
    project_root: Path,
    *,
    show_all: bool = False,
    scan_scope: str = "fast",
) -> Iterable[Path]:
    root = Path(project_root).resolve()
    if show_all or scan_scope == "full":
        yield from _walk_project_files(root, project_root=root, show_all=show_all)
        return

    if scan_scope == "standard":
        yield from _iter_scoped_project_files(
            root,
            roots=STANDARD_WORKFLOW_ROOTS,
            show_all=False,
        )
        return

    if scan_scope == "advanced":
        yield from _iter_scoped_project_files(
            root,
            roots=ADVANCED_WORKFLOW_ROOTS,
            show_all=False,
        )
        return

    for file_name in sorted(SOURCE_RELEVANT_FILES):
        path = root / file_name
        if _is_regular_file(path):
            yield path

    for root_name in sorted(SOURCE_RELEVANT_ROOTS):
        source_root = root / root_name
        if not source_root.exists() or not source_root.is_dir():
            continue
        yield from _walk_project_files(source_root, project_root=root, show_all=False)


def _iter_scoped_project_files(
    root: Path,
    *,
    roots: tuple[tuple[str, ...], ...],
    show_all: bool,
) -> Iterable[Path]:
    for file_name in sorted(SOURCE_RELEVANT_FILES):
        path = root / file_name
        if _is_regular_file(path):
            yield path
    for parts in roots:
        source_root = root.joinpath(*parts)
        if not source_root.exists() or not source_root.is_dir():
            continue
        yield from _walk_project_files(source_root, project_root=root, show_all=show_all)


def _walk_project_files(
    scan_root: Path,
    *,
    project_root: Path,
    show_all: bool,
) -> Iterable[Path]:
    def on_error(_error: OSError) -> None:
        return

    for dirpath, dirnames, filenames in os.walk(scan_root, topdown=True, onerror=on_error):
        current = Path(dirpath)
        dirnames[:] = [
            name
            for name in dirnames
            if _should_descend_into_dir(current / name, project_root=project_root, show_all=show_all)
        ]
        for name in filenames:
            path = current / name
            if not _is_regular_file(path):
                continue
            if not show_all and _is_default_hidden_project_file(path, project_root=project_root):
                continue
            yield path


def _should_descend_into_dir(path: Path, *, project_root: Path, show_all: bool) -> bool:
    if path.is_symlink():
        return False
    if show_all:
        return True
    try:
        relative = path.relative_to(project_root)
    except ValueError:
        return False
    lower_parts = tuple(part.lower() for part in relative.parts)
    if set(lower_parts) & {name.lower() for name in IGNORED_DIR_NAMES}:
        return False
    if any(part.endswith(".egg-info") for part in lower_parts):
        return False
    return not any(lower_parts[: len(root)] == root for root in IGNORED_ROOT_PREFIXES)


def _is_regular_file(path: Path) -> bool:
    if path.is_symlink():
        return False
    try:
        return path.is_file()
    except OSError:
        return False


def _is_default_hidden_project_file(path: Path, *, project_root: Path) -> bool:
    relative = path.relative_to(project_root)
    parts = relative.parts
    lower_parts = tuple(part.lower() for part in parts)
    if not _is_default_visible_project_file(lower_parts):
        return True
    if set(lower_parts) & {name.lower() for name in IGNORED_DIR_NAMES}:
        return True
    if any(part.endswith(".egg-info") for part in lower_parts):
        return True
    return any(lower_parts[: len(root)] == root for root in IGNORED_ROOT_PREFIXES)


def _is_default_visible_project_file(lower_parts: tuple[str, ...]) -> bool:
    if not lower_parts:
        return False
    source_relevant_roots = {root.lower() for root in SOURCE_RELEVANT_ROOTS}
    source_relevant_files = {file_name.lower() for file_name in SOURCE_RELEVANT_FILES}
    if lower_parts[0] in source_relevant_roots:
        return True
    if lower_parts[0] == "experiments":
        return True
    return len(lower_parts) == 1 and lower_parts[0] in source_relevant_files


def _is_standard_workflow_record(record: ArtifactRecord) -> bool:
    workflow_kinds = {
        ArtifactKind.MODEL_SPEC,
        ArtifactKind.EXPERIMENT_SPEC,
        ArtifactKind.SIMULATION_BUILDER,
        ArtifactKind.NOTEBOOK,
        ArtifactKind.GENERATED_NOTEBOOK,
        ArtifactKind.DETACHED_NOTEBOOK,
        ArtifactKind.DETACHED_PYTHON,
    }
    if record.kind in workflow_kinds:
        return True
    parts = tuple(part.lower() for part in record.relative_path.parts)
    return bool(parts) and parts[0] == ".pyxcybsim"


def is_standard_workflow_record(record: ArtifactRecord) -> bool:
    """Return whether a record belongs in the standard Workbench tree filter."""

    return _is_standard_workflow_record(record)


def _safe_relative_to(path: Path, root: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return Path(path.name)


def _is_within_project(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _iter_root_level_candidate_files(root: Path, *, show_all: bool) -> Iterable[Path]:
    file_names = sorted(SOURCE_RELEVANT_FILES)
    if show_all:
        try:
            file_names = sorted(path.name for path in root.iterdir() if path.is_file())
        except OSError:
            file_names = sorted(SOURCE_RELEVANT_FILES)
    for file_name in file_names:
        path = root / file_name
        if _is_regular_file(path):
            yield path


def _is_candidate_file_visible(
    path: Path,
    *,
    project_root: Path,
    show_all: bool,
    scan_scope: str,
) -> bool:
    if not _is_regular_file(path):
        return False
    if not show_all and _is_default_hidden_project_file(path, project_root=project_root):
        return False
    if show_all or scan_scope == "full":
        return True
    try:
        relative = path.relative_to(project_root)
    except ValueError:
        return False
    return _is_relative_path_in_scope(relative, scan_scope=scan_scope)


def _is_candidate_scan_root_visible(
    path: Path,
    *,
    project_root: Path,
    show_all: bool,
    scan_scope: str,
) -> bool:
    if show_all or scan_scope == "full":
        return True
    try:
        relative = path.relative_to(project_root)
    except ValueError:
        return False
    return _is_relative_path_in_scope(relative, scan_scope=scan_scope)


def _is_relative_path_in_scope(relative: Path, *, scan_scope: str) -> bool:
    lower_parts = tuple(part.lower() for part in relative.parts)
    if not lower_parts:
        return True
    if scan_scope == "standard":
        roots = STANDARD_WORKFLOW_ROOTS
    elif scan_scope == "advanced":
        roots = ADVANCED_WORKFLOW_ROOTS
    else:
        roots = tuple((root,) for root in SOURCE_RELEVANT_ROOTS) + tuple(
            (file_name.lower(),) for file_name in SOURCE_RELEVANT_FILES
        )
    return any(
        lower_parts[: len(root)] == root or root[: len(lower_parts)] == lower_parts
        for root in roots
    )


def _has_model_spec(path: Path, *, project_root: Path | None) -> bool:
    if project_root is None:
        return False
    spec = Path(project_root) / "pyxcybsim" / "models" / "models_py" / f"{path.stem}.modelspec"
    return spec.exists()


def _is_gui_source_module(path: Path, *, project_root: Path | None) -> bool:
    if project_root is None:
        return False
    try:
        relative = path.resolve().relative_to(Path(project_root).resolve())
    except ValueError:
        return False
    return len(relative.parts) > 1 and relative.parts[0].lower() == "gui"


def _is_dataset_output(path: Path) -> bool:
    return _has_output_token(path, "dataset")


def _is_metric_output(path: Path) -> bool:
    return _has_output_token(path, "metric")


def _is_summary_output(path: Path) -> bool:
    return _has_output_token(path, "summary")


def _is_export_output(path: Path) -> bool:
    return _has_output_token(path, "export")


def _classify_standard_known_file(path: Path) -> ArtifactKind | None:
    suffix = path.suffix.lower()
    name = path.name.lower()
    if suffix in {".r", ".rmd"}:
        return ArtifactKind.R_SOURCE
    if suffix in {".xlsx", ".xls", ".ods"}:
        return ArtifactKind.SPREADSHEET
    if suffix in {".csv", ".tsv", ".parquet", ".pkl", ".mat", ".h5", ".hdf5"}:
        return ArtifactKind.DATA_FILE
    if suffix in {".md", ".rst", ".tex", ".pdf", ".docx", ".pptx"}:
        return ArtifactKind.DOCUMENT
    if suffix in {".png", ".jpg", ".jpeg", ".svg", ".gif", ".bmp", ".tif", ".tiff"}:
        return ArtifactKind.IMAGE
    if suffix in {".txt", ".log", ".ini", ".toml", ".yaml", ".yml"}:
        return ArtifactKind.TEXT_FILE
    if name in {"license", "notice", "authors", "contributors"}:
        return ArtifactKind.TEXT_FILE
    return None


def _has_output_token(path: Path, token: str) -> bool:
    suffixes = {".csv", ".tsv", ".json", ".parquet", ".xlsx"}
    if path.suffix.lower() not in suffixes:
        return False
    values = [part.lower() for part in path.parts] + [path.stem.lower()]
    return any(token in value or f"{token}s" in value for value in values)
