"""UXR1 native interaction and independent prepared-body oracles; no real providers."""
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
from test_workbench_llm_attachment_recovery import accept, send_to_consent
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_attachment_recovery import qt as qt
from test_workbench_llm_execution import until
from test_workbench_llm_memory import click, dialog, painted, seed

from core.llm import scientific_memory as m

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("llm_evidence_date")]


def recovery_fixture(ui):
    """An approved but unsupported Required paraphrase, matching author smoke."""
    seed(ui)
    ui.sync_memory_origins()
    state, view = ui._memory_owner.snapshot()
    draft = m.propose_capture(state, view, m.turn_span(view, 0, 0, 18), record_id='recovery-record', kind='definition')
    draft = replace(draft, content=replace(draft.content, statement='Reviewed summary.',
        statement_form='user_paraphrase', fidelity_attested=False))
    updated = m.publish_review(state, view, draft, action_id='smoke-approved', explicit_action=True)
    ui.publish_memory(updated, state, view)
    ui._memory_required = ('recovery-record',)
    return updated


def test_context_recovery_required_blocker_has_direct_actions(case, qt):
    _, ui, _, calls = case
    recovery_fixture(ui)
    ui.question.setPlainText('Use my required definition.')
    send_to_consent(qt, ui)
    assert ui.prepared is None and not calls
    assert 'paraphrase' in ui.notice.text().lower(), ui.notice.text()
    assert ui.review_memory_button.isVisible()
    assert ui.optional_memory_button.isVisible() and ui.exclude_memory_button.isVisible()


def test_context_recovery_selected_source_remains_visible_across_tasks(case, qt):
    from core.llm import contracts as c
    _, ui, adapter, calls = case
    path = adapter.project / 'selected.modelspec'
    path.write_bytes(b'model scientific_context\r\n')
    ui.intent.setCurrentIndex(ui.intent.findData('explain'))
    ui.target.setText(str(path))
    ui.intent.setCurrentIndex(ui.intent.findData('question'))
    assert ui.inputs().intent is c.Intent.QUESTION and ui.inputs().target_path == path
    assert ui.target.isVisible(), 'Selected source remains in actual request but is hidden'
    assert ui.remove_source_button.isVisible()
    assert not calls


def test_context_recovery_model_family_is_in_conversation(case, qt):
    _, ui, adapter, calls = case
    path = adapter.project / 'selected.modelspec'
    path.write_bytes(b'model scientific_context\r\n')
    ui.intent.setCurrentIndex(ui.intent.findData('explain'))
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(path))
    ui.question.setPlainText('Explain my model source.')
    send_to_consent(qt, ui)
    assert ui.prepared is None and not calls
    assert ui.family.isVisible(), 'Required model family is hidden in Settings'
    assert ui.family.parentWidget() == ui.family_controls
    click(ui.choose_family_button)
    QTest.keyClick(ui.family, Qt.Key.Key_Home)
    for _ in range(ui.family.findText('modelspec_linear')):
        QTest.keyClick(ui.family, Qt.Key.Key_Down)
    QTest.keyClick(ui.family, Qt.Key.Key_Return)
    assert ui.family.currentText() == 'modelspec_linear' and not calls
    send_to_consent(qt, ui)
    assert ui._consent_prepared is not None and not calls


@pytest.mark.parametrize('mode', ['Optional', 'Excluded', 'Review'])
def test_context_recovery_memory_actions_preserve_review_and_transport(case, qt, mode):
    _, ui, _, calls = case
    original = recovery_fixture(ui)
    ui.question.setPlainText('Use this reviewed memory when eligible.')
    send_to_consent(qt, ui)
    assert not calls
    if mode == 'Review':
        click(ui.review_memory_button)
        d = ui.memory_dialog
        assert d.draft is not None and not d.fidelity.isChecked()
        assert ui._memory_owner.snapshot()[0].revision == original.revision
        click(d.fidelity)
        click(d.buttons['Approve revision'])
        revised = ui._memory_owner.snapshot()[0]
        assert revised.head('recovery-record').revision_hash != original.head('recovery-record').revision_hash
        assert revised.head('recovery-record').content.fidelity_attested
        d.hide()
    else:
        click(ui.optional_memory_button if mode == 'Optional' else ui.exclude_memory_button)
        assert not ui._memory_required
        assert ('recovery-record' in ui._memory_excluded) is (mode == 'Excluded')
        assert ui._memory_owner.snapshot()[0].revision == original.revision
    send_to_consent(qt, ui)
    assert ui._consent_prepared is not None and not calls
    prepared = ui._consent_prepared
    expected = {('recovery-record', ui._memory_owner.snapshot()[0].head('recovery-record').revision_hash)} if mode == 'Review' else set()
    # Independent fake-provider serialized JSON; no GUI count is used as oracle.
    accept(qt, ui)
    body = json.loads(calls[-1][1]['user'])
    rows = [json.loads(item['text']) for item in body['context'] if item['role'] == 'scientific_working_memory']
    assert {(row['content']['record_id'], row['revision']) for row in rows} == expected
    assert ui._last_context_view.preview_hash == prepared.preview.preview_hash
    assert not ui._memory_excluded


@pytest.mark.parametrize('family', ['modelspec_linear', 'modelspec_nonlinear'])
def test_context_recovery_model_task_switch_remove_and_exact_wire(case, qt, family):
    from core.llm import contracts as c
    _, ui, adapter, calls = case
    path = adapter.project / 'source.modelspec'
    raw = b'# Explicitly selected scientific model context\r\n'
    path.write_bytes(raw)
    ui.question.setPlainText('Discuss the selected source.')
    ui.intent.setCurrentIndex(ui.intent.findData('explain'))
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(path))
    ui.family.setCurrentText(family)
    for intent in ('explain', 'question', 'explain'):
        ui.intent.setCurrentIndex(ui.intent.findData(intent))
        assert ui.target.isVisible() and ui.family.isVisible()
        inputs = ui.inputs()
        assert inputs.target_path == path and inputs.family == family
        prepared = adapter.prepare(inputs)
        assert prepared.preview.request.target.handle == str(path)
        assert prepared.preview.request.intent.value == intent
        entries = json.loads(json.loads(prepared.preview.serialized_messages)['user'])['context']
        assert any(row['text'] == raw.decode() for row in entries)
        assert not calls
    ui.intent.setCurrentIndex(ui.intent.findData('question'))
    send_to_consent(qt, ui)
    assert ui._consent_prepared is not None
    old_hash = ui._consent_prepared.preview.preview_hash
    assert ui._context_view.summary in ui.consent_summary.text()
    click(ui.remove_source_button)
    assert ui.intent.currentData() == 'question' and not ui.target.text()
    assert ui.prepared is None and ui._consent_prepared is None
    assert ui.inputs().target_path is None and ui.inputs().family is None
    assert ui.family.currentText() == family  # Retained choice, never silently inferred/changed.
    send_to_consent(qt, ui)
    new = ui._consent_prepared
    assert new.preview.preview_hash != old_hash and new.shared.family == 'question'
    assert new.preview.request.intent is c.Intent.QUESTION and new.preview.request.target is None
    assert not calls
    accept(qt, ui)
    body = json.loads(calls[-1][1]['user'])
    assert not any(row.get('text') == raw.decode() for row in body['context'])
    assert path.read_bytes() == raw


@pytest.mark.parametrize('geometry', [(420, 640), (900, 900)])
@pytest.mark.parametrize('blocked', ['memory', 'family'])
def test_context_recovery_native_blocker_painted_actions(case, qt, geometry, blocked):
    window, ui, adapter, calls = case
    window._assistant_dock.resize(*geometry)
    ui.question.setPlainText('Recover this selected context.')
    if blocked == 'memory':
        recovery_fixture(ui)
    else:
        path = adapter.project / 'source.modelspec'
        path.write_text('Explicit model source.', encoding='utf-8')
        ui.intent.setCurrentIndex(ui.intent.findData('explain'))
        ui.target.setText(str(path))
    send_to_consent(qt, ui)
    assert not calls and ui.blocker_controls.isVisible()
    if blocked == 'family':
        for control in (ui.target, ui.family, ui.remove_source_button):
            assert control.height() >= control.minimumSizeHint().height()
            assert control.visibleRegion().boundingRect().height() == control.height()
    for button in (ui.review_memory_button, ui.optional_memory_button, ui.exclude_memory_button,
                   ui.choose_family_button, ui.retry_prepare_button):
        if button.isVisible():
            assert button.visibleRegion().boundingRect().height() == button.height()
            assert button.width() >= button.minimumSizeHint().width()
            for other in (ui.review_memory_button, ui.optional_memory_button, ui.exclude_memory_button,
                          ui.choose_family_button, ui.retry_prepare_button):
                if other is not button and other.isVisible():
                    assert not button.geometry().intersects(other.geometry())
    ui.retry_prepare_button.setFocus()
    assert ui.retry_prepare_button.hasFocus()
    # Keyboard preparation is explicit and cannot authorize a provider request.
    QTest.keyClick(ui.retry_prepare_button, Qt.Key.Key_Space)
    until(qt, lambda: ui._job is None)
    assert not calls and ui.prepared is None
    QTest.qWait(60)  # Observe settled native layout after asynchronous error publication.
    assert ui.status.visibleRegion().boundingRect().height() == ui.status.height()
    folder = os.environ.get('B1_VISUAL_OUT')
    if folder:
        path = Path(folder) / f'context-recovery-{blocked}-{geometry[0]}.png'
        qt.processEvents()
        assert ui.grab().save(str(path))
        path.with_suffix('.json').write_text(json.dumps(dict(qpa=qt.platformName(),
            notice=ui.notice.text(), summary=ui.context_summary_button.text(),
            size=[ui.width(), ui.height()], memory_id=ui._blocking_memory_id,
            family_visible=ui.family.isVisible(), source_visible=ui.target.isVisible()), indent=2), encoding='utf-8')


def test_context_recovery_session_reset_disposes_blocker_payload(case, qt, capsys):
    _, ui, _, calls = case
    recovery_fixture(ui)
    ui.question.setPlainText('Block this request.')
    send_to_consent(qt, ui)
    assert ui._blocking_memory_id == 'recovery-record'
    ui.clear_session(confirmed=True)
    assert ui._blocking_memory_id is None and not ui.blocker_controls.isVisible()
    assert 'recovery-record' not in ui.notice.text() and not calls
    assert 'invalid_memory_request_selection' not in capsys.readouterr().err


@pytest.mark.parametrize('attachment', [False, True])
def test_context_recovery_ordinary_question_has_no_model_family_demand(case, qt, attachment):
    _, ui, adapter, calls = case
    path = adapter.project / 'ordinary.modelspec'
    raw = b'# Explicit inert text attachment, no active model target\r\n'
    path.write_bytes(raw)
    if attachment:
        ui._attachments = (adapter.attachment(path),)
    ui.family.setCurrentText('modelspec_linear')  # Choice retained for a future model workflow.
    ui.question.setPlainText('Ask an ordinary question with selected memory or text.')
    assert ui.intent.currentData() == 'question' and not ui.target.text()
    assert ui.inputs().family is None and not ui.family.isVisible()
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    assert prepared is not None and prepared.shared.family == 'question' and not calls
    assert prepared.preview.request.target is None
    assert ui._context_view.summary in ui.consent_summary.text()
    accept(qt, ui)
    context = json.loads(calls[-1][1]['user'])['context']
    assert any(row['text'] == raw.decode() for row in context) is attachment


def mixed(ui, adapter, *, adversarial=True):
    raw = seed(ui)
    source_path = adapter.project / 'uxr1-report.txt'
    source_path.write_bytes(b'Attributed report only; exit0 does not establish science.\r\n')
    attachment = adapter.attachment(source_path)
    ui._attachments = (attachment,)
    ui.sync_memory_origins()
    session, view = ui._memory_owner.snapshot()
    for i, kind in enumerate(m.MemoryKind):
        ref = (m.source_span(view.sources[0], 0, 30) if i in (2, 6, 9)
               else m.turn_span(view, i % 2, 0, 18))
        draft = m.propose_capture(session, view, ref, record_id=f'row-{i+1}', kind=kind)
        changes = dict(declared_omissions=('Unknown F; literal U+2029:\u2029',),
            qualifiers=(m.Qualifier('unit_text', 'mg; h', user_assertion=True),))
        if adversarial and i == 8:
            changes['relations'] = (m.Relation('contradicts', 'row-1', session.head('row-1').revision_hash),)
        draft = replace(draft, content=replace(draft.content, **changes))
        session = m.publish_review(session, view, draft, action_id=f'fixture-{i}', explicit_action=True)
    if adversarial:
        session = m.withdraw(session, 'row-8', expected_revision=session.revision, action_id='withdraw-8')
    before, origins = ui._memory_owner.snapshot()
    ui.publish_memory(session, before, origins)
    if adversarial:
        ui.remove_snapshot(attachment)
    return raw


def choose(d, qt, number, mode):
    d.filter.clear()
    d.records.setCurrentRow(number - 1)
    d.records.setFocus()
    QTest.keyClick({'Required': d.required, 'Optional': d.optional, 'Excluded': d.exclude}[mode], Qt.Key.Key_Space)
    qt.processEvents()


def test_u01_u02_readonly_inventory_identity_filter_and_native_keyboard(case, qt):
    _, ui, adapter, calls = case
    assert ui.memory_button.isVisible() and 'Memory: 0' in ui.memory_button.text()
    mixed(ui, adapter)
    click(ui.memory_button)
    d = ui.memory_dialog
    until(qt, lambda: d._projection_job is None)
    assert len(d.inventory.rows) == 10
    assert {row.kind for row in d.inventory.rows} == {kind.value for kind in m.MemoryKind}
    assert any('memory_conflict' in row.reasons for row in d.inventory.rows)
    assert any('memory_withdrawn' in row.reasons for row in d.inventory.rows)
    assert any('memory_source_not_currently_selected' in row.reasons for row in d.inventory.rows)
    for number in (1, 5, 10):
        d.records.setCurrentRow(number - 1)
        assert d.selected_id() == f'row-{number}'
        assert d.draft is None and d.statement.isReadOnly()
        assert 'unverified' in d.info.text()
        assert json.loads(d.provenance.toPlainText())['omissions'] == ['Unknown F; literal U+2029:\u2029']
    d.records.setFocus()
    QTest.keyClick(d.records, Qt.Key.Key_Home)
    assert d.selected_id() == 'row-1' and d.records.hasFocus()
    QTest.keyClick(d.records, Qt.Key.Key_End)
    assert d.selected_id() == 'row-10'
    d.filter.setText('version_dependency')
    assert d.inventory.model.rowCount() == 1 and '9 hidden' in d.inventory.count.text()
    d.filter.clear()
    assert d.selected_id() == 'row-10'
    interface = QAccessible.queryAccessibleInterface(d.records)
    assert interface.text(QAccessible.Text.Name) == d.records.accessibleName()
    painted(qt, ui, d, 'uxr1-ten-mixed-native')
    QTest.keyClick(d, Qt.Key.Key_Escape)
    qt.processEvents()
    assert not d.isVisible() and not calls


def test_u03_exclusive_modes_legacy_normalization_and_frozen_service_boundary(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    ui._memory_optional = False
    d = dialog(ui, qt)
    assert all(row.requested == 'Excluded' for row in d.inventory.rows)
    choose(d, qt, 1, 'Required')
    choose(d, qt, 5, 'Optional')
    choose(d, qt, 10, 'Excluded')
    assert ui._memory_required == ('row-1',)
    assert 'row-5' not in ui._memory_excluded and 'row-10' in ui._memory_excluded
    assert all(key in ui._memory_excluded for key in ('row-2', 'row-3', 'row-4', 'row-6'))
    heads = ui._memory_owner.snapshot()[0].heads
    assert sum(button.isChecked() for button in (d.required, d.optional, d.exclude)) == 1
    d.hide()
    ui.question.setPlainText('Prepare the named modes without changing approval.')
    send_to_consent(qt, ui)
    captured = ui._consent_prepared.inputs.memory
    assert captured.required == ('row-1',) and captured.excluded == ui._memory_excluded
    assert captured.session.heads == heads and not calls
    view = ui._context_view
    assert view.preview_hash == ui._consent_prepared.preview.preview_hash
    assert view.request_id in ui._consent_prepared.preview.request.request_id
    assert 'Prepared:' in view.summary and 'Included in prepared context' in '\n'.join(view.details)
    assert view.summary in ui.consent_summary.text()
    accept(qt, ui)
    assert ui._last_context_view is view and not ui._memory_excluded
    assert ui._memory_required == ('row-1',)


def test_u04_independent_legacy_composition_and_manifest_oracle(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    ui._memory_required, ui._memory_excluded = ('row-1',), ('row-10',)
    ui.question.setPlainText('Use the reviewed scientific convention.')
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    decoded = json.loads(json.loads(prepared.preview.serialized_messages)['user'])['context']
    actual = {(data['content']['record_id'], data['revision']): data['coverage']
        for item in decoded if item['role'] == 'scientific_working_memory'
        for data in [json.loads(item['text'])]}
    projected = {(row.record_id, row.revision): row.coverage for row in ui._context_view.items
                 if row.outcome.startswith('Included')}
    assert actual == projected and ('row-10', dict(prepared.inputs.memory.session.heads)['row-10']) not in actual
    assert actual[('row-1', dict(prepared.inputs.memory.session.heads)['row-1'])] == 'covered_exact_origin'
    assert any(row.record_id == 'row-10' and row.outcome == 'Excluded by request' for row in ui._context_view.items)
    assert not calls


def test_u05_inspect_does_not_expire_consent_or_invoke_backend_and_edit_does(case, qt, monkeypatch):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    ui.question.setPlainText('Inspect the prepared context.')
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    def denied(*args, **kwargs):
        pytest.fail('Inspection invoked preparation, provider, cache or discovery')
    monkeypatch.setattr(adapter.service, 'prepare', denied)
    click(ui.memory_button)
    d = ui.memory_dialog
    d.filter.setText('definition')
    d.records.setCurrentRow(0)
    assert d.draft is None and ui._consent_prepared is prepared and not calls
    click(d.exclude)
    assert ui._consent_prepared is None and ui.prepared is None
    assert ui._context_view is None and 'Expired' in ui.context_summary_button.view.state


def test_u06_json_copy_neutral_review_and_exact_receipt(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    original = ui._memory_owner.snapshot()[0].head('row-1')
    assert '\\u2029' in d.provenance.toPlainText()
    click(d.buttons['Edit and review'])
    click(d.buttons['Approve revision'])
    after = ui._memory_owner.snapshot()[0].head('row-1')
    assert after.content == replace(original.content, parent_revision=original.revision_hash,
        derivation='user_edit_v1', fidelity_attested=False)
    assert after.receipt != original.receipt and not calls


def test_u07_excluded_memory_discloses_retained_original_and_session_clear(case, qt):
    _, ui, adapter, calls = case
    raw = mixed(ui, adapter, adversarial=False)
    ui._memory_excluded = tuple(key for key, _ in ui._memory_owner.snapshot()[0].heads)
    ui.question.setPlainText('Keep previous originals, excluding derived envelopes.')
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    assert not any(item.role == 'scientific_working_memory' for item in prepared.preview.context.items)
    assert raw in [entry.text for entry in prepared.shared.composition.entries]
    assert any('Its original text can still be included' in line for line in ui._context_view.details)
    assert not adapter.service.state.history_policy(adapter.project)['enabled']
    ui.cancel()
    ui.clear_session(confirmed=True)
    assert not ui._memory_owner.snapshot()[0].heads
    assert ui._context_view is ui._last_context_view is None and not calls


def test_u08_narrow_manager_back_focus_and_scrolling(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    d.resize(420, 640)
    qt.processEvents()
    assert d.inventory.isVisible() and not d.detail_scroll.isVisible()
    disclosure = d.inventory.history_disclosure
    assert disclosure.isVisible() and disclosure.visibleRegion().boundingRect() == disclosure.rect()
    d.records.setCurrentRow(9)
    d.records.setFocus()
    QTest.keyClick(d.records, Qt.Key.Key_Return)
    qt.processEvents()
    assert d.detail_scroll.isVisible() and not d.inventory.isVisible()
    d.detail_scroll.ensureWidgetVisible(d.buttons['Edit and review'])
    click(d.buttons['Edit and review'])
    assert d.draft is not None
    before = ui._memory_owner.snapshot()[0].heads
    d.statement.setFocus()
    QTest.keyClick(d.statement, Qt.Key.Key_Return)
    assert ui._memory_owner.snapshot()[0].heads == before and not calls
    d.detail_scroll.ensureWidgetVisible(d.back)
    click(d.back)
    assert d.inventory.isVisible() and d.records.hasFocus() and d.draft is None
    painted(qt, ui, d, 'uxr1-narrow-back-native')


@pytest.mark.parametrize('geometry', [(420, 640), (1100, 760)])
def test_recovery_expanded_scientific_fields_keep_native_minimum_height(case, qt, geometry):
    from PySide6.QtWidgets import QPushButton

    _, ui, adapter, _ = case
    mixed(ui, adapter)
    d = dialog(ui, qt)
    d.resize(*geometry)
    d.records.setCurrentRow(0)
    d.show_detail()
    click(next(b for b in d.findChildren(QPushButton) if b.text() == 'Scientific details…'))
    qt.processEvents()
    for control in (d.units, d.scientific_scope, d.relations, d.provenance):
        assert control.isVisible()
        assert control.height() >= control.minimumSizeHint().height()
    d.detail_scroll.ensureWidgetVisible(d.provenance)
    qt.processEvents()
    assert d.provenance.visibleRegion().boundingRect().height() > 0


def test_recovery_context_button_stays_visible_at_narrow_width(case, qt):
    window, ui, adapter, _ = case
    mixed(ui, adapter)
    window._assistant_dock.resize(420, 640)
    ui.update_memory_presentation()
    qt.processEvents()
    button = ui.context_summary_button
    assert button.isVisible() and button.width() >= button.minimumSizeHint().width()


def test_recovery_review_tab_order_does_not_edit_statement(case, qt):
    _, ui, adapter, _ = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    d.show_detail()
    click(d.buttons['Edit and review'])
    before = d.statement.toPlainText()
    d.original.setFocus()
    QTest.keyClick(d.original, Qt.Key.Key_Tab)
    assert d.statement.hasFocus()
    QTest.keyClick(d.statement, Qt.Key.Key_Tab)
    assert d.kind.hasFocus()
    assert d.statement.toPlainText() == before


def test_recovery_reopen_reuses_only_same_prepared_presentation(case, qt, monkeypatch):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput

    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    request = ui.memory_request()
    adapter.memory_owner = ui._memory_owner
    ui.prepared = adapter.prepare(LlmQuestionInput('Inspect stable memory.',
        conversation=ui.conversation, attachments=ui._attachments, memory=request))
    ui._context_view = adapter.effective_context_view(request, ui.prepared)
    d = dialog(ui, qt)
    until(qt, lambda: d._projection_job is None)
    projection = d._projection_view
    assert projection is not None
    d.close()
    monkeypatch.setattr(d.origins, 'clear', lambda: pytest.fail('Unchanged originals were rebuilt'))
    ui.show_memory()
    assert d._projection_job is None and d._projection_view is projection
    ui.invalidate()
    d.refresh()
    assert d._projection_view is None and d._projection_prepared_ref is None
    until(qt, lambda: d._projection_job is None)
    assert not any(row.outcome.startswith('Included') for row in d.inventory.rows) and not calls


def test_recovery_collected_prepared_weakref_never_matches_no_preparation(case, qt):
    from types import SimpleNamespace
    from weakref import ref

    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view

    _, ui, adapter, _ = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    until(qt, lambda: d._projection_job is None)
    request = ui.memory_request()
    stale = replace(effective_context_view(request), items=tuple(
        replace(row, outcome='Included—full record') for row in d.inventory.rows))

    class PreparedMarker:
        pass

    marker = PreparedMarker()
    d._projection_prepared_ref = ref(marker)
    del marker
    assert d._projection_prepared_ref() is None and ui.prepared is None
    d._projection_job = SimpleNamespace(poll=lambda: (True, stale))
    d.poll_projection()
    assert not any(row.outcome.startswith('Included') for row in d.inventory.rows)


def test_recovery_native_screen_clamp_includes_window_frame(case, qt):
    _, ui, adapter, _ = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    for screen in qt.screens():
        available = screen.availableGeometry()
        d.windowHandle().setScreen(screen)
        d.move(available.topLeft())
        d.resize(available.width() + 100, available.height() + 100)
        qt.processEvents()
        d.clamp_geometry()
        qt.processEvents()
        assert available.contains(d.frameGeometry()), (available, d.frameGeometry(), d.geometry())


def test_recovery_refresh_preserves_live_draft_exact_review_and_page_enter(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    click(d.buttons['Edit and review'])
    draft = d.draft
    d.statement.setPlainText('Unpublished working hypothesis with deliberate whitespace.  ')
    click(d.edit_omissions)
    d.omissions_json.setPlainText('["  retained exact; annotation  "]')
    original = d._draft_display_identity
    d.refresh()
    until(qt, lambda: d._projection_job is None)
    assert d.draft is draft and d._draft_display_identity == original
    assert d.statement.toPlainText().endswith('  ')
    assert d.omissions_json.toPlainText() == '["  retained exact; annotation  "]'
    assert not calls


@pytest.mark.parametrize('operation', ['new', 'project'])
def test_recovery_payload_disposal_clears_retained_views(case, qt, operation):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    ui.show_effective_context()
    summary = ui._effective_context_dialog
    assert summary.context_text.toPlainText()
    if operation == 'new':
        ui.clear_session(confirmed=True)
    else:
        ui.project.setText(str(adapter.project.parent / 'other-project'))
    assert not d.inventory.rows and not d.origin_text and not d.original.raw
    assert d._projection_view is None and d._projection_prepared_ref is None
    assert d._origin_inventory_identity is None
    assert not summary.context_text.toPlainText()
    assert ui.memory_dialog is None and ui._effective_context_dialog is None
    assert ui._context_view is ui._last_context_view is None and not calls


def test_recovery_bulk_exclusion_preserves_pins_and_no_implicit_enter_action(case, qt):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    d = dialog(ui, qt)
    choose(d, qt, 5, 'Required')
    before = ui._memory_owner.snapshot()[0]
    click(d.inventory.bulk)
    assert ui._memory_required == ('row-5',)
    assert set(ui._memory_excluded) == {f'row-{i}' for i in range(1, 11) if i != 5}
    assert ui._memory_owner.snapshot()[0] is before
    d.page_start.setFocus()
    QTest.keyClick(d.page_start, Qt.Key.Key_Enter)
    assert ui._memory_owner.snapshot()[0] is before and not calls


@pytest.mark.parametrize('overlap', ['automatic', 'history', 'partial', 'absent'])
def test_u04_u07_native_legacy_wire_and_excluded_origin_oracle(tmp_path, overlap):
    from core.llm import messages
    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import (
        HistorySelection,
        LlmQuestionInput,
        ScientificMemoryOwner,
    )
    from tests.test_llm_message_transport import workbench, workbench_record

    adapter, _, calls, _, send = workbench(tmp_path, persistent=True, fallback=True)
    record = workbench_record(adapter)
    origins = m.OriginView(record)
    state = m.MemorySession('wire-oracle', record.conversation_id, record.project)
    for index in range(3):
        draft = m.propose_capture(state, origins, m.turn_span(origins, index, 0, 18),
            record_id=f'wire-{index}', kind='hypothesis')
        if index == 1:
            draft = replace(draft, content=replace(draft.content,
                statement='Unverified paraphrase only.', statement_form='user_paraphrase', fidelity_attested=True))
        state = m.publish_review(state, origins, draft, action_id=f'review-{index}', explicit_action=True)
    request = m.MemoryRequest(state, origins, required=('wire-0',), excluded=('wire-2',))
    adapter.memory_owner = ScientificMemoryOwner(state, origins)
    history = (() if overlap in ('automatic', 'absent') else (HistorySelection(record,
        record.turns[2].turn_id, 0 if overlap == 'history' else 1, 18 if overlap == 'history' else 17),))
    inputs = LlmQuestionInput('Use exact reviewed conventions.', conversation=record, memory=request,
        history=history, include_previous=overlap != 'absent')
    prepared = adapter.prepare(inputs)
    view = effective_context_view(request, prepared)
    expected = {(row.record_id, row.revision): row.coverage for row in view.items
                if row.outcome.startswith('Included')}
    assert 'whole_record_not_fully_covered' in expected.values()

    def decoded_envelopes(value):
        found = {}
        if isinstance(value, dict):
            if value.get('role') == 'scientific_working_memory':
                item = json.loads(value['text'])
                found[(item['content']['record_id'], item['revision'])] = item['coverage']
            for child in value.values():
                found.update(decoded_envelopes(child))
        elif isinstance(value, list):
            for child in value:
                found.update(decoded_envelopes(child))
        elif isinstance(value, str):
            try:
                child = json.loads(value)
            except ValueError:
                pass
            else:
                found.update(decoded_envelopes(child))
        return found

    for projection, rule in zip(prepared.preview.message_projections, prepared.shared.message_rules, strict=True):
        raw = messages.body(prepared.shared.message_plan, projection, rule)
        assert decoded_envelopes(json.loads(raw)) == expected
    if overlap == 'automatic':
        assert [p.mode for p in prepared.preview.message_projections] == ['native_messages', 'legacy_text']
        first = send(prepared)
        assert first.result.status.value == 'completed' and not first.cached
        assert send(prepared).cached and len(calls) == 1
        assert decoded_envelopes(json.loads(calls[0][2])) == expected
    excluded = next(row for row in view.items if row.record_id == 'wire-2')
    assert excluded.outcome == 'Excluded by request'
    assert excluded.coverage.startswith('Exact') is (overlap in ('automatic', 'history'))


def test_u05_embedding_summary_holds_memory_without_admission(tmp_path):
    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ScientificMemoryOwner
    from tests.gui.test_workbench_llm_execution import rag_inputs, setup
    from tests.test_llm_message_transport import workbench_record
    adapter, calls = setup(tmp_path)
    record = workbench_record(adapter)
    origins = m.OriginView(record)
    state = m.MemorySession('embedding', record.conversation_id, record.project)
    draft = m.propose_capture(state, origins, m.turn_span(origins, 0, 0, 18), record_id='held', kind='definition')
    state = m.publish_review(state, origins, draft, action_id='review', explicit_action=True)
    request = m.MemoryRequest(state, origins)
    adapter.memory_owner = ScientificMemoryOwner(state, origins)
    path = adapter.project / 'evidence.md'
    path.write_text('Explicit inert evidence; no scientific validation.')
    inputs = replace(rag_inputs(adapter, path), conversation=record, memory=request)
    prepared = adapter.prepare(inputs)
    view = effective_context_view(request, prepared)
    assert 'held for later SEND' in view.summary
    assert all('Held for later SEND' in row.outcome for row in view.items)
    assert not any(item.role == 'scientific_working_memory' for item in prepared.preview.context.items)
    assert not calls


def source_count_text(workflow, attachments, requested=None):
    total = workflow + attachments
    return (f'{total} file sources admitted ({workflow} workflow/target, '
        f'{attachments} attachments; {total if requested is None else requested} requested)')


def wire_contexts(body):
    """Decode SDK bytes independently of the production projector and planner."""
    if 'input' in body:
        return [json.loads(item['content']) for item in body['input'][1:-1]]
    return json.loads(body['messages'][-1]['content'])['context']


@pytest.mark.parametrize('target,attachments,workflow', [(False, 0, False), (False, 1, False),
    (False, 3, False), (True, 0, False), (True, 2, False), (True, 0, True), (True, 2, True)])
@pytest.mark.parametrize('fallback', [False, True])
def test_r1_selected_target_actual_sdk_body_and_summary_agree(tmp_path, target, attachments, workflow, fallback):
    """UXR1-REV-01's original wire oracle; retain one exact selected-source requirement.

    The count's label now says file sources/selections, so disjoint excerpts do
    not falsely claim distinct physical files. The expected count remains one
    for the reviewer's selected-target/zero-attachment reproduction.
    """
    import hashlib

    from core.llm import contracts as c
    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from tests.test_llm_message_transport import workbench

    adapter, _, calls, made, send = workbench(tmp_path, fallback=fallback,
        response_kind='transient' if fallback else 'completed')
    source = adapter.project / 'sdk_target.py'
    raw = b'# reviewed source [mg]\r\nvalue = 1\r\n'
    source.write_bytes(raw)
    snapshots = []
    for index in range(attachments):
        path = adapter.project / f'sdk_attachment_{index}.txt'
        path.write_bytes(f'Unverified source {index}; e\u0301\r\n'.encode())
        snapshots.append(adapter.attachment(path))
    inputs = LlmQuestionInput('Explain the selected source.', target_path=source if target else None,
        attachments=tuple(snapshots))
    if workflow:
        inputs = replace(inputs, mode=c.Mode.ADVANCED, intent=c.Intent.EXPLAIN,
            output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    prepared = adapter.prepare(inputs)
    frozen = prepared.preview.serialized_messages
    projection = effective_context_view(None, prepared)
    assert source_count_text(int(target), attachments) in projection.summary
    assert source_count_text(int(target), attachments) in projection.details
    assert 'Transmission authorization: none granted' in '\n'.join(projection.details)
    assert not calls and not made
    if workflow:
        # Exercise the actual prepared generation body; response-report parsing
        # is orthogonal and this fixture's SDK returns ordinary question text.
        authorization = adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=True)
        result = adapter.service.execute(prepared.shared, authorization,
            consistency_check=lambda: adapter.ensure_source_current(prepared))
    else:
        result = send(prepared)
    assert result.result.status.value == 'completed' and len(calls) == (2 if fallback else 1)
    expected = ({'workflow_source' if workflow else 'selected_artifact': raw.decode()} if target else {})
    expected.update({item.handle: item.text for item in prepared.source_context if item.role == 'explicit_attachment'})
    for _, _, actual_bytes in calls:
        contexts = wire_contexts(json.loads(actual_bytes))
        assert {row['handle']: row['text'] for row in contexts} == expected
        manifest = {item.handle: item for item in prepared.preview.context.items}
        assert len(contexts) == int(target) + attachments
        for row in contexts:
            assert hashlib.sha256(row['text'].encode()).hexdigest() == manifest[row['handle']].content_hash
            assert row['handle'] in '\n'.join(projection.details)
    assert prepared.preview.serialized_messages == frozen
    folder = os.environ.get('B1_VISUAL_OUT')
    if folder:
        path = Path(folder) / f'r1-sdk-target-{target}-workflow-{workflow}-attachments-{attachments}-fallback-{fallback}.json'
        path.write_text(json.dumps(dict(summary=projection.summary, details=projection.details,
            provider_bodies=[json.loads(actual_bytes) for _, _, actual_bytes in calls],
            body_sha256=[hashlib.sha256(actual_bytes).hexdigest() for _, _, actual_bytes in calls],
            manifest=[dict(handle=item.handle, content_hash=item.content_hash, role=item.role, locator=item.locator)
                for item in prepared.preview.context.items]), indent=2), encoding='utf-8')


@pytest.mark.parametrize('workflow,attachments', [(True, 0), (False, 0), (False, 1), (False, 3), (True, 2)])
@pytest.mark.parametrize('geometry', [(420, 640), (900, 900)])
def test_r1_native_consent_counts_selected_workflow_and_attachments(case, qt, monkeypatch, workflow, attachments, geometry):
    """Original native Explain reproduction, with a truthful one-source assertion."""
    from PySide6.QtWidgets import QScrollArea
    from test_workbench_llm_attachment_recovery import attach

    window, ui, adapter, calls = case
    window._assistant_dock.resize(*geometry)
    source = adapter.project / 'review_consent_target.py'
    source.write_bytes(b'secretless_convention = 1\r\n')
    paths = []
    for index in range(attachments):
        path = adapter.project / f'native_attachment_{index}.txt'
        path.write_bytes(f'Attachment {index}\r\n'.encode())
        paths.append(path)
    if paths:
        attach(qt, monkeypatch, ui, paths)
    if workflow:
        ui.mode.setCurrentText('advanced')
        ui.intent.setCurrentIndex(ui.intent.findData('explain'))
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        ui.target.setText(str(source))
    ui.question.setPlainText('Explain the explicitly selected source.')
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    assert prepared is not None and not calls and ui.consent.isVisible()
    if workflow:
        assert any(e.handle == 'workflow_source' and e.text == source.read_bytes().decode()
            for e in prepared.shared.composition.entries)
    expected = source_count_text(int(workflow), attachments)
    summary = ui._context_view.summary
    assert expected in summary
    count = int(workflow) + attachments
    assert ui.context_summary_button.text() == (f"Context ({count})" if count else "Context")
    assert f"Context has {count} prepared sources" in ui.context_summary_button.toolTip()
    assert summary in ui.request_context_summary.text()
    assert summary in ui.consent_summary.text()
    assert len([item for item in prepared.preview.context.items
        if item.role == 'explicit_attachment' or item.handle == 'workflow_source']) == int(workflow) + attachments
    ui.show_effective_context()
    detail = ui._effective_context_dialog
    assert summary in detail.context_text.toPlainText()
    assert expected in detail.context_text.toPlainText()
    assert 'Transmission authorization: none granted' in detail.context_text.toPlainText()
    detail.close()
    qt.processEvents()
    ui.navigate(0)
    qt.processEvents()
    button = ui.context_summary_button
    assert button.isVisible() and button.width() >= button.minimumSizeHint().width()
    assert ui.normal_send_button.isVisible()
    folder = os.environ.get('B1_VISUAL_OUT')
    if folder:
        stem = Path(folder) / f'r1-native-{geometry[0]}-workflow-{workflow}-attachments-{attachments}'
        assert ui.grab().save(str(stem.with_suffix('.png')))
        scroll = ui.consent_summary.parentWidget().parentWidget()
        assert isinstance(scroll, QScrollArea)
        scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum() // 2)
        QTest.qWait(30)
        assert ui.grab().save(str(stem.with_name(stem.name + '-confirmation').with_suffix('.png')))
        stem.with_suffix('.json').write_text(json.dumps(dict(qpa=qt.platformName(),
            summary=summary, consent=ui.consent_summary.text(), dpr=ui.devicePixelRatioF(),
            context_button=[button.width(), button.height(), button.minimumSizeHint().width()],
            source_text=source.read_bytes().decode()), indent=2), encoding='utf-8')
    ui.decline_remote()
    assert not calls and ui._consent_prepared is None


def test_r1_duplicate_and_disjoint_sources_follow_existing_manifest_identity(tmp_path):
    from core.llm.assistance import AssistanceError
    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from tests.gui.test_workbench_llm_execution import setup

    adapter, calls = setup(tmp_path)
    source = adapter.project / 'ranges.py'
    source.write_bytes(b'first source\r\nsecond source\r\n')
    whole = adapter.attachment(source)
    inputs = LlmQuestionInput('Use selected ranges.', attachments=(whole, whole))
    prepared = adapter.prepare(inputs)
    assert source_count_text(0, 1) in effective_context_view(None, prepared).summary
    assert len(prepared.preview.context.items) == 1
    first, second = adapter.attachment(source, start=0, end=6), adapter.attachment(source, start=7, end=15)
    prepared = adapter.prepare(replace(inputs, attachments=(first, second)))
    assert source_count_text(0, 2) in effective_context_view(None, prepared).summary
    assert len({item.handle for item in prepared.preview.context.items}) == 2
    overlap = adapter.attachment(source, start=5, end=10)
    with pytest.raises(AssistanceError, match='overlapping_context_ranges_choose_one'):
        adapter.prepare(replace(inputs, attachments=(first, overlap)))
    with pytest.raises(AssistanceError, match='attachment_duplicates_workflow_target'):
        adapter.prepare(replace(inputs, target_path=source, attachments=(whole,)))
    assert not calls


@pytest.mark.parametrize('omission', ['manifest', 'composition', 'hash', 'excluded'])
def test_r1_requested_sources_absent_from_effective_context_are_not_admitted(tmp_path, omission):
    """Controlled projection-only fixtures cannot authorize or execute a request."""
    from gui.pyxcybsim_workbench.services.llm_assist_service import effective_context_view
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from tests.gui.test_workbench_llm_execution import setup

    adapter, _ = setup(tmp_path)
    path = adapter.project / 'optional.txt'
    path.write_text('Source selection, not a memory envelope.', encoding='utf-8')
    inputs = LlmQuestionInput('Use sources.', attachments=(adapter.attachment(path),))
    prepared = adapter.prepare(inputs)
    shared, preview = prepared.shared, prepared.preview
    if omission == 'composition':
        shared = replace(shared, composition=replace(shared.composition, entries=()))
    elif omission == 'hash':
        preview = replace(preview, context=replace(preview.context,
            items=(replace(preview.context.items[0], content_hash='0' * 64),)))
    else:
        preview = replace(preview, context=replace(preview.context, items=(),
            omissions=(path.name + ':budget_rejected' if omission == 'manifest' else path.name + ':excluded',)))
    prepared = replace(prepared, shared=replace(shared, preview=preview))
    view = effective_context_view(None, prepared)
    assert source_count_text(0, 0, requested=1) in view.summary
    assert 'Admitted file sources: none' in view.details


@pytest.mark.parametrize('failure', ['stale', 'missing', 'budget'])
def test_r1_invalid_sources_block_before_preparation_or_provider(tmp_path, failure):
    from core.llm.assistance import AssistanceError
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from tests.gui.test_workbench_llm_execution import setup

    adapter, calls = setup(tmp_path)
    path = adapter.project / 'invalid.py'
    path.write_bytes(b'old = 1\r\n')
    inputs = LlmQuestionInput('Use current source.', attachments=(adapter.attachment(path),))
    if failure == 'stale':
        path.write_bytes(b'new = 2\r\n')
    elif failure == 'missing':
        path.unlink()
    else:
        path.write_bytes(b'x' * 12001)
        inputs = replace(inputs, attachments=(), target_path=path)
    with pytest.raises(AssistanceError, match='attachment_changed|attachment_missing|selected_artifact_exceeds'):
        adapter.prepare(inputs)
    assert not calls


@pytest.mark.parametrize('change', ['question', 'target', 'attachment', 'memory'])
def test_r1_inspection_and_changed_inputs_preserve_memory_consent_and_audit(case, qt, monkeypatch, change):
    _, ui, adapter, calls = case
    mixed(ui, adapter, adversarial=False)
    ui._memory_required = ('row-1',)
    ui._memory_excluded = ('row-2',)
    ui.question.setPlainText('Preserve reviewed selections.')
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    before = ui._memory_owner.snapshot()
    exact_audit = adapter.preview_text(prepared)
    assert source_count_text(0, 1) in ui._context_view.summary
    assert prepared.inputs.memory.required == ('row-1',) and prepared.inputs.memory.excluded == ('row-2',)
    assert {row.record_id for row in ui._context_view.items if row.outcome.startswith('Included')} == {
        'row-1', *[f'row-{i}' for i in range(3, 11)]}

    def denied(*args, **kwargs):
        pytest.fail('Ordinary inspection reached prepare/provider/credential authority')
    with monkeypatch.context() as guard:
        guard.setattr(adapter, 'prepare', denied)
        guard.setattr(adapter.service, '_route_factory', denied)
        guard.setattr(adapter.service, '_credential_resolver', denied)
        ui.show_effective_context()
        ui._effective_context_dialog.close()
        d = dialog(ui, qt)
        until(qt, lambda: d._projection_job is None)
        d.records.setCurrentRow(0)
        d.filter.setText('hypothesis')
        d.filter.clear()
        assert ui._consent_prepared is prepared and ui._memory_owner.snapshot() == before
        assert adapter.preview_text(prepared) == exact_audit
        if change == 'memory':
            d.records.setCurrentRow(0)
            click(d.exclude)
    if change == 'question':
        ui.question.setPlainText('Changed draft.')
    elif change == 'target':
        ui.target.setText(str(adapter.project / 'new-target.py'))
    elif change == 'attachment':
        ui.remove_snapshot(ui._attachments[0])
    assert ui.prepared is None and ui._consent_prepared is None and ui._context_view is None
    assert not calls
