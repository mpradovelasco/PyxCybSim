"""S3 Workbench Sources -> shared Preview/consent/Send, synthetic files only."""
import json
import os
from dataclasses import replace
from pathlib import Path
from threading import Event

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.cache import DiskCache
from core.llm.client import CancellationToken
from core.llm.providers.base import IncompleteGeneration
from core.llm.rag import EmbeddingRecipe
from core.llm.source_context import SourceContextSelection, SourceFragment
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import (
    FakeProvider,
    setup,
    until,
    widget,
)
from tests.gui.test_workbench_source_context import write_source

pytestmark = pytest.mark.sandbox


@pytest.fixture
def qt(monkeypatch):
    """Offscreen by default; same focused cases can exercise native Windows Qt."""
    platform = os.environ.get("PYXCYBSIM_S3_QT_PLATFORM", "offscreen")
    monkeypatch.setenv("QT_QPA_PLATFORM", platform)
    from gui.pyxcybsim_workbench.app import create_application
    app = create_application(["s3-test"])
    assert app.platformName() == platform
    return app


def source_inputs(adapter, *, fragments=None):
    discovery = adapter.discover_sources()
    observations = adapter.consult_sources(discovery, discovery.candidates)
    selections = tuple(SourceContextSelection(o.fact, o.fact.content.fragments if fragments is None else fragments)
                       for o in observations)
    return LlmQuestionInput("Explain selected sources", source_discovery=discovery,
        source_observations=observations, source_selections=selections)


def execute(adapter, p, *, remote=False, cancellation=None):
    return adapter.execute(p, adapter.service.authorize(p.shared, explicit_action=True,
        remote_egress_confirmed=remote), cancellation=cancellation or CancellationToken())


@pytest.mark.parametrize("change", ["same_stat", "missing", "denied", "scope"])
def test_sources_change_after_preview_fails_safely(tmp_path, monkeypatch, change):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="# first\n")
    inputs = source_inputs(adapter)
    p = adapter.prepare(inputs)
    if change == "same_stat":
        import os
        before = path.stat()
        path.write_text("# other\n", encoding="utf-8", newline="")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    elif change == "missing":
        path.unlink()
    elif change == "denied":
        original = Path.open
        def denied(candidate, *args, **kwargs):
            if candidate == path:
                raise PermissionError("private permission diagnostic")
            return original(candidate, *args, **kwargs)
        monkeypatch.setattr(Path, "open", denied)
    else:
        adapter.service.state.locations = replace(adapter.service.state.locations, project=None)
    with pytest.raises((AssistanceError, ValueError), match="sources|project|scope"):
        execute(adapter, p)
    assert not calls


@pytest.mark.parametrize("boundary", ["construction", "hit", "publication"])
def test_live_sources_checks_at_existing_client_cache_boundaries(tmp_path, monkeypatch, boundary):
    calls = []
    armed = False
    path = None
    def mutate():
        if armed:
            path.write_text("# changed", encoding="utf-8")
    def factory(route):
        if boundary == "construction":
            mutate()
        return FakeProvider(route, calls)
    adapter, _ = setup(tmp_path, persistent=True, factory=factory)
    path = write_source(adapter, body="# before")
    inputs = source_inputs(adapter)
    p = adapter.prepare(inputs)
    if boundary == "hit":
        assert execute(adapter, p).result.status is c.CompletionStatus.COMPLETED
        original = DiskCache.get
        def get(cache, key):
            result = original(cache, key)
            assert result is not None
            mutate()
            return result
        monkeypatch.setattr(DiskCache, "get", get)
    if boundary == "publication":
        original = DiskCache.complete_write
        def publish(cache, *args, **kwargs):
            mutate()
            return original(cache, *args, **kwargs)
        monkeypatch.setattr(DiskCache, "complete_write", publish)
    armed = True
    outcome = execute(adapter, p)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("execution_consistency_failed",)
    assert not outcome.source_transmissions
    assert outcome.source_dispatch == ("dispatch_unknown" if boundary in {"construction", "publication"} else "not_dispatched")
    assert len(calls) == (0 if boundary == "construction" else 1)


def test_remote_read_does_not_grant_generation_send_and_revocation_blocks_cache(tmp_path):
    adapter, calls = setup(tmp_path, persistent=True, remote=True)
    write_source(adapter)
    p = adapter.prepare(source_inputs(adapter))
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        adapter.service.authorize(p.shared, explicit_action=True)
    assert not calls
    assert execute(adapter, p, remote=True).source_transmissions
    assert execute(adapter, p, remote=True).cached and len(calls) == 1
    user = adapter.service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = False
    adapter.service.state.save(c.StateOwner.USER, user)
    with pytest.raises(AssistanceError):
        execute(adapter, p, remote=True)
    assert len(calls) == 1


@pytest.mark.parametrize("boundary", ["hit", "publication"])
def test_revoked_remote_permission_at_cache_boundary_rejects_result(tmp_path, monkeypatch, boundary):
    adapter, calls = setup(tmp_path, persistent=True, remote=True)
    write_source(adapter)
    p = adapter.prepare(source_inputs(adapter))
    if boundary == "hit":
        assert execute(adapter, p, remote=True).source_transmissions
    def revoke():
        user = adapter.service.state.read(c.StateOwner.USER)
        user["privacy"]["allow_remote"] = False
        adapter.service.state.save(c.StateOwner.USER, user)
    if boundary == "hit":
        original = DiskCache.get
        def get(cache, key):
            hit = original(cache, key)
            assert hit is not None
            revoke()
            return hit
        monkeypatch.setattr(DiskCache, "get", get)
    else:
        original = DiskCache.complete_write
        def publish(cache, *args, **kwargs):
            revoke()
            return original(cache, *args, **kwargs)
        monkeypatch.setattr(DiskCache, "complete_write", publish)
    outcome = execute(adapter, p, remote=True)
    assert outcome.result.status is c.CompletionStatus.FAILED and not outcome.result.answer
    assert outcome.diagnostics == ("execution_consistency_failed",) and not outcome.source_transmissions
    assert outcome.source_dispatch == ("not_dispatched" if boundary == "hit" else "dispatch_unknown")
    assert len(calls) == 1


def test_saved_notebook_exact_cells_omissions_and_subset(tmp_path):
    adapter, calls = setup(tmp_path)
    write_source(adapter, "core/saved.ipynb", json.dumps(dict(nbformat=4,
        metadata=dict(language_info=dict(name="python")), cells=[
            dict(id="a", cell_type="markdown", source="α\r\nmarkdown"),
            dict(id="b", cell_type="code", source="x = 1\r\n", outputs=[dict(text="SECRET OUTPUT")]),
            dict(id="c", cell_type="code", source="")])) )
    inputs = source_inputs(adapter)
    p = adapter.prepare(inputs)
    assert [item.text for item in p.shared.composition.entries] == ["α\nmarkdown", "x = 1\n", ""]
    assert "SECRET OUTPUT" not in adapter.preview_text(p)
    assert "notebook_outputs_attachments_and_metadata_omitted" in p.preview.context.omissions[0]
    assert p.preview.context.omissions == p.preview.budget_assessment.omissions
    outcome = execute(adapter, p)
    assert outcome.source_transmissions[0][1].fragments == inputs.source_selections[0].fragments
    assert len(calls) == 1
    subset = replace(inputs.source_selections[0], fragments=(SourceFragment("x = 1", 0, 5, 1, "b", "code", "python"),))
    smaller = adapter.prepare(replace(inputs, source_selections=(subset,)))
    assert [item.text for item in smaller.shared.composition.entries] == ["x = 1"]
    assert "consulted_content_outside_selected_fragments_omitted" in str(smaller.preview.context.omissions)


@pytest.mark.parametrize("remote", [False, True])
def test_embedding_stages_keep_sources_out_and_require_separate_consent(tmp_path, remote):
    adapter, calls = setup(tmp_path, remote=remote)
    write_source(adapter, body="# SOURCE ONLY FOR GENERATION")
    evidence = adapter.project / "evidence.md"
    evidence.write_text("Separate explicit RAG evidence", encoding="utf-8")
    inputs = replace(source_inputs(adapter), rag_requested=True, evidence_paths=(evidence,),
        recipe=EmbeddingRecipe(2, "", "", None, None), model_windows=(("fixture", 100000),))
    index = adapter.prepare(inputs)
    assert index.preview.action is c.Action.BUILD_INDEX and not calls
    assert "SOURCE ONLY FOR GENERATION" not in index.preview.serialized_messages
    assert "held for generation" in adapter.preview_text(index)
    built = execute(adapter, index, remote=remote)
    query = adapter.prepare(inputs, previous=index, outcome=built)
    assert query.preview.action is c.Action.QUERY_EMBEDDING
    if remote:
        with pytest.raises(AssistanceError, match="authorization_rejected"):
            adapter.service.authorize(query.shared, explicit_action=True)
    queried = execute(adapter, query, remote=remote)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert "SOURCE ONLY FOR GENERATION" in generation.preview.serialized_messages
    old_auth = adapter.service.authorize(query.shared, explicit_action=True, remote_egress_confirmed=True)
    blocked = adapter.service.execute(generation.shared, old_auth, consistency_check=lambda: None)
    assert blocked.diagnostics == ("authorization_rejected",)
    assert [kind for kind, _ in calls] == ["embedding", "embedding"]
    sent = execute(adapter, generation, remote=remote)
    assert sent.source_transmissions and [kind for kind, _ in calls][-1] == "generation"


def test_workflow_response_rejection_preserves_source_operation_evidence(tmp_path):
    adapter, calls = setup(tmp_path)
    write_source(adapter)
    target = adapter.project / "target.py"
    target.write_text("x = 1", encoding="utf-8")
    inputs = replace(source_inputs(adapter), intent=c.Intent.EXPLAIN, target_path=target)
    p = adapter.prepare(inputs)
    assert p.shared.sources == inputs.source_selections
    outcome = execute(adapter, p)
    # Fake transport succeeds; its non-workflow answer is rejected independently.
    assert outcome.result.status is c.CompletionStatus.FAILED and len(calls) == 1
    assert outcome.assistance.source_transmissions and "provider_response" in outcome.assistance.source_dispatch
    assert [x["text"] for x in json.loads(calls[0][1]["user"])["context"]
            if x["role"] == "selected_source"] == [inputs.source_selections[0].fragments[0].text]


def test_incomplete_response_has_operation_evidence_without_complete_delivery(tmp_path):
    class Incomplete(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=2), visible_text="")
    calls = []
    adapter, _ = setup(tmp_path, factory=lambda route: Incomplete(route, calls))
    write_source(adapter)
    outcome = execute(adapter, adapter.prepare(source_inputs(adapter)))
    assert outcome.result.status is c.CompletionStatus.INCOMPLETE and len(calls) == 1
    assert outcome.source_transmissions[0][1].outcome is c.CompletionStatus.INCOMPLETE
    assert "delivery_not_attested" in outcome.source_dispatch


def test_sources_ui_preview_selection_invalidation_and_send_history(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter, calls = setup(tmp_path, persistent=True, remote=True)
    write_source(adapter, body="# selected café\r\n")
    write_source(adapter, "core/other.py", "# not selected")
    adapter.service.state.migrate(c.StateOwner.USER, target_version=3)
    adapter.service.state.configure_history(adapter.project, enabled=True)
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        ui.question.setPlainText("Explain")
        ui.navigate(7)
        page.set_discovery(adapter.discover_sources())
        page.candidates.setCurrentRow(0)
        page.candidates.setFocus()
        QTest.keyClick(page.candidates, Qt.Key.Key_Space)
        ui.prepare_request()
        assert ui.prepared is None and not calls
        page.consult.click()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        ui.prepare_request()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is not None, ui.status.text()
        old = ui.prepared
        assert "selected café" in ui.preview.toPlainText() and "# not selected" not in ui.preview.toPlainText()
        ui.confirm_and_send()
        assert ui._consent_prepared is old and not calls
        page.candidates.item(0).setCheckState(Qt.CheckState.Unchecked)
        assert ui.prepared is None and ui._consent_prepared is None
        page.candidates.item(0).setCheckState(Qt.CheckState.Checked)
        ui.prepare_request()
        until(qt, lambda: not ui.property("execution_active"))
        ui.confirm_and_send()
        ui.accept_remote()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(calls) == 1 and "selected café" in calls[0][1]["user"]
        assert "TRANSMITTED: evidenced" in page.details.toPlainText()
        assistant = ui.conversation.turns[-1]
        assert assistant.context_locators and '"representation"' in assistant.context_locators[0]
        saved = adapter.service.state.read_conversation(str(adapter.project), ui.conversation.conversation_id)
        assert saved == ui.conversation
        assert saved.turns[-1].context_hashes == assistant.context_hashes
        ui.clear_session(confirmed=True)
        assert not page.observations and not page.transmissions
    finally:
        panel.close()
        qt.processEvents()


def test_selection_change_during_provider_cancels_without_fabricated_transmission(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import Qt
    entered, release = Event(), Event()
    calls = []
    class Waiting(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(4)
            return super().generate(**kwargs)
    adapter, _ = setup(tmp_path, factory=lambda route: Waiting(route, calls))
    write_source(adapter)
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        ui.question.setPlainText("Explain")
        ui.navigate(7)
        page.set_discovery(adapter.discover_sources())
        page.candidates.item(0).setCheckState(Qt.CheckState.Checked)
        page.set_observations(adapter.consult_sources(page.discovery, page.selections()))
        ui.prepare_request()
        until(qt, lambda: not ui.property("execution_active"))
        ui.send()
        until(qt, entered.is_set)
        page.candidates.item(0).setCheckState(Qt.CheckState.Unchecked)
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert not page.transmissions and ui.prepared is None
        assert "dispatch unknown" in page.dispatch_status
        assert not ui.conversation.turns or ui.conversation.turns[-1].status != "completed"
    finally:
        release.set()
        panel.close()
        qt.processEvents()


def test_identical_bytes_in_distinct_sources_do_not_share_transmission_state(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import Qt
    adapter, calls = setup(tmp_path)
    write_source(adapter, "core/a.py", "# same bytes")
    write_source(adapter, "core/b.py", "# same bytes")
    panel = widget(adapter)
    page = panel.execution.sources_page
    try:
        discovery = adapter.discover_sources()
        observations = adapter.consult_sources(discovery, discovery.candidates)
        inputs = LlmQuestionInput("Explain", source_discovery=discovery,
            source_observations=observations[:1],
            source_selections=(SourceContextSelection(observations[0].fact, observations[0].fact.content.fragments),))
        outcome = execute(adapter, adapter.prepare(inputs))
        page.set_discovery(discovery)
        page.set_observations(observations)
        page.record_outcome(outcome)
        page.candidates.setCurrentRow(0)
        assert "TRANSMITTED: evidenced" in page.details.toPlainText()
        page.candidates.setCurrentRow(1)
        assert "TRANSMITTED: no evidence" in page.details.toPlainText()
        assert page.candidates.item(1).checkState() == Qt.CheckState.Unchecked
        assert len(calls) == 1
    finally:
        panel.close()
        qt.processEvents()
