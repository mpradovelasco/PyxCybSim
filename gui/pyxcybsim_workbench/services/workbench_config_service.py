"""Project-local Workbench configuration.

This service reads non-scientific Workbench preferences only. Missing or invalid
configuration falls back to built-in UI defaults and never changes runtime
simulation behavior.
"""

from __future__ import annotations

import contextlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.config import paths as config_paths
from core.config.project_context import PROJECT_CONFIG_MARKER, is_project_root, owning_project_root

CONFIG_RELATIVE_PATH = PROJECT_CONFIG_MARKER
DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS = 88
MIN_NOTEBOOK_CELL_WIDTH_CHARS = 40
MAX_NOTEBOOK_CELL_WIDTH_CHARS = 160
SUPPORTED_THEME_NAMES = ("light", "dark")
DEFAULT_THEME_NAME = "light"
DEFAULT_ACCENT_COLOR = "#2f6db3"
DEFAULT_LIGHT_THEME = {
    "panel_background": "#f7f7f7",
    "workspace_background": "#ffffff",
    "border": "#c8c8c8",
    "soft_border": "#dddddd",
}
DEFAULT_DARK_THEME = {
    "panel_background": "#252526",
    "workspace_background": "#1e1e1e",
    "border": "#3c3c3c",
    "soft_border": "#2d2d30",
}
DEFAULT_FONT_CONFIG = {
    "menu_point_size": 9,
    "tree_point_size": 9,
    "editor_point_size": 10,
    "notebook_point_size": 10,
    "ui_point_size": 9,
}
DEFAULT_LAYOUT_CONFIG = {
    "tree_row_height": 22,
    "panel_border_radius": 4,
    "panel_spacing": 4,
    "editor_line_height": 0,
}
DEFAULT_FEEDBACK_CONFIG = {
    "auto_open_lower_panel": True,
    "auto_select_diagnostics_on_error": True,
    "auto_select_execution_on_run": True,
}
DEFAULT_CONFIG_DATA = {
    "notebook": {
        "cell_width_chars": DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS,
    },
    "workbench": {
        "theme": {
            "name": DEFAULT_THEME_NAME,
            "accent_color": DEFAULT_ACCENT_COLOR,
            "light": DEFAULT_LIGHT_THEME,
            "dark": DEFAULT_DARK_THEME,
        },
        "fonts": DEFAULT_FONT_CONFIG,
        "layout": DEFAULT_LAYOUT_CONFIG,
        "feedback": DEFAULT_FEEDBACK_CONFIG,
    },
}
_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass(frozen=True)
class NotebookUiConfig:
    """Notebook editor UI preferences."""

    cell_width_chars: int = DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS


@dataclass(frozen=True)
class WorkbenchThemeConfig:
    """Workbench visual theme preferences."""

    name: str = DEFAULT_THEME_NAME
    accent_color: str = DEFAULT_ACCENT_COLOR
    light: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_LIGHT_THEME))
    dark: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_DARK_THEME))

    def palette_for(self, name: str | None = None) -> dict[str, str]:
        """Return the named palette with a safe light fallback."""

        return self.dark if (name or self.name) == "dark" else self.light


@dataclass(frozen=True)
class WorkbenchFontConfig:
    """Configurable Workbench font sizes in points."""

    menu_point_size: int = DEFAULT_FONT_CONFIG["menu_point_size"]
    tree_point_size: int = DEFAULT_FONT_CONFIG["tree_point_size"]
    editor_point_size: int = DEFAULT_FONT_CONFIG["editor_point_size"]
    notebook_point_size: int = DEFAULT_FONT_CONFIG["notebook_point_size"]
    ui_point_size: int = DEFAULT_FONT_CONFIG["ui_point_size"]


@dataclass(frozen=True)
class WorkbenchLayoutConfig:
    """Compact GUI layout preferences."""

    tree_row_height: int = DEFAULT_LAYOUT_CONFIG["tree_row_height"]
    panel_border_radius: int = DEFAULT_LAYOUT_CONFIG["panel_border_radius"]
    panel_spacing: int = DEFAULT_LAYOUT_CONFIG["panel_spacing"]
    editor_line_height: int = DEFAULT_LAYOUT_CONFIG["editor_line_height"]


@dataclass(frozen=True)
class WorkbenchFeedbackConfig:
    """Lower feedback panel notification policy."""

    auto_open_lower_panel: bool = DEFAULT_FEEDBACK_CONFIG["auto_open_lower_panel"]
    auto_select_diagnostics_on_error: bool = DEFAULT_FEEDBACK_CONFIG[
        "auto_select_diagnostics_on_error"
    ]
    auto_select_execution_on_run: bool = DEFAULT_FEEDBACK_CONFIG[
        "auto_select_execution_on_run"
    ]


@dataclass(frozen=True)
class WorkbenchConfig:
    """General Workbench UI configuration loaded from project-local JSON."""

    notebook: NotebookUiConfig = NotebookUiConfig()
    theme: WorkbenchThemeConfig = field(default_factory=WorkbenchThemeConfig)
    fonts: WorkbenchFontConfig = WorkbenchFontConfig()
    layout: WorkbenchLayoutConfig = WorkbenchLayoutConfig()
    feedback: WorkbenchFeedbackConfig = WorkbenchFeedbackConfig()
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
    notebook = _dict_or_empty(data.get("notebook"), diagnostics, "notebook")
    workbench = _dict_or_empty(data.get("workbench"), diagnostics, "workbench")
    return WorkbenchConfig(
        notebook=_load_notebook_config(notebook, diagnostics),
        theme=_load_theme_config(
            _dict_or_empty(workbench.get("theme"), diagnostics, "workbench.theme"),
            diagnostics,
        ),
        fonts=_load_font_config(
            _dict_or_empty(workbench.get("fonts"), diagnostics, "workbench.fonts"),
            diagnostics,
        ),
        layout=_load_layout_config(
            _dict_or_empty(workbench.get("layout"), diagnostics, "workbench.layout"),
            diagnostics,
        ),
        feedback=_load_feedback_config(
            _dict_or_empty(workbench.get("feedback"), diagnostics, "workbench.feedback"),
            diagnostics,
        ),
        diagnostics=tuple(diagnostics),
        config_path=path,
        loaded=True,
    )


def _is_project_root_candidate(candidate: Path) -> bool:
    """Return whether `candidate` itself satisfies the project-root criterion.

    This is the exact per-candidate test `find_project_root_for_config` applies
    while walking ancestors, exposed standalone so a caller can check one
    resolved directory without walking and without duplicating the criterion.
    The criterion itself lives in `core.config.project_context`, which also
    decides the project that owns an `.experimentspec`.
    """

    return is_project_root(candidate)


def ensure_workbench_config(
    project_root: str | Path | None,
    *,
    explicit_project_root: bool = False,
) -> WorkbenchConfig:
    """Create the project-local default config when the root is identifiable.

    Creation is guarded: by default the file is written only when
    `project_root` itself satisfies the project-root criterion (an existing
    `.pyxcybsim/config.json` or `pyproject.toml` at that exact directory). This
    prevents scattering `.pyxcybsim/` into an arbitrary directory when the
    Workbench is launched from a shortcut or an unrelated working directory.
    The check is not an ancestor walk: it applies to the given root only, so
    `--project-root` never creates configuration somewhere other than the
    directory named.

    `explicit_project_root` is true only when the user supplied
    `--project-root` on the command line (follow-up #4, G4). That is explicit
    intent to make that existing directory a PyxCybSim project, so the config
    is created there even without a marker. An existing config is never
    overwritten, a missing directory is never created, and a directory inside
    the PyxCybSim installation is never marked, whichever way it was chosen.
    Otherwise this falls back to `load_workbench_config` and starts on
    built-in defaults with a diagnostic.
    """

    if project_root is None:
        return WorkbenchConfig()
    root = Path(project_root)
    path = root / CONFIG_RELATIVE_PATH
    if not path.exists():
        if config_paths.is_inside_installation(root):
            return WorkbenchConfig(
                config_path=path,
                diagnostics=(
                    f"Workbench config not created: {root} is inside the PyxCybSim "
                    "installation, which an upgrade replaces and an uninstall removes; "
                    "open a project folder outside it.",
                ),
            )
        explicit_directory = explicit_project_root and root.is_dir()
        if not explicit_directory and not _is_project_root_candidate(root):
            if not explicit_project_root:
                reason = (
                    f"{root} is not identifiable as a project root (no "
                    ".pyxcybsim/config.json or pyproject.toml there)"
                )
            elif root.exists():
                reason = f"{root} is not a directory"
            else:
                reason = f"{root} does not exist"
            return WorkbenchConfig(
                config_path=path,
                diagnostics=(f"Workbench config not created: {reason}.",),
            )
        refusal = _create_default_config(root, path)
        if refusal is not None:
            return WorkbenchConfig(config_path=path, diagnostics=(refusal,))
    return load_workbench_config(project_root)


def _linked_config_location(root: Path, path: Path) -> bool:
    """Whether `.pyxcybsim` or its config is a link (symlink or junction) out of `root`."""

    config_dir = path.parent
    if config_dir.is_symlink() or path.is_symlink():
        return True
    # A Windows junction is not a symlink, but resolves elsewhere.
    return config_dir.exists() and config_dir.resolve() != root.resolve() / config_dir.name


def _create_default_config(root: Path, path: Path) -> str | None:
    """Create the default config exclusively; return a diagnostic when refused.

    The file is opened in exclusive mode, so a config written meanwhile by
    another starting Workbench is kept and loaded, never truncated. A link at
    `.pyxcybsim` or at the config file is refused before anything is written,
    so the write cannot be redirected out of the chosen folder.
    """

    if _linked_config_location(root, path):
        return (
            f"Workbench config not created: {path.parent} or {path.name} is a link out of "
            f"{root}; remove the link or create the config yourself."
        )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        # Includes FileExistsError: `.pyxcybsim` exists but is not a directory.
        return f"Unable to create Workbench config {path}: {exc}"
    if _linked_config_location(root, path):
        return f"Workbench config not created: {path.parent} is a link out of {root}."
    created = False
    try:
        with path.open("x", encoding="utf-8") as handle:
            created = True
            handle.write(json.dumps(DEFAULT_CONFIG_DATA, indent=2) + "\n")
    except FileExistsError:
        return None  # another starter created it first: keep and load theirs
    except OSError as exc:
        if created:
            # Only the file this call created; if it is held open elsewhere the
            # removal fails quietly and the diagnostic below still applies.
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        return f"Unable to create Workbench config {path}: {exc}"
    return None


def save_workbench_theme_name(
    project_root: str | Path | None,
    theme_name: str,
) -> WorkbenchConfig:
    """Persist the selected UI theme in `.pyxcybsim/config.json`.

    This function updates only Workbench UI preferences. It preserves unrelated
    project-local configuration keys and never touches scientific artifacts.
    """

    if project_root is None:
        return WorkbenchConfig(
            diagnostics=("Unable to save Workbench theme without a project root.",),
        )
    diagnostics: list[str] = []
    normalized = _theme_name_or_default(theme_name, diagnostics)
    path = Path(project_root) / CONFIG_RELATIVE_PATH
    data = _read_json_object_for_update(path, diagnostics)
    if data is None:
        return WorkbenchConfig(config_path=path, diagnostics=tuple(diagnostics))
    workbench = data.setdefault("workbench", {})
    if not isinstance(workbench, dict):
        diagnostics.append("Unable to save theme: workbench config must be a JSON object.")
        return WorkbenchConfig(config_path=path, diagnostics=tuple(diagnostics))
    theme = workbench.setdefault("theme", {})
    if not isinstance(theme, dict):
        diagnostics.append("Unable to save theme: workbench.theme must be a JSON object.")
        return WorkbenchConfig(config_path=path, diagnostics=tuple(diagnostics))
    theme["name"] = normalized
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        return WorkbenchConfig(
            config_path=path,
            diagnostics=(f"Unable to write Workbench config {path}: {exc}",),
        )
    saved = load_workbench_config(project_root)
    if diagnostics:
        return WorkbenchConfig(
            notebook=saved.notebook,
            theme=saved.theme,
            fonts=saved.fonts,
            layout=saved.layout,
            feedback=saved.feedback,
            diagnostics=(*diagnostics, *saved.diagnostics),
            config_path=saved.config_path,
            loaded=saved.loaded,
        )
    return saved


def save_workbench_appearance(
    project_root: str | Path | None,
    *,
    theme_name: str,
    accent_color: str,
    menu_point_size: int,
    tree_point_size: int,
    editor_point_size: int,
    notebook_point_size: int,
    ui_point_size: int,
    tree_row_height: int,
    panel_border_radius: int,
    panel_spacing: int,
    editor_line_height: int,
) -> WorkbenchConfig:
    """Persist project-local Workbench appearance preferences."""

    if project_root is None:
        return WorkbenchConfig(
            diagnostics=("Unable to save Workbench appearance without a project root.",),
        )
    diagnostics: list[str] = []
    path = Path(project_root) / CONFIG_RELATIVE_PATH
    data = _read_json_object_for_update(path, diagnostics)
    if data is None:
        return WorkbenchConfig(config_path=path, diagnostics=tuple(diagnostics))
    workbench = _ensure_json_object(data, "workbench", diagnostics)
    theme = _ensure_json_object(workbench, "theme", diagnostics)
    fonts = _ensure_json_object(workbench, "fonts", diagnostics)
    layout = _ensure_json_object(workbench, "layout", diagnostics)
    if diagnostics:
        return WorkbenchConfig(config_path=path, diagnostics=tuple(diagnostics))
    theme["name"] = _theme_name_or_default(theme_name, diagnostics)
    theme["accent_color"] = _color_or_default(
        accent_color,
        DEFAULT_ACCENT_COLOR,
        diagnostics,
        "workbench.theme.accent_color",
    )
    fonts.update(
        {
            "menu_point_size": menu_point_size,
            "tree_point_size": tree_point_size,
            "editor_point_size": editor_point_size,
            "notebook_point_size": notebook_point_size,
            "ui_point_size": ui_point_size,
        }
    )
    layout.update(
        {
            "tree_row_height": tree_row_height,
            "panel_border_radius": panel_border_radius,
            "panel_spacing": panel_spacing,
            "editor_line_height": editor_line_height,
        }
    )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        return WorkbenchConfig(
            config_path=path,
            diagnostics=(f"Unable to write Workbench config {path}: {exc}",),
        )
    saved = load_workbench_config(project_root)
    if diagnostics:
        return WorkbenchConfig(
            notebook=saved.notebook,
            theme=saved.theme,
            fonts=saved.fonts,
            layout=saved.layout,
            feedback=saved.feedback,
            diagnostics=(*diagnostics, *saved.diagnostics),
            config_path=saved.config_path,
            loaded=saved.loaded,
        )
    return saved


def find_project_root_for_config(path: str | Path) -> Path:
    """Return the nearest ancestor that owns Workbench config or `pyproject.toml`."""

    return owning_project_root(path)[0]


def _load_notebook_config(data: dict[str, Any], diagnostics: list[str]) -> NotebookUiConfig:
    cell_width = _int_in_range(
        data.get("cell_width_chars"),
        fallback=DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS,
        minimum=MIN_NOTEBOOK_CELL_WIDTH_CHARS,
        maximum=MAX_NOTEBOOK_CELL_WIDTH_CHARS,
        diagnostics=diagnostics,
        label="notebook.cell_width_chars",
    )
    return NotebookUiConfig(cell_width_chars=cell_width)


def _load_theme_config(data: dict[str, Any], diagnostics: list[str]) -> WorkbenchThemeConfig:
    return WorkbenchThemeConfig(
        name=_theme_name_or_default(data.get("name"), diagnostics),
        accent_color=_color_or_default(
            data.get("accent_color"),
            DEFAULT_ACCENT_COLOR,
            diagnostics,
            "workbench.theme.accent_color",
        ),
        light=_load_palette(
            _dict_or_empty(data.get("light"), diagnostics, "workbench.theme.light"),
            DEFAULT_LIGHT_THEME,
            diagnostics,
            "workbench.theme.light",
        ),
        dark=_load_palette(
            _dict_or_empty(data.get("dark"), diagnostics, "workbench.theme.dark"),
            DEFAULT_DARK_THEME,
            diagnostics,
            "workbench.theme.dark",
        ),
    )


def _load_font_config(data: dict[str, Any], diagnostics: list[str]) -> WorkbenchFontConfig:
    return WorkbenchFontConfig(
        menu_point_size=_int_in_range(
            data.get("menu_point_size"),
            fallback=DEFAULT_FONT_CONFIG["menu_point_size"],
            minimum=7,
            maximum=18,
            diagnostics=diagnostics,
            label="workbench.fonts.menu_point_size",
        ),
        tree_point_size=_int_in_range(
            data.get("tree_point_size"),
            fallback=DEFAULT_FONT_CONFIG["tree_point_size"],
            minimum=7,
            maximum=18,
            diagnostics=diagnostics,
            label="workbench.fonts.tree_point_size",
        ),
        editor_point_size=_int_in_range(
            data.get("editor_point_size"),
            fallback=DEFAULT_FONT_CONFIG["editor_point_size"],
            minimum=7,
            maximum=20,
            diagnostics=diagnostics,
            label="workbench.fonts.editor_point_size",
        ),
        notebook_point_size=_int_in_range(
            data.get("notebook_point_size"),
            fallback=DEFAULT_FONT_CONFIG["notebook_point_size"],
            minimum=7,
            maximum=20,
            diagnostics=diagnostics,
            label="workbench.fonts.notebook_point_size",
        ),
        ui_point_size=_int_in_range(
            data.get("ui_point_size"),
            fallback=DEFAULT_FONT_CONFIG["ui_point_size"],
            minimum=7,
            maximum=18,
            diagnostics=diagnostics,
            label="workbench.fonts.ui_point_size",
        ),
    )


def _load_layout_config(
    data: dict[str, Any],
    diagnostics: list[str],
) -> WorkbenchLayoutConfig:
    return WorkbenchLayoutConfig(
        tree_row_height=_int_in_range(
            data.get("tree_row_height"),
            fallback=DEFAULT_LAYOUT_CONFIG["tree_row_height"],
            minimum=16,
            maximum=40,
            diagnostics=diagnostics,
            label="workbench.layout.tree_row_height",
        ),
        panel_border_radius=_int_in_range(
            data.get("panel_border_radius"),
            fallback=DEFAULT_LAYOUT_CONFIG["panel_border_radius"],
            minimum=0,
            maximum=12,
            diagnostics=diagnostics,
            label="workbench.layout.panel_border_radius",
        ),
        panel_spacing=_int_in_range(
            data.get("panel_spacing"),
            fallback=DEFAULT_LAYOUT_CONFIG["panel_spacing"],
            minimum=0,
            maximum=12,
            diagnostics=diagnostics,
            label="workbench.layout.panel_spacing",
        ),
        editor_line_height=_int_in_range(
            data.get("editor_line_height"),
            fallback=DEFAULT_LAYOUT_CONFIG["editor_line_height"],
            minimum=0,
            maximum=40,
            diagnostics=diagnostics,
            label="workbench.layout.editor_line_height",
        ),
    )


def _load_feedback_config(
    data: dict[str, Any],
    diagnostics: list[str],
) -> WorkbenchFeedbackConfig:
    return WorkbenchFeedbackConfig(
        auto_open_lower_panel=_bool_or_default(
            data.get("auto_open_lower_panel"),
            DEFAULT_FEEDBACK_CONFIG["auto_open_lower_panel"],
            diagnostics,
            "workbench.feedback.auto_open_lower_panel",
        ),
        auto_select_diagnostics_on_error=_bool_or_default(
            data.get("auto_select_diagnostics_on_error"),
            DEFAULT_FEEDBACK_CONFIG["auto_select_diagnostics_on_error"],
            diagnostics,
            "workbench.feedback.auto_select_diagnostics_on_error",
        ),
        auto_select_execution_on_run=_bool_or_default(
            data.get("auto_select_execution_on_run"),
            DEFAULT_FEEDBACK_CONFIG["auto_select_execution_on_run"],
            diagnostics,
            "workbench.feedback.auto_select_execution_on_run",
        ),
    )


def _load_palette(
    data: dict[str, Any],
    defaults: dict[str, str],
    diagnostics: list[str],
    label: str,
) -> dict[str, str]:
    palette = dict(defaults)
    for key, fallback in defaults.items():
        palette[key] = _color_or_default(
            data.get(key),
            fallback,
            diagnostics,
            f"{label}.{key}",
        )
    return palette


def _read_json_object_for_update(path: Path, diagnostics: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG_DATA))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        diagnostics.append(f"Unable to read Workbench config {path}: {exc}")
        return None
    except json.JSONDecodeError as exc:
        diagnostics.append(f"Invalid Workbench config {path}: {exc}")
        return None
    if not isinstance(data, dict):
        diagnostics.append(f"Workbench config must be a JSON object: {path}")
        return None
    return data


def _ensure_json_object(
    data: dict[str, Any],
    key: str,
    diagnostics: list[str],
) -> dict[str, Any]:
    value = data.setdefault(key, {})
    if isinstance(value, dict):
        return value
    diagnostics.append(f"Unable to save Workbench config: {key} must be a JSON object.")
    return {}


def _dict_or_empty(value: Any, diagnostics: list[str], label: str) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    diagnostics.append(f"Ignored non-object {label}: {value!r}")
    return {}


def _theme_name_or_default(value: Any, diagnostics: list[str]) -> str:
    if value is None:
        return DEFAULT_THEME_NAME
    if isinstance(value, str) and value.lower() in SUPPORTED_THEME_NAMES:
        return value.lower()
    diagnostics.append(f"Ignored unsupported workbench.theme.name: {value!r}")
    return DEFAULT_THEME_NAME


def _color_or_default(
    value: Any,
    fallback: str,
    diagnostics: list[str],
    label: str,
) -> str:
    if value is None:
        return fallback
    if isinstance(value, str) and _COLOR_RE.fullmatch(value):
        return value.lower()
    diagnostics.append(f"Ignored invalid color {label}: {value!r}")
    return fallback


def _bool_or_default(
    value: Any,
    fallback: bool,
    diagnostics: list[str],
    label: str,
) -> bool:
    if value is None:
        return fallback
    if isinstance(value, bool):
        return value
    diagnostics.append(f"Ignored non-boolean {label}: {value!r}")
    return fallback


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
