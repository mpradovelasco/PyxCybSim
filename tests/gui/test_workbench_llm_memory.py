"""Native-capable exact-original capture/review and session-only working memory."""
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton
from test_workbench_llm_attachment_recovery import accept, attach, send_to_consent
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import click as native_click
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_attachment_recovery import qt as qt
from test_workbench_llm_execution import until

from core.llm import scientific_memory as m
from core.llm.state import HistoryTurn

pytestmark = pytest.mark.sandbox


def click(control):
    """Reveal the native target before clicking the feature-local scroll page."""
    from PySide6.QtWidgets import QApplication, QScrollArea
    ancestor = control.parentWidget()
    while ancestor is not None:
        if isinstance(ancestor, QScrollArea):
            ancestor.ensureWidgetVisible(control)
            QApplication.processEvents()
            break
        ancestor = ancestor.parentWidget()
    native_click(control)


def seed(ui, text=None):
    raw = text or '\ufeffAmount A_c [mg]; time h.\r\n😀 e\u0301; K[dest, origin].'
    ui.conversation = replace(ui.conversation, turns=(
        HistoryTurn('original-user','original-request','user',raw,'completed'),
        HistoryTurn('original-answer','original-request','assistant','Hypothesis remains unverified.','completed')))
    for turn in ui.conversation.turns:
        ui.session.append_turn(turn.turn_id,turn.role,turn.text)
    return raw


def dialog(ui,qt):
    ui.show_memory()
    until(qt,lambda:ui.memory_dialog is not None and ui.memory_dialog.isVisible())
    return ui.memory_dialog


def select_all_original(qt,d):
    d.original.setFocus()
    QTest.keyClick(d.original,Qt.Key.Key_A,Qt.KeyboardModifier.ControlModifier)
    qt.processEvents()
    return d.original.original_range()


def capture_approve(qt,ui,d):
    select_all_original(qt,d)
    click(d.buttons['Create proposal'])
    assert d.draft is not None,d.info.text()
    statement=d.draft.content.statement
    click(d.buttons['Approve revision'])
    state,_=ui._memory_owner.snapshot()
    assert state.heads,d.info.text()
    assert state.head(state.heads[-1][0]).content.statement==statement
    return state.heads[-1][0]


def painted(qt,ui,d,name,extra=None):
    target=os.environ.get('B1_VISUAL_OUT')
    if not target:
        return
    qt.processEvents()
    folder=Path(target)
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(name+'.png')
    assert d.grab().save(str(path))
    data=dict(qpa=qt.platformName(),dpr=d.devicePixelRatioF(),size=[d.width(),d.height()],
        viewport=[ui.session.viewport().width(),ui.session.viewport().height()],
        original_rect=[d.original.x(),d.original.y(),d.original.width(),d.original.height()],
        statement_rect=[d.statement.x(),d.statement.y(),d.statement.width(),d.statement.height()],
        info=d.info.text(),original_visible=d.original.isVisible(),extra=extra)
    path.with_suffix('.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')


@pytest.mark.parametrize('page',[0,3990])
@pytest.mark.parametrize('source',[False,True])
def test_f3_actual_qt_selection_maps_bom_crlf_unicode_and_page_boundaries(case,qt,monkeypatch,page,source):
    _,ui,adapter,calls=case
    raw='\ufeffAmount [mg].\r\n😀 e\u0301\r\n'+'x'*3970+'\r\n😀 e\u0301; K[dest, origin].\r\n'+'tail'*1100
    seed(ui,raw)
    if source:
        path=adapter.project/'original.modelspec'
        path.write_bytes(raw.encode('utf-8'))
        attach(qt,monkeypatch,ui,[path])
    d=dialog(ui,qt)
    if source:
        d.origins.setCurrentIndex(d.origins.count()-1)
    if page:
        d.page_start.setFocus()
        d.page_start.lineEdit().selectAll()
        QTest.keyClicks(d.page_start.lineEdit(),str(page))
        QTest.keyClick(d.page_start,Qt.Key.Key_Enter)
        qt.processEvents()
        assert d.page_start.value()==page
    start,end,selected=select_all_original(qt,d)
    assert (start,end)==(page,min(page+4000,len(raw)))
    assert selected==raw[start:end]
    assert '␍' in d.original.toPlainText() and '😀' in d.original.toPlainText()
    assert 'e\u0301' in selected
    if page==0:
        assert selected.startswith('\ufeff') and d.original.toPlainText().startswith('␟')
    click(d.buttons['Create proposal'])
    assert d.draft.content.statement==selected
    ref=d.draft.content.origins[0]
    state,view=ui._memory_owner.snapshot()
    assert m.resolve(ref,view)==selected
    assert m.text_hash(selected)==ref.range_hash
    painted(qt,ui,d,f'original-s{int(source)}-p{page}',dict(start=start,end=end,selected_hash=ref.range_hash,
        selected_original=selected,reference=m._plain(ref)))
    click(d.buttons['Approve revision'])
    state,_=ui._memory_owner.snapshot()
    row=state.head(state.heads[0][0])
    assert row.content.statement==selected and row.content.statement_form=='verbatim'
    assert not calls and ui.conversation.turns[0].text==raw


def test_native_review_edit_withdraw_supersede_restore_delete_and_required_block(case,qt):
    _,ui,_,calls=case
    seed(ui)
    until(qt,lambda:ui.session.job is None and not ui.session.layout_timer.isActive())
    QTest.qWait(100)  # Settle native deferred dock/layout and transcript paint events.
    initial_status=ui.status.text()
    initial_notice=(ui.notice.text(),ui.notice.isVisible())
    before=(ui.session.viewport().width(),ui.session.viewport().height())
    def layout_facts():
        return {name: (control.height(), control.sizeHint().height(), control.minimumSizeHint().height())
            for name in ('context_summary_button', 'status', 'notice', 'activity', 'normal_send_button', 'memory_button', 'question', 'chat_controls', 'tabs')
            for control in [getattr(ui, name)]}
    before_layout = layout_facts()
    d=dialog(ui,qt)
    key=capture_approve(qt,ui,d)
    d.records.setCurrentRow(0)
    state,_=ui._memory_owner.snapshot()
    first=state.head(key)
    click(d.buttons['Edit and review'])  # UXR1: inspection is read-only; review is deliberate.
    assert d.draft.content.origins==first.content.origins
    from PySide6.QtGui import QAccessible
    assert QAccessible.queryAccessibleInterface(d.original).text(QAccessible.Text.Name)==d.original.accessibleName()
    assert json.loads(d.provenance.toPlainText())['origins']==m._plain(first.content.origins)
    d.statement.setPlainText('A_c is a working amount convention, not a validation result.')
    click(d.fidelity)
    click(d.buttons['Approve revision'])
    state,_=ui._memory_owner.snapshot()
    assert state.head(key).content.statement_form=='user_paraphrase'
    assert state.head(key).content.fidelity_attested
    assert state.head(key).content.validation_status=='unverified'
    d.records.setCurrentRow(0)
    click(d.required)
    assert ui._memory_required==(key,)
    painted(qt,ui,d,'review-paraphrase-required')
    click(d.buttons['Withdraw'])
    d.hide()
    ui.question.setPlainText('Continue using the required convention.')
    send_to_consent(qt,ui)
    assert ui._consent_prepared is None and not calls
    d.show()
    d.records.setCurrentRow(0)
    d.versions.setCurrentIndex(d.versions.findData(first.revision_hash))
    click(d.buttons['Restore revision'])
    click(d.buttons['Approve revision'])
    state,_=ui._memory_owner.snapshot()
    assert state.head(key).revision_hash!=first.revision_hash
    assert state.head(key).content.statement==first.content.statement
    d.records.setCurrentRow(0)
    click(d.buttons['Supersede revision'])
    d.statement.setPlainText('Alternative reviewed amount hypothesis.')
    click(d.fidelity)
    click(d.buttons['Approve revision'])
    state,view=ui._memory_owner.snapshot()
    assert len(state.revisions)>=5
    d.records.setCurrentRow(0)
    painted(qt,ui,d,'review-revisions-restored')
    click(d.buttons['Delete derived record'])
    assert ui._memory_owner.snapshot()[0].revisions==()
    assert ui.prepared is None and ui.conversation.turns==view.conversation.turns
    d.close()
    # Compare the same main-panel state. The deliberate failed Send above changes
    # the existing wrapping status label; it is not an added memory control row.
    ui.status.setText(initial_status)
    ui.notice.setText(initial_notice[0])
    ui.notice.setVisible(initial_notice[1])
    qt.processEvents()
    print('UXR1_CLOSED_LAYOUT=' + json.dumps(dict(before=before_layout, after=layout_facts(),
        summary=ui.context_summary_button.label.text())))
    assert before==(ui.session.viewport().width(),ui.session.viewport().height())


def test_history_disabled_memory_send_exclusion_and_new_scope_cleanup(case,qt):
    _,ui,adapter,calls=case
    original=seed(ui)
    d=dialog(ui,qt)
    key=capture_approve(qt,ui,d)
    d.records.setCurrentRow(0)
    click(d.exclude)
    d.hide()
    ui.question.setPlainText('One request without optional memory.')
    send_to_consent(qt,ui)
    assert all(x.role!='scientific_working_memory' for x in ui._consent_prepared.preview.context.items)
    assert any('excluded_for_request' in x for x in ui._consent_prepared.preview.context.omissions)
    accept(qt,ui)
    assert not ui._memory_excluded
    ui.question.setPlainText('Now reuse reviewed scientific memory.')
    send_to_consent(qt,ui)
    assert any(x.role=='scientific_working_memory' for x in ui._consent_prepared.preview.context.items)
    accept(qt,ui)
    assert len(calls)==2 and original in [t.text for t in ui.conversation.turns]
    payload=json.loads(calls[-1][1]['user'])
    memory=[x for x in payload['context'] if x['role']=='scientific_working_memory']
    assert len(memory)==1 and 'unverified' in memory[0]['text']
    assert not adapter.service.state.history_policy(adapter.project)['enabled']
    assert not (adapter.service.state.locations.user/'history').exists()
    ui.clear_session(confirmed=True)
    assert not ui._memory_owner.snapshot()[0].heads
    assert ui._memory_owner.snapshot()[1].sources==()
    assert key not in dict(ui._memory_owner.snapshot()[0].heads)


def test_native_conflict_and_source_removal_freshness_are_visible(case,qt,monkeypatch):
    _,ui,adapter,calls=case
    seed(ui)
    path=adapter.project/'current.modelspec'
    path.write_bytes(b'K[dest, origin]; amount mg; time h.\r\n')
    attach(qt,monkeypatch,ui,[path])
    d=dialog(ui,qt)
    d.origins.setCurrentIndex(d.origins.count()-1)
    key=capture_approve(qt,ui,d)
    d.records.setCurrentRow(0)
    click(d.required)
    assert ui._memory_required==(key,)
    source=ui._attachments[0]
    ui.remove_snapshot(source)
    d.refresh()
    d.records.setCurrentRow(0)
    assert 'Original source is no longer selected' in d.info.text()
    painted(qt,ui,d,'source-missing-required')
    assert not calls
    d.hide()
    ui.question.setPlainText('Use missing required source convention.')
    send_to_consent(qt,ui)
    assert ui._consent_prepared is None


def test_native_conflict_required_block_and_cancelled_draft(case,qt):
    _,ui,_,calls=case
    seed(ui)
    d=dialog(ui,qt)
    first=capture_approve(qt,ui,d)
    select_all_original(qt,d)
    click(d.buttons['Create proposal'])
    click(d.buttons['Reject draft'])
    assert len(ui._memory_owner.snapshot()[0].revisions)==1
    select_all_original(qt,d)
    click(d.buttons['Create proposal'])
    state,_=ui._memory_owner.snapshot()
    d.relations.setText(f'contradicts|{first}|{state.head(first).revision_hash}')
    click(d.buttons['Approve revision'])
    d.records.setCurrentRow(0)
    assert 'Conflicting records need review' in d.info.text()
    click(d.required)
    painted(qt,ui,d,'conflict-required')
    d.hide()
    ui.question.setPlainText('Use the conflicting required convention.')
    send_to_consent(qt,ui)
    assert ui._consent_prepared is None and not calls


def test_saved_open_and_scope_change_never_restore_memory(case,qt,monkeypatch):
    from test_workbench_llm_continuity import complete
    from test_workbench_llm_persistence import enable, reopen
    _,ui,adapter,_=case
    enable(qt,ui,adapter,monkeypatch)
    complete(qt,ui,'Amount A_c [mg]; time h. Working convention only.')
    d=dialog(ui,qt)
    capture_approve(qt,ui,d)
    d.close()
    ui.save_history()
    until(qt,lambda:ui._job is None)
    record=ui.conversation
    saved=adapter.service.state.read_conversation(adapter.project,record.conversation_id)
    assert saved==record
    reopen(qt,ui,record)
    state,view=ui._memory_owner.snapshot()
    assert not state.revisions and view.conversation==record
    d=dialog(ui,qt)
    capture_approve(qt,ui,d)
    epoch=ui._memory_owner.snapshot()[0].owner_epoch
    d.close()
    ui.project.setText(str(adapter.project/'other-scope'))
    ui.scope_changed()
    state,_=ui._memory_owner.snapshot()
    assert state.owner_epoch!=epoch and not state.revisions


def test_memory_followups_after_long_answer_remain_actually_painted(case,qt):
    from test_workbench_llm_continuity import complete
    from test_workbench_llm_execution import FakeProvider

    from core.llm.providers.base import LLMResponse
    _,ui,adapter,calls=case
    class Answers(FakeProvider):
        def generate(self,**kwargs):
            self.calls.append(('generation',kwargs))
            text=('A1 long working explanation\n'+'Unverified scientific working text. '*900
                if len(self.calls)==1 else f'PAINTED Q{len(self.calls)} derived memory follow-up.')
            return LLMResponse(text,kwargs['model'],{})
    adapter.service._route_factory=lambda route:Answers(route,calls)
    complete(qt,ui,'Amount A_c in mg; time h. Working convention only.')
    d=dialog(ui,qt)
    capture_approve(qt,ui,d)
    d.close()
    for number in (2,3):
        complete(qt,ui,f'Question {number}: reuse the reviewed convention.')
        index=len(ui.session.model.turns)-1
        until(qt,lambda index=index:index in ui.session.rows and bool(ui.session.rows[index].browser.toPlainText()),timeout=10)
        row=ui.session.rows[index]
        assert row.isVisible() and row.geometry().intersects(ui.session.viewport().rect())
        assert f'PAINTED Q{number}' in row.browser.toPlainText()
        assert any(x['role']=='scientific_working_memory' for x in json.loads(calls[-1][1]['user'])['context'])
        target=os.environ.get('B1_VISUAL_OUT')
        if target:
            path=Path(target)/f'conversation-long-a1-q{number}.png'
            assert ui.grab().save(str(path))


def test_origin_view_reuse_tracks_actual_immutable_inputs(case,qt):
    _,ui,_,_=case
    seed(ui)
    ui.sync_memory_origins()
    _,first=ui._memory_owner.snapshot()
    ui.sync_memory_origins()
    assert ui._memory_owner.snapshot()[1] is first
    ui.conversation=replace(ui.conversation,updated='new-revision')
    ui.sync_memory_origins()
    assert ui._memory_owner.snapshot()[1] is not first
    assert ui._memory_owner.snapshot()[1].conversation is ui.conversation


@pytest.mark.parametrize('edit_unit', [False, True])
def test_r1_native_review_retains_untouched_qualifiers_and_source_dependency(case, qt, edit_unit):
    _, ui, adapter, calls = case
    seed(ui)
    path = adapter.project / 'r1-qualifiers.modelspec'
    source_text = 'A_c [mg]; time h; CORE; K[dest, origin].'
    path.write_bytes(source_text.encode('utf-8'))
    attachment = adapter.attachment(path)
    ui._attachments = (attachment,)
    ui.sync_memory_origins()
    session, view = ui._memory_owner.snapshot()
    source = view.sources[0]
    def qualifier(name, value):
        start = source_text.index(value)
        return m.Qualifier(name, value, (m.source_span(source, start, start + len(value)),))
    qualifiers = (qualifier('unit_text', 'mg'), qualifier('symbol', 'A_c'),
        qualifier('scope_text', 'CORE'), qualifier('unit_text', 'h'))
    draft = m.propose_capture(session, view, m.turn_span(view, 0, 0, 18), record_id='qualified', kind='hypothesis')
    draft = replace(draft, content=replace(draft.content, qualifiers=qualifiers))
    initial = m.publish_review(session, view, draft, action_id='initial-qualified', explicit_action=True)
    ui.publish_memory(initial, session, view)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    qt.processEvents()
    if edit_unit:
        click(d.buttons['Edit and review'])
        d.units.setFocus()
        d.units.selectAll()
        QTest.keyClicks(d.units, 'ug')
    else:
        click(d.buttons['Edit and review'])
    click(d.buttons['Approve revision'])
    reviewed, _ = ui._memory_owner.snapshot()
    head = reviewed.head('qualified')
    expected = ((m.Qualifier('unit_text', 'ug', user_assertion=True), *qualifiers[1:])
        if edit_unit else qualifiers)
    assert head.content.qualifiers == expected
    assert head.content.origins == draft.content.origins and head.content.evidence == draft.content.evidence
    assert head.receipt != initial.head('qualified').receipt
    assert head.content.validation_status == 'unverified'
    d.records.setCurrentRow(0)
    qt.processEvents()
    click(next(button for button in d.findChildren(QPushButton) if button.text() == 'Scientific details…'))
    assert d.provenance.isVisible()
    painted(qt, ui, d, f'r1-qualifier-edit-{edit_unit}', dict(qualifiers=m._plain(head.content.qualifiers)))
    ui.remove_snapshot(attachment)
    current, origins = ui._memory_owner.snapshot()
    assert 'memory_source_not_currently_selected' in m.reasons(current, current.head('qualified'), origins)
    with pytest.raises(m.MemoryError, match='required_memory_invalid:memory_source_not_currently_selected'):
        m.MemoryRequest(current, origins, required=('qualified',)).eligible()
    assert not calls


@pytest.mark.parametrize('transition', ['mouse', 'keyboard', 'page', 'selection', 'forged-pane'])
def test_r1_original_transition_cannot_approve_an_old_draft(case, qt, transition):
    _, ui, _, calls = case
    seed(ui, 'Amount A_c [mg], time h.\r\n' + 'x' * 4100)
    d = dialog(ui, qt)
    d.raise_()
    d.activateWindow()
    qt.processEvents()
    select_all_original(qt, d)
    click(d.buttons['Create proposal'])
    assert d.draft is not None
    if transition == 'keyboard':
        d.origins.setFocus()
        QTest.keyClick(d.origins, Qt.Key.Key_Down)
    elif transition == 'mouse':
        d.origins.showPopup()
        try:
            qt.processEvents()
            index = d.origins.model().index(1, 0)
            d.origins.view().scrollTo(index)
            QTest.qWaitForWindowExposed(d.origins.view().window())
            target = os.environ.get('B1_VISUAL_OUT')
            if target:
                folder = Path(target)
                folder.mkdir(parents=True, exist_ok=True)
                assert d.origins.view().window().grab().save(str(folder / 'r1-mouse-popup.png'))
            QTest.mouseMove(d.origins.view().viewport(), d.origins.view().visualRect(index).center())
            # Respect Qt's native popup opening-release guard before a distinct
            # deliberate mouse selection; a same-tick release is ignored.
            QTest.qWait(400)
            QTest.mousePress(d.origins.view().viewport(), Qt.MouseButton.LeftButton,
                pos=d.origins.view().visualRect(index).center())
            QTest.qWait(100)
            QTest.mouseRelease(d.origins.view().viewport(), Qt.MouseButton.LeftButton,
                pos=d.origins.view().visualRect(index).center())
            qt.processEvents()
        finally:
            d.origins.hidePopup()
        assert d.origins.currentIndex() == 1, ('Native popup mouse selection did not change the original',
            d.origins.view().visualRect(index), d.origins.view().viewport().rect(), d.origins.view().isVisible())
    elif transition == 'page':
        d.page_start.setFocus()
        QTest.keyClick(d.page_start, Qt.Key.Key_Up)
    elif transition == 'selection':
        d.original.setFocus()
        QTest.keyClick(d.original, Qt.Key.Key_Home, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(d.original, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    else:
        # Exercise the approval guard even when the normal invalidation callback
        # is bypassed. The pane is read-only to normal users.
        d.original.blockSignals(True)
        d.original.set_original(ui.conversation.turns[1].text)
        d.original.blockSignals(False)
    qt.processEvents()
    if transition != 'forged-pane':
        assert d.draft is None, (transition, d.origins.currentIndex(), d.original.textCursor().position(),
            d.original.textCursor().anchor())
    click(d.buttons['Approve revision'])
    assert not ui._memory_owner.snapshot()[0].heads and not calls
    assert 'No record was published' in d.info.text() and 'original' in d.info.text()
    painted(qt, ui, d, 'r1-original-transition-' + transition)


def r2_review_omissions(ui, qt, omissions, *, paraphrase=False):
    seed(ui)
    ui.sync_memory_origins()
    state, view = ui._memory_owner.snapshot()
    draft = m.propose_capture(state, view, m.turn_span(view, 0, 0, 18),
        record_id='r2-omissions', kind='hypothesis')
    changes = dict(declared_omissions=omissions)
    if paraphrase:
        changes.update(statement='Working hypothesis remains unverified.',
            statement_form='user_paraphrase', fidelity_attested=True)
    draft = replace(draft, content=replace(draft.content, **changes))
    approved = m.publish_review(state, view, draft, action_id='r2-initial', explicit_action=True)
    ui.publish_memory(approved, state, view)
    d = dialog(ui, qt)
    d.records.setCurrentRow(0)
    qt.processEvents()
    click(next(b for b in d.findChildren(QPushButton) if b.text() == 'Scientific details…'))
    click(d.buttons['Edit and review'])  # Preserve every original receipt/omission oracle.
    return d, approved.head('r2-omissions')


def r2_assert_exact_review(before, after, omissions, *, fidelity=False):
    import hashlib
    from dataclasses import asdict
    expected = replace(before.content, declared_omissions=omissions,
        parent_revision=before.revision_hash, derivation='user_edit_v1', fidelity_attested=fidelity)
    assert after.content == expected  # Includes every qualifier, origin and evidence field.
    encoded = json.dumps([m.POLICY, asdict(expected)], sort_keys=True,
        ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    assert after.receipt.content_hash == after.content.content_hash == hashlib.sha256(encoded).hexdigest()
    assert after.receipt != before.receipt and after.revision_hash != before.revision_hash
    with pytest.raises(m.MemoryError, match='memory_review_receipt_mismatch'):
        m.MemoryRevision(after.content, before.receipt)


@pytest.mark.parametrize('omissions', [
    (), ('',), ('  STATIC only; real-runtime NOT RUN  ', 'F; depot interpretation unknown'),
    (' \t ', '', 'a;b|c, d', 'a;b|c, d', 'last '),
    ('\ufeff😀 e\u0301\r\nsecond\nthird\t', '"quoted" \\ path;'),
    ('long; ' + 'x' * 33000, ' end '),
], ids=['empty-list', 'empty-string', 'reported-delimiters', 'spaces-order-duplicates', 'unicode-controls', 'long'])
@pytest.mark.parametrize('open_json', [False, True])
def test_r2_neutral_omissions_keep_exact_tuple_and_fresh_receipt(case, qt, omissions, open_json):
    _, ui, _, calls = case
    d, before = r2_review_omissions(ui, qt, omissions)
    assert d.omissions.isReadOnly()
    if open_json:
        click(d.edit_omissions)
        assert tuple(json.loads(d.omissions_json.toPlainText())) == omissions
        assert d.omissions_json.isVisible()
    painted(qt, ui, d, f'r2-neutral-json-{open_json}-{len(omissions)}-{sum(map(len, omissions))}',
        dict(before=m._plain(before), reviewed_omissions=omissions))
    click(d.buttons['Approve revision'])
    state, view = ui._memory_owner.snapshot()
    after = state.head('r2-omissions')
    r2_assert_exact_review(before, after, omissions)
    assert not m.reasons(state, after, view) and not calls


@pytest.mark.parametrize('edited', [
    ('  revised; STATIC ONLY  ', '', 'F|depot, unknown', '\t', '😀 e\u0301\r\nline'), (),
], ids=['exact-strings', 'explicit-clear'])
@pytest.mark.parametrize('keyboard', [False, True])
def test_r2_deliberate_json_edit_approves_exact_reviewed_list(case, qt, edited, keyboard):
    _, ui, _, calls = case
    d, before = r2_review_omissions(ui, qt, (' Original; uncertainty ', 'second'))
    if keyboard:
        d.edit_omissions.setFocus()
        QTest.keyClick(d.edit_omissions, Qt.Key.Key_Space)
        qt.processEvents()
    else:
        click(d.edit_omissions)
    assert d.omissions_json.isVisible()
    d.omissions_json.setFocus()
    QTest.keyClick(d.omissions_json, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(d.omissions_json, json.dumps(edited, ensure_ascii=True))
    qt.processEvents()
    assert tuple(json.loads(d.omissions_json.toPlainText())) == edited
    # Reopening the editor must not discard unsaved scientific annotations.
    click(d.edit_omissions)
    assert tuple(json.loads(d.omissions_json.toPlainText())) == edited
    painted(qt, ui, d, f'r2-edited-{keyboard}-{len(edited)}',
        dict(before=m._plain(before), reviewed_json=d.omissions_json.toPlainText(), approved_omissions=edited))
    click(d.buttons['Approve revision'])
    state, view = ui._memory_owner.snapshot()
    after = state.head('r2-omissions')
    r2_assert_exact_review(before, after, edited)
    assert not m.reasons(state, after, view) and not calls
    d.records.setCurrentRow(0)
    qt.processEvents()
    assert json.loads(d.provenance.toPlainText())['omissions'] == list(edited)
    click(d.buttons['Edit and review'])
    click(d.edit_omissions)
    assert tuple(json.loads(d.omissions_json.toPlainText())) == edited
    painted(qt, ui, d, f'r2-approved-{keyboard}-{len(edited)}', dict(after=m._plain(after)))


@pytest.mark.parametrize('raw', ['one; two', '["unterminated]', '{}', 'null', '"scalar"',
    '["valid", 1]', '[true]', '[[]]', '["valid"] trailing'])
def test_r2_invalid_omission_edit_rejects_without_publication_or_cleanup(case, qt, raw):
    _, ui, _, calls = case
    d, before = r2_review_omissions(ui, qt, (' KEEP; exact ', ''))
    state, _ = ui._memory_owner.snapshot()
    click(d.edit_omissions)
    d.omissions_json.setPlainText(raw)
    click(d.buttons['Approve revision'])
    assert ui._memory_owner.snapshot()[0] is state
    assert d.draft is not None and d.omissions_json.toPlainText() == raw
    assert 'Omissions must be a JSON array of strings' in d.info.text()
    assert state.head('r2-omissions') == before and not calls


@pytest.mark.parametrize('reattest', [False, True])
def test_r2_omissions_edit_never_restores_paraphrase_fidelity_implicitly(case, qt, reattest):
    _, ui, _, calls = case
    d, before = r2_review_omissions(ui, qt, (' STATIC; only ',), paraphrase=True)
    assert not d.fidelity.isChecked()
    click(d.edit_omissions)
    if reattest:
        click(d.fidelity)
    click(d.buttons['Approve revision'])
    state, view = ui._memory_owner.snapshot()
    after = state.head('r2-omissions')
    r2_assert_exact_review(before, after, before.content.declared_omissions, fidelity=reattest)
    assert ('memory_unsupported_statement' in m.reasons(state, after, view)) is (not reattest)
    assert not calls
