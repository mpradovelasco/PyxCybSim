"""Independent exhaustive oracle for maximal recent dialogue; no provider I/O."""
import json
import random
from dataclasses import replace

import pytest

from core.llm import assistance, context
from core.llm import contracts as c
from core.llm.context import (
    BudgetError,
    ConversationInput,
    ConversationSelection,
    bound_conversation,
)
from core.llm.prompts import ContextBudget, PromptError, SuppliedContext
from core.llm.rag import EvidenceError
from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection, LlmQuestionInput
from tests.gui.test_workbench_llm_execution import rag_inputs, setup
from tests.test_llm_conversation import conversation, execute, policy

pytestmark = pytest.mark.sandbox


def memory_case(tmp_path, count=3, *, size=1500, persistent=False):
    from core.llm import scientific_memory as m
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ScientificMemoryOwner
    adapter, calls = setup(tmp_path,persistent=persistent)
    record = conversation(adapter, count, size=size)
    view = m.OriginView(record)
    session = m.MemorySession('memory-owner',record.conversation_id,record.project)
    ref = m.turn_span(view,0,0,len(record.turns[0].text))
    draft = m.propose_capture(session,view,ref,record_id='convention',kind='convention')
    session = m.publish_review(session,view,draft,action_id='review',explicit_action=True)
    owner = ScientificMemoryOwner(session,view)
    adapter.memory_owner = owner
    return adapter,calls,record,session,view,owner


def memory_reference_selector(record, mandatory, budget, evaluate, **unused):
    """Independent full-body every-suffix oracle, including an infeasible empty suffix."""
    if record is None:
        return evaluate(mandatory,None,(),()),None
    results,failures={},{}
    positions={p.handle:p for p in record.positions}
    for n in range(len(record.pairs)+1 if record.enabled else 1):
        dialogue=tuple(item for pair in record.pairs[len(record.pairs)-n:] for item in pair)
        entries=[*mandatory,*dialogue]
        ordered=[item for item in entries if item.handle not in positions]
        ordered+=sorted((item for item in entries if item.handle in positions),
            key=lambda x:(positions[x.handle].ordinal,positions[x.handle].start,positions[x.handle].end))
        facts=ConversationSelection(record.conversation_id,record.enabled,tuple(x.handle for x in dialogue),
            len(record.pairs),len(record.pairs)-n,record.ineligible_turns,record.explicit_pairs,
            positions=tuple(positions[x.handle] for x in ordered if x.handle in positions),
            legacy_positions=record.legacy_positions)
        try:
            result=evaluate(mandatory,facts.metadata(),dialogue,tuple(x.handle for x in ordered))
        except (PromptError,BudgetError,EvidenceError) as exc:
            if getattr(exc,'code',str(exc)) not in ADMISSION_FAILURES:
                raise
            failures[n]=exc
        else:
            results[n]=(result,facts)
    if not results:
        raise failures[0]
    winner=max(results)
    result,facts=results[winner]
    reason=('excluded_for_request' if not record.enabled else
        getattr(failures.get(winner+1),'code',str(failures.get(winner+1,''))))
    return result,replace(facts,binding_constraint=reason)


def test_b1_f1_coverage_suppression_admits_larger_suffix_full_oracle(tmp_path,monkeypatch):
    from core.llm import scientific_memory as m
    adapter,calls,record,session,view,_=memory_case(tmp_path,size=6000)
    memory=m.MemoryRequest(session,view,required=('convention',))
    inputs=LlmQuestionInput('Continue',conversation=record,memory=memory)
    unconstrained=adapter.prepare(inputs)
    p=unconstrained.preview
    cap=p.effective_capabilities[0]
    declaration=c.CapacityDeclaration(c.contract_hash(p.routes[0]),cap.endpoint,cap.api_flavor,
        p.budget_assessment.routes[0].estimated_input_units+p.budget_assessment.effective_output_tokens)
    inputs=replace(inputs,budget_policy=replace(inputs.budget_policy,declarations=(declaration,)))
    exact=adapter.prepare(inputs)
    assert exact.shared.conversation_selection.omitted_pairs==0
    component=next(x for x in exact.shared.composition.entries if x.role=='scientific_working_memory')
    content=json.loads(component.text)
    assert 'statement' not in content['content'] and content['coverage']=='covered_exact_origin'
    original=context.MemoryComponents.components
    with monkeypatch.context() as patch:
        # Independently compute full-turn coverage from retained original IDs/text,
        # without using the production coverage predicate or numeric cost index.
        def independently_covered(self,rows,dialogue):
            from core.llm.prompts import memory_component
            return tuple(memory_component(row,covered=all(
                any(item.handle==f'conversation:{ref.snapshot.conversation_id}:{ref.turn_id}'
                    and m.text_hash(item.text)==ref.content_hash for item in dialogue)
                for ref in row.content.origins)) for row in rows)
        patch.setattr(context.MemoryComponents,'components',independently_covered)
        patch.setattr(assistance,'bound_conversation',memory_reference_selector)
        expected=adapter.service.prepare(exact.preview.request,context=exact.shared.supplied_context,
            conversation=exact.shared.conversation,memory=exact.shared.memory)
    assert exact.shared==expected
    with monkeypatch.context() as patch:
        def conservative(self,rows,dialogue):
            return tuple(self.variants[row.content.record_id,False] for row in rows)
        patch.setattr(context.MemoryComponents,'components',conservative)
        patch.setattr(context.MemoryComponents,'suffix_components',lambda self,rows,count: conservative(self,rows,()))
        try:
            smaller=adapter.prepare(inputs)
        except assistance.AssistanceError:
            smaller=None
    assert smaller is None or smaller.shared.conversation_selection.omitted_pairs>0
    assert original is context.MemoryComponents.components and not calls


@pytest.mark.parametrize('required',[False,True])
@pytest.mark.parametrize('mode',['manual','auto'])
def test_b1_memory_all_route_numeric_full_selector_and_slot_independence(tmp_path,monkeypatch,required,mode):
    from core.llm import scientific_memory as m
    adapter,_,record,session,view,_=memory_case(tmp_path,count=12,size=700)
    memory=m.MemoryRequest(session,view,required=('convention',) if required else ())
    inputs=LlmQuestionInput('Question',conversation=record,memory=memory,
        budget_policy=c.BudgetPolicy(output_mode=mode,allow_unverified_capacity=True))
    actual=adapter.prepare(inputs)
    with monkeypatch.context() as patch:
        patch.setattr(assistance,'bound_conversation',memory_reference_selector)
        expected=adapter.service.prepare(actual.preview.request,context=actual.shared.supplied_context,
            conversation=actual.shared.conversation,memory=actual.shared.memory)
    assert actual.shared==expected
    assert actual.preview.budget_assessment.selected_count==0
    assert actual.preview.budget_assessment.dialogue_count==24
    assert len(actual.preview.message_projections)==1


def test_b1_optional_memory_never_reduces_suffix_or_output(tmp_path):
    from core.llm import scientific_memory as m
    adapter,_,record,session,view,_=memory_case(tmp_path,count=50,size=1400)
    base=adapter.prepare(LlmQuestionInput('Question',conversation=record))
    with_memory=adapter.prepare(LlmQuestionInput('Question',conversation=record,memory=m.MemoryRequest(session,view)))
    excluded=adapter.prepare(LlmQuestionInput('Question',conversation=record,
        memory=m.MemoryRequest(session,view,excluded=('convention',))))
    assert with_memory.shared.conversation_selection.included_turns==base.shared.conversation_selection.included_turns==excluded.shared.conversation_selection.included_turns
    assert with_memory.preview.budget_assessment.effective_output_tokens==excluded.preview.budget_assessment.effective_output_tokens
    assert base.preview.budget_assessment.selected_count==with_memory.preview.budget_assessment.selected_count==0


@pytest.mark.parametrize('mutation',['withdraw','supersede','conflict','delete'])
def test_b1_f2_memory_only_live_change_rejects_before_provider(tmp_path,monkeypatch,mutation):
    from core.llm import scientific_memory as m
    from core.llm.client import CancellationToken
    adapter,calls,record,session,view,owner=memory_case(tmp_path,persistent=True)
    from core.llm.cache import DiskCache
    lookups=[]
    def no_lookup(*args,**kwargs):
        lookups.append(True)
        raise AssertionError('Stale memory reached protected cache')
    monkeypatch.setattr(DiskCache,'get',no_lookup)
    inputs=LlmQuestionInput('Question',conversation=record,include_previous=False,
        memory=m.MemoryRequest(session,view,required=('convention',)))
    prepared=adapter.prepare(inputs)
    auth=adapter.service.authorize(prepared.shared,explicit_action=True)
    if mutation=='withdraw':
        changed=m.withdraw(session,'convention',expected_revision=session.revision,action_id='withdraw')
    elif mutation=='delete':
        changed=m.delete_payloads(session,('convention',))
    else:
        draft=m.propose_capture(session,view,m.turn_span(view,2,0,20),record_id='new',kind='convention')
        draft=replace(draft,content=replace(draft.content,relations=(m.Relation(
            'supersedes' if mutation=='supersede' else 'contradicts','convention',session.head('convention').revision_hash),)))
        changed=m.publish_review(session,view,draft,action_id=mutation,explicit_action=True)
    owner.publish(changed,expected_revision=session.revision,expected_origins=view.revision)
    with pytest.raises(assistance.AssistanceError,match='memory_live'):
        adapter.execute(prepared,auth,cancellation=CancellationToken())
    assert not calls and not lookups


def test_b1_f2_live_withdrawal_at_provider_result_prevents_cache_publication(tmp_path,monkeypatch):
    from core.llm import scientific_memory as m
    from core.llm.cache import DiskCache
    from core.llm.client import CancellationToken
    from tests.gui.test_workbench_llm_execution import FakeProvider
    adapter,_,record,session,view,owner=memory_case(tmp_path,persistent=True)
    inputs=LlmQuestionInput('Question',conversation=record,include_previous=False,
        memory=m.MemoryRequest(session,view,required=('convention',)))
    prepared=adapter.prepare(inputs)
    auth=adapter.service.authorize(prepared.shared,explicit_action=True)
    changed=m.withdraw(session,'convention',expected_revision=session.revision,action_id='late-withdraw')
    class WithdrawOnAnswer(FakeProvider):
        def generate(self,**kwargs):
            result=super().generate(**kwargs)
            owner.publish(changed,expected_revision=session.revision,expected_origins=view.revision)
            return result
    adapter.service._route_factory=lambda route:WithdrawOnAnswer(route,[])
    publications=[]
    monkeypatch.setattr(DiskCache,'set',lambda *a,**k:publications.append(True))
    outcome=adapter.execute(prepared,auth,cancellation=CancellationToken())
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert not publications


def test_b1_all_sixteen_scientific_slots_remain_protected_with_required_memory(tmp_path):
    from core.llm import scientific_memory as m
    adapter,_,record,session,view,_=memory_case(tmp_path)
    sources=tuple(SuppliedContext(f'exact-source-{i}',f'Exact scientific source {i}.') for i in range(16))
    request=adapter.service.request('Question',request_id='slots',context_handles=tuple(s.handle for s in sources))
    result=adapter.service.prepare(request,context=sources,
        conversation=adapter.conversation_input(LlmQuestionInput('Question',conversation=record)),
        memory=m.MemoryRequest(session,view,required=('convention',)))
    assert result.preview.budget_assessment.selected_count==16
    assert all(s in result.composition.entries for s in sources)
    assert any(s.role=='scientific_working_memory' for s in result.composition.entries)
    with pytest.raises(assistance.AssistanceError):
        adapter.service.prepare(replace(request,context_handles=tuple(s.handle for s in (*sources,SuppliedContext('excess','17')))),
            context=(*sources,SuppliedContext('excess','17')),memory=m.MemoryRequest(session,view))


@pytest.mark.parametrize('required',[False,True])
def test_b1_memory_rag_keeps_evidence_and_exhaustive_dialogue(tmp_path,monkeypatch,required):
    from core.llm import scientific_memory as m
    adapter,calls,record,session,view,_=memory_case(tmp_path,count=25,size=250)
    source=adapter.project/'rag.md'
    source.write_text('# units\n'+'Dose in mg/kg. '*130,encoding='utf-8')
    inputs=replace(rag_inputs(adapter,source),conversation=record,
        memory=m.MemoryRequest(session,view,required=('convention',) if required else ()))
    documents=adapter.prepare(inputs)
    built=execute(adapter,documents)
    query=adapter.prepare(inputs,previous=documents,outcome=built)
    queried=execute(adapter,query)
    actual=adapter.prepare(inputs,previous=query,outcome=queried).shared
    assert actual.bounded_evidence.groups
    with monkeypatch.context() as patch:
        patch.setattr(assistance,'bound_conversation',memory_reference_selector)
        expected=adapter.service.prepare(actual.preview.request,context=actual.supplied_context,
            evidence=actual.evidence,model_budget=actual.model_budget,conversation=actual.conversation,memory=actual.memory)
    assert actual==expected
    assert all(operation=='embedding' for operation,_ in calls)


def test_b1_existing_explain_workflow_forwards_memory_and_protects_source(tmp_path,monkeypatch):
    from core.llm import scientific_memory as m
    adapter,calls,record,session,view,_=memory_case(tmp_path)
    source=adapter.project/'unchanged.modelspec'
    raw=b'# Exact selected model convention; amount mg; time h.\r\n'
    source.write_bytes(raw)
    prepared=adapter.prepare(LlmQuestionInput('Explain only',intent=c.Intent.EXPLAIN,target_path=source,
        family='modelspec_linear',conversation=record,memory=m.MemoryRequest(session,view,required=('convention',)),
        output_mode=c.OutputMode.PROMPT_ONLY_JSON))
    actual=prepared.shared
    assert actual.memory.required==('convention',)
    assert any(x.role=='scientific_working_memory' for x in actual.composition.entries)
    with monkeypatch.context() as patch:
        patch.setattr(assistance,'bound_conversation',memory_reference_selector)
        expected=adapter.service.prepare(actual.preview.request,family=actual.family,
            context=actual.supplied_context,response_contract=actual.response_contract,
            conversation=actual.conversation,memory=actual.memory,output_format=actual.preview.output_format)
    assert actual==expected and source.read_bytes()==raw and not calls


@pytest.mark.parametrize('mutation',['replacement','deletion','deselection'])
def test_b1_source_memory_currentness_after_preparation(tmp_path,mutation):
    from core.llm import scientific_memory as m
    from core.llm.client import CancellationToken
    adapter,calls,record,session,view,owner=memory_case(tmp_path)
    source=adapter.project/'original.modelspec'
    source.write_bytes(b'Amount mg; time h.\r\n')
    attachment=adapter.attachment(source)
    view=replace(view,sources=adapter.memory_sources((attachment,)))
    owner.update_origins(view)
    draft=m.propose_capture(session,view,m.source_span(view.sources[0],0,len(attachment.text)),record_id='source',kind='definition')
    updated=m.publish_review(session,view,draft,action_id='source-review',explicit_action=True)
    owner.publish(updated,expected_revision=session.revision,expected_origins=view.revision)
    prepared=adapter.prepare(LlmQuestionInput('Use source convention',conversation=record,attachments=(attachment,),
        include_previous=False,memory=m.MemoryRequest(updated,view,required=('source',))))
    auth=adapter.service.authorize(prepared.shared,explicit_action=True)
    if mutation=='replacement':
        source.write_bytes(b'Concentration ug/L; time s.\r\n')
    elif mutation=='deletion':
        source.unlink()
    else:
        owner.update_origins(replace(view,sources=()))
    with pytest.raises(assistance.AssistanceError):
        adapter.execute(prepared,auth,cancellation=CancellationToken())
    assert not calls


def test_b1_residual_refusal_matches_every_full_optional_body_at_500_records(tmp_path):
    from core.llm import scientific_memory as m
    from core.llm.prompts import memory_component, with_memory
    adapter,_,record,session,view,owner=memory_case(tmp_path,count=500,size=100)
    for i in range(1,500):
        draft=m.propose_capture(session,view,m.turn_span(view,2*i,0,len(record.turns[2*i].text)),record_id=f'row{i}',kind='convention')
        session=m.publish_review(session,view,draft,action_id=str(i),explicit_action=True)
    owner.publish(session,expected_revision=owner.snapshot()[0].revision,expected_origins=view.revision)
    base=adapter.prepare(LlmQuestionInput('Question',conversation=record)).shared
    actual=adapter.prepare(LlmQuestionInput('Question',conversation=record,memory=m.MemoryRequest(session,view))).shared
    assert actual.conversation_selection==base.conversation_selection
    assert not any(x.role=='scientific_working_memory' for x in actual.composition.entries)
    assert len([x for x in actual.preview.context.omissions if 'memory_does_not_fit_residual' in x])==500
    assert all('memory::' not in x.handle for x in actual.preview.context.items)
    # Independent full materialization of BOTH encodings for EVERY optional
    # record, without calling the production lower-bound/coverage predicates.
    for key,_ in session.heads:
        for covered in (False,True):
            with pytest.raises(PromptError,match='complete_prompt_exceeds_input_budget'):
                with_memory(base.composition,(memory_component(session.head(key),covered=covered),),ContextBudget())

ADMISSION_FAILURES = {
    "complete_prompt_exceeds_input_budget", "canonical_serialized_request_limit",
    "mandatory_prompt_and_output_exceed_model_budget", "auto_output_below_floor",
    "no_retrieved_evidence_fits_model_budget",
}


def reference_selector(record, mandatory, budget, evaluate, **unused):
    """Materialize EVERY suffix; no production index or search implementation."""
    if record is None:
        return evaluate(mandatory, None, (), ()), None
    failures, accepted = {}, {}
    positions = {p.handle: p for p in record.positions}
    for count in range(len(record.pairs) + 1 if record.enabled else 1):
        dialogue = tuple(item for pair in record.pairs[len(record.pairs) - count:] for item in pair)
        entries = [*mandatory, *dialogue]
        if positions:
            plain = [item for item in entries if item.handle not in positions]
            chronological = sorted((item for item in entries if item.handle in positions),
                key=lambda item: (positions[item.handle].ordinal,
                                  positions[item.handle].start, positions[item.handle].end))
            entries = plain + chronological
        facts = ConversationSelection(record.conversation_id, record.enabled,
            tuple(item.handle for item in dialogue), len(record.pairs), len(record.pairs) - count,
            record.ineligible_turns, record.explicit_pairs,
            positions=tuple(positions[item.handle] for item in entries if item.handle in positions),
            legacy_positions=record.legacy_positions)
        try:
            result = evaluate(mandatory, facts.metadata(), dialogue, tuple(item.handle for item in entries))
        except (PromptError, BudgetError, EvidenceError) as exc:
            code = getattr(exc, "code", str(exc))
            if count == 0 or code not in ADMISSION_FAILURES:
                raise
            failures[count] = code
        else:
            accepted[count] = (result, facts)
    winner = max(accepted)
    result, facts = accepted[winner]
    reason = failures.get(winner + 1, "") if record.enabled else "excluded_for_request"
    return result, replace(facts, binding_constraint=reason)


def assert_reference(service, prepared, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(assistance, "bound_conversation", reference_selector)
        expected = service.prepare(prepared.preview.request, family=prepared.family,
            context=prepared.supplied_context, evidence=prepared.evidence,
            model_budget=prepared.model_budget, response_contract=prepared.response_contract,
            conversation=prepared.conversation, output_format=prepared.preview.output_format)
    assert prepared == expected
    assert prepared.preview.serialized_messages == expected.preview.serialized_messages
    assert prepared.preview.preview_hash == expected.preview.preview_hash
    return expected


def test_nonmonotone_admission_chooses_global_maximum():
    pairs = tuple((SuppliedContext(f"u{i}", "q", role="user"),
                   SuppliedContext(f"a{i}", "a", role="assistant")) for i in range(5))
    record = ConversationInput("test", pairs)
    visited = []
    def evaluate(context, metadata, dialogue, order):
        count = len(dialogue) // 2
        visited.append(count)
        if count in {1, 2, 5}:
            raise BudgetError("auto_output_below_floor")
        return count
    result, facts = bound_conversation(record, (), ContextBudget(), evaluate)
    assert result == 4 and len(facts.included_turns) == 8
    assert visited == [0, 5, 4]  # Never stop at the nonfitting largest suffix.
    assert reference_selector(record, (), ContextBudget(), evaluate) == (result, facts)


@pytest.mark.parametrize("count", [10, 50, 100, 500])
def test_maximum_suffix_and_sixteen_source_slots_are_independent(tmp_path, monkeypatch, count):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, count, size=70)
    mandatory = tuple(SuppliedContext(f"source-{i}", f"exact scientific source {i}") for i in range(16))
    request = adapter.service.request("Follow up", request_id="fixed",
        context_handles=tuple(item.handle for item in mandatory))
    prepared = adapter.service.prepare(request, context=mandatory,
        conversation=adapter.conversation_input(LlmQuestionInput("Follow up", conversation=record)))
    expected = assert_reference(adapter.service, prepared, monkeypatch)
    facts = expected.conversation_selection
    assert len(facts.included_turns) > 16
    assert prepared.preview.budget_assessment.selected_count == 16
    assert prepared.preview.budget_assessment.dialogue_count == len(facts.included_turns)
    assert len(record.turns) == 2 * count
    payload = json.loads(json.loads(prepared.preview.serialized_messages)["user"])
    assert [item["text"] for item in payload["context"][:16]] == [item.text for item in mandatory]
    assert prepared.preview.budget_assessment.input_characters <= 160000
    assert len(prepared.preview.serialized_messages.encode("utf-8")) <= 1048576
    assert not calls


@pytest.mark.parametrize("seed", range(24))
def test_randomized_unicode_manual_auto_and_excerpts_match_exhaustive_oracle(tmp_path, monkeypatch, seed):
    rng = random.Random(seed)
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, rng.randint(9, 24))
    alphabet = 'abcα😀"\\\n\r\t'
    record = replace(record, turns=tuple(replace(turn,
        text="".join(rng.choice(alphabet) for _ in range(rng.randint(8, 900))))
        for turn in record.turns))
    selected = ()
    if seed % 3 == 0:
        turn = record.turns[rng.randrange(1, len(record.turns), 2)]
        selected = (HistorySelection(record, turn.turn_id, 1, len(turn.text) - 1),)
    inputs = LlmQuestionInput("Follow-up with exact ranges", conversation=record,
        history=selected, context_text="model units remain authoritative",
        budget_policy=c.BudgetPolicy(output_mode="auto" if seed % 2 else "manual",
                                     allow_unverified_capacity=True))
    unconstrained = adapter.prepare(inputs).shared
    if seed % 4:
        base = adapter.prepare(replace(inputs, include_previous=False)).preview.budget_assessment
        window = base.routes[0].estimated_input_units + 800 + rng.randint(0, 12000)
        inputs = replace(inputs, budget_policy=policy(adapter, window,
            output_mode=inputs.budget_policy.output_mode))
    prepared = adapter.prepare(inputs).shared
    assert_reference(adapter.service, prepared, monkeypatch)
    assert prepared.preview.budget_assessment.effective_output_tokens <= 800
    assert unconstrained.conversation_selection.explicit_pairs == bool(selected)
    assert not calls


def test_inconsistent_measured_candidate_fails_closed(tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    from core.llm.context import ConversationCostIndex
    original = ConversationCostIndex.cost
    def wrong(self, count):
        return replace(original(self, count), input_utf8_bytes=1)
    monkeypatch.setattr(ConversationCostIndex, "cost", wrong)
    with pytest.raises(assistance.AssistanceError, match="conversation_accounting_mismatch"):
        adapter.prepare(LlmQuestionInput("Follow up", conversation=conversation(adapter, 10)))
    assert not calls


@pytest.mark.parametrize("mode", ["manual", "auto"])
@pytest.mark.parametrize("ceiling", [800, 2048, 8192])
def test_canonical_allocation_fallback_and_output_boundaries(tmp_path, monkeypatch, mode, ceiling):
    adapter, calls = setup(tmp_path)
    profile, _ = adapter.service.state.selected_profile()
    fallback = replace(profile.generation,
        runtime=replace(profile.generation.runtime, endpoint="http://127.0.0.1:9099"))
    adapter.service.state.put(replace(profile, fallback_routes=(fallback,)))
    record = conversation(adapter, 12, size=150)
    record = replace(record, turns=tuple(replace(t, text=t.text + '\x01"\\😀' * 30) for t in record.turns))
    inputs = LlmQuestionInput("Boundary", conversation=record, max_output_tokens=ceiling)
    full = adapter.prepare(inputs)
    boundary = full.preview.budget_assessment.routes[0].estimated_input_units + ceiling
    inputs = replace(inputs, budget_policy=policy(adapter, 100000, output_mode=mode,
                                                   fallback_window=boundary - 1))
    limited = adapter.prepare(inputs).shared
    assert_reference(adapter.service, limited, monkeypatch)
    serialized = limited.preview.budget_assessment.serialized_request_bytes
    monkeypatch.setattr(context, "SERIALIZED_REQUEST_LIMIT", serialized - 1)
    capped = adapter.prepare(inputs).shared
    assert_reference(adapter.service, capped, monkeypatch)
    assert capped.preview.budget_assessment.serialized_request_bytes < serialized
    assert capped.conversation_selection.binding_constraint == "canonical_serialized_request_limit"
    assert len(capped.preview.routes) == 2 and not calls


@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_rag_uses_the_same_exhaustive_policy_and_keeps_stage_permissions(tmp_path, monkeypatch, mode):
    adapter, calls = setup(tmp_path)
    evidence = adapter.project / "synthetic.md"
    evidence.write_bytes(("# units\n" + "Dose units mg/kg. " * 130
        + "\n\n# measurements\n" + "Time in hours. " * 120).encode())
    inputs = replace(rag_inputs(adapter, evidence), conversation=conversation(adapter, 40, size=250),
        budget_policy=c.BudgetPolicy(output_mode=mode))
    inputs = replace(inputs, model_budget=replace(inputs.model_budget, context_window=24000))
    documents = adapter.prepare(inputs)
    assert not calls
    built = execute(adapter, documents)
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    queried = execute(adapter, query)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert_reference(adapter.service, generation.shared, monkeypatch)
    assert generation.shared.bounded_evidence.groups
    assert generation.shared.conversation_selection.omitted_pairs > 0
    assert all(call[0] == "embedding" for call in calls)
    outcome = execute(adapter, generation)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert calls[-1][0] == "generation"
    assert generation.shared.bounded_evidence.selection.mandatory_count == 0


def test_source_envelopes_and_workflow_authority_are_unchanged(tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    source = adapter.project / "model.modelspec"
    source.write_bytes(b"# Exact declarative authority\r\n")
    prepared = adapter.prepare(LlmQuestionInput("Explain", intent=c.Intent.EXPLAIN,
        target_path=source, family="modelspec_linear", conversation=conversation(adapter, 15),
        output_mode=c.OutputMode.PROMPT_ONLY_JSON))
    assert_reference(adapter.service, prepared.shared, monkeypatch)
    assert len(prepared.shared.conversation_selection.included_turns) == 30
    mandatory = tuple(SuppliedContext(str(i), str(i)) for i in range(17))
    request = adapter.service.request("Too many sources", request_id="source-limit",
                                     context_handles=tuple(x.handle for x in mandatory))
    with pytest.raises(assistance.AssistanceError, match="supplied_context_budget_or_identity"):
        adapter.service.prepare(request, context=mandatory, conversation=prepared.shared.conversation)
    assert not calls and source.read_bytes() == b"# Exact declarative authority\r\n"


@pytest.mark.parametrize("count", [100, 500])
@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_long_known_capacity_suffix_matches_oracle(tmp_path, monkeypatch, count, mode):
    adapter, calls = setup(tmp_path)
    inputs = LlmQuestionInput("Recent scientific discussion", conversation=conversation(adapter, count, size=512),
        context_text="Pinned exact scientific evidence", budget_policy=policy(adapter, 24000, output_mode=mode))
    prepared = adapter.prepare(inputs).shared
    assert_reference(adapter.service, prepared, monkeypatch)
    assert prepared.conversation_selection.omitted_pairs > 0
    assert prepared.supplied_context[0].text == inputs.context_text
    assert prepared.preview.budget_assessment.capacity_complete
    assert prepared.preview.budget_assessment.routes[0].capacity_provenance == "DECLARED"
    assert not calls


def test_losing_candidates_do_not_rehash_unchanged_route_evidence(tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    inputs = LlmQuestionInput("Bounded recent dialogue", conversation=conversation(adapter, 500),
        budget_policy=policy(adapter, 24000))
    resolutions = []
    resolve = context.route_windows
    with monkeypatch.context() as patch:
        def observed(*args):
            resolutions.append(args)
            return resolve(*args)
        patch.setattr(context, "route_windows", observed)
        prepared = adapter.prepare(inputs).shared
    # Mandatory materialization, frozen numeric facts and winning materialization.
    assert len(resolutions) == 3
    assert prepared.conversation_selection.omitted_pairs > 400
    assert_reference(adapter.service, prepared, monkeypatch)
    assert not calls


@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_maximum_sources_remain_exact_with_five_hundred_original_exchanges(tmp_path, monkeypatch, mode):
    adapter, calls = setup(tmp_path)
    raw = ("#" + "😀" * 95999).encode("utf-8")
    path = adapter.project / "exact.modelspec"
    path.write_bytes(raw)
    budget = replace(policy(adapter, 1000000, output_mode=mode), expanded_selection=True)
    source = adapter.attachment(path, budget_policy=budget)
    record = conversation(adapter, 500)
    inputs = LlmQuestionInput("Use the complete selected scientific sources", conversation=record,
        attachments=(source,), context_text="μ" * 32000, budget_policy=budget, max_output_tokens=8192)
    prepared = adapter.prepare(inputs).shared
    assert_reference(adapter.service, prepared, monkeypatch)
    payload = json.loads(json.loads(prepared.preview.serialized_messages)["user"])
    assert [x["text"] for x in payload["context"] if x["role"] == "explicit_attachment"] == [raw.decode()]
    assert prepared.preview.budget_assessment.selected_characters == 128000
    assert len(record.turns) == 1000 and prepared.conversation_selection.omitted_pairs > 0
    assert path.read_bytes() == raw and not calls
