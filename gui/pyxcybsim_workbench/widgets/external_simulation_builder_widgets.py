"""Optional PySide6 widgets for external OM/FMU simulation-builder workflows."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.external_simulation_builder_service import (
    build_external_simulation_builder_widget_plan,
    generate_external_simulation_builder_script,
)
from ..services.simulation_builder_schema import BuilderKind, EXTERNAL_BUILDER_KINDS
from ..viewmodels.external_simulation_builder import (
    ExternalSimulationBuilderGenerationRequest,
    ExternalSimulationBuilderWidgetPlan,
)


def create_external_simulation_builder_placeholder() -> Any:
    """Create a compact placeholder for external builder entry points."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("external_simulation_builder_placeholder")
    widget.setProperty("external_simulation_builder_widgets_available", True)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("External OM/FMU Builders")
    title.setObjectName("external_simulation_builder_placeholder_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget


def create_external_simulation_builder_widget(
    plan: ExternalSimulationBuilderWidgetPlan | None = None,
    *,
    project_root: str | Path | None = None,
    parent: Any | None = None,
) -> Any:
    """Create a compact external-builder widget from a non-Qt plan."""

    require_qt_runtime()
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    active_plan = plan or build_external_simulation_builder_widget_plan()
    widget = QWidget(parent)
    widget.setObjectName("external_simulation_builder_widget")
    _apply_plan_properties(widget, active_plan)

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    form = QFormLayout()

    kind_combo = QComboBox()
    kind_combo.setObjectName("external_simulation_builder_kind")
    for kind in sorted(EXTERNAL_BUILDER_KINDS, key=lambda item: item.value):
        kind_combo.addItem(kind.value, kind.value)
    kind_combo.setCurrentText(active_plan.builder_kind)
    form.addRow("Kind", kind_combo)

    name_edit = QLineEdit(active_plan.builder_name)
    name_edit.setObjectName("external_simulation_builder_name")
    form.addRow("Name", name_edit)

    overwrite = QCheckBox()
    overwrite.setObjectName("external_simulation_builder_overwrite")
    overwrite.setChecked(active_plan.overwrite)
    form.addRow("Overwrite", overwrite)
    layout.addLayout(form)

    preview = QPlainTextEdit()
    preview.setObjectName("external_simulation_builder_json_preview")
    preview.setPlainText(active_plan.json_text)
    preview.setReadOnly(False)
    layout.addWidget(preview, 1)

    request_preview = QPlainTextEdit()
    request_preview.setObjectName("external_simulation_builder_request_preview")
    request_preview.setReadOnly(True)
    request_preview.setPlainText(_request_preview_text(active_plan))
    layout.addWidget(request_preview, 1)

    status = QLabel(active_plan.status_label)
    status.setObjectName("external_simulation_builder_status")
    layout.addWidget(status)

    plan_button = QPushButton("Plan")
    plan_button.setObjectName("external_simulation_builder_plan")
    write_button = QPushButton("Generate")
    write_button.setObjectName("external_simulation_builder_generate")
    write_button.setEnabled(active_plan.generation_available)
    layout.addWidget(plan_button)
    layout.addWidget(write_button)

    current: dict[str, ExternalSimulationBuilderWidgetPlan] = {"plan": active_plan}

    def rebuild_plan() -> None:
        next_plan = build_external_simulation_builder_widget_plan(
            kind=kind_combo.currentData() or kind_combo.currentText() or BuilderKind.EXTERNAL_OM,
            name=name_edit.text().strip() or active_plan.builder_name,
            source_path=current["plan"].source_path,
            project_root=project_root,
            json_text=preview.toPlainText(),
            overwrite=overwrite.isChecked(),
        )
        current["plan"] = next_plan
        status.setText(next_plan.status_label)
        request_preview.setPlainText(_request_preview_text(next_plan))
        write_button.setEnabled(next_plan.generation_available)
        _apply_plan_properties(widget, next_plan)

    def write_generated_script() -> None:
        active = current["plan"]
        if active.source_path is None:
            status.setText("source-required")
            return
        result = generate_external_simulation_builder_script(
            ExternalSimulationBuilderGenerationRequest(
                path=active.source_path,
                project_root=None if project_root is None else Path(project_root),
                overwrite=overwrite.isChecked(),
            )
        )
        status.setText(result.status.value)
        widget.setProperty("last_generation_status", result.status.value)
        if result.plan is not None and result.plan.generated_path is not None:
            widget.setProperty("generated_path", str(result.plan.generated_path))

    kind_combo.currentTextChanged.connect(rebuild_plan)
    name_edit.textChanged.connect(rebuild_plan)
    overwrite.toggled.connect(rebuild_plan)
    plan_button.clicked.connect(rebuild_plan)
    write_button.clicked.connect(write_generated_script)
    return widget


def _apply_plan_properties(widget: Any, plan: ExternalSimulationBuilderWidgetPlan) -> None:
    widget.setProperty("builder_kind", plan.builder_kind)
    widget.setProperty("builder_name", plan.builder_name)
    widget.setProperty("source_path", "" if plan.source_path is None else str(plan.source_path))
    widget.setProperty(
        "generated_path",
        "" if plan.generated_path is None else str(plan.generated_path),
    )
    widget.setProperty("generation_available", plan.generation_available)
    widget.setProperty("status_label", plan.status_label)
    widget.setProperty("diagnostic_count", len(plan.diagnostics))
    widget.setProperty(
        "evidence_status",
        "" if plan.request_preview is None else plan.request_preview.evidence_status.value,
    )


def _request_preview_text(plan: ExternalSimulationBuilderWidgetPlan) -> str:
    preview = plan.request_preview
    if preview is None:
        return ""
    target = preview.model_class or ("" if preview.fmu_path is None else str(preview.fmu_path))
    return "\n".join(
        (
            f"kind: {preview.builder_kind}",
            f"target: {target}",
            f"time: {preview.start_time} -> {preview.stop_time}",
            f"outputs: {', '.join(preview.output_names)}",
            f"evidence: {preview.evidence_status.value}",
            f"preflight: {' '.join(preview.preflight_command)}",
        )
    )
