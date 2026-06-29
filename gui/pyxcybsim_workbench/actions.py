"""Small action helpers for the Workbench shell."""

from __future__ import annotations

from typing import Any

from .app import require_qt_runtime


def install_default_actions(window: Any) -> dict[str, Any]:
    """Install shell-level menu actions and return them by stable key."""

    require_qt_runtime()
    from PySide6.QtGui import QAction

    file_menu = window.menuBar().addMenu("&File")
    quit_action = QAction("Exit", window)
    quit_action.setObjectName("action_exit")
    quit_action.triggered.connect(window.close)
    file_menu.addAction(quit_action)

    view_menu = window.menuBar().addMenu("&View")
    reset_layout_action = QAction("Reset Layout", window)
    reset_layout_action.setObjectName("action_reset_layout")
    view_menu.addAction(reset_layout_action)

    return {
        "exit": quit_action,
        "reset_layout": reset_layout_action,
    }
