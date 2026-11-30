"""Minimal PySide6 main-window shell for the Workbench."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from time import perf_counter
from typing import Any

from .actions import install_default_actions
from .app import require_qt_runtime
from .docking import create_dock_widget
from .services.action_policy import (
    action_enabled_tooltip,
    detach_action_tooltip,
    effective_can_detach,
    plan_artifact_action_policy,
)
from .services.external_editor_service import (
    create_detached_copy,
    launch_external_editor_artifact,
)
from .services.file_operation_service import (
    build_reveal_in_file_manager_request,
    copy_path_text,
    delete_file,
    launch_file_manager_request,
    rename_file,
)
from .services.theme_service import build_theme_application_plan
from .services.workbench_config_service import (
    WorkbenchConfig,
    ensure_workbench_config,
    load_workbench_config,
    save_workbench_appearance,
    save_workbench_theme_name,
)
from .services.workbench_info_service import (
    NoticesContentError,
    build_about_info,
    build_environment_info,
    build_help_document,
    load_third_party_notices,
)
from .settings import WorkbenchSettings

_LAYOUT_VERSION = "phase6-project-tree-model-v1"


def create_main_window(
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
    explicit_project_root: bool = False,
    workspace_agent_binding=None,
) -> Any:
    """Create the Workbench shell with a stable splitter-first layout.

    ``explicit_project_root`` is true only when the user supplied
    ``--project-root``; startup then marks that folder as a project.
    """

    active_settings = settings or WorkbenchSettings()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QComboBox, QLabel, QMainWindow, QSplitter, QVBoxLayout, QWidget

    from .services.project_tree_cache_service import ArtifactSnapshotCache
    from .widgets.experiment_workspace import cancel_isolated_experiment, create_experiment_workspace
    from .widgets.info_panel import create_info_panel_widget
    from .widgets.mode_banner import create_mode_banner
    from .widgets.model_workspace import create_model_workspace
    from .widgets.monitor_workspace import create_monitor_workspace
    from .widgets.project_tree import create_project_tree

    class WorkbenchMainWindow(QMainWindow):
        def event(self, event):
            from PySide6.QtCore import QEvent
            if (event.type() == QEvent.Type.DynamicPropertyChange
                    and bytes(event.propertyName()) in {b"selected_artifact_path", b"active_artifact_path"}):
                panel = getattr(self, "_llm_assist_panel", None)
                if panel is not None:
                    panel.execution.check_selection()
            return super().event(event)

        def closeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
            panel = getattr(self, "_llm_assist_panel", None)
            agent = getattr(panel.execution, "workspace_agent_page", None) if panel is not None else None
            if agent is not None and agent.defer_window_close(self.close):
                event.ignore()
                return
            document_layout = _capture_document_session(self)
            splitter_layout = _capture_splitter_layout(self)
            if not _confirm_close_all_documents(self):
                event.ignore()
                return
            cancel_isolated_experiment(self._experiment_workspace_widget, discard=True)
            if getattr(self, "_llm_assist_panel", None) is not None:
                self._llm_assist_panel.shutdown(closing=True)
            _save_window_layout(self, document_layout=document_layout, splitter_layout=splitter_layout)
            # Save the user's visibility before hiding the independent window.
            if getattr(self, "_assistant_dock", None) is not None:
                self._assistant_dock.hide()
            super().closeEvent(event)

    resolved_project_root = Path(project_root or Path.cwd()).resolve()
    workbench_config = ensure_workbench_config(
        resolved_project_root, explicit_project_root=explicit_project_root
    )

    window = WorkbenchMainWindow()
    window.setObjectName("pyxcybsim_workbench_main_window")
    window.setProperty("project_root", str(resolved_project_root))
    window.setWindowTitle("PyxCybSim Workbench")
    window.resize(1320, 840)
    icon_path = Path(__file__).resolve().parent / "resources" / "pyxcybsim.ico"
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    _apply_workbench_config(window, workbench_config)

    shell = QWidget()
    shell.setObjectName("workbench_central_shell")
    shell_layout = QVBoxLayout(shell)
    shell_layout.setContentsMargins(6, 6, 6, 6)
    shell_layout.setSpacing(0)

    project_tree_cache = ArtifactSnapshotCache(resolved_project_root)
    window._project_tree_artifact_cache = project_tree_cache
    project_tree = create_project_tree(
        project_root=project_root,
        snapshot_cache=project_tree_cache,
    )
    info_panel = create_info_panel_widget()
    project_panel = QSplitter(Qt.Orientation.Vertical)
    project_panel.setObjectName("project_info_splitter")
    project_panel.setChildrenCollapsible(False)
    project_panel.addWidget(project_tree)
    project_panel.addWidget(info_panel)
    project_panel.setStretchFactor(0, 1)
    project_panel.setStretchFactor(1, 0)
    project_panel.setMinimumWidth(180)
    window._selection_info_panel = info_panel

    experiment_workspace = create_experiment_workspace(
        scientific_executor=getattr(workspace_agent_binding, "scientific_executor", None),
    )
    model_workspace = create_model_workspace()
    window._experiment_workspace_widget = experiment_workspace
    window._model_workspace_widget = model_workspace
    workspace_splitter = QSplitter(Qt.Orientation.Vertical)
    workspace_splitter.setObjectName("experiment_model_splitter")
    workspace_splitter.setChildrenCollapsible(False)
    workspace_splitter.addWidget(experiment_workspace)
    workspace_splitter.addWidget(model_workspace)
    workspace_splitter.setStretchFactor(0, 3)
    workspace_splitter.setStretchFactor(1, 2)

    lower_tabs = _create_lower_tab_panel()
    center_splitter = QSplitter(Qt.Orientation.Vertical)
    center_splitter.setObjectName("center_workspace_splitter")
    center_splitter.setChildrenCollapsible(False)
    center_splitter.addWidget(workspace_splitter)
    center_splitter.addWidget(lower_tabs)
    center_splitter.setStretchFactor(0, 1)
    center_splitter.setStretchFactor(1, 0)
    center_splitter.setMinimumWidth(320)

    def add_monitor_result(result, table):
        window._toggle_assistant(True)
        window._llm_assist_panel.execution.add_monitor_result(result, table)

    monitor_workspace = create_monitor_workspace(on_result_selected=add_monitor_result)
    monitor_workspace.setProperty(
        "monitor_export_root",
        str(Path(project_root or Path.cwd()).resolve() / ".pyxcybsim" / "workbench_exports"),
    )
    monitor_workspace.setMinimumWidth(200)
    window._monitor_workspace_widget = monitor_workspace

    root_splitter = QSplitter(Qt.Orientation.Horizontal)
    root_splitter.setObjectName("workbench_root_splitter")
    root_splitter.setChildrenCollapsible(False)
    root_splitter.addWidget(project_panel)
    root_splitter.addWidget(center_splitter)
    root_splitter.addWidget(monitor_workspace)
    root_splitter.setStretchFactor(0, 0)
    root_splitter.setStretchFactor(1, 1)
    root_splitter.setStretchFactor(2, 0)
    shell_layout.addWidget(root_splitter, 1)
    window.setCentralWidget(shell)

    tools_dock = create_dock_widget(
        "Tools",
        _create_tools_placeholder(),
        object_name="tools_placeholder_dock",
        floating=True,
    )
    tools_dock.hide()
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, tools_dock)
    tools_dock.setAllowedAreas(_no_dock_widget_area(Qt))
    tools_dock.setFloating(True)
    tools_dock.setProperty("tools_dock_policy", "floating_only")
    mode_banner = create_mode_banner(settings=active_settings)
    source_status_indicator = QLabel("No source")
    source_status_indicator.setObjectName("workbench_source_status_indicator")
    source_status_indicator.setToolTip("Active source editability/status.")
    window.statusBar().addPermanentWidget(source_status_indicator)
    window.statusBar().addPermanentWidget(mode_banner)
    mode_selector = QComboBox()
    mode_selector.setObjectName("workbench_mode_selector")
    mode_selector.addItems(["standard", "advanced"])
    mode_selector.setCurrentText(active_settings.mode.value)
    mode_selector.setToolTip("Switch between Standard and Advanced Workbench action exposure.")
    window.statusBar().addPermanentWidget(mode_selector)
    window.setProperty("active_workbench_mode", active_settings.mode.value)

    actions = install_default_actions(window)
    _populate_tools_panel(tools_dock.widget(), actions)
    _connect_theme_actions(
        window=window,
        actions=actions,
        project_root=resolved_project_root,
    )
    _connect_workbench_info_actions(
        window=window,
        actions=actions,
        project_root=resolved_project_root,
    )
    panel_visibility_controls = _create_panel_visibility_controls()
    window._panel_visibility_controls = panel_visibility_controls
    window.setProperty("panel_visibility_controls_location", "menu_bar_top_right")
    window.menuBar().setCornerWidget(
        panel_visibility_controls,
        Qt.Corner.TopRightCorner,
    )
    _connect_llm_assistance(window, mode_selector, project_root, workspace_agent_binding=workspace_agent_binding)
    _connect_mode_selector(
        window=window,
        selector=mode_selector,
        banner=mode_banner,
        actions=actions,
    )
    _connect_layout_actions(
        actions=actions,
        window=window,
        root_splitter=root_splitter,
        center_splitter=center_splitter,
        workspace_splitter=workspace_splitter,
        project_info_splitter=project_panel,
        project_panel=project_panel,
        monitor_panel=monitor_workspace,
        lower_tabs=lower_tabs,
        tools_dock=tools_dock,
        project_tree=project_tree,
    )
    _connect_declarative_creation_actions(actions=actions, window=window)
    _connect_project_tree_selection(
        tree=project_tree,
        inspector_tabs=lower_tabs,
        monitor_panel=monitor_workspace,
        workspace_splitter=workspace_splitter,
        info_panel=info_panel,
        actions=actions,
        settings=active_settings,
        project_root=project_root,
        window=window,
    )
    _connect_workspace_focus_actions(window=window, actions=actions)
    _connect_workspace_menu_actions(window=window, actions=actions)
    _connect_project_actions(window, actions, active_settings, resolved_project_root, workspace_agent_binding)
    _connect_workspace_diagnostic_forwarding(window=window, lower_tabs=lower_tabs)
    _restore_window_layout(window)
    _restore_assistant_layout(window)
    window.statusBar().showMessage(f"{active_settings.mode.value} mode")
    return window


def _connect_project_actions(window, actions, settings, current_root: Path, current_binding) -> None:
    from queue import Empty, SimpleQueue
    from threading import Thread

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from core.config.paths import is_inside_installation
    from .services.installed_example_service import (
        create_installed_example_working_copy,
        installed_example_sources,
    )
    from .widgets.experiment_workspace import cancel_isolated_experiment

    def open_window(root: Path, *, working_copy=()):
        title = "Edit as Working Copy" if working_copy else "Open Project"
        cancel_isolated_experiment(window._experiment_workspace_widget, discard=True)
        panel = getattr(window, "_llm_assist_panel", None)
        agent = None if panel is None else getattr(panel.execution, "workspace_agent_page", None)
        if agent is not None:
            agent.disconnect()
        factory = getattr(current_binding, "project_binding", None)

        def show_project(binding=None, diagnostic=None):
            try:
                project = create_main_window(settings=settings, project_root=root, explicit_project_root=True,
                                             workspace_agent_binding=binding)
                project.setWindowTitle(f"{root.name} — PyxCybSim Workbench")
                project.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
                app = QApplication.instance()
                projects = getattr(app, "_pyxcybsim_project_windows", None)
                if projects is None:
                    projects = app._pyxcybsim_project_windows = {}
                key = id(project)
                projects[key] = project
                project.destroyed.connect(lambda: projects.pop(key, None))
                project.show()
                for source in working_copy:
                    project._open_workbench_artifact_path(source, explicit=True)
                if diagnostic or working_copy:
                    project.statusBar().showMessage(diagnostic or f"Working copy saved in {root}")
            except (OSError, ValueError, RuntimeError) as exc:
                QMessageBox.warning(window, title, str(exc))

        if factory is None:
            show_project()
            return

        deadline = perf_counter() + 3
        result = SimpleQueue()

        def prepare():
            try:
                binding = factory(root)
                if binding is not None and (binding.grant.directory() != root
                        or binding.siwc_fixture is current_binding.siwc_fixture
                        or not getattr(binding.siwc_fixture, "has_managed_scope", False)):
                    raise ValueError("codex_project_binding_scope_mismatch")
                result.put((binding, None))
            except Exception:
                result.put((None, "The protected Codex workspace could not be opened."))

        def receive():
            try:
                binding, diagnostic = result.get_nowait()
            except Empty:
                QTimer.singleShot(25, receive)
            else:
                show_project(binding, diagnostic)

        def after_disconnect():
            if agent is not None and agent.disconnecting and perf_counter() < deadline:
                QTimer.singleShot(25, after_disconnect)
            elif agent is not None and (agent.disconnecting or agent.cleanup_failed):
                show_project(diagnostic="Codex is unavailable while the previous workspace is closing.")
            else:
                Thread(target=prepare, name="workbench-project-admission", daemon=True).start()
                receive()

        after_disconnect()

    def choose_project() -> None:
        selected = QFileDialog.getExistingDirectory(window, "Open Project", str(current_root))
        if not selected:
            return
        try:
            root = Path(selected).resolve(strict=True)
            if is_inside_installation(root):
                raise ValueError("Choose a project outside the installation. Use Installed LTI Example to inspect the shipped pair.")
            open_window(root)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(window, "Open Project", str(exc))

    def show_installed_example() -> None:
        sources = installed_example_sources()
        if sources is None:
            QMessageBox.warning(window, "Installed LTI Example", "The shipped sources are unavailable.")
            return
        dialog = QMessageBox(window)
        dialog.setWindowTitle("Installed LTI Example")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(f"Installed model\n{sources.model}\n\nInstalled experiment\n{sources.experiment}")
        dialog.setInformativeText("The experiment uses the model above. Create a working copy to edit both in your project.")
        model_button = dialog.addButton("Inspect Model", QMessageBox.ButtonRole.ActionRole)
        experiment_button = dialog.addButton("Inspect Experiment", QMessageBox.ButtonRole.ActionRole)
        copy_button = dialog.addButton("Edit as Working Copy…", QMessageBox.ButtonRole.AcceptRole)
        dialog.addButton(QMessageBox.StandardButton.Cancel)
        dialog.exec()
        if dialog.clickedButton() is model_button:
            window._open_workbench_artifact_path(sources.model, explicit=True)
        elif dialog.clickedButton() is experiment_button:
            window._open_workbench_artifact_path(sources.experiment, explicit=True)
        elif dialog.clickedButton() is copy_button:
            selected = QFileDialog.getExistingDirectory(
                window, "Choose Parent Folder for Working Copy", str(Path.home())
            )
            if selected:
                try:
                    copy = create_installed_example_working_copy(Path(selected))
                    open_window(copy.root, working_copy=(copy.sources.model, copy.sources.experiment))
                except (OSError, ValueError, RuntimeError) as exc:
                    QMessageBox.warning(window, "Edit as Working Copy", str(exc))

    actions["open_project"].triggered.connect(choose_project)
    actions["installed_example"].setEnabled(installed_example_sources() is not None)
    actions["installed_example"].triggered.connect(show_installed_example)


def _connect_llm_assistance(window: Any, mode_selector: Any, project_root, *, workspace_agent_binding=None) -> None:
    """Lazy explicit entry point; no CWD-derived LLM project or startup service."""
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QKeySequence, QShortcut
    from PySide6.QtWidgets import QToolButton

    from .widgets.assistant_dock import create_assistant_dock

    host = create_assistant_dock(window)
    window._assistant_dock = window._assistant_host = host
    action = host.toggleViewAction()
    action.setObjectName("action_llm_assist")
    action.setText("Assistant")
    action.setShortcut(QKeySequence("Ctrl+Alt+A"))
    action.setToolTip("Show or hide Assistant (Ctrl+Alt+A). Hiding cancels the active request.")
    window.addAction(action)
    host.addAction(action)  # The same shortcut also belongs to the floating window.
    button = QToolButton()
    button.setObjectName("quick_toggle_assistant")
    button.setDefaultAction(action)
    button.setAccessibleName("Assistant")
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setFixedSize(22, 18)
    button.setIconSize(QSize(16, 16))
    window._panel_visibility_controls.layout().addWidget(button)
    _refresh_assistant_icon(window)

    def current_artifact():
        return window.property("selected_artifact_path") or window.property("active_artifact_path") or None

    def show_assistance(visible):
        panel = getattr(window, "_llm_assist_panel", None)
        if visible and panel is None:
            from .widgets.llm_assist import create_llm_assist_widget
            panel = create_llm_assist_widget(
                project_root=None if project_root is None else Path(project_root).resolve(),
                mode=mode_selector.currentText(), parent=host, current_artifact=current_artifact,
                cancel_on_hide=False, authoring_workspace=window, workspace_agent_binding=workspace_agent_binding)
            host.setWidget(panel)
            mode_selector.currentTextChanged.connect(panel.set_mode)
            window._llm_assist_panel = panel
        if not visible and panel is not None:
            panel.shutdown()
        host.setVisible(visible)
        if visible and not host.isFloating():
            window.resizeDocks([host], [host.docked_width], Qt.Orientation.Horizontal)

    escape = QShortcut(QKeySequence("Escape"), host)
    escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
    escape.activated.connect(lambda: show_assistance(False))
    # triggered is user intent; toggled/visibilityChanged also occur during
    # native dock transitions and must not cancel requests or grant consent.
    action.triggered.connect(show_assistance)
    window._toggle_assistant = show_assistance


def _refresh_assistant_icon(window):
    from PySide6.QtWidgets import QToolButton

    from .widgets.assistant_dock import assistant_icon

    button = window.findChild(QToolButton, "quick_toggle_assistant")
    if button is not None:
        button.ensurePolished()
        button.defaultAction().setIcon(assistant_icon(button))


def _restore_assistant_layout(window):
    from .widgets.assistant_dock import restore_assistant_layout
    restore_assistant_layout(window, _layout_settings())


def _create_tools_placeholder() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("tools_placeholder")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    label = QLabel("Tools")
    label.setObjectName("tools_placeholder_label")
    label.setWordWrap(True)
    label.setText("Appearance and local Workbench information.")
    layout.addWidget(label)
    return widget


def _populate_tools_panel(panel, actions):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QToolButton

    for key in ("appearance_settings", "help_contents", "environment_info"):
        button = QToolButton(panel)
        button.setObjectName(f"tools_{key}")
        button.setDefaultAction(actions[key])
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setToolTip(actions[key].toolTip())
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        panel.layout().addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
    panel.layout().addStretch(1)


def _apply_workbench_config(
    window: Any,
    config: WorkbenchConfig,
    *,
    actions: dict[str, Any] | None = None,
) -> None:
    plan = build_theme_application_plan(config)
    window.setStyleSheet(plan.stylesheet)
    window.setProperty("workbench_theme_name", plan.name)
    window.setProperty("workbench_theme_accent_color", plan.accent_color)
    window.setProperty("workbench_theme_diagnostics", plan.diagnostics)
    window.setProperty("workbench_menu_point_size", plan.menu_point_size)
    window.setProperty("workbench_tree_point_size", plan.tree_point_size)
    window.setProperty("workbench_editor_point_size", plan.editor_point_size)
    window.setProperty("workbench_notebook_point_size", plan.notebook_point_size)
    window.setProperty("workbench_ui_point_size", plan.ui_point_size)
    window.setProperty("workbench_tree_row_height", plan.tree_row_height)
    window.setProperty("workbench_panel_border_radius", plan.panel_border_radius)
    window.setProperty("workbench_panel_spacing", plan.panel_spacing)
    window.setProperty("workbench_editor_line_height", plan.editor_line_height)
    window.setProperty("workbench_config_path", str(config.config_path or ""))
    window.setProperty("workbench_config_loaded", config.loaded)
    _apply_feedback_config(window, config)
    _refresh_assistant_icon(window)
    if actions is not None:
        _sync_theme_actions(actions, plan.name)


def _apply_feedback_config(window: Any, config: WorkbenchConfig) -> None:
    window.setProperty(
        "workbench_feedback_auto_open_lower_panel",
        config.feedback.auto_open_lower_panel,
    )
    window.setProperty(
        "workbench_feedback_auto_select_diagnostics_on_error",
        config.feedback.auto_select_diagnostics_on_error,
    )
    window.setProperty(
        "workbench_feedback_auto_select_execution_on_run",
        config.feedback.auto_select_execution_on_run,
    )


def _connect_theme_actions(
    *,
    window: Any,
    actions: dict[str, Any],
    project_root: Path,
) -> None:
    for key, theme_name in (("theme_light", "light"), ("theme_dark", "dark")):
        action = actions.get(key)
        if action is not None:
            action.triggered.connect(
                lambda _checked=False, name=theme_name: _set_workbench_theme(
                    window=window,
                    actions=actions,
                    project_root=project_root,
                    theme_name=name,
                )
            )
    _sync_theme_actions(actions, str(window.property("workbench_theme_name") or "light"))


def _set_workbench_theme(
    *,
    window: Any,
    actions: dict[str, Any],
    project_root: Path,
    theme_name: str,
) -> None:
    if not _appearance_can_save(project_root):
        _sync_theme_actions(actions, str(window.property("workbench_theme_name") or "light"))
        window.statusBar().showMessage("Open a project with a writable Workbench configuration to change its theme.")
        return
    config = save_workbench_theme_name(project_root, theme_name)
    if not config.loaded:
        _sync_theme_actions(actions, str(window.property("workbench_theme_name") or "light"))
        window.statusBar().showMessage("Theme was not saved. Check the project configuration in Appearance Settings.")
        return
    _apply_workbench_config(window, config, actions=actions)
    window.statusBar().showMessage(f"Workbench theme: {config.theme.name}")


def _sync_theme_actions(actions: dict[str, Any], theme_name: str) -> None:
    for key, expected in (("theme_light", "light"), ("theme_dark", "dark")):
        action = actions.get(key)
        if action is not None:
            action.setChecked(theme_name == expected)


def _connect_workbench_info_actions(
    *,
    window: Any,
    actions: dict[str, Any],
    project_root: Path,
) -> None:
    bindings = {
        "appearance_settings": lambda: _show_appearance_settings_dialog(
            window=window,
            actions=actions,
            project_root=project_root,
        ),
        "about_workbench": lambda: _show_about_dialog(window, project_root),
        "environment_info": lambda: _show_environment_dialog(window, project_root),
        "help_contents": lambda: _show_help_dialog(window, project_root),
        # Probes run only from this explicit request, never at startup.
        "preflight_modelica_fmu": lambda: _show_external_runtime_dialog(window),
    }
    for key, callback in bindings.items():
        action = actions.get(key)
        if action is not None:
            action.triggered.connect(lambda _checked=False, cb=callback: cb())


def _show_appearance_settings_dialog(
    *,
    window: Any,
    actions: dict[str, Any],
    project_root: Path,
) -> None:
    from PySide6.QtWidgets import QLabel

    from .widgets.dialog_chrome import exec_dialog

    def persist(fields):
        status = dialog.findChild(QLabel, "appearance_status")
        if not _appearance_can_save(project_root):
            status.setText("The project configuration is unavailable. Your changes are still in this dialog.")
            return False
        config = save_workbench_appearance(
            project_root,
            theme_name=fields["theme"].currentText().lower(),
            accent_color=fields["accent"].text().strip(),
            menu_point_size=fields["menu"].value(),
            tree_point_size=fields["tree"].value(),
            editor_point_size=fields["editor"].value(),
            notebook_point_size=fields["notebook"].value(),
            ui_point_size=fields["ui"].value(),
            tree_row_height=fields["row_height"].value(),
            panel_border_radius=fields["radius"].value(),
            panel_spacing=fields["spacing"].value(),
            editor_line_height=fields["line_height"].value(),
        )
        if not config.loaded:
            status.setText("Appearance could not be saved. Check the project's configuration and write permissions.")
            return False
        _apply_workbench_config(window, config, actions=actions)
        window.statusBar().showMessage("Workbench appearance settings saved for this project.")
        return True

    dialog, _fields = _create_appearance_settings_dialog(window, project_root, persist=persist)
    exec_dialog(dialog)


def _appearance_can_save(project_root: Path) -> bool:
    from core.config.paths import is_inside_installation

    from .services.workbench_config_service import CONFIG_RELATIVE_PATH, _linked_config_location

    path = project_root / CONFIG_RELATIVE_PATH
    return path.is_file() and not is_inside_installation(path) and not _linked_config_location(project_root, path)


def _create_appearance_settings_dialog(window: Any, project_root: Path, *, persist=None) -> tuple[Any, dict[str, Any]]:
    from PySide6.QtCore import QRegularExpression
    from PySide6.QtGui import QRegularExpressionValidator
    from PySide6.QtWidgets import (
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLineEdit,
        QSpinBox,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    from .widgets.dialog_chrome import dialog_description, dialog_form_row, fit_dialog, prefer_cancel

    config = load_workbench_config(project_root)
    defaults = WorkbenchConfig()
    dialog = QDialog(window)
    dialog.setObjectName("workbench_appearance_dialog")
    dialog.setWindowTitle("Workbench Appearance Settings")
    layout = QVBoxLayout(dialog)
    layout.addWidget(dialog_description("Appearance for this project. Apply saves these preferences to the project configuration."))
    status = dialog_description("")
    status.setObjectName("appearance_status")
    layout.addWidget(status)
    tabs = QTabWidget(dialog)
    tabs.setObjectName("appearance_sections")
    forms = {}
    for name in ("Theme", "Fonts", "Layout"):
        page = QWidget(tabs)
        forms[name] = QFormLayout(page)
        tabs.addTab(page, name)
    layout.addWidget(tabs, 1)
    fields: dict[str, Any] = {}
    theme = QComboBox()
    theme.setObjectName("appearance_theme")
    theme.addItems(["Light", "Dark"])
    theme.setCurrentText(config.theme.name.title())
    fields["theme"] = theme
    dialog_form_row(forms["Theme"], "&Theme", theme)

    accent = QLineEdit(config.theme.accent_color)
    accent.setObjectName("appearance_accent_color")
    accent.setToolTip(f"Hex RGB color. Default is {defaults.theme.accent_color}.")
    accent.setValidator(QRegularExpressionValidator(QRegularExpression(r"#[0-9a-fA-F]{6}"), accent))
    fields["accent"] = accent
    dialog_form_row(forms["Theme"], "&Accent color", accent)

    spin_defaults = {}
    for key, label, group, attribute, minimum, maximum in (
        ("ui", "Global &UI font", "Fonts", "ui_point_size", 7, 18),
        ("menu", "&Menu font", "Fonts", "menu_point_size", 7, 18),
        ("tree", "Project &tree font", "Fonts", "tree_point_size", 7, 18),
        ("editor", "&Editor font", "Fonts", "editor_point_size", 7, 20),
        ("notebook", "&Notebook font", "Fonts", "notebook_point_size", 7, 20),
        ("row_height", "Tree &row height", "Layout", "tree_row_height", 16, 40),
        ("radius", "Panel border radi&us", "Layout", "panel_border_radius", 0, 12),
        ("spacing", "Panel &spacing", "Layout", "panel_spacing", 0, 12),
        ("line_height", "Editor &line height", "Layout", "editor_line_height", 0, 40),
    ):
        spin = QSpinBox()
        spin.setObjectName(f"appearance_{key}")
        spin.setRange(minimum, maximum)
        config_section = group.lower()
        spin.setValue(getattr(getattr(config, config_section), attribute))
        default = getattr(getattr(defaults, config_section), attribute)
        spin_defaults[key] = default
        unit = " pt" if group == "Fonts" else " px"
        spin.setSuffix(unit)
        spin.setToolTip(f"Default: {default}{unit}.")
        fields[key] = spin
        dialog_form_row(forms[group], label, spin)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        | QDialogButtonBox.StandardButton.RestoreDefaults
    )
    apply = buttons.button(QDialogButtonBox.StandardButton.Ok)
    apply.setText("Apply")
    apply.setObjectName("appearance_apply")
    apply.setToolTip("Save appearance preferences to this project's configuration.")
    cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
    reset = buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults)
    reset.setText("Use Defaults")
    reset.setObjectName("appearance_defaults")
    reset.setToolTip("Fill the form with built-in values. Apply to save them.")
    prefer_cancel(apply, cancel)
    saveable = _appearance_can_save(project_root) and config.loaded

    def refresh_status():
        valid_accent = accent.hasAcceptableInput()
        apply.setEnabled(saveable and valid_accent)
        if not saveable:
            message = ("Open a project with a Workbench configuration to save preferences."
                       if not _appearance_can_save(project_root)
                       else "The project configuration could not be read. Check its JSON before applying settings.")
        elif not valid_accent:
            message = "Enter a color in #RRGGBB format."
        elif config.diagnostics:
            message = "Invalid settings were shown with defaults. Review these values before applying."
        else:
            message = f"Project preferences · {project_root.name}"
        status.setText(message)
        status.setToolTip(str(config.config_path or project_root))
        apply.setToolTip("Save appearance preferences for this project." if apply.isEnabled() else message)

    def use_defaults():
        theme.setCurrentText(defaults.theme.name.title())
        accent.setText(defaults.theme.accent_color)
        for key, value in spin_defaults.items():
            fields[key].setValue(value)

    def apply_fields():
        if apply.isEnabled() and (persist is None or persist(fields)):
            dialog.accept()

    reset.clicked.connect(use_defaults)
    accent.textChanged.connect(refresh_status)
    buttons.accepted.connect(apply_fields)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    refresh_status()
    theme.setFocus()
    fit_dialog(dialog, 470, 345)
    return dialog, fields


def _show_about_dialog(window: Any, project_root: Path) -> None:
    from .widgets.dialog_chrome import exec_dialog

    dialog = _create_about_dialog(window, project_root)
    exec_dialog(dialog)


def _create_about_dialog(window: Any, project_root: Path) -> Any:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

    from .widgets.dialog_chrome import dialog_description, fit_dialog

    info = build_about_info()
    dialog = QDialog(window)
    dialog.setObjectName("workbench_about_dialog")
    dialog.setWindowTitle("About PyxCybSim Workbench")
    layout = QHBoxLayout(dialog)
    icon_label = QLabel()
    icon_label.setObjectName("about_icon")
    pixmap = window.windowIcon().pixmap(72, 72)
    if not pixmap.isNull():
        icon_label.setPixmap(pixmap)
    icon_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
    layout.addWidget(icon_label, 0)
    body = QVBoxLayout()
    title = QLabel(f"<b>{info.software_name} Workbench</b>")
    title.setObjectName("about_title")
    title.setTextFormat(Qt.TextFormat.RichText)
    body.addWidget(title)
    detail = dialog_description(
        "\n".join(
            (
                info.description,
                f"Version {info.version} · {info.release_date}",
                f"{info.author} · {info.email}",
                info.license_status,
            )
        )
    )
    detail.setObjectName("about_detail")
    body.addWidget(detail)
    notices = QPushButton("Licencias y avisos de terceros")
    notices.setObjectName("about_third_party_notices")
    notices.setToolTip("Consultar THIRD_PARTY_NOTICES.md del producto, sin conexión")
    notices.clicked.connect(lambda: _create_third_party_notices_dialog(dialog).exec())
    body.addWidget(notices)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.reject)
    body.addWidget(buttons)
    layout.addLayout(body, 1)
    fit_dialog(dialog, 500, 220)
    return dialog


def _create_third_party_notices_dialog(window: Any) -> Any:
    """Display the installed notice in an ordinary offline read-only viewer."""
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit, QVBoxLayout

    dialog = QDialog(window)
    dialog.setObjectName("workbench_third_party_notices_dialog")
    dialog.setWindowTitle("Licencias y avisos de terceros — THIRD_PARTY_NOTICES.md")
    layout = QVBoxLayout(dialog)
    text = QPlainTextEdit()
    text.setObjectName("third_party_notices_text")
    text.setReadOnly(True)
    try:
        content = load_third_party_notices()
    except NoticesContentError as exc:
        content = str(exc)
        text.setProperty("notice_load_failed", True)
    text.setPlainText(content)
    layout.addWidget(text)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.resize(760, 520)
    return dialog


def _show_environment_dialog(window: Any, project_root: Path) -> None:
    from .widgets.dialog_chrome import exec_dialog

    exec_dialog(_create_environment_dialog(window, project_root))


def _create_environment_dialog(window: Any, project_root: Path) -> Any:
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit, QToolButton, QVBoxLayout

    from .widgets.dialog_chrome import dialog_description, fit_dialog

    dialog = QDialog(window)
    dialog.setObjectName("workbench_environment_dialog")
    dialog.setWindowTitle("Environment Info")
    layout = QVBoxLayout(dialog)
    layout.addWidget(dialog_description("Runtime information for this Workbench process."))
    path_keys = {"Project root", "Python executable", "Process cwd", "Conda environment",
                 "Virtual env", "Workbench config", "Workbench UI config"}
    summary, details = [], []
    for line in build_environment_info(project_root):
        (details if line.partition(":")[0] in path_keys else summary).append(line)
    text = QPlainTextEdit()
    text.setObjectName("environment_info_text")
    text.setReadOnly(True)
    text.setAccessibleName("Runtime summary")
    text.setPlainText("\n".join(summary))
    layout.addWidget(text)
    if details:
        disclosure = QToolButton()
        disclosure.setObjectName("environment_show_paths")
        disclosure.setText("Show local paths")
        disclosure.setToolTip("View this project's path and the interpreter and configuration locations.")
        disclosure.setCheckable(True)
        layout.addWidget(disclosure)
        paths = QPlainTextEdit("\n".join(details), readOnly=True)
        paths.setObjectName("environment_info_paths")
        paths.setAccessibleName("Local runtime and project paths")
        paths.hide()
        disclosure.toggled.connect(paths.setVisible)
        disclosure.toggled.connect(lambda shown: disclosure.setText("Hide local paths" if shown else "Show local paths"))
        layout.addWidget(paths)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    fit_dialog(dialog, 650, 345)
    return dialog


def _show_help_dialog(window: Any, project_root: Path) -> None:
    from .widgets.dialog_chrome import restore_dialog_focus

    dialog = getattr(window, "_workbench_help_dialog", None)
    if dialog is None:
        dialog = _create_help_dialog(window, project_root)
        window._workbench_help_dialog = dialog

        dialog.finished.connect(lambda _result: restore_dialog_focus(dialog._return_focus))
    if not dialog.isVisible():
        dialog._return_focus = window.focusWidget()
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()


def _create_help_dialog(window: Any, project_root: Path) -> Any:
    """Build the help browser: an ordered topic index beside a Markdown page view.

    Rendering only. Links move between help pages; nothing is opened or executed.
    """

    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QTextCharFormat, QTextCursor
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QLineEdit,
        QPushButton,
        QSplitter,
        QTextBrowser,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
    )

    from .widgets.dialog_chrome import dialog_description, fit_dialog

    class HelpPage(QTextBrowser):
        def setMarkdown(self, markdown: str) -> None:
            super().setMarkdown(markdown)
            self.update_link_contrast()

        def changeEvent(self, event: QEvent) -> None:
            super().changeEvent(event)
            if event.type() == QEvent.Type.PaletteChange:
                self.update_link_contrast()

        def update_link_contrast(self) -> None:
            document = self.document()
            ranges = []
            block = document.begin()
            while block.isValid():
                fragments = block.begin()
                while not fragments.atEnd():
                    fragment = fragments.fragment()
                    if fragment.isValid() and fragment.charFormat().isAnchor():
                        ranges.append((fragment.position(), fragment.length()))
                    fragments += 1
                block = block.next()
            link_format = QTextCharFormat()
            link_format.setForeground(self.palette().text())
            link_format.setFontUnderline(True)
            cursor = QTextCursor(document)
            for start, length in ranges:
                cursor.setPosition(start)
                cursor.setPosition(start + length, QTextCursor.MoveMode.KeepAnchor)
                cursor.mergeCharFormat(link_format)

    document = build_help_document(project_root)
    dialog = QDialog(window)
    dialog.setObjectName("workbench_help_dialog")
    dialog.setWindowTitle(document.title)
    layout = QVBoxLayout(dialog)
    search = QLineEdit(dialog)
    search.setObjectName("workbench_help_filter")
    search.setPlaceholderText("Filter help topics")
    search.setAccessibleName("Filter help topics")
    search.setToolTip("Filter the topic index by title. Press Enter to open the first match.")
    search.setClearButtonEnabled(True)
    layout.addWidget(search)
    search_status = dialog_description("No matching help topics.")
    search_status.setObjectName("workbench_help_no_matches")
    search_status.hide()
    layout.addWidget(search_status)
    splitter = QSplitter(Qt.Orientation.Horizontal)
    splitter.setObjectName("workbench_help_splitter")
    splitter.setChildrenCollapsible(False)

    index = QTreeWidget()
    index.setObjectName("workbench_help_index")
    index.setAccessibleName("Help topics")
    index.setHeaderHidden(True)
    index.setRootIsDecorated(False)
    items: dict[str, Any] = {}
    for group_title, topics in document.groups:
        group_item = QTreeWidgetItem([group_title])
        group_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        font = group_item.font(0)
        font.setBold(True)
        group_item.setFont(0, font)
        index.addTopLevelItem(group_item)
        for topic in topics:
            item = QTreeWidgetItem([topic.title])
            item.setData(0, Qt.ItemDataRole.UserRole, topic.topic_id)
            item.setToolTip(0, topic.title)
            group_item.addChild(item)
            items[topic.topic_id] = item
    index.expandAll()
    splitter.addWidget(index)

    text = HelpPage()
    text.setObjectName("workbench_help_text")
    text.setAccessibleName("Help page")
    text.setOpenLinks(False)
    text.setOpenExternalLinks(False)
    splitter.addWidget(text)
    splitter.setStretchFactor(0, 0)
    splitter.setStretchFactor(1, 1)
    splitter.setSizes([220, 540])
    layout.addWidget(splitter, 1)

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Close).setAutoDefault(False)
    previous_button = QPushButton("Previous")
    previous_button.setObjectName("workbench_help_previous")
    previous_button.setToolTip("Open the previous topic in the help guide.")
    previous_button.setAutoDefault(False)
    next_button = QPushButton("Next")
    next_button.setObjectName("workbench_help_next")
    next_button.setToolTip("Open the next topic in the help guide.")
    next_button.setAutoDefault(False)
    buttons.addButton(previous_button, QDialogButtonBox.ButtonRole.ActionRole)
    buttons.addButton(next_button, QDialogButtonBox.ButtonRole.ActionRole)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    def show_topic(topic_id: str) -> None:
        topic = document.topic(topic_id)
        if topic is None:
            return
        text.setMarkdown(topic.markdown)
        dialog.setProperty("help_current_topic", topic.topic_id)
        previous, following = document.neighbours(topic.topic_id)
        previous_button.setEnabled(previous is not None)
        next_button.setEnabled(following is not None)
        item = items.get(topic.topic_id)
        if item is not None and index.currentItem() is not item:
            index.setCurrentItem(item)

    def on_index_changed(current: Any, _previous: Any) -> None:
        topic_id = None if current is None else current.data(0, Qt.ItemDataRole.UserRole)
        if topic_id:
            show_topic(str(topic_id))

    def on_link(url: Any) -> None:
        topic = document.topic_for_link(url.toString())
        if topic is not None:
            show_topic(topic.topic_id)

    def step(offset: int) -> None:
        current = str(dialog.property("help_current_topic") or "")
        previous, following = document.neighbours(current)
        target = previous if offset < 0 else following
        if target is not None:
            show_topic(target.topic_id)

    def filter_index(query: str) -> None:
        term = query.strip().casefold()
        matching = False
        for row in range(index.topLevelItemCount()):
            group = index.topLevelItem(row)
            group_matches = False
            for position in range(group.childCount()):
                item = group.child(position)
                visible = term in item.text(0).casefold()
                item.setHidden(not visible)
                group_matches |= visible
            group.setHidden(not group_matches)
            matching |= group_matches
        search_status.setVisible(not matching)

    def open_first_match() -> None:
        for topic_id, item in items.items():
            if not item.isHidden():
                show_topic(topic_id)
                return

    index.currentItemChanged.connect(on_index_changed)
    text.anchorClicked.connect(on_link)
    previous_button.clicked.connect(lambda _checked=False: step(-1))
    next_button.clicked.connect(lambda _checked=False: step(1))
    search.textChanged.connect(filter_index)
    search.returnPressed.connect(open_first_match)
    dialog.setProperty("help_topic_count", len(document.topics))
    dialog.setProperty("help_diagnostics", "; ".join(document.diagnostics))
    dialog._help_document = document
    dialog._help_show_topic = show_topic
    show_topic(document.topics[0].topic_id)
    search.setFocus()
    fit_dialog(dialog, 760, 520)
    return dialog


def _external_runtime_state(window: Any) -> dict[str, Any]:
    """Session cache for the on-demand external-runtime check, owned by the window."""

    state = getattr(window, "_external_runtime_state", None)
    if state is None:
        state = {
            "report": None,
            "failure": "",
            "checked_at": None,
            "running": False,
            "listeners": [],
            "receiver": None,
        }
        window._external_runtime_state = state
    return state


def _notify_external_runtime_listeners(window: Any) -> None:
    state = _external_runtime_state(window)
    window.setProperty("external_runtime_probe_running", state["running"])
    for listener in tuple(state["listeners"]):
        listener()


def _external_runtime_receiver(window: Any) -> Any:
    """The window-owned receiver of probe results.

    A child of the window with real slot methods, so Qt drops its connections
    when the window is destroyed: a probe finishing after that reaches no slot
    and touches no deleted object.
    """

    from datetime import datetime

    from PySide6.QtCore import QObject, Slot

    state = _external_runtime_state(window)
    if state["receiver"] is not None:
        return state["receiver"]

    class ExternalRuntimeProbeReceiver(QObject):
        @Slot(object)
        def on_completed(self, report: Any) -> None:
            state.update(report=report, failure="", checked_at=datetime.now(), running=False)
            window.statusBar().showMessage("External runtime check complete.")
            _notify_external_runtime_listeners(window)

        @Slot(str)
        def on_failed(self, message: str) -> None:
            state.update(report=None, failure=message, checked_at=datetime.now(), running=False)
            window.statusBar().showMessage("External runtime check failed; see the dialog.")
            _notify_external_runtime_listeners(window)

    receiver = ExternalRuntimeProbeReceiver(window)
    receiver.setObjectName("external_runtime_probe_receiver")
    state["receiver"] = receiver
    return receiver


def _start_external_runtime_probe(window: Any) -> bool:
    """Run the external-runtime probe once, off the GUI thread. No-op while one runs.

    The probe runs on a daemon thread rather than a `QThreadPool`: Qt waits for
    pool workers at shutdown, which would hold the Workbench open until a slow
    `omc` or `Rscript` answered. A daemon thread never delays process exit. Each
    run gets its own unparented emitter, kept alive by the thread, and results
    reach the window only through the window-owned receiver.
    """

    import threading

    from PySide6.QtCore import QObject, Signal

    from .services import external_runtime_service

    state = _external_runtime_state(window)
    if state["running"]:
        return False
    receiver = _external_runtime_receiver(window)
    probe = external_runtime_service.probe_external_runtimes

    class ExternalRuntimeProbeEmitter(QObject):
        completed = Signal(object)
        failed = Signal(str)

    emitter = ExternalRuntimeProbeEmitter()
    emitter.completed.connect(receiver.on_completed)
    emitter.failed.connect(receiver.on_failed)

    def run() -> None:
        try:
            report = probe()
        except Exception as exc:  # reported, never raised into the event loop
            emitter.failed.emit(f"{type(exc).__name__}: {exc}")
            return
        emitter.completed.emit(report)

    state["running"] = True
    window.setProperty(
        "external_runtime_probe_count",
        int(window.property("external_runtime_probe_count") or 0) + 1,
    )
    _notify_external_runtime_listeners(window)
    threading.Thread(target=run, name="pyxcybsim-external-runtime-probe", daemon=True).start()
    return True


def _show_external_runtime_dialog(window: Any) -> None:
    dialog = _create_external_runtime_dialog(window)
    dialog.exec()


def _create_external_runtime_dialog(window: Any) -> Any:
    """Build the on-demand availability dialog; checks on first open, then on Refresh."""

    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QLabel,
        QPushButton,
        QTextBrowser,
        QVBoxLayout,
    )

    from .services.external_runtime_service import (
        format_external_runtime_markdown,
        present_external_runtime_report,
        present_probe_failure,
    )

    state = _external_runtime_state(window)
    dialog = QDialog(window)
    dialog.setObjectName("workbench_external_runtime_dialog")
    dialog.setWindowTitle("External runtime availability")
    layout = QVBoxLayout(dialog)
    status = QLabel()
    status.setObjectName("external_runtime_status")
    layout.addWidget(status)
    text = QTextBrowser()
    text.setObjectName("external_runtime_text")
    text.setAccessibleName("External runtime availability")
    text.setOpenLinks(False)
    text.setOpenExternalLinks(False)
    layout.addWidget(text, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    refresh = QPushButton("Refresh")
    refresh.setObjectName("external_runtime_refresh")
    refresh.setToolTip("Check the external runtimes again.")
    buttons.addButton(refresh, QDialogButtonBox.ButtonRole.ActionRole)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    def render() -> None:
        refresh.setEnabled(not state["running"])
        if state["running"]:
            status.setText("Checking external runtimes… the Workbench remains responsive meanwhile.")
            if state["report"] is None and not state["failure"]:
                text.setMarkdown("# External runtime availability\n\nChecking…")
            return
        if state["failure"]:
            rows = present_probe_failure(state["failure"])
            status.setText("The last check failed.")
        elif state["report"] is not None:
            rows = present_external_runtime_report(state["report"])
            status.setText("Results are kept for this session. Refresh checks again.")
        else:
            rows = ()
            status.setText("Not checked yet.")
        text.setMarkdown(format_external_runtime_markdown(rows, checked_at=state["checked_at"]))

    def unregister(*_args: Any) -> None:
        if render in state["listeners"]:
            state["listeners"].remove(render)

    state["listeners"].append(render)
    dialog.finished.connect(unregister)
    dialog.destroyed.connect(unregister)
    refresh.clicked.connect(lambda _checked=False: _start_external_runtime_probe(window))
    if state["report"] is None and not state["failure"] and not state["running"]:
        _start_external_runtime_probe(window)
    render()
    dialog.resize(720, 520)
    return dialog


def _create_panel_visibility_controls() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QHBoxLayout, QToolButton, QWidget

    controls = QWidget()
    controls.setObjectName("workbench_panel_visibility_controls")
    layout = QHBoxLayout(controls)
    layout.setContentsMargins(0, 0, 4, 0)
    layout.setSpacing(2)
    for object_name, text, tooltip in (
        ("quick_toggle_project_tree", "▌□", "Show or hide the Project Tree panel."),
        ("quick_toggle_lower_panel", "□▁", "Show or hide the lower central panel."),
        ("quick_toggle_monitor", "□▐", "Show or hide the Monitor panel."),
    ):
        button = QToolButton()
        button.setObjectName(object_name)
        button.setText(text)
        button.setCheckable(True)
        button.setChecked(True)
        button.setFixedSize(22, 18)
        button.setToolTip(tooltip)
        layout.addWidget(button, 0)
    return controls


def _create_lower_tab_panel() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QTabWidget

    tabs = QTabWidget()
    tabs.setObjectName("lower_right_tabs")
    tabs.setDocumentMode(True)
    tabs.setMinimumHeight(115)
    tabs.setProperty("lower_panel_minimizable", True)
    minimize = QPushButton("Min")
    minimize.setObjectName("lower_panel_minimize")
    minimize.setToolTip("Minimize the lower central panel.")
    minimize.clicked.connect(lambda _checked=False, target=tabs: _restore_lower_panel_from_tabs(target, visible=False))
    tabs.setCornerWidget(minimize)
    for name, text, enabled in (
        ("Inspector", "Double-click a source-inspector artifact to inspect it here.", True),
        ("Messages", "Workbench messages will appear here.", True),
        ("Diagnostics", "Validation and diagnostics are shown here when explicitly requested.", True),
        ("Execution", "Execution messages are deferred in this stabilization phase.", True),
        ("Logs", "Workbench operation logs and launch diagnostics will appear here.", True),
        ("Tools", "Tool surfaces are exposed through the floating Tools panel for now.", True),
        ("DB Preview", "Database preview is deferred.", False),
        ("Terminal", "Terminal access is deferred.", False),
    ):
        viewer = QPlainTextEdit()
        viewer.setObjectName(f"lower_tab_{name.lower().replace(' ', '_')}")
        viewer.setReadOnly(True)
        viewer.setPlainText(text)
        viewer.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        index = tabs.addTab(viewer, name)
        tabs.setTabEnabled(index, enabled)
    return tabs


def _main_window_for_widget(widget: Any) -> Any:
    from PySide6.QtWidgets import QMainWindow

    current = widget
    while current is not None:
        if isinstance(current, QMainWindow):
            return current
        current = current.parentWidget()
    return None


def _restore_lower_panel_from_tabs(tabs: Any, *, visible: bool = True) -> None:
    window = _main_window_for_widget(tabs)
    if window is None:
        tabs.setVisible(visible)
        tabs.setProperty("lower_panel_minimized", not visible)
        return
    _set_lower_panel_visible(window, visible)


def _set_action_checked(window: Any, object_name: str, checked: bool) -> None:
    from PySide6.QtGui import QAction

    action = window.findChild(QAction, object_name)
    if action is not None:
        action.setChecked(checked)


def _set_button_checked(window: Any, object_name: str, checked: bool) -> None:
    from PySide6.QtWidgets import QAbstractButton

    button = _find_panel_control_button(window, object_name, button_class=QAbstractButton)
    if button is not None:
        button.setChecked(checked)


def _find_panel_control_button(window: Any, object_name: str, *, button_class: Any) -> Any:
    button = window.findChild(button_class, object_name)
    if button is not None:
        return button
    from PySide6.QtCore import Qt

    corner = getattr(window, "_panel_visibility_controls", None)
    if corner is None:
        corner = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
    if corner is None:
        return None
    return corner.findChild(button_class, object_name)


def _set_inspector_widget(inspector_tabs: Any, widget: Any, title: str) -> None:
    from PySide6.QtWidgets import QTabWidget

    if not isinstance(inspector_tabs, QTabWidget):
        return
    previous = inspector_tabs.widget(0)
    inspector_tabs.removeTab(0)
    inspector_tabs.insertTab(0, widget, "Inspector")
    inspector_tabs.setTabToolTip(0, title)
    inspector_tabs.setCurrentIndex(0)
    if previous is not None:
        previous.deleteLater()


def _set_lower_tab_text(tabs: Any, tab_name: str, text: str) -> None:
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QTabWidget

    if not isinstance(tabs, QTabWidget):
        return
    window = _main_window_for_widget(tabs)
    auto_restore = (
        True if window is None else _should_auto_open_lower_tab(window, tab_name, text)
    )
    if auto_restore:
        _restore_lower_panel_from_tabs(tabs, visible=True)
        if window is not None:
            window.setProperty("last_lower_feedback_auto_open_tab", tab_name)
    for index in range(tabs.count()):
        if tabs.tabText(index) != tab_name:
            continue
        widget = tabs.widget(index)
        if isinstance(widget, QLabel):
            widget.setText(text)
        elif isinstance(widget, QPlainTextEdit):
            widget.setPlainText(text)
            widget.moveCursor(QTextCursor.MoveOperation.Start)
        if auto_restore or not tabs.isHidden():
            tabs.setCurrentIndex(index)
        return


def _should_auto_open_lower_tab(window: Any, tab_name: str, text: str) -> bool:
    auto_open = window.property("workbench_feedback_auto_open_lower_panel")
    if auto_open is False:
        return False
    if tab_name == "Diagnostics":
        return (
            window.property("workbench_feedback_auto_select_diagnostics_on_error")
            is not False
        )
    if tab_name == "Execution":
        return (
            window.property("workbench_feedback_auto_select_execution_on_run")
            is not False
        )
    if tab_name == "Logs":
        return _feedback_text_is_urgent(text)
    return tab_name == "Messages" or _feedback_text_is_urgent(text)


def _feedback_text_is_urgent(text: str) -> bool:
    lowered = text.lower()
    return any(
        token in lowered
        for token in ("error", "failed", "failure", "warning", "diagnostic")
    )


def _set_lower_panel_visible(window: Any, visible: bool) -> None:
    from PySide6.QtWidgets import QSplitter, QTabWidget

    center_splitter = window.findChild(QSplitter, "center_workspace_splitter")
    if center_splitter is not None:
        upper = center_splitter.widget(0)
        if upper is not None:
            upper.show()
        _set_splitter_pane_visible(center_splitter, 1, visible, fallback_size=180)
    else:
        lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
        if lower_tabs is not None:
            lower_tabs.setVisible(visible)
    _sync_lower_panel_controls(window, visible)


def _sync_lower_panel_controls(window, visible):
    from PySide6.QtWidgets import QPushButton, QTabWidget

    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    if lower_tabs is not None:
        lower_tabs.setProperty("lower_panel_minimized", not visible)
    _set_action_checked(window, "action_view_source_inspector", visible)
    _set_button_checked(window, "quick_toggle_lower_panel", visible)
    toggle = window.findChild(QPushButton, "lower_panel_minimize_restore")
    if toggle is not None:
        toggle.setChecked(visible)
        toggle.setText("Lower" if visible else "Lower +")
        toggle.setToolTip(
            "Minimize the lower central panel."
            if visible
            else "Restore the lower central panel."
        )
    minimize = window.findChild(QPushButton, "lower_panel_minimize")
    if minimize is not None:
        minimize.setText("Min" if visible else "Show")
        minimize.setToolTip(
            "Minimize the lower central panel."
            if visible
            else "Restore the lower central panel."
        )


def _set_project_panel_visible(window: Any, visible: bool) -> None:
    from PySide6.QtWidgets import QSplitter

    root = window.findChild(QSplitter, "workbench_root_splitter")
    if root is not None:
        _set_splitter_pane_visible(root, 0, visible, fallback_size=320)
    _set_action_checked(window, "action_view_project_tree", visible)
    _set_button_checked(window, "quick_toggle_project_tree", visible)


def _set_monitor_panel_visible(window: Any, visible: bool) -> None:
    from PySide6.QtWidgets import QSplitter

    root = window.findChild(QSplitter, "workbench_root_splitter")
    if root is not None:
        _set_splitter_pane_visible(root, 2, visible, fallback_size=280)
    _set_action_checked(window, "action_view_monitor", visible)
    _set_button_checked(window, "quick_toggle_monitor", visible)


def _set_splitter_pane_visible(splitter, index, visible, *, fallback_size):
    pane = splitter.widget(index)
    if pane is None or pane.isHidden() == (not visible):
        return
    sizes = splitter.sizes()
    if not visible:
        if sizes[index] > 0:
            pane.setProperty("last_splitter_size", sizes[index])
        pane.hide()
        return
    restored = int(pane.property("last_splitter_size") or fallback_size)
    available = sum(sizes)
    remaining = max(1, available - restored - splitter.handleWidth())
    sizes = [max(1, size * remaining // available) if available and size else 0 for size in sizes]
    sizes[index] = restored
    pane.show()
    splitter.setSizes(sizes)


def _connect_project_tree_selection(
    *,
    tree: Any,
    inspector_tabs: Any,
    monitor_panel: Any,
    workspace_splitter: Any,
    info_panel: Any,
    actions: dict[str, Any],
    settings: WorkbenchSettings,
    project_root: str | Path | None,
    window: Any,
) -> None:
    from PySide6.QtCore import (
        QFileSystemWatcher,
        QObject,
        QRunnable,
        Qt,
        QThreadPool,
        QTimer,
        Signal,
        Slot,
    )
    from PySide6.QtGui import QKeySequence, QShortcut
    from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox

    from .services.project_tree_cache_service import ArtifactSnapshotCache
    from .services.workbench_ui_config_service import load_workbench_ui_config
    from .services.workspace_routing import WorkspaceTarget, plan_workspace_opening
    from .widgets.experiment_workspace import add_experiment_document
    from .widgets.info_panel import (
        create_info_panel_widget,
        plan_info_for_selection,
        plan_info_from_opening,
    )
    from .widgets.model_workspace import add_model_document
    from .widgets.monitor_workspace import add_monitor_document
    from .widgets.project_tree import (
        NODE_KIND_FOLDER,
        NODE_KIND_PROJECT,
        SOURCE_STATUS_ROLE,
        artifact_path_from_item,
        build_project_tree_plan,
        count_project_tree_nodes,
        expanded_relative_paths,
        node_kind_from_item,
        node_relative_path_from_item,
        populate_project_tree,
        project_tree_current_item,
        project_tree_item_at,
        project_tree_item_child_count,
        project_tree_item_data,
        project_tree_item_is_expanded,
        project_tree_item_text,
        restore_expanded_relative_paths,
        select_relative_path,
        set_project_tree_current_item,
        set_project_tree_item_expanded,
        set_project_tree_item_expanded_recursive,
    )
    from .widgets.source_editor import create_source_editor_widget, force_inspector_read_only_plan

    open_external_action = actions.get("open_external")
    show_all = bool(tree.property("show_all_project_files"))
    refresh_state: dict[str, Any] = {"running": False, "pending": None}
    dirty_project_paths: set[str] = set()
    artifact_cache = getattr(window, "_project_tree_artifact_cache", None)
    if not isinstance(artifact_cache, ArtifactSnapshotCache):
        artifact_cache = ArtifactSnapshotCache(Path(project_root or Path.cwd()).resolve())
        window._project_tree_artifact_cache = artifact_cache
    thread_pool = QThreadPool.globalInstance()
    refresh_timer = QTimer(tree)
    refresh_timer.setObjectName("project_tree_refresh_debounce_timer")
    refresh_timer.setSingleShot(True)
    refresh_timer.setInterval(450)
    file_watcher = QFileSystemWatcher(tree)
    file_watcher.setObjectName("project_tree_file_watcher")
    window._project_tree_file_watcher = file_watcher
    window._project_tree_refresh_timer = refresh_timer
    window.setProperty("project_tree_refresh_strategy", "low_cpu_snapshot_cache_incremental_refresh")
    window.setProperty("project_tree_watcher_available", True)
    window.setProperty("project_tree_auto_refresh_enabled", False)
    window.setProperty("project_tree_refresh_running", False)
    window.setProperty("project_tree_watched_directory_count", 0)
    window.setProperty("last_project_tree_item_count", 0)
    active_refresh_workers: list[Any] = []

    class RefreshSignals(QObject):
        completed = Signal(object)

    class RefreshRunnable(QRunnable):
        def __init__(
            self,
            *,
            root: Path,
            cache: ArtifactSnapshotCache,
            reason: str,
            expanded: tuple[str, ...],
            selected: str,
            select_after: str,
            show_all_files: bool,
            scan_scope: str,
            full_rescan: bool,
            dirty_paths: tuple[str, ...],
            refresh_started: float,
        ) -> None:
            super().__init__()
            self.root = root
            self.cache = cache
            self.reason = reason
            self.expanded = expanded
            self.selected = selected
            self.select_after = select_after
            self.show_all_files = show_all_files
            self.scan_scope = scan_scope
            self.full_rescan = full_rescan
            self.dirty_paths = dirty_paths
            self.refresh_started = refresh_started
            self.signals = RefreshSignals()

        def run(self) -> None:
            started = perf_counter()
            timings: dict[str, float] = {}
            records: object = ()
            root_node: object = None
            ui_config: object = None
            signature: object = ()
            item_count = 0
            error = ""
            cache_refresh_scope = "unknown"
            cache_changed_count = 0
            cache_reused_count = 0
            cache_added_count = 0
            cache_removed_count = 0
            cache_deferred_count = 0
            cache_scanned_count = 0
            cache_stat_count = 0
            cache_dirty_path_count = len(self.dirty_paths)
            try:
                phase_started = perf_counter()
                refresh_summary = self.cache.refresh(
                    show_all=self.show_all_files,
                    scan_scope=self.scan_scope,
                    dirty_paths=self.dirty_paths,
                    full_rescan=self.full_rescan,
                    defer_expensive=not self.full_rescan,
                )
                records = refresh_summary.records
                timings["registry_scan"] = perf_counter() - phase_started
                timings.update(
                    {
                        f"cache_{key}": value
                        for key, value in refresh_summary.timings.items()
                    }
                )
                cache_refresh_scope = refresh_summary.refresh_scope
                cache_changed_count = refresh_summary.changed_count
                cache_reused_count = refresh_summary.reused_count
                cache_added_count = refresh_summary.added_count
                cache_removed_count = refresh_summary.removed_count
                cache_deferred_count = refresh_summary.deferred_count
                cache_scanned_count = refresh_summary.scanned_count
                cache_stat_count = refresh_summary.stat_count
                cache_dirty_path_count = len(refresh_summary.dirty_paths)
                phase_started = perf_counter()
                ui_config = load_workbench_ui_config(self.root)
                root_node = build_project_tree_plan(
                    project_root=self.root,
                    records=records,
                    show_all=self.show_all_files,
                    ui_config=ui_config,
                    scan_scope=self.scan_scope,
                )
                item_count = count_project_tree_nodes(root_node)
                signature = tuple(
                    (
                        record.relative_path.as_posix(),
                        record.kind.value,
                        record.source_status.status.value,
                        "" if record.source_status.source_path is None else str(record.source_status.source_path),
                    )
                    for record in records
                )
                timings["tree_plan_build"] = perf_counter() - phase_started
            except Exception as exc:  # pragma: no cover - defensive UI boundary
                error = str(exc)
            elapsed = perf_counter() - started
            timings["worker_total"] = elapsed
            self.signals.completed.emit(
                {
                    "reason": self.reason,
                    "expanded": self.expanded,
                    "selected": self.selected,
                    "select_after": self.select_after,
                    "records": records,
                    "root_node": root_node,
                    "ui_config": ui_config,
                    "signature": signature,
                    "item_count": item_count,
                    "timings": timings,
                    "elapsed": elapsed,
                    "error": error,
                    "full_rescan": self.full_rescan,
                    "scan_scope": self.scan_scope,
                    "show_all_files": self.show_all_files,
                    "refresh_started": self.refresh_started,
                    "cache_refresh_scope": cache_refresh_scope,
                    "cache_changed_count": cache_changed_count,
                    "cache_reused_count": cache_reused_count,
                    "cache_added_count": cache_added_count,
                    "cache_removed_count": cache_removed_count,
                    "cache_deferred_count": cache_deferred_count,
                    "cache_scanned_count": cache_scanned_count,
                    "cache_stat_count": cache_stat_count,
                    "cache_dirty_path_count": cache_dirty_path_count,
                }
            )

    class RefreshBridge(QObject):
        @Slot(object)
        def handle_completed(self, result: dict[str, object]) -> None:
            apply_refresh_result(result)

    refresh_bridge = RefreshBridge(tree)
    window._project_tree_refresh_bridge = refresh_bridge

    def selected_path() -> Path | None:
        if open_external_action is None:
            return None
        path_text = open_external_action.data()
        if not path_text:
            return None
        return Path(path_text)

    def set_info_widget(plan: Any) -> None:
        from PySide6.QtWidgets import QToolButton

        current_panel = getattr(window, "_selection_info_panel", info_panel)
        details = current_panel.findChild(QToolButton, "selection_info_details_toggle")
        new_panel = create_info_panel_widget(plan, details_visible=details is not None and details.isChecked())
        parent = current_panel.parent()
        if parent is not None and hasattr(parent, "replaceWidget"):
            sizes = parent.sizes()
            previous = parent.replaceWidget(parent.indexOf(current_panel), new_panel)
            parent.setSizes(sizes)
            if previous is not None:
                previous.deleteLater()
        window._selection_info_panel = new_panel

    def active_mode_allows_python_edit() -> bool:
        return str(window.property("active_workbench_mode") or "standard") == "advanced"

    def report_to_lower_tab(tab_name: str, message: str) -> None:
        _set_lower_tab_text(inspector_tabs, tab_name, message)
        window.statusBar().showMessage(message)

    def filter_status_text() -> tuple[str, str]:
        mode = "Show All" if show_all else "Standard"
        config_path = str(tree.property("workbench_ui_config_path") or "")
        loaded = "loaded" if bool(tree.property("workbench_ui_config_loaded")) else "built-in defaults"
        hidden = tree.property("workbench_ui_default_hidden_paths") or ()
        hidden_text = ", ".join(str(value) for value in hidden[:6])
        if len(hidden) > 6:
            hidden_text += ", ..."
        message = (
            f"Filter mode: {mode}. UI config: {config_path or 'none'} ({loaded}). "
            f"Default hidden paths: {hidden_text or 'none'}."
        )
        return mode, message

    def action_policy_from_opening(
        workspace_plan: Any,
        *,
        node_kind: str = "artifact",
        workspace_target: Any | None = None,
    ) -> Any:
        source_plan = workspace_plan.source_opening
        editor_plan = source_plan.editor_plan
        return plan_artifact_action_policy(
            node_kind=node_kind,
            artifact_kind=source_plan.artifact_kind,
            source_status=editor_plan.source_status.status,
            workspace_target=workspace_plan.target if workspace_target is None else workspace_target,
            path=source_plan.path,
            authoritative_source_path=source_plan.authoritative_source_path,
            read_only_recommended=source_plan.read_only_recommended,
        )

    def apply_action_policy(policy: Any) -> None:
        from PySide6.QtWidgets import QLabel

        window.setProperty("active_action_policy_node_kind", policy.node_kind)
        window.setProperty("active_action_policy_artifact_kind", policy.artifact_kind)
        window.setProperty("active_action_policy_source_status", policy.source_status)
        window.setProperty("active_action_policy_workspace_target", policy.workspace_target)
        window.setProperty("active_action_policy_diagnostic", policy.diagnostic)
        indicator = window.findChild(QLabel, "workbench_source_status_indicator")
        if indicator is not None:
            indicator.setText(_source_status_indicator_text(policy))
            indicator.setToolTip(policy.diagnostic or "No active source.")
        if open_external_action is not None:
            open_external_action.setEnabled(policy.can_open_external)
            open_external_action.setData(None if policy.path is None else str(policy.path))
            open_external_action.setToolTip(
                action_enabled_tooltip("Open externally", enabled=policy.can_open_external, policy=policy)
            )
            open_external_action.setStatusTip(open_external_action.toolTip())

        enabled_by_key = {
            "open_active_experiment_source": policy.workspace_target == "experiment" and policy.can_open,
            "validate_experiment_spec": policy.can_validate_experiment,
            "bind_lower_experiment": policy.can_bind_lower_experiment,
            "execute_experiment": policy.can_execute_experiment,
            "generate_runner": policy.can_generate_runner,
            "generate_notebook": policy.can_generate_notebook,
            "open_active_model_source": policy.workspace_target == "model" and policy.can_open,
            "validate_model_spec": policy.can_validate_model,
            "lower_model_spec": policy.can_lower_model,
            "generate_python_model": policy.can_generate_python_model,
            "open_generated_model_module": policy.can_open_generated_model_module,
            "open_builder_json": policy.can_open_builder_json,
            "show_diagnostics": policy.can_show_diagnostics,
            "show_datasets": policy.can_show_monitor_datasets,
            "show_metrics": policy.can_show_monitor_metrics,
            "show_summaries": policy.can_show_monitor_summaries,
            "open_modelica_fmu_artifact": policy.can_open_external_runtime_artifact,
        }
        for key, enabled in enabled_by_key.items():
            action = actions.get(key)
            if action is None:
                continue
            action.setEnabled(bool(enabled))
            action.setToolTip(action_enabled_tooltip(action.text(), enabled=bool(enabled), policy=policy))
            action.setStatusTip(action.toolTip())

    def apply_non_artifact_action_policy(item: Any) -> None:
        policy = plan_artifact_action_policy(node_kind=node_kind_from_item(item))
        apply_action_policy(policy)

    def show_non_artifact_status(item: Any) -> None:
        apply_non_artifact_action_policy(item)
        window.setProperty("selected_artifact_path", "")
        window.setProperty("active_workspace_target", "")
        window.setProperty("active_artifact_kind", "")
        window.setProperty("active_artifact_path", "")
        kind = node_kind_from_item(item)
        relative_path = node_relative_path_from_item(item)
        label = project_tree_item_text(item, 0)
        set_info_widget(
            plan_info_for_selection(
                label=label,
                node_kind=kind,
                relative_path=relative_path,
                artifact_path=None,
                project_root=project_root,
                status_text=filter_status_text()[0] if kind == NODE_KIND_PROJECT else "",
                target_text="manual refresh" if kind in {NODE_KIND_PROJECT, NODE_KIND_FOLDER} else "",
                message=filter_status_text()[1]
                if kind == NODE_KIND_PROJECT
                else None,
            )
        )
        if kind == NODE_KIND_PROJECT:
            window.statusBar().showMessage("Project selected")
        elif kind == NODE_KIND_FOLDER:
            folder = "" if relative_path is None else relative_path.as_posix()
            window.statusBar().showMessage(f"Folder selected: {folder}")
        else:
            window.statusBar().showMessage("No artifact selected")

    def set_selected_artifact(path: Path) -> None:
        if open_external_action is not None:
            open_external_action.setEnabled(True)
            open_external_action.setData(str(path))

    def set_active_artifact(path: Path, target: Any, kind: Any) -> None:
        set_selected_artifact(path)
        _update_active_workflow_actions(actions, target=target, artifact_kind=kind)
        window.setProperty("active_workspace_target", getattr(target, "value", str(target)))
        window.setProperty("active_artifact_kind", getattr(kind, "value", str(kind)))
        window.setProperty("active_artifact_path", str(path))

    def open_artifact_path(
        path: Path,
        *,
        explicit: bool,
        force_target: Any | None = None,
        adjust_layout: bool = True,
    ) -> None:
        if not path.exists():
            report_to_lower_tab("Messages", f"Open skipped; file is missing: {path}")
            refresh_tree(full_rescan=False, dirty_paths=(path.parent,))
            return
        workspace_plan = plan_workspace_opening(
            path,
            project_root=project_root,
            allow_unknown_python_edit=active_mode_allows_python_edit(),
        )
        source_plan = workspace_plan.source_opening
        target = workspace_plan.target if force_target is None else force_target
        if target is WorkspaceTarget.EXPERIMENT:
            experiment_widget = getattr(window, "_experiment_workspace_widget", None)
            if experiment_widget is not None:
                add_experiment_document(experiment_widget, source_plan)
                if adjust_layout and experiment_widget.isHidden():
                    _maximize_experiment_workspace(window, workspace_splitter)
        elif target is WorkspaceTarget.MODEL:
            model_widget = getattr(window, "_model_workspace_widget", None)
            if model_widget is not None:
                add_model_document(model_widget, source_plan)
                if adjust_layout and model_widget.isHidden():
                    _maximize_model_workspace(window, workspace_splitter)
        elif target is WorkspaceTarget.MONITOR:
            add_monitor_document(monitor_panel, source_plan)
            if adjust_layout:
                _set_monitor_panel_visible(window, True)
        else:
            inspector_plan = force_inspector_read_only_plan(source_plan.editor_plan)
            editor = create_source_editor_widget(inspector_plan)
            editor.setProperty("artifact_kind", source_plan.artifact_kind.value)
            editor.setProperty("workspace_target", target.value)
            editor.setProperty("inspector_read_only_enforced", True)
            _set_inspector_widget(inspector_tabs, editor, path.name)
            if adjust_layout:
                _set_lower_panel_visible(window, True)
            if explicit:
                inspector_tabs.setFocus()
        set_active_artifact(path, target, source_plan.artifact_kind)
        _set_source_execution_controls_for_mode(
            window,
            advanced=active_mode_allows_python_edit(),
        )
        apply_action_policy(action_policy_from_opening(workspace_plan, workspace_target=target))
        set_info_widget(plan_info_from_opening(workspace_plan))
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
        status = project_tree_item_data(item, SOURCE_STATUS_ROLE) or "unknown"
        kind = node_kind_from_item(item)
        relative_path = node_relative_path_from_item(item)
        set_info_widget(
            plan_info_for_selection(
                label=project_tree_item_text(item, 0),
                node_kind=kind,
                relative_path=relative_path,
                artifact_path=path,
                project_root=project_root,
            )
        )
        workspace_plan = plan_workspace_opening(
            path,
            project_root=project_root,
            allow_unknown_python_edit=active_mode_allows_python_edit(),
        )
        set_selected_artifact(path)
        apply_action_policy(action_policy_from_opening(workspace_plan))
        window.setProperty("selected_artifact_path", str(path))
        window.setProperty("selected_artifact_kind", workspace_plan.source_opening.artifact_kind.value)
        window.setProperty("selected_workspace_target", workspace_plan.target.value)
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

    def on_item_double_clicked(item: Any, _column: int | None = None) -> None:
        if artifact_path_from_item(item) is None:
            if node_kind_from_item(item) in {NODE_KIND_PROJECT, NODE_KIND_FOLDER}:
                set_project_tree_item_expanded(
                    tree,
                    item,
                    not project_tree_item_is_expanded(tree, item),
                )
            show_non_artifact_status(item)
            return
        open_artifact_item(item, explicit=True)

    def apply_refresh_result(result: dict[str, object]) -> None:
        nonlocal show_all

        active_refresh_workers.clear()
        refresh_state["running"] = False
        window.setProperty("project_tree_refresh_running", False)
        total_started = float(result.get("refresh_started") or perf_counter())
        reason = str(result.get("reason") or "manual")
        elapsed = float(result.get("elapsed") or 0.0)
        error = str(result.get("error") or "")
        scan_scope = str(result.get("scan_scope") or "fast")
        full_rescan = bool(result.get("full_rescan"))
        show_all = bool(result.get("show_all_files"))
        expanded = tuple(str(value) for value in result.get("expanded", ()) or ())
        selected = str(result.get("selected") or "")
        select_after = str(result.get("select_after") or "")
        signature = tuple(result.get("signature", ()) or ())
        item_count = int(result.get("item_count") or 0)
        timings = dict(result.get("timings") or {})
        cache_refresh_scope = str(result.get("cache_refresh_scope") or "unknown")
        cache_changed_count = int(result.get("cache_changed_count") or 0)
        cache_reused_count = int(result.get("cache_reused_count") or 0)
        cache_added_count = int(result.get("cache_added_count") or 0)
        cache_removed_count = int(result.get("cache_removed_count") or 0)
        cache_deferred_count = int(result.get("cache_deferred_count") or 0)
        cache_scanned_count = int(result.get("cache_scanned_count") or 0)
        cache_stat_count = int(result.get("cache_stat_count") or 0)
        cache_dirty_path_count = int(result.get("cache_dirty_path_count") or 0)
        restored_selection = True

        if error:
            message = f"Project tree refresh failed ({reason}, {scan_scope}, {elapsed:.2f}s): {error}"
            report_to_lower_tab("Messages", message)
            window.setProperty("last_project_refresh_message", message)
            window.setProperty("last_project_refresh_error", error)
            window.setProperty("last_project_refresh_seconds", elapsed)
            pending = refresh_state.get("pending")
            if pending is not None:
                refresh_state["pending"] = None
                refresh_tree(
                    full_rescan=bool(pending.get("full_rescan")),
                    select_after=pending.get("select_after"),
                    dirty_paths=pending.get("dirty_paths", ()),
                )
            return

        previous_signature = tuple(window.property("last_project_tree_signature") or ())
        skip_rebuild = (
            signature == previous_signature
            and not select_after
            and not full_rescan
        )
        watcher_update_seconds = 0.0
        if not skip_rebuild:
            tree.setUpdatesEnabled(False)
            previous_watcher_blocked = file_watcher.blockSignals(True)
            try:
                phase_started = perf_counter()
                populate_project_tree(
                    tree,
                    project_root=project_root,
                    root_node=result.get("root_node"),
                    show_all=show_all,
                    ui_config=result.get("ui_config"),
                    scan_scope=scan_scope,
                )
                timings["tree_clear_create_update"] = perf_counter() - phase_started
                if expanded and _should_restore_project_tree_state(item_count, full_rescan=full_rescan):
                    phase_started = perf_counter()
                    restore_expanded_relative_paths(tree, expanded)
                    timings["expansion_restore"] = perf_counter() - phase_started
                else:
                    timings["expansion_restore"] = 0.0
                wanted_selection = select_after or selected
                if wanted_selection and _should_restore_project_tree_state(item_count, full_rescan=full_rescan):
                    phase_started = perf_counter()
                    restored_selection = select_relative_path(tree, wanted_selection)
                    timings["selection_restore"] = perf_counter() - phase_started
                else:
                    restored_selection = not bool(wanted_selection)
                    timings["selection_restore"] = 0.0
                if _auto_refresh_enabled():
                    phase_started = perf_counter()
                    _refresh_project_file_watcher()
                    watcher_update_seconds = perf_counter() - phase_started
                else:
                    _clear_project_file_watcher()
            finally:
                file_watcher.blockSignals(previous_watcher_blocked)
                tree.setUpdatesEnabled(True)
        else:
            timings["tree_clear_create_update"] = 0.0
            timings["expansion_restore"] = 0.0
            timings["selection_restore"] = 0.0
            restored_selection = True
        timings["watcher_update"] = watcher_update_seconds
        timings["total"] = perf_counter() - total_started
        window.setProperty("last_project_tree_signature", signature)
        window.setProperty("last_project_tree_item_count", item_count)

        message = (
            f"Project tree refreshed ({reason}, {scan_scope}, "
            f"{item_count} items, changed={cache_changed_count}, added={cache_added_count}, "
            f"removed={cache_removed_count}, reused={cache_reused_count}, "
            f"deferred={cache_deferred_count}, {timings['total']:.2f}s)"
        )
        message += f"; cache={cache_refresh_scope}, scanned={cache_scanned_count}, dirty={cache_dirty_path_count}"
        if skip_rebuild:
            message += "; no tree changes"
        if (select_after or selected) and not restored_selection:
            message += "; selection not restored"
        if timings["total"] > 2.0 and not full_rescan:
            message += "; refresh was slower than expected"
        timing_text = _format_refresh_timings(timings)
        if timing_text:
            message += f"\nTimings: {timing_text}"
        report_to_lower_tab("Messages", message)
        window.setProperty("last_project_refresh_message", message)
        window.setProperty("last_project_refresh_error", "")
        window.setProperty("last_project_refresh_selected_restored", restored_selection)
        window.setProperty("last_project_refresh_seconds", timings["total"])
        window.setProperty("last_project_refresh_worker_seconds", elapsed)
        window.setProperty("last_project_refresh_scope", scan_scope)
        window.setProperty("last_project_refresh_cache_scope", cache_refresh_scope)
        window.setProperty("last_project_refresh_changed_count", cache_changed_count)
        window.setProperty("last_project_refresh_reused_count", cache_reused_count)
        window.setProperty("last_project_refresh_added_count", cache_added_count)
        window.setProperty("last_project_refresh_removed_count", cache_removed_count)
        window.setProperty("last_project_refresh_deferred_count", cache_deferred_count)
        window.setProperty("last_project_refresh_scanned_count", cache_scanned_count)
        window.setProperty("last_project_refresh_stat_count", cache_stat_count)
        window.setProperty("last_project_refresh_dirty_path_count", cache_dirty_path_count)
        window.setProperty("last_project_refresh_full_rescan", full_rescan)
        window.setProperty("last_project_refresh_timings", timing_text)
        window.setProperty("last_project_refresh_skipped_rebuild", skip_rebuild)

        pending = refresh_state.get("pending")
        if pending is not None:
            refresh_state["pending"] = None
            refresh_tree(
                full_rescan=bool(pending.get("full_rescan")),
                select_after=pending.get("select_after"),
                dirty_paths=pending.get("dirty_paths", ()),
            )

    def refresh_tree(
        *,
        full_rescan: bool = False,
        select_after: str | Path | None = None,
        dirty_paths: Iterable[str | Path] = (),
    ) -> None:
        nonlocal show_all

        show_all = bool(tree.property("show_all_project_files"))
        reason = str(window.property("last_project_refresh_reason") or "manual")
        scan_scope = _current_project_tree_scan_scope(full_rescan=full_rescan)
        dirty_path_tuple = tuple(str(Path(path)) for path in dirty_paths)
        last_item_count = int(window.property("last_project_tree_item_count") or 0)
        preserve_state = _should_restore_project_tree_state(
            last_item_count,
            full_rescan=full_rescan,
        )
        selected = node_relative_path_from_item(project_tree_current_item(tree)) if preserve_state else None
        selected_text = "" if selected is None else selected.as_posix()
        select_after_text = "" if select_after is None else Path(select_after).as_posix()
        if refresh_state.get("running"):
            refresh_state["pending"] = {
                "full_rescan": full_rescan,
                "select_after": select_after_text,
                "dirty_paths": dirty_path_tuple,
            }
            report_to_lower_tab("Messages", f"Project refresh queued ({reason}, {scan_scope}).")
            return

        expanded = expanded_relative_paths(tree) if preserve_state else ()
        root = Path(project_root or Path.cwd()).resolve()
        refresh_state["running"] = True
        window.setProperty("project_tree_refresh_running", True)
        window.setProperty("last_project_refresh_scope", scan_scope)
        window.setProperty("last_project_refresh_full_rescan", full_rescan)
        report_to_lower_tab(
            "Messages",
            "Full project rescan started in background; this may be heavier."
            if full_rescan or show_all
            else f"Refreshing visible project tree ({scan_scope}) in background...",
        )
        refresh_started = perf_counter()
        worker = RefreshRunnable(
            root=root,
            cache=artifact_cache,
            reason=reason,
            expanded=expanded,
            selected=selected_text,
            select_after=select_after_text,
            show_all_files=show_all,
            scan_scope=scan_scope,
            full_rescan=full_rescan,
            dirty_paths=dirty_path_tuple,
            refresh_started=refresh_started,
        )
        worker.signals.completed.connect(refresh_bridge.handle_completed)
        active_refresh_workers.append(worker)
        thread_pool.start(worker)

    def _current_project_tree_scan_scope(*, full_rescan: bool) -> str:
        if full_rescan or show_all:
            return "full"
        return (
            "advanced"
            if str(window.property("active_workbench_mode") or "standard") == "advanced"
            else "standard"
        )

    def _auto_refresh_enabled() -> bool:
        return bool(window.property("project_tree_auto_refresh_enabled"))

    def _should_restore_project_tree_state(item_count: int, *, full_rescan: bool) -> bool:
        if full_rescan:
            return False
        if item_count <= 0:
            return True
        return item_count <= 600

    def _clear_project_file_watcher() -> None:
        existing = tuple(file_watcher.directories()) + tuple(file_watcher.files())
        if existing:
            file_watcher.removePaths(list(existing))
        window.setProperty("project_tree_watched_directory_count", 0)

    def _format_refresh_timings(timings: dict[str, float]) -> str:
        ordered = (
            "registry_scan",
            "cache_filesystem_scan",
            "cache_classification_update",
            "cache_cache_prune",
            "tree_plan_build",
            "tree_clear_create_update",
            "expansion_restore",
            "selection_restore",
            "watcher_update",
            "total",
        )
        parts = []
        for key in ordered:
            value = timings.get(key)
            if value is not None:
                parts.append(f"{key}={value:.3f}s")
        return ", ".join(parts)

    def request_debounced_refresh(reason: str, dirty_path: str | Path | None = None) -> None:
        if dirty_path is not None:
            dirty_project_paths.add(str(dirty_path))
            window.setProperty("last_project_refresh_dirty_path_count", len(dirty_project_paths))
        if not _auto_refresh_enabled():
            window.setProperty("last_project_refresh_reason", reason)
            window.setProperty("last_project_refresh_skipped_reason", "auto_refresh_disabled")
            window.statusBar().showMessage("Auto-refresh is disabled; use Refresh Visible Project.")
            return
        window.setProperty("last_project_refresh_reason", reason)
        if not refresh_timer.isActive():
            report_to_lower_tab("Messages", f"Project refresh scheduled ({reason}).")
        refresh_timer.start()

    def run_debounced_refresh() -> None:
        pending_dirty_paths = tuple(dirty_project_paths)
        dirty_project_paths.clear()
        refresh_tree(full_rescan=False, dirty_paths=pending_dirty_paths)

    def _refresh_project_file_watcher() -> None:
        existing = tuple(file_watcher.directories()) + tuple(file_watcher.files())
        if existing:
            file_watcher.removePaths(list(existing))
        watch_paths = _project_tree_watch_directories(tree, project_root=project_root)
        if watch_paths:
            file_watcher.addPaths(list(watch_paths))
        window.setProperty("project_tree_watched_directory_count", len(file_watcher.directories()))

    refresh_timer.timeout.connect(run_debounced_refresh)
    file_watcher.directoryChanged.connect(lambda path: request_debounced_refresh("filesystem", dirty_path=path))

    auto_refresh_action = actions.get("auto_refresh_project")
    if auto_refresh_action is not None:
        auto_refresh_action.setChecked(False)

        def on_auto_refresh_toggled(enabled: bool) -> None:
            window.setProperty("project_tree_auto_refresh_enabled", bool(enabled))
            if enabled:
                _refresh_project_file_watcher()
                report_to_lower_tab(
                    "Messages",
                    "Auto-refresh enabled with conservative watched directories.",
                )
            else:
                _clear_project_file_watcher()
                report_to_lower_tab(
                    "Messages",
                    "Auto-refresh disabled. Use Refresh Visible Project for external filesystem changes.",
                )

        auto_refresh_action.toggled.connect(on_auto_refresh_toggled)

    def set_show_all(value: bool) -> None:
        nonlocal show_all
        show_all = value
        tree.setProperty("show_all_project_files", show_all)
        tree.setProperty("workbench_ui_filter_mode", _current_project_tree_scan_scope(full_rescan=False))
        refresh_tree(full_rescan=False)

    def on_copy_path(path: Path) -> None:
        QApplication.clipboard().setText(copy_path_text(path))
        report_to_lower_tab("Messages", f"Copied path: {path}")

    def on_reveal(path: Path) -> None:
        request = build_reveal_in_file_manager_request(path)
        result = launch_file_manager_request(request)
        window.setProperty("last_file_manager_request_argv", result.argv)
        window.setProperty("last_file_manager_launch_success", result.ok)
        report_to_lower_tab("Messages", result.message)

    def on_rename(path: Path) -> None:
        new_name, ok = QInputDialog.getText(tree, "Rename File", "New file name:", text=path.name)
        if not ok:
            report_to_lower_tab("Messages", f"Rename cancelled: {path.name}")
            return
        result = rename_file(path, new_name)
        window.setProperty("last_file_rename_ok", result.ok)
        window.setProperty("last_file_rename_target", "" if result.target_path is None else str(result.target_path))
        report_to_lower_tab("Messages", result.message)
        if result.ok:
            if result.target_path is not None:
                try:
                    relative = result.target_path.relative_to(Path(project_root or Path.cwd()))
                except ValueError:
                    relative = result.target_path
            else:
                relative = None
            window.setProperty("last_project_refresh_reason", "rename")
            refresh_tree(
                full_rescan=False,
                select_after=relative,
                dirty_paths=(path.parent, result.target_path.parent if result.target_path is not None else path.parent),
            )

    def on_delete(path: Path) -> None:
        if not path.exists():
            report_to_lower_tab("Messages", f"Delete skipped; file is already missing: {path}")
            window.setProperty("last_project_refresh_reason", "missing_delete_target")
            refresh_tree(full_rescan=False, dirty_paths=(path.parent,))
            return
        if path.is_dir():
            report_to_lower_tab("Messages", f"Folder deletion is not enabled from the Workbench: {path}")
            return
        workspace_plan = plan_workspace_opening(
            path,
            project_root=project_root,
            allow_unknown_python_edit=active_mode_allows_python_edit(),
        )
        source_plan = workspace_plan.source_opening
        generated_or_protected = source_plan.read_only_recommended or str(
            source_plan.artifact_kind.value
        ).startswith("generated")
        box = QMessageBox(tree)
        box.setIcon(
            QMessageBox.Icon.Warning
            if generated_or_protected
            else QMessageBox.Icon.Question
        )
        box.setWindowTitle("Delete generated/protected file?" if generated_or_protected else "Delete file?")
        box.setText("Delete this file from disk?")
        box.setInformativeText(
            f"Path: {path}\n"
            f"Type: {source_plan.artifact_kind.value}\n"
            f"Status: {source_plan.editor_plan.source_status.status.value}\n\n"
            "This operation cannot be undone."
        )
        if generated_or_protected:
            box.setDetailedText(
                "This artifact is read-only, generated, output, external, or otherwise protected "
                "by the Workbench source policy. Prefer opening its authoritative source or "
                "creating a detached copy before editing."
            )
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        box.setEscapeButton(QMessageBox.StandardButton.No)
        box.button(QMessageBox.StandardButton.Yes).setText("Delete File")
        box.button(QMessageBox.StandardButton.No).setText("Cancel")
        answer = box.exec()
        window.setProperty("last_delete_confirmation_protected", generated_or_protected)
        window.setProperty("last_delete_confirmation_path", str(path))
        if answer != QMessageBox.StandardButton.Yes:
            report_to_lower_tab("Messages", f"Delete cancelled: {path.name}")
            return
        result = delete_file(path)
        window.setProperty("last_file_delete_ok", result.ok)
        report_to_lower_tab("Messages", result.message)
        if result.ok:
            window.setProperty("last_project_refresh_reason", "delete")
            refresh_tree(full_rescan=False, dirty_paths=(path.parent,))

    def on_delete_selected() -> None:
        item = project_tree_current_item(tree)
        path = artifact_path_from_item(item)
        if path is None:
            report_to_lower_tab("Messages", "Delete is available for file artifacts only.")
            return
        on_delete(path)

    def on_detach_copy(path: Path, authoritative_source: Path | None = None) -> None:
        result = create_detached_copy(
            path,
            authoritative_source=authoritative_source,
        )
        window.setProperty("last_detached_copy_ok", result.ok)
        window.setProperty(
            "last_detached_copy_path",
            "" if result.detached_path is None else str(result.detached_path),
        )
        _set_lower_tab_text(inspector_tabs, "Messages", result.message)
        window.statusBar().showMessage(result.message)
        if result.ok and result.detached_path is not None:
            try:
                relative = result.detached_path.relative_to(Path(project_root or Path.cwd()))
            except ValueError:
                relative = result.detached_path
            window.setProperty("last_project_refresh_reason", "detach_copy")
            refresh_tree(
                full_rescan=False,
                select_after=relative,
                dirty_paths=(result.detached_path.parent,),
            )
            open_artifact_path(result.detached_path, explicit=True)

    def on_context_menu(point: Any) -> None:
        item = project_tree_item_at(tree, point)
        if item is None:
            return
        set_project_tree_current_item(tree, item)
        menu = QMenu(tree)
        path = artifact_path_from_item(item)
        if path is None:
            expand_action = menu.addAction("Expand")
            expand_action.setEnabled(
                project_tree_item_child_count(tree, item) > 0
                and not project_tree_item_is_expanded(tree, item)
            )
            expand_action.triggered.connect(
                lambda _checked=False, target=item: set_project_tree_item_expanded(tree, target, True)
            )
            collapse_action = menu.addAction("Collapse")
            collapse_action.setEnabled(
                project_tree_item_child_count(tree, item) > 0
                and project_tree_item_is_expanded(tree, item)
            )
            collapse_action.triggered.connect(
                lambda _checked=False, target=item: set_project_tree_item_expanded(tree, target, False)
            )
            expand_all_action = menu.addAction("Expand all below")
            expand_all_action.triggered.connect(
                lambda _checked=False, target=item: set_project_tree_item_expanded_recursive(tree, target, True)
            )
            collapse_all_action = menu.addAction("Collapse all below")
            collapse_all_action.triggered.connect(
                lambda _checked=False, target=item: set_project_tree_item_expanded_recursive(tree, target, False)
            )
            menu.addSeparator()
            refresh_action = menu.addAction("Refresh")
            refresh_action.triggered.connect(
                lambda _checked=False: (
                    window.setProperty("last_project_refresh_reason", "context_menu"),
                    refresh_tree(full_rescan=False),
                )
            )
            if node_kind_from_item(item) == NODE_KIND_PROJECT:
                filter_action = menu.addAction("Show All Project Files" if not show_all else "Use Standard Filter")
                filter_action.setToolTip(
                    "Toggle between the standard Workbench filter and all project files."
                )
                filter_action.triggered.connect(lambda _checked=False: set_show_all(not show_all))
        else:
            workspace_plan = plan_workspace_opening(
                path,
                project_root=project_root,
                allow_unknown_python_edit=active_mode_allows_python_edit(),
            )
            source_plan = workspace_plan.source_opening
            kind = source_plan.artifact_kind
            policy = action_policy_from_opening(workspace_plan)
            apply_action_policy(policy)
            added_labels: set[str] = set()
            open_label = _context_open_label(workspace_plan.target, kind, source_plan.editor_plan.editable)
            open_action = menu.addAction(open_label)
            open_action.setEnabled(policy.can_open)
            open_action.setToolTip(action_enabled_tooltip(open_label, enabled=policy.can_open, policy=policy))
            added_labels.add(open_label)
            open_action.triggered.connect(
                lambda _checked=False, target=item: open_artifact_item(target, explicit=True)
            )
            _add_context_workflow_actions(menu, kind=kind, policy=policy, actions=actions)
            if policy.can_open_authoritative_source and source_plan.authoritative_source_path is not None:
                source_action = menu.addAction("Open authoritative source")
                source_action.setToolTip(
                    action_enabled_tooltip(
                        "Open authoritative source",
                        enabled=policy.can_open_authoritative_source,
                        policy=policy,
                    )
                )
                source_action.triggered.connect(
                    lambda _checked=False, source=source_plan.authoritative_source_path: open_artifact_path(
                        source,
                        explicit=True,
                    )
                )
            detach_action = menu.addAction("Detach Copy")
            added_labels.add("Detach Copy")
            active_mode = str(window.property("active_workbench_mode") or "standard")
            detach_enabled = effective_can_detach(policy, active_mode)
            detach_action.setEnabled(detach_enabled)
            detach_action.setToolTip(detach_action_tooltip(policy, active_mode))
            detach_action.setStatusTip(detach_action.toolTip())
            window.setProperty("last_context_menu_detach_enabled", detach_enabled)
            window.setProperty("last_context_menu_detach_tooltip", detach_action.toolTip())
            detach_action.triggered.connect(
                lambda _checked=False, target_path=path, source=source_plan.authoritative_source_path: on_detach_copy(
                    target_path,
                    source,
                )
            )
            if policy.can_open_in_experiment:
                label = "Open in Experiment Workspace"
                if workspace_plan.target is not WorkspaceTarget.EXPERIMENT and label not in added_labels:
                    force_experiment_action = menu.addAction(label)
                    force_experiment_action.setToolTip(
                        action_enabled_tooltip(label, enabled=policy.can_open_in_experiment, policy=policy)
                    )
                    added_labels.add(label)
                    force_experiment_action.triggered.connect(
                        lambda _checked=False, target_path=path: open_artifact_path(
                            target_path,
                            explicit=True,
                            force_target=WorkspaceTarget.EXPERIMENT,
                        )
                    )
            if policy.can_open_in_model:
                label = "Open in Model Workspace"
                if workspace_plan.target is not WorkspaceTarget.MODEL and label not in added_labels:
                    force_model_action = menu.addAction(label)
                    force_model_action.setToolTip(
                        action_enabled_tooltip(label, enabled=policy.can_open_in_model, policy=policy)
                    )
                    added_labels.add(label)
                    force_model_action.triggered.connect(
                        lambda _checked=False, target_path=path: open_artifact_path(
                            target_path,
                            explicit=True,
                            force_target=WorkspaceTarget.MODEL,
                        )
                    )
            menu.addSeparator()
            copy_action = menu.addAction("Copy Path")
            copy_action.setEnabled(policy.can_copy_path)
            copy_action.setToolTip(action_enabled_tooltip("Copy Path", enabled=policy.can_copy_path, policy=policy))
            copy_action.triggered.connect(lambda _checked=False, target_path=path: on_copy_path(target_path))
            reveal_action = menu.addAction("Reveal in File Explorer")
            reveal_action.setEnabled(policy.can_reveal)
            reveal_action.setToolTip(
                action_enabled_tooltip("Reveal in File Explorer", enabled=policy.can_reveal, policy=policy)
            )
            reveal_action.triggered.connect(lambda _checked=False, target_path=path: on_reveal(target_path))
            rename_action = menu.addAction("Rename File")
            rename_action.setEnabled(policy.can_rename)
            rename_action.setToolTip(action_enabled_tooltip("Rename File", enabled=policy.can_rename, policy=policy))
            rename_action.triggered.connect(lambda _checked=False, target_path=path: on_rename(target_path))
            delete_action = menu.addAction("Delete File")
            delete_action.setEnabled(policy.can_delete)
            delete_action.setToolTip(
                action_enabled_tooltip("Delete File", enabled=policy.can_delete, policy=policy)
            )
            delete_action.triggered.connect(lambda _checked=False, target_path=path: on_delete(target_path))
            refresh_action = menu.addAction("Refresh Project")
            refresh_action.setEnabled(policy.can_refresh)
            refresh_action.triggered.connect(
                lambda _checked=False: (
                    window.setProperty("last_project_refresh_reason", "context_menu"),
                    refresh_tree(full_rescan=False),
                )
            )
            external_action = menu.addAction("Open externally")
            external_action.setEnabled(policy.can_open_external)
            external_action.setToolTip(
                action_enabled_tooltip(
                    "Open externally",
                    enabled=policy.can_open_external,
                    policy=policy,
                )
            )
            external_action.triggered.connect(on_open_external)
            window.setProperty("last_context_menu_default_target", source_plan.default_target.value)
            window.setProperty("last_context_menu_workspace_target", workspace_plan.target.value)
            window.setProperty("last_context_menu_action_policy", policy.diagnostic)
        menu.exec(tree.viewport().mapToGlobal(point))

    def on_open_external() -> None:
        path = selected_path()
        if path is None:
            return
        request, result = launch_external_editor_artifact(
            path,
            settings=settings,
            project_root=project_root,
        )
        warning = " Read-only/source-protected artifact." if request.read_only_recommended else ""
        window.setProperty("last_external_editor_request_argv", result.argv)
        window.setProperty("last_external_editor_launch_success", result.ok)
        window.setProperty("last_external_editor_launch_message", result.message)
        window.setProperty("last_external_editor_read_only_recommended", request.read_only_recommended)
        window.setProperty(
            "last_external_editor_source_path",
            "" if request.source_status.source_path is None else str(request.source_status.source_path),
        )
        message = result.message + warning
        _set_lower_tab_text(inspector_tabs, "Messages", message)
        window.statusBar().showMessage(message)

    def reopen_selected() -> None:
        path = selected_path()
        if path is not None:
            open_artifact_path(path, explicit=True)

    window._open_workbench_artifact_path = open_artifact_path
    window._refresh_project_tree = refresh_tree
    window._request_project_tree_refresh = request_debounced_refresh

    selection_model = tree.selectionModel()
    if selection_model is not None:
        selection_model.currentChanged.connect(on_current_item_changed)
    tree.doubleClicked.connect(on_item_double_clicked)

    for key in ("Return", "Enter"):
        open_selected = QShortcut(QKeySequence(key), tree)
        open_selected.setContext(Qt.ShortcutContext.WidgetShortcut)
        open_selected.activated.connect(lambda: on_item_double_clicked(tree.currentIndex()))
    tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    tree.customContextMenuRequested.connect(on_context_menu)
    delete_shortcut = QShortcut(QKeySequence("Del"), tree)
    delete_shortcut.setObjectName("project_tree_delete_shortcut")
    delete_shortcut.activated.connect(on_delete_selected)
    window._project_tree_delete_shortcut = delete_shortcut
    tree.setProperty("delete_shortcut_enabled", True)
    refresh_project_action = actions.get("refresh_project")
    if refresh_project_action is not None:
        refresh_project_action.triggered.connect(
            lambda _checked=False: (
                window.setProperty("last_project_refresh_reason", "manual"),
                refresh_tree(full_rescan=False),
            )
        )
    full_rescan_action = actions.get("full_rescan_project")
    if full_rescan_action is not None:
        full_rescan_action.triggered.connect(
            lambda _checked=False: (
                window.setProperty("last_project_refresh_reason", "full_rescan"),
                refresh_tree(full_rescan=True),
            )
        )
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
    _clear_project_file_watcher()


def _connect_layout_actions(
    *,
    actions: dict[str, Any],
    window: Any,
    root_splitter: Any,
    center_splitter: Any,
    workspace_splitter: Any,
    project_info_splitter: Any,
    project_panel: Any,
    monitor_panel: Any,
    lower_tabs: Any,
    tools_dock: Any,
    project_tree: Any,
) -> None:
    panel_toggles = {
        "view_project_tree": lambda checked=False: _set_project_panel_visible(window, bool(checked)),
        "view_monitor": lambda checked=False: _set_monitor_panel_visible(window, bool(checked)),
        "view_source_inspector": lambda checked=False: _set_lower_panel_visible(window, bool(checked)),
    }
    for key, callback in panel_toggles.items():
        action = actions.get(key)
        if action is not None:
            action.triggered.connect(callback)

    workspace_toggles = {
        "view_experiment_workspace": getattr(window, "_experiment_workspace_widget", None),
        "view_model_workspace": getattr(window, "_model_workspace_widget", None),
    }
    for key, widget in workspace_toggles.items():
        action = actions.get(key)
        if action is not None and widget is not None:
            action.triggered.connect(lambda checked=False, target=widget: target.setVisible(checked))

    tools_action = actions.get("view_tools")
    if tools_action is not None:
        tools_action.setChecked(False)
        tools_action.triggered.connect(lambda checked=False: tools_dock.setVisible(checked))
        tools_dock.visibilityChanged.connect(tools_action.setChecked)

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
            lambda _checked=False: _maximize_monitor(window, root_splitter)
        )
    restore_workspace_action = actions.get("restore_workspace_layout")
    if restore_workspace_action is not None:
        restore_workspace_action.triggered.connect(
            lambda _checked=False: _apply_default_layout(window)
        )
    document_tab_action = actions.get("document_mode_tabbed")
    if document_tab_action is not None:
        document_tab_action.triggered.connect(
            lambda _checked=False: _apply_document_presentation_mode(window, "tabs")
        )
    document_subwindow_action = actions.get("document_mode_subwindows")
    if document_subwindow_action is not None:
        document_subwindow_action.triggered.connect(
            lambda _checked=False: _apply_document_presentation_mode(window, "subwindows")
        )
        document_subwindow_action.setToolTip(
            "Use real internal subwindows inside each workspace document area."
        )
        document_subwindow_action.setStatusTip(document_subwindow_action.toolTip())
    _apply_document_presentation_mode(window, str(window.property("document_presentation_mode") or "tabs"))
    _install_status_layout_controls(window)

    reset_action = actions.get("reset_layout")
    if reset_action is not None:
        reset_action.triggered.connect(
            lambda _checked=False: _reset_window_layout(
                window=window,
                root_splitter=root_splitter,
                center_splitter=center_splitter,
                workspace_splitter=workspace_splitter,
                project_info_splitter=project_info_splitter,
                project_tree=project_tree,
                tools_dock=tools_dock,
            )
        )
    from PySide6.QtWidgets import QPushButton, QToolButton

    quick_bindings = {
        "quick_toggle_project_tree": lambda checked=False: _set_project_panel_visible(window, bool(checked)),
        "quick_toggle_lower_panel": lambda checked=False: _set_lower_panel_visible(window, bool(checked)),
        "quick_toggle_monitor": lambda checked=False: _set_monitor_panel_visible(window, bool(checked)),
    }
    for object_name, callback in quick_bindings.items():
        button = _find_panel_control_button(window, object_name, button_class=QToolButton)
        if button is not None:
            button.clicked.connect(callback)

    for object_name in (
        "experiment_document_mode_tabs",
        "experiment_document_mode_subwindows",
        "model_document_mode_tabs",
        "model_document_mode_subwindows",
        "monitor_document_mode_tabs",
        "monitor_document_mode_subwindows",
    ):
        button = window.findChild(QPushButton, object_name)
        if button is not None:
            button.clicked.connect(lambda _checked=False: _sync_document_mode_action_state(window))

    button_bindings = {
        "experiment_workspace_maximize": lambda: _maximize_experiment_workspace(
            window,
            workspace_splitter,
        ),
        "model_workspace_maximize": lambda: _maximize_model_workspace(
            window,
            workspace_splitter,
        ),
        "monitor_workspace_maximize": lambda: _maximize_monitor(window, root_splitter),
        "experiment_workspace_restore": lambda: _restore_experiment_model_workspaces(
            window,
            workspace_splitter,
        ),
        "model_workspace_restore": lambda: _restore_experiment_model_workspaces(
            window,
            workspace_splitter,
        ),
        "monitor_workspace_restore": lambda: _restore_monitor_panel(window, root_splitter),
    }
    for object_name, callback in button_bindings.items():
        button = window.findChild(QPushButton, object_name)
        if button is not None:
            button.clicked.connect(lambda _checked=False, cb=callback: cb())


def _install_status_layout_controls(window: Any) -> None:
    from PySide6.QtWidgets import QPushButton

    status_bar = window.statusBar()
    if window.findChild(QPushButton, "global_restore_workspace_layout") is None:
        restore = QPushButton("Restore Layout")
        restore.setObjectName("global_restore_workspace_layout")
        restore.setToolTip("Restore the full default workspace layout.")
        restore.clicked.connect(lambda _checked=False: _apply_default_layout(window))
        status_bar.addPermanentWidget(restore)
    if window.findChild(QPushButton, "lower_panel_minimize_restore") is None:
        lower = QPushButton("Lower")
        lower.setObjectName("lower_panel_minimize_restore")
        lower.setCheckable(True)
        lower.setChecked(True)
        lower.setToolTip("Minimize the lower central panel.")
        lower.clicked.connect(lambda checked=False: _set_lower_panel_visible(window, bool(checked)))
        status_bar.addPermanentWidget(lower)


def _connect_mode_selector(
    *,
    window: Any,
    selector: Any,
    banner: Any,
    actions: dict[str, Any],
) -> None:
    from .modes import WorkbenchMode

    def apply_mode(value: str) -> None:
        mode = WorkbenchMode.parse(value)
        window.setProperty("active_workbench_mode", mode.value)
        window.setProperty(
            "standard_advanced_mode_policy",
            (
                "standard: declarative source focus; advanced: exposes Python, notebooks, "
                "builder/external/deferred inspection actions while preserving generated-artifact protection"
            ),
        )
        banner.setText(mode.value.upper())
        banner.setProperty("workbench_mode", mode.value)
        if hasattr(banner, "style"):
            banner.style().unpolish(banner)
            banner.style().polish(banner)
        banner.setToolTip(
            "Standard mode protects generated artifacts and emphasizes DSL workflows."
            if mode is WorkbenchMode.STANDARD
            else "Advanced mode exposes builder, Python, notebook, and detach workflows."
        )
        _apply_mode_action_visibility(
            window=window,
            actions=actions,
            advanced=mode is WorkbenchMode.ADVANCED,
        )
        refresher = getattr(window, "_refresh_project_tree", None)
        if callable(refresher):
            window.setProperty("last_project_refresh_reason", "mode_change")
            refresher(full_rescan=False)
        window.statusBar().showMessage(f"{mode.value} mode")

    selector.currentTextChanged.connect(apply_mode)
    apply_mode(selector.currentText())


def _apply_mode_action_visibility(
    *,
    window: Any,
    actions: dict[str, Any],
    advanced: bool,
) -> None:
    """Keep Standard focused and show deferred advanced surfaces only in Advanced."""

    from PySide6.QtGui import QAction

    advanced_only = {
        "open_builder_json",
        "validate_builder",
        "generate_builder_script",
        "generate_builder_notebook",
        "open_modelica_fmu_artifact",
        "open_in_omedit",
        "preflight_modelica_fmu",
        "document_mode_subwindows",
        "view_tools",
    }
    for key in advanced_only:
        action = actions.get(key)
        if action is not None:
            action.setVisible(advanced)
    for menu_object_name in ("menu_builder", "menu_external"):
        menu_action = window.findChild(QAction, menu_object_name)
        if menu_action is not None:
            menu_action.setVisible(advanced)
    subwindow_action = actions.get("document_mode_subwindows")
    if subwindow_action is not None:
        subwindow_action.setEnabled(advanced)
        subwindow_action.setToolTip(
            "Use real internal subwindows inside each workspace document area."
            if advanced
            else "Hidden in Standard mode; tab mode is the implemented document mode."
        )
        subwindow_action.setStatusTip(subwindow_action.toolTip())
    builder_action = actions.get("open_builder_json")
    if builder_action is not None:
        builder_action.setToolTip(
            "Hidden in Standard mode; Advanced mode exposes builder JSON workflows."
            if not advanced
            else "Open the active simulationbuilder JSON source when one is active."
        )
    _set_source_execution_controls_for_mode(window, advanced=advanced)


def _set_source_execution_controls_for_mode(window: Any, *, advanced: bool) -> None:
    """Toggle Advanced-only controls on open documents: execution and generated detach."""

    from PySide6.QtWidgets import QWidget

    from .widgets.source_editor import (
        set_generated_detach_enabled,
        set_source_execution_controls_enabled,
    )

    mode = str(window.property("active_workbench_mode") or "standard")
    for widget in window.findChildren(QWidget, "source_editor"):
        set_source_execution_controls_enabled(widget, advanced)
        set_generated_detach_enabled(widget, mode)


def _connect_workspace_focus_actions(*, window: Any, actions: dict[str, Any]) -> None:
    from PySide6.QtWidgets import QLabel, QTabWidget

    from .widgets.workspace_documents import document_host_for_tabs

    def on_active_document(current: Any, active_target: str) -> None:
        if current is None or current.property("placeholder_tab"):
            return
        path_text = current.property("source_path") or ""
        kind_text = current.property("artifact_kind") or ""
        status_text = current.property("source_status") or ""
        if not path_text:
            return
        policy = plan_artifact_action_policy(
            node_kind="artifact",
            artifact_kind=kind_text,
            source_status=status_text,
            workspace_target=active_target,
            path=path_text,
            read_only_recommended=not bool(current.property("editable_source")),
        )
        open_external_action = actions.get("open_external")
        if open_external_action is not None:
            open_external_action.setEnabled(policy.can_open_external)
            open_external_action.setData(path_text)
            open_external_action.setToolTip(
                action_enabled_tooltip("Open externally", enabled=policy.can_open_external, policy=policy)
            )
            open_external_action.setStatusTip(open_external_action.toolTip())
        for key, enabled in {
            "open_active_experiment_source": policy.workspace_target == "experiment" and policy.can_open,
            "validate_experiment_spec": policy.can_validate_experiment,
            "bind_lower_experiment": policy.can_bind_lower_experiment,
            "execute_experiment": policy.can_execute_experiment,
            "generate_runner": policy.can_generate_runner,
            "generate_notebook": policy.can_generate_notebook,
            "open_active_model_source": policy.workspace_target == "model" and policy.can_open,
            "validate_model_spec": policy.can_validate_model,
            "lower_model_spec": policy.can_lower_model,
            "generate_python_model": policy.can_generate_python_model,
            "open_generated_model_module": policy.can_open_generated_model_module,
            "open_builder_json": policy.can_open_builder_json,
            "show_diagnostics": policy.can_show_diagnostics,
            "show_datasets": policy.can_show_monitor_datasets,
            "show_metrics": policy.can_show_monitor_metrics,
            "show_summaries": policy.can_show_monitor_summaries,
            "open_modelica_fmu_artifact": policy.can_open_external_runtime_artifact,
        }.items():
            action = actions.get(key)
            if action is not None:
                action.setEnabled(bool(enabled))
                action.setToolTip(action_enabled_tooltip(action.text(), enabled=bool(enabled), policy=policy))
                action.setStatusTip(action.toolTip())
        window.setProperty("active_workspace_target", active_target)
        window.setProperty("active_artifact_kind", kind_text)
        window.setProperty("active_artifact_path", path_text)
        window.setProperty("active_action_policy_diagnostic", policy.diagnostic)
        indicator = window.findChild(QLabel, "workbench_source_status_indicator")
        if indicator is not None:
            indicator.setText(_source_status_indicator_text(policy))
            indicator.setToolTip(policy.diagnostic or "No active source.")

    bindings = (
        ("experiment_document_tabs", "experiment"),
        ("model_document_tabs", "model"),
        ("monitor_document_tabs", "monitor"),
    )
    for object_name, target in bindings:
        tabs = window.findChild(QTabWidget, object_name)
        if tabs is None:
            continue
        host = document_host_for_tabs(tabs)
        if host is not None:
            host.on_active_document_changed(
                lambda current, active_target=target: on_active_document(current, active_target)
            )
            continue

        def on_changed(_index: int, active_tabs=tabs, active_target=target) -> None:
            on_active_document(active_tabs.currentWidget(), active_target)

        tabs.currentChanged.connect(on_changed)


def _connect_workspace_menu_actions(*, window: Any, actions: dict[str, Any]) -> None:
    from PySide6.QtWidgets import QPushButton

    bindings = {
        "validate_experiment_spec": "experiment_action_validate",
        "bind_lower_experiment": "experiment_action_bind_lower",
        "execute_experiment": "experiment_action_execute",
        "generate_runner": "experiment_action_generate_runner",
        "generate_notebook": "experiment_action_generate_notebook",
        "validate_model_spec": "model_action_validate",
        "lower_model_spec": "model_action_lower",
        "generate_python_model": "model_action_generate",
        "open_generated_model_module": "model_action_open_generated",
    }
    for action_key, button_name in bindings.items():
        action = actions.get(action_key)
        button = window.findChild(QPushButton, button_name)
        if action is not None and button is not None:
            action.triggered.connect(lambda _checked=False, target=button: target.click())


def _connect_workspace_diagnostic_forwarding(*, window: Any, lower_tabs: Any) -> None:
    from PySide6.QtWidgets import QLabel, QPushButton

    bindings = (
        ("experiment_action_validate", "experiment_workspace_diagnostics"),
        ("experiment_action_bind_lower", "experiment_workspace_diagnostics"),
        ("experiment_action_execute", "experiment_workspace_diagnostics"),
        ("experiment_action_generate_runner", "experiment_workspace_diagnostics"),
        ("experiment_action_generate_notebook", "experiment_workspace_diagnostics"),
        ("model_action_validate", "model_workspace_diagnostics"),
        ("model_action_lower", "model_workspace_diagnostics"),
        ("model_action_generate", "model_workspace_diagnostics"),
        ("model_action_open_generated", "model_workspace_diagnostics"),
    )

    def copy_diagnostics(label_name: str) -> None:
        label = window.findChild(QLabel, label_name)
        if label is None:
            return
        text = label.text()
        _set_lower_tab_text(lower_tabs, "Diagnostics", text)
        window.setProperty("last_diagnostics_message", text)

    for button_name, label_name in bindings:
        button = window.findChild(QPushButton, button_name)
        if button is not None:
            button.clicked.connect(lambda _checked=False, target=label_name: copy_diagnostics(target))


def _maximize_experiment_workspace(window: Any, workspace_splitter: Any) -> None:
    _focus_splitter_pane(workspace_splitter, 0)
    window.setProperty("last_workspace_layout_action", "maximize_experiment")
    window.statusBar().showMessage("Experiment workspace maximized")


def _maximize_model_workspace(window: Any, workspace_splitter: Any) -> None:
    _focus_splitter_pane(workspace_splitter, 1)
    window.setProperty("last_workspace_layout_action", "maximize_model")
    window.statusBar().showMessage("Model workspace maximized")


def _maximize_monitor(window: Any, root_splitter: Any) -> None:
    _focus_splitter_pane(root_splitter, 2)
    _sync_panel_visibility_controls(window)
    window.setProperty("last_workspace_layout_action", "maximize_monitor")
    window.statusBar().showMessage("Monitor panel enlarged")


def _restore_experiment_model_workspaces(window: Any, workspace_splitter: Any) -> None:
    _restore_focused_splitter(workspace_splitter, [520, 360])
    window.setProperty("last_workspace_layout_action", "restore_experiment_model")
    window.statusBar().showMessage("Experiment/Model workspaces restored")


def _active_document_focus(workspace: Any) -> Any:
    from PySide6.QtWidgets import QApplication

    host = getattr(workspace, "_document_host", None)
    document = host.active_document() if host is not None else None
    if document is not None:
        focus = QApplication.focusWidget()
        if focus is not None and (focus is document or document.isAncestorOf(focus)):
            return focus
        return document.focusWidget() or document
    return None


def _restore_monitor_panel(window: Any, root_splitter: Any) -> None:
    _restore_focused_splitter(root_splitter, [320, 760, 300])
    _sync_panel_visibility_controls(window)
    window.setProperty("last_workspace_layout_action", "restore_monitor")
    window.statusBar().showMessage("Monitor panel restored")


def _visible_splitter_panes(splitter):
    return [i for i in range(splitter.count()) if not splitter.widget(i).isHidden()]


def _focus_splitter_pane(splitter, index):
    visible = _visible_splitter_panes(splitter)
    if len(visible) > 1 and splitter.property("split_before_focus") is None:
        splitter.setProperty("split_before_focus", splitter.sizes())
        splitter.setProperty("visible_before_focus", visible)
    focus = _active_document_focus(splitter.widget(index))
    for i in range(splitter.count()):
        splitter.widget(i).setVisible(i == index)
    splitter.setSizes([int(i == index) for i in range(splitter.count())])
    if focus is not None and focus.isVisible() and focus.isEnabled():
        focus.setFocus()


def _restore_focused_splitter(splitter, defaults):
    visible = _visible_splitter_panes(splitter)
    focus = _active_document_focus(splitter.widget(visible[0])) if len(visible) == 1 else None
    previous = splitter.property("split_before_focus")
    previous_visible = splitter.property("visible_before_focus")
    for i in range(splitter.count()):
        splitter.widget(i).setVisible(previous_visible is None or i in previous_visible)
    splitter.setSizes(previous or defaults)
    splitter.setProperty("split_before_focus", None)
    splitter.setProperty("visible_before_focus", None)
    if focus is not None and focus.isVisible() and focus.isEnabled():
        focus.setFocus()


def _sync_panel_visibility_controls(window):
    from PySide6.QtWidgets import QSplitter, QTabWidget

    root = window.findChild(QSplitter, "workbench_root_splitter")
    lower = window.findChild(QTabWidget, "lower_right_tabs")
    for panel, suffix, quick_name in (
        (root.widget(0), "project_tree", "quick_toggle_project_tree"),
        (root.widget(2), "monitor", "quick_toggle_monitor"),
    ):
        if panel is not None:
            shown = not panel.isHidden()
            _set_action_checked(window, f"action_view_{suffix}", shown)
            _set_button_checked(window, quick_name, shown)
    if lower is not None:
        _sync_lower_panel_controls(window, not lower.isHidden())


def _reset_window_layout(
    *,
    window: Any,
    root_splitter: Any,
    center_splitter: Any,
    workspace_splitter: Any,
    project_info_splitter: Any,
    project_tree: Any,
    tools_dock: Any,
) -> None:
    from .widgets.project_tree import reset_project_tree_column_widths

    settings = _layout_settings()
    settings.remove("main_window")
    for widget in (
        root_splitter.widget(0),
        root_splitter.widget(1),
        root_splitter.widget(2),
        workspace_splitter.widget(0),
        workspace_splitter.widget(1),
        center_splitter.widget(1),
    ):
        if widget is not None:
            widget.show()
    tools_dock.hide()
    _apply_default_layout(window)
    reset_project_tree_column_widths(project_tree)
    window.statusBar().showMessage("Default Workbench layout restored")


def _apply_default_layout(window: Any) -> None:
    from PySide6.QtWidgets import QPushButton, QTabWidget

    from .widgets.project_tree import reset_project_tree_column_widths

    root = window.findChild(_qt_splitter_class(), "workbench_root_splitter")
    center = window.findChild(_qt_splitter_class(), "center_workspace_splitter")
    workspace = window.findChild(_qt_splitter_class(), "experiment_model_splitter")
    project_info = window.findChild(_qt_splitter_class(), "project_info_splitter")
    tree = window.findChild(_qt_tree_class(), "project_tree")
    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    if root is not None:
        root.setProperty("split_before_focus", None)
        root.setProperty("visible_before_focus", None)
        for index in range(root.count()):
            widget = root.widget(index)
            if widget is not None:
                widget.show()
        root.setSizes([320, 760, 280])
    if center is not None:
        for index in range(center.count()):
            widget = center.widget(index)
            if widget is not None:
                widget.show()
        center.setSizes([620, 150])
    if workspace is not None:
        workspace.setProperty("split_before_focus", None)
        workspace.setProperty("visible_before_focus", None)
        for index in range(workspace.count()):
            widget = workspace.widget(index)
            if widget is not None:
                widget.show()
        workspace.setSizes([360, 260])
    if project_info is not None:
        project_info.setSizes([620, 105])
    if tree is not None:
        reset_project_tree_column_widths(tree)
    if lower_tabs is not None:
        lower_tabs.setProperty("lower_panel_minimized", False)
    _set_action_checked(window, "action_view_project_tree", True)
    _set_button_checked(window, "quick_toggle_project_tree", True)
    _set_action_checked(window, "action_view_monitor", True)
    _set_button_checked(window, "quick_toggle_monitor", True)
    _set_action_checked(window, "action_view_source_inspector", True)
    _set_button_checked(window, "quick_toggle_lower_panel", True)
    lower_toggle = window.findChild(QPushButton, "lower_panel_minimize_restore")
    if lower_toggle is not None:
        lower_toggle.setChecked(True)
        lower_toggle.setText("Lower")
    window.setProperty("last_workspace_layout_action", "reset")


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
        "generated_notebook",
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
        "validate_experiment_spec": is_experiment and kind_value == "experiment_spec",
        "open_active_model_source": is_model,
        "validate_model_spec": is_model and kind_value == "model_spec",
        "lower_model_spec": is_model and kind_value == "model_spec",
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


def _source_status_indicator_text(policy: Any) -> str:
    if not getattr(policy, "is_artifact", False):
        return "No source"
    if bool(getattr(policy, "read_only_recommended", False)):
        return "Read-only/protected"
    status = str(getattr(policy, "source_status", "") or "")
    if status in {"source", "detached"}:
        return "Editable source"
    if status in {"generated", "stale_generated"}:
        return "Generated read-only"
    if status in {"output", "external_artifact"}:
        return "Inspect-only"
    return "Inspectable source"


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


def _add_context_workflow_actions(menu: Any, *, kind: Any, policy: Any, actions: dict[str, Any]) -> None:
    kind_value = getattr(kind, "value", str(kind))
    if kind_value == "experiment_spec":
        _add_context_proxy_action(menu, actions, "validate_experiment_spec", "Validate", policy.can_validate_experiment, policy)
        _add_context_proxy_action(menu, actions, "bind_lower_experiment", "Bind/Lower", policy.can_bind_lower_experiment, policy)
        _add_context_proxy_action(menu, actions, "execute_experiment", "Execute", policy.can_execute_experiment, policy)
        _add_context_proxy_action(menu, actions, "generate_runner", "Generate Runner", policy.can_generate_runner, policy)
    elif kind_value == "model_spec":
        _add_context_proxy_action(menu, actions, "validate_model_spec", "Validate", policy.can_validate_model, policy)
        _add_context_proxy_action(menu, actions, "lower_model_spec", "Lower", policy.can_lower_model, policy)
        _add_context_proxy_action(menu, actions, "generate_python_model", "Generate Model Module", policy.can_generate_python_model, policy)
        _add_context_proxy_action(menu, actions, "open_generated_model_module", "Open Generated Module", policy.can_open_generated_model_module, policy)
    elif kind_value == "simulation_builder":
        open_builder_action = menu.addAction("Open Builder JSON")
        global_action = actions.get("open_builder_json")
        open_builder_action.setEnabled(policy.can_open_builder_json and global_action is not None)
        open_builder_action.setToolTip(
            action_enabled_tooltip("Open Builder JSON", enabled=open_builder_action.isEnabled(), policy=policy)
        )
        if global_action is not None:
            open_builder_action.triggered.connect(lambda _checked=False, action=global_action: action.trigger())
        for label in ("Validate Builder", "Generate Script"):
            _add_disabled_context_action(menu, label, "Deferred: builder workflow action is not wired yet.")
    elif kind_value.startswith("generated"):
        _add_disabled_context_action(menu, "Show Provenance", "Provenance is shown in the inspector.")
        if kind_value == "generated_experiment_runner":
            _add_context_proxy_action(
                menu,
                actions,
                "generate_notebook",
                "Generate Notebook",
                policy.can_generate_notebook,
                policy,
            )


def _add_disabled_context_action(menu: Any, label: str, tooltip: str) -> Any:
    action = menu.addAction(label)
    action.setEnabled(False)
    action.setToolTip(tooltip)
    return action


def _add_context_proxy_action(
    menu: Any,
    actions: dict[str, Any],
    action_key: str,
    label: str,
    enabled: bool,
    policy: Any,
) -> Any:
    action = menu.addAction(label)
    global_action = actions.get(action_key)
    action.setEnabled(bool(enabled and global_action is not None))
    action.setToolTip(action_enabled_tooltip(label, enabled=action.isEnabled(), policy=policy))
    if global_action is not None:
        action.triggered.connect(lambda _checked=False, target=global_action: target.trigger())
    return action


def _project_tree_watch_directories(
    tree: Any,
    *,
    project_root: str | Path | None,
    max_dirs: int = 512,
) -> tuple[str, ...]:
    """Return a conservative directory set for optional filesystem watching."""

    root = Path(project_root or Path.cwd()).resolve()
    candidates = (
        root,
        root / "experiments",
        root / "models" / "models_py",
        root / ".pyxcybsim",
    )
    directories = []
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path.absolute()
        if resolved.exists() and resolved.is_dir():
            directories.append(resolved)
        if len(directories) >= max_dirs:
            break
    return tuple(str(path) for path in directories)


def _workspace_document_modes(window: Any) -> tuple[str, ...]:
    modes: list[str] = []
    for object_name in ("experiment_workspace", "model_workspace", "monitor_workspace"):
        workspace = window.findChild(_qt_widget_class(), object_name)
        if workspace is not None:
            modes.append(str(workspace.property("document_presentation_mode") or "tabs"))
    return tuple(modes)


def _sync_document_mode_action_state(window: Any) -> None:
    from PySide6.QtGui import QAction

    modes = _workspace_document_modes(window)
    uniform_mode = modes[0] if modes and all(mode == modes[0] for mode in modes) else ""
    tab_action = window.findChild(QAction, "action_document_mode_tabbed")
    if tab_action is not None:
        tab_action.setChecked(uniform_mode == "tabs")
    subwindow_action = window.findChild(QAction, "action_document_mode_subwindows")
    if subwindow_action is not None:
        subwindow_action.setChecked(uniform_mode == "subwindows")
    window.setProperty("document_presentation_mode", uniform_mode or "mixed")


def _apply_document_presentation_mode(window: Any, mode: str) -> None:
    """Apply a global document presentation mode to every workspace."""

    from PySide6.QtGui import QAction

    from .widgets.workspace_documents import set_workspace_document_mode

    active_mode = "subwindows" if mode == "subwindows" else "tabs"
    window.setProperty("document_presentation_mode", active_mode)
    window.setProperty("document_subwindow_mode_available", True)
    for object_name in ("experiment_workspace", "model_workspace", "monitor_workspace"):
        workspace = window.findChild(_qt_widget_class(), object_name)
        if workspace is not None:
            set_workspace_document_mode(workspace, active_mode)
    tab_action = window.findChild(QAction, "action_document_mode_tabbed")
    if tab_action is not None:
        tab_action.setChecked(active_mode == "tabs")
        tab_action.setEnabled(True)
        tab_action.setToolTip("Use tabbed documents inside each workspace document area.")
        tab_action.setStatusTip(tab_action.toolTip())
    subwindow_action = window.findChild(QAction, "action_document_mode_subwindows")
    if subwindow_action is not None:
        subwindow_action.setChecked(active_mode == "subwindows")
        subwindow_action.setEnabled(str(window.property("active_workbench_mode") or "standard") == "advanced")
        subwindow_action.setToolTip("Use real internal subwindows inside each workspace document area.")
        subwindow_action.setStatusTip(subwindow_action.toolTip())
    _sync_document_mode_action_state(window)
    window.statusBar().showMessage(
        "Document mode: tabs for all workspaces."
        if active_mode == "tabs"
        else "Document mode: subwindows for all workspaces."
    )


def _confirm_close_all_documents(window: Any) -> bool:
    from PySide6.QtWidgets import QTabWidget

    from .widgets.source_editor import confirm_close_source_widget
    from .widgets.workspace_documents import document_host_for_tabs

    for object_name in (
        "experiment_document_tabs",
        "model_document_tabs",
        "monitor_document_tabs",
    ):
        tabs = window.findChild(QTabWidget, object_name)
        if tabs is None:
            continue
        host = document_host_for_tabs(tabs)
        if host is not None:
            if not host.close_all_documents():
                return False
            continue
        for index in range(tabs.count()):
            widget = tabs.widget(index)
            if widget is None or not widget.property("source_path"):
                continue
            if not confirm_close_source_widget(widget, parent=window):
                return False
    return True


def _layout_settings() -> Any:
    require_qt_runtime()
    from PySide6.QtCore import QSettings

    return QSettings("PyxCybSim", "PyxCybSim Workbench")


def _restore_window_layout(window: Any) -> None:
    from PySide6.QtWidgets import QSplitter, QTabWidget, QTreeView

    settings = _layout_settings()
    if settings.value("main_window/layout_version") != _LAYOUT_VERSION:
        _apply_default_layout(window)
        _apply_document_presentation_mode(
            window,
            str(settings.value("main_window/document_presentation_mode", "tabs") or "tabs"),
        )
        window.setProperty("layout_persistence_enabled", True)
        window.setProperty("layout_restored", False)
        _restore_session_state(window, settings)
        _sync_document_mode_action_state(window)
        return
    geometry = settings.value("main_window/geometry")
    restored = False
    if geometry is not None:
        restored = bool(window.restoreGeometry(geometry)) or restored
    for object_name, defaults in (
        ("workbench_root_splitter", [320, 760, 280]),
        ("center_workspace_splitter", [620, 150]),
        ("experiment_model_splitter", [360, 260]),
        ("project_info_splitter", [620, 105]),
    ):
        splitter = window.findChild(QSplitter, object_name)
        state = settings.value(f"main_window/{object_name}")
        if splitter is not None:
            prefix = f"main_window/{object_name}"
            panel_visibility = settings.value(f"{prefix}/visible_panes")
            if panel_visibility is not None:
                visible = set(_as_string_list(panel_visibility))
                for index in range(splitter.count()):
                    splitter.widget(index).setVisible(str(index) in visible)
            prior_sizes = _as_string_list(settings.value(f"{prefix}/split_before_focus"))
            prior_visibility = _as_string_list(settings.value(f"{prefix}/visible_before_focus"))
            if len(prior_sizes) == splitter.count() and all(value.isdecimal() for value in prior_sizes):
                splitter.setProperty("split_before_focus", [int(value) for value in prior_sizes])
                splitter.setProperty("visible_before_focus",
                                     [i for i in range(splitter.count()) if str(i) in prior_visibility])
            remembered = _as_string_list(settings.value(f"{prefix}/last_visible_sizes"))
            for index, size in enumerate(remembered[:splitter.count()]):
                if size.isdecimal():
                    splitter.widget(index).setProperty("last_splitter_size", int(size))
        if splitter is not None and state is not None:
            restored = bool(splitter.restoreState(state)) or restored
            _ensure_splitter_sane(splitter, defaults)
    tree = window.findChild(QTreeView, "project_tree")
    header_state = settings.value("main_window/project_tree_header")
    if tree is not None and header_state is not None:
        restored = bool(tree.header().restoreState(header_state)) or restored
    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    lower_tab_index = settings.value("main_window/lower_right_tab_index")
    if lower_tab_index is not None and lower_tabs is not None:
        lower_tabs.setCurrentIndex(int(lower_tab_index))
    tools = window.findChild(_qt_dock_class(), "tools_placeholder_dock")
    tools_visible = settings.value("main_window/tools_visible", False, type=bool)
    if tools is not None:
        tools.setVisible(bool(tools_visible))
    _apply_document_presentation_mode(
        window,
        str(settings.value("main_window/document_presentation_mode", "tabs") or "tabs"),
    )
    window.setProperty("layout_persistence_enabled", True)
    window.setProperty("layout_restored", restored)
    _restore_session_state(window, settings)
    _sync_document_mode_action_state(window)
    _sync_panel_visibility_controls(window)


def _capture_splitter_layout(window: Any) -> dict:
    from PySide6.QtWidgets import QSplitter, QTabWidget

    state = {}
    for object_name in (
        "workbench_root_splitter",
        "center_workspace_splitter",
        "experiment_model_splitter",
        "project_info_splitter",
    ):
        splitter = window.findChild(QSplitter, object_name)
        if splitter is not None and hasattr(splitter, "saveState"):
            state[object_name] = splitter.saveState()
            state[f"{object_name}/visible_panes"] = [str(index) for index in _visible_splitter_panes(splitter)]
            for key in ("split_before_focus", "visible_before_focus"):
                state[f"{object_name}/{key}"] = [str(value) for value in splitter.property(key) or ()]
            state[f"{object_name}/last_visible_sizes"] = [
                str(splitter.widget(index).property("last_splitter_size") or 0)
                for index in range(splitter.count())
            ]
    lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
    if lower_tabs is not None:
        state["lower_right_tab_index"] = lower_tabs.currentIndex()
    return state


def _save_window_layout(window: Any, *, document_layout: dict | None = None, splitter_layout: dict | None = None) -> None:
    from PySide6.QtWidgets import QTreeView

    from .widgets.project_tree import project_tree_current_item, project_tree_item_data

    settings = _layout_settings()
    settings.setValue("main_window/layout_version", _LAYOUT_VERSION)
    settings.setValue("main_window/geometry", window.saveGeometry())
    if splitter_layout is None:
        splitter_layout = _capture_splitter_layout(window)
    for key, value in splitter_layout.items():
        settings.setValue(f"main_window/{key}", value)
    from .widgets.assistant_dock import save_assistant_layout
    save_assistant_layout(window, settings)
    tree = window.findChild(QTreeView, "project_tree")
    if tree is not None:
        settings.setValue("main_window/project_tree_header", tree.header().saveState())
    tools = window.findChild(_qt_dock_class(), "tools_placeholder_dock")
    if tools is not None:
        settings.setValue("main_window/tools_visible", tools.isVisible())
    settings.setValue("session/mode", str(window.property("active_workbench_mode") or "standard"))
    document_mode = str(window.property("document_presentation_mode") or "tabs")
    settings.setValue(
        "main_window/document_presentation_mode",
        document_mode if document_mode in {"tabs", "subwindows"} else "tabs",
    )
    settings.setValue("session/project_root", str(window.property("project_root") or ""))
    settings.setValue("session/selected_artifact_path", str(window.property("selected_artifact_path") or ""))
    tree_current = None if tree is None else project_tree_current_item(tree)
    if tree_current is not None:
        relative = project_tree_item_data(tree_current, 0x0106)
        settings.setValue("session/selected_relative_path", "" if relative is None else str(relative))
    if document_layout is None:
        document_layout = _capture_document_session(window)
    for key, value in document_layout.items():
        settings.setValue(f"session/{key}", value)
    settings.sync()


def _capture_document_session(window: Any) -> dict:
    from PySide6.QtWidgets import QTabWidget

    from .widgets.workspace_documents import document_host_for_tabs

    state = {
        "active_artifact_path": str(window.property("active_artifact_path") or ""),
        "active_workspace_target": str(window.property("active_workspace_target") or ""),
    }
    for key, object_name in (
        ("experiment_documents", "experiment_document_tabs"),
        ("model_documents", "model_document_tabs"),
        ("monitor_documents", "monitor_document_tabs"),
    ):
        state[key] = list(_source_paths_from_tabs(window, object_name))
        tabs = window.findChild(QTabWidget, object_name)
        host = None if tabs is None else document_host_for_tabs(tabs)
        if host is not None:
            state[f"{key}_presentation_mode"] = host.presentation_mode
            state[f"{key}_layout_state"] = json.dumps(host.save_layout_state())
    return state


def _restore_session_state(window: Any, settings: Any) -> None:
    from PySide6.QtWidgets import QComboBox, QTabWidget, QTreeView

    from .services.workspace_routing import WorkspaceTarget
    from .widgets.workspace_documents import document_host_for_tabs

    mode_selector = window.findChild(QComboBox, "workbench_mode_selector")
    mode_value = settings.value("session/mode")
    if mode_selector is not None and mode_value in {"standard", "advanced"}:
        mode_selector.setCurrentText(str(mode_value))
    saved_root = str(settings.value("session/project_root", "") or "")
    current_root = str(window.property("project_root") or "")
    if not saved_root:
        window.setProperty("session_restore_skipped_reason", "no_saved_project_root")
        return
    if current_root and saved_root != current_root:
        window.setProperty("session_restore_skipped_reason", "project_root_mismatch")
        return
    opener = getattr(window, "_open_workbench_artifact_path", None)
    skipped: list[str] = []
    for key, target in (
        ("experiment_documents", WorkspaceTarget.EXPERIMENT),
        ("model_documents", WorkspaceTarget.MODEL),
        ("monitor_documents", WorkspaceTarget.MONITOR),
    ):
        values = settings.value(f"session/{key}", [])
        for value in _as_string_list(values):
            path = Path(value)
            if not path.exists():
                skipped.append(str(path))
                continue
            if callable(opener):
                opener(path, explicit=False, force_target=target, adjust_layout=False)
    tree = window.findChild(QTreeView, "project_tree")
    selected_relative = settings.value("session/selected_relative_path")
    if tree is not None and selected_relative:
        from .widgets.project_tree import select_relative_path

        select_relative_path(tree, str(selected_relative))
    active_path = str(settings.value("session/active_artifact_path", "") or "")
    for key, object_name in (
        ("experiment_documents", "experiment_document_tabs"),
        ("model_documents", "model_document_tabs"),
        ("monitor_documents", "monitor_document_tabs"),
    ):
        tabs = window.findChild(QTabWidget, object_name)
        host = None if tabs is None else document_host_for_tabs(tabs)
        state_text = str(settings.value(f"session/{key}_layout_state", "") or "")
        if host is not None and state_text:
            try:
                state = json.loads(state_text)
            except json.JSONDecodeError:
                state = None
            host.restore_layout_state(state)
    if active_path:
        target = str(settings.value("session/active_workspace_target", "") or "")
        _activate_restored_document(window, active_path, target=target)
    if skipped:
        lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
        if lower_tabs is not None:
            _set_lower_tab_text(
                lower_tabs,
                "Messages",
                "Skipped missing restored files: " + "; ".join(skipped[:5]),
            )
    window.setProperty("session_restore_skipped_missing", tuple(skipped))


def _source_paths_from_tabs(window: Any, object_name: str) -> tuple[str, ...]:
    from PySide6.QtWidgets import QTabWidget

    from .widgets.workspace_documents import document_host_for_tabs

    tabs = window.findChild(QTabWidget, object_name)
    if tabs is None:
        return ()
    host = document_host_for_tabs(tabs)
    if host is not None:
        return host.source_paths()
    values: list[str] = []
    for index in range(tabs.count()):
        widget = tabs.widget(index)
        if widget is None:
            continue
        path_text = widget.property("source_path")
        if path_text:
            values.append(str(path_text))
    return tuple(values)


def _as_string_list(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,) if value else ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value if str(item))
    return (str(value),) if str(value) else ()


def _activate_restored_document(window: Any, path_text: str, *, target: str = "") -> None:
    from PySide6.QtWidgets import QTabWidget

    from .widgets.workspace_documents import document_host_for_tabs

    workspaces = ("experiment", "model", "monitor")
    for workspace in (target,) if target in workspaces else workspaces:
        tabs = window.findChild(QTabWidget, f"{workspace}_document_tabs")
        if tabs is None:
            continue
        host = document_host_for_tabs(tabs)
        if host is not None:
            widget = host.document_for_source_path(path_text)
            if widget is not None:
                host.activate_document(str(widget.property("document_host_id") or path_text))
                return
        for index in range(tabs.count()):
            widget = tabs.widget(index)
            if widget is not None and str(widget.property("source_path") or "") == path_text:
                tabs.setCurrentIndex(index)
                return


def _ensure_splitter_sane(splitter: Any, defaults: list[int]) -> None:
    sizes = splitter.sizes()
    if (not sizes or len(sizes) != len(defaults)
            or any(sizes[index] < 24 for index in _visible_splitter_panes(splitter))):
        splitter.setSizes(defaults)


def _qt_splitter_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QSplitter

    return QSplitter


def _qt_tree_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QTreeView

    return QTreeView


def _qt_widget_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QWidget

    return QWidget


def _qt_dock_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QDockWidget

    return QDockWidget


def _no_dock_widget_area(Qt: Any) -> Any:
    no_dock = getattr(Qt.DockWidgetArea, "NoDockWidgetArea", None)
    if no_dock is not None:
        return no_dock
    return Qt.NoDockWidgetArea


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
