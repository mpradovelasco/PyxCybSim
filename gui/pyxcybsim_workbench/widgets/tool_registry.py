"""Optional PySide6 widgets for Workbench built-in tool registry previews."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime
from ..services.plugin_registry import (
    build_builtin_tool_registry,
    summarize_tool_plan,
    summarize_tool_registry,
)
from ..viewmodels.plugin_registry import WorkbenchToolPlan, WorkbenchToolRegistry


def create_tool_registry_placeholder() -> Any:
    """Create a compact placeholder for the built-in tool registry."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("tool_registry_placeholder")
    widget.setProperty("tool_registry_available", True)
    widget.setProperty("registry_execution", "descriptive_only")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("Tools")
    title.setObjectName("tool_registry_placeholder_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget


def create_tool_registry_widget(
    plan_or_registry: WorkbenchToolPlan | WorkbenchToolRegistry | None = None,
    *,
    parent: Any | None = None,
) -> Any:
    """Create a compact registry or artifact-plan preview widget."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

    if plan_or_registry is None:
        plan_or_registry = build_builtin_tool_registry()

    widget = QWidget(parent)
    widget.setObjectName("tool_registry")
    widget.setProperty("tool_registry_available", True)
    widget.setProperty("registry_execution", "descriptive_only")
    if isinstance(plan_or_registry, WorkbenchToolPlan):
        widget.setProperty("artifact_kind", plan_or_registry.artifact_kind)
        widget.setProperty("source_status", plan_or_registry.source_status)
        widget.setProperty("compatible_tool_count", plan_or_registry.compatible_tool_count)
        title_text = f"Tools [{plan_or_registry.artifact_kind}]"
    else:
        widget.setProperty("tool_count", plan_or_registry.tool_count)
        widget.setProperty("diagnostic_count", len(plan_or_registry.diagnostics))
        title_text = "Tools"

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel(title_text)
    title.setObjectName("tool_registry_title")
    layout.addWidget(title)

    preview = QPlainTextEdit()
    preview.setObjectName("tool_registry_preview")
    preview.setReadOnly(True)
    preview.setPlainText(_preview_text(plan_or_registry))
    layout.addWidget(preview, 1)
    return widget


def _preview_text(plan_or_registry: WorkbenchToolPlan | WorkbenchToolRegistry) -> str:
    if isinstance(plan_or_registry, WorkbenchToolPlan):
        pairs = summarize_tool_plan(plan_or_registry)
    else:
        pairs = summarize_tool_registry(plan_or_registry)
    return "\n".join(f"{key}: {value}" for key, value in pairs)
