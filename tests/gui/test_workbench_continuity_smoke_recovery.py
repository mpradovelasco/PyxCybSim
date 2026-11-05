"""Post-smoke deterministic reproductions; no real-model qualification."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.providers.base import IncompleteGeneration, LLMResponse
from tests.gui.test_workbench_context_continuity import choose_confirmation, panel_case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, until, widget
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_context_continuity import fixture, short_dialogue, summary_1015, summary_text
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def assert_terminal_controls(ui):
    assert ui._job is None and not ui.property("execution_active")
    assert not ui.activity.text() and "Local/listing operation active" not in ui.request_context_summary.text()
    assert ui._job_kind == "" and ui._lifetime["job"] is None
    assert not ui._automatic_send and not ui.cancel_button.isEnabled()
    assert ui.compact_now_button.isEnabled() and ui.normal_send_button.isEnabled()
    assert ui.prepare_button.isEnabled() and ui.session_selector.isEnabled()


@pytest.mark.parametrize("ending", ["invalid", "provider", "accepted", "refused"])
def test_manual_compaction_terminal_controls(qt, tmp_path, ending):
    panel, ui, adapter, calls = panel_case(tmp_path, remote=ending == "refused")
    original = ui.conversation
    ui.question.setPlainText("A draft for the next ordinary question")

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            if ending == "provider":
                raise ConnectionError("Synthetic provider failure")
            return LLMResponse("Missing summary sections" if ending == "invalid" else summary_text(),
                               kwargs["model"], {})

    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None, timeout=8)
        if ending == "refused":
            dialog = ui.continuity_consent_dialog
            assert dialog is not None and not ui.normal_send_button.isEnabled() and ui.cancel_button.isEnabled()
            dialog.reject()
            assert not calls
        else:
            assert len(calls) == 1
        assert_terminal_controls(ui)
        assert ui.conversation == original and ui.question.toPlainText() == "A draft for the next ordinary question"
        assert (ui._continuity_summary is not None) == (ending == "accepted")
        assert ("COMPACTED" if ending == "accepted" else "FAILED") in str(ui._audit_records)
        if ending != "refused":
            adapter.service._route_factory = lambda route: FakeProvider(route, calls)
            ui.chat_send()
            until(qt, lambda: ui._job is None)
            assert ui.conversation.turns[-2].text == "A draft for the next ordinary question"
    finally:
        panel.close()


@pytest.mark.parametrize("phase", ["prepare", "generate"])
def test_cancelled_compaction_cannot_release_new_job(qt, tmp_path, monkeypatch, phase):
    from threading import Event

    panel, ui, adapter, calls = panel_case(tmp_path)
    original = ui.conversation
    entered, release, returned, next_release = Event(), Event(), Event(), Event()
    prepare, execute = adapter.service.prepare_continuity, adapter.service.execute_continuity

    def block(operation):
        def wrapped(*args, **kwargs):
            entered.set()
            assert release.wait(8)
            try:
                return operation(*args, **kwargs)
            finally:
                returned.set()
        return wrapped

    if phase == "prepare":
        monkeypatch.setattr(adapter.service, "prepare_continuity", block(prepare))
    else:
        monkeypatch.setattr(adapter.service, "execute_continuity", block(execute))
    ui.question.setPlainText("Preserve this draft across cancellation")
    try:
        ui.compact_now()
        until(qt, entered.is_set)
        assert ui.cancel_button.isEnabled()
        ui.cancel_button.click()
        assert_terminal_controls(ui)
        assert ui.conversation == original and ui._continuity_summary is None
        assert ui.question.toPlainText() == "Preserve this draft across cancellation"
        ui.run_local(lambda token: next_release.wait(8), lambda _: None)
        new_job = ui._job
        assert new_job is not None
        release.set()
        until(qt, returned.is_set)
        assert ui._job is new_job and not new_job.token.cancelled
        assert ui.conversation == original and ui._continuity_summary is None and not calls
        next_release.set()
        until(qt, lambda: ui._job is None)
        assert_terminal_controls(ui)
    finally:
        release.set()
        next_release.set()
        panel.close()


@pytest.mark.parametrize("automatic", [False, True])
def test_short_light_1015_candidate_leaves_conversation_unchanged(qt, tmp_path, monkeypatch, automatic):
    from PySide6.QtWidgets import QDialogButtonBox

    from core.llm import continuity
    from tests.gui.test_workbench_llm_budgeting import install_luna

    adapter, calls, source = fixture(tmp_path, remote=not automatic, count=3)
    if not automatic:
        install_luna(adapter, runtime="openai-api")
    panel = widget(adapter)
    ui = panel.execution
    original = ui.conversation = short_dialogue(source, framed_characters=1006)
    ui.refresh_session_selector()
    if not automatic:
        ui.profile.setCurrentText("luna")
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
    ui.compaction_level.setCurrentText("Light")
    ui.output_preset.setCurrentIndex(3)
    ui.question.setPlainText("Keep the pending scientific question")
    assert ui.inputs().max_output_tokens == 8192 and ui.inputs().budget_policy.output_mode == "manual"
    monkeypatch.setattr(continuity, "budget_status", lambda p: continuity.ContextStatus("near limit", "near limit", True))

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            text = summary_1015() if "conversation_continuity" in kwargs["system"] else "Ordinary answer."
            return LLMResponse(text, kwargs["model"], {})

    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        (ui.chat_send if automatic else ui.compact_now)()
        until(qt, lambda: ui._job is None, timeout=8)
        if not automatic:
            assert not calls and ui._continuity_automatic
            dialog = ui.continuity_consent_dialog
            assert dialog is not None and dialog.windowTitle() == "Authorize this compaction"
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            until(qt, lambda: ui._job is None, timeout=8)
            assert calls[0]["model"] == "gpt-6-luna"
        assert len(calls) == (2 if automatic else 1)
        assert "about 754 characters" in calls[0]["system"]
        assert ui._continuity_summary is None and ui.context_recovery_controls.isHidden()
        assert ui.conversation.turns[:6] == original.turns
        assert_terminal_controls(ui)
        assert "continuity_summary_not_beneficial" in str(ui._audit_records)
        if automatic:
            assert ui.conversation.turns[-2].text == "Keep the pending scientific question"
            assert ui.conversation.turns[-1].text == "Ordinary answer."
        else:
            assert ui._continuity_state == "unchanged"
            assert ui.question.toPlainText() == "Keep the pending scientific question"
    finally:
        panel.close()


@pytest.mark.parametrize("framed_characters", [1006, 1230])
def test_automatic_no_op_leaves_pressure_visible_and_never_retries(qt, tmp_path, monkeypatch, framed_characters):
    from core.llm.assistance import AssistanceError

    panel, ui, adapter, calls = panel_case(tmp_path)
    original = ui.conversation = short_dialogue(ui.conversation, framed_characters=framed_characters)
    ui.compaction_level.setCurrentText("Light")
    ui.question.setPlainText("A pending question under context pressure")
    prepare = adapter.prepare

    def prepare_under_pressure(inputs, **kwargs):
        if inputs.continuity is not None:
            raise AssistanceError("complete_prompt_exceeds_input_budget;fixture=pending_question")
        prepared = prepare(inputs, **kwargs)
        selection = replace(prepared.shared.conversation_selection, omitted_pairs=1)
        return replace(prepared, shared=replace(prepared.shared, conversation_selection=selection))

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            assert "conversation_continuity" in kwargs["system"]
            return LLMResponse(summary_1015(), kwargs["model"], {})

    monkeypatch.setattr(adapter, "prepare", prepare_under_pressure)
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        for _ in range(2):
            ui.chat_send()
            until(qt, lambda: ui._job is None, timeout=8)
            assert len(calls) == 1 and ui._continuity_summary is None and ui.conversation == original
            assert ui.question.toPlainText() == "A pending question under context pressure"
            assert "still needs more context space" in ui.notice.text()
            assert ui.context_recovery_primary.defaultAction() is ui.context_recovery_actions["settings"]
            assert_terminal_controls(ui)
        expected = "continuity_summary_not_beneficial" if framed_characters == 1006 else "continuity_summary_does_not_admit_request"
        assert expected in str(ui._audit_records)
    finally:
        panel.close()


def seeded(qt, tmp_path):
    panel, ui, adapter, calls = panel_case(tmp_path)
    ui.compact_now()
    until(qt, lambda: ui._job is None)
    assert len(calls) == 1 and ui._continuity_summary
    turns = list(ui.conversation.turns)
    turns[-4] = replace(turns[-4], text="Unverified PK/PD assumptions: CL=1.2 L/h; V=20 L; EC50=2.5 ng/mL. "
        "Decision: retain the oral scenario. A prior clearance claim conflicts; verify it before fitting.")
    ui.conversation = adaptive_exchange(replace(ui.conversation, turns=tuple(turns)))
    ui.refresh_session_selector()
    ui.question.setPlainText("Compare the PK/PD hypotheses without executing them")
    return panel, ui, adapter, calls


def scientific_summary():
    return summary_text().replace("## Parameters and units\n", "## Parameters and units\n"
        "User assumes CL=1.2 L/h, V=20 L and EC50=2.5 ng/mL, all unverified. "
        "Keep oral scenario; verify conflicting clearance claims before fitting. ")


@pytest.mark.parametrize("failure, expected", [
    ("format", "format"), ("incomplete", "finish"), ("fidelity", "numeric"), ("provider", "provider"),
])
@pytest.mark.parametrize("change", ["remove", "replace"])
def test_failed_compaction_recovery_is_request_scoped(qt, tmp_path, monkeypatch, failure, expected, change):
    panel, ui, adapter, calls = seeded(qt, tmp_path)
    before, original, draft = ui._continuity_summary, ui.conversation, ui.question.toPlainText()
    path = adapter.project / "synthetic-pkpd.txt"
    path.write_text("MANDATORY-DOCUMENT-ONLY " * 300, encoding="utf-8")
    ui._attachments = (adapter.attachment(path),)
    prepare = adapter.prepare
    def omitted(inputs, **kwargs):
        value = prepare(inputs, **kwargs)
        if inputs.continuity == before:
            value = replace(value, shared=replace(value.shared,
                conversation_selection=replace(value.shared.conversation_selection, omitted_pairs=1)))
        return value
    monkeypatch.setattr(adapter, "prepare", omitted)
    valid = False
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            assert "MANDATORY-DOCUMENT-ONLY" not in kwargs["user"]
            if not valid and failure == "incomplete":
                raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=800), visible_text="partial")
            if not valid and failure == "provider":
                raise ConnectionError("synthetic unavailable provider")
            text = scientific_summary() if valid else (
                scientific_summary().replace("## Goals", "Goals") if failure == "format" else
                scientific_summary().replace("1.2 L/h", "12 L/h"))
            return LLMResponse(text, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and expected in ui.notice.text().lower()
        assert ui.status.text() != ui.notice.text() and ui.context_usage.text() != ui.notice.text()
        assert "Light" not in ui.notice.text()
        assert ui.context_recovery_actions["details"] in ui.context_recovery_more.menu().actions()
        assert ui.conversation == original and ui._continuity_summary == before
        assert ui.question.toPlainText() == draft
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2  # An unchanged request never retries automatically.
        ui.invalidate()
        ui._attachments = () if change == "remove" else (adapter.attachment(path, start=0, end=100),)
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 3  # One new attempt for an explicitly changed selection.
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 3
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 4 and ui._continuity_summary == before
        valid = True
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 5 and ui._continuity_summary != before
        assert ui.conversation == original and ui.question.toPlainText() == draft
    finally:
        panel.close()


def test_large_explicit_selection_failure_never_dispatches_or_compacts(qt, tmp_path):
    panel, ui, adapter, calls = seeded(qt, tmp_path)
    ui.selection_envelope.setCurrentIndex(1)
    original, before = ui.conversation, ui._continuity_summary
    paths = (adapter.project / "first.txt", adapter.project / "second.txt")
    for path, count in zip(paths, (90_000, 40_000), strict=True):
        path.write_text("x" * count, encoding="utf-8")
    ui._attachments = tuple(adapter.attachment(path, budget_policy=ui.budget_policy()) for path in paths)
    try:
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1
        assert "selection limit" in ui.notice.text()
        assert "explicit_context_budget_exceeded" in str(ui._audit_records)
        assert ui.conversation == original and ui._continuity_summary == before
    finally:
        panel.close()


def test_mandatory_documents_exhaust_budget_without_compaction_calls(qt, tmp_path):
    panel, ui, adapter, calls = seeded(qt, tmp_path)
    path = adapter.project / "mandatory.txt"
    path.write_text("Required synthetic document. " * 300, encoding="utf-8")
    ui._attachments = (adapter.attachment(path),)
    original, before, draft = ui.conversation, ui._continuity_summary, ui.question.toPlainText()
    probe = adapter.prepare(replace(ui.inputs(), include_previous=False, continuity=None))
    row = probe.preview.budget_assessment.routes[0]
    cap = row.capability
    ui._capacity_declarations = (c.CapacityDeclaration(c.contract_hash(cap.route), cap.endpoint,
        cap.api_flavor, row.estimated_input_units // 2),)
    try:
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1
        assert "mandatory" in ui.notice.text().lower() and "document" in ui.notice.text().lower()
        assert "continuity_mandatory_context_exceeds_budget" in str(ui._audit_records)
        assert ui.conversation == original and ui._continuity_summary == before
        assert ui.question.toPlainText() == draft
    finally:
        panel.close()


def test_complete_fitting_context_can_continue_after_proactive_failure(qt, tmp_path, monkeypatch):
    from core.llm import continuity
    panel, ui, adapter, calls = seeded(qt, tmp_path)
    original, before, draft = ui.conversation, ui._continuity_summary, ui.question.toPlainText()
    path = adapter.project / "fits.txt"
    path.write_text("INDEPENDENT-DOCUMENT " * 300, encoding="utf-8")
    ui._attachments = (adapter.attachment(path),)
    monkeypatch.setattr(continuity, "budget_status", lambda p: continuity.ContextStatus("near limit", "near limit", True))
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            compacting = "conversation_continuity" in kwargs["system"]
            assert ("INDEPENDENT-DOCUMENT" in kwargs["user"]) is not compacting
            return LLMResponse("Invalid format" if compacting else "The ordinary question was answered.", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui._continuity_summary == before
        assert ui.conversation == original and ui.question.toPlainText() == draft
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 3 and ui._continuity_summary == before
        assert ui.conversation.turns[:-2] == original.turns
        assert ui.conversation.turns[-2].text == draft
        assert ui.conversation.turns[-1].text == "The ordinary question was answered."
    finally:
        panel.close()


def test_no_eligible_history_is_a_normal_no_op_without_dispatch(qt, tmp_path):
    panel, ui, _, calls = panel_case(tmp_path)
    ui.conversation = replace(ui.conversation, turns=ui.conversation.turns[-4:])
    ui.refresh_session_selector()
    ui.question.setPlainText("Retain these recent complete turns")
    original = ui.conversation
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert not calls and ui.conversation == original
        assert "not enough older conversation" in ui.status.text()
        assert ui._continuity_summary is None and ui._continuity_state == "unchanged"
        assert ui.context_recovery_controls.isHidden() and ui.notice.isHidden()
    finally:
        panel.close()


def test_recovery_identity_changes_with_policy_profile_and_route(qt, tmp_path):
    panel, ui, adapter, _ = seeded(qt, tmp_path)
    try:
        original = ui.continuity_request_key()
        ui._capacity_declarations = (c.CapacityDeclaration("route", "endpoint", "flavor", 64000),)
        assert ui.continuity_request_key() != original
        ui._capacity_declarations = ()
        profile, _ = adapter.service.state.selected_profile()
        adapter.service.state.put(replace(profile, fallback_routes=(profile.generation,)))
        assert ui.continuity_request_key() != original
        adapter.service.state.put(replace(profile, version="2"))
        assert ui.continuity_request_key() != original
    finally:
        panel.close()


def test_manual_retry_recompresses_existing_summary_after_automatic_failure(qt, tmp_path, monkeypatch):
    panel, ui, adapter, calls = panel_case(tmp_path)
    ui.compact_now()
    until(qt, lambda: ui._job is None)
    before, original = ui._continuity_summary, ui.conversation
    ui.question.setPlainText("Continue with the recent complete turns")
    prepare = adapter.prepare
    def recent_blocked(inputs, **kwargs):
        value = prepare(inputs, **kwargs)
        return replace(value, shared=replace(value.shared,
            conversation_selection=replace(value.shared.conversation_selection, omitted_pairs=1)))
    monkeypatch.setattr(adapter, "prepare", recent_blocked)
    valid = False
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            bodies = ("Compare experiments; retain checks.",
                "User reports 5 mg (unverified).", "Keep units; no execution.",
                "Explanation is a hypothesis.",
                "User: 5 mg; Assistant: 7 mg, unverified.", "synthetic.modelspec: not read.",
                "No runtime evidence.", "Resolve dose with author.", "5 mg vs 7 mg unresolved.")
            from core.llm.continuity import SECTIONS
            text = "\n\n".join("## " + heading + "\n" + body for heading, body in zip(SECTIONS, bodies, strict=True))
            return LLMResponse(text if valid else "Malformed", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui._continuity_summary == before
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 3 and ui._continuity_summary == before
        valid = True
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 4
        assert ui._continuity_summary.generation == before.generation + 1, ui.notice.text()
        assert ui._continuity_summary.coverage == before.coverage
        assert ui.conversation == original
        assert ui.question.toPlainText() == "Continue with the recent complete turns"
    finally:
        panel.close()
