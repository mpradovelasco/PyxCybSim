"""Project-local Workbench configuration.

This service reads non-scientific Workbench preferences only. Missing or invalid
configuration falls back to built-in UI defaults and never changes runtime
simulation behavior.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CONFIG_RELATIVE_PATH = Path(".pyxcybsim") / "config.json"
DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS = 88
MIN_NOTEBOOK_CELL_WIDTH_CHARS = 40
MAX_NOTEBOOK_CELL_WIDTH_CHARS = 160
DEFAULT_CONFIG_DATA = {
    "notebook": {
        "cell_width_chars": DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS,
    }
}


@dataclass(frozen=True)
class NotebookUiConfig:
    """Notebook editor UI preferences."""

    cell_width_chars: int = DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS


@dataclass(frozen=True)
class WorkbenchConfig:
    """General Workbench UI configuration loaded from project-local JSON."""

    notebook: NotebookUiConfig = NotebookUiConfig()
    diagnostics: tuple[str, ...] = ()
    config_path: Path | None = None
    loaded: bool = False


def load_workbench_config(project_root: str | Path | None) -> WorkbenchConfig:
    """Load `.pyxcybsim/config.json` with robust UI-only fallback."""

    if project_root is None:
        return WorkbenchConfig()
    path = Path(project_root) / CONFIG_RELATIVE_PATH
    if not path.exists():
        return WorkbenchConfig(config_path=path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return WorkbenchConfig(
            config_path=path,
            diagnostics=(f"Unable to read Workbench config {path}: {exc}",),
        )
    except json.JSONDecodeError as exc:
        return WorkbenchConfig(
            config_path=path,
            diagnostics=(f"Invalid Workbench config {path}: {exc}",),
        )
    if not isinstance(data, dict):
        return WorkbenchConfig(
            config_path=path,
            diagnostics=(f"Workbench config must be a JSON object: {path}",),
        )
    diagnostics: list[str] = []
    notebook = data.get("notebook")
    cell_width = DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS
    if isinstance(notebook, dict):
        cell_width = _int_in_range(
            notebook.get("cell_width_chars"),
            fallback=DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS,
            minimum=MIN_NOTEBOOK_CELL_WIDTH_CHARS,
            maximum=MAX_NOTEBOOK_CELL_WIDTH_CHARS,
            diagnostics=diagnostics,
            label="notebook.cell_width_chars",
        )
    return WorkbenchConfig(
        notebook=NotebookUiConfig(cell_width_chars=cell_width),
        diagnostics=tuple(diagnostics),
        config_path=path,
        loaded=True,
    )


def ensure_workbench_config(project_root: str | Path | None) -> WorkbenchConfig:
    """Create the project-local default config when it is missing, then load it."""

    if project_root is None:
        return WorkbenchConfig()
    path = Path(project_root) / CONFIG_RELATIVE_PATH
    if not path.exists():
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(DEFAULT_CONFIG_DATA, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            return WorkbenchConfig(
                config_path=path,
                diagnostics=(f"Unable to create Workbench config {path}: {exc}",),
            )
    return load_workbench_config(project_root)


def find_project_root_for_config(path: str | Path) -> Path:
    """Return the nearest ancestor that owns Workbench config or `pyproject.toml`."""

    start = Path(path).resolve()
    current = start if start.is_dir() else start.parent
    for candidate in (current, *current.parents):
        if (candidate / CONFIG_RELATIVE_PATH).exists() or (candidate / "pyproject.toml").exists():
            return candidate
    return current


def _int_in_range(
    value: Any,
    *,
    fallback: int,
    minimum: int,
    maximum: int,
    diagnostics: list[str],
    label: str,
) -> int:
    if value is None:
        return fallback
    if not isinstance(value, int):
        diagnostics.append(f"Ignored non-integer {label}: {value!r}")
        return fallback
    if value < minimum or value > maximum:
        diagnostics.append(
            f"Ignored out-of-range {label}: {value!r}; expected {minimum}..{maximum}"
        )
        return fallback
    return value
