"""Optional PySide6 widgets for plot recipe previews."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime
from ..services.plot_service import summarize_plot_recipe
from ..viewmodels.plots import PlotRecipe


def create_plot_viewer_placeholder() -> Any:
    """Create a compact placeholder for future plot previews."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("plot_viewer_placeholder")
    widget.setProperty("plot_viewer_available", True)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("Plots")
    title.setObjectName("plot_viewer_placeholder_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget


def create_plot_viewer_widget(recipe: PlotRecipe, *, parent: Any | None = None) -> Any:
    """Create a compact plot recipe preview widget."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

    widget = QWidget(parent)
    widget.setObjectName("plot_viewer")
    widget.setProperty("plot_kind", recipe.plot_kind.value)
    widget.setProperty("x_column", recipe.x_column)
    widget.setProperty("y_columns", ",".join(recipe.y_columns))
    widget.setProperty("group_by", ",".join(recipe.group_by))
    widget.setProperty("source_path", "" if recipe.source_path is None else str(recipe.source_path))
    widget.setProperty("output_path", "" if recipe.output_path is None else str(recipe.output_path))

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel(recipe.title or "Plot Recipe")
    title.setObjectName("plot_viewer_title")
    layout.addWidget(title)

    preview = QPlainTextEdit()
    preview.setObjectName("plot_viewer_recipe")
    preview.setReadOnly(True)
    preview.setPlainText(_recipe_text(recipe))
    layout.addWidget(preview, 1)
    return widget


def _recipe_text(recipe: PlotRecipe) -> str:
    return "\n".join(f"{key}: {value}" for key, value in summarize_plot_recipe(recipe))
