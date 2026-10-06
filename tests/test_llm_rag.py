"""L3 fake providers, synthetic roots and real bounded source/cache operations."""
import json
import threading
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceService
from core.llm.client import CancellationToken, serialized_payload
from core.llm.config import LLMConfig
from core.llm.providers.base import LLMResponse, capabilities, indexed_vectors
from core.llm.rag import (
    ChunkPolicy,
    EmbeddingRecipe,
    EvidenceError,
    SourceSelection,
    build_rag_index_from_paths,
    collect,
    ensure_fresh,
    extract,
    retrieve,
    validate_index,
)
from core.llm.state import StateLocations, StateStore

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("text", [
    "a = 1; b = 2; c = 3  # same physical line\n",
    "# before\n\na = 1; b = 2\n\n# between\ndef f(): return 1; print('unreachable')\n\n# after\n",
    "if True: a = 1; b = 2\nclass C: x = 1; y = 2\n",
    "@decorate\ndef f(): return 1\n\n# gap\nx = 2; y = 3",
])
def test_r1_python_base_spans_partition_source_once(tmp_path, text):
    path = tmp_path / "source.py"
    path.write_text(text, encoding="utf-8")
    selection = SourceSelection(str(tmp_path), "partition", str(tmp_path), path.name)
    spans = extract(selection)
    assert "".join(s.text for s in spans) == text
    assert spans[0].start_line == 1
    assert spans[-1].end_line == len(text.splitlines())
    assert all(a.end_line + 1 == b.start_line for a, b in pairwise(spans))
    assert extract(selection) == spans


class FakeProvider:
    def __init__(self, route, calls, vectors=None):
        self.route_identity, self.calls, self.vectors = route, calls, vectors

    def embed(self, **kwargs):
        self.calls.append(kwargs)
        return (self.vectors(kwargs) if self.vectors else
                [[1.0, float(i + 1)] for i, _ in enumerate(kwargs["texts"])])

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        contexts = json.loads(kwargs["user"])["context"]
        return LLMResponse("Interpretation [evidence:" + contexts[-1]["handle"] +
                           "] [evidence:invented]", kwargs["model"], {})


def setup_rag(tmp_path, *, persistent=False, project=True, factory=None):
    root = tmp_path / "project"
    root.mkdir(exist_ok=True)
    state = StateStore(StateLocations.resolve(user_root=tmp_path / "user",
        project_root=root if project else None, installation_root=tmp_path / "install"))
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
        c.RuntimeIdentity("fixture", "1", "http://127.0.0.1:8080", c.Locality.LOCAL, "fake", True),
        c.ModelIdentity("fixture", revision="1"), capabilities("local"))
    profile = c.ResolvedProfile("fixture", "1", c.ProfileKind.LOCAL, route,
        replace(route, operation=c.Operation.EMBEDDING, model=c.ModelIdentity("vectors", revision="1")),
        persistent_payloads=persistent)
    state.put(profile)
    user = state.read(c.StateOwner.USER)
    user["defaults"]["profile"] = profile.profile_id
    user["privacy"]["persistent_payloads"] = persistent
    state.save(c.StateOwner.USER, user)
    calls = []
    service = AssistanceService(state=state, config=LLMConfig(use_cache=persistent,
        use_embed_cache=persistent, max_retries=0),
        route_factory=factory or (lambda r: FakeProvider(r, calls)))
    request = service.request("Explain this equation", request_id="rag", rag_requested=True)
    path = root / "source.md"
    path.write_text("# PK\n\nDose in mg and time in h.\n\n$$\nA(t) = A_0 e^{-kt}\n$$\n\n"
                    "```python\nraise RuntimeError('never execute')\n```\n\n# Other\n\nOther evidence.\n", encoding="utf-8")
    selection = SourceSelection(str(root), "fixture", str(root), "source.md")
    return service, request, selection, calls


def build(service, request, corpus, *, recipe=None, persist=False):
    prepared = service.prepare_index(request, corpus, recipe=recipe or EmbeddingRecipe(2),
                                     persist_index_metadata=persist)
    auth = service.authorize(prepared, explicit_action=True)
    outcome = service.execute_evidence(prepared, auth)
    assert outcome.status is c.CompletionStatus.COMPLETED, outcome.diagnostics
    return prepared, auth, outcome


def prepared_retrieval(tmp_path, **kwargs):
    service, request, selection, calls = setup_rag(tmp_path, **kwargs)
    corpus = collect((selection,))
    _, _, result = build(service, request, corpus)
    prepared = service.prepare_query(request, result.index)
    query = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True))
    assert query.status is c.CompletionStatus.COMPLETED, query.diagnostics
    return service, request, selection, calls, retrieve(result.index, query.query, k=50)


def test_explicit_only_and_previews_never_construct_credentials_or_network(tmp_path, monkeypatch):
    service, request, selection, calls = setup_rag(tmp_path)
    (Path(selection.root) / "unselected.md").write_text("not selected", encoding="utf-8")
    def forbidden(*a, **k):
        pytest.fail("ambient provider/network/credential activity")
    import socket
    monkeypatch.setattr(socket, "create_connection", forbidden)
    service._route_factory = service._credential_resolver = forbidden
    corpus = collect((selection,))
    assert len(corpus.sources) == 1
    assert all("not selected" not in ch.text for ch in corpus.chunks)
    service.prepare_index(request, corpus, recipe=EmbeddingRecipe(2))
    assert not calls
    with pytest.raises(EvidenceError, match="bounded_explicit"):
        collect(())
    with pytest.raises(EvidenceError, match="legacy_rag"):
        build_rag_index_from_paths(None, (Path(selection.root),))


@pytest.mark.parametrize("suffix,text", [
    (".md", "# Header\n\n$$\nx = \\alpha \\; mg/L\n$$\n\n```py\nx=1\n\ny=2\n```\n"),
    (".tex", "\\section{Dose}\n\\begin{equation}\nx = \\alpha\n\\end{equation}\n"),
    (".py", "# source\n@decorator\ndef f():\n    raise RuntimeError('do not run')\n\nx = 2\n"),
    (".modelspec", "MODEL: fixture\nUNITS:\n time = h\nSTATES:\n A = 0 mg\n"),
    (".experimentspec", "EXPERIMENT: fixture\nTIME:\n start = 0 h\nREGIMENS:\n dose = 10 mg\n"),
    (".txt", "Inventory\n\nExplicit project document.\n"),
    (".json", '{"a": [1, 2], "units": "mg/L"}\n'),
    (".csv", 'name,unit\n"A\nB",mg\n'),
    (".tsv", "name\tunit\nA\tmg\n"),
])
def test_deterministic_lossless_extraction_and_chunks(tmp_path, suffix, text):
    path = tmp_path / ("source" + suffix)
    path.write_bytes(text.encode("utf-8"))
    selection = SourceSelection(str(tmp_path), "collection", str(tmp_path), path.name, True)
    spans = extract(selection)
    assert "".join(s.text for s in spans) == text
    assert spans == extract(selection)
    assert spans[0].start_line == 1 and spans[-1].end_line == len(text.splitlines())
    corpus = collect((selection,))
    assert corpus == collect((selection,))
    assert all(ch.chunk_id == other.chunk_id for ch, other in zip(corpus.chunks, collect((selection,)).chunks, strict=True))
    if suffix == ".md":
        assert any("x=1\n\ny=2" in span.text for span in spans)


def test_raw_normalized_hashes_and_two_physical_sources_preserved(tmp_path):
    service, request, selection, calls = setup_rag(tmp_path)
    root = Path(selection.root)
    text = "# Same\n\nSame scientific text.\n"
    (root / "source.md").write_bytes(text.encode())
    (root / "copy.md").write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode())
    corpus = collect((selection, replace(selection, logical_path="copy.md")))
    a, b = corpus.sources
    assert a.source_id != b.source_id and a.raw_hash != b.raw_hash
    assert a.normalized_hash == b.normalized_hash
    assert b.losses == ("utf8_bom_removed", "line_endings_normalized")
    assert corpus.chunks[0].chunk_id != corpus.chunks[1].chunk_id
    _, _, result = build(service, request, corpus)
    assert len(calls[0]["texts"]) == 1  # shared work, not merged provenance
    assert len(result.index.vectors) == len(corpus.chunks) == 2


@pytest.mark.parametrize("mutation", ["changed", "deleted", "moved", "newline", "extractor", "chunker"])
def test_stale_corpus_and_index_rejected(tmp_path, mutation, monkeypatch):
    service, request, selection, _ = setup_rag(tmp_path)
    corpus = collect((selection,))
    _, _, outcome = build(service, request, corpus)
    path = Path(selection.root) / selection.logical_path
    if mutation == "changed":
        path.write_text("Changed", encoding="utf-8")
    elif mutation == "deleted":
        path.unlink()
    elif mutation == "moved":
        path.rename(path.with_name("moved.md"))
    elif mutation == "newline":
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    else:
        import core.llm.rag as rag
        monkeypatch.setattr(rag, mutation.upper(), "changed-version")
    with pytest.raises(EvidenceError):
        ensure_fresh(corpus)
    with pytest.raises(EvidenceError):
        validate_index(outcome.index)


@pytest.mark.parametrize("name,raw,approved", [("p.pdf", b"%PDF", True), ("p.md", b"a\x00b", False),
    ("p.md", b"\xff", False), ("p.txt", b"not approved", False), ("p.md", b"x" * 512001, False)],
    ids=["pdf", "binary", "encoding", "unapproved", "oversize"])
def test_unsupported_and_bounded_sources_fail_explicitly(tmp_path, name, raw, approved):
    (tmp_path / name).write_bytes(raw)
    with pytest.raises(EvidenceError):
        extract(SourceSelection(str(tmp_path), "x", str(tmp_path), name, approved))


def test_scope_and_symlink_resolution_without_harvesting(tmp_path, monkeypatch):
    service, request, selected, _ = setup_rag(tmp_path)
    with pytest.raises(EvidenceError):
        extract(replace(selected, logical_path="../outside.md"))
    path = Path(selected.root) / selected.logical_path
    original = Path.resolve
    outside = tmp_path / "outside.md"
    outside.write_text("outside", encoding="utf-8")
    # Portable simulation of a linked file escaping its explicitly granted root.
    monkeypatch.setattr(Path, "resolve", lambda p, **k: outside if p == path else original(p, **k))
    with pytest.raises(EvidenceError, match="scope_escape"):
        extract(selected)


def test_structural_oversize_omits_whole_equation_and_code(tmp_path):
    path = tmp_path / "x.md"
    equation = "$$\n" + "A = " + "a" * 100 + "\n$$\n"
    code = "```py\n" + "x" * 100 + "\n```\n"
    path.write_text("# Title\n\n" + equation + "\n" + code + "\nEnd.\n", encoding="utf-8")
    corpus = collect((SourceSelection(str(tmp_path), "x", str(tmp_path), "x.md"),),
                     policy=ChunkPolicy(64, 16))
    assert len(corpus.omissions) == 2
    assert all(o.reason == "structural_span_exceeds_chunk_budget" for o in corpus.omissions)
    assert all("a" * 30 not in ch.text and "x" * 30 not in ch.text for ch in corpus.chunks)
    assert all(len(ch.text) <= 64 for ch in corpus.chunks)


def test_document_query_role_prefix_payload_and_current_cache_authorization(tmp_path, monkeypatch):
    service, request, selected, calls = setup_rag(tmp_path, persistent=True)
    recipe = EmbeddingRecipe(2, "search_document: ", "search_query: ")
    corpus = collect((selected,))
    prepared, auth, result = build(service, request, corpus, recipe=recipe)
    payload = json.loads(prepared.preview.serialized_messages)
    assert payload["texts"] == calls[0]["texts"]
    assert all(t.startswith("search_document: ") for t in payload["texts"])
    assert prepared.preview.serialized_messages == serialized_payload(c.Operation.EMBEDDING,
        {k: v for k, v in payload.items() if k != "operation"})
    assert service.execute_evidence(prepared, auth).cached is True
    query = service.prepare_query(request, result.index)
    assert query.preview.action is c.Action.QUERY_EMBEDDING
    assert json.loads(query.preview.serialized_messages)["texts"] == ["search_query: " + request.question]
    assert service.execute_evidence(query, auth).status is c.CompletionStatus.FAILED
    out = service.execute_evidence(query, service.authorize(query, explicit_action=True))
    assert out.query.embedding.role == "query" and result.index.embedding.role == "document"
    assert len(retrieve(result.index, out.query).hits) > 0
    from core.llm.cache import DiskCache
    monkeypatch.setattr(DiskCache, "get", lambda *a: pytest.fail("unauthorized cache lookup"))
    assert service.execute_evidence(prepared, None).status is c.CompletionStatus.FAILED


@pytest.mark.parametrize("vectors", [[], [[1.0]], [[1.0, 2.0]], [[1.0, 2.0]] * 3,
    [[1.0, float("nan")]] * 2, [[float("inf"), 1.0]] * 2, [[], []], [[1.0, 2.0], [1.0]],
    [[True, 1.0]] * 2, [[0.0, 0.0]] * 2])
def test_incomplete_invalid_embeddings_never_publish_index(tmp_path, vectors):
    calls = []
    service, request, selected, _ = setup_rag(tmp_path, persistent=True,
        factory=lambda r: FakeProvider(r, calls, lambda _: vectors))
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2),
                                     persist_index_metadata=True)
    result = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True))
    assert result.status is c.CompletionStatus.FAILED and result.index is None
    from core.llm.cache import DiskCache
    cache = DiskCache(service.state.cache_root(c.StateOwner.PROJECT), scope="index")
    assert not cache.path.exists()


def test_index_order_is_exact_and_provider_indexes_are_not_silently_paired(tmp_path):
    calls = []
    def vectors(kwargs):
        return indexed_vectors([dict(index=i, embedding=[float(i + 1), 1.0])
                                for i in reversed(range(len(kwargs["texts"])))], len(kwargs["texts"]))
    service, request, selected, _ = setup_rag(tmp_path, factory=lambda r: FakeProvider(r, calls, vectors))
    _, _, result = build(service, request, collect((selected,)))
    assert result.index.vectors == ((1.0, 1.0), (2.0, 1.0))
    with pytest.raises(EvidenceError):
        validate_index(replace(result.index, vectors=tuple(reversed(result.index.vectors))))
    for items in ([dict(index=0, embedding=[1.0, 2.0])] * 2,
                  [dict(index=2, embedding=[1.0, 2.0]), dict(index=0, embedding=[1.0, 2.0])]):
        with pytest.raises(ValueError):
            indexed_vectors(items, 2)


def test_cosine_scores_ranks_and_source_provenance(tmp_path):
    calls = []
    def vectors(kwargs):
        return ([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]]
                if len(kwargs["texts"]) == 3 else [[1.0, 0.0]])
    service, request, selected, _ = setup_rag(tmp_path,
        factory=lambda route: FakeProvider(route, calls, vectors))
    selections = []
    for name in ("a.md", "b.md", "c.md"):
        (Path(selected.root) / name).write_text(name, encoding="utf-8")
        selections.append(replace(selected, logical_path=name))
    _, _, result = build(service, request, collect(tuple(selections)))
    prepared = service.prepare_query(request, result.index)
    query = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True))
    hits = retrieve(result.index, query.query, k=3)
    assert [h.score for h in hits.hits] == [1.0, 0.0, -1.0]
    assert [h.rank for h in hits.hits] == [1, 2, 3]
    assert [h.chunk.locator for h in hits.hits] == ["a.md:L1-L1", "b.md:L1-L1", "c.md:L1-L1"]
    assert hits.method == "cosine-v1" and hits.freshness == "checked"
    assert hits.retrieved_at >= hits.index.created_at > 0
    assert all(h.chunk.source.raw_hash and h.chunk.source.source_id for h in hits.hits)


@pytest.mark.parametrize("changed", ["route", "model", "revision", "preprocessing", "dimension", "normalization"])
def test_query_index_compatibility_is_checked_before_scoring(tmp_path, changed):
    service, request, _, _, result = prepared_retrieval(tmp_path)
    query = result.query
    if changed in {"route", "model", "revision"}:
        route = query.embedding.route
        route = (replace(route, provider=replace(route.provider, version="changed")) if changed == "route" else
                 replace(route, model=replace(route.model, **{("requested" if changed == "model" else "revision"): "changed"})))
        query = replace(query, embedding=replace(query.embedding, route=route))
    elif changed == "dimension":
        query = replace(query, embedding=replace(query.embedding, recipe=EmbeddingRecipe(3)))
    else:
        with pytest.raises(EvidenceError):
            replace(query.embedding.recipe, **{changed: "unsupported"})
        return
    with pytest.raises(EvidenceError, match="incompatible"):
        retrieve(result.index, query)


def test_no_project_readonly_state_and_scoped_index_metadata(tmp_path, monkeypatch):
    service, request, selected, calls = setup_rag(tmp_path, project=False)
    with pytest.raises(EvidenceError, match="explicit_project"):
        service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2))
    assert not calls
    service, request, selected, calls = setup_rag(tmp_path, persistent=True)
    before = service.state.export(c.StateOwner.USER)
    prepared, auth, outcome = build(service, request, collect((selected,)), persist=True)
    from core.llm.cache import DiskCache
    store = DiskCache(service.state.cache_root(c.StateOwner.PROJECT), scope="index")
    record = store.get(outcome.index.identity)
    assert record and "Dose in mg" not in record.text and "vectors" not in record.text
    descriptor = c.StateContract(c.StateOwner.PROJECT, c.StateCategory.CACHE_INDEX)
    scope = c.DeletionScope(descriptor, "index", request.project)
    service.state.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert store.get(outcome.index.identity) is None
    ensure_fresh(outcome.index.corpus)
    assert service.state.export(c.StateOwner.USER) == before
    original = DiskCache._connect
    def readonly(cache, **kwargs):
        if cache.cache_dir.name == "index":
            raise PermissionError("private OS details")
        return original(cache, **kwargs)
    monkeypatch.setattr(DiskCache, "_connect", readonly)
    result = service.execute_evidence(prepared, auth)
    assert result.status is c.CompletionStatus.COMPLETED
    assert result.diagnostics == ("cache_storage_unavailable",)
    assert service.state.export(c.StateOwner.USER) == before
    assert not (tmp_path / "install").exists()


def test_changed_source_state_or_payload_blocks_before_embedding(tmp_path):
    service, request, selected, calls = setup_rag(tmp_path)
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2))
    auth = service.authorize(prepared, explicit_action=True)
    forged = replace(prepared, preview=replace(prepared.preview, serialized_messages="changed"))
    assert service.execute_evidence(forged, auth).status is c.CompletionStatus.FAILED
    path = Path(selected.root) / selected.logical_path
    path.write_text("changed", encoding="utf-8")
    assert service.execute_evidence(prepared, auth).status is c.CompletionStatus.FAILED
    assert not calls


def test_remote_embeddings_require_separate_confirmed_egress(tmp_path):
    service, request, selected, calls = setup_rag(tmp_path)
    route = replace(request.profile.embedding, runtime=c.RuntimeIdentity("fixture", "1", "https://fixture.test",
        c.Locality.REMOTE, "synthetic trust", False, True))
    profile = replace(request.profile, kind=c.ProfileKind.HYBRID, embedding=route, allow_remote_egress=True)
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, user)
    request = replace(request, profile=profile)
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2))
    with pytest.raises(ValueError, match="authorization_rejected"):
        service.authorize(prepared, explicit_action=True)
    assert not calls
    result = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True))
    assert result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    user["privacy"]["allow_remote"] = False
    service.state.save(c.StateOwner.USER, user)
    result = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True))
    assert result.status is c.CompletionStatus.FAILED and len(calls) == 1


def test_embedding_cancellation_and_late_result_have_no_index(tmp_path):
    entered, release, done = threading.Event(), threading.Event(), threading.Event()
    class Blocking(FakeProvider):
        def embed(self, **kwargs):
            entered.set()
            try:
                assert release.wait(5)
                return super().embed(**kwargs)
            finally:
                done.set()
    service, request, selected, _ = setup_rag(tmp_path, persistent=True,
        factory=lambda r: Blocking(r, []))
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2), persist_index_metadata=True)
    auth = service.authorize(prepared, explicit_action=True)
    token, results = CancellationToken(), []
    thread = threading.Thread(target=lambda: results.append(service.execute_evidence(prepared, auth, cancellation=token)))
    thread.start()
    try:
        assert entered.wait(2)
        token.cancel()
        thread.join(2)
        assert not thread.is_alive()
        assert results[0].status is c.CompletionStatus.CANCELLED and results[0].index is None
        release.set()
        assert done.wait(2)
        assert not list(service.state.cache_root(c.StateOwner.PROJECT).glob("llm-v4/index/*.sqlite3"))
    finally:
        release.set()
        thread.join(5)


def test_sanitized_provider_failure_and_no_fabricated_usage(tmp_path):
    class Bad(FakeProvider):
        def embed(self, **kwargs):
            raise RuntimeError("private provider payload")
    service, request, selected, _ = setup_rag(tmp_path, factory=lambda r: Bad(r, []))
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2))
    outcome = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True))
    assert outcome.diagnostics == ("provider_failure",)
    assert outcome.usage.cost is outcome.usage.input_tokens is None
    assert outcome.usage.attempt_seconds is not None
    assert "private" not in repr(outcome) and len(outcome.provenance.attempted) == 1


def test_source_change_during_embedding_cannot_publish_index(tmp_path):
    service, request, selected, calls = setup_rag(tmp_path, persistent=True)
    path = Path(selected.root) / selected.logical_path
    class ChangesSource(FakeProvider):
        def embed(self, **kwargs):
            path.write_text("changed during provider call", encoding="utf-8")
            return super().embed(**kwargs)
    service._route_factory = lambda r: ChangesSource(r, calls)
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2), persist_index_metadata=True)
    result = service.execute_evidence(prepared, service.authorize(prepared, explicit_action=True))
    assert result.status is c.CompletionStatus.FAILED and result.index is None
    assert result.diagnostics == ("stale_evidence_rebuild_required",)
    assert not list(service.state.cache_root(c.StateOwner.PROJECT).glob("llm-v4/index/*.sqlite3"))


def test_index_postcommit_cancel_remains_pending_under_cleanup_contention(tmp_path, monkeypatch):
    import sqlite3

    from core.llm.cache import DiskCache
    service, request, selected, _ = setup_rag(tmp_path, persistent=True)
    prepared = service.prepare_index(request, collect((selected,)), recipe=EmbeddingRecipe(2), persist_index_metadata=True)
    auth = service.authorize(prepared, explicit_action=True)
    token, lockers = CancellationToken(), []
    original = DiskCache._connect
    class Connection:
        def __init__(self, conn, path):
            self.conn, self.path = conn, path
        def __getattr__(self, name):
            return getattr(self.conn, name)
        def commit(self):
            self.conn.commit()
            locker = sqlite3.connect(self.path, timeout=0)
            locker.execute("BEGIN IMMEDIATE")
            lockers.append(locker)
            token.cancel()
    def connect(cache, **kwargs):
        connection = original(cache, **kwargs)
        if cache.cache_dir.name == "index" and kwargs.get("create"):
            return Connection(connection, cache.path)
        return connection
    monkeypatch.setattr(DiskCache, "_connect", connect)
    try:
        result = service.execute_evidence(prepared, auth, cancellation=token)
        assert result.status is c.CompletionStatus.CANCELLED and result.index is None
        store = DiskCache(service.state.cache_root(c.StateOwner.PROJECT), scope="index")
        with sqlite3.connect(store.path) as db:
            rows = db.execute("SELECT key,completed FROM records").fetchall()
        assert rows and all(completed == 0 for _, completed in rows)
        assert all(store.get(key) is None for key, _ in rows)
    finally:
        for locker in lockers:
            locker.rollback()
            locker.close()


def test_document_query_tasks_use_actual_gemini_route_manifest_with_fake_provider(tmp_path):
    service, request, selected, calls = setup_rag(tmp_path)
    embedding = replace(request.profile.embedding,
        provider=c.ProviderIdentity("gemini", "1", "generateContent"),
        runtime=c.RuntimeIdentity("gemini", None, "https://generativelanguage.googleapis.com",
                                  c.Locality.REMOTE, "fixture", False, True))
    request = replace(request, profile=replace(request.profile, kind=c.ProfileKind.HYBRID,
                                               embedding=embedding, allow_remote_egress=True))
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, user)
    recipe = EmbeddingRecipe(2, document_task="RETRIEVAL_DOCUMENT", query_task="RETRIEVAL_QUERY")
    prepared = service.prepare_index(request, collect((selected,)), recipe=recipe)
    consent = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
    result = service.execute_evidence(prepared, consent)
    assert result.status is c.CompletionStatus.COMPLETED
    query = service.prepare_query(request, result.index)
    result_query = service.execute_evidence(query,
        service.authorize(query, explicit_action=True, remote_egress_confirmed=True))
    assert result_query.status is c.CompletionStatus.COMPLETED
    assert [call["task_type"] for call in calls] == ["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


def test_oversize_and_unclosed_protected_blocks_and_sensitive_sources(tmp_path):
    path = tmp_path / "x.md"
    selection = SourceSelection(str(tmp_path), "fixture", str(tmp_path), "x.md")
    path.write_text("    x = 1\n\n    y = 2\n", encoding="utf-8")
    spans = extract(selection)
    assert len(spans) == 1 and spans[0].kind == "code"
    for text in ("```py\nx=1\n", "$$\nx=1\n", "api_key=private_value"):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(EvidenceError) as error:
            extract(selection)
        assert "private_value" not in str(error.value)


def test_changed_user_state_after_preview_never_uses_embedding_cache(tmp_path, monkeypatch):
    service, request, selected, calls = setup_rag(tmp_path, persistent=True)
    prepared, auth, _ = build(service, request, collect((selected,)))
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["persistent_payloads"] = False
    service.state.save(c.StateOwner.USER, user)
    from core.llm.cache import DiskCache
    monkeypatch.setattr(DiskCache, "get", lambda *a: pytest.fail("stale consent cache lookup"))
    result = service.execute_evidence(prepared, auth)
    assert result.status is c.CompletionStatus.FAILED and len(calls) == 1
