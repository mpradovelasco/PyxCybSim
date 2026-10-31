"""UX2-B profile forms with fake providers and isolated Qt state."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from tests.gui.test_workbench_llm_execution import setup, widget
from tests.gui.test_workbench_sources_ux1 import qt  # noqa: F401

pytestmark = pytest.mark.sandbox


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
