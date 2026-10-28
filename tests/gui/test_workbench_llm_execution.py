"""L4 deterministic fake providers and offscreen Qt; no real-provider qualification."""
import json
import sqlite3
import threading
import time
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import DEFAULT_PERSONA, AssistanceError, AssistanceService
from core.llm.cache import DiskCache
from core.llm.client import CancellationToken, serialized_payload
from core.llm.config import LLMConfig
from core.llm.context import ModelBudget
from core.llm.providers.base import LLMResponse, ProviderDiagnostic, capabilities
from core.llm.rag import EmbeddingRecipe, EvidenceError
from core.llm.state import StateError, StateLocations, StateStore
from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput

pytestmark = pytest.mark.sandbox


class FakeProvider:
    def __init__(self, route, calls):
        self.route_identity, self.calls = route, calls

    def generate(self, **kwargs):
        self.calls.append(("generation", kwargs))
        contexts = json.loads(kwargs["user"])["context"]
        citation = "" if not contexts else " [evidence:" + contexts[-1]["handle"] + "]"
        return LLMResponse('<script>alert(1)</script><img src="https://invalid.test/a">' + citation,
                           kwargs["model"], {})

    def embed(self, **kwargs):
        self.calls.append(("embedding", kwargs))
        return [[1.0, 1.0] for _ in kwargs["texts"]]


def setup(tmp_path, *, persistent=False, remote=False, project=True, factory=None):
    root = tmp_path / "project"
    root.mkdir(exist_ok=True)
    state = StateStore(StateLocations.resolve(user_root=tmp_path / "user",
        project_root=root if project else None, installation_root=tmp_path / "install"))
    runtime = (c.RuntimeIdentity("fake-remote", "1", "https://fixture.invalid", c.Locality.REMOTE,
                                "fixture", remote_tls_verified=True) if remote else
               c.RuntimeIdentity("fake-local", "1", "http://127.0.0.1:8080", c.Locality.LOCAL, "fixture", True))
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
                           runtime, c.ModelIdentity("fixture"), capabilities("local"))
    profile = c.ResolvedProfile("fixture", "1", c.ProfileKind.CLOUD if remote else c.ProfileKind.LOCAL,
        route, replace(route, operation=c.Operation.EMBEDDING, model=c.ModelIdentity("vectors")),
        allow_remote_egress=remote, persistent_payloads=persistent)
    state.put(profile)
    user = state.read(c.StateOwner.USER)
    user["defaults"]["profile"] = "fixture"
    user["privacy"].update(allow_remote=remote, persistent_payloads=persistent)
    state.save(c.StateOwner.USER, user)
    calls = []
    service = AssistanceService(state=state, config=LLMConfig(use_cache=persistent,
        use_embed_cache=persistent, max_retries=0),
        route_factory=factory or (lambda route: FakeProvider(route, calls)))
    return WorkbenchAssistance(service), calls


@pytest.fixture
def qt(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    from gui.pyxcybsim_workbench.app import create_application
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "qt"))
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
        lambda: QSettings(str(tmp_path / "layout.ini"), QSettings.Format.IniFormat))
    return create_application(["l4-test"])


def until(qt, condition, timeout=4):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qt.processEvents()
        if condition():
            return
        time.sleep(0.005)
    raise AssertionError("offscreen operation did not complete")


def widget(adapter):
    from gui.pyxcybsim_workbench.widgets.llm_assist import create_llm_assist_widget
    return create_llm_assist_widget(project_root=adapter.project,
                                    service_factory=lambda root: adapter.service)


def preview(qt, ui):
    ui.prepare_button.click()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.prepared is not None, ui.status.text()
    return ui.prepared


def send(qt, ui):
    ui.send_button.click()
    until(qt, lambda: not ui.property("execution_active"))


def execute(adapter, prepared, *, remote=False):
    auth = adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=remote)
    return adapter.execute(prepared, auth, cancellation=CancellationToken())


@pytest.mark.parametrize("transition", ["construction", "backoff", "response", "hit",
    "staging", "publication", "staging_cleanup_busy", "rag_selected", "rag_evidence"])
def test_l4_r1_selected_source_checkpoints(qt, tmp_path, monkeypatch, transition):
    """Change disk AFTER adapter preflight, at event-controlled L1 transitions."""
    entered, release = threading.Event(), threading.Event()
    armed = False
    generation_calls, lookups, shared_outcomes = [], [], []
    staged_paths = []
    def pause():
        entered.set()
        assert release.wait(5), "test transition was not released"
    class Controlled(FakeProvider):
        def generate(self, **kwargs):
            generation_calls.append(kwargs)
            if armed and transition == "response":
                pause()
            if armed and transition == "backoff":
                raise TimeoutError("retryable fixture")
            return super().generate(**kwargs)
    def factory(route):
        if armed and route.operation is c.Operation.GENERATION and transition in {
                "construction", "rag_selected", "rag_evidence"}:
            pause()
        return Controlled(route, [])
    adapter, _ = setup(tmp_path, persistent=True, factory=factory)
    adapter.service.config = replace(adapter.service.config, max_retries=2, backoff_base_s=.08)
    source = adapter.project / "selected.py"
    source.write_text("x = 1\n", encoding="utf-8")
    inputs = LlmQuestionInput("Explain", target_path=source)
    if transition.startswith("rag_"):
        evidence = adapter.project / "evidence.md"
        evidence.write_text("Explicit RAG evidence", encoding="utf-8")
        inputs = replace(rag_inputs(adapter, evidence), target_path=source)
        documents = adapter.prepare(inputs)
        query = adapter.prepare(inputs, previous=documents, outcome=execute(adapter, documents))
        prepared = adapter.prepare(inputs, previous=query, outcome=execute(adapter, query))
    else:
        prepared = adapter.prepare(inputs)
    if transition == "hit":
        assert execute(adapter, prepared).result.status is c.CompletionStatus.COMPLETED
        generation_calls.clear()
    original_get, original_set, original_complete = DiskCache.get, DiskCache.set, DiskCache.complete_write
    def get(cache, key):
        result = original_get(cache, key)
        if cache.cache_dir.name == "generation":
            lookups.append(result is not None)
            if armed and transition == "hit":
                assert result is not None
                pause()
        return result
    def stage(cache, key, record, **kwargs):
        result = original_set(cache, key, record, **kwargs)
        if cache.cache_dir.name == "generation":
            assert result is not None
            staged_paths.append(cache.path)
            if armed and transition in {"staging", "staging_cleanup_busy"}:
                pause()
        return result
    def publish(cache, write, **kwargs):
        if armed and transition == "publication":
            pause()
        return original_complete(cache, write, **kwargs)
    monkeypatch.setattr(DiskCache, "get", get)
    monkeypatch.setattr(DiskCache, "set", stage)
    monkeypatch.setattr(DiskCache, "complete_write", publish)
    token = CancellationToken()
    original_wait = token._event.wait
    def backoff_wait(timeout=None):
        if armed and not entered.is_set():
            pause()
        return original_wait(timeout)
    if transition == "backoff":
        monkeypatch.setattr(token._event, "wait", backoff_wait)
    original_execute = adapter.service.execute
    def observe(*args, **kwargs):
        outcome = original_execute(*args, **kwargs)
        shared_outcomes.append(outcome)
        return outcome
    monkeypatch.setattr(adapter.service, "execute", observe)
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    results, errors = [], []
    def run():
        try:
            results.append(adapter.execute(prepared, auth, cancellation=token))
        except Exception as exc:
            errors.append(exc)
    armed = True
    thread = threading.Thread(target=run)
    thread.start()
    lock = None
    try:
        assert entered.wait(5)
        changed = evidence if transition == "rag_evidence" else source
        changed.write_text("changed = 2\n", encoding="utf-8")
        if transition == "staging_cleanup_busy":
            lock = sqlite3.connect(staged_paths[0], timeout=0)
            lock.execute("BEGIN IMMEDIATE")
    finally:
        release.set()
        thread.join(5)
        if lock is not None:
            lock.rollback()
            lock.close()
    assert not thread.is_alive()
    rows = []
    for path in adapter.service.state.cache_root(c.StateOwner.PROJECT).rglob("generation/cache.sqlite3"):
        with sqlite3.connect(path) as connection:
            rows.extend(connection.execute("SELECT key,completed FROM records").fetchall())
        cache = DiskCache(path.parents[2])
        for key, completed in rows:
            if not completed:
                assert original_get(cache, key) is None
    completed_count = sum(row[1] for row in rows)
    outcome = shared_outcomes[0]
    print("L4-R1", transition, dict(generation_calls=len(generation_calls),
        route_attempts=len(outcome.result.provenance.attempted), cache_lookups=lookups,
        completed_records=completed_count, pending_records=len(rows) - completed_count,
        shared_status=outcome.result.status.value, workbench_error=bool(errors),
        stale_answer=bool(outcome.result.answer), stale_citations=bool(outcome.result.citations)))
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("execution_consistency_failed",)
    assert not errors and results == [outcome]
    assert len(generation_calls) == (0 if transition in {
        "construction", "hit", "rag_selected", "rag_evidence"} else 1)
    assert lookups == [transition == "hit"]
    assert completed_count == (1 if transition == "hit" else 0)
    if transition == "staging_cleanup_busy":
        assert len(rows) == 1 and rows[0][1] == 0
    assert not outcome.result.answer and not outcome.result.citations
    # Exercise the actual offscreen result renderer, with no provider rerun.
    panel = widget(adapter)
    ui = panel.execution
    ui.prepared = prepared
    ui.start_job("execute", lambda token: outcome)
    until(qt, lambda: not ui.property("execution_active"))
    assert "failed" in ui.status.text().lower()
    assert "<script>" not in ui.result.toPlainText() and "[evidence:" not in ui.result.toPlainText()
    panel.close()


def test_l4_r1_no_selected_artifact_has_no_consistency_callback(tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    from core.llm.client import LLMClient
    original = LLMClient.ask
    callbacks = []
    def ask(client, *args, **kwargs):
        callbacks.append(kwargs.get("consistency_check"))
        return original(client, *args, **kwargs)
    monkeypatch.setattr(LLMClient, "ask", ask)
    prepared = adapter.prepare(LlmQuestionInput("Direct"))
    outcome = execute(adapter, prepared)
    assert callbacks == [None]
    assert outcome.result.status is c.CompletionStatus.COMPLETED and len(calls) == 1


def test_offscreen_direct_exact_preview_no_side_effects(qt, tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    def forbidden(*a, **kw):
        pytest.fail("hidden RAG/network/state write/credential resolution")
    import socket
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr("gui.pyxcybsim_workbench.services.llm_assist_service.collect", forbidden)
    monkeypatch.setattr(StateStore, "save", forbidden)
    adapter.service._credential_resolver = forbidden
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Explain the explicit context")
    ui.context.setPlainText("Units are hours.")
    ui.mode.setCurrentText("advanced")
    p = preview(qt, ui)
    assert calls == []
    assert all(resource.body in p.shared.composition.system for resource in p.shared.composition.prompts)
    assert p.preview.serialized_messages in ui.preview.toPlainText()
    send(qt, ui)
    assert len(calls) == 1 and calls[0][0] == "generation"
    call = calls[0][1]
    payload = dict(system=call["system"], user=call["user"],
        model=call["model"], cache=False, parameters={k: call[k] for k in
        ("max_output_tokens", "temperature", "top_p", "stop_sequences")})
    from core.llm.messages import body, transport_binding
    projection = p.preview.message_projections[0]
    assert projection.mode == "legacy_text" and projection.wire_scope == "adapter_input"
    assert "message_transport" not in call
    assert json.loads(body(p.shared.message_plan, projection, p.shared.message_rules[0])) == {
        key: value for key, value in payload.items() if key != "cache"}
    payload["transport"] = transport_binding(p.shared.message_plan, p.preview.message_projections)
    assert serialized_payload(c.Operation.GENERATION, payload) == p.preview.serialized_messages
    rendered = ui.result.toPlainText()
    assert '<script>alert(1)</script>' in rendered
    assert '"cost": null' in rendered and '"input_tokens": null' in rendered
    assert '"actual": {' in rendered and '"cached": false' in rendered
    assert '"preview_hash": "' + p.preview.preview_hash in rendered
    assert not hasattr(ui.result, "setHtml")
    from PySide6.QtWidgets import QPushButton
    assert not any("apply" in b.text().lower() for b in panel.findChildren(QPushButton))
    panel.close()


@pytest.mark.parametrize("field", ["question", "mode", "profile", "persona", "custom", "target",
                                   "project", "context", "evidence", "budget"])
def test_input_changes_invalidate_preview_and_remote_confirmation(qt, tmp_path, field):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Question")
    preview(qt, ui)
    ui.egress.setChecked(True)
    if field in {"question", "custom", "context"}:
        getattr(ui, field).setPlainText("changed")
    elif field in {"target", "project"}:
        getattr(ui, field).setText(str(tmp_path / "changed"))
    elif field == "evidence":
        ui.sources.setPlainText(str(tmp_path / "evidence.md"))
    elif field == "mode":
        ui.mode.setCurrentText("advanced")
    elif field == "budget":
        ui.output.setValue(555)
    else:
        control = getattr(ui, field)
        control.addItem("changed")
        control.setCurrentText("changed")
    assert ui.prepared is None and not ui.send_button.isEnabled() and not ui.egress.isChecked()
    ui.send()
    assert not calls
    panel.close()


@pytest.mark.parametrize("change", ["source", "profile", "persona", "privacy", "config", "project", "prompt"])
def test_saved_changes_reject_stale_send(tmp_path, change):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "source.py"
    path.write_text("x = 1\n", encoding="utf-8")
    p = adapter.prepare(LlmQuestionInput("Explain", target_path=path))
    auth = adapter.service.authorize(p.shared, explicit_action=True)
    state = adapter.service.state
    if change == "source":
        path.write_text("x = 2\n", encoding="utf-8")
    elif change == "profile":
        profile, _ = state.selected_profile()
        state.put(replace(profile, version="2"))
    elif change == "persona":
        state.put(replace(DEFAULT_PERSONA, system_text="New instructions"))
    elif change == "privacy":
        data = state.read(c.StateOwner.USER)
        data["privacy"]["persistent_payloads"] = True
        state.save(c.StateOwner.USER, data)
    elif change == "config":
        adapter.service.config = replace(adapter.service.config, temperature=0.3)
    elif change == "project":
        loc = state.locations
        adapter.service.state = StateStore(replace(loc, project=None))
    else:
        from core.llm.prompts import PromptCatalog
        adapter.service.catalog = PromptCatalog(resource_root=tmp_path)
    with pytest.raises(AssistanceError):
        adapter.execute(p, auth, cancellation=CancellationToken())
    assert not calls


def test_remote_requires_current_egress_and_cache_requires_current_authorization(qt, tmp_path):
    adapter, calls = setup(tmp_path, persistent=True, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Q")
    p = preview(qt, ui)
    send(qt, ui)
    assert not calls and "Authorization rejected" in ui.status.text()
    p = preview(qt, ui)
    ui.egress.setChecked(True)
    send(qt, ui)
    assert len(calls) == 1
    # Exercise an identical shared snapshot to verify cached route metadata and consent.
    assert execute(adapter, p, remote=True).cached is True
    denied = adapter.execute(p, None, cancellation=CancellationToken())
    assert denied.result.status is c.CompletionStatus.FAILED and denied.cached is None
    ui.question.setPlainText("Q")  # The accepted composer was consumed.
    p2 = preview(qt, ui)
    assert p2.preview.preview_hash != p.preview.preview_hash
    assert not ui.egress.isChecked()
    assert adapter.service.execute(p2.shared,
        adapter.service.authorize(p.shared, explicit_action=True, remote_egress_confirmed=True)).result.status is not c.CompletionStatus.COMPLETED
    panel.close()


def rag_inputs(adapter, path):
    profile, _ = adapter.service.state.selected_profile()
    return LlmQuestionInput("Explain the evidence", rag_requested=True, evidence_paths=(path,),
        recipe=EmbeddingRecipe(2), model_budget=ModelBudget(profile.generation.model, 64000))


def test_rag_stages_are_individually_authorized_and_citations_bounded(tmp_path):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.md"
    path.write_text("# Evidence\n\nBounded explicit evidence.\n\n" + "x" * 5000, encoding="utf-8")
    inputs = rag_inputs(adapter, path)
    documents = adapter.prepare(inputs)
    assert documents.preview.action is c.Action.BUILD_INDEX and not calls
    assert documents.preview.context.omissions
    built = execute(adapter, documents)
    assert built.status is c.CompletionStatus.COMPLETED and built.index is not None
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    assert query.preview.action is c.Action.QUERY_EMBEDDING and len(calls) == 1
    old = adapter.service.authorize(documents.shared, explicit_action=True)
    assert adapter.execute(query, old, cancellation=CancellationToken()).status is c.CompletionStatus.FAILED
    queried = execute(adapter, query)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert len(calls) == 2 and generation.preview.action is c.Action.SEND
    assert generation.shared.bounded_evidence and generation.preview.context.omissions
    assert "aggregate" not in str(generation.preview.diagnostics)
    assert "structural_span_exceeds_chunk_budget" in adapter.preview_text(generation)
    answer = execute(adapter, generation)
    assert answer.result.status is c.CompletionStatus.COMPLETED and answer.result.citations
    assert [kind for kind, _ in calls] == ["embedding", "embedding", "generation"]
    path.write_text("Changed evidence", encoding="utf-8")
    with pytest.raises((EvidenceError, AssistanceError)):
        execute(adapter, generation)
    assert len(calls) == 3


def test_offscreen_rag_requires_three_send_actions(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.md"
    path.write_text("Explicit evidence", encoding="utf-8")
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Q")
    ui.rag.setChecked(True)
    ui.sources.setPlainText(str(path))
    ui.dimension.setValue(2)
    ui.windows.setText('{"fixture": 64000}')
    for number, action in enumerate((c.Action.BUILD_INDEX, c.Action.QUERY_EMBEDDING, c.Action.SEND)):
        assert preview(qt, ui).preview.action is action
        assert len(calls) == number
        send(qt, ui)
        assert len(calls) == number + 1, ui.status.text()
    assert '"citations": [' in ui.result.toPlainText()
    panel.close()


def test_failed_evidence_never_falls_through(tmp_path):
    class Failing(FakeProvider):
        def embed(self, **kwargs):
            raise RuntimeError("private vendor message")
    adapter, calls = setup(tmp_path, factory=lambda r: Failing(r, []))
    path = adapter.project / "evidence.md"
    path.write_text("Evidence", encoding="utf-8")
    inputs = rag_inputs(adapter, path)
    documents = adapter.prepare(inputs)
    outcome = execute(adapter, documents)
    assert outcome.status is c.CompletionStatus.FAILED and outcome.index is None
    with pytest.raises(AssistanceError, match="evidence_stage_not_completed"):
        adapter.prepare(inputs, previous=documents, outcome=outcome)
    assert not calls and "private" not in repr(outcome)


@pytest.mark.parametrize("ending", ["cancel", "replace", "close", "destroy", "timeout"])
def test_blocked_provider_lifecycle_never_applies_late_result(qt, tmp_path, ending):
    entered, release = threading.Event(), threading.Event()
    calls = []
    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            release.wait(5)
            return super().generate(**kwargs)
    adapter, _ = setup(tmp_path, factory=lambda r: Blocking(r, calls))
    if ending == "timeout":
        adapter.service.config = replace(adapter.service.config, timeout_s=0.1)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Q")
    preview(qt, ui)
    ui.send_button.click()
    until(qt, entered.is_set)
    start = time.monotonic()
    try:
        if ending == "cancel":
            ui.cancel_button.click()
        elif ending == "replace":
            ui.cancel()  # Replacement is explicit; typing now edits the next draft.
            ui.question.setPlainText("Replacement")
        elif ending == "close":
            panel.close()
        elif ending == "destroy":
            from PySide6.QtCore import QCoreApplication, QEvent
            panel.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        else:
            until(qt, lambda: not ui.property("execution_active"))
            assert "deadline" in ui.result.toPlainText()
        assert time.monotonic() - start < 2
        release.set()
        for _ in range(10):
            qt.processEvents()
            time.sleep(0.01)
        if ending != "destroy":
            assert "<script>" not in ui.result.toPlainText()
            panel.close()
    finally:
        release.set()


def test_state_scope_export_delete_and_unavailable_storage(tmp_path, monkeypatch):
    adapter, _ = setup(tmp_path, project=False)
    ref = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "FIXTURE_KEY")
    adapter.service.state.put(ref)
    monkeypatch.setenv("FIXTURE_KEY", "secret-value-never-exported")
    export = adapter.service.state.export(c.StateOwner.USER)
    assert "FIXTURE_KEY" in export and "secret-value-never-exported" not in export
    path = tmp_path / "evidence.md"
    path.write_text("Evidence", encoding="utf-8")
    with pytest.raises(AssistanceError, match="explicit_project_required_for_rag"):
        adapter.prepare(rag_inputs(adapter, path))
    assert not (tmp_path / ".pyxcybsim").exists()
    scope = c.DeletionScope(c.StateContract(c.StateOwner.USER, c.StateCategory.CREDENTIAL_REFERENCES),
                            "references:FIXTURE_KEY")
    with pytest.raises(StateError):
        adapter.service.state.delete(scope, confirmed_scope_hash="stale")
    adapter.service.state.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert path.read_text() == "Evidence"
    def denied(*a, **kw):
        raise PermissionError("private path")
    monkeypatch.setattr(StateStore, "_write", denied)
    with pytest.raises(PermissionError):
        adapter.service.state.import_state(c.StateOwner.USER, export)
    adapter.service.state.locations.user.joinpath("settings.json").write_text("broken", encoding="utf-8")
    with pytest.raises(AssistanceError, match="request_state_or_selection_invalid"):
        adapter.prepare(LlmQuestionInput("Q"))


@pytest.mark.parametrize("mode", list(c.Mode))
def test_generated_source_authority_missing_source_and_budget(tmp_path, mode):
    adapter, calls = setup(tmp_path)
    source = adapter.project / "case.experimentspec"
    source.write_text("EXPERIMENT: case", encoding="utf-8")
    target = source.with_suffix(".py")
    target.write_text("# generated runner\n", encoding="utf-8")
    p = adapter.prepare(LlmQuestionInput("Explain", mode=mode, target_path=target))
    assert p.preview.request.target.ownership is c.ArtifactOwnership.GENERATED
    assert p.preview.request.target.source_handle == str(source)
    assert not p.preview.diagnostics
    with pytest.raises(AssistanceError, match="unavailable"):
        adapter.prepare(LlmQuestionInput("Q", target_path=source.with_name("missing.modelspec")))
    with pytest.raises(AssistanceError, match="budget"):
        adapter.prepare(LlmQuestionInput("Q", context_text="x" * 12001))
    assert not calls


@pytest.mark.parametrize("diagnostic", ["provider_sdk_unavailable", "credential_missing", "provider_configuration_invalid"])
def test_missing_optional_provider_is_explicit_safe_result(qt, tmp_path, diagnostic):
    def missing(route):
        raise ProviderDiagnostic(diagnostic)
    adapter, calls = setup(tmp_path, factory=missing)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Q")
    preview(qt, ui)
    send(qt, ui)
    assert diagnostic in ui.result.toPlainText() and not calls
    panel.close()


def test_main_window_lazy_entry_mode_and_close(qt, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    adapter, calls = setup(tmp_path, project=False)
    import gui.pyxcybsim_workbench.services.llm_assist_service as facade
    factories = []
    def factory(project):
        factories.append(project)
        return adapter.service
    monkeypatch.setattr(facade, "create_assistance_service", factory)
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QComboBox

    from gui.pyxcybsim_workbench.main_window import create_main_window
    window = create_main_window(project_root=None)
    selector = window.findChild(QComboBox, "workbench_mode_selector")
    selector.setCurrentText("standard")
    assert not factories and not calls
    window.findChild(QAction, "action_llm_assist").trigger()
    assert factories == [None]  # never the Workbench's ambient CWD
    panel = window._llm_assist_panel
    ui = panel.execution
    ui.question.setPlainText("Q")
    preview(qt, ui)
    selector.setCurrentText("advanced")
    assert ui.prepared is None and ui.mode.currentText() == "advanced"
    preview(qt, ui)
    window.close()
    assert ui.prepared is None and not calls


@pytest.mark.parametrize("ending", ["window", "hide"])
def test_main_window_closure_cancels_blocked_transport(qt, tmp_path, monkeypatch, ending):
    monkeypatch.chdir(tmp_path)
    entered, release = threading.Event(), threading.Event()
    calls = []
    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            release.wait(5)
            return super().generate(**kwargs)
    adapter, _ = setup(tmp_path, factory=lambda r: Blocking(r, calls))
    monkeypatch.setattr("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
                        lambda root: adapter.service)
    from PySide6.QtGui import QAction

    from gui.pyxcybsim_workbench.main_window import create_main_window
    window = create_main_window(project_root=adapter.project)
    window.findChild(QAction, "action_llm_assist").trigger()
    ui = window._llm_assist_panel.execution
    ui.question.setPlainText("Q")
    preview(qt, ui)
    ui.send_button.click()
    until(qt, entered.is_set)
    try:
        start = time.monotonic()
        if ending == "window":
            window.close()
        else:
            window.findChild(QAction, "action_llm_assist").trigger()
        assert time.monotonic() - start < 1
        assert ui.prepared is None and not ui.property("execution_active")
        release.set()
        until(qt, lambda: bool(calls))
        qt.processEvents()
        assert not ui.result.toPlainText()
    finally:
        release.set()
        window.close()


def test_replacement_result_wins_over_late_old_provider(qt, tmp_path):
    entered, release = threading.Event(), threading.Event()
    calls, made = [], []
    class Old(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            release.wait(5)
            return LLMResponse("OLD RESULT", kwargs["model"], {})
    def factory(route):
        provider = Old(route, calls) if not made else FakeProvider(route, calls)
        made.append(provider)
        return provider
    adapter, _ = setup(tmp_path, factory=factory)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Old question")
    preview(qt, ui)
    ui.send_button.click()
    until(qt, entered.is_set)
    try:
        ui.cancel()
        ui.question.setPlainText("New question")
        current = preview(qt, ui)
        send(qt, ui)
        assert current.preview.preview_hash in ui.result.toPlainText()
        release.set()
        for _ in range(10):
            qt.processEvents()
            time.sleep(0.01)
        assert "OLD RESULT" not in ui.result.toPlainText()
        assert current.preview.preview_hash in ui.result.toPlainText()
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("bad", ["unsupported", "oversize", "deleted"])
def test_evidence_errors_explicit_no_generation(tmp_path, bad):
    adapter, calls = setup(tmp_path)
    path = adapter.project / ("source.pdf" if bad == "unsupported" else "source.md")
    path.write_text("x" * (512001 if bad == "oversize" else 10), encoding="utf-8")
    if bad == "deleted":
        path.unlink()
    with pytest.raises(EvidenceError):
        adapter.prepare(rag_inputs(adapter, path))
    assert not calls


def test_state_ui_export_scoped_delete_import_failure(qt, tmp_path, monkeypatch):
    adapter, _ = setup(tmp_path, project=False)
    adapter.service.state.put(replace(DEFAULT_PERSONA, persona_id="custom"))
    panel = widget(adapter)
    ui = panel.execution
    from PySide6.QtWidgets import QMessageBox
    ui.export_state()
    data = json.loads(ui.state_text.toPlainText())
    assert "custom" in data["personas"]
    ui.delete_category.setCurrentText(c.StateCategory.PROFILES_PERSONAS_PRIVACY.value)
    ui.delete_selection.setText("personas:custom")
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.No)
    ui.delete_state()
    assert "custom" in adapter.service.state.read(c.StateOwner.USER)["personas"]
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Yes)
    ui.delete_state()
    assert "custom" not in adapter.service.state.read(c.StateOwner.USER)["personas"]
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    def denied(*args):
        raise StateError("state_storage_unavailable")
    monkeypatch.setattr(adapter.service.state, "save", denied)
    ui.import_state()
    assert "storage unavailable" in ui.status.text()
    ui.state_owner.setCurrentText("project")
    ui.export_state()
    assert "unavailable" in ui.status.text()
    panel.close()
