"""Continuity product flow through the native coordinator, synthetic providers."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse
from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, until, widget
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_context_continuity import fixture, summary_text

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("ending", ["revoke", "draft"])
def test_remote_dispatch_audit_survives_cancelled_delivery(qt, tmp_path, ending):
    import threading

    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm import contracts as c
    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    entered, release, returned = threading.Event(), threading.Event(), threading.Event()
    authorized = []
    authorize = adapter.service.authorize
    def capture(prepared, **kwargs):
        auth = authorize(prepared, **kwargs)
        authorized.append((prepared, auth))
        return auth
    adapter.service.authorize = capture
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            prepared, auth = authorized[-1]
            assert c.authorization_policy(prepared.preview, auth).allowed
            ui._continuity_consent.check(prepared)
            calls.append("dispatch")
            entered.set()
            assert release.wait(5)
            returned.set()
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        original = ui.conversation
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, entered.is_set)
        if ending == "revoke":
            ui.revoke_compaction_grant.click()
        else:
            ui.question.setPlainText("Edited draft must survive")
        release.set()
        until(qt, returned.is_set)
        until(qt, lambda: any(title == "Conversation compaction provider dispatch" for title, _, _ in ui._audit_records))
        assert calls == ["dispatch"]
        assert ui._job is None and not ui.property("execution_active")
        assert ui._continuity_state == "cancelled"
        assert "Compacting" not in ui.context_status_button.text()
        assert ui.compact_now_button.isEnabled()
        assert ui._continuity_summary is None and ui.conversation == original
        if ending == "draft":
            assert ui.question.toPlainText() == "Edited draft must survive"
        receipts = [(title, sections) for title, sections, _ in ui._audit_records]
        assert any(title == "Conversation compaction cancelled" for title, _ in receipts)
        assert not any(title == "Conversation compaction completed" for title, _ in receipts)
        dispatch = next(sections for title, sections in receipts if title == "Conversation compaction provider dispatch")
        assert "result not accepted" in dict(dispatch)["Lifecycle"]
        assert summary_text() not in str(dispatch) and "5 mg" not in str(dispatch)
    finally:
        release.set()
        panel.close()


def test_cancel_before_provider_invocation_has_no_dispatch_receipt(qt, tmp_path):
    import threading
    panel, ui, adapter, calls = panel_case(tmp_path)
    constructing, release, returned = threading.Event(), threading.Event(), threading.Event()
    def factory(route):
        constructing.set()
        assert release.wait(5)
        returned.set()
        return FakeProvider(route, calls)
    adapter.service._route_factory = factory
    try:
        ui.compact_now()
        until(qt, constructing.is_set)
        assert ui.activity.text() == "Checking prepared compaction before provider dispatch…"
        ui.cancel()
        release.set()
        until(qt, returned.is_set)
        qt.processEvents()
        assert not calls
        assert not ui.activity.text() and ui.status.text().startswith("Cancelled.")
        assert not any(title == "Conversation compaction provider dispatch" for title, _, _ in ui._audit_records)
        assert any(title == "Conversation compaction authorized" for title, _, _ in ui._audit_records)
    finally:
        release.set()
        panel.close()


def test_context_help_describes_continuity_and_scoped_permission():
    from importlib.resources import files
    text = files("gui.pyxcybsim_workbench.resources.help").joinpath("assistant-workflows.md").read_text(encoding="utf-8")
    context = text.split("## Context\n", 1)[1].split("## Compaction", 1)[0]
    assert "never automatic" not in context
    for expected in ("Compact now", "Automatic compaction", "operational context automatically",
                     "permission scoped to this active conversation", "Ordinary questions, files, Sources, RAG, Scientific Memory, attachments"):
        assert expected in context


@pytest.mark.parametrize("delivery", ["observer", "queued"])
@pytest.mark.parametrize("destination", ["reopen", "reopen_inactive", "switch"])
def test_dispatch_notification_keeps_ram_owner(qt, tmp_path, monkeypatch, delivery, destination):
    import threading

    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm import contracts as c
    from core.llm.client import CancellationToken
    from tests.gui.test_workbench_llm_secondary_views import saving

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True, persistent=True)
    source, owner = ui.conversation, ui._continuity_consent
    state = saving(adapter)
    state.save_conversation(source, profile_id="fixture")
    paused, release_observer = threading.Event(), threading.Event()
    invoked, release_provider, returned = threading.Event(), threading.Event(), threading.Event()
    notifications = []
    record_dispatch = ui.record_continuity_dispatch
    def record(event):
        notifications.append(event)
        record_dispatch(event)
    monkeypatch.setattr(ui, "record_continuity_dispatch", record)
    execute = adapter.service.execute_continuity
    preparations = []
    def controlled(prepared, authorization, **kwargs):
        preparations.append(prepared)
        dispatch = kwargs["on_dispatch"]
        def observe(route):
            assert c.authorization_policy(prepared.preview, authorization).allowed
            owner.check(prepared)
            if delivery == "observer":
                paused.set()
                assert release_observer.wait(5)
            dispatch(route)  # Real Qt bridge, explicitly queued even on the UI thread.
        return execute(prepared, authorization, **{**kwargs, "on_dispatch": observe})
    monkeypatch.setattr(adapter.service, "execute_continuity", controlled)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append("dispatch")
            invoked.set()
            assert release_provider.wait(5)
            returned.set()
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    title = "Conversation compaction provider dispatch"
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        # Do not process Qt events: the observer is paused or its real notification
        # is already queued, and no receipt has yet been delivered.
        assert (paused if delivery == "observer" else invoked).wait(5)
        assert not notifications
        ui.cancel()
        if destination.startswith("reopen"):
            assert ui.close_session(confirmed=True)
            assert source.conversation_id not in ui._sessions
            ui._history_records = state.list_conversations(adapter.project, summaries=True)[0]
            ui.history_list.clear()
            ui.history_list.addItems([record.title for record in ui._history_records])
            ui.history_list.setCurrentRow(0)
            # Complete the real History read/delivery synchronously so replacement
            # precedes processing of the already queued Qt dispatch notification.
            def read_now(operation, delivered, *, history=False):
                assert history
                delivered(operation(CancellationToken()))
            monkeypatch.setattr(ui, "run_local", read_now)
            ui.open_conversation()
            assert ui.conversation == source
            assert ui._continuity_consent.session_id != owner.session_id
            assert not ui._continuity_automatic and ui._continuity_summary is None
            with pytest.raises(ValueError, match="compaction_session_consent_required"):
                ui._continuity_consent.check(preparations[0])
            if destination == "reopen_inactive":
                assert ui.clear_session(confirmed=True)
        else:
            assert ui.clear_session(confirmed=True)
            assert ui._sessions[source.conversation_id]["private"]["_continuity_consent"] is owner
        assert not notifications  # Closing/reopening/switching did not drain Qt.
        release_observer.set()
        assert invoked.wait(5)
        release_provider.set()
        assert returned.wait(5)
        until(qt, lambda: len(notifications) == 1)
        assert calls == ["dispatch"]
        assert ui._job is None and ui._continuity_state != "compacting"
        assert ui._continuity_summary is None
        assert state.read_conversation(adapter.project, source.conversation_id) == source
        assert not any(name == title for name, _, _ in ui._audit_records)
        snapshot = ui._sessions.get(source.conversation_id)
        if destination == "switch":
            assert sum(name == title for name, _, _ in snapshot["audit"]) == 1
            ui.switch_session(ui.session_selector.findData(source.conversation_id))
            assert ui._continuity_consent is owner and ui.conversation == source
            owner.check(preparations[0])
            assert sum(name == title for name, _, _ in ui._audit_records) == 1
        elif snapshot:
            assert snapshot["private"]["conversation"] == source
            assert snapshot["private"]["_continuity_summary"] is None
            assert not any(name == title for name, _, _ in snapshot["audit"])
        assert "5 mg" not in str(notifications)
    finally:
        release_observer.set()
        release_provider.set()
        panel.close()


def panel_case(tmp_path, *, remote=False, persistent=False):
    adapter, calls, source = fixture(tmp_path, remote=remote, persistent=persistent)
    panel = widget(adapter)
    ui = panel.execution
    ui.conversation = source
    ui.refresh_session_selector()
    ui.update_context_status()
    return panel, ui, ui.backend(), calls


def test_manual_one_click_summary_context_optional_inspection_and_originals(qt, tmp_path):
    panel, ui, adapter, calls = panel_case(tmp_path)
    try:
        original = ui.conversation
        first = replace(original.turns[0], text=original.turns[0].text + " µ café Δ " * 20)
        original = ui.conversation = replace(original, turns=(first, *original.turns[1:]))
        ui.compact_now_button.click()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_summary is not None, ui.status.text()
        assert len(calls) == 1 and ui.conversation == original
        assert ui._continuity_state == "compacted"
        historical = "".join(original.turns[ref.ordinal].text for ref in ui._continuity_summary.coverage)
        summary = ui._continuity_summary.text
        reduction = len(historical.encode("utf-8")) - len(summary.encode("utf-8"))
        assert reduction > 0 and reduction != len(historical) - len(summary)
        assert f"Historical text reduced by {reduction:,} UTF-8 bytes" in ui.context_usage.text()
        assert f"{reduction:,} fewer UTF-8 bytes" in ui.context_status_button.text()
        assert "Context budget not assessed" in ui.context_usage.text() and "%" not in ui.context_usage.text()
        assert "units saved" not in ui.context_status_button.toolTip()
        ui.question.setPlainText("Keep my pending question")
        assert ui.inputs().continuity == ui._continuity_summary
        ui.prepare_request()
        until(qt, lambda: ui._job is None)
        assert ui.prepared is not None and len(calls) == 1
        assert ui.prepared.shared.conversation_selection.eligible_pairs == 2
        details = ui.context_status_button.toolTip()
        assert f"{reduction:,} UTF-8 bytes" in details and "application input" in details and "%" not in details
        assert "Model capacity unverified" in ui.context_usage.text() and "reserved output" in details.lower()
        ui.invalidate()
        ui.inspect_continuity()
        assert ui.continuity_inspector.text.toPlainText() == summary_text()
        ui.continuity_inspector.reject()
        assert not adapter.service.state.history_policy(adapter.project)["enabled"]
    finally:
        panel.close()


def test_context_status_uses_qualified_window_and_separate_budget_quantities(qt, tmp_path, monkeypatch):
    panel, ui, adapter, calls = panel_case(tmp_path)
    prepare = adapter.prepare
    def qualified(inputs, **kwargs):
        value = prepare(inputs, **kwargs)
        assessment = value.preview.budget_assessment
        row = assessment.routes[0]
        cap = row.capability
        evidence = c.CapabilityEvidence(cap.route, cap.endpoint, cap.api_flavor, "fixture-v1", None,
            (), "2026-11-03", "2026-11-04", "synthetic", context_window=20_000)
        row = replace(row, capability=replace(cap, qualification=c.Support.SUPPORTED, evidence=evidence), context_window=20_000)
        preview = replace(value.preview, budget_assessment=replace(assessment, routes=(row,), capacity_complete=True))
        return replace(value, shared=replace(value.shared, preview=preview))
    monkeypatch.setattr(adapter, "prepare", qualified)
    try:
        ui.question.setPlainText("Preview the budget without sending")
        ui.prepare_request()
        until(qt, lambda: ui._job is None)
        assessment = ui.prepared.preview.budget_assessment
        row = assessment.routes[0]
        occupied = row.estimated_input_units + assessment.effective_output_tokens
        assert f"{occupied:,} budget units" in ui.context_usage.text()
        details = ui.context_status_button.accessibleDescription()
        assert "applicable qualified window of 20,000 tokens" in details
        assert f"{assessment.effective_output_tokens:,} reserved output tokens" in details
        assert f"{row.framing_units:,} framing units" in details and f"{row.margin_units:,} safety margin units" in details
        assert "Fit remains estimated" in details and "Historical text reduced" not in details
        assert not calls
    finally:
        panel.close()


def test_summary_inspector_counts_only_covered_pairs_and_describes_edits(qt, tmp_path):
    from PySide6.QtWidgets import QLabel, QPushButton

    panel, ui, _, calls = panel_case(tmp_path)
    try:
        original = ui.conversation
        failed = tuple(replace(turn, status="failed") for turn in original.turns[4:6])
        original = ui.conversation = replace(original, turns=(*original.turns[:4], *failed, *original.turns[6:]))
        ui.inspect_continuity()
        assert "No active summary" in ui.continuity_inspector.findChild(QLabel, "llm_summary_coverage").text()
        assert not calls
        ui.continuity_inspector.reject()
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        record = ui._continuity_summary
        assert record is not None and len(calls) == 1
        ui.inspect_continuity()
        inspector = ui.continuity_inspector
        coverage = inspector.findChild(QLabel, "llm_summary_coverage").text()
        assert "Covered complete exchanges: 5" in coverage and "1 and 12" in coverage
        assert "Compaction level Normal" in coverage and "Fidelity Strict" in coverage
        assert "Known lexical omissions 0" in coverage and "Semantic omissions cannot be fully determined" in coverage
        assert record.coverage[0].turn_id not in coverage and record.coverage[0].turn_hash not in coverage
        description = inspector.text.accessibleDescription()
        assert all(text in description for text in ("Recent exchanges stay intact", "all original messages remain available",
            "Attachments and explicitly selected documents", "Sources, RAG and Scientific Memory", "mention reflects the discussion only"))
        inspector.text.setPlainText(record.text + "\nPreserve the reported uncertainty.")
        next(button for button in inspector.findChildren(QPushButton) if button.text() == "Apply summary edit").click()
        assert ui._continuity_summary.coverage == record.coverage and ui.conversation == original
        ui.inspect_continuity()
        inspector = ui.continuity_inspector
        assert "Fidelity User-edited" in inspector.findChild(QLabel, "llm_summary_coverage").text()
        assert "UTF-8 bytes" not in ui.context_usage.text()
        next(button for button in inspector.findChildren(QPushButton) if button.text().startswith("Discard summary")).click()
        assert ui._continuity_summary is None and ui.conversation == original and len(calls) == 1
    finally:
        panel.close()


def test_remote_enable_once_then_multiple_compactions_revoke(qt, tmp_path):
    from PySide6.QtWidgets import QDialogButtonBox

    from tests.test_llm_history import adaptive_exchange
    panel, ui, _, calls = panel_case(tmp_path, remote=True)
    try:
        assert not ui._continuity_automatic
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        assert not calls
        dialog = ui.continuity_consent_dialog
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        assert ui._continuity_automatic and ui._continuity_consent.has_grant and not calls
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._continuity_summary, ui.status.text()
        assert ui._continuity_automatic
        ui.conversation = adaptive_exchange(ui.conversation)
        ui.refresh_session_selector()
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2, (ui.status.text(), ui._continuity_state, ui._continuity_automatic)
        assert ui._continuity_summary.generation == 2
        ui.automatic_compaction.setChecked(False)
        assert not ui._continuity_consent.has_grant
        ui.conversation = adaptive_exchange(ui.conversation)
        ui.refresh_session_selector()
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2
        ui.continuity_consent_dialog.reject()
    finally:
        panel.close()


def choose_confirmation(ui, preference):
    index = ui.compaction_confirmation.findData(preference)
    assert index >= 0
    ui.compaction_confirmation.setCurrentIndex(index)
    ui.compaction_confirmation.activated.emit(index)


@pytest.mark.parametrize("observe", [True, False], ids=["observed", "unobserved"])
def test_external_preference_round_trip_requires_fresh_session_approval(qt, tmp_path, observe):
    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm.state import StateStore
    from tests.test_llm_history import adaptive_exchange

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    other = StateStore(adapter.service.state.locations)
    def approve():
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: ui._job is None)
    def compact():
        ui.compact_now()
        until(qt, lambda: ui._job is None)
    try:
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        choose_confirmation(ui, c.CompactionConfirmation.SESSION)
        compact()
        approve()
        owner = ui._continuity_consent
        assert owner.has_grant and len(calls) == 1
        mode, revision = other.compaction_policy()
        assert mode is c.CompactionConfirmation.SESSION
        # Repeated reads and a same-value save preserve a valid grant.
        other.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
        assert other.compaction_policy() == (mode, revision)
        ui.conversation = adaptive_exchange(ui.conversation)
        compact()
        assert owner.has_grant and len(calls) == 2
        ui.conversation = adaptive_exchange(ui.conversation)
        other.set_compaction_confirmation(c.CompactionConfirmation.EACH)
        assert other.compaction_policy() == (c.CompactionConfirmation.EACH, revision + 1)
        if observe:
            compact()
            assert ui.compaction_confirmation.currentData() == c.CompactionConfirmation.EACH
            assert ui.continuity_consent_dialog.windowTitle() == "Authorize this compaction"
            assert not owner.has_grant
            ui.continuity_consent_dialog.reject()
            assert len(calls) == 2
        other.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
        assert other.compaction_policy() == (mode, revision + 2)
        compact()
        assert len(calls) == 2, "The old grant was replayed after restoring the preference"
        assert not owner.has_grant
        assert ui.continuity_consent_dialog.windowTitle() == "Review session compaction permission"
        approve()
        assert owner.has_grant and len(calls) == 3
    finally:
        panel.close()


def set_project_remote(store, allowed):
    project = store.read(c.StateOwner.PROJECT)
    project["context_policy"]["allow_remote"] = allowed
    store.save(c.StateOwner.PROJECT, project)


def set_session_policy(store, owner, allowed):
    if owner == "project":
        set_project_remote(store, allowed)
    else:
        store.set_compaction_confirmation(c.CompactionConfirmation.SESSION if allowed else c.CompactionConfirmation.EACH)


def test_project_policy_round_trip_requires_fresh_session_approval(qt, tmp_path):
    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm.state import StateStore
    from tests.test_llm_history import adaptive_exchange

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    other = StateStore(adapter.service.state.locations)
    def approve():
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: ui._job is None)
    try:
        set_project_remote(other, True)
        mode, revisions = other.strict_compaction_policy()
        assert not calls
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        approve()
        owner, summary = ui._continuity_consent, ui._continuity_summary
        assert owner.has_grant and summary is not None and len(calls) == 1
        set_project_remote(other, True)
        assert other.strict_compaction_policy() == (mode, revisions)
        ui.conversation = adaptive_exchange(ui.conversation)
        original = ui.conversation
        set_project_remote(other, False)
        assert other.strict_compaction_policy() == (mode, replace(revisions, project=revisions.project + 1))
        with pytest.raises(ValueError, match="remote"):
            other.selected_profile()
        set_project_remote(other, True)
        assert other.strict_compaction_policy() == (mode, replace(revisions, project=revisions.project + 2))
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1, "The old grant survived the unobserved PROJECT round trip"
        assert not owner.has_grant and ui._continuity_summary is summary
        assert ui.continuity_consent_dialog.windowTitle() == "Review session compaction permission"
        approve()
        assert owner.has_grant and len(calls) == 2
        assert ui._continuity_summary.generation == summary.generation + 1
        assert ui.conversation == original
    finally:
        panel.close()


def test_session_enablement_rejects_fallback_changed_by_second_store(qt, tmp_path):
    from PySide6.QtWidgets import QDialogButtonBox, QLabel

    from core.llm.state import StateStore

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    other = StateStore(adapter.service.state.locations)
    profile, _ = other.selected_profile("fixture")
    route = profile.generation
    def set_fallback(endpoint):
        other.put(replace(profile, fallback_routes=(replace(route, runtime=replace(route.runtime, endpoint=endpoint)),)))
    def review(endpoint):
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        dialog = ui.continuity_consent_dialog
        assert endpoint in dialog.findChild(QLabel).text()
        return dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok)
    try:
        original = ui.conversation
        ui.question.setPlainText("Preserve this draft")
        set_fallback("https://first-fallback.invalid")
        accept = review("first-fallback.invalid")
        set_fallback("https://changed-fallback.invalid")
        accept.click()
        until(qt, lambda: ui._job is None)
        assert ui.continuity_consent_dialog is None
        assert not calls and not ui._continuity_consent.has_grant
        assert not ui.automatic_compaction.isChecked()
        assert "configuration changed" in ui.status.text().lower()
        assert "enabled" not in ui.status.text().lower()
        assert ui.conversation == original and ui.question.toPlainText() == "Preserve this draft"
        review("changed-fallback.invalid").click()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_consent.has_grant and ui.automatic_compaction.isChecked() and not calls
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._continuity_summary
    finally:
        panel.close()


@pytest.mark.parametrize(("policy_owner", "round_trip"), [("user", False), ("user", True), ("project", True)])
def test_pre_dispatch_policy_change_revokes_pending_session_grant(qt, tmp_path, monkeypatch, policy_owner, round_trip):
    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm.state import StateStore

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    other = StateStore(adapter.service.state.locations)
    factory = adapter.service._route_factory
    def change_during_setup(route):
        set_session_policy(other, policy_owner, False)
        if round_trip:
            set_session_policy(other, policy_owner, True)
        return factory(route)
    try:
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        choose_confirmation(ui, c.CompactionConfirmation.SESSION)
        set_session_policy(other, policy_owner, True)
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        assert ui._continuity_consent.has_grant
        _, revisions = other.strict_compaction_policy()
        monkeypatch.setattr(adapter.service, "_route_factory", change_during_setup)
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        expected = c.CompactionConfirmation.SESSION if round_trip else c.CompactionConfirmation.EACH
        advance = 2 if round_trip else 1
        expected_revisions = replace(revisions, **{policy_owner: getattr(revisions, policy_owner) + advance})
        assert other.strict_compaction_policy() == (expected, expected_revisions)
        assert not ui._continuity_consent.has_grant and not calls
        set_session_policy(other, policy_owner, True)
        monkeypatch.setattr(adapter.service, "_route_factory", factory)
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert ui.continuity_consent_dialog and not calls
        ui.continuity_consent_dialog.reject()
    finally:
        panel.close()


@pytest.mark.parametrize("policy_owner", ["user", "project"])
def test_late_strict_summary_rejected_after_policy_round_trip(qt, tmp_path, monkeypatch, policy_owner):
    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm import continuity
    from core.llm.state import StateStore

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    other = StateStore(adapter.service.state.locations)
    from_generated = continuity.from_generated
    def change_after_generation(*args, **kwargs):
        record = from_generated(*args, **kwargs)
        set_session_policy(other, policy_owner, False)
        set_session_policy(other, policy_owner, True)
        return record
    monkeypatch.setattr(continuity, "from_generated", change_after_generation)
    try:
        set_session_policy(other, policy_owner, True)
        original = ui.conversation
        ui.question.setPlainText("Keep my question")
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1  # Already dispatched before the policy change.
        assert ui._continuity_summary is None and not ui._continuity_consent.has_grant
        assert ui.conversation == original and ui.question.toPlainText() == "Keep my question"
    finally:
        panel.close()


@pytest.mark.parametrize("remote", [False, True])
def test_ask_each_time_separates_automatic_setting_from_permission(qt, tmp_path, remote):
    from PySide6.QtWidgets import QDialogButtonBox, QPlainTextEdit, QPushButton

    panel, ui, adapter, calls = panel_case(tmp_path, remote=remote)
    try:
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        assert adapter.service.state.compaction_confirmation() is c.CompactionConfirmation.EACH
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        assert ui.automatic_compaction.isChecked() and not ui._continuity_consent.has_grant
        assert not calls and getattr(ui, "continuity_consent_dialog", None) is None
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        if remote:
            dialog = ui.continuity_consent_dialog
            assert not calls
            details = next(button for button in dialog.findChildren(QPushButton)
                if button.text() == "Inspect exact compaction payload")
            details.click()
            assert "synthetic.modelspec" in dialog.findChild(QPlainTextEdit).toPlainText()
            assert not calls
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._continuity_summary
        assert not ui._continuity_consent.has_grant
        if remote:
            ui.compact_now()
            until(qt, lambda: ui._job is None)
            assert ui.continuity_consent_dialog and len(calls) == 1
            stale = ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok)
            ui.question.setPlainText("New pending question")
            stale.click()  # Qt has not yet processed deletion of the rejected dialog.
            assert ui.continuity_consent_dialog is None and ui._job is None and len(calls) == 1
    finally:
        panel.close()


def test_changed_fallback_blocks_an_already_prepared_remote_compaction(qt, tmp_path):
    from PySide6.QtWidgets import QDialogButtonBox, QLabel

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    state = adapter.service.state
    profile, _ = state.selected_profile("fixture")
    route = profile.generation
    def set_fallback(endpoint):
        state.put(replace(profile, fallback_routes=(replace(route, runtime=replace(route.runtime, endpoint=endpoint)),)))
    try:
        set_fallback("https://first-fallback.invalid")
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        dialog = ui.continuity_consent_dialog
        assert "first-fallback.invalid" in dialog.findChild(QLabel).text()
        set_fallback("https://changed-fallback.invalid")
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: ui._job is None)
        assert not calls and not ui._continuity_consent.has_grant and ui._continuity_summary is None
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert "changed-fallback.invalid" in ui.continuity_consent_dialog.findChild(QLabel).text()
        ui.continuity_consent_dialog.reject()
        assert not calls
    finally:
        panel.close()


@pytest.mark.parametrize(("policy_owner", "round_trip"), [
    ("user", False), ("user", True), ("project", False), ("project", True),
])
def test_pending_session_dialog_expires_when_saved_policy_changes(qt, tmp_path, policy_owner, round_trip):
    from PySide6.QtWidgets import QDialogButtonBox

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    try:
        state = adapter.service.state
        set_session_policy(state, policy_owner, True)
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        dialog = ui.continuity_consent_dialog
        set_session_policy(state, policy_owner, False)
        if round_trip:
            set_session_policy(state, policy_owner, True)
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        assert ui.continuity_consent_dialog is None and ui._job is None
        expected = c.CompactionConfirmation.EACH if policy_owner == "user" and not round_trip else c.CompactionConfirmation.SESSION
        assert ui.compaction_confirmation.currentData() == expected
        assert not ui._continuity_consent.has_grant and not calls
        assert "grant recorded" not in ui.status.text().lower()
    finally:
        panel.close()


def test_workbench_close_revokes_live_session_grants_but_dock_hide_keeps_owner(case, qt):
    from PySide6.QtWidgets import QDialogButtonBox

    window, ui, _, calls = case
    def allow():
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        return ui._continuity_consent
    first = allow()
    window._toggle_assistant(False)
    window._toggle_assistant(True)
    assert first.has_grant and ui._continuity_consent is first
    assert ui.clear_session()
    second = allow()
    assert first.has_grant and second.has_grant
    assert window.close()
    assert not first.has_grant and not second.has_grant and not calls


@pytest.mark.parametrize("change", ["model", "profile", "preference"])
def test_scope_changes_revoke_existing_session_permission(qt, tmp_path, change):
    from PySide6.QtWidgets import QDialogButtonBox

    panel, ui, adapter, calls = panel_case(tmp_path, remote=True)
    try:
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        owner = ui._continuity_consent
        assert owner.has_grant and not calls
        if change == "model":
            ui.model.setEditText("changed-model")
        elif change == "profile":
            state = adapter.service.state
            profile, _ = state.selected_profile("fixture")
            state.put(replace(profile, profile_id="other"))
            ui.profile.addItem("other")
            ui.profile.setCurrentText("other")
        else:
            original = ui.conversation.conversation_id
            assert ui.clear_session(confirmed=True)
            assert not ui._continuity_consent.has_grant
            choose_confirmation(ui, c.CompactionConfirmation.EACH)
            choose_confirmation(ui, c.CompactionConfirmation.SESSION)
            ui.switch_session(ui.session_selector.findData(original))
            assert ui._continuity_consent is owner
        assert not owner.has_grant and not ui.automatic_compaction.isChecked()
        assert not calls
    finally:
        panel.close()


@pytest.mark.parametrize("remote", [False, True])
def test_automatic_preserves_pending_question_and_shows_activity(qt, tmp_path, monkeypatch, remote):
    from threading import Event

    from PySide6.QtWidgets import QDialogButtonBox

    panel, ui, adapter, calls = panel_case(tmp_path, remote=remote)
    panel.show()
    resume, compacting, generating = Event(), Event(), Event()
    resume_release, compact_release, answer_release = Event(), Event(), Event()
    # Use the actual RDX omission signal, without relying on fixture model capacity.
    prepare = adapter.prepare
    def omitted(inputs, **kwargs):
        if kwargs.get("continuity_update") is not None and ui._continuity_summary is not None:
            resume.set()
            assert resume_release.wait(8)
        value = prepare(inputs, **kwargs)
        if inputs.continuity is None:
            selection = replace(value.shared.conversation_selection, omitted_pairs=1)
            return replace(value, shared=replace(value.shared, conversation_selection=selection))
        return value
    monkeypatch.setattr(adapter, "prepare", omitted)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            if "conversation_continuity" in kwargs["system"]:
                compacting.set()
                assert compact_release.wait(8)
                text = summary_text()
            else:
                generating.set()
                assert answer_release.wait(8)
                text = "The pending question was answered."
            return LLMResponse(text, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        if remote:
            choose_confirmation(ui, c.CompactionConfirmation.EACH)
            ui.automatic_compaction.setChecked(True)
            until(qt, lambda: ui._job is None)
        ui.question.setPlainText("The exact original pending question")
        ui.chat_send()
        assert ui.activity.isVisible() and ui.activity.text() == "Preparing conversation context…"
        assert not calls
        if remote:
            until(qt, lambda: getattr(ui, "continuity_consent_dialog", None) is not None, timeout=8)
            assert not calls and ui.activity.text() == "Waiting for remote compaction approval…"
            ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: compacting.is_set() and ui.activity.text() == "Compacting earlier conversation…", timeout=8)
        assert ui.activity.isVisible() and ui.activity.accessibleDescription() == ui.activity.text()
        assert len(calls) == 1
        compact_release.set()
        until(qt, resume.is_set, timeout=8)
        assert ui.activity.isVisible() and ui.activity.text() == "Resuming the pending request…"
        assert len(calls) == 1 and ui._continuity_summary is not None
        resume_release.set()
        if remote:
            until(qt, lambda: ui._consent_prepared is not None, timeout=8)
            assert len(calls) == 1 and ui.activity.text() == "Waiting for remote request approval…"
            ui.consent_accept.click()
        until(qt, lambda: generating.is_set() and ui.activity.text() == "Generating the ordinary answer…", timeout=8)
        assert ui.activity.isVisible()
        answer_release.set()
        until(qt, lambda: ui._job is None, timeout=8)
        assert ui._continuity_summary is not None, ui.status.text()
        assert len(calls) == 2, ui.status.text()
        assert ui.conversation.turns[-2].text == "The exact original pending question"
        assert ui.conversation.turns[-1].text == "The pending question was answered."
        assert ui.status.text().startswith("completed.")
    finally:
        for release in (compact_release, resume_release, answer_release):
            release.set()
        panel.close()


def test_sessions_isolate_summary_consent_and_level(qt, tmp_path):
    panel, ui, _, _ = panel_case(tmp_path)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        record = ui._continuity_summary
        ui.compaction_level.setCurrentText("Light")
        ui.clear_session(confirmed=True)
        assert ui._continuity_summary is None and not ui._continuity_automatic
        ui.switch_session(ui.session_selector.findData(record.conversation_id))
        assert ui._continuity_summary == record
        assert ui.compaction_level.currentText() == "Light"
        assert ui.inputs().continuity == record
    finally:
        panel.close()


def test_failed_auto_compaction_preserves_question_and_never_automatically_retries(qt, tmp_path, monkeypatch):
    panel, ui, adapter, calls = panel_case(tmp_path)
    prepare = adapter.prepare
    def omitted(inputs, **kwargs):
        p = prepare(inputs, **kwargs)
        return replace(p, shared=replace(p.shared, conversation_selection=replace(p.shared.conversation_selection, omitted_pairs=1)))
    monkeypatch.setattr(adapter, "prepare", omitted)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse("Generic incomplete-quality prose", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        source = ui.conversation
        ui.question.setPlainText("Preserve this pending scientific question")
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_summary is None and ui.conversation == source
        assert ui.question.toPlainText() == "Preserve this pending scientific question"
        assert ui._continuity_state == "failed" and len(calls) == 1
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1
        assert "continuity_" not in ui.context_usage.text()
    finally:
        panel.close()


def test_cancel_discards_late_compaction_delivery_in_another_session(qt, tmp_path):
    import threading
    panel, ui, adapter, calls = panel_case(tmp_path)
    entered, release, returned = threading.Event(), threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            entered.set()
            assert release.wait(3)
            returned.set()
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        source = ui.conversation
        ui.compact_now()
        until(qt, entered.is_set)
        ui.cancel()
        assert ui._continuity_state != "compacting"
        ui.clear_session(confirmed=True)
        current = ui.conversation
        release.set()
        until(qt, returned.is_set)
        qt.processEvents()
        assert ui._continuity_summary is None and ui.conversation == current
        old = ui._sessions[source.conversation_id]["private"]
        assert old["_continuity_summary"] is None and old["conversation"] == source
        assert any(title == "Conversation compaction provider dispatch"
            for title, _, _ in ui._sessions[source.conversation_id]["audit"])
        assert not any(title == "Conversation compaction provider dispatch" for title, _, _ in ui._audit_records)
        assert len(calls) == 1
    finally:
        release.set()
        panel.close()


def test_remote_permission_rejection_does_not_stick(qt, tmp_path):
    panel, ui, _, calls = panel_case(tmp_path, remote=True)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        ui.continuity_consent_dialog.reject()
        assert ui._continuity_state != "compacting" and not calls
        assert not ui.activity.text() and "permission declined" in ui.status.text()
    finally:
        panel.close()


def test_automatic_compaction_resumes_final_rag_send_without_duplicate_embeddings(qt, tmp_path, monkeypatch):
    from core.llm import contracts as c
    panel, ui, adapter, calls = panel_case(tmp_path)
    evidence = adapter.project / "selected-evidence.md"
    evidence.write_text("Explicit synthetic evidence", encoding="utf-8")
    prepare = adapter.prepare
    def omitted(inputs, **kwargs):
        p = prepare(inputs, **kwargs)
        if p.preview.action is c.Action.SEND and inputs.continuity is None:
            return replace(p, shared=replace(p.shared,
                conversation_selection=replace(p.shared.conversation_selection, omitted_pairs=1)))
        return p
    monkeypatch.setattr(adapter, "prepare", omitted)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(("generation", kwargs))
            text = summary_text() if "conversation_continuity" in kwargs["system"] else "Answer to the original evidence question."
            return LLMResponse(text, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        ui.question.setPlainText("The original evidence question")
        ui.rag.setChecked(True)
        ui.sources.setPlainText(str(evidence))
        ui.dimension.setValue(2)
        ui.windows.setText('{"fixture":64000}')
        for count in (1, 2, 4):
            ui.chat_send()
            until(qt, lambda: ui._job is None, timeout=8)
            assert len(calls) == count, ui.status.text()
        assert [kind for kind, _ in calls] == ["embedding", "embedding", "generation", "generation"]
        assert ui._continuity_summary is not None
        assert ui.conversation.turns[-2].text == "The original evidence question"
        assert ui.conversation.turns[-1].text == "Answer to the original evidence question."
    finally:
        panel.close()


def test_fully_covered_near_limit_admitted_question_continues(qt, tmp_path, monkeypatch):
    from core.llm import continuity
    (tmp_path / "local").mkdir()
    panel, ui, adapter, calls = panel_case(tmp_path / "local")
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        before = ui._continuity_summary
        monkeypatch.setattr(continuity, "budget_status", lambda p: continuity.ContextStatus("near limit", "near limit", True))
        ui.question.setPlainText("This already admitted question must continue")
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert ui._continuity_summary == before and len(calls) == 2
        assert ui.conversation.turns[-2].text == "This already admitted question must continue"
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_ux3_2s_r1_settings_wheel_preserves_compaction_policy_and_grant(case, qt, theme):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QCheckBox, QDialogButtonBox

    window, ui, adapter, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    ui.automatic_compaction.setChecked(True)
    until(qt, lambda: ui._job is None)
    ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
    owner = ui._continuity_consent
    assert owner.has_grant and ui.automatic_compaction.isChecked()
    preference = adapter.service.state.compaction_confirmation()
    saved_state = adapter.service.state.read(c.StateOwner.USER)
    summary = ui._continuity_summary
    ui.navigate(1)
    scroll = ui.settings_scroll
    top = ui.window()
    QApplication.setActiveWindow(top)
    advanced = next(box for box in scroll.findChildren(QCheckBox) if "advanced context" in box.text())
    advanced.setChecked(True)
    qt.processEvents()

    for control in (ui.compaction_level, ui.compaction_confirmation, ui.dimension):
        value = control.value if control is ui.dimension else control.currentIndex
        before = value()
        for focused in (False, True):
            (control if focused else ui.project).setFocus()
            scroll.ensureWidgetVisible(control, 0, 24)
            qt.processEvents()
            assert control.hasFocus() is focused
            bar = scroll.verticalScrollBar()
            position = bar.value()
            # Up would decrease a focused combo's current index. At zero, down
            # exercises the numeric field's ability to scroll instead of edit.
            delta = 120 if control is not ui.dimension else -120
            QTest.wheelEvent(top.windowHandle(), control.mapTo(top, control.rect().center()), QPoint(0, delta))
            qt.processEvents()
            assert value() == before and bar.value() != position

    assert adapter.service.state.read(c.StateOwner.USER) == saved_state
    assert adapter.service.state.compaction_confirmation() is preference
    assert ui.automatic_compaction.isChecked() and owner.has_grant
    assert ui._continuity_summary is summary and ui._job is None and not calls

    ui.dimension.setFocus()
    QTest.keyClick(ui.dimension, Qt.Key.Key_Up)
    assert ui.dimension.value() == 1
    level = ui.compaction_level
    level.setFocus()
    original = level.currentIndex()
    QTest.keyClick(level, Qt.Key.Key_Down)
    assert level.currentIndex() == original + 1
    consent = ui.compaction_confirmation
    consent.showPopup()
    until(qt, consent.view().isVisible)
    other = consent.findData(c.CompactionConfirmation.EACH)
    index = consent.model().index(other, 0)
    QTest.mouseClick(consent.view().viewport(), Qt.MouseButton.LeftButton,
                     pos=consent.view().visualRect(index).center())
    assert consent.currentIndex() == other
    assert adapter.service.state.compaction_confirmation() is c.CompactionConfirmation.EACH
    assert not owner.has_grant and not ui.automatic_compaction.isChecked() and not calls


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_continuity_controls_keyboard_summary_and_originals(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialogButtonBox, QLabel

    from tests.test_llm_history import adaptive_exchange
    window, ui, adapter, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    window._assistant_dock.setFloating(floating)
    for _ in range(8):
        ui.conversation = adaptive_exchange(ui.conversation)
    turns = list(ui.conversation.turns)
    turns[0] = replace(turns[0], text="User reports 5 mg. " + "synthetic context " * 80)
    turns[1] = replace(turns[1], text="Unverified 7 mg. " + "unverified detail " * 70)
    ui.conversation = replace(ui.conversation, turns=tuple(turns))
    ui.refresh_session_selector()
    for turn in ui.conversation.turns:
        ui.session.append_turn(turn.turn_id, turn.role, turn.text)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    ui.compact_now_button.setFocus()
    QTest.keyClick(ui.compact_now_button, Qt.Key.Key_Space)
    until(qt, lambda: ui._job is None)
    ui.continuity_consent_dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
    until(qt, lambda: ui._job is None)
    assert ui._continuity_summary is not None, ui.status.text()
    assert len(ui.conversation.turns) == 16 and len(calls) == 1
    assert ui.compaction_notice.isHidden() and ui.history_auto_compact.isHidden()
    qt.processEvents()
    from PySide6.QtGui import QPalette
    foreground = ui.automatic_compaction.palette().color(QPalette.ColorRole.WindowText)
    background = ui.question.palette().color(QPalette.ColorRole.Base)
    assert abs(foreground.lightness() - background.lightness()) > 90
    context_details = ui.context_summary_button.toolTip()
    assert "Accumulated summary: 6 old exchanges represented" in context_details
    assert "Recent conversation: 4 eligible completed messages" in context_details
    for control in (ui.context_status_button, ui.automatic_compaction, ui.compact_now_button):
        assert control.isVisible()
        assert control.geometry().left() >= 0 and control.geometry().right() <= ui.chat_controls.width()
    assert "fewer UTF-8 bytes" in ui.context_status_button.text() and ui.activity.isHidden()
    assert ui.session.viewport().height() >= 180
    ui.context_status_button.setFocus()
    QTest.keyClick(ui.context_status_button, Qt.Key.Key_Space)
    inspector = ui.continuity_inspector
    assert inspector.isVisible() and inspector.text.toPlainText() == summary_text()
    qt.processEvents()
    for name in ("llm_summary_scope", "llm_summary_coverage", "llm_summary_metrics"):
        label = inspector.findChild(QLabel, name)
        assert label.isVisible() and label.height() >= label.heightForWidth(label.width())
    assert inspector.text.height() >= 120
    inspector.text.setFocus()
    QTest.keyClick(inspector.text, Qt.Key.Key_Tab)
    assert not inspector.text.hasFocus()
    path = tmp_path / f"summary-{theme}-{floating}-{qt.platformName()}.png"
    assert inspector.grab().save(str(path))
    print(f"SUMMARY_CAPTURE={path}; QPA={qt.platformName()}; DPR={inspector.devicePixelRatioF()}")
    QTest.keyClick(inspector, Qt.Key.Key_Escape)
    assert ui.continuity_inspector is None
    path = tmp_path / f"continuity-{theme}-{floating}-{qt.platformName()}.png"
    assert ui.grab().save(str(path))
    print(f"CONTINUITY_CAPTURE={path}; QPA={qt.platformName()}; DPR={ui.devicePixelRatioF()}")
    ui.navigate(1)
    preference = ui.compaction_confirmation
    assert preference.isVisible() and preference.accessibleDescription()
    preference.setFocus()
    QTest.keyClick(preference, Qt.Key.Key_Up)
    assert preference.currentData() == c.CompactionConfirmation.EACH
    assert not ui._continuity_consent.has_grant and len(calls) == 1


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_settings_collapse_and_recovery_actions(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtWidgets import QToolButton

    window, ui, adapter, calls = case
    dock = window._assistant_dock
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock.setFloating(floating)
    if not floating:
        window.resize(1840, 900)
    state = adapter.service.state
    before = state.export(c.StateOwner.USER), state.export(c.StateOwner.PROJECT)
    ui.question.setPlainText("A draft kept while inspecting Settings")
    assert "Awaiting budget assessment" in ui.context_status_button.text()
    assert "not been assessed" in ui.context_status_button.toolTip()

    for width in (480, 820):
        if floating:
            dock.resize(width, 720)
        else:
            if width == 820:
                # Make room within the high-DPI desktop using the Workbench's
                # ordinary panel controls.
                for name in ("quick_toggle_project_tree", "quick_toggle_monitor"):
                    button = window.findChild(QToolButton, name)
                    if button.isChecked():
                        button.click()
                qt.processEvents()
            window.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
        ui.navigate(1)
        qt.processEvents()
        if width == 480:
            narrow_width = ui.width()
        else:
            assert ui.width() >= narrow_width + 120
        assert ui.history_storage_settings.isHidden()
        assert ui.history_usage_button.isHidden() or not ui.history_usage_button.isVisible()
        for ordinary in (ui.compaction_level, ui.settings_automatic_compaction, ui.compaction_confirmation):
            ui.settings_scroll.ensureWidgetVisible(ordinary)
            assert ordinary.isVisible() and ordinary.visibleRegion().boundingRect().width() == ordinary.width()
        assert ui.settings_automatic_compaction.isChecked() == ui.automatic_compaction.isChecked()
        foreground = ui.settings_automatic_compaction.palette().color(QPalette.ColorRole.WindowText)
        background = ui.question.palette().color(QPalette.ColorRole.Base)
        assert abs(foreground.lightness() - background.lightness()) > 90
        ui.settings_scroll.ensureWidgetVisible(ui.history_storage_toggle)
        assert ui.history_storage_toggle.visibleRegion().boundingRect().width() > 0
        if width == 480:
            path = tmp_path / f"sf-settings-{theme}-{floating}.png"
            assert ui.grab().save(str(path))
            print(f"SF_SETTINGS_CAPTURE={path}; QPA={qt.platformName()}; DPR={ui.devicePixelRatioF()}")
        ui.history_storage_toggle.click()
        qt.processEvents()
        assert ui.history_storage_settings.isVisible()
        ui.settings_scroll.ensureWidgetVisible(ui.history_usage_button)
        assert ui.history_usage_button.visibleRegion().boundingRect().width() == ui.history_usage_button.width()
        assert ui.settings_scroll.horizontalScrollBar().maximum() == 0
        assert ui._history_usage is None and ui._job is None
        ui.history_storage_toggle.click()
        ui.navigate(0)
        ui.show_context_recovery("continuity_summary_exceeds_limit", primary=True)
        qt.processEvents()
        assert ui.context_recovery_primary.isVisible()
        assert ui.context_recovery_primary.geometry().right() < ui.context_recovery_more.geometry().left()
        assert ui.context_recovery_more.geometry().right() < ui.context_recovery_controls.width()
        assert [action.text() for action in ui.context_recovery_more.menu().actions()] == ["Inspect Audit"]
        assert "Light" not in ui.notice.text()
        ui.context_recovery_controls.hide()
        ui.notice.hide()
        print(f"SF_LAYOUT={theme},{floating}; target={width}; width={ui.width()}; DPR={ui.devicePixelRatioF()}")
    assert before == (state.export(c.StateOwner.USER), state.export(c.StateOwner.PROJECT))
    assert ui.question.toPlainText() == "A draft kept while inspecting Settings"
    assert not calls and not ui.property("execution_active")
