"""Minimal PySide6 main-window shell for the Workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .actions import install_default_actions
from .app import require_qt_runtime
from .docking import create_dock_widget
from .services.external_editor_service import build_external_editor_artifact_request
from .settings import WorkbenchSettings


_LAYOUT_VERSION = "phase3b2-v1"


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
    from .widgets.project_tree import (
        create_project_tree,
    )
    from .widgets.source_editor import create_source_editor_placeholder

    class WorkbenchMainWindow(QMainWindow):
        def closeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
            _save_window_layout(self)
            super().closeEvent(event)

    window = WorkbenchMainWindow()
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
    project_dock = create_dock_widget(
        "Project",
        project_tree,
        object_name="project_tree_dock",
    )
    monitor_dock = create_dock_widget(
        "Monitor",
        create_monitor_workspace(),
        object_name="monitor_workspace_dock",
    )
    source_dock = create_dock_widget(
        "Source/Inspector",
        create_source_editor_placeholder(),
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

    actions = install_default_actions(window)
    _connect_layout_actions(
        actions=actions,
        window=window,
        workspace_splitter=workspace_splitter,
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


def _connect_project_tree_selection(
    *,
    tree: Any,
    source_dock: Any,
    monitor_dock: Any,
    workspace_splitter: Any,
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
        populate_project_tree,
    )
    from .services.artifact_registry import ArtifactKind
    from .services.workspace_routing import WorkspaceTarget, plan_workspace_opening
    from .widgets.experiment_workspace import ExperimentWorkspacePlan, create_experiment_workspace
    from .widgets.model_workspace import ModelWorkspacePlan, create_model_workspace
    from .widgets.monitor_workspace import create_monitor_artifact_workspace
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

    def show_non_artifact_status(item: Any) -> None:
        if open_external_action is not None:
            open_external_action.setEnabled(False)
            open_external_action.setData(None)
        kind = node_kind_from_item(item)
        relative_path = node_relative_path_from_item(item)
        if kind == NODE_KIND_PROJECT:
            window.statusBar().showMessage("Project selected")
        elif kind == NODE_KIND_FOLDER:
            label = "" if relative_path is None else relative_path.as_posix()
            window.statusBar().showMessage(f"Folder selected: {label}")
        else:
            window.statusBar().showMessage("No artifact selected")

    def open_artifact_path(path: Path, *, explicit: bool) -> None:
        workspace_plan = plan_workspace_opening(path, project_root=project_root)
        source_plan = workspace_plan.source_opening
        if workspace_plan.target is WorkspaceTarget.EXPERIMENT:
            experiment_widget = create_experiment_workspace(
                ExperimentWorkspacePlan(source_plan, workspace_plan.message)
            )
            workspace_splitter.replaceWidget(0, experiment_widget)
            window._experiment_workspace_widget = experiment_widget
            workspace_splitter.setSizes([3, 1])
            window.setProperty("active_experiment_source_path", str(path))
        elif workspace_plan.target is WorkspaceTarget.MODEL:
            model_widget = create_model_workspace(ModelWorkspacePlan(source_plan, workspace_plan.message))
            workspace_splitter.replaceWidget(1, model_widget)
            window._model_workspace_widget = model_widget
            workspace_splitter.setSizes([1, 3])
            window.setProperty("active_model_source_path", str(path))
        elif workspace_plan.target is WorkspaceTarget.MONITOR:
            monitor_dock.setWidget(create_monitor_artifact_workspace(source_plan))
            monitor_dock.show()
            monitor_dock.raise_()
        else:
            source_dock.setWidget(create_source_editor_widget(source_plan.editor_plan))
            source_dock.setWindowTitle(("Source/Inspector - " if explicit else "Preview - ") + path.name)
            source_dock.show()
            if explicit:
                source_dock.raise_()
                source_dock.setFocus()
        if open_external_action is not None:
            open_external_action.setEnabled(True)
            open_external_action.setData(str(path))
        _update_active_workflow_actions(actions, target=workspace_plan.target)
        window.setProperty("last_workspace_opening_target", workspace_plan.target.value)
        window.setProperty("last_source_opening_default_target", source_plan.default_target.value)
        window.setProperty("last_source_opening_read_only_recommended", source_plan.read_only_recommended)
        window.setProperty("last_source_opening_explicit", explicit)
        window.setProperty(
            "last_source_opening_authoritative_source_path",
            "" if source_plan.authoritative_source_path is None else str(source_plan.authoritative_source_path),
        )
        window.setProperty("last_source_opening_message", source_plan.message)
        prefix = "Opened" if explicit else "Preview"
        window.statusBar().showMessage(f"{prefix} {path.name}: {workspace_plan.message}")

    def open_artifact_item(item: Any, *, explicit: bool = False) -> None:
        path = artifact_path_from_item(item)
        if path is None:
            show_non_artifact_status(item)
            return
        status = item.data(0, SOURCE_STATUS_ROLE) or "unknown"
        open_artifact_path(path, explicit=explicit)
        window.setProperty("last_project_tree_source_status", status)

    def on_current_item_changed(item: Any, _previous: Any) -> None:
        open_artifact_item(item, explicit=False)

    def on_item_double_clicked(item: Any, _column: int) -> None:
        if artifact_path_from_item(item) is None:
            show_non_artifact_status(item)
            return
        open_artifact_item(item, explicit=True)

    def refresh_tree() -> None:
        populate_project_tree(tree, project_root=project_root, show_all=show_all)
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

    reset_action = actions.get("reset_layout")
    if reset_action is not None:
        reset_action.triggered.connect(
            lambda _checked=False: _reset_window_layout(
                window=window,
                workspace_splitter=workspace_splitter,
                project_dock=project_dock,
                monitor_dock=monitor_dock,
                source_dock=source_dock,
                tools_dock=tools_dock,
            )
        )


def _reset_window_layout(
    *,
    window: Any,
    workspace_splitter: Any,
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
    window.statusBar().showMessage("Default Workbench layout restored")


def _update_active_workflow_actions(actions: dict[str, Any], *, target: Any) -> None:
    target_value = getattr(target, "value", str(target))
    active_map = {
        "open_active_experiment_source": target_value == "experiment",
        "open_active_model_source": target_value == "model",
        "open_builder_json": target_value == "builder",
        "show_diagnostics": target_value in {"experiment", "model", "monitor"},
        "show_datasets": target_value == "monitor",
        "show_metrics": target_value == "monitor",
        "show_summaries": target_value == "monitor",
        "open_modelica_fmu_artifact": target_value == "source_inspector",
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
    settings = _layout_settings()
    if settings.value("main_window/layout_version") != _LAYOUT_VERSION:
        window.setProperty("layout_persistence_enabled", True)
        window.setProperty("layout_restored", False)
        return
    geometry = settings.value("main_window/geometry")
    state = settings.value("main_window/state")
    splitter_state = settings.value("main_window/experiment_model_splitter")
    restored = False
    if geometry is not None:
        restored = bool(window.restoreGeometry(geometry)) or restored
    if state is not None:
        restored = bool(window.restoreState(state)) or restored
    if splitter_state is not None:
        restored = bool(workspace_splitter.restoreState(splitter_state)) or restored
    window.setProperty("layout_persistence_enabled", True)
    window.setProperty("layout_restored", restored)


def _save_window_layout(window: Any) -> None:
    from PySide6.QtWidgets import QSplitter

    settings = _layout_settings()
    settings.setValue("main_window/layout_version", _LAYOUT_VERSION)
    settings.setValue("main_window/geometry", window.saveGeometry())
    settings.setValue("main_window/state", window.saveState())
    splitter = window.findChild(QSplitter, "experiment_model_splitter")
    if splitter is not None and hasattr(splitter, "saveState"):
        settings.setValue("main_window/experiment_model_splitter", splitter.saveState())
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
