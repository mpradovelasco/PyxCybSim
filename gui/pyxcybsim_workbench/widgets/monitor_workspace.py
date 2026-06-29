"""Monitor workspace placeholder widget."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime


def create_monitor_workspace() -> Any:
    """Create the right-side monitor placeholder."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("monitor_workspace")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("Monitor")
    title.setObjectName("monitor_workspace_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget
