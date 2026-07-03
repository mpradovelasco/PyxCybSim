"""Project-local Workbench UI configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONFIG_RELATIVE_PATH = Path(".pyxcybsim") / "workbench_ui.json"
DEFAULT_HIDDEN_PATHS = (
    ".git",
    ".ipynb_checkpoints",
    ".mypy_cache",
    ".pytest_cache",
    ".pytest_tmp",
    ".pytest_tmp_selection",
    ".ruff_cache",
    "__pycache__",
    "artifacts/sources_bundles",
    "build",
    "dist",
    "notes/agent-runs",
    "*.egg-info",
)


@dataclass(frozen=True)
class FileTypeStyle:
    """Display style for one file type or artifact class."""

    color: str
    icon_key: str
    label: str
    visible: bool = True


@dataclass(frozen=True)
class WorkbenchUiConfig:
    """Non-scientific project-local Workbench UI preferences."""

    styles: dict[str, FileTypeStyle]
    diagnostics: tuple[str, ...] = ()
    config_path: Path | None = None
    loaded: bool = False
    default_hidden_paths: tuple[str, ...] = DEFAULT_HIDDEN_PATHS

    def style_for(self, *, suffix: str, artifact_kind: str = "") -> FileTypeStyle:
        """Return a display style by artifact kind or suffix."""

        kind_key = artifact_kind.lower()
        suffix_key = suffix.lower()
        return (
            self.styles.get(kind_key)
            or self.styles.get(suffix_key)
            or self.styles["default"]
        )


DEFAULT_FILE_TYPE_STYLES: dict[str, FileTypeStyle] = {
    "default": FileTypeStyle("#334155", "file", "File"),
    "folder": FileTypeStyle("#475569", "folder", "Folder"),
    "project": FileTypeStyle("#1d4ed8", "project", "Project"),
    ".experimentspec": FileTypeStyle("#0f766e", "experiment", "ExperimentSpec"),
    "experiment_spec": FileTypeStyle("#0f766e", "experiment", "ExperimentSpec"),
    ".modelspec": FileTypeStyle("#7c3aed", "model", "ModelSpec"),
    "model_spec": FileTypeStyle("#7c3aed", "model", "ModelSpec"),
    ".py": FileTypeStyle("#2563eb", "python", "Python"),
    "generated_experiment_runner": FileTypeStyle("#b45309", "generated", "Generated runner"),
    "generated_model_module": FileTypeStyle("#b45309", "generated", "Generated model"),
    "detached_python": FileTypeStyle("#15803d", "python", "Detached Python"),
    ".ipynb": FileTypeStyle("#c2410c", "notebook", "Notebook"),
    "generated_notebook": FileTypeStyle("#b45309", "notebook", "Generated notebook"),
    ".json": FileTypeStyle("#6d28d9", "json", "JSON"),
    "simulation_builder": FileTypeStyle("#6d28d9", "builder", "Simulation builder"),
    "dataset_output": FileTypeStyle("#0369a1", "table", "Dataset"),
    "metric_output": FileTypeStyle("#0369a1", "table", "Metrics"),
    "summary_output": FileTypeStyle("#0369a1", "table", "Summary"),
    "export_output": FileTypeStyle("#0369a1", "table", "Export"),
    "r_source": FileTypeStyle("#276749", "r", "R source"),
    ".r": FileTypeStyle("#276749", "r", "R source"),
    ".rmd": FileTypeStyle("#276749", "r", "R Markdown"),
    "spreadsheet": FileTypeStyle("#047857", "spreadsheet", "Spreadsheet"),
    ".xlsx": FileTypeStyle("#047857", "spreadsheet", "Excel workbook"),
    ".xls": FileTypeStyle("#047857", "spreadsheet", "Excel workbook"),
    "data_file": FileTypeStyle("#0369a1", "table", "Data file"),
    "document": FileTypeStyle("#475569", "document", "Document"),
    "image": FileTypeStyle("#7c3aed", "image", "Image"),
    "text_file": FileTypeStyle("#475569", "text", "Text file"),
    "external_fmu": FileTypeStyle("#9333ea", "external", "FMU"),
    "external_modelica": FileTypeStyle("#9333ea", "external", "Modelica"),
}


def load_workbench_ui_config(project_root: str | Path | None) -> WorkbenchUiConfig:
    """Load project-local UI style configuration with robust fallback."""

    styles = dict(DEFAULT_FILE_TYPE_STYLES)
    diagnostics: list[str] = []
    if project_root is None:
        return WorkbenchUiConfig(styles=styles)

    path = Path(project_root) / CONFIG_RELATIVE_PATH
    if not path.exists():
        return WorkbenchUiConfig(styles=styles, config_path=path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return WorkbenchUiConfig(
            styles=styles,
            diagnostics=(f"Unable to read {path}: {exc}",),
            config_path=path,
        )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return WorkbenchUiConfig(
            styles=styles,
            diagnostics=(f"Invalid Workbench UI config {path}: {exc}",),
            config_path=path,
        )
    if not isinstance(data, dict):
        return WorkbenchUiConfig(
            styles=styles,
            diagnostics=(f"Workbench UI config must be a JSON object: {path}",),
            config_path=path,
        )

    file_types = data.get("file_types")
    if not isinstance(file_types, dict):
        return WorkbenchUiConfig(
            styles=styles,
            diagnostics=tuple(diagnostics),
            config_path=path,
            loaded=True,
        )

    for key, raw_style in file_types.items():
        if not isinstance(key, str) or not isinstance(raw_style, dict):
            diagnostics.append(f"Ignored invalid file type style entry: {key!r}")
            continue
        base = styles.get(key.lower(), styles["default"])
        styles[key.lower()] = FileTypeStyle(
            color=_string_or(raw_style.get("color"), base.color),
            icon_key=_string_or(raw_style.get("icon_key") or raw_style.get("icon"), base.icon_key),
            label=_string_or(raw_style.get("label"), base.label),
            visible=_bool_or(raw_style.get("visible"), base.visible),
        )
    return WorkbenchUiConfig(
        styles=styles,
        diagnostics=tuple(diagnostics),
        config_path=path,
        loaded=True,
    )


def _string_or(value: Any, fallback: str) -> str:
    return value if isinstance(value, str) and value else fallback


def _bool_or(value: Any, fallback: bool) -> bool:
    return value if isinstance(value, bool) else fallback
