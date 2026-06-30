"""Experiment workspace widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from .source_editor import SourceOpeningPlan, create_source_editor_widget


@dataclass(frozen=True)
class ExperimentWorkspacePlan:
    """Qt-independent visible state for the Experiment workspace."""

    source_opening: SourceOpeningPlan | None = None
    message: str = "No experiment source active"

    @property
    def active_path(self) -> Path | None:
        """Return the active artifact path, if any."""

        return None if self.source_opening is None else self.source_opening.path


EXPERIMENT_ACTIONS = (
    ("Validate", "Validate Experiment Spec", "Validation is planned for an explicit action."),
    ("Bind/Lower", "Bind/Lower Experiment", "Model binding/lowering is not run on open."),
    ("Execute", "Execute Experiment", "Execution requires an explicit runtime action."),
    ("Generate Runner", "Generate Runner", "Runner generation is planned but not executed here."),
    ("Generate Notebook", "Generate Notebook", "Notebook generation is planned but not executed here."),
    ("Open Externally", "Open Externally", "Use File > Open Externally for the active artifact."),
)


def create_experiment_workspace(plan: ExperimentWorkspacePlan | None = None) -> Any:
    """Create the top central workspace for experiment work."""

    active_plan = plan or ExperimentWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("experiment_workspace")
    widget.setProperty("simulation_builder_widgets_available", True)
    widget.setProperty("active_artifact_path", "" if active_plan.active_path is None else str(active_plan.active_path))
    widget.setProperty("active_workspace_role", "experiment")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)
    title = QLabel("Experiment Workspace")
    title.setObjectName("experiment_workspace_title")
    title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(title)

    status = QLabel(_status_text(active_plan))
    status.setObjectName("experiment_workspace_status")
    status.setWordWrap(True)
    status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(status)

    actions = QHBoxLayout()
    actions.setSpacing(6)
    for key, label, tooltip in EXPERIMENT_ACTIONS:
        button = QPushButton(label)
        button.setObjectName(f"experiment_action_{_object_key(key)}")
        button.setEnabled(False)
        button.setToolTip(tooltip)
        actions.addWidget(button)
    actions.addStretch(1)
    layout.addLayout(actions)

    diagnostics = QLabel(_diagnostics_text(active_plan))
    diagnostics.setObjectName("experiment_workspace_diagnostics")
    diagnostics.setWordWrap(True)
    layout.addWidget(diagnostics)

    tabs = QTabWidget()
    tabs.setObjectName("experiment_document_tabs")
    tabs.setTabsClosable(False)
    tabs.setDocumentMode(True)
    layout.addWidget(tabs, 1)

    if active_plan.source_opening is not None:
        add_experiment_document(widget, active_plan.source_opening)
        return widget

    from .external_simulation_builder_widgets import create_external_simulation_builder_placeholder
    from .simulation_builder_widgets import create_internal_simulation_builder_placeholder

    tabs.addTab(create_external_simulation_builder_placeholder(), "External Builder")
    tabs.addTab(create_internal_simulation_builder_placeholder(), "Internal Builder")
    return widget


def add_experiment_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate an experiment-related document tab."""

    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    if tabs is None:
        return None
    source_path = str(opening.path)
    for index in range(tabs.count()):
        if tabs.widget(index).property("source_path") == source_path:
            tabs.setCurrentIndex(index)
            return tabs.widget(index)
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", source_path)
    tabs.addTab(editor, opening.path.name)
    tabs.setCurrentWidget(editor)
    workspace.setProperty("active_artifact_path", source_path)
    return editor


def _status_text(plan: ExperimentWorkspacePlan) -> str:
    if plan.source_opening is None:
        return plan.message
    opening = plan.source_opening
    mode = "editable" if opening.editor_plan.editable else "read-only"
    return (
        f"Active: {opening.path.name} | "
        f"status: {opening.editor_plan.source_status.status.value} | "
        f"mode: {mode}"
    )


def _diagnostics_text(plan: ExperimentWorkspacePlan) -> str:
    if plan.source_opening is None:
        return "Diagnostics: no active experiment source."
    return "Diagnostics: not run. Opening a file never validates, lowers, executes, or generates artifacts."


def _object_key(value: str) -> str:
    return value.lower().replace("/", "_").replace(" ", "_")
