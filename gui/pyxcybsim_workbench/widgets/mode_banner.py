"""Workbench mode banner widget."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime
from ..settings import WorkbenchSettings


def create_mode_banner(*, settings: WorkbenchSettings | None = None) -> Any:
    """Create a compact banner showing the active Workbench mode."""

    active_settings = settings or WorkbenchSettings()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel

    label = QLabel(active_settings.mode.value.upper())
    label.setObjectName("mode_banner")
    label.setProperty("workbench_mode", active_settings.mode.value)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setMinimumHeight(18)
    return label
