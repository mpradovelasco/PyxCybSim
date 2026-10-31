"""Semantic History selection/Open/rename/delete through the real isolated UI."""
import pytest
from test_workbench_llm_execution import until
from test_workbench_llm_secondary_views import record, saving, setup, widget
from test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


def test_search_rename_conflict_open_and_exact_delete(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QMessageBox
    adapter, calls = setup(tmp_path, persistent=True)
    state = saving(adapter)
    originals = (record(adapter.project, "Alpha"), record(adapter.project, "Beta"))
    for item in originals:
        state.save_conversation(item, profile_id="fixture")
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText("Independent draft")
        active = ui.conversation
        ui.history_search.setText("Alpha")
        ui.refresh_history()
        until(qt, lambda: ui._job is None)
        assert len(ui._history_records) == 1
        ui.history_list.setCurrentRow(0)
        assert ui.conversation == active and not calls and not ui._history_selection
        assert "Retention" in ui.history_info.toolTip()
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Alpha renamed", True))
        ui.rename_history()
        until(qt, lambda: ui._job is None)
        renamed = state.read_conversation(adapter.project, originals[0].conversation_id)
        assert renamed.turns == originals[0].turns and renamed.title == "Alpha renamed"
        ui.history_list.setCurrentRow(0)
        # A concurrent rename changes the reviewed inventory hash.
        summary = state.list_conversations(adapter.project, summaries=True, query="Alpha")[0][0]
        state.rename_conversation(adapter.project, renamed.conversation_id, "Alpha external",
            expected_storage_hash=summary.storage_hash, profile_id="fixture")
        ui.rename_history()
        until(qt, lambda: ui._job is None)
        assert "changed" in ui._saving_result
        ui.refresh_history()
        until(qt, lambda: ui._job is None)
        ui.history_list.setCurrentRow(0)
        ui.open_conversation()
        until(qt, lambda: ui._job is None)
        assert ui.conversation.title == "Alpha external" and ui.prepared is None and not calls
        assert ui._sessions[active.conversation_id]["text"]["question"] == "Independent draft"
        ui.refresh_history()
        until(qt, lambda: ui._job is None)
        ui.history_list.setCurrentRow(0)
        monkeypatch.setattr(QMessageBox, "exec", lambda *a: QMessageBox.StandardButton.Yes)
        ui.delete_conversation(selected=True)
        until(qt, lambda: ui._job is None)
        assert state.read_conversation(adapter.project, originals[1].conversation_id) == originals[1]
        assert not state._history_path(adapter.project, originals[0].conversation_id).exists()
        assert not calls
    finally:
        panel.close()
