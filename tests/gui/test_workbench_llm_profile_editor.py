"""UX2-B profile forms with fake providers and isolated Qt state."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_sources_ux1 import qt  # noqa: F401

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def denied(*_args, **_kwargs):
        pytest.fail("Profile editor tests must not contact a real provider")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def test_open_edit_cancel_never_calls_or_writes(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Keep my draft")
    conversation = ui.conversation
    before = adapter.service.state.export(c.StateOwner.USER)
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        assert editor is not None
        editor.generation.model.setText("changed-unsaved")
        editor.reject()
        qt.processEvents()
        assert adapter.service.state.export(c.StateOwner.USER) == before
        assert ui.conversation == conversation
        assert ui.question.toPlainText() == "Keep my draft"
        assert calls == []
    finally:
        panel.close()


def test_save_duplicate_select_delete_and_conflict(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Preserved draft")
    conversation = ui.conversation
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.duplicate()
        editor.name.setText("copy")
        editor.save()
        assert "copy" in editor.service.names
        editor.select()
        assert ui.profile.currentText() == "copy"
        editor.generation.model.setText("edited")
        editor.save()
        assert editor.service.profile("copy").generation.model.requested == "edited"
        assert ui.conversation == conversation and ui.question.toPlainText() == "Preserved draft"
        editor.delete()
        assert "in use" in editor.feedback.text()
        editor.profiles.setCurrentRow(editor.service.names.index("fixture"))
        editor.select()
        editor.profiles.setCurrentRow(editor.service.names.index("copy"))
        editor.delete()
        assert "copy" not in editor.service.names
        adapter.service.state.put(replace(editor.service.profile("fixture"), profile_id="elsewhere"))
        editor.generation.model.setText("stale")
        editor.save()
        assert "changed elsewhere" in editor.feedback.text()
        assert adapter.service.state.selected_profile()[0].generation.model.requested == "fixture"
        assert calls == []
    finally:
        ui.profile_editor.reject()
        panel.close()


def test_new_form_save_and_validation(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path, project=False)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.new()
        editor.name.setText("new-local")
        editor.generation.model.setText("explicit-model")
        editor.save()
        assert "review each destination" in editor.feedback.text().lower()
        editor.generation.attested.setChecked(True)
        editor.save()
        assert "new-local" in editor.service.names
        value = editor.service.profile("new-local")
        assert value.embedding is None and value.generation.model.requested == "explicit-model"
        assert calls == []
    finally:
        ui.profile_editor.reject()
        panel.close()


@pytest.mark.parametrize("operation", ["generation", "embedding"])
def test_connection_preview_consent_and_success(qt, tmp_path, operation):  # noqa: F811
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("PRIVATE_DRAFT_NOT_FOR_TEST")
    conversation = ui.conversation
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.test_operation.setCurrentText(operation)
        editor.test_connection()
        assert editor.test_dialog is not None and not editor.test_run.isEnabled()
        assert calls == []
        assert "PRIVATE_DRAFT" not in editor._test_prepared.preview.serialized_messages
        editor.test_consent.setChecked(True)
        editor.test_run.click()
        until(qt, lambda: editor._worker is None)
        assert "test completed" in editor.test_result.text(), editor.test_result.text()
        assert [call[0] for call in calls] == [operation]
        assert ui.question.toPlainText() == "PRIVATE_DRAFT_NOT_FOR_TEST" and ui.conversation == conversation
        editor.test_cancel.click()
    finally:
        ui.profile_editor.reject()
        panel.close()


def test_connection_inflight_cancel_discards_late_result(qt, tmp_path):  # noqa: F811
    from threading import Event
    entered, release = Event(), Event()
    calls = []
    class Slow(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return super().generate(**kwargs)
    adapter, _ = setup(tmp_path, factory=lambda r: Slow(r, calls))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.test_connection()
        editor.test_run.click()
        until(qt, entered.is_set)
        editor.test_cancel.click()
        assert editor._worker is None and editor.test_dialog is None
        assert "cancelled" in editor.feedback.text()
        release.set()
        qt.processEvents()
        assert "cancelled" in editor.feedback.text()
    finally:
        release.set()
        ui.profile_editor.reject()
        panel.close()


def test_masked_credential_write_separate_from_profile_save(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QDialog, QLineEdit

    import core.llm.credentials as credentials
    adapter, calls = setup(tmp_path)
    before = adapter.service.state.export(c.StateOwner.USER)
    written = []
    class Store:
        def target(self, ref):
            return "PyxCybSim/LLM/" + ref.name
        def write(self, ref, value):
            written.append((ref, value))
    monkeypatch.setattr(credentials, "WindowsCredentialStore", Store)
    def enter(dialog):
        field = dialog.findChild(QLineEdit)
        assert field.echoMode() == QLineEdit.EchoMode.Password
        field.setText("synthetic-only")
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(QDialog, "exec", enter)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.generation.store.setCurrentText("os_store")
        editor.generation.credential.setText("tests/gui-synthetic")
        editor.store_credential(editor.generation)
        assert len(written) == 1 and written[0][1] == "synthetic-only"
        assert "stored successfully" in editor.credential_status.text()
        assert "synthetic-only" not in editor.credential_status.text()
        assert adapter.service.state.export(c.StateOwner.USER) == before
        assert calls == []
    finally:
        ui.profile_editor.reject()
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_capable_profile_window_theme_keyboard_help(qt, tmp_path, monkeypatch, theme, floating):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtTest import QTest

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    adapter, calls = setup(tmp_path)
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda root: adapter.service)
    window = create_workbench_window(project_root=adapter.project)
    window.show()
    try:
        window.findChild(QAction, "action_theme_" + theme).trigger()
        window.findChild(QAction, "action_llm_assist").trigger()
        ui, dock = window._llm_assist_panel.execution, window._assistant_dock
        dock.setFloating(floating)
        dock.resize(540, 850)
        ui.navigate(1)
        assert "Generation:" in ui.profile_summary.text() and "Embeddings:" in ui.profile_summary.text()
        ui.question.setPlainText("Native draft preserved")
        conversation = ui.conversation
        ui.manage_profiles_button.setFocus()
        QTest.keyClick(ui.manage_profiles_button, Qt.Key.Key_Space)
        editor = ui.profile_editor
        until(qt, editor.isVisible)
        foreground = editor.generation.model.palette().color(QPalette.ColorRole.Text)
        assert foreground.lightness() > 160 if theme == "dark" else foreground.lightness() < 100
        assert editor.generation.palette().color(QPalette.ColorRole.WindowText) == foreground
        assert editor.width() <= editor.screen().availableGeometry().width()
        assert editor.height() <= editor.screen().availableGeometry().height()
        assert editor.grab().save(str(tmp_path / f"ux2b-{theme}-{floating}-{qt.platformName()}.png"))
        print("UX2B_NATIVE_CAPTURE=" + str(tmp_path / f"ux2b-{theme}-{floating}-{qt.platformName()}.png"))
        editor.generation.model.setFocus()
        QTest.keyClick(editor.generation.model, Qt.Key.Key_F1)
        assert editor.tabs.currentIndex() == editor.tabs.count() - 1
        assert "Create and use a profile" in editor.tabs.currentWidget().toPlainText()
        QTest.keyClick(editor, Qt.Key.Key_Escape)
        qt.processEvents()
        assert ui.profile_editor is None and dock.isVisible()
        assert ui.question.toPlainText() == "Native draft preserved" and ui.conversation == conversation
        assert calls == []
    finally:
        window.close()
        qt.processEvents()
