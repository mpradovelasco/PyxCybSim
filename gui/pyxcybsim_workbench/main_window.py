"""Minimal PySide6 main-window shell for the Workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .actions import install_default_actions
from .app import require_qt_runtime
from .docking import create_dock_widget
from .settings import WorkbenchSettings


def create_main_window(
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
) -> Any:
    """Create the first Workbench shell with the agreed dock layout."""

    active_settings = settings or WorkbenchSettings()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMainWindow, QSplitter, QVBoxLayout, QWidget

    from .widgets.experiment_workspace import create_experiment_workspace
    from .widgets.mode_banner import create_mode_banner
    from .widgets.model_workspace import create_model_workspace
    from .widgets.monitor_workspace import create_monitor_workspace
    from .widgets.project_tree import create_project_tree

    window = QMainWindow()
    window.setObjectName("pyxcybsim_workbench_main_window")
    window.setWindowTitle("PyxCybSim Workbench")
    window.resize(1280, 820)

    shell = QWidget()
    shell.setObjectName("workbench_central_shell")
    shell_layout = QVBoxLayout(shell)
    shell_layout.setContentsMargins(8, 8, 8, 8)
    shell_layout.setSpacing(6)
    shell_layout.addWidget(create_mode_banner(settings=active_settings))

    workspace_splitter = QSplitter(Qt.Orientation.Vertical)
    workspace_splitter.setObjectName("experiment_model_splitter")
    workspace_splitter.addWidget(create_experiment_workspace())
    workspace_splitter.addWidget(create_model_workspace())
    workspace_splitter.setStretchFactor(0, 3)
    workspace_splitter.setStretchFactor(1, 2)
    shell_layout.addWidget(workspace_splitter, 1)
    window.setCentralWidget(shell)

    project_dock = create_dock_widget(
        "Project",
        create_project_tree(project_root=project_root),
        object_name="project_tree_dock",
    )
    monitor_dock = create_dock_widget(
        "Monitor",
        create_monitor_workspace(),
        object_name="monitor_workspace_dock",
    )
    tools_dock = create_dock_widget(
        "Tools",
        _create_tools_placeholder(),
        object_name="tools_placeholder_dock",
        floating=True,
    )
    window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, project_dock)
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, monitor_dock)
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, tools_dock)

    install_default_actions(window)
    window.statusBar().showMessage(f"{active_settings.mode.value} mode")
    return window


def _create_tools_placeholder() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("tools_placeholder")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    label = QLabel("Tools")
    label.setObjectName("tools_placeholder_label")
    layout.addWidget(label)
    layout.addStretch(1)
    return widget
