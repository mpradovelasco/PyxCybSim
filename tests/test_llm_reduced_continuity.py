"""Explicit bounded loss decisions, protected originals and scientific guards."""
from dataclasses import replace

import pytest

from core.llm import continuity as m
from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.compaction_consent import ConsentOwner
from core.llm.providers.base import IncompleteGeneration, LLMResponse
from core.llm.recovery import classify
from tests.gui.test_workbench_llm_execution import FakeProvider
from tests.test_llm_context_continuity import fixture, summary_text
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox

PIN = "Decision: retain oral dosing; clearance remains uncertain."

# Legitimate alternatives are also present in originals. Invention rejection
# must not accidentally mask failure to preserve the mandatory 5 mg quantity.
PIN_ALTERNATIVES = "Other unverified reports: 15   mg; 0.5\tmg; -5\u00a0mg; 5   mg / kg."
PIN_SUBSTITUTIONS = ("15 mg", "0.5 mg", "-5 mg", "5 mg/kg")
PIN_EQUIVALENTS = ("5 mg", "5mg", "5\tmg", "5\u00a0mg", "5\nmg", "**5** mg", "**5 mg**")


def quantity_pin_case(tmp_path, *, text=None, pin="5 mg"):
    adapter, calls, source, _, owner = case(tmp_path, text=text)
    turns = list(source.turns)
    text = turns[0].text.replace(" mg", "   mg").replace("User reports 5   mg.", "User reports 5 mg.")
    if pin not in text:
        text += " Protected report: " + pin + "."
    turns[0] = replace(turns[0], text=text + " " + PIN_ALTERNATIVES)
    source = replace(source, turns=tuple(turns))
    value = m.with_pin_quotes(m.plan(source, fidelity="reduced"), source, (pin,))
    return adapter, calls, source, adapter.service.prepare_continuity(value), owner


def dense(source):
    turns = list(source.turns)
    turns[0] = replace(turns[0], text="User reports 5 mg. " + PIN + " " + " ".join(f"{i} mg" for i in range(1000, 1990)))
    return replace(source, turns=tuple(turns))


def case(tmp_path, *, remote=False, text=None):
    adapter, calls, source = fixture(tmp_path, remote=remote)
    source = dense(source)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(summary_text() if text is None else text, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    value = m.plan(source, fidelity="reduced")
    prepared = adapter.service.prepare_continuity(value)
    owner = ConsentOwner()
    return adapter, calls, source, prepared, owner


def approve(adapter, prepared, owner, *, remote=False):
    return owner.approve_loss(adapter.service, prepared, owner.propose_loss(prepared),
        explicit_loss=True, remote_confirmed=remote)


def execute(adapter, prepared, owner, source, decision):
    return adapter.service.execute_continuity(prepared, decision.authorization, resolve=lambda _: source,
        cancellation=CancellationToken(), loss_decision=decision, loss_owner=owner)


def test_strict_infeasibility_then_deliberate_reduced_summary(tmp_path):
    adapter, calls, source, prepared, owner = case(tmp_path, remote=True)
    with pytest.raises(ValueError, match="required_detail_exceeds_target"):
        adapter.service.prepare_continuity(m.plan(source))
    with pytest.raises(ValueError, match="purpose_mismatch"):
        owner.grant(prepared, explicit=True)
    with pytest.raises(ValueError, match="purpose_mismatch"):
        owner.authorize(adapter.service, prepared)
    decision = approve(adapter, prepared, owner, remote=True)
    assert not calls
    outcome = execute(adapter, prepared, owner, source, decision)
    summary = m.from_generated(prepared, outcome, source, loss_decision=decision)
    assert summary.fidelity == "reduced" and len(summary.known_omissions) >= 700
    assert summary.loss_decision_hash and len(calls) == 1
    assert "Reduced fidelity" in m.supplied(summary, source).text
    assert "known_omissions" not in m.supplied(summary, source).text
    with pytest.raises(ValueError, match="expired"):
        execute(adapter, prepared, owner, source, decision)
    assert len(calls) == 1
    appended = adaptive_exchange(source)
    strict = adapter.service.prepare_continuity(m.plan(appended, summary))
    auth = adapter.service.authorize(strict, explicit_action=True, remote_egress_confirmed=True)
    second = adapter.service.execute_continuity(strict, auth, resolve=lambda _: appended)
    descendant = m.from_generated(strict, second, appended)
    assert descendant.fidelity == "reduced" and descendant.known_omissions == summary.known_omissions


@pytest.mark.parametrize("kind", ["no-loss", "no-egress", "no-decision", "revoked", "other-owner", "changed-plan"])
def test_loss_never_borrows_other_authorization(tmp_path, kind):
    adapter, calls, source, prepared, owner = case(tmp_path, remote=True)
    if kind == "no-loss":
        with pytest.raises(ValueError, match="loss_acceptance"):
            owner.approve_loss(adapter.service, prepared, owner.propose_loss(prepared), explicit_loss=False, remote_confirmed=True)
    elif kind == "no-egress":
        with pytest.raises(AssistanceError, match="authorization"):
            approve(adapter, prepared, owner)
    elif kind == "no-decision":
        auth = adapter.service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
        with pytest.raises(AssistanceError, match="loss_decision_required"):
            adapter.service.execute_continuity(prepared, auth, resolve=lambda _: source)
    else:
        decision = approve(adapter, prepared, owner, remote=True)
        if kind == "revoked":
            owner.revoke()
        elif kind == "other-owner":
            owner = ConsentOwner()
        else:
            prepared = adapter.service.prepare_continuity(replace(prepared.original, target_characters=3000))
        with pytest.raises(ValueError):
            execute(adapter, prepared, owner, source, decision)
    assert not calls


@pytest.mark.parametrize("text,code", [
    (summary_text().replace("## Goals", "Goals"), "structure"),
    (summary_text() + "\nUnsupported value 9999 mg", "quantity_invented"),
    (summary_text().replace("5 mg", "5 kg"), "quantity_invented"),
    ("generic", "size_or_format"),
])
def test_loss_does_not_waive_structure_or_invention(tmp_path, text, code):
    adapter, calls, source, prepared, owner = case(tmp_path, text=text)
    decision = approve(adapter, prepared, owner)
    result = execute(adapter, prepared, owner, source, decision)
    with pytest.raises(ValueError, match=code):
        m.from_generated(prepared, result, source, loss_decision=decision)
    assert len(calls) == 1


def test_mandatory_pins_cannot_be_waived_and_overflow_is_local(tmp_path):
    adapter, calls, source, prepared, owner = case(tmp_path)
    value = m.with_pin_quotes(prepared.original, source, (PIN,))
    protected = adapter.service.prepare_continuity(value)
    decision = approve(adapter, protected, owner)
    outcome = execute(adapter, protected, owner, source, decision)
    with pytest.raises(ValueError, match="mandatory_pin_missing"):
        m.from_generated(protected, outcome, source, loss_decision=decision)
    quote = source.turns[0].text[:1000]
    with pytest.raises(ValueError, match="pins_exceed_target"):
        m.with_pin_quotes(replace(prepared.original, target_characters=500), source, (quote,))
    with pytest.raises(ValueError, match="unique_original"):
        m.with_pin_quotes(prepared.original, source, ("an invented pin",))
    assert len(calls) == 1


def test_protected_quote_retained_and_incomplete_never_admitted(tmp_path):
    text = summary_text().replace("## Decisions\n", "## Decisions\n" + PIN + "\n")
    adapter, calls, source, prepared, owner = case(tmp_path, text=text)
    prepared = adapter.service.prepare_continuity(m.with_pin_quotes(prepared.original, source, (PIN,)))
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    summary = m.from_generated(prepared, outcome, source, loss_decision=decision)
    assert summary.pins and PIN in summary.text
    with pytest.raises(ValueError, match="pin_missing"):
        m.edit(summary, summary.text.replace(PIN, "unprotected"))
    class Partial(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=800), visible_text=text)
    adapter.service._route_factory = lambda route: Partial(route, calls)
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    with pytest.raises(ValueError, match="generation_incomplete"):
        m.from_generated(prepared, outcome, source, loss_decision=decision)
    assert len(calls) == 2


@pytest.mark.parametrize("diagnostic,cause,loss", [
    ("explicit_context_budget_exceeded", "selection", False),
    ("continuity_mandatory_context_exceeds_budget", "mandatory documents", False),
    ("complete_route_capacity_required", "unknown capacity", False),
    ("continuity_no_eligible_old_exchanges", "no eligible history", False),
    ("continuity_summary_not_beneficial;before_bytes=931;summary_bytes=1015", "no benefit", False),
    ("continuity_required_detail_exceeds_target", "strict infeasible", True),
    ("continuity_summary_exceeds_limit;characters=6001;limit=6000", "summary size", False),
    ("continuity_generation_incomplete", "incomplete output", False),
    ("continuity_provider_failed", "provider failure", False),
    ("compaction_approval_expired", "permission", False),
    ("continuity_missing_summary_structure", "summary format", False),
    ("continuity_parameter_or_unit_missing", "scientific fidelity", True),
    ("attachment_changed_select_again", "stale input", False),
    ("compaction_loss_decision_expired", "permission", False),
])
def test_recovery_is_cause_specific(diagnostic, cause, loss):
    decision = classify(diagnostic)
    assert decision.cause == cause and decision.permits_loss_proposal is loss
    if cause == "mandatory documents":
        assert "retry" not in decision.actions and "loss" not in decision.actions


def test_pre_dispatch_cancellation_has_no_dispatch_evidence(tmp_path):
    adapter, calls, source, prepared, owner = case(tmp_path, remote=True)
    decision = approve(adapter, prepared, owner, remote=True)
    token, dispatches = CancellationToken(), []
    token.cancel()
    outcome = adapter.service.execute_continuity(prepared, decision.authorization, resolve=lambda _: source,
        cancellation=token, loss_decision=decision, loss_owner=owner, on_dispatch=dispatches.append)
    assert outcome.result.status is c.CompletionStatus.CANCELLED
    assert not calls and not dispatches
    with pytest.raises(ValueError):
        m.from_generated(prepared, outcome, source, loss_decision=decision)


@pytest.mark.parametrize("change", ["profile", "fallback", "policy"])
def test_loss_route_epoch_and_resources_are_fresh_at_dispatch(tmp_path, change):
    adapter, calls, source, prepared, owner = case(tmp_path, remote=True)
    decision = approve(adapter, prepared, owner, remote=True)
    if change == "policy":
        prepared = replace(prepared, budget_policy=c.BudgetPolicy(expanded_selection=True,
            allow_unverified_capacity=True))
    else:
        profile, _ = adapter.service.state.selected_profile()
        route = replace(profile.generation, model=c.ModelIdentity("changed-exact-model"))
        profile = replace(profile, generation=route) if change == "profile" else replace(profile, fallback_routes=(route,))
        adapter.service.state.put(profile)
    with pytest.raises(ValueError):
        execute(adapter, prepared, owner, source, decision)
    assert not calls


def test_original_pin_restores_known_quantity_without_laundering_fidelity(tmp_path):
    adapter, calls, source, prepared, owner = case(tmp_path)
    decision = approve(adapter, prepared, owner)
    first = execute(adapter, prepared, owner, source, decision)
    summary = m.from_generated(prepared, first, source, loss_decision=decision)
    assert "1000mg" in summary.known_omissions
    source = adaptive_exchange(source)
    turns = list(source.turns)
    turns[-6] = replace(turns[-6], text="Repeated unverified context. " * 20)
    source = replace(source, turns=tuple(turns))
    value = m.with_pin_quotes(m.plan(source, summary), source, ("1000 mg",))
    prepared = adapter.service.prepare_continuity(value)
    class Restored(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(summary_text().replace("## Parameters and units\n",
                "## Parameters and units\nRestored original pin: 1000 mg.\n"), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Restored(route, calls)
    auth = adapter.service.authorize(prepared, explicit_action=True)
    second = adapter.service.execute_continuity(prepared, auth, resolve=lambda _: source)
    restored = m.from_generated(prepared, second, source)
    assert restored.fidelity == "reduced" and restored.pins
    assert "1000mg" not in restored.known_omissions
    assert len(restored.known_omissions) == len(summary.known_omissions) - 1 and len(calls) == 2


@pytest.mark.parametrize("substitution", PIN_SUBSTITUTIONS)
@pytest.mark.parametrize("path", ["generation", "edit"])
def test_quantity_pin_rejects_substring_substitutions(tmp_path, substitution, path):
    wrong = summary_text().replace("5 mg", substitution)
    assert "5 mg" in wrong and "5mg" not in m.quantities(wrong)
    adapter, calls, source, prepared, owner = quantity_pin_case(tmp_path,
        text=wrong if path == "generation" else summary_text())
    assert m.quantities(wrong) <= m.quantities(prepared.original.original_text)
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    if path == "generation":
        with pytest.raises(ValueError, match="mandatory_pin_missing"):
            m.from_generated(prepared, outcome, source, loss_decision=decision)
    else:
        previous = m.from_generated(prepared, outcome, source, loss_decision=decision)
        with pytest.raises(ValueError, match="mandatory_pin_missing"):
            m.edit(previous, wrong)
        assert previous.text == summary_text() and "5mg" not in previous.known_omissions
    assert len(calls) == 1


@pytest.mark.parametrize("equivalent", PIN_EQUIVALENTS)
@pytest.mark.parametrize("path", ["generation", "edit"])
def test_quantity_pin_accepts_existing_markdown_and_spacing_equivalents(tmp_path, equivalent, path):
    text = summary_text().replace("5 mg", equivalent)
    adapter, calls, source, prepared, owner = quantity_pin_case(tmp_path,
        text=text if path == "generation" else summary_text())
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    record = m.from_generated(prepared, outcome, source, loss_decision=decision)
    if path == "edit":
        record = m.edit(record, text)
    assert record.text == text and "5mg" in m.quantities(record.text)
    assert "5mg" not in record.known_omissions and record.pins[0].text == "5 mg"
    m.ensure_current(record, source)
    assert len(calls) == 1


@pytest.mark.parametrize("pin,equivalent,wrong", [
    ("-1e-3 mg/mL", "**-1e-3**\tmg / mL", "+1e-3 mg/mL"),
    ("−5 mg/kg", "−5\tmg / kg", "−5 mg/kg/h"),
    ("5 mg/kg", "**5 mg / kg**", "15 mg/kg"),
])
def test_quantity_pin_retains_sign_exponent_and_compound_structure(tmp_path, pin, equivalent, wrong):
    text = summary_text() + "\nProtected report: " + equivalent + "."
    adapter, _, source, prepared, owner = quantity_pin_case(tmp_path, text=text, pin=pin)
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    summary = m.from_generated(prepared, outcome, source, loss_decision=decision)
    m.ensure_current(summary, source)
    assert m.edit(summary, summary.text.replace(equivalent, pin)).pins == summary.pins
    with pytest.raises(ValueError, match="mandatory_pin_missing"):
        m.edit(summary, summary.text.replace(equivalent, wrong))


def test_pin_and_known_omissions_consistency_in_edit_and_operational_reuse(tmp_path):
    adapter, _, source, prepared, owner = quantity_pin_case(tmp_path)
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    valid = m.from_generated(prepared, outcome, source, loss_decision=decision)
    inconsistent = replace(valid, known_omissions=(*valid.known_omissions, "5mg"))
    with pytest.raises(ValueError, match="mandatory_pin_missing"):
        m.ensure_current(inconsistent, source)
    # An explicit edit restoring the recognized quantity reconciles its ledger.
    restored = m.edit(inconsistent, inconsistent.text.replace("5 mg", "**5** mg"))
    assert "5mg" not in restored.known_omissions
    m.ensure_current(restored, source)
    malformed = replace(valid, text=valid.text.replace("5 mg", "15 mg"))
    with pytest.raises(ValueError, match="mandatory_pin_missing"):
        m.edit(malformed, malformed.text)  # No-op editing cannot bypass validation.


def test_quantity_pin_keeps_nonnumeric_context_and_original_identity(tmp_path):
    pin = "User reports 5 mg."
    adapter, _, source, prepared, owner = quantity_pin_case(tmp_path, pin=pin)
    decision = approve(adapter, prepared, owner)
    result = execute(adapter, prepared, owner, source, decision)
    summary = m.from_generated(prepared, result, source, loss_decision=decision)
    with pytest.raises(ValueError, match="mandatory_pin_missing"):
        m.edit(summary, summary.text.replace(pin, "Assistant reports 5 mg."))
    turns = list(source.turns)
    turns[0] = replace(turns[0], text="Changed original")
    with pytest.raises(ValueError, match="covered_turn_changed"):
        m.ensure_current(summary, replace(source, turns=tuple(turns)))


@pytest.mark.parametrize("path", ["generation", "edit"])
def test_quantity_elsewhere_does_not_validate_a_substring_pin(tmp_path, path):
    wrong = summary_text().replace("User reports 5 mg.", "User reports 15 mg.")
    assert "5 mg." in wrong and "5mg" in m.quantities(wrong)
    adapter, _, source, prepared, owner = quantity_pin_case(tmp_path, pin="5 mg.",
        text=wrong if path == "generation" else summary_text())
    decision = approve(adapter, prepared, owner)
    outcome = execute(adapter, prepared, owner, source, decision)
    if path == "generation":
        with pytest.raises(ValueError, match="mandatory_pin_missing"):
            m.from_generated(prepared, outcome, source, loss_decision=decision)
    else:
        summary = m.from_generated(prepared, outcome, source, loss_decision=decision)
        with pytest.raises(ValueError, match="mandatory_pin_missing"):
            m.edit(summary, wrong)
