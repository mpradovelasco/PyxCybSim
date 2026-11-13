"""Ordinary remote Send permission through the Workbench with fake providers."""
import json
from dataclasses import replace
from threading import Event

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.generation_consent import (
    GENERATION_LIFETIME_SECONDS,
    MAX_GENERATION_REQUESTS,
    GenerationConsent,
)
from core.llm.profiles import digest
from core.llm.state import Conversation
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


def choose_session_preference(ui):
    index = ui.generation_confirmation.findData(c.RemoteGenerationConfirmation.SESSION)
    ui.generation_confirmation.setCurrentIndex(index)
    ui.generation_confirmation.activated.emit(index)


def ask(qt, ui, question):
    ui.question.setPlainText(question)
    ui.normal_send_button.click()
    until(qt, lambda: ui._job is None, timeout=8)


def approve(qt, ui):
    assert ui._consent_prepared is ui.prepared and ui.prepared is not None
    assert not ui.generation_offer.isHidden()
    ui.generation_offer.click()
    until(qt, lambda: ui._job is None, timeout=8)


def test_first_grant_and_plain_followup_are_deliberate_sends(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        state = adapter.service.state
        assert state.remote_generation_confirmation() is c.RemoteGenerationConfirmation.SESSION
        assert ui._generation_consent.status() is None and not calls
        ask(qt, ui, "Public fixture question")
        assert ui._consent_prepared is ui.prepared and not calls
        ui.consent_decline.click()
        assert not calls and ui._generation_consent.status() is None

        ask(qt, ui, "Public fixture question")
        approve(qt, ui)
        assert len(calls) == 1, ui.status.text()
        assert ui._generation_consent.status().remaining == 4
        assert "4 model-generation requests left" in ui.generation_badge.text()
        assert "expires in" in ui.generation_badge.text()
        assert ui.normal_send_button.text() == "Send public question"
        exchange = ui.conversation.turns
        ask(qt, ui, "Public follow-up")
        assert len(calls) == 2, ui.status.text()
        assert ui._consent_prepared is None
        assert ui._generation_consent.status().remaining == 3
        assert [(item["role"], item["text"]) for item in json.loads(calls[-1][1]["user"])["context"]] == [
            (turn.role, turn.text) for turn in exchange
        ]
        assert state.read(c.StateOwner.USER)["defaults"]["remote_generation_confirmation"] == "session"
        assert ui._continuity_consent.has_grant is False
    finally:
        panel.close()


def test_marked_confidential_draft_uses_exact_confirmation(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        ask(qt, ui, "First public question")
        approve(qt, ui)
        ask(qt, ui, "Confidential: sample from the study")
        assert len(calls) == 1
        assert ui._consent_prepared is ui.prepared and ui.generation_offer.isHidden()
        assert ui.normal_send_button.text() == "Send"
    finally:
        panel.close()


def test_approved_send_does_not_retry_provider_invocation(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    adapter.service.config = replace(adapter.service.config, max_retries=2)

    class TimeoutProvider(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            raise TimeoutError("Synthetic provider timeout")

    adapter.service._route_factory = lambda route: TimeoutProvider(route, calls)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        ask(qt, ui, "First public question")
        approve(qt, ui)
        assert len(calls) == 1
        assert "remote_generation_dispatch_not_authorized" in ui.result.toPlainText()
        assert ui._generation_consent.status().remaining == 4
    finally:
        panel.close()


def test_protected_context_and_its_reply_require_exact_approval(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        ask(qt, ui, "First public question")
        approve(qt, ui)
        protected = adapter.project / "private.txt"
        protected.write_text("Private fixture data", encoding="utf-8")
        ui._attachments = (adapter.attachment(protected),)
        ask(qt, ui, "Question with protected attachment")
        assert len(calls) == 1 and ui._consent_prepared is ui.prepared
        assert ui.generation_offer.isHidden()
        assert "Private fixture data" in ui.prepared.preview.serialized_messages
        ui.consent_accept.click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2
        ui._attachments = ()
        ask(qt, ui, "Follow-up with newly protected recent history")
        assert len(calls) == 2 and ui._consent_prepared is ui.prepared
        assert ui.generation_offer.isHidden()
        assert ui._generation_consent.status().remaining == 4
    finally:
        panel.close()


def test_switching_live_conversations_isolates_permission_and_close_revokes(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        ask(qt, ui, "First conversation question")
        approve(qt, ui)
        owner, original = ui._generation_consent, ui.conversation.conversation_id
        assert ui.clear_session(confirmed=True)
        ask(qt, ui, "Second conversation question")
        assert len(calls) == 1 and ui._generation_consent.status() is None
        ui.consent_decline.click()
        ui.session_selector.activated.emit(ui.session_selector.findData(original))
        assert ui._generation_consent is owner and owner.status().remaining == 4
        ask(qt, ui, "First conversation follow-up")
        assert len(calls) == 2
        assert ui.close_session(confirmed=True)
        assert owner.status() is None
    finally:
        panel.close()


def test_local_generation_never_requires_permission(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        choose_session_preference(ui)
        ask(qt, ui, "Local question")
        assert len(calls) == 1 and ui._consent_prepared is None
        assert ui._generation_consent.status() is None
    finally:
        panel.close()


def test_revoke_while_provider_constructs_prevents_invocation(qt, tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    entered, release, returned = Event(), Event(), Event()
    try:
        choose_session_preference(ui)
        ask(qt, ui, "First public question")
        approve(qt, ui)

        def factory(route):
            entered.set()
            assert release.wait(5)
            returned.set()
            return FakeProvider(route, calls)

        adapter.service._route_factory = factory
        ui.question.setPlainText("Public follow-up waiting to dispatch")
        ui.normal_send_button.click()
        until(qt, entered.is_set)
        ui.generation_revoke.click()
        release.set()
        until(qt, returned.is_set)
        assert len(calls) == 1
        assert ui._generation_consent.status() is None
        assert ui._job is None and not ui.property("execution_active")
    finally:
        release.set()
        panel.close()


def test_generation_request_count_expiry_and_exact_permit(tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    state = adapter.service.state
    state.set_remote_generation_confirmation(c.RemoteGenerationConfirmation.SESSION)
    record = Conversation.new(adapter.project)
    seconds = [20.0]
    owner = GenerationConsent(record.conversation_id, record.project, clock=lambda: seconds[0])
    first = adapter.prepare(LlmQuestionInput("Public question", conversation=record))
    other = adapter.prepare(LlmQuestionInput("Different public question", conversation=record))
    epoch = digest(state.profile_configuration())
    with pytest.raises(AssistanceError, match="explicit_send"):
        owner.begin(first.shared, explicit_action=False, approve=True)
    for index in range(MAX_GENERATION_REQUESTS):
        permit = owner.begin(first.shared, explicit_action=True, approve=index == 0)
        owner.check(permit, first.shared, epoch=epoch)
        with pytest.raises(AssistanceError, match="permission_expired"):
            owner.check(permit, other.shared, epoch=epoch)
        owner.finish(permit)
    assert owner.status().remaining == 0
    with pytest.raises(AssistanceError, match="permission_required"):
        owner.begin(first.shared, explicit_action=True)
    permit = owner.begin(first.shared, explicit_action=True, approve=True)
    seconds[0] += GENERATION_LIFETIME_SECONDS
    with pytest.raises(AssistanceError, match="permission_expired"):
        owner.check(permit, first.shared, epoch=epoch)
    assert owner.status() is None and not calls


@pytest.mark.parametrize("changed", [
    "project-policy", "user-policy", "user-preference", "model", "destination", "transport-fallback",
])
def test_stale_binding_requires_new_remote_approval(tmp_path, changed):
    adapter, calls = setup(tmp_path, remote=True)
    state = adapter.service.state
    state.set_remote_generation_confirmation(c.RemoteGenerationConfirmation.SESSION)
    record = Conversation.new(adapter.project)
    owner = GenerationConsent(record.conversation_id, record.project)
    inputs = LlmQuestionInput("Public question", conversation=record)
    first = adapter.prepare(inputs)
    permit = owner.begin(first.shared, explicit_action=True, approve=True)
    owner.finish(permit)
    if changed == "project-policy":
        project = state.read(c.StateOwner.PROJECT)
        project["context_policy"]["allow_remote"] = False
        state.save(c.StateOwner.PROJECT, project)
        project["context_policy"]["allow_remote"] = True
        state.save(c.StateOwner.PROJECT, project)
    elif changed == "user-policy":
        user = state.read(c.StateOwner.USER)
        user["privacy"]["allow_remote"] = False
        state.save(c.StateOwner.USER, user)
        user["privacy"]["allow_remote"] = True
        state.save(c.StateOwner.USER, user)
    elif changed == "user-preference":
        state.set_remote_generation_confirmation(c.RemoteGenerationConfirmation.EACH)
        state.set_remote_generation_confirmation(c.RemoteGenerationConfirmation.SESSION)
    elif changed == "model":
        inputs = replace(inputs, model_id="other-model")
    elif changed == "destination":
        profile, _ = state.selected_profile()
        route = profile.generation
        state.put(replace(profile, generation=replace(route,
            runtime=replace(route.runtime, endpoint="https://alternate.invalid"))))
    else:
        adapter.service.config = replace(adapter.service.config, local_endpoint_fallbacks=("responses",))
    current = adapter.prepare(inputs)
    assert owner.choice(current.shared) != "reuse"
    with pytest.raises(AssistanceError, match="permission_required"):
        owner.begin(current.shared, explicit_action=True)
    auth = adapter.service.authorize(first.shared, explicit_action=True, remote_egress_confirmed=True)
    if changed == "model":
        outcome = adapter.execute(first, auth, cancellation=CancellationToken(), generation_permission=(owner, permit))
        assert outcome.result.status is c.CompletionStatus.FAILED
    else:
        with pytest.raises(AssistanceError, match="stale_preparation"):
            adapter.execute(first, auth, cancellation=CancellationToken(), generation_permission=(owner, permit))
    assert not calls


def test_settings_privacy_navigation_reaches_remote_confirmation(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolButton

    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(420, 620)
    panel.show()
    ui = panel.execution
    try:
        settings = next(action for action in ui.more_menu.actions() if action.text() == "Assistant settings")
        settings.trigger()
        qt.processEvents()
        navigator = ui.settings_page.findChild(QToolButton, "llm_settings_section_navigation")
        actions = navigator.menu().actions()
        assert [action.text() for action in actions] == [
            "Models and providers", "Privacy and permissions", "Research and documents",
            "Workflows and sources", "Context and memory", "Conversation and History",
        ]
        actions[1].trigger()
        qt.processEvents()
        heading = QApplication.focusWidget()
        assert heading.accessibleName() == "Privacy and permissions"
        assert ui.settings_scroll.viewport().isAncestorOf(heading)
        remote_label = ui.settings_form.labelForField(ui.generation_confirmation)
        assert remote_label.buddy() is ui.generation_confirmation
        assert ui.settings_form.getWidgetPosition(heading)[0] + 2 == (
            ui.settings_form.getWidgetPosition(ui.generation_confirmation)[0]
        )
        QTest.keyClick(heading, Qt.Key.Key_Tab)
        assert ui.generation_confirmation.hasFocus()
        assert ui.generation_confirmation.currentData() == c.RemoteGenerationConfirmation.EACH.value
        assert ui._generation_consent.status() is None and not calls
        assert ui.settings_scroll.horizontalScrollBar().maximum() == 0

        actions[2].trigger()
        ui.research_settings_button.click()
        research = ui.research_page._settings_dialog
        assert research.isVisible() and research.windowTitle() == "Research Settings"
        research.reject()
        ui.pdf_settings_button.click()
        pdf = ui.research_page._pdf_settings_dialog
        assert pdf.isVisible() and pdf.windowTitle() == "Documents and PDF limits"
        pdf.reject()
        assert not calls and ui._generation_consent.status() is None
    finally:
        panel.close()
