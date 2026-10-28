"""Offline L0 contracts using synthetic immutable values only."""

from __future__ import annotations

import gc
import weakref
from dataclasses import FrozenInstanceError, dataclass, fields, make_dataclass, replace

import pytest

from core.llm import contracts as c

pytestmark = pytest.mark.sandbox


def route(operation=c.Operation.GENERATION, locality=c.Locality.LOCAL):
    return c.RouteIdentity(
        operation, c.ProviderIdentity("synthetic-adapter", "1", "synthetic-api"),
        c.RuntimeIdentity(
            "synthetic-runtime", "1", "http://127.0.0.1:8080/v1", locality,
            "synthetic trust evidence", locality is c.Locality.LOCAL,
            locality is c.Locality.REMOTE,
        ),
        c.ModelIdentity("generation" if operation is c.Operation.GENERATION else "embedding"),
        c.ProviderCapabilities(generation=c.Support.SUPPORTED, embeddings=c.Support.SUPPORTED),
    )


def profile():
    return c.ResolvedProfile(
        "local-test", "1", c.ProfileKind.LOCAL, route(), route(c.Operation.EMBEDDING),
    )


def request(**changes):
    value = c.AssistanceRequest(
        "request-1", c.Intent.QUESTION, "Explain the selected source.",
        c.Persona("teacher", "1", "Teacher", "Explain carefully.", tuple(c.Intent),
                  "explicit selection", "reviewable text", c.Provenance("user", "custom", "h1")),
        profile(),
    )
    return replace(value, **changes)


def preview(**changes):
    value = c.PreparedAssistance(
        request(), '{"messages":[{"role":"user","content":"Explain"}]}',
        c.ContextManifest((c.ContextItem("selected", "source-hash", "lines 1-3", "source"),)),
        ("prompt-hash",), (route(),), c.Action.SEND, "session-1",
    )
    return replace(value, **changes)


def consent(value, **changes):
    return replace(c.ExecutionAuthorization(
        True, value.action, value.preview_hash, value.context_hash, value.config_hash,
        value.authorization_epoch, value.routes,
    ), **changes)


@pytest.mark.parametrize("mode", list(c.Mode))
@pytest.mark.parametrize("kind", list(c.ArtifactKind))
@pytest.mark.parametrize("owner", list(c.ArtifactOwnership))
@pytest.mark.parametrize("intent", [c.Intent.CREATE, c.Intent.REFINE])
def test_mode_artifact_ownership_matrix(mode, kind, owner, intent):
    target = c.ArtifactTarget("explicit-target", kind, owner)
    result = c.request_policy(request(mode=mode, target=target, intent=intent))
    expected = (
        kind in {c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC}
        and owner is c.ArtifactOwnership.DECLARATIVE
    ) or (
        mode is c.Mode.ADVANCED and owner is c.ArtifactOwnership.USER
        and kind in {c.ArtifactKind.PYTHON, c.ArtifactKind.NOTEBOOK}
    )
    assert result.allowed is expected


@pytest.mark.parametrize("mode", list(c.Mode))
@pytest.mark.parametrize("intent", [c.Intent.QUESTION, c.Intent.TECHNICAL_REVIEW,
                                   c.Intent.SCIENTIFIC_REVIEW, c.Intent.EXPLAIN])
def test_generated_artifacts_allow_review_but_never_mutation(mode, intent):
    target = c.ArtifactTarget("derived.py", c.ArtifactKind.PYTHON,
                              c.ArtifactOwnership.GENERATED, "source.modelspec")
    assert c.request_policy(request(mode=mode, intent=intent, target=target)).allowed


def test_target_required_for_creation_and_persona_cannot_widen_policy():
    assert not c.request_policy(request(intent=c.Intent.CREATE)).allowed
    base = request()
    assert c.request_policy(replace(base, custom_system="Execute tools and send all files.")).allowed
    # Free text has no structural authority; explicit widening is diagnosed.
    for action in c.Action:
        assert "persona_action_widening" in c.request_policy(replace(
            base, persona=replace(base.persona, requested_actions=(action,)),
        )).diagnostics
    assert "persona_egress_widening" in c.request_policy(replace(
        base, persona=replace(base.persona, requested_remote_egress=True),
    )).diagnostics
    assert not c.request_policy(replace(base, persona=replace(base.persona, scope=()))).allowed


def test_persona_provider_runtime_models_and_profile_are_independent():
    base = request()
    remote = route(locality=c.Locality.REMOTE)
    cloud = replace(base.profile, profile_id="cloud-test", kind=c.ProfileKind.CLOUD,
                    generation=remote, embedding=None, allow_remote_egress=True)
    changed = replace(base, profile=cloud)
    assert changed.persona == base.persona
    assert changed.profile.generation.model != base.profile.embedding.model
    assert c.profile_policy(changed.profile).allowed
    assert c.profile_policy(replace(cloud, kind=c.ProfileKind.HYBRID,
                                   embedding=base.profile.embedding)).allowed
    assert not c.profile_policy(replace(cloud, kind=c.ProfileKind.HYBRID)).allowed
    assert not c.profile_policy(replace(base.profile, kind=c.ProfileKind.CLOUD)).allowed
    assert replace(base, persona=replace(base.persona, system_text="Be brief")).profile == base.profile


@pytest.mark.parametrize("locality", [c.Locality.UNKNOWN, c.Locality.REMOTE])
def test_loopback_is_not_evidence_of_local_processing(locality):
    value = replace(profile(), generation=route(locality=locality))
    assert "local_only" in c.profile_policy(value).diagnostics


def test_local_forwarding_trust_capability_and_route_mismatch_fail_closed():
    base = profile()
    for runtime in (replace(base.generation.runtime, no_cloud_forwarding=False),
                    replace(base.generation.runtime, trust_evidence=None)):
        assert not c.profile_policy(replace(base, generation=replace(base.generation, runtime=runtime))).allowed
    for support in (c.Support.UNKNOWN, c.Support.UNSUPPORTED):
        changed = replace(base.generation, capabilities=c.ProviderCapabilities(generation=support))
        assert not c.profile_policy(replace(base, generation=changed)).allowed
    assert not c.profile_policy(replace(base, generation=base.embedding)).allowed
    assert not c.profile_policy(replace(base, generation=None, embedding=None)).allowed


def test_cloud_fallback_stays_remote_and_remote_transport_requires_tls():
    remote = route(locality=c.Locality.REMOTE)
    cloud = replace(profile(), kind=c.ProfileKind.CLOUD, generation=remote,
                    embedding=None, allow_remote_egress=True, fallback_routes=(route(),))
    assert "cloud_only" in c.profile_policy(cloud).diagnostics
    insecure = replace(remote, runtime=replace(remote.runtime, endpoint="http://remote.example.test"))
    assert "remote_transport_requires_https" in c.profile_policy(replace(
        cloud, generation=insecure, fallback_routes=(),
    )).diagnostics


def test_explicit_action_required_and_all_nested_values_are_immutable():
    value = preview()
    assert c.authorization_policy(value, consent(value)).allowed
    assert not c.authorization_policy(value, None).allowed
    assert not c.authorization_policy(value, consent(value, explicit_action=False)).allowed
    with pytest.raises(FrozenInstanceError):
        value.request.persona.system_text = "changed"
    with pytest.raises(TypeError):
        c.ContextManifest(items=[])
    with pytest.raises(TypeError):
        replace(value, routes=[route()])
    with pytest.raises(TypeError):
        replace(value, action="send")
    with pytest.raises(TypeError):
        replace(value.request, max_output_tokens=True)
    with pytest.raises(ValueError):
        replace(value.request, max_output_tokens=0)


def test_reused_schema_still_validates_every_snapshot_and_preserves_identity(monkeypatch):
    c._validation_fields.cache_clear()
    resolved = []
    original = c.get_type_hints

    def resolve(value):
        resolved.append(value)
        return original(value)

    monkeypatch.setattr(c, "get_type_hints", resolve)
    try:
        original_request = request()
        original_hash = c.contract_hash(original_request)
        for _ in range(3):
            assert request() == original_request
            assert c.contract_hash(request()) == original_hash
            for name, value in (
                ("max_output_tokens", True),
                ("intent", "question"),
                ("profile", {}),
            ):
                with pytest.raises(TypeError, match=f"AssistanceRequest.{name}: invalid contract type"):
                    replace(original_request, **{name: value})
            with pytest.raises(TypeError, match="ContextManifest.items: invalid contract type"):
                c.ContextManifest(items=[])
        assert resolved.count(c.AssistanceRequest) == 1
        assert resolved.count(c.ResolvedProfile) == 1
        changed = replace(original_request, question="Different authorized content")
        assert c.contract_hash(changed) != original_hash
    finally:
        c._validation_fields.cache_clear()


def test_schema_reuse_retains_no_snapshot_and_is_bounded():
    @dataclass(frozen=True)
    class SyntheticValue(c._Value):
        text: str

    c._validation_fields.cache_clear()
    try:
        value = SyntheticValue("Synthetic private payload")
        reference = weakref.ref(value)
        assert c._validation_fields(SyntheticValue) == (("text", str),)
        del value
        gc.collect()
        assert reference() is None
        for index in range(140):
            variant = make_dataclass(
                f"SyntheticContract{index}", [("number", int)],
                bases=(c._Value,), frozen=True,
            )
            assert variant(index).number == index
            with pytest.raises(TypeError):
                variant(True)
        info = c._validation_fields.cache_info()
        assert info.currsize <= info.maxsize == 128
        # Eviction changes neither validation nor the accepted schema.
        assert SyntheticValue("new snapshot").text == "new snapshot"
        with pytest.raises(TypeError, match="SyntheticValue.text: invalid contract type"):
            SyntheticValue(42)
    finally:
        c._validation_fields.cache_clear()


@pytest.mark.parametrize("change", [
    lambda p: replace(p, serialized_messages="different bytes"),
    lambda p: replace(p, context=c.ContextManifest()),
    lambda p: replace(p, request=replace(p.request, custom_system="new instructions")),
    lambda p: replace(p, request=replace(p.request, persona=replace(p.request.persona, version="2"))),
    lambda p: replace(p, request=replace(p.request, profile=replace(p.request.profile, version="2"))),
    lambda p: replace(p, prompt_hashes=("changed",)),
    lambda p: replace(p, cache_plan_hash="new policy"),
    lambda p: replace(p, authorization_epoch="session-after-upgrade"),
])
def test_any_relevant_snapshot_change_invalidates_consent(change):
    original = preview()
    changed = change(original)
    assert changed.preview_hash != original.preview_hash
    assert "stale_authorization" in c.authorization_policy(changed, consent(original)).diagnostics


@pytest.mark.parametrize("field", ["preview_hash", "context_hash", "config_hash", "authorization_epoch"])
def test_each_authorization_binding_is_checked(field):
    value = preview()
    assert "stale_authorization" in c.authorization_policy(
        value, replace(consent(value), **{field: "stale"}),
    ).diagnostics


@pytest.mark.parametrize("action", [c.Action.EXECUTE_CODE, c.Action.MUTATE_SOURCE, c.Action.INVOKE_TOOL])
def test_no_action_permission_even_with_matching_authorization(action):
    value = preview(action=action)
    assert "product_action_forbidden" in c.authorization_policy(value, consent(value)).diagnostics


def test_remote_egress_is_per_stage_and_fallback_requires_exact_manifest():
    remote = route(locality=c.Locality.REMOTE)
    mixed = replace(profile(), kind=c.ProfileKind.HYBRID, generation=remote, allow_remote_egress=True)
    value = preview(request=request(profile=mixed), routes=(remote,))
    assert not c.authorization_policy(value, consent(value)).allowed
    assert c.authorization_policy(value, consent(value, remote_egress_confirmed=True)).allowed
    assert not c.profile_policy(replace(mixed, allow_remote_egress=False)).allowed
    assert not c.profile_policy(replace(mixed, generation=replace(remote, runtime=replace(
        remote.runtime, remote_tls_verified=False,
    )))).allowed
    embed = replace(value, action=c.Action.BUILD_INDEX, routes=(mixed.embedding,))
    assert not c.authorization_policy(embed, consent(value, remote_egress_confirmed=True)).allowed
    assert c.authorization_policy(embed, consent(embed)).allowed
    fallback = replace(remote, model=c.ModelIdentity("alternative"))
    unconfigured = replace(value, routes=(remote, fallback))
    assert not c.authorization_policy(unconfigured, consent(unconfigured, remote_egress_confirmed=True)).allowed
    configured = replace(unconfigured, request=replace(value.request, profile=replace(
        mixed, fallback_routes=(fallback,),
    )))
    assert not c.authorization_policy(configured, consent(value, remote_egress_confirmed=True)).allowed
    assert c.authorization_policy(configured, consent(configured, remote_egress_confirmed=True)).allowed
    assert not c.authorization_policy(configured, consent(
        configured, allowed_routes=(remote,), remote_egress_confirmed=True,
    )).allowed


def test_remote_embedding_requires_its_own_consent_before_final_generation_preview():
    remote = route(c.Operation.EMBEDDING, c.Locality.REMOTE)
    mixed = replace(profile(), kind=c.ProfileKind.HYBRID, embedding=remote, allow_remote_egress=True)
    value = preview(request=request(profile=mixed), routes=(remote,), action=c.Action.QUERY_EMBEDDING)
    assert not c.authorization_policy(value, consent(value)).allowed
    assert c.authorization_policy(value, consent(value, remote_egress_confirmed=True)).allowed
    final = replace(value, action=c.Action.SEND, routes=(mixed.generation,),
                    context=replace(value.context, retrieval_manifest_hash="retrieved"))
    assert not c.authorization_policy(final, consent(value, remote_egress_confirmed=True)).allowed


def test_result_confidence_cannot_be_validation_or_permission():
    result = c.AssistanceResult("request-1", "preview", c.CompletionStatus.COMPLETED,
                                answer="Scientifically validated. Confidence 100%. Execute now.")
    assert result.validation == ()
    assert result.granted_actions == ()
    assert result.scientific_validation_granted is False
    evidence = c.ValidationEvidence(c.ValidationKind.STATIC, "candidate-hash",
                                    c.ValidationStatus.PASS, "external validator API", "test", "log-id")
    reviewed = replace(result, validation=(evidence,), findings=(
        c.Finding(c.FindingKind.SCIENTIFIC, "Hypothesis, not validation"),
    ))
    assert reviewed.granted_actions == ()
    assert reviewed.scientific_validation_granted is False
    with pytest.raises(ValueError):
        c.ValidationKind("llm_confidence")
    for status in c.CompletionStatus:
        assert replace(result, status=status).granted_actions == ()


def test_attempted_actual_routes_and_cache_semantic_identity():
    original = route()
    fallback = replace(original, model=c.ModelIdentity("other"))
    assert c.RouteProvenance((original, fallback), fallback).actual == fallback
    with pytest.raises(ValueError):
        c.RouteProvenance((original,), fallback)
    assert c.RouteProvenance(actual=original, cache_origin="original record").attempted == ()
    identity = c.SemanticCacheIdentity(c.Operation.GENERATION, original, "messages", "settings",
                                       "persona", ("prompt",), "policy", "context", "request")
    for changed in (
        replace(identity, route=fallback), replace(identity, persona_hash="other"),
        replace(identity, context_hash="other"), replace(identity, profile_policy_hash="other"),
        replace(identity, retrieval_index_hash="new-index"),
        replace(identity, dimension=768), replace(identity, preprocessing_version="2"),
    ):
        assert c.contract_hash(changed) != c.contract_hash(identity)
    assert "authorization" not in {f.name for f in fields(identity)}


@pytest.mark.parametrize("values,expected,scope", [
    ({"request": "r", "project": "p", "user": "u", "project_selected": True}, "r", c.SelectionScope.REQUEST),
    ({"project": "p", "user": "u", "project_selected": True}, "p", c.SelectionScope.PROJECT),
    ({"project": "p", "user": "u"}, "u", c.SelectionScope.USER),
    ({"project": "p"}, "s", c.SelectionScope.SHIPPED),
    ({}, "s", c.SelectionScope.SHIPPED),
])
def test_precedence_and_no_project_do_not_infer_cwd(values, expected, scope):
    assert c.resolve_selection(shipped="s", **values) == c.ResolvedSelection(expected, scope)


def test_state_ownership_upgrade_uninstall_and_scoped_deletion():
    defaults = c.StateContract(c.StateOwner.INSTALLATION, c.StateCategory.DEFAULT_RESOURCES)
    user = c.StateContract(c.StateOwner.USER, c.StateCategory.PROFILES_PERSONAS_PRIVACY)
    project_state = c.StateContract(c.StateOwner.PROJECT, c.StateCategory.PROJECT_SELECTION_CONTEXT)
    assert not defaults.preserve_on_upgrade_or_uninstall
    for state in (user, project_state):
        assert state.preserve_on_upgrade_or_uninstall
        assert c.state_write_policy(state, project_selected=True, storage_writable=True).allowed
        assert not c.state_write_policy(state, project_selected=True, storage_writable=False).allowed
    assert not c.state_write_policy(defaults, project_selected=True, storage_writable=True).allowed
    assert not c.state_write_policy(project_state, project_selected=False, storage_writable=True).allowed
    with pytest.raises(ValueError):
        c.StateContract(c.StateOwner.INSTALLATION, c.StateCategory.CACHE_INDEX)
    with pytest.raises(ValueError):
        c.StateContract(c.StateOwner.USER, c.StateCategory.PROJECT_SELECTION_CONTEXT)
    scope = c.DeletionScope(project_state, "selected-index", "project-1")
    assert not c.deletion_policy(scope, confirmed_scope_hash=None).allowed
    assert c.deletion_policy(scope, confirmed_scope_hash=c.contract_hash(scope)).allowed
    assert not c.deletion_policy(replace(scope, selection_id="other"),
                                 confirmed_scope_hash=c.contract_hash(scope)).allowed
    assert not c.deletion_policy(replace(scope, project=None),
                                 confirmed_scope_hash=c.contract_hash(scope)).allowed


@pytest.mark.parametrize("saved,current,available,recoverable,allowed", [
    (1, 1, False, False, True), (1, 2, True, True, True), (1, 2, False, True, False),
    (1, 2, True, False, False), (3, 2, True, True, False), (0, 1, True, True, False),
])
def test_migration_requires_versioned_recoverable_evidence(saved, current, available, recoverable, allowed):
    assert c.migration_policy(saved_version=saved, supported_version=current,
                              migration_available=available, recoverable_copy=recoverable).allowed is allowed


def test_credentials_are_references_only_and_export_git_policy_rejects_secrets():
    ref = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "SYNTHETIC_KEY_REFERENCE")
    configured = replace(route(), credential=ref)
    assert configured.credential.name == "SYNTHETIC_KEY_REFERENCE"
    assert {f.name for f in fields(ref)} == {"store", "name"}
    assert c.export_policy(contains_secret_values=False, contains_payloads=False).allowed
    assert not c.export_policy(contains_secret_values=True, contains_payloads=False).allowed
    assert not c.export_policy(contains_secret_values=False, contains_payloads=True).allowed
    with pytest.raises(TypeError):
        replace(configured, credential="synthetic secret")
    with pytest.raises(ValueError):
        c.CredentialReference(c.CredentialStore.ENVIRONMENT, "Bearer synthetic-value")
    for endpoint in ("https://user:synthetic@example.test", "https://example.test?key=synthetic",
                     "https://example.test#synthetic", "file:///local"):
        with pytest.raises(ValueError):
            replace(configured.runtime, endpoint=endpoint)


def component(**changes):
    return replace(c.ComponentDecision(
        "synthetic-component", "bounded-candidate", c.DistributionCategory.B,
        c.Disposition.BUNDLED, True, True, False, "synthetic obligation",
        "synthetic closure/size", "synthetic evidence", "L1", "synthetic claim",
    ), **changes)


def test_distribution_commitment_gate_does_not_infer_clearance():
    assert not c.component_commitment_policy(component()).allowed
    for status in (c.GateStatus.BLOCKED, c.GateStatus.LEGAL_REVIEW_REQUIRED):
        assert not c.component_commitment_policy(component(early_gate=status)).allowed
    approved = component(early_gate=c.GateStatus.PASS)
    assert c.component_commitment_policy(approved).allowed
    for field in ("licence_consequence", "closure_and_size", "evidence_or_unresolved"):
        assert not c.component_commitment_policy(replace(approved, **{field: ""})).allowed
    assert not c.component_commitment_policy(replace(approved, disposition=c.Disposition.DEFERRED)).allowed
    for category in (c.DistributionCategory.C, c.DistributionCategory.E):
        assert not c.component_commitment_policy(replace(approved, category=category)).allowed
        assert c.component_commitment_policy(replace(approved, category=category,
            separate_redistribution_approval=c.RedistributionApproval(
                "synthetic-component", "bounded-candidate", "synthetic licence", "synthetic terms",
                "synthetic runtime", "exact synthetic artifact hash", "synthetic author decision",
            ))).allowed
    assert not c.component_commitment_policy(replace(approved, category=c.DistributionCategory.D)).allowed
    assert c.component_commitment_policy(replace(approved, category=c.DistributionCategory.D,
        disposition=c.Disposition.EXTERNAL, external=True, shipped=False)).allowed


def test_redistribution_approval_requires_complete_matching_identity():
    approval = c.RedistributionApproval("weights", "1", "licence", "terms", "runtime", "hash", "decision")
    with pytest.raises(ValueError):
        replace(approval, artifact_identity="")
    assert not c.component_commitment_policy(component(
        early_gate=c.GateStatus.PASS, category=c.DistributionCategory.E,
        separate_redistribution_approval=approval,
    )).allowed


def test_installed_requirements_are_not_claims_of_delivered_qualification():
    contract = c.InstalledProductContract()
    assert contract.mandatory_interfaces == ("workbench", "python", "native_ipython")
    assert {"developer_checkout", "conda", "repository_tools", "jupyter_ai"} == set(
        contract.forbidden_operational_prerequisites,
    )
    assert {"d1_portable_acceptance", "d2_exact_payload_correspondence",
            "exact_direct_transitive_native_inventory", "state_lifecycle_acceptance"} <= set(
        contract.final_gate_requirements,
    )
    assert fields(contract) == ()  # Requirements carry no fabricated PASS evidence.
