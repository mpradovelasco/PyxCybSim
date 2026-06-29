"""Small action helpers for the Workbench shell."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from .app import require_qt_runtime
from .services.external_editor_service import ExternalEditorRequest, build_external_editor_request
from .settings import WorkbenchSettings


def build_open_external_editor_request(
    paths: Iterable[str | Path],
    *,
    settings: WorkbenchSettings | None = None,
) -> ExternalEditorRequest:
    """Build an external-editor request for action handlers without launching."""

    return build_external_editor_request(paths, settings=settings)


def install_default_actions(window: Any) -> dict[str, Any]:
    """Install shell-level menu actions and return them by stable key."""

    require_qt_runtime()
    from PySide6.QtGui import QAction

    file_menu = window.menuBar().addMenu("&File")
    new_model_spec_action = QAction("New Model Spec", window)
    new_model_spec_action.setObjectName("action_new_modelspec")
    file_menu.addAction(new_model_spec_action)

    new_experiment_spec_action = QAction("New Experiment Spec", window)
    new_experiment_spec_action.setObjectName("action_new_experimentspec")
    file_menu.addAction(new_experiment_spec_action)

    open_external_action = QAction("Open Externally", window)
    open_external_action.setObjectName("action_open_external")
    open_external_action.setEnabled(False)
    file_menu.addAction(open_external_action)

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
        "new_experiment_spec": new_experiment_spec_action,
        "new_model_spec": new_model_spec_action,
        "open_external": open_external_action,
        "reset_layout": reset_layout_action,
    }
