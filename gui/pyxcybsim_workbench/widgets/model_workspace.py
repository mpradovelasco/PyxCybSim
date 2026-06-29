"""Model workspace placeholder widget."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime


def create_model_workspace() -> Any:
    """Create the lower central placeholder for model work."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("model_workspace")
    widget.setProperty("simulation_builder_widgets_available", True)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("Model Workspace")
    title.setObjectName("model_workspace_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget
