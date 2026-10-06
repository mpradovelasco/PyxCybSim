"""Complete request budgeting, provenance and evidence-bound generation."""
import json
import sqlite3
import threading
from dataclasses import replace
from pathlib import Path

import pytest
from test_llm_rag import FakeProvider, build, prepared_retrieval, setup_rag

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.context import ModelBudget, check_citations
from core.llm.prompts import ContextBudget, SuppliedContext, compose
from core.llm.rag import ChunkPolicy, EmbeddingRecipe, collect, retrieve

pytestmark = pytest.mark.sandbox


def prepare(service, request, result, *, limit=100_000, context=()):
    return service.prepare(request, evidence=result,
        model_budget=ModelBudget(request.profile.generation.model, limit), context=context)


def assert_consistency_failure(outcome):
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert not outcome.result.answer and not outcome.result.citations
    assert outcome.diagnostics == ("execution_consistency_failed",)


@pytest.mark.parametrize("mutation", ["modify", "delete", "retry"])
def test_r1_inflight_evidence_change_blocks_result_retry_and_cache(tmp_path, mutation):
    service, request, selection, calls, result = prepared_retrieval(tmp_path, persistent=True)
    service.config = replace(service.config, max_retries=2, backoff_base_s=0)
    entered, release = threading.Event(), threading.Event()
    attempts = []
    class Blocked(FakeProvider):
        def generate(self, **kwargs):
            attempts.append(kwargs)
            entered.set()
            assert release.wait(5)
            if mutation == "retry":
                raise TimeoutError("retryable fixture failure")
            return super().generate(**kwargs)
    service._route_factory = lambda route: Blocked(route, calls)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    outcomes = []
    worker = threading.Thread(target=lambda: outcomes.append(service.execute(prepared, auth)))
    source = Path(selection.root) / selection.logical_path
    original = source.read_bytes()
    worker.start()
    try:
        assert entered.wait(5)
        if mutation == "delete":
            source.unlink()
        else:
            source.write_text("changed during generation", encoding="utf-8")
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive()
    assert_consistency_failure(outcomes[0])
    assert len(attempts) == 1
    # Even restoring the authorized bytes must not replay the failed execution.
    source.write_bytes(original)
    service._route_factory = lambda route: FakeProvider(route, calls)
    recovered = service.execute(prepared, auth)
    assert recovered.result.status is c.CompletionStatus.COMPLETED
    assert recovered.cached is False
    assert service.execute(prepared, auth).cached is True


def test_r1_evidence_change_after_failure_before_retry(tmp_path):
    from core.llm.client import CancellationToken
    service, request, selection, calls, result = prepared_retrieval(tmp_path)
    service.config = replace(service.config, max_retries=2, backoff_base_s=.1)
    between, release = threading.Event(), threading.Event()
    attempts, outcomes = [], []
    class Retry(FakeProvider):
        def generate(self, **kwargs):
            attempts.append(kwargs)
            raise TimeoutError("retryable fixture")
    class BackoffEvent(threading.Event):
        def wait(self, timeout=None):
            between.set()  # L1 has received/classified the first failure
            assert release.wait(5)
            return super().wait(0)
    token = CancellationToken()
    token._event = BackoffEvent()
    service._route_factory = lambda route: Retry(route, calls)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    worker = threading.Thread(target=lambda: outcomes.append(service.execute(prepared, auth, cancellation=token)))
    worker.start()
    try:
        assert between.wait(5) and len(attempts) == 1
        (Path(selection.root) / selection.logical_path).write_text("changed between attempts", encoding="utf-8")
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive() and len(attempts) == 1
    assert_consistency_failure(outcomes[0])


@pytest.mark.parametrize("transition", ["lookup", "acceptance"])
def test_r1_source_change_during_cache_lookup_rejects_hit(tmp_path, monkeypatch, transition):
    import core.llm.client as client_module
    from core.llm.cache import DiskCache
    service, request, selection, calls, result = prepared_retrieval(tmp_path, persistent=True)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    assert service.execute(prepared, auth).cached is False
    get = DiskCache.get
    processing_hit = []
    def changed(cache, key):
        hit = get(cache, key)
        if cache.cache_dir.name == "generation":
            assert hit is not None
            processing_hit.append(True)
            if transition == "lookup":
                (Path(selection.root) / selection.logical_path).unlink()
        return hit
    reject_secrets = client_module.reject_secrets
    def checking(value):
        reject_secrets(value)
        if processing_hit and isinstance(value, dict) and "created_at" in value:
            (Path(selection.root) / selection.logical_path).unlink()
    monkeypatch.setattr(DiskCache, "get", changed)
    monkeypatch.setattr(client_module, "reject_secrets", checking)
    assert_consistency_failure(service.execute(prepared, auth))
    assert len(calls) == 3  # two embeddings and the original generation only


@pytest.mark.parametrize("transition", ["staged", "publication", "transaction", "unavailable"])
def test_r1_persistent_cache_never_completes_stale_evidence(tmp_path, monkeypatch, transition):
    from core.llm.cache import DiskCache
    service, request, selection, calls, result = prepared_retrieval(tmp_path, persistent=True)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    source = Path(selection.root) / selection.logical_path
    original = source.read_bytes()
    seen = []
    def change(cache):
        seen.append(cache)
        source.write_text("changed at cache boundary", encoding="utf-8")
    if transition == "staged":
        original_set = DiskCache.set
        def changed_set(cache, *args, **kwargs):
            write = original_set(cache, *args, **kwargs)
            if cache.cache_dir.name == "generation":
                assert write is not None
                change(cache)
            return write
        monkeypatch.setattr(DiskCache, "set", changed_set)
    elif transition in {"publication", "unavailable"}:
        original_complete = DiskCache.complete_write
        def changed_complete(cache, *args, **kwargs):
            change(cache)
            if transition == "unavailable":
                return False
            return original_complete(cache, *args, **kwargs)
        monkeypatch.setattr(DiskCache, "complete_write", changed_complete)
    else:
        original_connect = DiskCache._connect
        class Connection:
            def __init__(self, connection, cache):
                self.connection, self.cache = connection, cache
            def __getattr__(self, name):
                return getattr(self.connection, name)
            def __enter__(self):
                self.connection.__enter__()
                return self
            def __exit__(self, *args):
                return self.connection.__exit__(*args)
            def execute(self, sql, *args):
                value = self.connection.execute(sql, *args)
                if sql.startswith("UPDATE records SET completed=1"):
                    change(self.cache)
                return value
        def connected(cache, **kwargs):
            connection = original_connect(cache, **kwargs)
            return (Connection(connection, cache) if connection is not None
                    and cache.cache_dir.name == "generation" else connection)
        monkeypatch.setattr(DiskCache, "_connect", connected)
    assert_consistency_failure(service.execute(prepared, auth))
    assert seen
    cache = seen[0]
    with sqlite3.connect(cache.path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM records WHERE completed=1").fetchone()[0] == 0
        keys = conn.execute("SELECT key FROM records").fetchall()
    assert all(cache.get(key) is None for (key,) in keys)
    monkeypatch.undo()
    source.write_bytes(original)
    assert service.execute(prepared, auth).cached is False


@pytest.mark.parametrize("suffix,source,posterior", [
    (".tex", "\\section{Kinetics}\nDefinition: amount A with time t.\n\n"
     "Units: A in mg; t in h; k in 1/h.\n\n"
     "\\begin{equation}\nA(t)=A_0 e^{-kt}\n\\end{equation}\n", "\\begin{equation}"),
    (".tex", "\\section{Balances}\nDefinitions: concentration C, volume V.\n\n"
     "Units: C in mg/L, V in L.\n\n"
     "\\begin{align}\nA &= C V\\\\\nC &= A/V\n\\end{align}\n", "\\begin{align}"),
    (".modelspec", "MODEL: fixture\nUNITS:\n time = h\n amount = mg\n"
     "PARAMETERS:\n k = 0.1 1/h\nSTATES:\n A = 0 mg\nDYNAMICS:\n dA = -k*A\n", "DYNAMICS:"),
    (".experimentspec", "EXPERIMENT: fixture\nUNITS:\n time = h\n amount = mg\n"
     "MODEL:\n name = fixture\nTIME:\n start = 0 h\nREGIMENS:\n dose = 10 mg\n", "REGIMENS:"),
], ids=["equation_definitions_units", "align", "modelspec", "experimentspec"])
def test_r1_posterior_only_evidence_renders_separated_context_and_budgets_it(
        tmp_path, suffix, source, posterior):
    service, request, selection, calls = setup_rag(tmp_path)
    selection = replace(selection, logical_path="scientific" + suffix)
    (Path(selection.root) / selection.logical_path).write_text(source, encoding="utf-8")
    corpus = collect((selection,), policy=ChunkPolicy(max_chars=70, overlap_chars=8))
    target = next(ch for ch in corpus.chunks if posterior in ch.text)
    assert target.spans[0].start_line > 1 and target.separated_context
    def vectors(kwargs):
        return [[1., 1.] if text == request.question or posterior in text else [-1., -1.]
                for text in kwargs["texts"]]
    service._route_factory = lambda route: FakeProvider(route, calls, vectors)
    _, _, built = build(service, request, corpus)
    query = service.prepare_query(request, built.index)
    embedded = service.execute_evidence(query, service.authorize(query, explicit_action=True))
    retrieved = retrieve(built.index, embedded.query, k=1)
    assert retrieved.hits[0].chunk == target
    prepared = prepare(service, request, retrieved)
    payload = json.loads(prepared.preview.serialized_messages)
    supplied = json.loads(payload["user"])["context"]
    assert len(supplied) == 1 and supplied[0]["text"] == target.text
    locator = json.loads(supplied[0]["locator"])[0]
    assert locator["preceding_context_not_in_chunk"] == [
        {"start_line": a, "end_line": b} for a, b in target.separated_context]
    assert locator["sections"] == [dict(start_line=s.start_line, end_line=s.end_line, section=s.section)
                                   for s in target.spans]
    assert any(s["section"] for s in locator["sections"])
    expected = len(payload["system"].encode()) + len(payload["user"].encode()) + 256
    assert prepared.preview.token_estimate == expected
    exact = prepare(service, request, retrieved, limit=expected + request.max_output_tokens)
    with pytest.raises(AssistanceError, match="no_retrieved_evidence_fits"):
        prepare(service, request, retrieved, limit=expected + request.max_output_tokens - 1)
    out = service.execute(exact, service.authorize(exact, explicit_action=True))
    assert out.result.status is c.CompletionStatus.COMPLETED
    assert calls[-1]["user"] == payload["user"]


def test_r1_whole_structural_context_overlap_is_retained_when_it_fits(tmp_path):
    service, request, selection, _ = setup_rag(tmp_path)
    source = "Intro " + "x" * 40 + "\n\nUnits: mg\n\n$$\nA=1\n$$\n"
    (Path(selection.root) / selection.logical_path).write_text(source, encoding="utf-8")
    corpus = collect((selection,), policy=ChunkPolicy(max_chars=64, overlap_chars=20))
    posterior = next(ch for ch in corpus.chunks if "A=1" in ch.text)
    assert "Units: mg" in posterior.text
    assert posterior.separated_context  # earlier intro remains explicitly located


def test_complete_aggregate_budget_preserves_mandatory_bodies_and_exact_payload(tmp_path):
    service, request, selection, calls, result = prepared_retrieval(tmp_path)
    request = replace(request, custom_system="Use SI units and explain.", context_handles=("history", "source"))
    context = (SuppliedContext("history", "Earlier explicit question and answer", role="history"),
               SuppliedContext("source", "Explicit supplied context"))
    prepared = prepare(service, request, result, context=context)
    bounded = prepared.bounded_evidence
    assert bounded.estimated_input_tokens + bounded.output_allowance <= bounded.model_budget.context_window
    assert bounded.output_allowance == request.max_output_tokens
    assert prepared.preview.token_estimate == bounded.estimated_input_tokens
    assert all(p.body in prepared.composition.system for p in prepared.composition.prompts)
    assert request.custom_system in prepared.composition.system
    assert context[0].text in prepared.composition.user
    assert len(calls) == 2  # generation preview does not embed again
    auth = service.authorize(prepared, explicit_action=True)
    answer = service.execute(prepared, auth)
    assert answer.result.status is c.CompletionStatus.COMPLETED
    assert answer.result.citations
    assert answer.diagnostics == ("unknown_or_unsupplied_evidence_citation",)
    assert not answer.result.scientific_validation_granted and answer.result.validation == ()
    sent = json.loads(prepared.preview.serialized_messages)
    assert calls[-1]["system"] == sent["system"] and calls[-1]["user"] == sent["user"]
    assert set(item["handle"] for item in json.loads(sent["user"])["context"][2:]) <= {
        hit.chunk.chunk_id for hit in result.hits}


def test_mandatory_overflow_is_explicit_and_does_not_truncate(tmp_path):
    service, request, _, calls, result = prepared_retrieval(tmp_path)
    with pytest.raises(AssistanceError, match="mandatory_prompt_and_output"):
        prepare(service, request, result, limit=100)
    with pytest.raises(AssistanceError, match="explicit_matching_model"):
        service.prepare(request, evidence=result, model_budget=ModelBudget(c.ModelIdentity("wrong"), 100000))
    assert len(calls) == 2


def test_each_configured_generation_model_requires_its_own_budget(tmp_path):
    service, request, _, _, result = prepared_retrieval(tmp_path)
    fallback = replace(request.profile.generation, model=c.ModelIdentity("smaller", revision="2"))
    request = replace(request, profile=replace(request.profile, fallback_routes=(fallback,)))
    with pytest.raises(AssistanceError, match="fallback_model_budgets"):
        prepare(service, request, result)
    primary = ModelBudget(request.profile.generation.model, 100000,
        fallback_budgets=(ModelBudget(fallback.model, 100),))
    with pytest.raises(AssistanceError, match="mandatory_prompt_and_output"):
        service.prepare(request, evidence=result, model_budget=primary)
    primary = replace(primary, fallback_budgets=(ModelBudget(fallback.model, 90000),))
    prepared = service.prepare(request, evidence=result, model_budget=primary)
    assert prepared.preview.routes[-1] == fallback
    assert prepared.preview.token_estimate + request.max_output_tokens <= 90000


def test_visible_evidence_omissions_and_unretrieved_citations_rejected(tmp_path):
    service, request, _, calls, result = prepared_retrieval(tmp_path)
    full = prepare(service, request, result)
    # Character admission is also aggregate: reduce item count to one whole hit.
    service.budget = ContextBudget(max_items=1)
    bounded = prepare(service, request, result)
    assert len(bounded.bounded_evidence.groups) == 1
    assert bounded.preview.context.omissions
    assert bounded.preview.context.retrieval_manifest_hash != full.preview.context.retrieval_manifest_hash
    included = bounded.bounded_evidence.groups[0].chunks[0]
    omitted = next(h.chunk for h in result.hits if h.chunk.chunk_id != included.chunk_id)
    citations, diagnostics = check_citations(
        f"[evidence:{included.chunk_id}] [evidence:{omitted.chunk_id}] [evidence:unknown]",
        bounded.bounded_evidence)
    assert [x.handle for x in citations] == [included.chunk_id]
    assert diagnostics == ("unknown_or_unsupplied_evidence_citation",)
    limited = retrieve(result.index, result.query, k=1)
    prepared = prepare(service, request, limited)
    assert len(prepared.preview.context.items) == 1
    other = next(ch for ch in result.index.corpus.chunks if ch.chunk_id != limited.hits[0].chunk.chunk_id)
    assert check_citations(f"[evidence:{other.chunk_id}]", prepared.bounded_evidence)[0] == ()
    assert len(calls) == 2


def test_token_budget_omits_whole_chunks_and_output_allowance_is_counted(tmp_path):
    service, request, _, _, result = prepared_retrieval(tmp_path)
    full = prepare(service, request, result)
    # Fit the highest-ranked group exactly; second group cannot be fragmented.
    service.budget = ContextBudget(max_items=1)
    one = prepare(service, request, result)
    limit = one.preview.token_estimate + request.max_output_tokens
    service.budget = ContextBudget()
    bounded = prepare(service, request, result, limit=limit)
    assert len(bounded.bounded_evidence.groups) == 1
    assert bounded.preview.context.omissions
    assert bounded.composition.system == full.composition.system
    assert all(not item.truncated for item in bounded.preview.context.items)
    assert bounded.preview.token_estimate + request.max_output_tokens <= limit


@pytest.mark.parametrize("mutation", ["source", "deletion", "question", "model", "recipe", "retrieval", "budget"])
def test_evidence_or_budget_change_invalidates_generation_consent(tmp_path, mutation):
    service, request, selection, calls, result = prepared_retrieval(tmp_path)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    if mutation == "source":
        (Path(selection.root) / selection.logical_path).write_text("new revision", encoding="utf-8")
    elif mutation == "deletion":
        (Path(selection.root) / selection.logical_path).unlink()
    elif mutation == "question":
        prepared = replace(prepared, preview=replace(prepared.preview,
            request=replace(prepared.preview.request, question="changed")))
    elif mutation == "model":
        request = replace(request, profile=replace(request.profile,
            embedding=replace(request.profile.embedding, model=c.ModelIdentity("changed"))))
        prepared = replace(prepared, preview=replace(prepared.preview, request=request))
    elif mutation == "recipe":
        changed = replace(result.index, embedding=replace(result.index.embedding,
            recipe=EmbeddingRecipe(2, document_prefix="changed")))
        prepared = replace(prepared, evidence=replace(result, index=changed))
    elif mutation == "retrieval":
        prepared = replace(prepared, evidence=replace(result, hits=tuple(reversed(result.hits))))
    else:
        prepared = replace(prepared, model_budget=replace(prepared.model_budget, context_window=99999))
    outcome = service.execute(prepared, auth)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert len(calls) == 2


def test_evidence_cache_hit_needs_current_authorization(tmp_path, monkeypatch):
    service, request, _, calls, result = prepared_retrieval(tmp_path, persistent=True)
    prepared = prepare(service, request, result)
    auth = service.authorize(prepared, explicit_action=True)
    assert service.execute(prepared, auth).cached is False
    assert service.execute(prepared, auth).cached is True
    from core.llm.cache import DiskCache
    monkeypatch.setattr(DiskCache, "get", lambda *a: pytest.fail("unauthorized cache use"))
    assert service.execute(prepared, None).result.status is c.CompletionStatus.FAILED
    assert len(calls) == 3


def test_same_content_budget_dedup_retains_both_citation_locators(tmp_path):
    service, request, selection, calls = setup_rag(tmp_path)
    root = Path(selection.root)
    (root / "source.md").write_text("Identical evidence.", encoding="utf-8")
    (root / "copy.md").write_text("Identical evidence.", encoding="utf-8")
    corpus = collect((selection, replace(selection, logical_path="copy.md")))
    _, _, result = build(service, request, corpus)
    query = service.prepare_query(request, result.index)
    embedded = service.execute_evidence(query, service.authorize(query, explicit_action=True))
    prepared = prepare(service, request, retrieve(result.index, embedded.query))
    assert len(prepared.bounded_evidence.groups) == 1
    assert len(prepared.preview.context.items) == 2
    assert prepared.composition.user.count("Identical evidence.") == 1
    citations, diagnostics = check_citations(" ".join(f"[evidence:{ch.chunk_id}]" for ch in corpus.chunks),
                                            prepared.bounded_evidence)
    assert len(citations) == 2 and not diagnostics
    assert len({item.locator for item in citations}) == 2


def test_non_rag_question_has_identical_l2_composition_and_no_rag_work(tmp_path, monkeypatch):
    service, request, _, calls = setup_rag(tmp_path)
    request = replace(request, rag_requested=False)
    import core.llm.assistance as assistance
    import core.llm.rag as rag
    def forbidden(*a, **k):
        pytest.fail("ordinary direct question invoked RAG")
    for name in ("extract", "collect", "ensure_fresh", "prepare_embedding", "execute_embedding", "retrieve"):
        monkeypatch.setattr(rag, name, forbidden)
    monkeypatch.setattr(assistance, "bound_evidence", forbidden)
    prepared = service.prepare(request)
    expected = compose(question=request.question, persona=request.persona, custom_system=request.custom_system,
        prompts=service.catalog.select("question", request.intent),
        task_metadata=dict(intent=request.intent.value, mode=request.mode.value, target=None))
    assert prepared.composition == expected and prepared.bounded_evidence is None
    assert prepared.preview.context.retrieval_manifest_hash is None
    assert prepared.preview.token_estimate is None and not calls
    # Use a direct-response fake because the RAG fake above expects evidence.
    from test_llm_rag import FakeProvider

    from core.llm.providers.base import LLMResponse
    class Direct(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(kwargs)
            return LLMResponse("direct", kwargs["model"], {})
        embed = forbidden
    service._route_factory = lambda route: Direct(route, calls)
    out = service.execute(prepared, service.authorize(prepared, explicit_action=True))
    assert out.result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    assert not out.result.citations
