"""D3 deterministic recovery/loss UI; no real providers or persistent consent."""
import threading
from dataclasses import replace

import pytest

from core.llm.providers.base import LLMResponse
from tests.gui.test_workbench_context_continuity import panel_case
from tests.gui.test_workbench_continuity_smoke_recovery import assert_terminal_controls
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, until
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_context_continuity import summary_text
from tests.test_llm_history import adaptive_exchange
from tests.test_llm_reduced_continuity import (
    PIN,
    PIN_ALTERNATIVES,
    PIN_EQUIVALENTS,
    PIN_SUBSTITUTIONS,
    dense,
)

pytestmark = pytest.mark.sandbox


def recovery_actions(ui):
    return (ui.context_recovery_primary.defaultAction(), *ui.context_recovery_more.menu().actions())


def loss_case(qt, tmp_path, *, remote=False, previous=False):
    panel, ui, adapter, calls = panel_case(tmp_path, remote=remote)
    if previous:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        if remote:
            from PySide6.QtWidgets import QDialogButtonBox
            ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            until(qt, lambda: ui._job is None)
        for _ in range(3):
            ui.conversation = adaptive_exchange(ui.conversation)
        turns = list(ui.conversation.turns)
        turns[12] = replace(turns[12], text=dense(ui.conversation).turns[0].text)
        ui.conversation = replace(ui.conversation, turns=tuple(turns))
    else:
        ui.conversation = dense(ui.conversation)
    ui.refresh_session_selector()
    ui.question.setPlainText("Compare the hypotheses; preserve my pending question")
    ui.compact_now()
    until(qt, lambda: ui._job is None)
    assert ui._continuity_state == "failed", ui.notice.text()
    assert ui._last_continuity_diagnostic.startswith("continuity_required_detail_exceeds_target")
    assert ui.context_recovery_actions["loss"] in recovery_actions(ui)
    assert ui.context_recovery_actions["retry"] not in recovery_actions(ui)
    return panel, ui, adapter, calls


def open_loss(qt, ui):
    ui.offer_reduced_compaction()
    until(qt, lambda: ui._job is None)
    dialog = ui.reduced_compaction_dialog
    assert dialog is not None
    assert not dialog.proceed.isDefault() and not dialog.proceed.autoDefault()
    return dialog


@pytest.mark.parametrize("remote", [False, True])
def test_explicit_loss_and_remote_permission_are_separate(qt, tmp_path, remote):
    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=remote)
    original, draft = ui.conversation, ui.question.toPlainText()
    automatic_before = ui._continuity_automatic
    try:
        dialog = open_loss(qt, ui)
        assert not calls
        assert dialog.proceed.isEnabled() is (not remote)
        if remote:
            assert not dialog.remote_permission.isChecked()
            dialog.remote_permission.setChecked(True)
        dialog.proceed.click()
        until(qt, lambda: ui._job is None)
        record = ui._continuity_summary
        assert record and record.fidelity == "reduced", ui.notice.text()
        assert record.known_omissions and record.loss_decision_hash and len(calls) == 1
        assert ui.conversation == original and ui.question.toPlainText() == draft
        assert ui._continuity_automatic == automatic_before  # The loss decision grants no strict/session permission.
        prepared = adapter.prepare(ui.inputs())
        assert any(record.text in item.text for item in prepared.shared.supplied_context)
        assert "Reduced fidelity" in prepared.preview.serialized_messages
        assert len(calls) == 1
        assert any(title == "Reduced-fidelity decision" for title, _, _ in ui._audit_records)
        assert any(title == "Conversation compaction provider dispatch" for title, _, _ in ui._audit_records)
        ui.inspect_continuity()
        from PySide6.QtWidgets import QLabel
        coverage = ui.continuity_inspector.findChild(QLabel, "llm_summary_coverage").text()
        assert "Fidelity Reduced" in coverage and f"Known lexical omissions {len(record.known_omissions)}" in coverage
        assert len(calls) == 1
    finally:
        panel.close()


@pytest.mark.parametrize("action", ["close", "decline", "draft", "attachment", "profile", "session"])
def test_refusal_and_binding_changes_never_dispatch(qt, tmp_path, action):
    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=True)
    original = ui.conversation
    try:
        dialog = open_loss(qt, ui)
        if action in {"close", "decline"}:
            dialog.reject()
        elif action == "draft":
            ui.question.setPlainText("Edited pending question")
        elif action == "attachment":
            path = adapter.project / "new.txt"
            path.write_text("Explicit independent document", encoding="utf-8")
            ui.invalidate()
            ui._attachments = (adapter.attachment(path),)
        elif action == "profile":
            ui.continuity_route_changed()
            dialog.remote_permission.setChecked(True)
            dialog.proceed.click()
        else:
            ui.clear_session(confirmed=True)
            assert ui.conversation != original
        assert not calls and ui._continuity_summary is None
        assert ui._continuity_state != "compacting"
        if action != "session":
            assert ui.conversation == original
    finally:
        panel.close()


def test_pin_preparation_is_local_and_protected(qt, tmp_path):
    panel, ui, _, calls = loss_case(qt, tmp_path)
    try:
        dialog = open_loss(qt, ui)
        dialog.pins.setPlainText(PIN)
        assert not dialog.proceed.isEnabled()
        dialog.prepare_pins.click()
        until(qt, lambda: ui._job is None)
        assert len(dialog.current[0].original.pins) == 1 and not calls
        dialog.proceed.click()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_summary is None and len(calls) == 1  # Fake omitted the protected quote.
        assert "protected" in ui.notice.text().lower()
        assert ui.context_recovery_actions["loss"] not in recovery_actions(ui)
    finally:
        panel.close()


def test_cancel_protected_quotes_refreshes_context(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QPushButton

    panel, ui, adapter, calls = loss_case(qt, tmp_path)
    entered, release, returned = threading.Event(), threading.Event(), threading.Event()
    original, draft = ui.conversation, ui.question.toPlainText()
    prepare = adapter.service.prepare_continuity

    def pause(*args, **kwargs):
        entered.set()
        try:
            assert release.wait(8)
            return prepare(*args, **kwargs)
        finally:
            returned.set()

    try:
        dialog = open_loss(qt, ui)
        monkeypatch.setattr(adapter.service, "prepare_continuity", pause)
        dialog.pins.setPlainText(PIN)
        dialog.prepare_pins.click()
        until(qt, entered.is_set)
        worker = ui._job
        assert worker is not None and ui._job_kind == "continuity_loss_pins"
        assert ui.request_context_summary.text().startswith("Preparing protected quotations locally")
        next(button for button in dialog.findChildren(QPushButton)
             if button.text() == "Cancel and keep the question").click()
        assert ui.reduced_compaction_dialog is None and worker.token.cancelled
        assert ui.request_context_summary.text().startswith("No Preview prepared")
        assert_terminal_controls(ui)
        release.set()
        until(qt, returned.is_set)
        assert ui.reduced_compaction_dialog is None and ui._continuity_summary is None
        assert ui.conversation == original and ui.question.toPlainText() == draft and not calls
        assert_terminal_controls(ui)
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("ending", ["cancel", "revoke", "draft", "switch"])
def test_loss_late_result_never_applied_and_dispatch_keeps_owner(qt, tmp_path, ending):
    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=True)
    entered, release, returned = threading.Event(), threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            entered.set()
            assert release.wait(5)
            returned.set()
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    original = ui.conversation
    try:
        dialog = open_loss(qt, ui)
        dialog.remote_permission.setChecked(True)
        dialog.proceed.click()
        until(qt, entered.is_set)
        if ending == "revoke":
            ui._continuity_consent.revoke()
        elif ending == "draft":
            ui.question.setPlainText("Edited draft")
        else:
            ui.cancel()
            if ending == "switch":
                ui.clear_session(confirmed=True)
        release.set()
        until(qt, returned.is_set)
        until(qt, lambda: ui._job is None)
        qt.processEvents()
        assert ui._continuity_summary is None and len(calls) == 1
        assert ui._continuity_state != "compacting"
        audit = (ui._sessions[original.conversation_id]["audit"] if ending == "switch" else ui._audit_records)
        assert any(title == "Conversation compaction provider dispatch" for title, _, _ in audit)
        assert not any(title == "Conversation compaction completed" for title, _, _ in audit)
    finally:
        release.set()
        panel.close()


def test_mandatory_documents_offer_document_actions_without_futile_compaction(qt, tmp_path):
    panel, ui, _, calls = panel_case(tmp_path)
    try:
        ui.show_error("continuity_mandatory_context_exceeds_budget")
        assert "cannot recover" in ui.notice.text()
        assert ui.context_recovery_actions["loss"] not in recovery_actions(ui)
        assert ui.context_recovery_actions["retry"] not in recovery_actions(ui)
        assert ui.context_recovery_primary.defaultAction() is ui.context_recovery_actions["documents"]
        assert not calls
        ui.show_error("continuity_generation_incomplete")
        assert ui.context_recovery_primary.defaultAction() is ui.context_recovery_actions["settings"]
        assert ui.context_recovery_actions["retry"] not in recovery_actions(ui)
        assert ui.context_recovery_actions["loss"] not in recovery_actions(ui)
    finally:
        panel.close()


def test_failed_reduced_result_preserves_previous_summary(qt, tmp_path):
    panel, ui, adapter, calls = loss_case(qt, tmp_path, previous=True)
    previous, original, draft = ui._continuity_summary, ui.conversation, ui.question.toPlainText()
    class Bad(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse("Malformed output", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Bad(route, calls)
    try:
        open_loss(qt, ui).proceed.click()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_summary == previous and ui.conversation == original
        assert ui.question.toPlainText() == draft and len(calls) == 2
    finally:
        panel.close()


def test_history_reopen_restores_originals_without_loss_state(qt, tmp_path, monkeypatch):
    from core.llm import contracts as c
    from core.llm.client import CancellationToken
    from tests.gui.test_workbench_llm_secondary_views import saving
    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=True)
    original, owner = ui.conversation, ui._continuity_consent
    state = adapter.service.state
    user = state.read(c.StateOwner.USER)
    user["privacy"]["persistent_payloads"] = True
    state.save(c.StateOwner.USER, user)
    saving(adapter)
    profile, _ = state.selected_profile()
    state.put(replace(profile, persistent_payloads=True))
    try:
        state.save_conversation(original, profile_id="fixture")
        dialog = open_loss(qt, ui)
        prepared, _ = dialog.current
        old_proposal = owner.propose_loss(prepared)
        dialog.reject()
        assert ui.close_session(confirmed=True)
        ui._history_records = state.list_conversations(adapter.project, summaries=True)[0]
        ui.history_list.clear()
        ui.history_list.addItems([record.title for record in ui._history_records])
        ui.history_list.setCurrentRow(0)
        def read_now(operation, delivered, *, history=False):
            assert history
            delivered(operation(CancellationToken()))
        monkeypatch.setattr(ui, "run_local", read_now)
        ui.open_conversation()
        assert ui.conversation == original and ui._continuity_consent.session_id != owner.session_id
        assert ui._continuity_summary is None and not ui._continuity_automatic
        assert not ui._attachments and not calls
        with pytest.raises(ValueError, match="expired"):
            ui._continuity_consent.approve_loss(adapter.service, prepared, old_proposal,
                explicit_loss=True, remote_confirmed=True)
    finally:
        panel.close()


def test_changed_visible_pins_cannot_accept_an_old_preparation(qt, tmp_path, monkeypatch):
    panel, ui, adapter, calls = loss_case(qt, tmp_path)
    entered, release = threading.Event(), threading.Event()
    try:
        dialog = open_loss(qt, ui)
        prepare = adapter.service.prepare_continuity
        def delayed(*args, **kwargs):
            entered.set()
            assert release.wait(4)
            return prepare(*args, **kwargs)
        monkeypatch.setattr(adapter.service, "prepare_continuity", delayed)
        dialog.pins.setPlainText(PIN)
        dialog.prepare_pins.click()
        until(qt, entered.is_set)
        assert dialog.pins.isReadOnly()
        # Simulate a programmatic replacement despite native editing being locked.
        dialog.pins.setPlainText("User reports 5 mg.")
        release.set()
        until(qt, lambda: ui._job is None)
        assert not dialog.proceed.isEnabled() and not calls
        assert not dialog.current[0].original.pins
    finally:
        release.set()
        panel.close()


def test_loss_dialog_scrolls_risks_and_escape_never_consents(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QScrollArea
    panel, ui, _, calls = loss_case(qt, tmp_path, remote=True)
    panel.resize(650, 900)
    panel.show()
    try:
        dialog = open_loss(qt, ui)
        qt.processEvents()
        assert dialog.height() <= dialog.screen().availableGeometry().height()
        assert dialog.findChild(QScrollArea) is not None
        assert not dialog.proceed.isEnabled() and not dialog.remote_permission.isChecked()
        capture = tmp_path / f"d3-loss-review-{qt.platformName()}-{dialog.devicePixelRatioF()}.png"
        assert dialog.grab().save(str(capture))
        print(f"D3_CAPTURE={capture}; QPA={qt.platformName()}; DPR={dialog.devicePixelRatioF()}")
        QTest.keyClick(dialog, Qt.Key.Key_Escape)
        assert ui.reduced_compaction_dialog is None and not calls
        assert ui._continuity_state != "compacting" and ui.question.toPlainText()
    finally:
        panel.close()


def test_existing_memory_recovery_keeps_its_own_primary_actions(qt, tmp_path):
    panel, ui, _, calls = panel_case(tmp_path)
    try:
        ui.show_error('required_memory_invalid:memory_origin_changed;memory_id="missing"')
        assert "Required memory" in ui.notice.text()
        assert not ui.blocker_controls.isHidden()
        assert ui.context_recovery_controls.isHidden() and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("replacement,accepted", [
    *((value, False) for value in PIN_SUBSTITUTIONS),
    *((value, True) for value in PIN_EQUIVALENTS),
])
def test_remote_recovery_enforces_complete_quantity_pin(qt, tmp_path, replacement, accepted):
    from core.llm import continuity
    from core.llm import contracts as c
    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=True, previous=True)
    # Only the first original contains the literal pin. Other source-known
    # quantities use permitted spacing, preventing raw quote ambiguity.
    turns = list(ui.conversation.turns)
    turns[12] = replace(turns[12], text=turns[12].text.replace(" mg", "   mg") + " " + PIN_ALTERNATIVES)
    ui.conversation = replace(ui.conversation, turns=tuple(turns))
    ui.refresh_session_selector()
    ui.compact_now()
    until(qt, lambda: ui._job is None)
    assert ui._last_continuity_diagnostic.startswith("continuity_required_detail_exceeds_target")
    previous, original, draft = ui._continuity_summary, ui.conversation, ui.question.toPlainText()
    authorizations = []
    authorize = adapter.service.authorize
    def capture(prepared, **kwargs):
        auth = authorize(prepared, **kwargs)
        authorizations.append((prepared, auth))
        return auth
    adapter.service.authorize = capture
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            prepared, auth = authorizations[-1]
            assert c.authorization_policy(prepared.preview, auth).allowed and auth.remote_egress_confirmed
            calls.append(kwargs)
            return LLMResponse(summary_text().replace("5 mg", replacement), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        assert len(calls) == 1  # Only the prior successful strict summary.
        dialog = open_loss(qt, ui)
        dialog.pins.setPlainText("5 mg")
        dialog.prepare_pins.click()
        until(qt, lambda: ui._job is None)
        assert dialog.current[0].original.pins[0].text == "5 mg"
        assert not dialog.remote_permission.isChecked() and not dialog.proceed.isEnabled()
        dialog.proceed.click()
        assert len(calls) == 1  # Loss acceptance cannot bypass remote permission.
        dialog.remote_permission.setChecked(True)
        dialog.proceed.click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui.conversation == original and ui.question.toPlainText() == draft
        assert ui._job is None and not ui.property("execution_active")
        if accepted:
            assert ui._continuity_state == "compacted" and ui._continuity_summary != previous
            assert "5mg" in continuity.quantities(ui._continuity_summary.text)
            assert "5mg" not in ui._continuity_summary.known_omissions
        else:
            assert ui._continuity_state == "failed" and ui._continuity_summary == previous
            assert ui._continuity_state != "compacted"
            rejected = [dict(sections) for title, sections, _ in ui._audit_records if title == "Compaction summary rejected"]
            assert rejected[-1]["Admission diagnostic"] == "continuity_mandatory_pin_missing"
        qt.processEvents()
        assert len(calls) == 2
    finally:
        panel.close()
