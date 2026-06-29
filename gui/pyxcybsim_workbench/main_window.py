"""Minimal PySide6 main-window shell for the Workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .actions import install_default_actions
from .app import require_qt_runtime
from .docking import create_dock_widget
from .services.external_editor_service import build_external_editor_artifact_request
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
    workspace_splitter.addWidget(create_experiment_workspace())
    workspace_splitter.addWidget(create_model_workspace())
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
        "Source",
        create_source_editor_placeholder(),
        object_name="source_editor_dock",
        floating=True,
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

    actions = install_default_actions(window)
    _connect_declarative_creation_actions(actions=actions, window=window)
    _connect_project_tree_selection(
        tree=project_tree,
        source_dock=source_dock,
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
    from .widgets.source_editor import create_source_editor_widget, plan_source_opening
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
        plan = plan_source_opening(path, project_root=project_root)
        source_dock.setWidget(create_source_editor_widget(plan.editor_plan))
        source_dock.setWindowTitle(("Source - " if explicit else "Preview - ") + path.name)
        source_dock.show()
        if explicit:
            source_dock.raise_()
            source_dock.setFocus()
        if open_external_action is not None:
            open_external_action.setEnabled(True)
            open_external_action.setData(str(path))
        window.setProperty("last_source_opening_default_target", plan.default_target.value)
        window.setProperty("last_source_opening_read_only_recommended", plan.read_only_recommended)
        window.setProperty("last_source_opening_explicit", explicit)
        window.setProperty(
            "last_source_opening_authoritative_source_path",
            "" if plan.authoritative_source_path is None else str(plan.authoritative_source_path),
        )
        window.setProperty("last_source_opening_message", plan.message)
        prefix = "Opened" if explicit else "Preview"
        window.statusBar().showMessage(f"{prefix} {path.name}: {plan.message}")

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
            menu.addSeparator()
            refresh_action = menu.addAction("Refresh")
            refresh_action.triggered.connect(refresh_tree)
        else:
            plan = plan_source_opening(path, project_root=project_root)
            open_label = "Open" if plan.editor_plan.editable else "Open read-only"
            open_action = menu.addAction(open_label)
            open_action.triggered.connect(
                lambda _checked=False, target=item: open_artifact_item(target, explicit=True)
            )
            if plan.authoritative_source_path is not None:
                source_action = menu.addAction("Open authoritative source")
                source_action.triggered.connect(
                    lambda _checked=False, source=plan.authoritative_source_path: open_artifact_path(
                        source,
                        explicit=True,
                    )
                )
            external_action = menu.addAction("Open externally")
            external_action.triggered.connect(on_open_external)
            window.setProperty("last_context_menu_default_target", plan.default_target.value)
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

    tree.currentItemChanged.connect(on_current_item_changed)
    tree.itemDoubleClicked.connect(on_item_double_clicked)
    tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    tree.customContextMenuRequested.connect(on_context_menu)
    if open_external_action is not None:
        open_external_action.triggered.connect(on_open_external)


def _layout_settings() -> Any:
    require_qt_runtime()
    from PySide6.QtCore import QSettings

    return QSettings("PyxCybSim", "PyxCybSim Workbench")


def _restore_window_layout(window: Any, workspace_splitter: Any) -> None:
    settings = _layout_settings()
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
