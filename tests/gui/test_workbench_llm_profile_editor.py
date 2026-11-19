"""UX2-B profile forms with fake providers and isolated Qt state."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_sources_ux1 import qt  # noqa: F401

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("recovery", ["external", "no-project"])
def test_first_profile_after_protected_association_recovery(qt, tmp_path, monkeypatch, recovery):
    from core.llm.assistance import AssistanceService
    from core.llm.state import StateLocations, StateStore
    from gui.pyxcybsim_workbench.widgets.llm_assist import create_llm_assist_widget

    install, user, external = (tmp_path / name for name in ("product", "user", "project"))
    install.mkdir()
    external.mkdir()
    monkeypatch.setattr("core.config.paths.installation_tree_root", lambda: install)
    # Exercise the real factory and its protection, with entirely absent state.
    def factory(project):
        return AssistanceService(state=StateStore(StateLocations.resolve(user_root=user, project_root=project)))
    panel = create_llm_assist_widget(project_root=install, service_factory=factory)
    ui = panel.execution
    try:
        for action in (ui.manage_profiles, ui.configure_storage):
            action()
            assert "points inside the PyxCybSim installation" in ui.status.text()
            assert '"Use this project association"' in ui.status.text()
            assert "clear the field" in ui.status.text()
        assert not user.exists() and not (install / ".pyxcybsim").exists()
        ui.project_edit.setText(str(external) if recovery == "external" else "")
        ui.apply_project()
        ui.manage_profiles()
        editor = ui.profile_editor
        assert editor is not None and editor.service.names == ()
        assert not user.exists()  # Opening the editor grants no persistence.
        editor.name.setText("first-local")
        editor.generation.model.setText("synthetic-model")
        editor.generation.attested.setChecked(True)
        editor.save()
        assert editor.service.names == ("first-local",)
        assert (user / "settings.json").is_file()
        assert not (install / ".pyxcybsim").exists()
    finally:
        if getattr(ui, "profile_editor", None) is not None:
            ui.profile_editor.reject()
        panel.close()


def test_unrelated_profile_storage_error_is_not_protected_association(qt, tmp_path, monkeypatch):
    from core.llm.state import StateError
    adapter, _ = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        for failure in (PermissionError("fixture denied"), StateError("state_unreadable_or_corrupt"),
                        StateError("state_storage_unavailable_or_locked"), StateError("unknown_or_newer_schema"),
                        StateError("state_inside_installation_forbidden")):
            def unavailable(error=failure):
                raise error
            monkeypatch.setattr(ui, "backend", unavailable)
            ui.manage_profiles()
            assert ui.status.text().startswith("Profile settings are unreadable or unavailable")
            ui.configure_storage()
            assert ui.status.text().startswith("Storage configuration unavailable")
            assert "fixture denied" not in ui.status.text()
    finally:
        panel.close()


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
@pytest.mark.parametrize("remote", [False, True])
def test_connection_preview_consent_and_success(qt, tmp_path, operation, remote):  # noqa: F811
    from PySide6.QtWidgets import QCheckBox, QPlainTextEdit

    adapter, calls = setup(tmp_path, remote=remote)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("PRIVATE_DRAFT_NOT_FOR_TEST")
    conversation = ui.conversation
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.test_operation.setCurrentText(operation)
        editor.test_connection()
        dialog = editor.test_dialog
        assert dialog is not None and editor.test_run.isEnabled() is not remote
        assert calls == []
        preview = editor._test_prepared.preview
        route = preview.routes[0]
        destinations = dialog.findChild(QPlainTextEdit, "llm_connection_destinations")
        assert not destinations.isHidden()
        assert all(text in destinations.toPlainText()
                   for text in (operation, route.model.requested, route.runtime.endpoint, route.runtime.locality.value))
        assert "PRIVATE_DRAFT" not in preview.serialized_messages
        payload = dialog.findChild(QPlainTextEdit, "llm_connection_payload")
        toggle = dialog.findChild(QCheckBox, "llm_connection_show_payload")
        assert payload.isHidden() and not toggle.isChecked()
        toggle.setChecked(True)
        assert not payload.isHidden() and payload.toPlainText() == preview.serialized_messages
        assert not destinations.isHidden()
        toggle.setChecked(False)
        assert payload.isHidden()
        assert not editor.test_consent.isChecked() and editor.test_run.isEnabled() is not remote
        assert calls == []
        if remote:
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


@pytest.mark.parametrize("floating", [False, True])
def test_r1_activation_text_uses_effective_theme_palette(qt, tmp_path, monkeypatch, floating):  # noqa: F811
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
        window.findChild(QAction, "action_theme_dark").trigger()
        window.findChild(QAction, "action_llm_assist").trigger()
        ui = window._llm_assist_panel.execution
        window._assistant_dock.setFloating(floating)
        ui.manage_profiles()
        editor = ui.profile_editor
        until(qt, editor.isVisible)
        for index, theme in enumerate(("dark", "light", "dark")):
            window.findChild(QAction, "action_theme_" + theme).trigger()
            qt.processEvents()
            until(qt, lambda theme=theme: (editor.generation.enabled.palette().color(QPalette.ColorRole.WindowText).lightness()
                > 160 if theme == "dark" else editor.generation.enabled.palette().color(QPalette.ColorRole.WindowText).lightness() < 100))
            for enabled in (True, False):
                group = QPalette.ColorGroup.Active if enabled else QPalette.ColorGroup.Disabled
                for route in (editor.generation, editor.embedding):
                    route.setEnabled(enabled)
                    qt.processEvents()
                    reference = route.model.palette().color(group, QPalette.ColorRole.Text)
                    for control in (route, route.enabled, route.attested):
                        text = control.palette().color(group, QPalette.ColorRole.WindowText)
                        print("R1_ACTIVATION_PALETTE=" + str((theme, enabled, text.name(), reference.name())))
                        assert text == reference
                    if enabled:
                        route.enabled.setFocus()
                        qt.processEvents()
                        assert route.enabled.focusPolicy() != Qt.FocusPolicy.NoFocus
                        assert route.enabled.hasFocus()
                        checked = route.enabled.isChecked()
                        QTest.keyClick(route.enabled, Qt.Key.Key_Space)
                        assert route.enabled.isChecked() is not checked
                        QTest.keyClick(route.enabled, Qt.Key.Key_Space)
                    else:
                        checked = route.enabled.isChecked()
                        QTest.keyClick(route.enabled, Qt.Key.Key_Space)
                        assert route.enabled.isChecked() is checked
                        assert not route.enabled.hasFocus()
                    assert not route._palette_timer.isActive()
                capture = tmp_path / f"r1-activation-{index}-{theme}-{enabled}-{qt.platformName()}.png"
                assert editor.grab().save(str(capture))
                print("R1_ACTIVATION_CAPTURE=" + str(capture))
            editor.generation.setEnabled(True)
            editor.embedding.setEnabled(True)
        assert calls == []
    finally:
        window.close()
        qt.processEvents()


def test_r1_connection_ignores_populated_assistant_context(qt, tmp_path, monkeypatch):  # noqa: F811
    import json

    from tests.gui.test_workbench_assistant_polish import capture_approve, dialog, seed
    from tests.gui.test_workbench_llm_attachment_recovery import attach
    from tests.gui.test_workbench_source_context import write_source
    from tests.gui.test_workbench_sources_ux1 import choose

    adapter, calls = setup(tmp_path, persistent=True)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    source = write_source(adapter, body="# PRIVATE_SELECTED_SOURCE\n")
    attachment = adapter.project / "private-attachment.py"
    attachment.write_text("# PRIVATE_ATTACHMENT", encoding="utf-8")
    rag = adapter.project / "private-rag.md"
    rag.write_text("PRIVATE_RAG_EVIDENCE", encoding="utf-8")
    try:
        seed(ui, "PRIVATE_CONVERSATION_AND_MEMORY_ORIGIN")
        memory_dialog = dialog(ui, qt)
        capture_approve(qt, ui, memory_dialog)
        memory_dialog.close()
        attach(qt, monkeypatch, ui, [attachment])
        ui.sources_page.set_discovery(adapter.discover_sources())
        choose(ui.sources_page, "core/main.py")
        ui.consult_project_sources()
        until(qt, lambda: ui._job is None)
        assert ui.sources_page.observations
        ui.rag.setChecked(True)
        ui.sources.setPlainText(str(rag))
        ui.custom.setPlainText("PRIVATE_CUSTOM_SYSTEM")
        ui.question.setPlainText("PRIVATE_DRAFT")
        conversation, memory = ui.conversation, ui._memory_owner.snapshot()
        attachments, observations = ui._attachments, ui.sources_page.observations
        before = adapter.service._state_snapshot()
        ui.manage_profiles()
        editor = ui.profile_editor
        assert editor is not None and calls == []
        for operation in ("generation", "embedding"):
            editor.test_operation.setCurrentText(operation)
            editor.test_connection()
            preview = editor._test_prepared.preview
            assert "PRIVATE_" not in preview.serialized_messages
            editor.test_run.click()
            until(qt, lambda: editor._worker is None)
            assert "test completed" in editor.test_result.text()
            assert "PRIVATE_" not in json.dumps(calls[-1])
            editor.test_cancel.click()
        assert [name for name, _ in calls] == ["generation", "embedding"]
        assert adapter.service._state_snapshot() == before
        assert ui.conversation == conversation and ui._memory_owner.snapshot() == memory
        assert ui._attachments == attachments and ui.sources_page.observations == observations
        assert ui.question.toPlainText() == "PRIVATE_DRAFT" and source.read_text(encoding="utf-8") == "# PRIVATE_SELECTED_SOURCE\n"
    finally:
        if getattr(ui, "profile_editor", None) is not None:
            ui.profile_editor.reject()
        panel.close()
