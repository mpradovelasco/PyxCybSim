"""Minimal PySide6 main-window shell for the Workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .actions import install_default_actions
from .app import require_qt_runtime
from .docking import create_dock_widget
from .services.external_editor_service import build_external_editor_artifact_request
from .settings import WorkbenchSettings


_LAYOUT_VERSION = "phase3b3-v1"


def create_main_window(
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
) -> Any:
    """Create the first Workbench shell with the agreed dock layout."""

    active_settings = settings or WorkbenchSettings()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QMainWindow, QSplitter, QVBoxLayout, QWidget

    from .widgets.experiment_workspace import create_experiment_workspace
    from .widgets.info_panel import create_info_panel_widget
    from .widgets.mode_banner import create_mode_banner
    from .widgets.model_workspace import create_model_workspace
    from .widgets.monitor_workspace import create_monitor_workspace
    from .widgets.project_tree import (
        create_project_tree,
    )

    class WorkbenchMainWindow(QMainWindow):
        def closeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
            _save_window_layout(self)
            super().closeEvent(event)

    window = WorkbenchMainWindow()
    window.setObjectName("pyxcybsim_workbench_main_window")
    window.setWindowTitle("PyxCybSim Workbench")
    window.resize(1280, 820)
    icon_path = Path(__file__).resolve().parent / "resources" / "pyxcybsim.ico"
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    window.setStyleSheet(_workbench_stylesheet())

    shell = QWidget()
    shell.setObjectName("workbench_central_shell")
    shell_layout = QVBoxLayout(shell)
    shell_layout.setContentsMargins(8, 8, 8, 8)
    shell_layout.setSpacing(6)

    workspace_splitter = QSplitter(Qt.Orientation.Vertical)
    workspace_splitter.setObjectName("experiment_model_splitter")
    experiment_workspace = create_experiment_workspace()
    model_workspace = create_model_workspace()
    window._experiment_workspace_widget = experiment_workspace
    window._model_workspace_widget = model_workspace
    workspace_splitter.addWidget(experiment_workspace)
    workspace_splitter.addWidget(model_workspace)
    workspace_splitter.setStretchFactor(0, 3)
    workspace_splitter.setStretchFactor(1, 2)
    shell_layout.addWidget(workspace_splitter, 1)
    window.setCentralWidget(shell)

    project_tree = create_project_tree(project_root=project_root)
    info_panel = create_info_panel_widget()
    project_panel = QSplitter(Qt.Orientation.Vertical)
    project_panel.setObjectName("project_info_splitter")
    project_panel.addWidget(project_tree)
    project_panel.addWidget(info_panel)
    project_panel.setStretchFactor(0, 4)
    project_panel.setStretchFactor(1, 1)
    window._selection_info_panel = info_panel
    project_dock = create_dock_widget(
        "Project",
        project_panel,
        object_name="project_tree_dock",
    )
    monitor_dock = create_dock_widget(
        "Monitor",
        create_monitor_workspace(),
        object_name="monitor_workspace_dock",
    )
    source_dock = create_dock_widget(
        "Info / Messages",
        _create_lower_tab_panel(),
        object_name="source_editor_dock",
        floating=False,
    )
    tools_dock = create_dock_widget(
        "Tools",
        _create_tools_placeholder(),
        object_name="tools_placeholder_dock",
        floating=True,
    )
    window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, project_dock)
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, monitor_dock)
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, source_dock)
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, tools_dock)
    tools_dock.setFloating(True)
    window.statusBar().addPermanentWidget(create_mode_banner(settings=active_settings))

    actions = install_default_actions(window)
    _connect_layout_actions(
        actions=actions,
        window=window,
        workspace_splitter=workspace_splitter,
        project_info_splitter=project_panel,
        project_dock=project_dock,
        monitor_dock=monitor_dock,
        source_dock=source_dock,
        tools_dock=tools_dock,
    )
    _connect_declarative_creation_actions(actions=actions, window=window)
    _connect_project_tree_selection(
        tree=project_tree,
        source_dock=source_dock,
        monitor_dock=monitor_dock,
        workspace_splitter=workspace_splitter,
        info_panel=info_panel,
        actions=actions,
        settings=active_settings,
        project_root=project_root,
        window=window,
    )
    _restore_window_layout(window, workspace_splitter)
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


def _workbench_stylesheet() -> str:
    return """
QMainWindow {
    background: #f6f8fa;
}
QDockWidget {
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
}
QDockWidget::title {
    background: #edf2f7;
    border: 1px solid #cbd5e0;
    padding: 4px 6px;
    font-weight: 600;
}
QSplitter::handle {
    background: #cbd5e0;
}
QSplitter::handle:horizontal {
    width: 5px;
}
QSplitter::handle:vertical {
    height: 5px;
}
QTabWidget::pane {
    border: 1px solid #cbd5e0;
    background: #ffffff;
}
QTabBar::tab {
    background: #edf2f7;
    border: 1px solid #cbd5e0;
    padding: 5px 9px;
    margin-right: 1px;
}
QTabBar::tab:selected {
    background: #ffffff;
    border-bottom-color: #ffffff;
}
QToolButton, QPushButton {
    padding: 4px 8px;
}
QStatusBar {
    background: #edf2f7;
    border-top: 1px solid #cbd5e0;
}
"""


def _create_lower_tab_panel() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QTabWidget

    tabs = QTabWidget()
    tabs.setObjectName("lower_right_tabs")
    tabs.setDocumentMode(True)
    for name, text, enabled in (
        ("Inspector", "Double-click an artifact to inspect it here when it is not routed to a workspace.", True),
        ("Messages", "Workbench messages will appear here.", True),
        ("Diagnostics", "Validation and diagnostic summaries are shown here when explicitly requested.", True),
        ("Execution", "Execution messages are not wired in this stabilization phase.", True),
        ("DB Preview", "Database preview is deferred.", False),
        ("Terminal", "Terminal access is deferred.", False),
    ):
        label = QLabel(text)
        label.setObjectName(f"lower_tab_{name.lower().replace(' ', '_')}")
        label.setWordWrap(True)
        index = tabs.addTab(label, name)
        tabs.setTabEnabled(index, enabled)
    return tabs


def _set_inspector_widget(source_dock: Any, widget: Any, title: str) -> None:
    from PySide6.QtWidgets import QTabWidget

    tabs = source_dock.widget()
    if not isinstance(tabs, QTabWidget):
        source_dock.setWidget(widget)
        return
    tabs.removeTab(0)
    tabs.insertTab(0, widget, "Inspector")
    tabs.setTabToolTip(0, title)
    tabs.setCurrentIndex(0)


def _connect_project_tree_selection(
    *,
    tree: Any,
    source_dock: Any,
    monitor_dock: Any,
    workspace_splitter: Any,
    info_panel: Any,
    actions: dict[str, Any],
    settings: WorkbenchSettings,
    project_root: str | Path | None,
    window: Any,
) -> None:
    from .widgets.project_tree import (
        NODE_KIND_FOLDER,
        NODE_KIND_PROJECT,
        SOURCE_STATUS_ROLE,
        artifact_path_from_item,
        node_kind_from_item,
        node_relative_path_from_item,
        expanded_relative_paths,
        populate_project_tree,
        restore_expanded_relative_paths,
        select_relative_path,
    )
    from .services.artifact_registry import ArtifactKind
    from .services.workspace_routing import WorkspaceTarget, plan_workspace_opening
    from .widgets.experiment_workspace import (
        ExperimentWorkspacePlan,
        add_experiment_document,
        create_experiment_workspace,
    )
    from .widgets.info_panel import create_info_panel_widget, plan_info_for_selection
    from .widgets.model_workspace import ModelWorkspacePlan, add_model_document, create_model_workspace
    from .widgets.monitor_workspace import add_monitor_document, create_monitor_artifact_workspace
    from .widgets.source_editor import create_source_editor_widget
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMenu

    open_external_action = actions.get("open_external")
    show_all = bool(tree.property("show_all_project_files"))

    def selected_path() -> Path | None:
        if open_external_action is None:
            return None
        path_text = open_external_action.data()
        if not path_text:
            return None
        return Path(path_text)

    def set_info_widget(plan: Any) -> None:
        new_panel = create_info_panel_widget(plan)
        current_panel = getattr(window, "_selection_info_panel", info_panel)
        parent = current_panel.parent()
        if parent is not None and hasattr(parent, "replaceWidget"):
            parent.replaceWidget(parent.indexOf(current_panel), new_panel)
        window._selection_info_panel = new_panel

    def show_non_artifact_status(item: Any) -> None:
        if open_external_action is not None:
            open_external_action.setEnabled(False)
            open_external_action.setData(None)
        _update_active_workflow_actions(actions, target="")
        window.setProperty("active_workspace_target", "")
        window.setProperty("active_artifact_kind", "")
        window.setProperty("active_artifact_path", "")
        kind = node_kind_from_item(item)
        relative_path = node_relative_path_from_item(item)
        label = "" if item is None else item.text(0)
        set_info_widget(
            plan_info_for_selection(
                label=label,
                node_kind=kind,
                relative_path=relative_path,
                artifact_path=None,
                project_root=project_root,
            )
        )
        if kind == NODE_KIND_PROJECT:
            window.statusBar().showMessage("Project selected")
        elif kind == NODE_KIND_FOLDER:
            label = "" if relative_path is None else relative_path.as_posix()
            window.statusBar().showMessage(f"Folder selected: {label}")
        else:
            window.statusBar().showMessage("No artifact selected")

    def open_artifact_path(
        path: Path,
        *,
        explicit: bool,
        force_target: Any | None = None,
    ) -> None:
        workspace_plan = plan_workspace_opening(path, project_root=project_root)
        source_plan = workspace_plan.source_opening
        target = workspace_plan.target if force_target is None else force_target
        if target is WorkspaceTarget.EXPERIMENT:
            experiment_widget = getattr(window, "_experiment_workspace_widget", None)
            if experiment_widget is None or add_experiment_document(experiment_widget, source_plan) is None:
                experiment_widget = create_experiment_workspace(
                    ExperimentWorkspacePlan(source_plan, workspace_plan.message)
                )
                workspace_splitter.replaceWidget(0, experiment_widget)
                window._experiment_workspace_widget = experiment_widget
            workspace_splitter.setSizes([3, 1])
            window.setProperty("active_experiment_source_path", str(path))
        elif target is WorkspaceTarget.MODEL:
            model_widget = getattr(window, "_model_workspace_widget", None)
            if model_widget is None or add_model_document(model_widget, source_plan) is None:
                model_widget = create_model_workspace(ModelWorkspacePlan(source_plan, workspace_plan.message))
                workspace_splitter.replaceWidget(1, model_widget)
                window._model_workspace_widget = model_widget
            workspace_splitter.setSizes([1, 3])
            window.setProperty("active_model_source_path", str(path))
        elif target is WorkspaceTarget.MONITOR:
            monitor_widget = monitor_dock.widget()
            if monitor_widget is None or add_monitor_document(monitor_widget, source_plan) is None:
                monitor_dock.setWidget(create_monitor_artifact_workspace(source_plan))
            monitor_dock.show()
            monitor_dock.raise_()
        else:
            _set_inspector_widget(
                source_dock,
                create_source_editor_widget(source_plan.editor_plan),
                path.name,
            )
            source_dock.setWindowTitle(("Source/Inspector - " if explicit else "Preview - ") + path.name)
            source_dock.show()
            if explicit:
                source_dock.raise_()
                source_dock.setFocus()
        if open_external_action is not None:
            open_external_action.setEnabled(True)
            open_external_action.setData(str(path))
        _update_active_workflow_actions(actions, target=target, artifact_kind=source_plan.artifact_kind)
        window.setProperty("active_workspace_target", target.value)
        window.setProperty("active_artifact_kind", source_plan.artifact_kind.value)
        window.setProperty("active_artifact_path", str(path))
        window.setProperty("last_workspace_opening_target", target.value)
        window.setProperty("last_source_opening_default_target", source_plan.default_target.value)
        window.setProperty("last_source_opening_read_only_recommended", source_plan.read_only_recommended)
        window.setProperty("last_source_opening_explicit", explicit)
        window.setProperty(
            "last_source_opening_authoritative_source_path",
            "" if source_plan.authoritative_source_path is None else str(source_plan.authoritative_source_path),
        )
        window.setProperty("last_source_opening_message", source_plan.message)
        prefix = "Opened" if explicit else "Preview"
        message = workspace_plan.message if force_target is None else f"Opened in {target.value} workspace."
        window.statusBar().showMessage(f"{prefix} {path.name}: {message}")

    def inspect_artifact_item(item: Any) -> None:
        path = artifact_path_from_item(item)
        if path is None:
            show_non_artifact_status(item)
            return
        status = item.data(0, SOURCE_STATUS_ROLE) or "unknown"
        kind = node_kind_from_item(item)
        relative_path = node_relative_path_from_item(item)
        set_info_widget(
            plan_info_for_selection(
                label=item.text(0),
                node_kind=kind,
                relative_path=relative_path,
                artifact_path=path,
                project_root=project_root,
            )
        )
        if open_external_action is not None:
            open_external_action.setEnabled(True)
            open_external_action.setData(str(path))
        workspace_plan = plan_workspace_opening(path, project_root=project_root)
        artifact_kind = workspace_plan.source_opening.artifact_kind
        _update_active_workflow_actions(actions, target=workspace_plan.target, artifact_kind=artifact_kind)
        window.setProperty("active_workspace_target", workspace_plan.target.value)
        window.setProperty("active_artifact_kind", artifact_kind.value)
        window.setProperty("active_artifact_path", str(path))
        window.setProperty("last_project_tree_source_status", status)
        window.statusBar().showMessage(f"Selected {path.name}. Double-click to open.")

    def open_artifact_item(item: Any, *, explicit: bool = False) -> None:
        path = artifact_path_from_item(item)
        if path is None:
            show_non_artifact_status(item)
            return
        inspect_artifact_item(item)
        open_artifact_path(path, explicit=explicit)

    def on_current_item_changed(item: Any, _previous: Any) -> None:
        inspect_artifact_item(item)

    def on_item_double_clicked(item: Any, _column: int) -> None:
        if artifact_path_from_item(item) is None:
            show_non_artifact_status(item)
            return
        open_artifact_item(item, explicit=True)

    def refresh_tree() -> None:
        expanded = expanded_relative_paths(tree)
        selected = node_relative_path_from_item(tree.currentItem())
        populate_project_tree(tree, project_root=project_root, show_all=show_all)
        restore_expanded_relative_paths(tree, expanded)
        if selected is not None:
            select_relative_path(tree, selected)
        window.statusBar().showMessage("Project tree refreshed")

    def on_context_menu(point: Any) -> None:
        item = tree.itemAt(point)
        if item is None:
            return
        tree.setCurrentItem(item)
        menu = QMenu(tree)
        path = artifact_path_from_item(item)
        if path is None:
            expand_action = menu.addAction("Expand")
            expand_action.setEnabled(item.childCount() > 0 and not item.isExpanded())
            expand_action.triggered.connect(lambda _checked=False, target=item: target.setExpanded(True))
            collapse_action = menu.addAction("Collapse")
            collapse_action.setEnabled(item.childCount() > 0 and item.isExpanded())
            collapse_action.triggered.connect(lambda _checked=False, target=item: target.setExpanded(False))
            expand_all_action = menu.addAction("Expand all below")
            expand_all_action.triggered.connect(lambda _checked=False, target=item: _set_expanded_recursive(target, True))
            collapse_all_action = menu.addAction("Collapse all below")
            collapse_all_action.triggered.connect(lambda _checked=False, target=item: _set_expanded_recursive(target, False))
            menu.addSeparator()
            refresh_action = menu.addAction("Refresh")
            refresh_action.triggered.connect(refresh_tree)
        else:
            workspace_plan = plan_workspace_opening(path, project_root=project_root)
            source_plan = workspace_plan.source_opening
            kind = source_plan.artifact_kind
            open_label = _context_open_label(workspace_plan.target, kind, source_plan.editor_plan.editable)
            open_action = menu.addAction(open_label)
            open_action.triggered.connect(
                lambda _checked=False, target=item: open_artifact_item(target, explicit=True)
            )
            _add_context_workflow_actions(menu, kind=kind)
            if source_plan.authoritative_source_path is not None:
                source_action = menu.addAction("Open authoritative source")
                source_action.triggered.connect(
                    lambda _checked=False, source=source_plan.authoritative_source_path: open_artifact_path(
                        source,
                        explicit=True,
                    )
                )
            _add_disabled_context_action(menu, "Detach Copy", "Detach-copy service is not wired in this phase.")
            if path.suffix.lower() in {".py", ".ipynb"}:
                force_experiment_action = menu.addAction("Open in Experiment Workspace")
                force_experiment_action.triggered.connect(
                    lambda _checked=False, target_path=path: open_artifact_path(
                        target_path,
                        explicit=True,
                        force_target=WorkspaceTarget.EXPERIMENT,
                    )
                )
            external_action = menu.addAction("Open externally")
            if not source_plan.editor_plan.editable:
                external_action.setToolTip("Read-only/source-protected artifact; external opening is only planned.")
            external_action.triggered.connect(on_open_external)
            window.setProperty("last_context_menu_default_target", source_plan.default_target.value)
            window.setProperty("last_context_menu_workspace_target", workspace_plan.target.value)
        menu.exec(tree.viewport().mapToGlobal(point))

    def on_open_external() -> None:
        path = selected_path()
        if path is None:
            return
        request = build_external_editor_artifact_request(
            path,
            settings=settings,
            project_root=project_root,
        )
        window.setProperty("last_external_editor_request_argv", request.argv)
        window.setProperty("last_external_editor_read_only_recommended", request.read_only_recommended)
        window.setProperty(
            "last_external_editor_source_path",
            "" if request.source_status.source_path is None else str(request.source_status.source_path),
        )
        window.statusBar().showMessage(
            "External editor request planned: " + " ".join(request.argv)
        )

    def reopen_selected() -> None:
        path = selected_path()
        if path is not None:
            open_artifact_path(path, explicit=True)

    tree.currentItemChanged.connect(on_current_item_changed)
    tree.itemDoubleClicked.connect(on_item_double_clicked)
    tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    tree.customContextMenuRequested.connect(on_context_menu)
    refresh_project_action = actions.get("refresh_project")
    if refresh_project_action is not None:
        refresh_project_action.triggered.connect(refresh_tree)
    if open_external_action is not None:
        open_external_action.triggered.connect(on_open_external)
    for key in (
        "open_active_experiment_source",
        "open_active_model_source",
        "open_builder_json",
    ):
        action = actions.get(key)
        if action is not None:
            action.triggered.connect(reopen_selected)


def _connect_layout_actions(
    *,
    actions: dict[str, Any],
    window: Any,
    workspace_splitter: Any,
    project_info_splitter: Any,
    project_dock: Any,
    monitor_dock: Any,
    source_dock: Any,
    tools_dock: Any,
) -> None:
    dock_actions = {
        "view_project_tree": project_dock,
        "view_monitor": monitor_dock,
        "view_source_inspector": source_dock,
    }
    for key, dock in dock_actions.items():
        action = actions.get(key)
        if action is not None:
            action.triggered.connect(lambda checked=False, target=dock: target.setVisible(checked))
            dock.visibilityChanged.connect(action.setChecked)

    experiment_action = actions.get("view_experiment_workspace")
    if experiment_action is not None:
        experiment_action.triggered.connect(
            lambda _checked=False: workspace_splitter.setSizes([3, 1])
        )
    model_action = actions.get("view_model_workspace")
    if model_action is not None:
        model_action.triggered.connect(lambda _checked=False: workspace_splitter.setSizes([1, 3]))

    maximize_experiment_action = actions.get("maximize_experiment_workspace")
    if maximize_experiment_action is not None:
        maximize_experiment_action.triggered.connect(
            lambda _checked=False: _maximize_experiment_workspace(window, workspace_splitter)
        )
    maximize_model_action = actions.get("maximize_model_workspace")
    if maximize_model_action is not None:
        maximize_model_action.triggered.connect(
            lambda _checked=False: _maximize_model_workspace(window, workspace_splitter)
        )
    maximize_monitor_action = actions.get("maximize_monitor")
    if maximize_monitor_action is not None:
        maximize_monitor_action.triggered.connect(
            lambda _checked=False: _maximize_monitor(window, monitor_dock)
        )
    restore_workspace_action = actions.get("restore_workspace_layout")
    if restore_workspace_action is not None:
        restore_workspace_action.triggered.connect(
            lambda _checked=False: _restore_workspace_layout(
                window=window,
                workspace_splitter=workspace_splitter,
                monitor_dock=monitor_dock,
            )
        )

    reset_action = actions.get("reset_layout")
    if reset_action is not None:
        reset_action.triggered.connect(
            lambda _checked=False: _reset_window_layout(
                window=window,
                workspace_splitter=workspace_splitter,
                project_info_splitter=project_info_splitter,
                project_dock=project_dock,
                monitor_dock=monitor_dock,
                source_dock=source_dock,
                tools_dock=tools_dock,
            )
        )


def _maximize_experiment_workspace(window: Any, workspace_splitter: Any) -> None:
    workspace_splitter.setSizes([1, 0])
    window.setProperty("last_workspace_layout_action", "maximize_experiment")
    window.statusBar().showMessage("Experiment workspace maximized")


def _maximize_model_workspace(window: Any, workspace_splitter: Any) -> None:
    workspace_splitter.setSizes([0, 1])
    window.setProperty("last_workspace_layout_action", "maximize_model")
    window.statusBar().showMessage("Model workspace maximized")


def _maximize_monitor(window: Any, monitor_dock: Any) -> None:
    monitor_dock.setFloating(True)
    monitor_dock.resize(820, 640)
    monitor_dock.show()
    monitor_dock.raise_()
    window.setProperty("last_workspace_layout_action", "maximize_monitor")
    window.statusBar().showMessage("Monitor dock floated and enlarged")


def _restore_workspace_layout(
    *,
    window: Any,
    workspace_splitter: Any,
    monitor_dock: Any,
) -> None:
    from PySide6.QtCore import Qt

    monitor_dock.setFloating(False)
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, monitor_dock)
    monitor_dock.show()
    workspace_splitter.setSizes([3, 2])
    window.setProperty("last_workspace_layout_action", "restore_workspace")
    window.statusBar().showMessage("Workspace layout restored")


def _reset_window_layout(
    *,
    window: Any,
    workspace_splitter: Any,
    project_info_splitter: Any,
    project_dock: Any,
    monitor_dock: Any,
    source_dock: Any,
    tools_dock: Any,
) -> None:
    from PySide6.QtCore import Qt

    settings = _layout_settings()
    settings.clear()
    window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, project_dock)
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, monitor_dock)
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, source_dock)
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, tools_dock)
    for dock in (project_dock, monitor_dock, source_dock, tools_dock):
        dock.show()
    tools_dock.setFloating(True)
    workspace_splitter.setSizes([3, 2])
    project_info_splitter.setSizes([4, 1])
    window.statusBar().showMessage("Default Workbench layout restored")


def _update_active_workflow_actions(
    actions: dict[str, Any],
    *,
    target: Any,
    artifact_kind: Any | None = None,
) -> None:
    target_value = getattr(target, "value", str(target))
    kind_value = "" if artifact_kind is None else getattr(artifact_kind, "value", str(artifact_kind))
    is_experiment = target_value == "experiment" or kind_value in {
        "experiment_spec",
        "generated_experiment_runner",
    }
    is_model = target_value == "model" or kind_value in {
        "model_spec",
        "generated_model_module",
    }
    is_builder = target_value == "builder" or kind_value == "simulation_builder"
    is_monitor = target_value == "monitor"
    is_external = kind_value in {"external_modelica", "external_fmu"} or target_value == "source_inspector"
    active_map = {
        "open_active_experiment_source": is_experiment,
        "open_active_model_source": is_model,
        "open_builder_json": is_builder,
        "show_diagnostics": is_experiment or is_model or is_monitor,
        "show_datasets": is_monitor,
        "show_metrics": is_monitor,
        "show_summaries": is_monitor,
        "open_modelica_fmu_artifact": is_external,
    }
    for key, enabled in active_map.items():
        action = actions.get(key)
        if action is not None:
            action.setEnabled(enabled)


def _context_open_label(target: Any, kind: Any, editable: bool) -> str:
    target_value = getattr(target, "value", str(target))
    kind_value = getattr(kind, "value", str(kind))
    if target_value == "experiment":
        return "Open in Experiment Workspace"
    if target_value == "model":
        return "Open in Model Workspace"
    if "notebook" in kind_value:
        return "Show Notebook Summary"
    if editable:
        return "Open"
    if kind_value.startswith("generated"):
        return "Open Read-Only"
    return "Inspect"


def _add_context_workflow_actions(menu: Any, *, kind: Any) -> None:
    kind_value = getattr(kind, "value", str(kind))
    if kind_value == "experiment_spec":
        for label in ("Validate", "Generate Runner", "Generate Notebook"):
            _add_disabled_context_action(menu, label, "Planned experiment workflow action.")
    elif kind_value == "model_spec":
        for label in ("Validate", "Generate Model Module", "Open Generated Module"):
            _add_disabled_context_action(menu, label, "Planned model workflow action.")
    elif kind_value == "simulation_builder":
        for label in ("Validate Builder", "Generate Script"):
            _add_disabled_context_action(menu, label, "Planned builder workflow action.")
    elif kind_value.startswith("generated"):
        _add_disabled_context_action(menu, "Show Provenance", "Provenance is shown in the inspector.")


def _add_disabled_context_action(menu: Any, label: str, tooltip: str) -> Any:
    action = menu.addAction(label)
    action.setEnabled(False)
    action.setToolTip(tooltip)
    return action


def _set_expanded_recursive(item: Any, expanded: bool) -> None:
    item.setExpanded(expanded)
    for index in range(item.childCount()):
        _set_expanded_recursive(item.child(index), expanded)


def _layout_settings() -> Any:
    require_qt_runtime()
    from PySide6.QtCore import QSettings

    return QSettings("PyxCybSim", "PyxCybSim Workbench")


def _restore_window_layout(window: Any, workspace_splitter: Any) -> None:
    from PySide6.QtWidgets import QSplitter, QTabWidget

    settings = _layout_settings()
    if settings.value("main_window/layout_version") != _LAYOUT_VERSION:
        window.setProperty("layout_persistence_enabled", True)
        window.setProperty("layout_restored", False)
        return
    geometry = settings.value("main_window/geometry")
    state = settings.value("main_window/state")
    splitter_state = settings.value("main_window/experiment_model_splitter")
    project_info_state = settings.value("main_window/project_info_splitter")
    lower_tab_index = settings.value("main_window/lower_right_tab_index")
    restored = False
    if geometry is not None:
        restored = bool(window.restoreGeometry(geometry)) or restored
    if state is not None:
        restored = bool(window.restoreState(state)) or restored
    if splitter_state is not None:
        restored = bool(workspace_splitter.restoreState(splitter_state)) or restored
    project_info = window.findChild(QSplitter, "project_info_splitter")
    if project_info_state is not None and project_info is not None:
        restored = bool(project_info.restoreState(project_info_state)) or restored
    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    if lower_tab_index is not None and lower_tabs is not None:
        lower_tabs.setCurrentIndex(int(lower_tab_index))
    window.setProperty("layout_persistence_enabled", True)
    window.setProperty("layout_restored", restored)


def _save_window_layout(window: Any) -> None:
    from PySide6.QtWidgets import QSplitter, QTabWidget

    settings = _layout_settings()
    settings.setValue("main_window/layout_version", _LAYOUT_VERSION)
    settings.setValue("main_window/geometry", window.saveGeometry())
    settings.setValue("main_window/state", window.saveState())
    splitter = window.findChild(QSplitter, "experiment_model_splitter")
    if splitter is not None and hasattr(splitter, "saveState"):
        settings.setValue("main_window/experiment_model_splitter", splitter.saveState())
    project_info = window.findChild(QSplitter, "project_info_splitter")
    if project_info is not None and hasattr(project_info, "saveState"):
        settings.setValue("main_window/project_info_splitter", project_info.saveState())
    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    if lower_tabs is not None:
        settings.setValue("main_window/lower_right_tab_index", lower_tabs.currentIndex())
    settings.sync()


def _connect_declarative_creation_actions(
    *,
    actions: dict[str, Any],
    window: Any,
) -> None:
    new_model_spec_action = actions.get("new_model_spec")
    new_experiment_spec_action = actions.get("new_experiment_spec")

    def show_model_dialog() -> None:
        from .widgets.declarative_creation_dialogs import create_model_creation_dialog

        create_model_creation_dialog(parent=window).exec()

    def show_experiment_dialog() -> None:
        from .widgets.declarative_creation_dialogs import create_experiment_creation_dialog

        create_experiment_creation_dialog(parent=window).exec()

    if new_model_spec_action is not None:
        new_model_spec_action.triggered.connect(show_model_dialog)
    if new_experiment_spec_action is not None:
        new_experiment_spec_action.triggered.connect(show_experiment_dialog)
