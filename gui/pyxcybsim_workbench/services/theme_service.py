"""Workbench theme planning and QSS generation.

This module is intentionally Qt-free so theme configuration can be tested
without launching the GUI runtime. Applying the resulting stylesheet remains a
main-window responsibility.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from string import Template

from .workbench_config_service import SUPPORTED_THEME_NAMES, WorkbenchConfig

STYLE_RESOURCE_DIR = Path(__file__).resolve().parents[1] / "resources" / "styles"


@dataclass(frozen=True)
class ThemeApplicationPlan:
    """Concrete stylesheet and UI sizing values for a Workbench theme."""

    name: str
    stylesheet: str
    accent_color: str
    menu_point_size: int
    tree_point_size: int
    editor_point_size: int
    notebook_point_size: int
    ui_point_size: int
    tree_row_height: int
    panel_border_radius: int
    panel_spacing: int
    editor_line_height: int
    diagnostics: tuple[str, ...] = ()


def build_theme_application_plan(
    config: WorkbenchConfig,
    *,
    requested_theme: str | None = None,
) -> ThemeApplicationPlan:
    """Build the QSS application plan for a Workbench config."""

    diagnostics: list[str] = []
    theme_name = _normalise_theme_name(requested_theme or config.theme.name, diagnostics)
    palette = config.theme.palette_for(theme_name)
    values = {
        **palette,
        **_derived_palette_values(theme_name, palette, config.theme.accent_color),
        "accent_color": config.theme.accent_color,
        "menu_point_size": str(config.fonts.menu_point_size),
        "tree_point_size": str(config.fonts.tree_point_size),
        "editor_point_size": str(config.fonts.editor_point_size),
        "notebook_point_size": str(config.fonts.notebook_point_size),
        "ui_point_size": str(config.fonts.ui_point_size),
        "tree_row_height": str(config.layout.tree_row_height),
        "panel_border_radius": str(config.layout.panel_border_radius),
        "panel_spacing": str(config.layout.panel_spacing),
        "editor_line_height": str(config.layout.editor_line_height),
    }
    stylesheet = _load_template(theme_name, diagnostics).safe_substitute(values)
    return ThemeApplicationPlan(
        name=theme_name,
        stylesheet=stylesheet,
        accent_color=config.theme.accent_color,
        menu_point_size=config.fonts.menu_point_size,
        tree_point_size=config.fonts.tree_point_size,
        editor_point_size=config.fonts.editor_point_size,
        notebook_point_size=config.fonts.notebook_point_size,
        ui_point_size=config.fonts.ui_point_size,
        tree_row_height=config.layout.tree_row_height,
        panel_border_radius=config.layout.panel_border_radius,
        panel_spacing=config.layout.panel_spacing,
        editor_line_height=config.layout.editor_line_height,
        diagnostics=(*config.diagnostics, *diagnostics),
    )


def _normalise_theme_name(value: str, diagnostics: list[str]) -> str:
    normalised = value.lower()
    if normalised in SUPPORTED_THEME_NAMES:
        return normalised
    diagnostics.append(f"Unsupported Workbench theme {value!r}; using light.")
    return "light"


def _load_template(theme_name: str, diagnostics: list[str]) -> Template:
    path = STYLE_RESOURCE_DIR / f"{theme_name}.qss"
    try:
        return Template(path.read_text(encoding="utf-8"))
    except OSError as exc:
        diagnostics.append(f"Unable to read Workbench theme resource {path}: {exc}")
        return Template(_fallback_template())


def _derived_palette_values(
    theme_name: str,
    palette: dict[str, str],
    accent_color: str,
) -> dict[str, str]:
    if theme_name == "dark":
        return {
            "main_background": "#1e1e1e",
            "toolbar_background": "#2d2d30",
            "header_background": "#2d2d30",
            "hover_background": "#323233",
            "selected_background": "#37373d",
            "text_color": "#d4d4d4",
            "muted_text_color": "#9da5b4",
            "disabled_text_color": "#6f7782",
            "input_background": palette["workspace_background"],
            "status_background": "#252526",
            "status_text_color": "#d4d4d4",
            "accent_hover": accent_color,
            "accent_pressed": "#1f5f9d",
        }
    return {
        "main_background": "#eef1f4",
        "toolbar_background": "#f1f3f5",
        "header_background": "#eceff3",
        "hover_background": "#e8eef6",
        "selected_background": "#dbeafe",
        "text_color": "#20242a",
        "muted_text_color": "#5f6b7a",
        "disabled_text_color": "#8b95a1",
        "input_background": palette["workspace_background"],
        "status_background": palette["panel_background"],
        "status_text_color": "#20242a",
        "accent_hover": "#255a95",
        "accent_pressed": "#1f4d80",
    }


def _fallback_template() -> str:
    return """
QMainWindow, QWidget#workbench_central_shell {
    background: $main_background;
    color: $text_color;
    font-size: ${ui_point_size}pt;
}
QWidget#experiment_workspace,
QWidget#model_workspace,
QWidget#monitor_workspace,
QScrollArea#selection_info_panel,
QTabWidget::pane,
QTreeView,
QPlainTextEdit,
QTextEdit {
    background: $workspace_background;
    color: $text_color;
    border: 1px solid $border;
}
QTabBar::tab:selected {
    background: $workspace_background;
    border-top: 2px solid $accent_color;
}
QStatusBar {
    background: $status_background;
    color: $status_text_color;
    border-top: 1px solid $border;
}
"""
