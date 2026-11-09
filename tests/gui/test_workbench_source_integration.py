"""S3 Workbench Sources -> shared Preview/consent/Send, synthetic files only."""
import hashlib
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
from core.llm.providers.base import IncompleteGeneration, LLMResponse
from core.llm.rag import EmbeddingRecipe
from core.llm.source_context import SourceContextSelection, SourceFragment
from gui.pyxcybsim_workbench.services.llm_assist_service import (
    format_assistance_outcome,
    workflow_sections,
)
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
    inputs = replace(source_inputs(adapter), intent=c.Intent.EXPLAIN, target_path=target,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON)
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


@pytest.mark.parametrize("channel", ["target", "attachment"])
def test_s3r1_original_sources_channel_duplicate_rejected(tmp_path, channel):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="# duplicate selected source\n")
    inputs = source_inputs(adapter)
    inputs = (replace(inputs, target_path=path, intent=c.Intent.EXPLAIN,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON) if channel == "target" else
              replace(inputs, attachments=(adapter.attachment(path),)))
    try:
        prepared = adapter.prepare(inputs)
    except AssistanceError as exc:
        assert str(exc) == "source_context_overlap_or_unverifiable_choose_one"
        assert not calls
        return
    # Regression oracle also reproduces the actual duplicate at the fake boundary.
    execute(adapter, prepared)
    entries = json.loads(calls[0][1]["user"])["context"]
    copies = sum(item["text"] == "# duplicate selected source\n" for item in entries)
    pytest.fail(f"Sources + {channel} accepted; fake provider received {copies} copies")


def s3r1_workflow(tmp_path, *, persistent=False, fail=False):
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(("generation", kwargs))
            if fail:
                raise OSError("PRIVATE_VENDOR_BODY_NOT_FOR_AUDIT")
            return LLMResponse(json.dumps(dict(answer="Explanation", candidate=None,
                technical_findings=[], scientific_findings=[], assumptions=[], scientific_questions=[],
                unsupported_claims=[], citations=[])), kwargs["model"], {})
    adapter, _ = setup(tmp_path, persistent=persistent, factory=lambda route: Provider(route, calls))
    write_source(adapter, body="# RAW_CAPTURE_NOT_FOR_AUDIT café\n")
    target = adapter.project / "target.py"
    target.write_text("x = 1\n", encoding="utf-8")
    return adapter, calls, replace(source_inputs(adapter), intent=c.Intent.EXPLAIN, target_path=target,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON)


def test_s3r1_original_workflow_audit_projection(tmp_path):
    adapter, calls, inputs = s3r1_workflow(tmp_path)
    prepared = adapter.prepare(inputs)
    outcome = execute(adapter, prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    assert outcome.assistance.source_transmissions
    details = json.loads(dict(workflow_sections(outcome))["Provenance / diagnostics"])
    assert details.get("source_dispatch") == outcome.assistance.source_dispatch
    assert details.get("source_transmissions"), "Actual Sources evidence missing from workflow Audit"
    formatted = format_assistance_outcome(outcome)
    assert dict(workflow_sections(outcome))["Provenance / diagnostics"] in formatted


@pytest.mark.parametrize("start,end,allowed", [(0, 7, False), (4, 10, False), (7, 15, True)])
def test_s3r1_sources_attachment_ranges_use_common_extents(tmp_path, start, end, allowed):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="#first\n#second\n")
    inputs = source_inputs(adapter, fragments=(SourceFragment("#first\n", 0, 7),))
    attachment = adapter.attachment(path, start=start, end=end)
    inputs = replace(inputs, attachments=(attachment,))
    if not allowed:
        with pytest.raises(AssistanceError, match="^source_context_overlap_or_unverifiable_choose_one$"):
            adapter.prepare(inputs)
        assert not calls
        return
    prepared = adapter.prepare(inputs)
    outcome = execute(adapter, prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    payload = json.loads(calls[0][1]["user"])["context"]
    assert [(x["role"], x["text"]) for x in payload] == [
        ("explicit_attachment", "#second\n"), ("selected_source", "#first\n")]
    assert calls[0][1]["user"] == json.loads(prepared.preview.serialized_messages)["user"]


@pytest.mark.parametrize("channel", ["target", "attachment", "both"])
def test_s3r1_distinct_files_with_identical_text_are_not_duplicates(tmp_path, channel):
    adapter, calls = setup(tmp_path)
    body = "# same saved text\n"
    write_source(adapter, body=body)
    target, attached = adapter.project / "target.py", adapter.project / "attachment.py"
    for path in (target, attached):
        path.write_text(body, encoding="utf-8", newline="")
    inputs = source_inputs(adapter)
    if channel in {"target", "both"}:
        inputs = replace(inputs, target_path=target, intent=c.Intent.EXPLAIN,
            output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    if channel in {"attachment", "both"}:
        inputs = replace(inputs, attachments=(adapter.attachment(attached),))
    prepared = adapter.prepare(inputs)
    execute(adapter, prepared)
    entries = json.loads(calls[0][1]["user"])["context"]
    assert len(calls) == 1 and len(entries) == (3 if channel == "both" else 2)
    assert all(x["text"] == body for x in entries)
    assert len({x["locator"] for x in entries}) == len(entries)
    assert calls[0][1]["user"] == json.loads(prepared.preview.serialized_messages)["user"]


def test_s3r1_identical_text_in_disjoint_ranges_is_preserved(tmp_path):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="#same\n#same\n")
    inputs = source_inputs(adapter, fragments=(SourceFragment("#same\n", 0, 6),))
    prepared = adapter.prepare(replace(inputs, attachments=(adapter.attachment(path, start=6),)))
    execute(adapter, prepared)
    entries = json.loads(calls[0][1]["user"])["context"]
    assert len(entries) == 2 and all(x["text"] == "#same\n" for x in entries)
    assert "chars=6:12" in entries[0]["locator"] and '"start":0' in entries[1]["locator"]
    assert len(calls) == 1


def test_s3r1_notebook_cells_with_identical_text_are_distinct(tmp_path):
    adapter, calls = setup(tmp_path)
    write_source(adapter, "core/saved.ipynb", json.dumps(dict(nbformat=4, metadata={}, cells=[
        dict(id=cell, cell_type="markdown", source="same text") for cell in ("a", "b")])))
    inputs = source_inputs(adapter)
    prepared = adapter.prepare(inputs)
    execute(adapter, prepared)
    entries = json.loads(calls[0][1]["user"])["context"]
    assert [x["text"] for x in entries] == ["same text", "same text"]
    assert [json.loads(x["locator"])["extent"]["cell_id"] for x in entries] == ["a", "b"]
    assert len(calls) == 1


@pytest.mark.parametrize("raw", [b"first\r\nsecond\r\n", b"\xef\xbb\xbffirst\nsecond\n"])
def test_s3r1_incomparable_normalized_and_raw_ranges_fail_conservatively(tmp_path, raw):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter)
    path.write_bytes(raw)
    inputs = source_inputs(adapter, fragments=(SourceFragment("fi", 0, 2),))
    with pytest.raises(AssistanceError, match="^source_context_overlap_or_unverifiable_choose_one$"):
        adapter.prepare(replace(inputs, attachments=(adapter.attachment(path, start=7),)))
    assert not calls


@pytest.mark.parametrize("channel", ["target", "symlink_target", "attachment", "sources", "notebook_json"])
def test_s3r1_aliases_cannot_hide_overlapping_representations(tmp_path, channel):
    adapter, calls = setup(tmp_path)
    notebook = channel == "notebook_json"
    body = (json.dumps(dict(nbformat=4, metadata={}, cells=[
        dict(id="a", cell_type="markdown", source="source cell")])) if notebook else "# same physical file\n")
    path = write_source(adapter, "core/main.ipynb" if notebook else "core/main.py", body)
    alias = (path.with_name("alias.py") if channel == "sources" else
             adapter.project / ("alias.json" if notebook else "alias.py"))
    if channel == "symlink_target":
        alias.symlink_to(path)
    else:
        os.link(path, alias)
    inputs = source_inputs(adapter)
    if channel in {"target", "symlink_target"}:
        inputs = replace(inputs, target_path=alias, intent=c.Intent.EXPLAIN)
    elif channel in {"attachment", "notebook_json"}:
        inputs = replace(inputs, attachments=(adapter.attachment(alias),))
    with pytest.raises(AssistanceError, match="^source_context_overlap_or_unverifiable_choose_one$"):
        adapter.prepare(inputs)
    assert not calls


def test_s3r1_disjoint_extents_through_source_aliases_are_preserved(tmp_path):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="#first\n#second\n")
    os.link(path, path.with_name("alias.py"))
    inputs = source_inputs(adapter)
    first, second = inputs.source_selections
    inputs = replace(inputs, source_selections=(
        replace(first, fragments=(SourceFragment("#first\n", 0, 7),)),
        replace(second, fragments=(SourceFragment("#second\n", 7, 15),))))
    prepared = adapter.prepare(inputs)
    execute(adapter, prepared)
    assert [x["text"] for x in json.loads(calls[0][1]["user"])["context"]] == ["#first\n", "#second\n"]
    assert calls[0][1]["user"] == json.loads(prepared.preview.serialized_messages)["user"]
    assert len(calls) == 1


def test_s3r1_unavailable_file_identity_fails_safely(tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter)
    inputs = replace(source_inputs(adapter), attachments=(adapter.attachment(path),))
    def unavailable(*args):
        raise OSError("PRIVATE_STAT_DETAIL")
    monkeypatch.setattr(Path, "samefile", unavailable)
    with pytest.raises(AssistanceError, match="^source_context_overlap_or_unverifiable_choose_one$") as exc:
        adapter.prepare(inputs)
    assert "PRIVATE" not in str(exc.value) and not calls


def test_s3r1_audit_projects_exact_evidence_without_body_or_storage(tmp_path, monkeypatch):
    from core.llm.messages import body
    adapter, calls, inputs = s3r1_workflow(tmp_path)
    prepared = adapter.prepare(inputs)
    outcome = execute(adapter, prepared)
    original = repr(outcome)
    def no_storage(*args, **kwargs):
        pytest.fail("Audit must only project existing evidence")
    monkeypatch.setattr(Path, "open", no_storage)
    monkeypatch.setattr(adapter.service.state, "save", no_storage)
    text = dict(workflow_sections(outcome))["Provenance / diagnostics"]
    audit = json.loads(text)
    formatted = format_assistance_outcome(outcome)
    assert text in formatted and repr(outcome) == original and len(calls) == 1
    row, = audit["source_transmissions"]
    handle, evidence = outcome.assistance.source_transmissions[0]
    assert row["source"] == handle and row["content_identity"] == evidence.content_identity
    assert row["dispatch_id"] == evidence.dispatch_id and row["outcome"] == evidence.outcome
    assert row["payload_hash"] == evidence.payload_hash == hashlib.sha256(body(prepared.shared.message_plan,
        prepared.preview.message_projections[0], prepared.shared.message_rules[0])).hexdigest()
    assert row["preview_hash"] == prepared.preview.preview_hash
    assert row["authorization_hash"] == evidence.authorization_hash
    assert row["route_hash"] == c.contract_hash(evidence.route) and "route" not in row
    fragment, = row["fragments"]
    actual = evidence.fragments[0]
    assert fragment == dict(identity=actual.identity, content_hash=actual.content_hash, start=actual.start,
        end=actual.end, cell_index=actual.cell_index, cell_id=actual.cell_id, cell_kind=actual.cell_kind,
        language=actual.language)
    assert "RAW_CAPTURE_NOT_FOR_AUDIT" not in formatted and "delivery_not_attested" in formatted


@pytest.mark.parametrize("operation", ["uncertain", "cancelled", "cache_hit", "without_sources"])
def test_s3r1_workflow_audit_does_not_invent_transmissions(tmp_path, operation):
    adapter, calls, inputs = s3r1_workflow(tmp_path, persistent=operation == "cache_hit", fail=operation == "uncertain")
    if operation == "without_sources":
        inputs = replace(inputs, source_selections=(), source_observations=(), source_discovery=None)
    prepared = adapter.prepare(inputs)
    token = CancellationToken()
    if operation == "cancelled":
        token.cancel()
    if operation == "cache_hit":
        first = execute(adapter, prepared)
        assert first.assistance.source_transmissions
    outcome = execute(adapter, prepared, cancellation=token)
    audit = json.loads(dict(workflow_sections(outcome))["Provenance / diagnostics"])
    assert audit["source_dispatch"] == outcome.assistance.source_dispatch
    assert audit["source_transmissions"] == [] and not outcome.assistance.source_transmissions
    assert dict(workflow_sections(outcome))["Provenance / diagnostics"] in format_assistance_outcome(outcome)
    assert "PRIVATE_VENDOR_BODY_NOT_FOR_AUDIT" not in format_assistance_outcome(outcome)
    if operation == "uncertain":
        assert audit["source_dispatch"] == "dispatch_unknown" and audit["status"] == "failed"
    elif operation == "cancelled":
        assert audit["source_dispatch"] == "not_dispatched" and audit["status"] == "cancelled" and not calls
    elif operation == "cache_hit":
        assert audit["source_dispatch"] == "cache_reuse_no_new_dispatch" and audit["cached"]
    else:
        assert audit["status"] == "completed" and outcome.result.answer == "Explanation"
        assert audit["preview_hash"] == prepared.preview.preview_hash and not outcome.result.scientific_validation_granted
    assert len(calls) == (0 if operation == "cancelled" else 1)


def test_s3r1_gui_workflow_both_visible_audits_show_existing_evidence(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QPlainTextEdit, QToolButton
    adapter, calls, inputs = s3r1_workflow(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        ui.intent.setCurrentText("Explain")
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        ui.target.setText(str(inputs.target_path))
        ui.question.setPlainText(inputs.question)
        page.set_discovery(inputs.source_discovery)
        page.set_observations(inputs.source_observations)
        page.candidates.item(0).setCheckState(Qt.CheckState.Checked)
        ui.prepare_request()
        until(qt, lambda: not ui.property("execution_active"))
        prepared = ui.prepared
        assert prepared is not None, ui.status.text()
        ui.send()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(calls) == 1 and ui.conversation.turns[-1].status == "completed"
        ui.show_audit_records()
        card = ui._session_cards[-1]
        for toggle in card.findChildren(QToolButton):
            if toggle.isCheckable():
                toggle.setChecked(True)
        texts = [item.toPlainText() for item in card.findChildren(QPlainTextEdit)]
        text = next(item for item in texts if '"source_transmissions"' in item)
        audit = json.loads(text)
        assert text in ui.result.toPlainText()
        row, = audit["source_transmissions"]
        assert row["preview_hash"] == prepared.preview.preview_hash
        assert row["fragments"][0]["content_hash"] == inputs.source_selections[0].fragments[0].content_hash
        assert row["dispatch_id"] and row["payload_hash"] and "delivery_not_attested" in text
        assert "RAW_CAPTURE_NOT_FOR_AUDIT" not in text
    finally:
        panel.close()
        qt.processEvents()
