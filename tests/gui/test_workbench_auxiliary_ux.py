"""Offline acceptance checks for Workbench auxiliary Qt surfaces."""

from concurrent.futures import Future
from dataclasses import replace
import json
import os
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QLocale, QTimer, Qt, QUrl
from PySide6.QtGui import QAccessible, QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QTabWidget, QTextBrowser, QToolButton, QTreeView,
)

from gui.pyxcybsim_workbench import main_window
from gui.pyxcybsim_workbench.services.workbench_config_service import CONFIG_RELATIVE_PATH
from gui.pyxcybsim_workbench.widgets import assistant_workspace_agent
from gui.pyxcybsim_workbench.widgets.codex_connection_dialogs import choose_native_model
from gui.pyxcybsim_workbench.widgets.declarative_creation_dialogs import create_model_creation_dialog
from gui.pyxcybsim_workbench.widgets.monitor_workspace import _choose_export_target
from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path
from gui.pyxcybsim_workbench.widgets.source_editor import confirm_close_source_widget, create_source_editor_for_path
from tests.gui import test_workbench_workspace_agent as workspace_tests


pytestmark = pytest.mark.sandbox
open_workspace = workspace_tests.open_workspace
qt = workspace_tests.qt
until = workspace_tests.until


@pytest.fixture
def shell(qt, tmp_path):
    project = tmp_path / "synthetic-project"
    project.mkdir()
    (project / "pyproject.toml").write_text('[project]\nname = "Other Project"\nversion = "9.9.9"\n', encoding="utf-8")
    model = project / "models" / "models_py" / "sample.modelspec"
    model.parent.mkdir(parents=True)
    model.write_bytes(b"MODEL fixture\n")
    window = main_window.create_main_window(project_root=project, explicit_project_root=True)
    if theme := os.environ.get("PYXCYBSIM_UX_LOT5_THEME"):
        config = main_window.load_workbench_config(project)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    window.resize(1030, 730)
    window.show()
    qt.processEvents()
    if expected := os.environ.get("PYXCYBSIM_UX_LOT5_DPR"):
        assert window.devicePixelRatioF() == pytest.approx(float(expected))
    print(f"AUXILIARY_QT={qt.platformName()} DPR={window.devicePixelRatioF()} width={window.width()}", flush=True)
    try:
        yield window, project, model
    finally:
        if help_dialog := getattr(window, "_workbench_help_dialog", None):
            help_dialog.close()
        window.close()
        qt.processEvents()


def interact_modal(qt, invoke, interact):
    observations = []

    def interact_after_show():
        dialog = qt.activeModalWidget()
        try:
            assert isinstance(dialog, QDialog)
            observations.append(interact(dialog))
        except Exception as error:
            observations.append(error)
            if dialog is not None:
                dialog.reject()

    QTimer.singleShot(75, interact_after_show)
    result = invoke()
    assert observations, "The expected modal never opened"
    if isinstance(observations[0], Exception):
        raise observations[0]
    return result


def test_appearance_defaults_cancel_apply_and_invalid_configuration(qt, shell, monkeypatch):
    window, project, _ = shell
    path = project / CONFIG_RELATIVE_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    data["unrelated"] = {"must_remain": 37}
    data["workbench"]["theme"]["accent_color"] = "#112233"
    path.write_text(json.dumps(data), encoding="utf-8")
    initial = path.read_bytes()
    action = window.findChild(QAction, "action_appearance_settings")
    tools = window.findChild(QToolButton, "tools_appearance_settings")
    assert tools.defaultAction() is action and action.toolTip()
    tree = window.findChild(QTreeView, "project_tree")
    window.activateWindow()
    tree.setFocus()
    until(qt, tree.hasFocus)

    def cancel_changes(dialog):
        tabs = dialog.findChild(QTabWidget, "appearance_sections")
        field = dialog.findChild(QLineEdit, "appearance_accent_color")
        apply = dialog.findChild(QPushButton, "appearance_apply")
        assert [tabs.tabText(i) for i in range(tabs.count())] == ["Theme", "Fonts", "Layout"]
        assert QAccessible.queryAccessibleInterface(field).text(QAccessible.Text.Name) == "Accent color"
        assert field.text() == "#112233"
        field.setText("#12")
        assert not apply.isEnabled() and "RRGGBB" in apply.toolTip()
        dialog.findChild(QPushButton, "appearance_defaults").click()
        assert field.text() == "#2f6db3" and apply.isEnabled()
        assert path.read_bytes() == initial
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    def apply_changes(dialog):
        dialog.findChild(QLineEdit, "appearance_accent_color").setText("#345678")
        dialog.findChild(QPushButton, "appearance_apply").click()

    interact_modal(qt, action.trigger, cancel_changes)
    until(qt, tree.hasFocus)
    assert path.read_bytes() == initial
    interact_modal(qt, action.trigger, apply_changes)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["unrelated"] == data["unrelated"] and saved["notebook"] == data["notebook"]
    assert saved["workbench"]["theme"]["accent_color"] == "#345678"
    assert window.property("workbench_theme_accent_color") == "#345678"

    layout = main_window._layout_settings()
    layout.setValue("main_window/lot5-test", "layout")
    layout.setValue("codex/managed-retries", "finite")
    window.findChild(QAction, "action_reset_layout").trigger()
    assert layout.value("main_window/lot5-test") is None
    assert layout.value("codex/managed-retries") == "finite"

    def failed_save_keeps_draft(dialog):
        field = dialog.findChild(QLineEdit, "appearance_accent_color")
        field.setText("#56789a")
        dialog.findChild(QPushButton, "appearance_apply").click()
        assert dialog.isVisible() and field.text() == "#56789a"
        assert "could not be saved" in dialog.findChild(QLabel, "appearance_status").text()
        assert window.property("workbench_theme_accent_color") == "#345678"
        dialog.reject()

    saved_bytes = path.read_bytes()
    with monkeypatch.context() as scoped:
        scoped.setattr(main_window, "save_workbench_appearance", lambda *args, **kwargs: main_window.WorkbenchConfig())
        interact_modal(qt, action.trigger, failed_save_keeps_draft)
    assert path.read_bytes() == saved_bytes

    path.write_bytes(b"{invalid")
    dialog, _ = main_window._create_appearance_settings_dialog(window, project)
    try:
        apply = dialog.findChild(QPushButton, "appearance_apply")
        assert not apply.isEnabled() and "JSON" in apply.toolTip()
    finally:
        dialog.close()
    assert path.read_bytes() == b"{invalid"
    path.unlink()
    dialog, _ = main_window._create_appearance_settings_dialog(window, project)
    try:
        assert not dialog.findChild(QPushButton, "appearance_apply").isEnabled()
        assert not path.exists()
    finally:
        dialog.close()


def test_help_and_information_keep_project_context(qt, shell):
    window, project, _ = shell
    action = window.findChild(QAction, "action_help_contents")
    tree = window.findChild(QTreeView, "project_tree")
    window.activateWindow()
    tree.setFocus()
    until(qt, tree.hasFocus)
    action.trigger()
    help_dialog = window._workbench_help_dialog
    search = help_dialog.findChild(QLineEdit, "workbench_help_filter")
    until(qt, search.hasFocus)
    assert QAccessible.queryAccessibleInterface(search).text(QAccessible.Text.Name) == "Filter help topics"
    page = help_dialog.findChild(QTextBrowser, "workbench_help_text")
    link = page.document().find("installing and launching").charFormat()
    assert link.isAnchor() and link.fontUnderline()
    assert link.foreground().color() == page.palette().text().color()
    search.setText("no such topic")
    assert help_dialog.findChild(QLabel, "workbench_help_no_matches").isVisible()
    search.setText("notebooks and scripts")
    QTest.keyClick(search, Qt.Key.Key_Return)
    assert help_dialog.isVisible()
    assert "notebook" in help_dialog.property("help_current_topic")
    help_dialog.resize(520, 295)
    qt.processEvents()
    assert help_dialog.isVisible() and window.isEnabled()
    QTest.keyClick(help_dialog, Qt.Key.Key_Escape)
    until(qt, lambda: not help_dialog.isVisible())
    until(qt, tree.hasFocus)
    action.trigger()
    assert window._workbench_help_dialog is help_dialog
    help_dialog.close()
    about = main_window._create_about_dialog(window, project)
    environment = main_window._create_environment_dialog(window, project)
    try:
        detail = about.findChild(QLabel, "about_detail").text()
        assert "Version 1.3.0 · 2026-12-01" in detail and "9.9.9" not in detail
        summary = environment.findChild(QPlainTextEdit, "environment_info_text").toPlainText()
        paths = environment.findChild(QPlainTextEdit, "environment_info_paths")
        assert "PyxCybSim version: 1.3.0" in summary and str(project) not in summary
        assert paths.isHidden()
        environment.findChild(QToolButton, "environment_show_paths").click()
        assert not paths.isHidden() and str(project) in paths.toPlainText()
    finally:
        about.close()
        environment.close()


def test_help_follows_packaged_links_from_an_external_project(qt, monkeypatch):
    repo = Path(main_window.__file__).resolve().parents[2]
    with TemporaryDirectory(prefix="pyx-help-") as outside, monkeypatch.context() as environment:
        root = Path(outside).resolve()
        assert not root.is_relative_to(repo)
        project = root / "project"
        project.mkdir()
        launch_dir = root / "launch"
        launch_dir.mkdir()
        environment.chdir(launch_dir)
        model = project / "models" / "models_py" / "sample.modelspec"
        model.parent.mkdir(parents=True)
        model.write_bytes(b"MODEL fixture\n")
        window = main_window.create_main_window(project_root=project, explicit_project_root=True)
        try:
            window.show()
            tree = window.findChild(QTreeView, "project_tree")
            assert select_relative_path(tree, model.relative_to(project))
            selected = tree.currentIndex()
            window.findChild(QAction, "action_help_contents").trigger()
            help_dialog = window._workbench_help_dialog
            search = help_dialog.findChild(QLineEdit, "workbench_help_filter")
            search.setText("installing and launching")
            QTest.keyClick(search, Qt.Key.Key_Return)
            assert help_dialog.property("help_current_topic") == "launch"
            page = help_dialog.findChild(QTextBrowser, "workbench_help_text")
            link = page.document().find("projects and where files go").charFormat()
            assert link.isAnchor()
            page.anchorClicked.emit(QUrl(link.anchorHref()))
            assert help_dialog.property("help_current_topic") == "project-layout"
            assert "File › Open Project" in page.toPlainText()
            search.setText("Using the Assistant")
            QTest.keyClick(search, Qt.Key.Key_Return)
            assert help_dialog.property("help_current_topic") == "assistant-installed"
            assert "Using the Assistant" in page.toPlainText()
            assert window.isEnabled() and tree.currentIndex() == selected
            assert Path(window.property("project_root")) == project
        finally:
            if help_dialog := getattr(window, "_workbench_help_dialog", None):
                help_dialog.close()
            window.close()
            qt.processEvents()


def test_create_export_and_file_confirmation_cancel_safely(qt, shell, monkeypatch):
    window, project, model = shell
    creation = create_model_creation_dialog(parent=window)
    try:
        creation.show()
        qt.processEvents()
        name = creation.findChild(QLineEdit, "modelspec_creation_dialog_name")
        assert name.accessibleName() == "Name"
        requested = []
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (requested.append(args[1]) or "", ""))
        QTest.keyClick(name, Qt.Key.Key_Return)
        assert not requested
        creation.findChild(QPushButton, "modelspec_creation_dialog_save_as").click()
        assert requested == ["Save Source"]
    finally:
        creation.close()

    monitor = window._monitor_workspace_widget
    destination = project / "export"

    def cancel_export(dialog):
        assert dialog.objectName() == "monitor_export_dialog"
        button_box = dialog.findChild(QDialogButtonBox)
        assert button_box.button(QDialogButtonBox.StandardButton.Cancel).isDefault()
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    assert interact_modal(qt, lambda: _choose_export_target(monitor, default_dir=destination), cancel_export) is None
    assert not destination.exists()

    def choose_export(dialog):
        folder = dialog.findChild(QLineEdit, "monitor_export_folder")
        browse = dialog.findChild(QPushButton, "monitor_export_browse")
        assert folder.accessibleName() == "Export folder"
        selection = iter(("", str(project / "other destination")))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: next(selection))
        previous = folder.text()
        browse.click()
        assert folder.text() == previous
        browse.click()
        dialog.findChild(QLineEdit, "monitor_export_name").setText("run")
        dialog.findChild(QComboBox, "monitor_export_dataset_format").setCurrentText("xlsx")
        dialog.findChild(QPushButton, "monitor_export_confirm").click()

    selected = interact_modal(qt, lambda: _choose_export_target(monitor, default_dir=destination), choose_export)
    assert selected.output_dir == project / "other destination" / "run"
    assert selected.dataset_format == "xlsx"
    assert not selected.output_dir.exists()

    widget = create_source_editor_for_path(model)
    try:
        editor = widget.findChild(QPlainTextEdit, "source_editor_text")
        editor.setPlainText("MODEL changed\n")

        def choose_close(choice):
            def act(dialog):
                assert dialog.defaultButton() is dialog.button(QMessageBox.StandardButton.Cancel)
                dialog.button(choice).click()
            return interact_modal(qt, lambda: confirm_close_source_widget(widget, parent=window), act)

        assert not choose_close(QMessageBox.StandardButton.Cancel)
        assert widget.property("document_dirty") and model.read_bytes() == b"MODEL fixture\n"
        assert choose_close(QMessageBox.StandardButton.Save)
        assert not widget.property("document_dirty") and model.read_text(encoding="utf-8") == "MODEL changed\n"
        editor.setPlainText("MODEL discard\n")
        assert choose_close(QMessageBox.StandardButton.Discard)
        assert model.read_text(encoding="utf-8") == "MODEL changed\n"
    finally:
        widget.close()

    tree = window.findChild(QTreeView, "project_tree")
    assert select_relative_path(tree, model.relative_to(project))
    window.activateWindow()
    tree.setFocus()
    until(qt, tree.hasFocus)

    def cancel_delete(dialog):
        assert dialog.defaultButton().text() == "Cancel"
        assert model.name in dialog.informativeText()
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    interact_modal(qt, lambda: QTest.keyClick(tree, Qt.Key.Key_Delete), cancel_delete)
    assert model.exists()


@pytest.mark.parametrize(
    ("locale", "sign_in", "title", "yes", "cancel", "connection", "disconnect"),
    [
        ("en_US", "Sign in with Codex…", "Sign out of Codex?", "Yes", "Cancel",
         "Connection and model…", "Disconnect agent"),
        ("es_ES", "Iniciar sesión con Codex…", "¿Cerrar sesión de Codex?", "Sí", "Cancelar",
         "Conexión y modelo…", "Desconectar el agente"),
    ],
)
def test_native_account_dialogs_preserve_choices_and_safe_defaults(
    qt, open_workspace, monkeypatch, locale, sign_in, title, yes, cancel, connection, disconnect,
):
    previous = QLocale()
    QLocale.setDefault(QLocale(locale))
    try:
        _check_native_account_dialogs(qt, open_workspace, monkeypatch, sign_in, title, yes, cancel,
                                      connection, disconnect)
    finally:
        QLocale.setDefault(previous)


def _check_native_account_dialogs(app, create_workspace, monkeypatch, sign_in, title, yes, cancel,
                                  connection, disconnect):
    window, _ui, page, _project = create_workspace(native_managed=True)
    requested = []
    monkeypatch.setattr(page, "change_native_account", requested.append)
    assert page.native_account_actions[0].text() == sign_in
    assert page.native_status_action.text() == connection
    assert page.disconnect_action.text() == disconnect and not page.disconnect_action.isEnabled()

    def cancel_sign_out(dialog):
        assert dialog.windowTitle() == title
        affirmative = dialog.button(QMessageBox.StandardButton.Yes)
        negative = dialog.button(QMessageBox.StandardButton.Cancel)
        assert affirmative.text().replace("&", "") == yes
        assert QAccessible.queryAccessibleInterface(negative).text(QAccessible.Text.Name) == cancel
        assert dialog.defaultButton() is dialog.button(QMessageBox.StandardButton.Cancel)
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    interact_modal(app, page.confirm_native_sign_out, cancel_sign_out)
    assert requested == []
    interact_modal(app, page.confirm_native_sign_out,
                   lambda dialog: dialog.button(QMessageBox.StandardButton.Yes).click())
    assert requested == [assistant_workspace_agent._SIGN_OUT_NATIVE]

    picked_model = SimpleNamespace(name="fixture", efforts=("low", "high"), default_effort="low")
    account = SimpleNamespace(available=True, managed_available=True, display=None)
    status = SimpleNamespace(provider="fixture", retry_policy=None, account=account, thread=None,
                             thread_unavailable=False, catalog_failed=False, models=(picked_model,))

    def cancel_selection(dialog):
        assert dialog.objectName() == "codex_native_connection"
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    assert interact_modal(app, lambda: choose_native_model(window, status, ("fixture", "high"),
                                                        "fixture", managed=True), cancel_selection) is None
    with monkeypatch.context() as scoped:
        scoped.setattr(page, "worker", SimpleNamespace(cancelled=Event()))
        scoped.setattr(page, "_owns_context", lambda: True)
        decline = {"decision": "decline"}
        request = SimpleNamespace(reply=Future(), method="item/commandExecution/requestApproval",
                                  details={"command": "echo fixture"},
                                  choices=(("Allow once", {"decision": "accept"}), ("Decline", decline)))
        page.show_native_approval(request)
        approval = page.native_approval[1]
        assert approval.defaultButton().text() == "Decline"
        QTest.keyClick(approval, Qt.Key.Key_Escape)
        assert request.reply.result(timeout=1) == decline


@pytest.mark.parametrize(
    ("locale", "pending", "button_text", "tooltip", "cancelling"),
    [
        ("en_US", "Signing in with Codex…", "Cancel account operation",
         "Cancel the Codex account operation", "Cancelling Codex account operation…"),
        ("es_ES", "Iniciando sesión con Codex…", "Cancelar la operación de cuenta",
         "Cancela la operación de la cuenta de Codex", "Cancelando la operación de la cuenta de Codex…"),
    ],
)
def test_native_account_operation_can_be_cancelled_in_both_locales(
    qt, open_workspace, monkeypatch, locale, pending, button_text, tooltip, cancelling,
):
    previous = QLocale()
    QLocale.setDefault(QLocale(locale))
    try:
        _, _, page, _ = open_workspace(native_managed=True)
        if os.environ.get("PYXCYBSIM_A1_NATIVE_GUI") == "1":
            assert qt.platformName() == "windows"
        worker = SimpleNamespace(cancelled=Event(), requests=Queue(1))
        with monkeypatch.context() as scoped:
            scoped.setattr(page, "worker", worker)
            scoped.setattr(page, "_start_worker", lambda: True)
            try:
                page.native_account_actions[0].trigger()
                assert worker.requests.get_nowait() is assistant_workspace_agent._SIGN_IN_NATIVE
                assert page.status.text() == pending and not page.native_status_action.isEnabled()
                button = page.cancel_button
                assert button.isEnabled() and button.toolTip() == tooltip
                assert QAccessible.queryAccessibleInterface(button).text(QAccessible.Text.Name) == button_text
                button.click()
                assert worker.cancelled.is_set() and not button.isEnabled()
                assert page.status.text() == cancelling
            finally:
                page.timer.stop()
                page.native_auth_pending = False
        page._update_buttons()
    finally:
        QLocale.setDefault(previous)
