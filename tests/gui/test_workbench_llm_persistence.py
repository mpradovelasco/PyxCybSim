"""Adaptive dialogue persistence through real Workbench and isolated disk state."""
import json
import threading
from dataclasses import replace

import pytest
from test_workbench_llm_attachment_recovery import accept, attach, click, send_to_consent
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_attachment_recovery import qt as qt
from test_workbench_llm_continuity import complete, sent_dialogue
from test_workbench_llm_execution import FakeProvider, until

from core.llm import contracts as c
from core.llm.providers.base import IncompleteGeneration, LLMResponse, ProviderDiagnostic

pytestmark = pytest.mark.sandbox


def enable(qt, ui, adapter, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    state = adapter.service.state
    profile, _ = state.selected_profile()
    state.put(replace(profile, persistent_payloads=True))
    data = state.read(c.StateOwner.USER)
    data['privacy']['persistent_payloads'] = True
    state.save(c.StateOwner.USER, data)
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.StandardButton.Yes)
    ui.enable_history()
    until(qt, lambda: ui._job is None)
    assert state.history_policy(adapter.project)['enabled']
    return state


def reopen(qt, ui, record):
    ui.close_session(confirmed=True)  # Exercise a durable reopen, rather than switching to a live session.
    assert ui.conversation.conversation_id != record.conversation_id
    ui.refresh_history()
    until(qt, lambda: ui._job is None)
    ui.history_list.setCurrentRow(next(i for i, r in enumerate(ui._history_records)
                                     if r.conversation_id == record.conversation_id))
    ui.open_conversation()
    until(qt, lambda: ui._job is None)
    assert ui.conversation == record
    assert not ui._attachments and not ui._history_selection


@pytest.mark.parametrize('source', [False, True])
def test_long_autosave_manual_reopen_followup_and_exact_provenance(case, qt, monkeypatch, source):
    _, ui, adapter, calls = case
    state = enable(qt, ui, adapter, monkeypatch)
    text = '\ufeff# declarations α; K[dest,origin]; units mg/L\r\n'
    path = adapter.project / 'current.modelspec'
    if source:
        path.write_bytes(text.encode())
        attach(qt, monkeypatch, ui, [path])
    for i in range(13):
        before = ui.conversation
        ui.question.setPlainText(f'Question {i}: use the preceding scientific discussion.')
        send_to_consent(qt, ui)
        prepared = ui._consent_prepared
        assert prepared is not None and len(calls) == i
        accept(qt, ui)
        assert sent_dialogue(calls) == [(t.role, t.text) for t in before.turns]
        assert json.loads(prepared.preview.serialized_messages)['user'] == calls[-1][1]['user']
        answer = ui.conversation.turns[-1]
        assert answer.context_hashes == tuple(x.content_hash for x in prepared.preview.context.items)
        assert answer.context_locators == tuple(x.locator for x in prepared.preview.context.items)
        saved = state.read_conversation(adapter.project, ui.conversation.conversation_id)
        assert saved == ui.conversation and ui._history_writes.committed == saved
        assert 'unsaved' not in ui._saving_result.lower()
        if source:
            entries = json.loads(calls[-1][1]['user'])['context']
            assert [x['text'] for x in entries if x['role'] == 'explicit_attachment'] == [text]
    record = ui.conversation
    assert len(record.turns) == 26 and len(record.turns[-1].context_hashes) > 16
    ui.save_history()
    until(qt, lambda: ui._job is None)
    assert state.read_conversation(adapter.project, record.conversation_id) == record
    reopen(qt, ui, record)
    complete(qt, ui, 'Continue naturally after explicit reopen')
    assert sent_dialogue(calls) == [(t.role, t.text) for t in record.turns]
    assert not any(x['role'] == 'explicit_attachment' for x in json.loads(calls[-1][1]['user'])['context'])
    if source:
        current = '# current explicitly reattached revision α\r\n'
        path.write_bytes(current.encode())
        attach(qt, monkeypatch, ui, [path])
        before = ui.conversation
        count = len(calls)
        ui.question.setPlainText('Review a fresh source after consent')
        send_to_consent(qt, ui)
        current += '# changed after consent\r\n'
        path.write_bytes(current.encode())
        accept(qt, ui)
        assert len(calls) == count and ui.conversation == before
        assert state.read_conversation(adapter.project, before.conversation_id) == before
        assert 'changed' in ui.notice.text().lower()
        attach(qt, monkeypatch, ui, [path])
        complete(qt, ui, 'Use the current explicitly reattached source')
        assert [x['text'] for x in json.loads(calls[-1][1]['user'])['context']
                if x['role'] == 'explicit_attachment'] == [current]
        assert path.read_bytes() == current.encode()


def test_disabled_history_does_not_persist_adaptive_dialogue(case, qt):
    _, ui, adapter, calls = case
    for i in range(13):
        complete(qt, ui, f'Private in-memory follow-up {i}')
    assert len(calls) == 13 and len(ui.conversation.turns) == 26
    assert not adapter.service.state.history_policy(adapter.project)['enabled']
    assert not (adapter.service.state.locations.user / 'history').exists()


def test_true_quota_failure_keeps_live_record_and_truthful_save_status(case, qt, monkeypatch):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QMessageBox
    window, ui, adapter, calls = case
    state = enable(qt, ui, adapter, monkeypatch)
    for i in range(12):
        complete(qt, ui, f'Persisted request {i}')
    saved = ui.conversation
    path = state._history_path(adapter.project, saved.conversation_id)
    original = path.read_bytes()
    limits = dict(state.history_policy(adapter.project)['limits'], record_bytes=len(original))
    state.configure_history(adapter.project, enabled=True, limits=limits)
    complete(qt, ui, 'A completed response whose full record exceeds the exact saved byte ceiling')
    live = ui.conversation
    assert len(live.turns) == 26 and ui._history_writes.committed == saved
    assert path.read_bytes() == original
    assert 'byte limit' in ui.status.text() and 'history_record_limit' not in ui.status.text()
    assert 'history_record_limit' in ui._saving_result  # Exact diagnostic remains available to Audit.
    window._assistant_dock.resize(420, 640)
    qt.processEvents()
    print('R2_QUOTA_GEOMETRY=' + json.dumps(dict(
        transcript=[ui.session.viewport().width(), ui.session.viewport().height()],
        composer=[ui.question.width(), ui.question.height()], status_height=ui.status.height(),
        dpr=window._assistant_dock.devicePixelRatioF(), qpa=qt.platformName())))
    assert ui.session.viewport().height() >= 180 and ui.question.height() >= 80
    assert 'has unsaved changes' in ui.current_history_text()
    ui.save_history()
    until(qt, lambda: ui._job is None)
    assert 'byte limit' in ui.privacy_status.text() and ui.conversation == live
    assert path.read_bytes() == original
    ui.question.setPlainText('Keep this unsaved draft')
    def cancel_discard():
        dialog = qt.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        click(dialog.button(QMessageBox.StandardButton.Cancel))
    QTimer.singleShot(20, cancel_discard)
    ui.close_session()
    assert ui.conversation == live and ui.question.toPlainText() == 'Keep this unsaved draft'
    limits['record_bytes'] = 1024 * 1024
    state.configure_history(adapter.project, enabled=True, limits=limits)
    ui.save_history()
    until(qt, lambda: ui._job is None)
    assert state.read_conversation(adapter.project, live.conversation_id) == live
    assert ui._history_writes.committed == live and 'saved locally' in ui._saving_result
    assert len(calls) == 13 and ui.question.toPlainText() == 'Keep this unsaved draft'


@pytest.mark.parametrize('failure', ['incomplete', 'failed'])
def test_terminal_failures_remain_ineligible_after_long_saved_history(case, qt, monkeypatch, failure):
    _, ui, adapter, calls = case
    state = enable(qt, ui, adapter, monkeypatch)
    for i in range(12):
        complete(qt, ui, f'Completed discussion {i}')
    good = ui.conversation
    class Rejected(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(('generation', kwargs))
            if failure == 'incomplete':
                raise IncompleteGeneration(reason='max_output_tokens', usage=c.Usage(output_tokens=800),
                    visible_text='PARTIAL must not become dialogue')
            raise ProviderDiagnostic('provider_configuration_invalid')
    adapter.service._route_factory = lambda route: Rejected(route, calls)
    complete(qt, ui, 'Rejected generation')
    assert ui.conversation.turns[-1].status != 'completed'
    assert state.read_conversation(adapter.project, good.conversation_id) == ui.conversation
    adapter.service._route_factory = lambda route: FakeProvider(route, calls)
    complete(qt, ui, 'Continue the valid completed discussion')
    assert sent_dialogue(calls) == [(t.role, t.text) for t in good.turns]
    assert 'PARTIAL must not become dialogue' not in calls[-1][1]['user']


def test_cancelled_late_generation_cannot_advance_long_saved_history(case, qt, monkeypatch):
    _, ui, adapter, calls = case
    state = enable(qt, ui, adapter, monkeypatch)
    for i in range(12):
        complete(qt, ui, f'Saved before cancellation {i}')
    saved = ui.conversation
    entered, release, finished = threading.Event(), threading.Event(), threading.Event()
    class Delayed(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(('generation', kwargs))
            entered.set()
            assert release.wait(5)
            finished.set()
            return LLMResponse('Late answer must not be committed', kwargs['model'], {})
    adapter.service._route_factory = lambda route: Delayed(route, calls)
    ui.question.setPlainText('Cancel this request')
    send_to_consent(qt, ui)
    click(ui.consent_accept)
    try:
        until(qt, entered.is_set)
        click(ui.cancel_button)
    finally:
        release.set()
    until(qt, finished.is_set)
    ui.question.setPlainText('Preserved next question')
    assert ui.conversation == saved and ui._history_writes.committed == saved
    assert state.read_conversation(adapter.project, saved.conversation_id) == saved
    adapter.service._route_factory = lambda route: FakeProvider(route, calls)
    send_to_consent(qt, ui)
    accept(qt, ui)
    assert sent_dialogue(calls) == [(t.role, t.text) for t in saved.turns]
    assert state.read_conversation(adapter.project, saved.conversation_id) == ui.conversation
