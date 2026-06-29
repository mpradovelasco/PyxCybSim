"""Docking helpers for the Workbench shell."""

from __future__ import annotations

from typing import Any

from .app import require_qt_runtime


def create_dock_widget(
    title: str,
    widget: Any,
    *,
    object_name: str,
    floating: bool = False,
) -> Any:
    """Create a named QDockWidget without binding scientific behavior."""

    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDockWidget

    dock = QDockWidget(title)
    dock.setObjectName(object_name)
    dock.setWidget(widget)
    dock.setAllowedAreas(
        Qt.DockWidgetArea.LeftDockWidgetArea
        | Qt.DockWidgetArea.RightDockWidgetArea
        | Qt.DockWidgetArea.BottomDockWidgetArea
    )
    dock.setFloating(floating)
    return dock
