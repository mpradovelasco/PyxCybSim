"""Workbench mode banner widget."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime
from ..modes import WorkbenchMode
from ..settings import WorkbenchSettings


def create_mode_banner(*, settings: WorkbenchSettings | None = None) -> Any:
    """Create a compact banner showing the active Workbench mode."""

    active_settings = settings or WorkbenchSettings()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel

    label = QLabel(active_settings.mode.value.upper())
    label.setObjectName("mode_banner")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setMinimumHeight(28)
    label.setStyleSheet(_mode_stylesheet(active_settings.mode))
    return label


def _mode_stylesheet(mode: WorkbenchMode) -> str:
    if mode is WorkbenchMode.ADVANCED:
        return "QLabel#mode_banner { background: #2f4f4f; color: white; font-weight: 600; }"
    return "QLabel#mode_banner { background: #edf2f7; color: #1a202c; font-weight: 600; }"
