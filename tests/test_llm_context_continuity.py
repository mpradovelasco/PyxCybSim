"""Synthetic continuity evidence; no real-model semantic qualification."""
from dataclasses import replace

import pytest

from core.llm import continuity as m
from core.llm import contracts as c
from core.llm.client import CancellationToken
from core.llm.providers.base import LLMResponse
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import FakeProvider, setup
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def summary_text():
    bodies = (
        "Compare the user-reported synthetic experiments and retain the planned checks.",
        "The user reports a dose of 5 mg; this has not been independently verified.",
        "Keep the original units and perform no scientific execution.",
        "The explanation is a hypothesis, not an established result.",
        "User reports 5 mg. Assistant previously claimed 7 mg; neither value is verified.",
        "synthetic.modelspec was mentioned; no file was read.",
        "Assistant claims remain unverified; no runtime validation was supplied.",
        "Resolve the dose discrepancy and check assumptions with the author.",
        "Conflicting 5 mg and 7 mg reports remain unresolved and attributed.",
    )
    return "\n\n".join("## " + heading + "\n" + body for heading, body in zip(m.SECTIONS, bodies, strict=True))


def fixture(tmp_path, *, count=8, remote=False, persistent=False, project=True):
    adapter, calls = setup(tmp_path, remote=remote, persistent=persistent, project=project)
    from core.llm.state import Conversation
    conversation = Conversation.new(None if adapter.project is None else str(adapter.project))
    for _ in range(count):
        conversation = adaptive_exchange(conversation, include_dialogue=False)
    # Deliberately include both hypotheses/claims and exact scientific quantities.
    turns = list(conversation.turns)
    turns[0] = replace(turns[0], text="User reports 5 mg. synthetic.modelspec. " + "synthetic context " * 80)
    turns[1] = replace(turns[1], text="Unverified Assistant claim: 7 mg. " + "unverified detail " * 70)
    conversation = replace(conversation, turns=tuple(turns))
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    return adapter, calls, conversation


def generate(adapter, source, previous=None, **kwargs):
    plan = m.plan(source, previous, **kwargs)
    prepared = adapter.service.prepare_continuity(plan)
    auth = adapter.service.authorize(prepared, explicit_action=True,
        remote_egress_confirmed=any(r.runtime.locality is c.Locality.REMOTE for r in prepared.preview.routes))
    outcome = adapter.service.execute_continuity(prepared, auth, resolve=lambda _: source,
        cancellation=CancellationToken())
    return m.from_generated(prepared, outcome, source), prepared


def test_semantic_summary_automatic_context_and_no_duplicate_pairs(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    record, prepared = generate(adapter, source)
    assert len(calls) == 1
    assert prepared.generation.supplied_context[0].text.startswith("USER")
    inputs = LlmQuestionInput("Continue the pending question", conversation=source, continuity=record)
    value = adapter.prepare(inputs)
    texts = [item.text for item in value.shared.supplied_context]
    assert any(record.text in text for text in texts)
    serialized = value.preview.serialized_messages
    assert "turn_hash" not in serialized and "original_text" not in serialized and "lineage_root" not in serialized
    covered = {r.turn_id for r in record.coverage}
    selected = value.shared.conversation_selection
    assert all(p.turn_id not in covered for p in selected.positions)
    assert selected.eligible_pairs == 2 and selected.omitted_pairs == 0
    assert tuple(p.turn_id for p in selected.positions) == tuple(t.turn_id for t in source.turns[-4:])


def test_append_valid_edit_delete_invalid_and_uncovered_edit_valid(tmp_path):
    adapter, _, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    appended = adaptive_exchange(source)
    assert m.ensure_current(record, appended) == record
    turns = list(appended.turns)
    turns[-1] = replace(turns[-1], text="new unverified answer")
    m.ensure_current(record, replace(appended, turns=tuple(turns)))
    turns[0] = replace(turns[0], text="modified covered user fact")
    for invalid in (replace(appended, turns=tuple(turns)), replace(appended, turns=appended.turns[2:])):
        with pytest.raises(ValueError, match="covered_turn_changed"):
            m.ensure_current(record, invalid)


def test_successive_compactions_bound_lineage_and_keep_coverage(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    for _ in range(11):
        source = adaptive_exchange(source)
        record, prepared = generate(adapter, source, record)
        text = prepared.original.original_text
        assert text.count("PREVIOUS UNVERIFIED SUMMARY") == 1
        assert "lineage_root" not in text and "turn_hash" not in text
        assert len(record.lineage) <= m.MAX_LINEAGE
    assert len(calls) == 12 and record.generation == 12
    assert record.archived_generations == 3 and record.lineage_root
    assert len(record.coverage) == len(source.turns) - 4


@pytest.mark.parametrize("level", list(m.LEVELS))
def test_levels_explicit_targets_and_scientific_fidelity(tmp_path, level):
    adapter, _, source = fixture(tmp_path)
    record, prepared = generate(adapter, source, level=level)
    assert record.level == level
    assert prepared.original.target_characters <= m.LEVELS[level].target_characters
    assert m.LEVELS[level].retained_detail in prepared.preview.request.persona.system_text
    assert "5 mg" in record.text and "7 mg" in record.text and "unverified" in record.text
    assert not prepared.preview.request.rag_requested and not prepared.generation.memory
    assert not prepared.generation.sources
    assert '"cache":false' in prepared.preview.serialized_messages


def test_bad_incomplete_generic_and_missing_quantities_leave_previous_intact(tmp_path):
    adapter, _, source = fixture(tmp_path)
    record, prepared = generate(adapter, source)
    from core.llm.assistance import AssistanceOutcome
    for text in ("generic summary", summary_text().replace("## Goals", "Goals"), summary_text().replace("5 mg", "five milligrams")):
        result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
            c.CompletionStatus.COMPLETED, text)
        with pytest.raises(ValueError):
            m.from_generated(prepared, AssistanceOutcome(result), source)
    assert record.text == summary_text()


def test_summary_accepts_markdown_line_endings_and_quantity_spacing(tmp_path):
    from core.llm.assistance import AssistanceOutcome
    adapter, _, source = fixture(tmp_path)
    prepared = adapter.service.prepare_continuity(m.plan(source))
    text = summary_text().replace(" mg", "mg").replace("\n", "\r\n")
    text = text.replace("## Goals\r\n", "## Goals  \r\n")
    result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
        c.CompletionStatus.COMPLETED, text)
    assert m.from_generated(prepared, AssistanceOutcome(result), source).text == text


def test_quantity_substrings_do_not_establish_scientific_fidelity(tmp_path):
    from core.llm.assistance import AssistanceOutcome
    adapter, _, source = fixture(tmp_path)
    prepared = adapter.service.prepare_continuity(m.plan(source))
    result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
        c.CompletionStatus.COMPLETED, summary_text().replace("5 mg", "15 mg"))
    with pytest.raises(ValueError, match="continuity_parameter_or_unit_missing"):
        m.from_generated(prepared, AssistanceOutcome(result), source)


def test_scientific_quantity_floor_blocks_impossible_summary_before_dispatch(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    turns = list(source.turns)
    turns[0] = replace(turns[0], text="User-reported alternatives, all unverified: "
        + "; ".join(f"{number} mg" for number in range(1000, 2100)))
    source = replace(source, turns=tuple(turns))
    for level in m.LEVELS:
        with pytest.raises(ValueError, match="continuity_required_detail_exceeds_target"):
            m.prepare_fitting(adapter.service, source, level=level)
    assert not calls and source.turns[0] == turns[0]


def test_fidelity_admission_reduces_whole_old_pairs_without_claiming_lost_coverage(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    turns = list(source.turns)
    for ordinal in range(0, 12, 2):
        turns[ordinal] = replace(turns[ordinal], text="Unverified doses: " + "; ".join(
            f"{1000 + ordinal * 100 + index} mg" for index in range(200)))
    source = replace(source, turns=tuple(turns))
    prepared = m.prepare_fitting(adapter.service, source, level="Strong")
    assert 2 <= len(prepared.original.added) < 12
    assert prepared.original.added[0].ordinal == 0
    assert turns[0].text in prepared.original.original_text
    assert turns[prepared.original.added[-1].ordinal + 1].text not in prepared.original.original_text
    assert not calls and source.turns == tuple(turns)


def short_dialogue(source, *, framed_characters):
    """Three complete pairs with exactly one eligible older exchange."""
    user, answer = source.turns[:2]
    user = replace(user, text="User reports 5 mg, unverified.")
    answer = replace(answer, text="Assistant claims 7 mg, unverified.")
    remaining = framed_characters - len(m._exchange(user, answer))
    user = replace(user, text=user.text + (" Background discussion." * remaining)[:remaining])
    return replace(source, turns=(user, answer, *source.turns[2:6]))


def summary_1015():
    text = summary_text()
    return text + (" Additional rationale." * (1015 - len(text)))[:1015 - len(text)]


@pytest.mark.parametrize("level", tuple(m.LEVELS))
def test_tiny_history_proves_no_benefit_without_preparation(tmp_path, monkeypatch, level):
    adapter, calls, source = fixture(tmp_path, count=3)
    source = short_dialogue(source, framed_characters=170)
    monkeypatch.setattr(adapter.service, "prepare_continuity", lambda *args, **kw: pytest.fail("prepared a known no-op"))
    result = m.prepare_fitting(adapter.service, source, level=level)
    assert isinstance(result, m.Unchanged)
    assert result.diagnostic.startswith("continuity_history_too_small")
    assert not calls


@pytest.mark.parametrize("level", tuple(m.LEVELS))
@pytest.mark.parametrize("framed_characters,accepted", [(1006, False), (1230, True)])
def test_completed_1015_character_summary_exceeds_soft_goal(tmp_path, level, framed_characters, accepted):
    from core.llm.assistance import AssistanceOutcome

    adapter, _, source = fixture(tmp_path, count=3)
    source = short_dialogue(source, framed_characters=framed_characters)
    prepared = m.prepare_fitting(adapter.service, source, level=level)
    assert prepared.original.target_characters < 1015
    if level == "Light" and not accepted:
        assert prepared.original.target_characters == 754
    text = summary_1015()
    assert len(text) == 1015
    result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
        c.CompletionStatus.COMPLETED, text)
    decision = m.from_generated(prepared, AssistanceOutcome(result), source)
    if accepted:
        assert decision.text == text
        before = adapter.prepare(LlmQuestionInput("Continue", conversation=source))
        after = adapter.prepare(LlmQuestionInput("Continue", conversation=source, continuity=decision))
        assert after.preview.budget_assessment.input_characters < before.preview.budget_assessment.input_characters
        assert after.preview.budget_assessment.serialized_request_bytes < before.preview.budget_assessment.serialized_request_bytes
        assert all(new.estimated_input_units < old.estimated_input_units
                   for old, new in zip(before.preview.budget_assessment.routes, after.preview.budget_assessment.routes, strict=True))
    else:
        assert isinstance(decision, m.Unchanged)
        assert decision.diagnostic.startswith("continuity_summary_not_beneficial")


def test_hard_size_and_fidelity_fail_before_benefit_classification(tmp_path):
    from core.llm.assistance import AssistanceOutcome

    adapter, _, source = fixture(tmp_path, count=3)
    source = short_dialogue(source, framed_characters=1006)
    prepared = m.prepare_fitting(adapter.service, source, level="Light")
    for text, code in ((summary_1015().replace("5 mg", "15 mg"), "parameter_or_unit_missing"),
                       (summary_1015() + "x" * m.MAX_SUMMARY_CHARACTERS, "summary_exceeds_limit")):
        result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
            c.CompletionStatus.COMPLETED, text)
        with pytest.raises(ValueError, match=code):
            m.from_generated(prepared, AssistanceOutcome(result), source)


def test_smaller_body_that_expands_serialized_context_preserves_previous_summary(tmp_path):
    from core.llm.assistance import AssistanceOutcome

    adapter, _, source = fixture(tmp_path, count=3)
    previous, _ = generate(adapter, source)
    prepared = m.prepare_fitting(adapter.service, source, previous, target=600)
    # Rewriting an equal-sized section with JSON-escaped backslashes reduces
    # text bytes by one but expands both serialized request representations.
    old_body = previous.text.split("\n\n", 1)[0]
    body = "## Goals\n" + "Path " + "\\" * (len(old_body) - len("## Goals\nPath ") - 1)
    text = previous.text.replace(old_body, body, 1)
    assert len(text.encode("utf-8")) + 1 == len(previous.text.encode("utf-8"))
    result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
        c.CompletionStatus.COMPLETED, text)
    decision = m.from_generated(prepared, AssistanceOutcome(result), source)
    assert isinstance(decision, m.Unchanged)
    assert m.ensure_current(previous, source).text == summary_text()


def test_summary_budget_probe_preserves_required_memory_originals(tmp_path, monkeypatch):
    from core.llm import scientific_memory as memory
    from core.llm.assistance import AssistanceError
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ScientificMemoryOwner
    adapter, calls, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    view = memory.OriginView(source)
    session = memory.MemorySession("owner", source.conversation_id, source.project)
    ref = memory.turn_span(view, 12, 0, len(source.turns[12].text))
    draft = memory.propose_capture(session, view, ref, record_id="decision", kind="convention")
    session = memory.publish_review(session, view, draft, action_id="review", explicit_action=True)
    adapter.memory_owner = ScientificMemoryOwner(session, view)
    request = memory.MemoryRequest(session, view, required=("decision",))
    prepare = adapter.service.prepare
    probes = []
    def constrained(value, **kwargs):
        if any(item.handle.startswith("continuity:") for item in kwargs["context"]):
            raise AssistanceError("mandatory_prompt_and_output_exceed_model_budget;synthetic=summary")
        assert kwargs["memory"] == request and kwargs["conversation"] is not None
        result = prepare(value, **kwargs)
        assert any("covered_exact_origin" in item.text for item in result.composition.entries
            if item.role == "scientific_working_memory")
        probes.append(result)
        return result
    monkeypatch.setattr(adapter.service, "prepare", constrained)
    with pytest.raises(AssistanceError, match="synthetic=summary"):
        adapter.prepare(LlmQuestionInput("pending", conversation=source, continuity=record, memory=request))
    assert len(probes) == 1 and len(calls) == 1


def test_rdx_budget_unknown_capacity_never_invents_free_window(tmp_path):
    adapter, _, source = fixture(tmp_path)
    prepared = adapter.prepare(LlmQuestionInput("next", conversation=source))
    status = m.budget_status(prepared)
    assert "Model capacity unknown" in status.text and "%" not in status.text
    assessment = prepared.preview.budget_assessment
    assert f"{assessment.input_characters:,}/160,000 characters" in status.text and status.remaining_units is None
    assert f"reserved output {assessment.effective_output_tokens:,} tokens" in status.text.lower()
    selection = replace(prepared.shared.conversation_selection, omitted_pairs=1)
    omitted = replace(prepared, shared=replace(prepared.shared, conversation_selection=selection))
    assert m.budget_status(omitted).needs_compaction
    assert not status.needs_compaction


def test_declared_capacity_can_trigger_without_claiming_verification(tmp_path):
    adapter, _, source = fixture(tmp_path)
    prepared = adapter.prepare(LlmQuestionInput("next", conversation=source))
    a = prepared.preview.budget_assessment
    row = replace(a.routes[0], context_window=a.routes[0].estimated_input_units + a.effective_output_tokens + 500)
    changed = replace(prepared, shared=replace(prepared.shared, preview=replace(prepared.preview,
        budget_assessment=replace(a, routes=(row,), capacity_complete=True))))
    status = m.budget_status(changed)
    assert status.needs_compaction and "Model capacity unknown" in status.text
    assert status.remaining_units is None


def test_recovery_bound_and_duplicate_frontier(tmp_path):
    _, _, source = fixture(tmp_path)
    plan = m.plan(source)
    recovery = m.Recovery().next(plan)
    with pytest.raises(ValueError, match="recovery_exhausted"):
        recovery.next(plan)
    with pytest.raises(ValueError, match="recovery_exhausted"):
        m.Recovery(steps=m.MAX_RECOVERY_STEPS).next(plan)


@pytest.mark.parametrize("change", ["revoke", "profile", "project", "model", "fallback", "epoch", "session"])
def test_remote_grant_is_narrow_revocable_and_not_transferable(tmp_path, change):
    from core.llm.compaction_consent import ConsentOwner
    adapter, _, source = fixture(tmp_path, remote=True)
    p = adapter.service.prepare_continuity(m.plan(source))
    owner = ConsentOwner()
    with pytest.raises(ValueError, match="session_consent_required"):
        owner.authorize(adapter.service, p)
    owner.grant(p, explicit=True)
    assert owner.authorize(adapter.service, p).remote_egress_confirmed
    if change == "revoke":
        owner.revoke()
    elif change == "session":
        owner = ConsentOwner()
    else:
        preview = p.preview
        if change == "project":
            p = replace(p, original=replace(p.original, project=None))
        elif change == "epoch":
            p = replace(p, generation=replace(p.generation, preview=replace(preview, authorization_epoch="changed")))
        else:
            profile = preview.request.profile
            profile = (replace(profile, version="changed") if change == "profile" else
                replace(profile, generation=replace(profile.generation, model=c.ModelIdentity("changed"))) if change == "model" else
                replace(profile, fallback_routes=(profile.generation,)))
            p = replace(p, generation=replace(p.generation, preview=replace(preview,
                request=replace(preview.request, profile=profile))))
    with pytest.raises(ValueError):
        owner.authorize(adapter.service, p)


def test_consent_cannot_authorize_ordinary_payload_or_other_content(tmp_path):
    from core.llm.compaction_consent import ConsentOwner
    from core.llm.prompts import SuppliedContext
    adapter, calls, source = fixture(tmp_path, remote=True)
    p = adapter.service.prepare_continuity(m.plan(source))
    owner = ConsentOwner()
    owner.grant(p, explicit=True)
    for invalid in (replace(p, generation=replace(p.generation,
        supplied_context=(*p.generation.supplied_context, SuppliedContext("attachment", "secret", "explicit", "source")))),
        replace(p, generation=replace(p.generation, preview=replace(p.preview,
            request=replace(p.preview.request, persona=adapter.service.request("ordinary", request_id="ordinary").persona))))):
        for explicit_once in (False, True):
            with pytest.raises(ValueError, match="purpose_mismatch"):
                owner.authorize(adapter.service, invalid, explicit_once=explicit_once)
    for request in (replace(p.preview.request, question="ordinary question"),
            replace(p.preview.request, project=None),
            replace(p.preview.request, persona=replace(p.preview.request.persona, system_text="another purpose"))):
        invalid = replace(p, generation=replace(p.generation, preview=replace(p.preview, request=request)))
        with pytest.raises(ValueError, match="purpose_mismatch"):
            owner.authorize(adapter.service, invalid)
    assert not calls


@pytest.mark.parametrize("policy_owner", ["user", "project"])
def test_profile_route_round_trip_invalidates_strict_grant_and_exact_authorization(tmp_path, policy_owner):
    from core.llm.compaction_consent import ConsentOwner
    from core.llm.state import StateStore

    adapter, calls, source = fixture(tmp_path, remote=True)
    service = adapter.service
    other = StateStore(service.state.locations)
    profile, _ = other.selected_profile()
    route = profile.generation
    fallback = replace(route, runtime=replace(route.runtime, endpoint="https://changed-fallback.invalid"))
    if policy_owner == "project":
        other.put(replace(profile, profile_id="alternate", fallback_routes=(fallback,)))
    plan = m.plan(source)
    prepared = service.prepare_continuity(plan)
    owner = ConsentOwner()
    owner.grant(prepared, explicit=True)
    auth = owner.authorize(service, prepared)
    if policy_owner == "project":
        original = other.read(c.StateOwner.PROJECT)
        other.save(c.StateOwner.PROJECT, dict(original, selection={"profile": "alternate"}))
        assert other.selected_profile()[0].fallback_routes == (fallback,)
        other.save(c.StateOwner.PROJECT, original)
    else:
        other.put(replace(profile, fallback_routes=(fallback,)))
        other.put(profile)
    fresh = service.prepare_continuity(plan, request_id=prepared.preview.request.request_id)
    assert fresh.preview.routes == prepared.preview.routes
    previous = prepared.compaction_policy_revisions
    assert fresh.compaction_policy_revisions == replace(previous, **{policy_owner: getattr(previous, policy_owner) + 2})
    assert not c.authorization_policy(fresh.preview, auth).allowed
    with pytest.raises(ValueError, match="stale_preparation"):
        owner.authorize(service, prepared)
    with pytest.raises(ValueError, match="session_consent_required"):
        owner.authorize(service, fresh)
    with pytest.raises(ValueError, match="stale_preparation"):
        service.execute_continuity(prepared, auth, resolve=lambda _: source)
    assert not calls


@pytest.mark.parametrize("project", [True, False])
def test_strict_grant_works_without_project_settings(tmp_path, project):
    from core.llm.compaction_consent import ConsentOwner

    adapter, calls, source = fixture(tmp_path, remote=True, project=project)
    service = adapter.service
    owner = ConsentOwner()
    prepared = service.prepare_continuity(m.plan(source))
    assert prepared.compaction_policy_revisions.project == (0 if project else None)
    assert not calls
    owner.grant(prepared, explicit=True)
    outcome = service.execute_continuity(prepared, owner.authorize(service, prepared), resolve=lambda _: source)
    assert len(calls) == 1 and m.from_generated(prepared, outcome, source)
    if project:
        assert not service.state.locations.project.exists()


def test_confirmation_preference_and_exact_authorization_do_not_create_grants(tmp_path):
    from core.llm.compaction_consent import ConsentOwner
    from core.llm.state import StateStore

    adapter, calls, source = fixture(tmp_path, remote=True)
    state = adapter.service.state
    assert state.compaction_confirmation() is c.CompactionConfirmation.SESSION
    state.set_compaction_confirmation(c.CompactionConfirmation.EACH)
    assert StateStore(state.locations).compaction_confirmation() is c.CompactionConfirmation.EACH
    owner = ConsentOwner()
    plan = m.plan(source)
    first = adapter.service.prepare_continuity(plan)
    second = adapter.service.prepare_continuity(replace(plan, target_characters=plan.target_characters - 1))
    with pytest.raises(ValueError, match="session_consent_required"):
        owner.authorize(adapter.service, first)
    auth = owner.authorize(adapter.service, first, explicit_once=True)
    assert c.authorization_policy(first.preview, auth).allowed
    assert not c.authorization_policy(second.preview, auth).allowed
    assert not owner.has_grant
    state.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
    assert not c.authorization_policy(adapter.service.prepare_continuity(plan,
        request_id=first.preview.request.request_id).preview, auth).allowed
    with pytest.raises(ValueError, match="session_consent_required"):
        owner.authorize(adapter.service, second)
    assert not calls and not state.history_policy(adapter.project)["enabled"]


@pytest.mark.parametrize("failure", ["timeout", "incomplete", "cancelled", "revoked", "covered_edit"])
def test_continuity_failure_cancel_revocation_and_live_freshness(tmp_path, failure):
    from core.llm.compaction_consent import ConsentOwner
    from core.llm.providers.base import IncompleteGeneration
    adapter, calls, source = fixture(tmp_path, remote=True)
    old, _ = generate(adapter, source)
    source = adaptive_exchange(source)
    current = [source]
    owner, token = ConsentOwner(), CancellationToken()
    prepared = adapter.service.prepare_continuity(m.plan(source, old))
    owner.grant(prepared, explicit=True)
    authorization = owner.authorize(adapter.service, prepared)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            if failure == "timeout":
                raise TimeoutError("synthetic timeout")
            if failure == "incomplete":
                raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=800), visible_text="partial")
            if failure == "revoked":
                owner.revoke()
            if failure == "covered_edit":
                turns = current[0].turns
                current[0] = replace(current[0], turns=(replace(turns[0], text="changed fact"), *turns[1:]))
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    if failure == "cancelled":
        token.cancel()
    if failure in {"revoked", "covered_edit"}:
        with pytest.raises(ValueError):
            adapter.service.execute_continuity(prepared, authorization, resolve=lambda _: current[0],
                cancellation=token, consent_check=lambda: owner.check(prepared))
    else:
        outcome = adapter.service.execute_continuity(prepared, authorization, resolve=lambda _: current[0],
            cancellation=token, consent_check=lambda: owner.check(prepared))
        assert outcome.result.status is not c.CompletionStatus.COMPLETED
        with pytest.raises(ValueError):
            m.from_generated(prepared, outcome, current[0])
    assert old.text == summary_text()
    assert len(calls) == (1 if failure == "cancelled" else 2)


def test_verified_capacity_accounts_output_margin_and_all_routes(tmp_path):
    adapter, _, source = fixture(tmp_path)
    prepared = adapter.prepare(LlmQuestionInput("next", conversation=source))
    a = prepared.preview.budget_assessment
    row = a.routes[0]
    cap = row.capability
    evidence = c.CapabilityEvidence(cap.route, cap.endpoint, cap.api_flavor, "fixture-v1", None,
        (), "2026-11-03", "2026-11-04", "synthetic", context_window=20_000)
    cap = replace(cap, qualification=c.Support.SUPPORTED, evidence=evidence)
    row = replace(row, capability=cap, context_window=20_000)
    value = replace(prepared, shared=replace(prepared.shared, preview=replace(prepared.preview,
        budget_assessment=replace(a, routes=(row,), capacity_complete=True))))
    status = m.budget_status(value)
    assert status.occupied_units == row.estimated_input_units + a.effective_output_tokens
    assert status.remaining_units == 20_000 - status.occupied_units
    assert f"use {status.occupied_units:,} budget units" in status.text
    assert "qualified window of 20,000 tokens" in status.text
    unknown = replace(row, context_window=None)
    value = replace(value, shared=replace(value.shared, preview=replace(value.preview,
        budget_assessment=replace(a, routes=(row, unknown), capacity_complete=False))))
    assert m.budget_status(value).remaining_units is None


def test_history_restart_keeps_originals_only_and_requires_summary_regeneration(tmp_path):
    from core.llm.state import StateStore
    adapter, calls, source = fixture(tmp_path, persistent=True)
    old, _ = generate(adapter, source)
    store = adapter.service.state
    assert not store.history_policy(adapter.project)["enabled"]
    store.migrate(c.StateOwner.USER, target_version=3)
    store.configure_history(adapter.project, enabled=True)
    store.save_conversation(source, profile_id="fixture")
    reopened = StateStore(store.locations).read_conversation(source.project, source.conversation_id)
    assert reopened.turns == source.turns
    assert not hasattr(reopened, "continuity")
    prepared = adapter.prepare(LlmQuestionInput("after restart", conversation=reopened))
    assert not any(item.handle.startswith("continuity:") for item in prepared.source_context)
    assert len(calls) == 1 and old.text == summary_text()


def test_real_rdx_admission_omission_triggers_compaction(tmp_path):
    adapter, _, source = fixture(tmp_path)
    base = adapter.prepare(LlmQuestionInput("pending", conversation=replace(source, turns=source.turns[-4:])))
    assessment = base.preview.budget_assessment
    cap = assessment.routes[0].capability
    window = assessment.routes[0].estimated_input_units + assessment.effective_output_tokens + 200
    declaration = c.CapacityDeclaration(c.contract_hash(cap.route), cap.endpoint, cap.api_flavor, window)
    p = adapter.prepare(LlmQuestionInput("pending", conversation=source,
        budget_policy=c.BudgetPolicy(declarations=(declaration,))))
    selection = p.shared.conversation_selection
    assert selection.omitted_pairs > 0
    assert m.budget_status(p).needs_compaction
    assert selection.included_turns[-2:] == tuple(f"conversation:{source.conversation_id}:{t.turn_id}" for t in source.turns[-2:])


def test_long_conversation_chunks_levels_and_no_generation_accumulation(tmp_path):
    adapter, calls, source = fixture(tmp_path, count=180)
    targets = [m.plan(source, level=name).target_characters for name in m.LEVELS]
    assert targets[0] > targets[1] > targets[2]
    record = None
    for _ in range(8):
        try:
            m.plan(source, record)
        except ValueError as exc:
            assert str(exc) == "continuity_no_eligible_old_exchanges"
            break
        record, _ = generate(adapter, source, record)
    assert len(calls) >= 2
    assert len(record.coverage) == len(source.turns) - 4
    assert len(record.text) <= m.LEVELS["Normal"].target_characters
    p = adapter.prepare(LlmQuestionInput("continue", conversation=source, continuity=record))
    assert p.shared.conversation_selection.omitted_pairs == 0
    assert p.shared.conversation_selection.eligible_pairs == 2


def test_summary_never_displaces_recent_pairs_at_execution(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    inputs = LlmQuestionInput("continue", conversation=source, continuity=record)
    base = adapter.prepare(inputs)
    assessment = base.preview.budget_assessment
    row = assessment.routes[0]
    cap = row.capability
    declaration = c.CapacityDeclaration(c.contract_hash(cap.route), cap.endpoint, cap.api_flavor,
        row.estimated_input_units + assessment.effective_output_tokens - 200)
    p = adapter.prepare(replace(inputs, budget_policy=c.BudgetPolicy(declarations=(declaration,))))
    assert p.shared.conversation_selection.omitted_pairs > 0
    auth = adapter.service.authorize(p.shared, explicit_action=True)
    with pytest.raises(ValueError, match="recent_exchanges_need_space"):
        adapter.execute(p, auth, cancellation=CancellationToken())
    assert len(calls) == 1


def test_embedding_capacity_never_triggers_conversation_compaction(tmp_path):
    from types import SimpleNamespace
    adapter, _, _ = fixture(tmp_path)
    p = adapter.prepare(LlmQuestionInput("next"))
    for action in (c.Action.BUILD_INDEX, c.Action.QUERY_EMBEDDING):
        a = replace(p.preview.budget_assessment, input_characters=150_000,
            operation=c.Operation.EMBEDDING)
        value = SimpleNamespace(preview=replace(p.preview, action=action, budget_assessment=a), shared=p.shared)
        assert m.budget_status(value).state == "not assessed"
        assert not m.budget_status(value).needs_compaction


def test_rag_continues_with_new_summary_without_reembedding_or_mutating_previous(tmp_path):
    from tests.gui.test_workbench_llm_execution import execute, rag_inputs
    adapter, calls, source = fixture(tmp_path)
    evidence = adapter.project / "evidence.md"
    evidence.write_text("Explicit synthetic evidence for the pending question.", encoding="utf-8")
    inputs = replace(rag_inputs(adapter, evidence), conversation=source)
    documents = adapter.prepare(inputs)
    built = execute(adapter, documents)
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    queried = execute(adapter, query)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert generation.preview.action is c.Action.SEND and len(calls) == 2
    summary, _ = generate(adapter, source)
    changed = replace(inputs, continuity=summary)
    with pytest.raises(ValueError, match="request_changed_prepare_again"):
        adapter.prepare(changed, previous=query, outcome=queried)
    resumed = adapter.prepare(changed, previous=query, outcome=queried, continuity_update=summary)
    assert resumed.preview.action is c.Action.SEND
    assert resumed.shared.evidence.index == generation.shared.evidence.index
    assert resumed.shared.evidence.query == generation.shared.evidence.query
    assert resumed.shared.evidence.hits == generation.shared.evidence.hits
    assert resumed.inputs.question == inputs.question
    assert query.inputs == inputs and query.preview.action is c.Action.QUERY_EMBEDDING
    assert len(calls) == 3  # Two embeddings plus one distinct summary, no duplicate embedding.
    with pytest.raises(ValueError, match="request_changed_prepare_again"):
        adapter.prepare(replace(changed, question="different question"), previous=query,
            outcome=queried, continuity_update=summary)


def test_recent_deletion_invalidates_coverage_and_legacy_overlap_is_rejected(tmp_path):
    from core.llm import compaction
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection
    adapter, calls, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    with pytest.raises(ValueError, match="recent_coverage_changed"):
        m.ensure_current(record, replace(source, turns=source.turns[:-4]))
    ref = source.turns[0]
    legacy = compaction.review(compaction.create((HistorySelection(source, ref.turn_id, 0, len(ref.text)),)))
    with pytest.raises(ValueError, match="duplicates_legacy_compaction"):
        adapter.prepare(LlmQuestionInput("continue", conversation=source, continuity=record, compactions=(legacy,)))
    assert len(calls) == 1


def test_compaction_preparation_reduces_chunk_and_output_using_rdx_admission(tmp_path):
    from core.llm.assistance import AssistanceError
    adapter, calls, source = fixture(tmp_path, count=20)
    full = m.plan(source)
    baseline = adapter.service.prepare_continuity(full, max_output_tokens=800)
    row = baseline.preview.budget_assessment.routes[0]
    cap = row.capability
    declaration = c.CapacityDeclaration(c.contract_hash(cap.route), cap.endpoint, cap.api_flavor,
        row.estimated_input_units + 500)
    policy = c.BudgetPolicy(declarations=(declaration,))
    with pytest.raises(AssistanceError):
        adapter.service.prepare_continuity(full, max_output_tokens=4096, budget_policy=policy)
    selected = m.prepare_fitting(adapter.service, source, max_output_tokens=4096, budget_policy=policy)
    assert len(selected.original.added) < len(full.added)
    assert selected.ceiling < 4096
    assert selected.preview.budget_assessment.capacity_complete
    assert not calls


# Exercise the public acceptance path with valid structure, identity and length.
# These are lexical checks, not evidence of scientific/semantic fidelity.
def quantity_candidate(tmp_path, original, formatted):
    from core.llm.assistance import AssistanceOutcome
    adapter, _, source = fixture(tmp_path)
    turns = list(source.turns)
    turns[0] = replace(turns[0], text="User reports " + original + ". " + "unverified context " * 80)
    source = replace(source, turns=tuple(turns))
    prepared = adapter.service.prepare_continuity(m.plan(source))
    text = summary_text().replace("5 mg", formatted)
    result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
        c.CompletionStatus.COMPLETED, text)
    return prepared, AssistanceOutcome(result), source


@pytest.mark.parametrize("original, formatted", [
    pytest.param("5 mg", "**5** mg", id="review-number-emphasis"),
    pytest.param("1.2e-3 µg/mL", "1.2e-3 µg / mL", id="review-compound-spacing"),
    pytest.param("5 mg", "5\nmg", id="review-line-break"),
    ("5 mg", "*5* mg"),
    ("5 mg", "_5_ mg"),
    ("5 mg", "__5__ mg"),
    ("5 mg", "***5*** mg"),
    ("5 mg", "**5 mg**"),
    ("5 mg", "*5 mg*"),
    ("5 mg", "__5 mg__"),
    ("5 mg", "(**5 mg**),"),
    ("5 mg", "- **5** mg;"),
    ("5 mg", "| dose | **5 mg** |"),
    ("5 mg", "5\t mg"),
    ("5 mg", "5\u00a0mg"),
    ("5 mg", "5\r\n\tmg"),
    ("5 mg/kg", "**5 mg / kg**"),
    ("5 mg/kg/day", "5\u00a0mg \t/\u00a0kg / day"),
    ("1.2e-3 µg/mL", "**1.2e-3**\r\nµg / mL"),
    ("1.2E+3 μg/mL", "__1.2E+3 μg / mL__"),
    ("0.25 mmol/L", "**0.25** mmol / L"),
    ("1,25 mg", "_1,25 mg_"),
    ("−5 mg", "**−5** mg"),
    ("-5 mg", "**-5** mg"),
    ("+5 mg", "**+5 mg**"),
    ("5 mg; -0.25 µg/mL; +1.2e-3 μmol/L",
        "**5** mg; **-0.25 µg / mL**; __+1.2e-3__\nμmol / L"),
    ("**5** mg", "5 mg"),
    ("__1.2e-3 µg / mL__", "1.2e-3 µg/mL"),
])
def test_quantity_formatting_equivalence_from_generated(tmp_path, original, formatted):
    prepared, outcome, source = quantity_candidate(tmp_path, original, formatted)
    record = m.from_generated(prepared, outcome, source)
    assert record.text == outcome.result.answer
    assert record.evidence.original_text == outcome.result.answer
    assert original in source.turns[0].text
    assert m.quantities(prepared.original.original_text) <= m.quantities(record.text)


@pytest.mark.parametrize("original, formatted", [
    ("5 mg", "15 mg"),
    ("5 mg", "0.5 mg"),
    ("5 mg", "1e5 mg"),
    ("5 mg", "5 ng"),
    ("5 mg", "-5 mg"),
    ("5 mg", "**15** mg"),
    ("5 mg", "**0.5 mg**"),
    ("5 mg", "**1e5** mg"),
    ("5 mg", "**-5** mg"),
    ("5 mg", "−5 mg"),
    ("5 mg", "**−5** mg"),
    ("-5 mg", "--5 mg"),
    ("5 mg", "**-**5 mg"),
    ("5 mg", "±5 mg"),
    ("5 mg", "1/5 mg"),
    ("-5 mg", "5 mg"),
    ("+5 mg", "-5 mg"),
    ("1.2e-3 µg/mL", "1.2e-2 µg / mL"),
    ("1.2e-3 µg/mL", "1.2e+3 µg / mL"),
    ("1.2e-3 µg/mL", "1.2e-3 ng / mL"),
    ("5 mg/kg", "5 mg"),
    ("5 mg", "5 mg / kg"),
    ("5 mg/kg", "5 mg / kg / day"),
    ("5 mg/kg/day", "5 mg / day / kg"),
    ("5 mg/kg", "5 mg / kgextra"),
    ("5 mg", "5 mgextra"),
    ("5 mg", "5 mg2"),
    ("5 mg", "5 mg^2"),
    ("5 mg", "5 mg * kg"),
    ("5 mg", "5 mg·kg"),
    ("5 mg", "5 mg /"),
    ("5 mg/kg", "5 mg / kg^2"),
    ("5 mg", "5\n\nmg"),
    ("5 mg/kg", "5 mg /\nkg"),
    ("5 mg", "5 m**g**"),
    ("5 mg; 2 µg/mL", "**5 mg**; 2 ng / mL"),
])
def test_quantity_distinctions_from_generated(tmp_path, original, formatted):
    prepared, outcome, source = quantity_candidate(tmp_path, original, formatted)
    with pytest.raises(ValueError, match="continuity_parameter_or_unit_missing"):
        m.from_generated(prepared, outcome, source)


@pytest.mark.parametrize("text, expected", [
    ("5 mg; 15 mg; -5 mg; +5 mg; 1e5 mg; 0.5 mg",
        {"5mg", "15mg", "-5mg", "+5mg", "1e5mg", "0.5mg"}),
    ("**5** mg / kg; __-1.2e-3 µg / mL__; 0.25\r\nμmol/L",
        {"5mg/kg", "-1.2e-3µg/mL", "0.25μmol/L"}),
    ("| dose | **5 mg** |\r\n- _7_\u00a0mg", {"5mg", "7mg"}),
    ("5 mg/kgextra; 5 mg/kg/day", {"5mg/kgextra", "5mg/kg/day"}),
    ("15 mgextra; 5 mg2; 5 mg^2; 5 mg /; 5 mg·kg", set()),
])
def test_quantity_comparison_tokens(text, expected):
    assert m.quantities(text) == frozenset(expected)
