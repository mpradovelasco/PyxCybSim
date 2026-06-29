"""Experiment workspace placeholder widget."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime


def create_experiment_workspace() -> Any:
    """Create the top central placeholder for experiment work."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("experiment_workspace")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("Experiment Workspace")
    title.setObjectName("experiment_workspace_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget
