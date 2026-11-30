"""Selected-item information panel for the Workbench."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.workspace_routing import WorkspaceOpeningPlan, plan_workspace_opening


@dataclass(frozen=True)
class InfoPanelPlan:
    """Qt-independent plan for lower-left selected item information."""

    title: str
    path_text: str = ""
    kind_text: str = ""
    status_text: str = ""
    target_text: str = ""
    opened_text: str = ""
    active_text: str = ""
    message: str = ""
    source_path_text: str = ""


def plan_info_for_selection(
    *,
    label: str,
    node_kind: str | None,
    relative_path: Path | None,
    artifact_path: Path | None = None,
    project_root: str | Path | None = None,
    message: str | None = None,
    status_text: str = "",
    target_text: str = "",
) -> InfoPanelPlan:
    """Build selected-item information without touching Qt."""

    if artifact_path is None:
        return InfoPanelPlan(
            title=label or "Project item",
            path_text="" if relative_path is None else relative_path.as_posix(),
            kind_text=node_kind or "selection",
            status_text=status_text,
            target_text=target_text,
            message=message
            or "Selected. Double-click folders to expand/collapse; double-click files to open.",
        )
    opening = plan_workspace_opening(artifact_path, project_root=project_root)
    source = opening.source_opening
    editor = source.editor_plan
    return InfoPanelPlan(
        title=artifact_path.name,
        path_text=str(artifact_path),
        kind_text=source.artifact_kind.value,
        status_text=editor.source_status.status.value,
        target_text=f"planned: {opening.target.value}",
        opened_text="not opened",
        active_text="selection only",
        message=message
        or (
            "Selected only. Double-click to open in the planned workspace; "
            "single-click never opens or validates artifacts."
        ),
        source_path_text="" if source.authoritative_source_path is None else str(source.authoritative_source_path),
    )


def plan_info_from_opening(opening: WorkspaceOpeningPlan) -> InfoPanelPlan:
    """Build information from a workspace-opening plan."""

    source = opening.source_opening
    editor = source.editor_plan
    return InfoPanelPlan(
        title=opening.path.name,
        path_text=str(opening.path),
        kind_text=source.artifact_kind.value,
        status_text=editor.source_status.status.value,
        target_text=opening.target.value,
        opened_text="opened",
        active_text=opening.target.value,
        message=opening.message,
        source_path_text="" if source.authoritative_source_path is None else str(source.authoritative_source_path),
    )


def create_info_panel_widget(plan: InfoPanelPlan | None = None, *, details_visible: bool = False) -> Any:
    """Create the lower-left selected item/source information panel."""

    active_plan = plan or InfoPanelPlan(
        title="Selection",
        message="Select a project item to inspect it. Double-click files to open.",
    )
    require_qt_runtime()
    from PySide6.QtWidgets import (
        QFormLayout,
        QHBoxLayout,
        QScrollArea,
        QSizePolicy,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    from .workspace_chrome import compact_label, describe_source_status

    scroll = QScrollArea()
    scroll.setObjectName("selection_info_panel")
    scroll.setAccessibleName("Project selection details")
    scroll.setProperty("selected_path", active_plan.path_text)
    scroll.setProperty("selected_kind", active_plan.kind_text)
    scroll.setMinimumHeight(78)
    scroll.setWidgetResizable(True)
    scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    widget = QWidget()
    widget.setObjectName("selection_info_content")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(6, 6, 6, 6)
    layout.setSpacing(4)
    heading = QHBoxLayout()
    title = compact_label(active_plan.title, "selection_info_title")
    title.setToolTip(active_plan.path_text or active_plan.title)
    heading.addWidget(title, 1)
    toggle = QToolButton()
    toggle.setObjectName("selection_info_details_toggle")
    toggle.setText("Details")
    toggle.setAccessibleName("Project selection details")
    toggle.setToolTip("Show path, provenance and opening details for this selection.")
    toggle.setCheckable(True)
    toggle.setChecked(details_visible)
    heading.addWidget(toggle)
    layout.addLayout(heading)
    status = describe_source_status(active_plan.status_text)
    if status:
        layout.addWidget(compact_label(status, "selection_info_status"))
    layout.addWidget(compact_label(active_plan.message, "selection_info_message"))

    details = QWidget()
    details.setObjectName("selection_info_details")
    form = QFormLayout(details)
    form.setContentsMargins(0, 0, 0, 0)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
    _add_row(form, "Path", active_plan.path_text)
    _add_row(form, "Type", active_plan.kind_text)
    _add_row(form, "Status", active_plan.status_text)
    _add_row(form, "Target", active_plan.target_text)
    _add_row(form, "Opened", active_plan.opened_text)
    _add_row(form, "Active", active_plan.active_text)
    _add_row(form, "Source", active_plan.source_path_text)
    layout.addWidget(details)
    details.setVisible(details_visible)
    toggle.toggled.connect(details.setVisible)
    layout.addStretch(1)
    scroll.setWidget(widget)
    return scroll


def _add_row(form: Any, label: str, value: str) -> None:
    if not value:
        return
    from PySide6.QtWidgets import QLineEdit

    field = QLineEdit(value)
    field.setReadOnly(True)
    field.setFrame(False)
    field.setCursorPosition(0)
    field.setToolTip(value)
    field.setAccessibleName(label)
    form.addRow(label + ":", field)
