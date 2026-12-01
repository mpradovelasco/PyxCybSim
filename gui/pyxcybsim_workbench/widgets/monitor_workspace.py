"""Monitor workspace placeholder widget."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.monitor_capture_service import (
    NotebookOutputCapture,
    capture_summary_text,
    write_notebook_output_captures,
)
from ..services.plot_service import build_monitor_plot_plan
from ..services.result_artifact_service import (
    ResultArtifactTableData,
    _safe_name,
    extract_experiment_result_tables,
    write_experiment_result_artifacts,
)
from ..viewmodels.execution import ExperimentExecutionResult, ExperimentExecutionStatus
from ..viewmodels.plots import PlotRecipe
from ..viewmodels.results import ExperimentResultSummary, ResultArtifactSummary
from .source_editor import (
    SourceOpeningPlan,
    confirm_close_source_widget,
    create_source_editor_widget,
)
from .workspace_documents import (
    create_document_host,
    document_host_for_tabs,
    document_host_for_workspace,
)


@dataclass(frozen=True)
class MonitorWorkspacePlan:
    """Qt-independent Monitor state derived from execution/result viewmodels."""

    status_text: str = "No experiment run selected"
    experiment_name: str | None = None
    artifact_count: int = 0
    dataset_count: int = 0
    metric_count: int = 0
    summary_count: int = 0
    plot_recipe_count: int = 0
    plot_recipes: tuple[PlotRecipe, ...] = ()
    dataset_artifacts: tuple[ResultArtifactSummary, ...] = ()
    metric_artifacts: tuple[ResultArtifactSummary, ...] = ()
    summary_artifacts: tuple[ResultArtifactSummary, ...] = ()


@dataclass(frozen=True)
class MonitorExportSelection:
    """User-selected Monitor export target and formats."""

    output_dir: Path
    dataset_format: str = "csv"
    metric_format: str = "csv"
    summary_format: str = "csv"
    plot_image_format: str = "png"


def plan_monitor_workspace(
    result: ExperimentExecutionResult | ExperimentResultSummary | None = None,
) -> MonitorWorkspacePlan:
    """Build a minimal Monitor plan without touching Qt or recomputing results."""

    if result is None:
        return MonitorWorkspacePlan()
    if isinstance(result, ExperimentExecutionResult):
        if result.summary is None:
            return MonitorWorkspacePlan(
                status_text=result.message or f"Execution {result.status.value}",
                experiment_name=result.experiment_name,
            )
        status_text = (
            "Execution completed"
            if result.status is ExperimentExecutionStatus.SUCCEEDED
            else result.message
        )
        return _plan_from_result_summary(result.summary, status_text=status_text)
    return _plan_from_result_summary(result, status_text="Execution result loaded")


def create_monitor_workspace(plan: MonitorWorkspacePlan | None = None, *, on_result_selected=None) -> Any:
    """Create the right-side monitor placeholder."""

    active_plan = plan or MonitorWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QComboBox,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QPlainTextEdit,
        QPushButton,
        QStyle,
        QVBoxLayout,
        QWidget,
    )

    from .workspace_chrome import add_action_menu, compact_label, workspace_view_buttons

    widget = QWidget()
    widget.setObjectName("monitor_workspace")
    widget.setProperty("plot_recipe_count", active_plan.plot_recipe_count)
    widget.setProperty("monitor_export_dialog_enabled", True)
    widget._on_result_selected = on_result_selected
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    header = QHBoxLayout()
    title = QLabel("Monitor")
    title.setObjectName("monitor_workspace_title")
    header.addWidget(title, 1)
    view_buttons = workspace_view_buttons(widget, "monitor", "Monitor")
    _maximize, _restore, tabs_mode, mdi_mode = view_buttons
    save_artifacts = QPushButton("Export", widget)
    save_artifacts.setObjectName("monitor_save_artifacts")
    save_artifacts.setEnabled(False)
    save_artifacts.setAccessibleName("Export Monitor results")
    save_artifacts.setToolTip("No result artifacts have been loaded or captured for export.")
    save_artifacts.setIcon(save_artifacts.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton))
    save_artifacts.clicked.connect(lambda _checked=False, target=widget: _save_latest_artifacts(target))
    open_export = QPushButton("Reveal Export", widget)
    open_export.setObjectName("monitor_open_export_folder")
    open_export.setEnabled(False)
    open_export.setToolTip("Export results before revealing the export folder.")
    open_export.clicked.connect(lambda _checked=False, target=widget: _open_latest_export_folder(target))
    status = compact_label(active_plan.status_text, "monitor_workspace_status")
    result_actions = QHBoxLayout()
    result_actions.addWidget(save_artifacts, 0)
    result_actions.addWidget(status, 1)
    notebook_controls = QWidget()
    notebook_controls.setObjectName("monitor_notebook_capture_controls")
    notebook_controls.setVisible(False)
    notebook_layout = QFormLayout(notebook_controls)
    notebook_layout.setContentsMargins(0, 0, 0, 0)
    notebook_layout.setSpacing(6)
    notebook_selector = QComboBox()
    notebook_selector.setObjectName("monitor_notebook_selector")
    notebook_selector.setToolTip("Select the captured notebook shown in Monitor.")
    notebook_selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    notebook_layout.addRow("&Notebook", notebook_selector)
    cell_selector = QComboBox()
    cell_selector.setObjectName("monitor_notebook_cell_selector")
    cell_selector.setToolTip("Select captured outputs for all cells or one captured cell.")
    cell_selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    notebook_layout.addRow("&Cell", cell_selector)
    clear_selected = QPushButton("Clear Notebook Captures", widget)
    clear_selected.setObjectName("monitor_clear_selected_notebook_captures")
    clear_selected.setEnabled(False)
    clear_selected.setToolTip("Remove captured outputs for the selected notebook from Monitor.")
    clear_selected.clicked.connect(lambda _checked=False, target=widget: _clear_selected_notebook_captures(target))
    notebook_selector.currentIndexChanged.connect(
        lambda _index, target=widget: _refresh_monitor_notebook_output_tabs(target)
    )
    cell_selector.currentIndexChanged.connect(
        lambda _index, target=widget: _refresh_monitor_notebook_output_tabs(target)
    )
    more = add_action_menu(header, widget, "monitor_workspace_more", ((open_export, clear_selected), view_buttons))
    layout.addLayout(header)
    layout.addLayout(result_actions)
    layout.addWidget(notebook_controls)
    host = create_document_host(
        workspace=widget,
        role="monitor",
        tab_object_name="monitor_document_tabs",
        mdi_object_name="monitor_document_mdi",
        close_callback=lambda document, target=widget: _confirm_monitor_document_close(target, document),
    )
    host.tabs.setElideMode(Qt.TextElideMode.ElideNone)
    host.tabs.tabBar().setExpanding(False)
    tabs_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("tabs"))
    mdi_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("subwindows"))
    go_to = more.menu().addMenu("Go to Result View")
    go_to.setObjectName("monitor_result_views_menu")

    def refresh_result_views():
        go_to.clear()
        active = host.active_document()
        for record in host.documents():
            action = go_to.addAction(record.title)
            action.setCheckable(True)
            action.setChecked(active is record.widget)
            action.triggered.connect(lambda _checked=False, doc_id=record.document_id: host.activate_document(doc_id))

    more.menu().aboutToShow.connect(refresh_result_views)
    overview = QPlainTextEdit()
    overview.setPlainText("Open monitor/result artifacts to inspect them here.")
    overview.setReadOnly(True)
    overview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    overview.setObjectName("monitor_workspace_overview")
    overview.setProperty("placeholder_tab", True)
    host.add_document(overview, "Overview", document_id="monitor:placeholder:overview", activate=False)
    layout.addWidget(host.container, 1)
    return widget


def create_monitor_artifact_workspace(opening: SourceOpeningPlan) -> Any:
    """Create a Monitor inspection view for output/result artifacts."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("monitor_workspace")
    widget.setProperty("active_artifact_path", str(opening.path))
    widget.setProperty("active_workspace_role", "monitor")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)
    title = QLabel("Monitor")
    title.setObjectName("monitor_workspace_title")
    layout.addWidget(title)
    status = QLabel(
        "Inspect-only artifact: "
        f"{opening.path.name} | status: {opening.editor_plan.source_status.status.value}"
    )
    status.setObjectName("monitor_workspace_status")
    status.setWordWrap(True)
    layout.addWidget(status)
    host = create_document_host(
        workspace=widget,
        role="monitor",
        tab_object_name="monitor_document_tabs",
        mdi_object_name="monitor_document_mdi",
        close_callback=lambda document, target=widget: _confirm_monitor_document_close(target, document),
    )
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", str(opening.path))
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "monitor")
    host.add_document(editor, opening.path.name, document_id=str(opening.path))
    layout.addWidget(host.container, 1)
    return widget


def add_monitor_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate a Monitor artifact tab."""

    host = document_host_for_workspace(workspace)
    if host is None:
        return None
    source_path = str(opening.path)
    existing = host.document_for_source_path(source_path)
    if existing is not None:
        host.activate_document(str(existing.property("document_host_id") or source_path))
        return existing
    _remove_placeholder_documents(host)
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", source_path)
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "monitor")
    host.add_document(editor, opening.path.name, document_id=source_path)
    workspace.setProperty("active_artifact_path", source_path)
    return editor


def _remove_placeholder_documents(host: Any) -> None:
    for record in tuple(host.documents()):
        if record.widget.property("placeholder_tab"):
            host.remove_document(record.document_id, delete_widget=True, confirm=False)


def _close_document_tab(workspace: Any, index: int) -> None:
    from PySide6.QtWidgets import QPlainTextEdit, QTabWidget

    host = document_host_for_workspace(workspace)
    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if host is None or tabs is None:
        return
    widget = tabs.widget(index)
    if widget is not None and widget.property("placeholder_tab"):
        return
    if not host.close_document_at_tab(index):
        workspace.setProperty("last_close_blocked_unsaved", True)
        return
    if not host.documents():
        overview = QPlainTextEdit()
        overview.setPlainText("Open monitor/result artifacts to inspect them here.")
        overview.setReadOnly(True)
        overview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        overview.setObjectName("monitor_workspace_overview")
        overview.setProperty("placeholder_tab", True)
        host.add_document(overview, "Overview", document_id="monitor:placeholder:overview", activate=False)


def _confirm_monitor_document_close(workspace: Any, widget: Any) -> bool:
    if widget is not None and widget.property("placeholder_tab"):
        return False
    if widget is not None and widget.property("source_path"):
        return confirm_close_source_widget(widget, parent=workspace)
    return True


def populate_monitor_with_execution_result(workspace: Any, result: ExperimentExecutionResult) -> None:
    """Publish a successful materialized result, preserving Monitor on failure."""

    if not result.ok or result.raw_result is None or result.summary is None:
        return

    from PySide6.QtWidgets import QTabWidget, QWidget

    plan = plan_monitor_workspace(result)
    table_data = extract_experiment_result_tables(result.raw_result, max_rows=500)
    workspace._last_execution_result = result
    workspace._last_result_table_data = table_data
    workspace._last_monitor_plan = plan
    workspace.setProperty("latest_result_storage_policy", "in_memory_until_explicit_export")
    controls = workspace.findChild(QWidget, "monitor_notebook_capture_controls")
    if controls is not None:
        controls.setVisible(False)
    workspace.setProperty("last_execution_status", result.status.value)
    workspace.setProperty("last_execution_artifact_count", plan.artifact_count)
    workspace.setProperty("last_execution_table_view_count", len(table_data))
    status = f"{plan.status_text} · {plan.experiment_name}" if plan.experiment_name else plan.status_text
    _set_monitor_status(workspace, status)
    _set_export_available(
        workspace, plan.artifact_count > 0, "Export the latest in-memory experiment result to disk.",
    )
    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if tabs is None:
        return
    _clear_monitor_documents(tabs)
    export_root = str(workspace.property("monitor_export_root") or "")
    overview = "\n".join(
        (
            plan.status_text,
            f"Experiment: {plan.experiment_name or result.experiment_name or 'unknown'}",
            f"Source: {result.source_path or result.requested_path}",
            "Storage: in memory until explicit Export.",
            f"Export folder: {export_root or 'not configured'}",
            f"Artifacts: {plan.artifact_count}",
            f"Datasets: {plan.dataset_count}",
            f"Metrics: {plan.metric_count}",
            f"Summaries: {plan.summary_count}",
            f"Plot recipes: {plan.plot_recipe_count}",
        )
    )
    _add_text_tab(tabs, "Overview", overview)
    on_result_selected = getattr(workspace, "_on_result_selected", None)
    select_result = None
    if on_result_selected is not None:
        def select_result(table):
            on_result_selected(result, table)

    _add_artifact_table_tabs(
        tabs,
        "Datasets",
        _tables_for_category(table_data, "dataset"),
        fallback_text=_artifact_index_text(plan, category="dataset"),
        select_result=select_result,
    )
    _add_artifact_table_tabs(
        tabs,
        "Metrics",
        _tables_for_category(table_data, "metric"),
        fallback_text=_artifact_index_text(plan, category="metric"),
        select_result=select_result,
    )
    _add_artifact_table_tabs(
        tabs,
        "Summaries",
        _tables_for_category(table_data, "summary"),
        fallback_text=_artifact_index_text(plan, category="summary"),
        select_result=select_result,
    )
    _add_plot_tabs(tabs, plan, table_data)
    _add_text_tab(tabs, "Provenance", _provenance_text(result))


def populate_monitor_with_notebook_outputs(
    workspace: Any,
    captures: tuple[NotebookOutputCapture, ...],
) -> None:
    """Expose captured notebook outputs in Monitor tabs without recomputing them."""

    existing_captures = tuple(getattr(workspace, "_last_notebook_output_captures", ()) or ())
    all_captures = _merge_notebook_output_captures(existing_captures, captures)
    workspace._last_notebook_output_captures = all_captures
    workspace._last_execution_result = None
    workspace._last_result_table_data = ()
    workspace.setProperty("latest_result_storage_policy", "notebook_outputs_until_explicit_export")
    workspace.setProperty(
        "monitor_notebook_export_scope",
        "selected_notebook_all_captured_cells",
    )
    workspace.setProperty("last_notebook_output_capture_count", len(captures))
    workspace.setProperty("last_notebook_output_session_capture_count", len(all_captures))
    workspace.setProperty("last_execution_artifact_count", len(all_captures))
    workspace.setProperty("last_execution_status", "notebook_outputs_captured")
    status = (
        f"Captured {len(captures)} notebook output(s); "
        f"{len(all_captures)} session output(s) available for Monitor inspection."
    )
    _set_monitor_status(workspace, status)
    _set_export_available(workspace, bool(all_captures), "Export all captured cells from the selected notebook.")
    selected_path = "" if not captures else str(captures[0].notebook_path)
    _set_notebook_capture_selectors(workspace, all_captures, selected_path=selected_path)
    _refresh_monitor_notebook_output_tabs(workspace)


def _merge_notebook_output_captures(
    existing: tuple[NotebookOutputCapture, ...],
    incoming: tuple[NotebookOutputCapture, ...],
) -> tuple[NotebookOutputCapture, ...]:
    incoming_cell_keys = {
        (str(capture.notebook_path), capture.cell_index) for capture in incoming
    }
    retained = tuple(
        capture
        for capture in existing
        if (str(capture.notebook_path), capture.cell_index) not in incoming_cell_keys
    )
    return (*retained, *incoming)


def _set_notebook_capture_selectors(
    workspace: Any,
    captures: tuple[NotebookOutputCapture, ...],
    *,
    selected_path: str = "",
) -> None:
    from PySide6.QtWidgets import QComboBox, QPushButton, QWidget

    controls = workspace.findChild(QWidget, "monitor_notebook_capture_controls")
    notebook_selector = workspace.findChild(QComboBox, "monitor_notebook_selector")
    cell_selector = workspace.findChild(QComboBox, "monitor_notebook_cell_selector")
    clear_button = workspace.findChild(QPushButton, "monitor_clear_selected_notebook_captures")
    if controls is None or notebook_selector is None or cell_selector is None:
        return
    controls.setVisible(bool(captures))
    if clear_button is not None:
        clear_button.setEnabled(bool(captures))
    notebook_paths = tuple(dict.fromkeys(str(capture.notebook_path) for capture in captures))
    notebook_selector.blockSignals(True)
    notebook_selector.clear()
    for path in notebook_paths:
        notebook_selector.addItem(Path(path).name, path)
    if selected_path:
        for index in range(notebook_selector.count()):
            if str(notebook_selector.itemData(index)) == selected_path:
                notebook_selector.setCurrentIndex(index)
                break
    notebook_selector.blockSignals(False)
    _populate_notebook_cell_selector(workspace)
    if clear_button is not None:
        clear_button.setEnabled(notebook_selector.count() > 0)


def _populate_notebook_cell_selector(workspace: Any) -> None:
    from PySide6.QtWidgets import QComboBox

    cell_selector = workspace.findChild(QComboBox, "monitor_notebook_cell_selector")
    if cell_selector is None:
        return
    captures = _captures_for_selected_notebook(workspace)
    cell_indexes = tuple(dict.fromkeys(capture.cell_index for capture in captures))
    cell_selector.blockSignals(True)
    current = cell_selector.currentData()
    cell_selector.clear()
    cell_selector.addItem("All cells", -1)
    for index in cell_indexes:
        cell_selector.addItem(f"Cell {index + 1}", index)
    if current is not None:
        for row in range(cell_selector.count()):
            if cell_selector.itemData(row) == current:
                cell_selector.setCurrentIndex(row)
                break
    cell_selector.blockSignals(False)


def _refresh_monitor_notebook_output_tabs(workspace: Any) -> None:
    from PySide6.QtWidgets import QTabWidget

    _populate_notebook_cell_selector(workspace)
    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if tabs is None:
        return
    _clear_monitor_documents(tabs)
    selected = _selected_notebook_output_captures(workspace)
    _add_text_tab(tabs, "Overview", _selected_capture_summary_text(workspace, selected))
    _add_notebook_output_tab(tabs, selected)
    _add_notebook_plot_tab(tabs, selected)
    _add_text_tab(tabs, "Provenance", _notebook_capture_provenance(selected))


def _captures_for_selected_notebook(workspace: Any) -> tuple[NotebookOutputCapture, ...]:
    from PySide6.QtWidgets import QComboBox

    captures = tuple(getattr(workspace, "_last_notebook_output_captures", ()) or ())
    notebook_selector = workspace.findChild(QComboBox, "monitor_notebook_selector")
    selected_path = "" if notebook_selector is None else str(notebook_selector.currentData() or "")
    if not selected_path:
        return captures
    return tuple(capture for capture in captures if str(capture.notebook_path) == selected_path)


def _selected_notebook_output_captures(workspace: Any) -> tuple[NotebookOutputCapture, ...]:
    from PySide6.QtWidgets import QComboBox

    captures = _captures_for_selected_notebook(workspace)
    cell_selector = workspace.findChild(QComboBox, "monitor_notebook_cell_selector")
    selected_cell = None if cell_selector is None else cell_selector.currentData()
    if selected_cell in (None, -1):
        return captures
    return tuple(capture for capture in captures if capture.cell_index == int(selected_cell))


def _clear_selected_notebook_captures(workspace: Any) -> None:
    from PySide6.QtWidgets import QComboBox

    captures = tuple(getattr(workspace, "_last_notebook_output_captures", ()) or ())
    notebook_selector = workspace.findChild(QComboBox, "monitor_notebook_selector")
    selected_path = "" if notebook_selector is None else str(notebook_selector.currentData() or "")
    if not selected_path:
        return
    retained = tuple(capture for capture in captures if str(capture.notebook_path) != selected_path)
    workspace._last_notebook_output_captures = retained
    workspace.setProperty("last_notebook_output_session_capture_count", len(retained))
    workspace.setProperty("last_execution_artifact_count", len(retained))
    workspace.setProperty("last_monitor_cleared_notebook_path", selected_path)
    status = (f"Cleared Monitor captures for {Path(selected_path).name}."
              if retained else "No notebook output captures available.")
    _set_monitor_status(workspace, status)
    _set_export_available(workspace, bool(retained), "Export all captured cells from the selected notebook.")
    _set_notebook_capture_selectors(workspace, retained)
    _refresh_monitor_notebook_output_tabs(workspace)


def _selected_capture_summary_text(
    workspace: Any,
    captures: tuple[NotebookOutputCapture, ...],
) -> str:
    base = capture_summary_text(captures)
    return "\n".join(
        (
            "Storage: session-local captures; export explicitly to persist.",
            "Monitor selection: selected notebook; selected cell or all cells.",
            f"Export scope: {workspace.property('monitor_notebook_export_scope') or 'selected notebook'}",
            "",
            base,
        )
    )


def _save_latest_artifacts(workspace: Any) -> None:
    from datetime import datetime

    from PySide6.QtWidgets import QLabel, QPushButton

    result = getattr(workspace, "_last_execution_result", None)
    raw_result = None if result is None else result.raw_result
    captures = tuple(getattr(workspace, "_last_notebook_output_captures", ()) or ()) if result is None else ()
    export_root = workspace.property("monitor_export_root") or ""
    if raw_result is None and not captures:
        _set_monitor_status(workspace, "No in-memory result artifacts are available to export.")
        return
    if not export_root:
        _set_monitor_status(workspace, "No export root is configured.")
        return
    source_name = (
        "notebook_outputs"
        if captures
        else _safe_name(result.experiment_name or "experiment")[:128]
    )
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_dir = Path(str(export_root)) / f"{source_name}_{stamp}"
    target = _choose_export_target(workspace, default_dir=default_dir)
    if target is None:
        _set_monitor_status(workspace, "Artifact export cancelled.")
        return
    export_dir = target.output_dir
    if captures:
        selected_captures = _selected_notebook_output_captures(workspace)
        if not selected_captures:
            _set_monitor_status(workspace, "No captured outputs match the current Monitor selection.")
            return
        export = write_notebook_output_captures(selected_captures, output_dir=export_dir)
        workspace.setProperty("last_result_export_ok", export.ok)
        workspace.setProperty("last_result_export_dir", str(export.output_dir))
        workspace.setProperty("last_result_export_count", len(export.written_paths))
        workspace.setProperty("last_result_export_capture_count", len(selected_captures))
        workspace.setProperty("last_result_export_dataset_format", "notebook-output")
        workspace.setProperty("last_result_export_metric_format", "notebook-output")
        workspace.setProperty("last_result_export_summary_format", "notebook-output")
        workspace.setProperty("last_result_export_plot_format", "captured")
        _set_monitor_status(workspace, export.message)
        open_export = workspace.findChild(QPushButton, "monitor_open_export_folder")
        if open_export is not None:
            open_export.setEnabled(export.ok)
            if export.ok:
                open_export.setToolTip("Open the exported folder in the system file explorer.")
        tabs = workspace.findChild(_qt_tab_class(), "monitor_document_tabs")
        if tabs is not None:
            _add_or_replace_text_tab(
                tabs,
                "Export",
                "\n".join(
                    (
                        export.message,
                        "",
                        *(str(path) for path in export.written_paths),
                        *(f"WARNING: {warning}" for warning in export.warnings),
                    )
                ),
            )
        return
    export = write_experiment_result_artifacts(
        raw_result,
        output_dir=export_dir,
        dataset_format=target.dataset_format,
        metric_format=target.metric_format,
        summary_format=target.summary_format,
    )
    plot_paths = _write_plot_images(
        export_dir,
        getattr(workspace, "_last_monitor_plan", None),
        getattr(workspace, "_last_result_table_data", ()),
        image_format=target.plot_image_format,
    )
    workspace.setProperty("last_result_export_ok", export.ok)
    workspace.setProperty("last_result_export_dir", str(export.output_dir))
    workspace.setProperty("last_result_export_count", len(export.written_paths) + len(plot_paths))
    workspace.setProperty("last_result_export_dataset_format", target.dataset_format)
    workspace.setProperty("last_result_export_metric_format", target.metric_format)
    workspace.setProperty("last_result_export_summary_format", target.summary_format)
    workspace.setProperty("last_result_export_plot_format", target.plot_image_format)
    _set_monitor_status(workspace, export.message)
    open_export = workspace.findChild(QPushButton, "monitor_open_export_folder")
    if open_export is not None:
        open_export.setEnabled(export.ok)
        if export.ok:
            open_export.setToolTip("Open the exported folder in the system file explorer.")
    tabs = workspace.findChild(_qt_tab_class(), "monitor_document_tabs")
    if tabs is not None:
        _add_or_replace_text_tab(
            tabs,
            "Export",
            "\n".join(
                (
                    export.message,
                    f"Dataset format: {target.dataset_format}",
                    f"Metric format: {target.metric_format}",
                    f"Summary format: {target.summary_format}",
                    f"Plot image format: {target.plot_image_format}",
                    "",
                    *(str(path) for path in (*export.written_paths, *plot_paths)),
                    *(f"WARNING: {warning}" for warning in export.warnings),
                )
            ),
        )
    status = workspace.findChild(QLabel, "monitor_workspace_status")
    if status is not None:
        status.setText(export.message)


def _open_latest_export_folder(workspace: Any) -> None:
    from ..services.file_operation_service import (
        build_reveal_in_file_manager_request,
        launch_file_manager_request,
    )

    path_text = workspace.property("last_result_export_dir") or ""
    if not path_text:
        _set_monitor_status(workspace, "No exported artifact folder is available yet.")
        return
    request = build_reveal_in_file_manager_request(Path(str(path_text)))
    result = launch_file_manager_request(request)
    workspace.setProperty("last_export_reveal_ok", result.ok)
    workspace.setProperty("last_export_reveal_argv", " ".join(result.argv))
    _set_monitor_status(workspace, result.message)


def _choose_export_target(workspace: Any, *, default_dir: Path) -> MonitorExportSelection | None:
    dialog_enabled = bool(workspace.property("monitor_export_dialog_enabled"))
    if not dialog_enabled:
        return MonitorExportSelection(
            default_dir,
            dataset_format=str(workspace.property("monitor_export_dataset_format") or "csv"),
            metric_format=str(workspace.property("monitor_export_metric_format") or "csv"),
            summary_format=str(workspace.property("monitor_export_summary_format") or "csv"),
            plot_image_format=str(workspace.property("monitor_export_plot_format") or "png"),
        )
    from PySide6.QtWidgets import (
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFileDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QPushButton,
        QVBoxLayout,
    )

    from .dialog_chrome import dialog_description, dialog_form_row, exec_dialog, fit_dialog, prefer_cancel

    dialog = QDialog(workspace)
    dialog.setObjectName("monitor_export_dialog")
    dialog.setWindowTitle("Export Monitor results")
    layout = QVBoxLayout(dialog)
    layout.addWidget(dialog_description(
        "Choose a destination and formats for the materialized results. Export writes the selected files to disk."
    ))
    form = QFormLayout()
    folder = QLineEdit(str(default_dir.parent))
    folder.setObjectName("monitor_export_folder")
    folder.setAccessibleName("Export folder")
    folder.setToolTip("Parent folder for the export.")
    name = QLineEdit(default_dir.name)
    name.setObjectName("monitor_export_name")
    browse = QPushButton("Browse…")
    browse.setObjectName("monitor_export_browse")
    browse.setToolTip("Choose the parent folder. The picker does not export anything.")
    browse.setAutoDefault(False)
    folder_row = QHBoxLayout()
    folder_row.addWidget(folder, 1)
    folder_row.addWidget(browse, 0)
    folder_label = QLabel("&Folder")
    folder_label.setBuddy(folder)
    form.addRow(folder_label, folder_row)
    dialog_form_row(form, "Export &name", name)
    dataset_format = _format_combo("monitor_export_dataset_format", default="csv")
    metric_format = _format_combo("monitor_export_metric_format", default="csv")
    summary_format = _format_combo("monitor_export_summary_format", default="csv")
    plot_format = QComboBox()
    plot_format.setObjectName("monitor_export_plot_format")
    plot_format.addItems(("png", "svg"))
    dialog_form_row(form, "&Datasets", dataset_format)
    dialog_form_row(form, "&Metrics", metric_format)
    dialog_form_row(form, "&Summaries", summary_format)
    dialog_form_row(form, "&Plots", plot_format)
    layout.addLayout(form)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    export_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
    export_button.setText("Export")
    export_button.setObjectName("monitor_export_confirm")
    prefer_cancel(export_button, buttons.button(QDialogButtonBox.StandardButton.Cancel))
    layout.addWidget(buttons)

    def browse_folder() -> None:
        selected = QFileDialog.getExistingDirectory(dialog, "Choose export folder", folder.text())
        if selected:
            folder.setText(selected)

    browse.clicked.connect(browse_folder)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    folder.setFocus()
    fit_dialog(dialog, 490, 270)
    if exec_dialog(dialog) != QDialog.DialogCode.Accepted:
        return None
    export_name = name.text().strip() or default_dir.name
    return MonitorExportSelection(
        Path(folder.text()) / export_name,
        dataset_format=dataset_format.currentText(),
        metric_format=metric_format.currentText(),
        summary_format=summary_format.currentText(),
        plot_image_format=plot_format.currentText(),
    )


def _format_combo(object_name: str, *, default: str) -> Any:
    from PySide6.QtWidgets import QComboBox

    combo = QComboBox()
    combo.setObjectName(object_name)
    combo.addItems(("csv", "xlsx", "mat", "json"))
    combo.setCurrentText(default)
    return combo


def _write_plot_images(
    output_dir: Path,
    plan: MonitorWorkspacePlan | None,
    tables: tuple[ResultArtifactTableData, ...],
    *,
    image_format: str,
) -> tuple[Path, ...]:
    if plan is None or image_format == "none" or not plan.plot_recipes:
        return ()
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for index, recipe in enumerate(plan.plot_recipes, start=1):
        table = _table_for_plot_recipe(recipe, tables)
        if table is None or not recipe.y_columns:
            continue
        path = output_dir / f"plot__{index}.{image_format}"
        if image_format == "svg":
            if _write_plot_svg(path, recipe, table):
                written.append(path)
        else:
            if _write_plot_png(path, recipe, table):
                written.append(path)
    return tuple(written)


def _write_plot_png(path: Path, recipe: PlotRecipe, table: ResultArtifactTableData) -> bool:
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QGraphicsScene

    scene = QGraphicsScene()
    _render_plot_scene(
        scene,
        table,
        x_column=recipe.x_column,
        y_column=recipe.y_columns[0],
        plot_kind=recipe.plot_kind.value,
    )
    image = QImage(560, 280, QImage.Format.Format_ARGB32)
    image.fill(0xFFFFFFFF)
    painter = QPainter(image)
    try:
        scene.render(painter, QRectF(0, 0, 560, 280), scene.sceneRect())
    finally:
        painter.end()
    return image.save(str(path))


def _write_plot_svg(path: Path, recipe: PlotRecipe, table: ResultArtifactTableData) -> bool:
    try:
        from PySide6.QtCore import QRectF, QSize
        from PySide6.QtGui import QPainter
        from PySide6.QtSvg import QSvgGenerator
        from PySide6.QtWidgets import QGraphicsScene
    except ImportError:
        return False

    scene = QGraphicsScene()
    _render_plot_scene(
        scene,
        table,
        x_column=recipe.x_column,
        y_column=recipe.y_columns[0],
        plot_kind=recipe.plot_kind.value,
    )
    generator = QSvgGenerator()
    generator.setFileName(str(path))
    generator.setSize(QSize(560, 280))
    generator.setViewBox(QRectF(0, 0, 560, 280))
    painter = QPainter(generator)
    try:
        scene.render(painter, QRectF(0, 0, 560, 280), scene.sceneRect())
    finally:
        painter.end()
    return path.exists()


def _artifact_index_text(plan: MonitorWorkspacePlan, *, category: str) -> str:
    if category == "dataset":
        artifacts = plan.dataset_artifacts
    elif category == "metric":
        artifacts = plan.metric_artifacts
    else:
        artifacts = plan.summary_artifacts
    if not artifacts:
        return f"No {category} artifacts."
    lines = [f"{len(artifacts)} {category} artifact(s)."]
    for artifact in artifacts:
        lines.append("")
        lines.append(f"{artifact.name} ({artifact.kind or 'table'})")
        if artifact.metadata_keys:
            lines.append(f"metadata: {', '.join(artifact.metadata_keys)}")
        for table in artifact.tables:
            lines.append(
                f"- table {table.key}: rows={table.row_count}, "
                f"shape={table.shape}, columns={', '.join(table.column_names) or 'none'}"
            )
            if table.numeric_column_names:
                lines.append(f"  numeric: {', '.join(table.numeric_column_names)}")
    lines.append("")
    lines.append("Use Export to save materialized tables for external inspection.")
    return "\n".join(lines)


def _tables_for_category(
    tables: tuple[ResultArtifactTableData, ...],
    category: str,
) -> tuple[ResultArtifactTableData, ...]:
    return tuple(table for table in tables if table.category == category)


def _add_artifact_table_tabs(
    tabs: Any,
    name: str,
    tables: tuple[ResultArtifactTableData, ...],
    *,
    fallback_text: str,
    select_result=None,
) -> None:
    if not tables:
        _add_text_tab(tabs, name, fallback_text)
        return
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTabWidget

    container = QTabWidget()
    container.setObjectName(f"monitor_{name.lower()}_table_tabs")
    container.setDocumentMode(True)
    container.setElideMode(Qt.TextElideMode.ElideMiddle)
    container.setUsesScrollButtons(True)
    for table in tables:
        title = f"{table.artifact_name}:{table.table_key}"
        index = container.addTab(_table_view_widget(table, select_result=select_result), title)
        container.setTabToolTip(index, title)
    _add_monitor_document_widget(tabs, container, name, document_id=f"monitor:tables:{name.lower()}")


def _table_view_widget(table: ResultArtifactTableData, *, select_result=None) -> Any:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QLabel,
        QPushButton,
        QSizePolicy,
        QTableWidget,
        QTableWidgetItem,
        QVBoxLayout,
        QWidget,
    )

    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(4, 4, 4, 4)
    label = QLabel(
        f"{table.category} / {table.artifact_name} / {table.table_key}"
        + (" (preview truncated)" if table.truncated else "")
    )
    label.setObjectName("monitor_table_view_label")
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    layout.addWidget(label)
    if select_result is not None:
        add = QPushButton("Add to Assistant Sources")
        add.setObjectName("monitor_add_assistant_result")
        add.setToolTip("Select this result table for Assistant. Review the included rows before sending.")
        add.setAutoDefault(False)
        add.clicked.connect(lambda: select_result(table))
        layout.addWidget(add)
    view = QTableWidget()
    view.setObjectName("monitor_table_view")
    view.setColumnCount(len(table.columns))
    view.setRowCount(len(table.rows))
    view.setHorizontalHeaderLabels(table.columns)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setAlternatingRowColors(True)
    view.setSortingEnabled(True)
    for row_index, row in enumerate(table.rows):
        for column_index, value in enumerate(row):
            view.setItem(row_index, column_index, QTableWidgetItem(value))
    view.resizeColumnsToContents()
    layout.addWidget(view, 1)
    return widget


def _add_plot_tabs(
    tabs: Any,
    plan: MonitorWorkspacePlan,
    tables: tuple[ResultArtifactTableData, ...],
) -> None:
    if not plan.plot_recipes:
        _add_text_tab(tabs, "Plots", "No plot recipes could be inferred from the current result.")
        return
    _add_monitor_document_widget(
        tabs,
        _plot_control_widget(plan.plot_recipes, tables),
        "Plots",
        document_id="monitor:plots",
    )


def _table_for_plot_recipe(
    recipe: PlotRecipe,
    tables: tuple[ResultArtifactTableData, ...],
) -> ResultArtifactTableData | None:
    for table in tables:
        if f"{table.artifact_name}:{table.table_key}" == recipe.table_key:
            return table
    return None


def _plot_control_widget(
    recipes: tuple[PlotRecipe, ...],
    tables: tuple[ResultArtifactTableData, ...],
) -> Any:
    from PySide6.QtWidgets import (
        QComboBox,
        QGraphicsScene,
        QGraphicsView,
        QHBoxLayout,
        QLabel,
        QPlainTextEdit,
        QVBoxLayout,
        QWidget,
    )

    widget = QWidget()
    widget.setObjectName("monitor_plot_panel")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(4, 4, 4, 4)
    controls = QHBoxLayout()
    recipe_selector = QComboBox()
    recipe_selector.setObjectName("monitor_plot_recipe_selector")
    for recipe in recipes:
        recipe_selector.addItem(recipe.title or recipe.table_key, recipe.table_key)
    x_selector = QComboBox()
    x_selector.setObjectName("monitor_plot_x_selector")
    y_selector = QComboBox()
    y_selector.setObjectName("monitor_plot_y_selector")
    kind_selector = QComboBox()
    kind_selector.setObjectName("monitor_plot_kind_selector")
    kind_selector.addItems(("line", "scatter"))
    for label, control in (
        ("Plot", recipe_selector),
        ("X", x_selector),
        ("Y", y_selector),
        ("Kind", kind_selector),
    ):
        controls.addWidget(QLabel(label), 0)
        controls.addWidget(control, 1)
    layout.addLayout(controls)
    scene = QGraphicsScene()
    view = QGraphicsView(scene)
    view.setObjectName("monitor_plot_view")
    view.setMinimumHeight(220)
    layout.addWidget(view, 3)
    details = QPlainTextEdit()
    details.setObjectName("monitor_plot_details")
    details.setReadOnly(True)
    layout.addWidget(details, 1)

    def active_recipe() -> PlotRecipe:
        return recipes[max(0, recipe_selector.currentIndex())]

    def populate_columns() -> None:
        recipe = active_recipe()
        table = _table_for_plot_recipe(recipe, tables)
        x_selector.blockSignals(True)
        y_selector.blockSignals(True)
        x_selector.clear()
        y_selector.clear()
        columns = () if table is None else table.columns
        x_selector.addItems(columns)
        y_selector.addItems(columns)
        if recipe.x_column in columns:
            x_selector.setCurrentText(recipe.x_column)
        for column in recipe.y_columns:
            if column in columns:
                y_selector.setCurrentText(column)
                break
        x_selector.blockSignals(False)
        y_selector.blockSignals(False)

    def redraw() -> None:
        recipe = active_recipe()
        table = _table_for_plot_recipe(recipe, tables)
        x_column = x_selector.currentText()
        y_column = y_selector.currentText()
        plot_kind = kind_selector.currentText()
        _render_plot_scene(
            scene,
            table,
            x_column=x_column,
            y_column=y_column,
            plot_kind=plot_kind,
        )
        details.setPlainText(_plot_recipe_text(recipe, table, x_column=x_column, y_column=y_column, plot_kind=plot_kind))

    recipe_selector.currentIndexChanged.connect(lambda _index: (populate_columns(), redraw()))
    x_selector.currentTextChanged.connect(lambda _text: redraw())
    y_selector.currentTextChanged.connect(lambda _text: redraw())
    kind_selector.currentTextChanged.connect(lambda _text: redraw())
    populate_columns()
    redraw()
    return widget


def _render_plot_scene(
    scene: Any,
    table: ResultArtifactTableData | None,
    *,
    x_column: str,
    y_column: str,
    plot_kind: str,
) -> None:
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QBrush, QColor, QPen

    scene.clear()
    scene.setSceneRect(QRectF(0, 0, 520, 240))
    scene.addRect(QRectF(36, 16, 460, 190), QPen(QColor("#9ca3af")))
    if table is None:
        scene.addText("No in-memory table rows are available for this plot.").setPos(48, 80)
        return
    points = _plot_points(table, x_column=x_column, y_column=y_column)
    if not points:
        scene.addText("No numeric points available for this plot preview.").setPos(48, 80)
        return
    all_x = [point[0] for point in points]
    all_y = [point[1] for point in points]
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)
    if min_x == max_x:
        max_x += 1.0
    if min_y == max_y:
        max_y += 1.0
    pen = QPen(QColor("#2563eb"), 2)
    brush = QBrush(QColor("#2563eb"))
    mapped = [
        (
            36 + ((x - min_x) / (max_x - min_x)) * 460,
            206 - ((y - min_y) / (max_y - min_y)) * 190,
        )
        for x, y in points
    ]
    if plot_kind == "scatter":
        for start in mapped:
            scene.addEllipse(start[0] - 2, start[1] - 2, 4, 4, pen, brush)
    else:
        for start, end in zip(mapped, mapped[1:], strict=False):
            scene.addLine(start[0], start[1], end[0], end[1], pen)
        for point in mapped:
            scene.addEllipse(point[0] - 1.5, point[1] - 1.5, 3, 3, pen, brush)
    scene.addText(str(min_x)).setPos(32, 210)
    scene.addText(str(max_x)).setPos(458, 210)
    scene.addText(str(min_y)).setPos(0, 194)
    scene.addText(str(max_y)).setPos(0, 8)


def _plot_recipe_text(
    recipe: PlotRecipe,
    table: ResultArtifactTableData | None,
    *,
    x_column: str,
    y_column: str,
    plot_kind: str,
) -> str:
    return "\n".join(
        (
            f"Table: {'not available' if table is None else f'{table.artifact_name}:{table.table_key}'}",
            f"Rows shown: {0 if table is None else len(table.rows)}",
            f"Default recipe: {recipe.plot_kind.value} {recipe.x_column} -> {', '.join(recipe.y_columns)}",
            f"Current plot kind: {plot_kind}",
            f"Current X column: {x_column}",
            f"Current Y column: {y_column}",
            "This is a lightweight preview of already-materialized result data.",
        )
    )


def _plot_points(
    table: ResultArtifactTableData,
    *,
    x_column: str,
    y_column: str,
) -> list[tuple[float, float]]:
    try:
        x_index = table.columns.index(x_column)
        y_index = table.columns.index(y_column)
    except ValueError:
        return []
    points: list[tuple[float, float]] = []
    for row in table.rows:
        try:
            points.append((float(row[x_index]), float(row[y_index])))
        except (IndexError, TypeError, ValueError):
            continue
    return points


def _provenance_text(result: ExperimentExecutionResult) -> str:
    summary = result.summary
    if summary is None:
        return result.message or "No provenance summary available."
    return "\n".join(
        (
            f"Execution backend: {summary.execution_backend or 'unknown'}",
            "Provenance keys:",
            *(f"- {key}" for key in summary.provenance_keys),
        )
    )


def _add_text_tab(tabs: Any, name: str, text: str) -> None:
    from PySide6.QtWidgets import QPlainTextEdit

    viewer = QPlainTextEdit()
    viewer.setReadOnly(True)
    viewer.setPlainText(text)
    viewer.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    _add_monitor_document_widget(
        tabs,
        viewer,
        name,
        document_id=f"monitor:text:{name.lower().replace(' ', '_')}",
    )


def _add_notebook_output_tab(
    tabs: Any,
    captures: tuple[NotebookOutputCapture, ...],
) -> None:
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget

    container = QWidget()
    container.setObjectName("monitor_notebook_outputs_panel")
    layout = QVBoxLayout(container)
    layout.setContentsMargins(4, 4, 4, 4)
    if not captures:
        layout.addWidget(QLabel("No notebook outputs captured."))
    for capture in captures:
        label = QLabel(
            f"Cell {capture.cell_index + 1}, output {capture.output_index + 1} | "
            f"{capture.output_type} | {capture.mime_type or 'data'}"
        )
        label.setObjectName("monitor_notebook_output_label")
        layout.addWidget(label)
        text = QPlainTextEdit()
        text.setObjectName("monitor_notebook_output_text")
        text.setReadOnly(True)
        text.setPlainText(capture.text or _capture_data_summary(capture))
        layout.addWidget(text)
    layout.addStretch(1)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setObjectName("monitor_notebook_outputs_scroll")
    scroll.setWidget(container)
    _add_monitor_document_widget(
        tabs,
        scroll,
        "Notebook Outputs",
        document_id="monitor:notebook_outputs",
    )


def _add_notebook_plot_tab(
    tabs: Any,
    captures: tuple[NotebookOutputCapture, ...],
) -> None:
    from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

    plot_captures = tuple(capture for capture in captures if capture.mime_type.startswith("image/"))
    container = QWidget()
    container.setObjectName("monitor_notebook_plots_panel")
    layout = QVBoxLayout(container)
    layout.setContentsMargins(4, 4, 4, 4)
    if not plot_captures:
        layout.addWidget(QLabel("No captured notebook plot/image outputs."))
    for capture in plot_captures:
        title = QLabel(
            f"Cell {capture.cell_index + 1}, output {capture.output_index + 1} | {capture.mime_type}"
        )
        title.setObjectName("monitor_notebook_plot_label")
        layout.addWidget(title)
        image = _notebook_capture_image_label(capture)
        layout.addWidget(image if image is not None else QLabel("Image preview unavailable."))
    layout.addStretch(1)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setObjectName("monitor_notebook_plots_scroll")
    scroll.setWidget(container)
    _add_monitor_document_widget(tabs, scroll, "Plots", document_id="monitor:notebook_plots")


def _notebook_capture_image_label(capture: NotebookOutputCapture) -> Any | None:
    if capture.mime_type != "image/png" or not capture.data or "image/png" not in capture.data:
        return None
    import base64

    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QLabel

    try:
        image_bytes = base64.b64decode(str(capture.data["image/png"]))
    except Exception:
        return None
    pixmap = QPixmap()
    if not pixmap.loadFromData(QByteArray(image_bytes), "PNG"):
        return None
    label = QLabel()
    label.setObjectName("monitor_notebook_plot_image")
    label.setAlignment(Qt.AlignmentFlag.AlignLeft)
    label.setPixmap(pixmap)
    return label


def _capture_data_summary(capture: NotebookOutputCapture) -> str:
    keys = sorted((capture.data or {}).keys())
    return "Data keys: " + ", ".join(keys) if keys else capture.label


def _notebook_capture_provenance(captures: tuple[NotebookOutputCapture, ...]) -> str:
    if not captures:
        return "No notebook output provenance."
    lines = ["Notebook output capture provenance"]
    for capture in captures:
        lines.extend(
            (
                "",
                capture.label,
                f"notebook: {capture.notebook_path}",
                f"cell_index: {capture.cell_index}",
                f"output_index: {capture.output_index}",
                f"output_type: {capture.output_type}",
                f"mime_type: {capture.mime_type or 'none'}",
                f"execution_count: {capture.execution_count}",
                f"timestamp: {capture.timestamp}",
            )
        )
    return "\n".join(lines)


def _add_or_replace_text_tab(tabs: Any, name: str, text: str) -> None:
    host = document_host_for_tabs(tabs)
    if host is not None:
        for record in host.documents():
            if record.title == name and hasattr(record.widget, "setPlainText"):
                record.widget.setPlainText(text)
                host.activate_document(record.document_id)
                return
        _add_text_tab(tabs, name, text)
        host.activate_document(f"monitor:text:{name.lower().replace(' ', '_')}")
        return
    for index in range(tabs.count()):
        if tabs.tabText(index) == name:
            widget = tabs.widget(index)
            if hasattr(widget, "setPlainText"):
                widget.setPlainText(text)
            tabs.setCurrentIndex(index)
            return
    _add_text_tab(tabs, name, text)
    tabs.setCurrentIndex(tabs.count() - 1)


def _clear_monitor_documents(tabs: Any) -> None:
    host = document_host_for_tabs(tabs)
    if host is not None:
        host.clear_documents(delete_widgets=True)
        return
    while tabs.count():
        widget = tabs.widget(0)
        tabs.removeTab(0)
        if widget is not None:
            widget.deleteLater()


def _add_monitor_document_widget(
    tabs: Any,
    widget: Any,
    title: str,
    *,
    document_id: str,
) -> None:
    widget.setProperty("monitor_document_key", document_id)
    host = document_host_for_tabs(tabs)
    if host is not None:
        host.add_document(widget, title, document_id=document_id)
        return
    tabs.addTab(widget, title)


def _set_monitor_status(workspace: Any, text: str) -> None:
    from PySide6.QtWidgets import QLabel

    label = workspace.findChild(QLabel, "monitor_workspace_status")
    if label is not None:
        label.setText(text)


def _set_export_available(workspace: Any, available: bool, description: str) -> None:
    from PySide6.QtWidgets import QPushButton

    button = workspace.findChild(QPushButton, "monitor_save_artifacts")
    if button is not None:
        button.setEnabled(available)
        button.setToolTip(description if available else "No result artifacts are available for export.")


def _qt_tab_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QTabWidget

    return QTabWidget


def _plan_from_result_summary(
    summary: ExperimentResultSummary,
    *,
    status_text: str,
) -> MonitorWorkspacePlan:
    artifacts = summary.artifact_index
    plot_plan = build_monitor_plot_plan(summary)
    return MonitorWorkspacePlan(
        status_text=status_text,
        experiment_name=summary.experiment_name,
        artifact_count=len(artifacts.all_artifacts),
        dataset_count=len(artifacts.dataset_artifacts),
        metric_count=len(artifacts.metric_artifacts),
        summary_count=len(artifacts.summary_artifacts),
        plot_recipe_count=plot_plan.recipe_count,
        plot_recipes=plot_plan.recipes,
        dataset_artifacts=artifacts.dataset_artifacts,
        metric_artifacts=artifacts.metric_artifacts,
        summary_artifacts=artifacts.summary_artifacts,
    )
