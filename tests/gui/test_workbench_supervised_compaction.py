"""Synthetic supervised summary through the existing Qt coordinator."""
import pytest

from tests.gui.test_workbench_llm_execution import setup, widget, until
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.gui.test_workbench_llm_profile_editor import no_network as no_network
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def populate(ui, count=14):
    for _ in range(count):
        ui.conversation = adaptive_exchange(ui.conversation)
    ui.refresh_session_selector()
    ui.update_context_status()


def test_notice_cached_dismissible_and_manual_review(qt, tmp_path, monkeypatch):
    from core.llm import compaction
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    panel.show()
    try:
        assert ui.compaction_notice.isHidden()
        populate(ui)
        assert not ui.compaction_notice.isHidden()
        monkeypatch.setattr(compaction, "detect", lambda *a, **k: pytest.fail("repeated detection"))
        for _ in range(10):
            ui.update_compaction_advice()
        ui.dismiss_compaction_advice()
        assert ui.compaction_notice.isHidden()
        ui.review_automatic_compaction()
        dialog = ui.auto_compaction_dialog
        assert dialog.original and not calls
        assert "omitted_turns" in dialog.exact.toPlainText()
        dialog.reject()
    finally:
        panel.close()


def test_prepare_and_authorize_separate_summary(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        populate(ui)
        original = ui.conversation.revision
        ui.review_automatic_compaction()
        dialog = ui.auto_compaction_dialog
        assert dialog.original and not dialog.generate.isEnabled()
        dialog.prepare.click()
        until(qt, lambda: ui._job is None)
        assert dialog.prepared is not None, ui.status.text()
        assert not calls and not ui._compactions and not ui._compaction_selection
        assert dialog.exact.toPlainText() == dialog.prepared.preview.serialized_messages
        dialog.generate.click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui.conversation.revision == original
        assert not ui._compaction_selection
    finally:
        panel.close()
