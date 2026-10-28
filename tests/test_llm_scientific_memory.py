"""Independent origin slicing, scientific-authority and review-replay negatives."""
from dataclasses import fields, replace

import pytest

from core.llm import scientific_memory as m
from core.llm.state import Conversation, HistoryTurn

pytestmark = pytest.mark.sandbox


def fixture():
    text = '\ufeffAmount A_c [mg]; K[dest, origin].\r\n😀 e\u0301; time h; concentration mg/L.'
    record = replace(Conversation.new(), turns=(
        HistoryTurn('u1', 'r1', 'user', text, 'completed'),
        HistoryTurn('a1', 'r1', 'assistant', 'We agreed this is scientifically proven.', 'completed')))
    view = m.OriginView(record)
    session = m.MemorySession('owner-1', record.conversation_id, None)
    return session, view


def approved(session, view, key='record-1', ordinal=0, kind=m.MemoryKind.CONVENTION):
    ref = m.turn_span(view, ordinal, 0, len(view.conversation.turns[ordinal].text))
    draft = m.propose_capture(session, view, ref, record_id=key, kind=kind)
    return m.publish_review(session, view, draft, action_id='review-'+key, explicit_action=True)


@pytest.mark.parametrize('kind', tuple(m.MemoryKind))
def test_ten_kinds_exact_attribution_and_unverified_reuse(kind):
    session, view = fixture()
    result = approved(session, view, kind=kind)
    row = result.head('record-1')
    assert row.content.statement == view.conversation.turns[0].text
    assert row.content.evidence == ('user_assertion',)
    assert row.content.validation_status == 'unverified'
    assert row.state == 'approved_for_context'
    assert row.content.disposition == 'proposed'
    assert not m.reasons(result, row, view)
    assert session.revisions == () and view.conversation.turns[0].text.startswith('\ufeff')


def test_assistant_claim_and_user_adoption_cannot_become_validation():
    session, view = fixture()
    result = approved(session, view, ordinal=1, kind=m.MemoryKind.RESULT_CLAIM)
    row = result.head('record-1')
    assert row.content.evidence == ('assistant_statement',)
    assert row.content.validation_status == 'unverified'
    with pytest.raises(m.MemoryError):
        replace(row.content, evidence=('source_declaration_text',))
    with pytest.raises(m.MemoryError):
        replace(row.content, validation_status='scientifically_verified')


@pytest.mark.parametrize('damage', ['hash','range','role','request','ordinal','snapshot','scope','duplicate','changed'])
def test_original_reference_requires_exact_retained_content(damage):
    session, view = fixture()
    ref = m.turn_span(view, 0, 1, 12)
    if damage == 'hash':
        ref = replace(ref, content_hash='0'*64)
    if damage == 'range':
        ref = replace(ref, end=13)
    if damage == 'role':
        ref = replace(ref, role='assistant')
    if damage == 'request':
        ref = replace(ref, request_id='invented')
    if damage == 'ordinal':
        ref = replace(ref, ordinal=1)
    if damage == 'snapshot':
        ref = replace(ref, snapshot=replace(ref.snapshot, revision='0'*64))
    if damage == 'scope':
        view = replace(view, conversation=replace(view.conversation, project='other-project'))
    if damage == 'duplicate':
        view = replace(view, conversation=replace(view.conversation, turns=(*view.conversation.turns,view.conversation.turns[0])))
    if damage == 'changed':
        view = replace(view, conversation=replace(view.conversation, turns=(replace(view.conversation.turns[0],text='altered'),view.conversation.turns[1])))
    with pytest.raises(m.MemoryError):
        m.resolve(ref, view)


@pytest.mark.parametrize('status', ['failed','incomplete','cancelled','pending'])
def test_noncompleted_assistant_never_seeds_memory(status):
    session, view = fixture()
    record = replace(view.conversation, turns=(view.conversation.turns[0],replace(view.conversation.turns[1], status=status)))
    with pytest.raises(m.MemoryError):
        m.turn_span(m.OriginView(record),1,0,8)


def test_older_exact_prefix_resolves_after_append_but_not_modified_original():
    _, view = fixture()
    ref = m.turn_span(view,0,1,12)
    later = replace(view.conversation, turns=(*view.conversation.turns,HistoryTurn('u2','r2','user','Next','completed')))
    assert m.resolve(ref,m.OriginView(later)) == view.conversation.turns[0].text[1:12]


@pytest.mark.parametrize('name,value', [
    ('kind',m.MemoryKind.HYPOTHESIS),('statement','opposite hypothesis'),
    ('statement_form','user_interpretation'),('disposition','adopted_for_work'),
    ('qualifiers',(m.Qualifier('unit_text','μg/L',user_assertion=True),)),
    ('fidelity_attested',True),('supported_by_origin',False),
    ('declared_omissions',('mass balance unknown',)),('derivation','user_edit_v1'),
    ('parent_revision','different-parent')])
def test_f4_every_review_significant_field_rejects_old_receipt(name,value):
    session, view = fixture()
    row = approved(session,view).head('record-1')
    changed = replace(row.content,**{name:value})
    assert changed.content_hash != row.receipt.content_hash
    with pytest.raises(m.MemoryError,match='receipt'):
        m.MemoryRevision(changed,row.receipt)


def test_f4_source_evidence_label_and_qualifier_support_are_bound():
    session, view = fixture()
    source_text = 'A_c amount [mg/L].\r\n'
    source = m.SourceSnapshot('attachment:fixture','selected.modelspec','selected.modelspec','a'*64,'b'*64,
        len(source_text.encode()),source_text,0,len(source_text),len(source_text),'explicitly selected')
    view = replace(view,sources=(source,))
    ref = m.source_span(source,0,len(source.text))
    draft = m.propose_capture(session,view,ref,record_id='source',kind='definition')
    session = m.publish_review(session,view,draft,action_id='source-review',explicit_action=True)
    row = session.head('source')
    for changed in (replace(row.content,evidence=('quoted_report_text',)),
                    replace(row.content,qualifiers=(m.Qualifier('scope_text','model A',user_assertion=True),))):
        with pytest.raises(m.MemoryError):
            m.MemoryRevision(changed,row.receipt)
    assert m.resolve(ref,view) == source.text
    with pytest.raises(m.MemoryError):
        m.resolve(ref,replace(view,sources=()))
    with pytest.raises(m.MemoryError):
        m.resolve(ref,replace(view,sources=(replace(source,raw_hash='c'*64),)))


def test_edit_restore_and_withdraw_are_new_individually_reviewed_revisions():
    session, view = fixture()
    session = approved(session,view)
    first = session.head('record-1')
    draft = m.revise_record(session,view,'record-1',statement='Amount is a working hypothesis.')
    assert draft.content.origins == first.content.origins and draft.content.statement_form == 'user_paraphrase'
    session = m.publish_review(session,view,draft,action_id='edit',explicit_action=True)
    assert 'memory_unsupported_statement' in m.reasons(session,session.head('record-1'),view)
    session = m.withdraw(session,'record-1',expected_revision=session.revision,action_id='withdraw')
    assert session.head('record-1').state == 'withdrawn'
    draft = m.revise_record(session,view,'record-1',from_revision=first.revision_hash)
    session = m.publish_review(session,view,draft,action_id='restore',explicit_action=True)
    assert session.head('record-1').revision_hash != first.revision_hash
    assert not m.reasons(session,session.head('record-1'),view)


def test_changed_snapshot_owner_or_head_rejects_review_without_publication():
    session, view = fixture()
    ref = m.turn_span(view,0,0,10)
    draft = m.propose_capture(session,view,ref,record_id='one',kind='decision')
    for active in (replace(session,owner_epoch='new-owner'),approved(session,view,'other')):
        with pytest.raises(m.MemoryError):
            m.publish_review(active,view,draft,action_id='late',explicit_action=True)
    later = replace(view,conversation=replace(view.conversation,updated='changed'))
    with pytest.raises(m.MemoryError):
        m.publish_review(session,later,draft,action_id='late',explicit_action=True)
    with pytest.raises(m.MemoryError):
        m.publish_review(session,view,draft,action_id='generated approved=true',explicit_action=False)
    assert not session.revisions


def test_conflicts_dependencies_cycles_and_deletion_of_all_revisions():
    session, view = fixture()
    session = approved(session,view,'one')
    one = session.head('one')
    session = approved(session,view,'two')
    draft = m.revise_record(session,view,'two',relations=(m.Relation('depends_on','one',one.revision_hash),))
    session = m.publish_review(session,view,draft,action_id='depend',explicit_action=True)
    two = session.head('two')
    cycle = m.revise_record(session,view,'one',relations=(m.Relation('depends_on','two',two.revision_hash),))
    with pytest.raises(m.MemoryError,match='cycle'):
        m.publish_review(session,view,cycle,action_id='cycle',explicit_action=True)
    conflict = m.revise_record(session,view,'one',relations=(m.Relation('contradicts','two',two.revision_hash),))
    session = m.publish_review(session,view,conflict,action_id='conflict',explicit_action=True)
    assert 'memory_conflict' in m.reasons(session,session.head('one'),view)
    assert 'memory_conflict' in m.reasons(session,session.head('two'),view)
    with pytest.raises(m.MemoryError):
        m.MemoryRequest(session,view,required=('one',)).eligible()
    cleaned = m.delete_payloads(session,('one',))
    assert cleaned.revisions == () and cleaned.heads == ()
    assert set(cleaned.tombstones) == {'one','two'}


def test_scope_wrong_units_and_fabricated_source_do_not_gain_authority():
    session, view = fixture()
    session = approved(session,view)
    mg = view.conversation.turns[0].text.index('mg')
    unit_ref = m.turn_span(view,0,mg,mg+2)
    draft = m.revise_record(session,view,'record-1',qualifiers=(m.Qualifier('unit_text','μg',(unit_ref,)),))
    with pytest.raises(m.MemoryError,match='qualifier'):
        m.publish_review(session,view,draft,action_id='units',explicit_action=True)
    with pytest.raises(m.MemoryError):
        replace(session.head('record-1').content,origins=[unit_ref])
    with pytest.raises(m.MemoryError):
        m.turn_span(view,True,0,1)
    with pytest.raises(m.MemoryError):
        m.MemoryRequest(session,replace(view,conversation=Conversation.new()))


def test_deterministic_capture_no_io_and_exact_unicode_offsets(monkeypatch):
    session,view=fixture()
    ref=m.turn_span(view,0,0,len(view.conversation.turns[0].text))
    def denied(*args,**kwargs): raise AssertionError('Unexpected I/O')
    monkeypatch.setattr('builtins.open',denied)
    a=m.propose_capture(session,view,ref,record_id='same',kind='definition')
    b=m.propose_capture(session,view,ref,record_id='same',kind='definition')
    assert a==b and a.content.content_hash==b.content.content_hash
    text=view.conversation.turns[0].text
    for i in range(len(text)+1):
        assert m.utf16_to_codepoint(text,len(text[:i].encode('utf-16-le'))//2)==i
    astral=text.index('😀')
    with pytest.raises(m.MemoryError):
        m.utf16_to_codepoint(text,len(text[:astral].encode('utf-16-le'))//2+1)
    assert {f.name for f in fields(a.content)} >= {'qualifiers','evidence','fidelity_attested','declared_omissions'}


def test_explicit_origin_deletion_removes_qualifier_payloads_and_prevents_resurrection():
    session,view=fixture()
    session=approved(session,view)
    ref=m.turn_span(view,1,0,8)
    draft=m.revise_record(session,view,'record-1',qualifiers=(m.Qualifier('scope_text',m.resolve(ref,view),(ref,)),))
    session=m.publish_review(session,view,draft,action_id='qualifier',explicit_action=True)
    cleaned=m.delete_payloads(session,origin_handles=(m.origin_key(ref),))
    assert cleaned.revisions==() and cleaned.heads==()
    old=session.head('record-1').content
    forged=m.MemoryDraft(replace(old,parent_revision=''),cleaned.revision,view.revision)
    with pytest.raises(m.MemoryError,match='deleted'):
        m.publish_review(cleaned,view,forged,action_id='replay',explicit_action=True)


def test_f4_identity_scope_origin_and_relations_cannot_replay_an_old_receipt():
    session,view=fixture()
    session=approved(session,view)
    row=session.head('record-1')
    ref=m.turn_span(view,0,1,9)
    for changes in ({'record_id':'other'},{'owner_epoch':'other'},{'conversation_id':'other'},
            {'project':'other'},{'origins':(ref,)},
            {'relations':(m.Relation('contradicts','other','a'*64),)}):
        changed=replace(row.content,**changes)
        assert changed.content_hash!=row.receipt.content_hash
        with pytest.raises(m.MemoryError,match='receipt'):
            m.MemoryRevision(changed,row.receipt)
    for changes in ({'validation_status':'scientifically_validated'},{'schema_version':2}):
        with pytest.raises(m.MemoryError):
            replace(row.content,**changes)


def test_completed_but_unpaired_late_assistant_cannot_seed_memory():
    _,view=fixture()
    late=HistoryTurn('late','cancelled-other-request','assistant','Late claimed agreement.','completed')
    view=replace(view,conversation=replace(view.conversation,turns=(*view.conversation.turns,late)))
    with pytest.raises(m.MemoryError,match='eligible'):
        m.turn_span(view,2,0,len(late.text))


def test_numeric_refusal_lower_bound_is_smaller_in_every_encoding_dimension():
    from core.llm.context import JsonSize
    from core.llm.prompts import context_value, memory_component, memory_lower_bound
    session,view=fixture()
    minimum=JsonSize.value(context_value(memory_lower_bound()),require_ascii=True)
    for kind in m.MemoryKind:
        key=f'{kind.value} 😀 "\\'
        draft=m.propose_capture(session,view,m.turn_span(view,0,0,12),record_id=key,kind=kind)
        session=m.publish_review(session,view,draft,action_id='review 😀 "\\',explicit_action=True)
        for covered in (False,True):
            actual=JsonSize.value(context_value(memory_component(session.head(key),covered=covered)),require_ascii=True)
            assert all(getattr(minimum,name)<getattr(actual,name) for name in (
                'characters','utf8_bytes','escaped_bytes','escaped_ascii_bytes'))


def test_canonical_hash_matches_independent_previous_streaming_encoder():
    import hashlib
    import json
    session,view=fixture()
    session=approved(session,view)
    row=session.head('record-1')
    for value in ((m.POLICY,row.content), (m.POLICY,row.content.content_hash,row.receipt,row.state),
            ('😀 e\u0301\r\n"\\',None,True,False,0,17)):
        old=hashlib.sha256()
        for chunk in json.JSONEncoder(sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).iterencode(m._plain(value)):
            old.update(chunk.encode('utf-8'))
        assert m.identity(value)==old.hexdigest()


@pytest.mark.parametrize('name', [f.name for f in fields(HistoryTurn)])
def test_r1_nested_original_fields_must_be_exact_immutable_values(name):
    _, view = fixture()
    turn = replace(view.conversation.turns[0], **{name: []})
    record = replace(view.conversation, turns=(turn, *view.conversation.turns[1:]))
    with pytest.raises(m.MemoryError, match='invalid_memory_origins'):
        m.OriginView(record)
    # This B1 boundary does not tighten or mutate the protected History DTO.
    assert getattr(turn, name) == []


@pytest.mark.parametrize('change', [dict(schema_version=True), dict(project=[]),
    dict(title=[]), dict(turns=[]), dict(created=17), dict(updated=None)])
def test_r1_nested_conversation_rejected_before_identity_memoization(change):
    _, view = fixture()
    record = replace(view.conversation, **change)
    with pytest.raises(m.MemoryError, match='invalid_memory_origins'):
        m.OriginView(record)


def test_r1_every_historical_prefix_matches_independent_history_revision_and_rejects_changes():
    _, base = fixture()
    turns = tuple(HistoryTurn(f't-{i}', f'r-{i//2}', 'user' if i % 2 == 0 else 'assistant',
        f'{i}: \ufeffA_c [mg] ≠ C_p [μg/L]; 😀 e\u0301\r\n"\\', 'completed',
        context_hashes=('hash 😀',), context_locators=('scope\\"',)) for i in range(24))
    full = replace(base.conversation, turns=turns)
    current = m.OriginView(full)
    for count in range(1, len(turns) + 1):
        for title in ('Original 😀 "\\', 'Later title'):
            prefix = replace(full, turns=turns[:count], title=title,
                created='capture-created', updated=f'capture-{count}')
            ref = m.turn_span(m.OriginView(prefix), count - 1, 0, len(turns[count - 1].text))
            # Conversation.revision is the independent, unchanged History oracle.
            assert ref.snapshot.revision == prefix.revision
            assert m.resolve(ref, current) == turns[count - 1].text
            for forged in (replace(ref.snapshot, revision='0' * 64),
                    replace(ref.snapshot, updated='different-header')):
                with pytest.raises(m.MemoryError, match='origin_changed'):
                    m.resolve(replace(ref, snapshot=forged), current)
    ref = m.turn_span(m.OriginView(replace(full, turns=turns[:8])), 6, 0, 12)
    altered = replace(full, turns=(replace(turns[0], context_locators=('changed',)), *turns[1:]))
    with pytest.raises(m.MemoryError, match='origin_changed'):
        m.resolve(ref, m.OriginView(altered))


def test_r1_active_incremental_proofs_reuse_exact_work_without_prefix_reconstruction(monkeypatch):
    session, base = fixture()
    turns = tuple(HistoryTurn(f't-{i}', f'r-{i//2}', 'user' if i % 2 == 0 else 'assistant',
        f'A_c [mg], time h, K[dest, origin]; {i}', 'completed') for i in range(40))
    full = replace(base.conversation, turns=turns)
    for i in range(0, len(turns), 2):
        prefix = m.OriginView(replace(full, turns=turns[:i + 2], updated=str(i)))
        session = approved(session, prefix, key=f'm-{i}', ordinal=i)
    current = m.OriginView(full)
    original_plain = m._plain
    encoded_turns = []
    def counted(value):
        if type(value) is HistoryTurn:
            encoded_turns.append(value.turn_id)
        return original_plain(value)
    original_revision = Conversation.revision.fget
    def forbid_reconstructed_prefix(record):
        assert record is full, 'Reconstructed and rehashed a historical Conversation prefix'
        return original_revision(record)
    monkeypatch.setattr(m, '_plain', counted)
    monkeypatch.setattr(Conversation, 'revision', property(forbid_reconstructed_prefix))
    for required in ((), ('m-0',)):
        request = m.MemoryRequest(session, current, required=required)
        for _ in range(3):
            mandatory, optional, omissions = request.eligible()
            assert len(mandatory) == len(required)
            assert len(mandatory) + len(optional) == 20 and not omissions
    assert encoded_turns == [turn.turn_id for turn in turns]


def test_r1_exclusion_skips_origins_but_required_dependencies_still_validate(monkeypatch):
    session, view = fixture()
    session = approved(session, view, key='parent')
    draft = m.propose_capture(session, view, m.turn_span(view, 0, 0, 12), record_id='child', kind='hypothesis')
    draft = replace(draft, content=replace(draft.content, relations=(
        m.Relation('depends_on', 'parent', session.head('parent').revision_hash),)))
    session = m.publish_review(session, view, draft, action_id='review-child', explicit_action=True)
    with monkeypatch.context() as patch:
        def denied(*args, **kwargs):
            raise AssertionError('Policy-excluded origins were validated')
        patch.setattr(m, 'reasons', denied)
        for request in (m.MemoryRequest(session, view, include_optional=False),
                m.MemoryRequest(session, view, excluded=('parent', 'child'))):
            required, optional, omissions = request.eligible()
            assert not required and not optional and len(omissions) == 2
            assert all('memory_excluded_for_request' in item for item in omissions)
    session = m.withdraw(session, 'parent', expected_revision=session.revision, action_id='withdraw-parent')
    with pytest.raises(m.MemoryError, match='required_memory_invalid:memory_stale_dependency'):
        m.MemoryRequest(session, view, required=('child',), excluded=('parent',)).eligible()
