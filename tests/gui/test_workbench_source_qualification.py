"""S4 acceptance through real acquisition/shared dispatch and the main window.

Synthetic saved sources and fake adapter inputs only; never human acceptance.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.source_context import SourceContextSelection, SourceState
from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import until
from tests.gui.test_workbench_source_integration import execute, qt  # noqa: F401
from tools.agent.rdx3_source_smoke import create_fixture, create_service

pytestmark = pytest.mark.sandbox


def fixture_adapter(tmp_path):
    project = create_fixture(tmp_path)
    return WorkbenchAssistance(create_service(tmp_path, project))


def inputs_for(adapter, relative):
    discovery = adapter.discover_sources()
    selected = next(s for s in discovery.candidates if s.logical_path == relative)
    observations = adapter.consult_sources(discovery, (selected,))
    fact = observations[0].fact
    return LlmQuestionInput("Explain the inert saved source", source_discovery=discovery,
        source_observations=observations, source_selections=(SourceContextSelection(fact, fact.content.fragments),))


@pytest.mark.parametrize("relative,ownership", [
    ("models/source.modelspec", c.ArtifactOwnership.DECLARATIVE),
    ("experiments/run.experimentspec", c.ArtifactOwnership.DECLARATIVE),
    ("core/original.py", c.ArtifactOwnership.UNKNOWN),
    ("models/derived.py", c.ArtifactOwnership.GENERATED),
    ("experiments/saved.ipynb", c.ArtifactOwnership.USER),
    ("core/broken.py", c.ArtifactOwnership.UNKNOWN),
    ("models/invalid.modelspec", c.ArtifactOwnership.DECLARATIVE),
    ("experiments/invalid.experimentspec", c.ArtifactOwnership.DECLARATIVE),
])
def test_s4_every_family_exact_preview_fake_input_audit_and_cache(tmp_path, monkeypatch, relative, ownership):
    adapter = fixture_adapter(tmp_path)
    path = adapter.project / relative
    if "invalid" in relative:
        path.write_text("Invalid readable declaration\n", encoding="utf-8")
    raw_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    # Observe actual rb opens at all preparation/currentness/cache boundaries.
    reads = []
    original = Path.open

    def selected_only(candidate, mode="r", *args, **kwargs):
        if mode == "rb" and candidate.suffix in {".py", ".modelspec", ".experimentspec", ".ipynb"}:
            reads.append(candidate)
            assert candidate == path, "unselected related source acquired"
        return original(candidate, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", selected_only)
    inputs = inputs_for(adapter, relative)
    observation = inputs.source_observations[0]
    assert observation.fact.state is SourceState.CONSULTED
    assert observation.fact.target.ownership is ownership
    assert observation.fact.content.revision.raw_hash == raw_hash
    prepared = adapter.prepare(inputs)
    expected = [f.text for f in observation.fact.content.fragments]
    preview_context = json.loads(json.loads(prepared.preview.serialized_messages)["user"])["context"]
    assert [x["text"] for x in preview_context if x["role"] == "selected_source"] == expected
    assert "RELATED_BODY_S4" not in prepared.preview.serialized_messages
    assert "OMITTED_OUTPUT_S4" not in prepared.preview.serialized_messages
    if "invalid" in relative or "broken" in relative:
        assert "unknown" in str(observation.analysis.limitations)
    if ownership is c.ArtifactOwnership.GENERATED:
        assert observation.fact.target.source_handle == "models/source.modelspec"
        assert "upstream_content_and_freshness_not_established" in str(observation.analysis.relationships)
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        adapter.service.authorize(prepared.shared, explicit_action=True)
    assert not (tmp_path / "fake-inputs").exists()
    outcome = execute(adapter, prepared, remote=True)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    records = list((tmp_path / "fake-inputs").glob("*.json"))
    assert len(records) == 1
    recorded = json.loads(records[0].read_text(encoding="utf-8"))
    assert recorded["arguments"]["user"] == prepared.shared.composition.user
    assert recorded["arguments"]["system"] == prepared.shared.composition.system
    assert recorded["user_sha256"] == hashlib.sha256(prepared.shared.composition.user.encode()).hexdigest()
    evidence = outcome.source_transmissions[0][1]
    assert evidence.fragments == inputs.source_selections[0].fragments
    assert evidence.preview_hash == prepared.preview.preview_hash
    assert evidence.content_identity == observation.fact.content.identity
    reused = execute(adapter, prepared, remote=True)
    assert reused.cached and not reused.source_transmissions
    assert reused.source_dispatch == "cache_reuse_no_new_dispatch"
    assert len(list((tmp_path / "fake-inputs").glob("*.json"))) == 1
    assert reads and set(reads) == {path}


def test_s4_fixture_relaunch_preserves_author_edits(tmp_path):
    project = create_fixture(tmp_path)
    path = project / "core/original.py"
    path.write_text("# Author edit\n", encoding="utf-8")
    create_fixture(tmp_path)
    assert path.read_text(encoding="utf-8") == "# Author edit\n"


def test_s4_main_window_accessible_sources_error_recovery_and_reopen(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    adapter = fixture_adapter(tmp_path)
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda root: adapter.service)
    window = create_workbench_window(project_root=adapter.project)
    window.show()
    try:
        action = window.findChild(QAction, "action_llm_assist")
        assert action.shortcut().toString() == "Ctrl+Alt+A"
        action.trigger()  # Actual lazy main-window entry, no standalone panel construction.
        qt.processEvents()
        panel = window._llm_assist_panel
        ui, page = panel.execution, panel.execution.sources_page
        assert panel.isVisible()
        # The actual More menu must expose Sources, not just a widget class/tab.
        more = ui.more_button.menu()
        source_action = next(a for a in more.actions() if a.text().startswith("Sources"))
        source_action.trigger()
        qt.processEvents()
        assert page.isVisible() and ui.page_title.text() == "Sources"
        description = ui.page_description.text()
        assert "selected results" in description and "read project files" in description
        assert "S2" not in description
        page.discover.click()
        until(qt, lambda: page.discovery is not None and not ui.property("execution_active"))
        row = next(i for i in range(page.candidates.count()) if page.candidates.item(i).data(Qt.ItemDataRole.UserRole).logical_path == "core/original.py")
        page.candidates.setCurrentRow(row)
        page.candidates.setFocus()
        QTest.keyClick(page.candidates, Qt.Key.Key_Space)
        assert len(page.selections()) == 1 and not page.observations
        QTest.keyClick(page.candidates, Qt.Key.Key_Tab)
        assert page.consult.hasFocus()
        QTest.keyClick(page.consult, Qt.Key.Key_Space)
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        assert "State: consulted" in page.details.toPlainText()
        assert any(page.relations.item(i).text().startswith("UNKNOWN:") for i in range(page.relations.count()))
        internal = next(i for i in range(page.relations.count()) if page.relations.item(i).text().startswith("INTERNAL:"))
        page.relations.setCurrentRow(internal)
        page.add_suggestion.click()
        assert len(page.selections()) == 2 and len(page.observations) == 1
        assert "NOT CONSULTED" in page.details.toPlainText()
        # Uncheck the suggested candidate: explicit removal, no acquisition.
        page.candidates.currentItem().setCheckState(Qt.CheckState.Unchecked)
        assert len(page.selections()) == 1
        ui.question.setPlainText("Inspect this saved source")
        ui.prepare_request()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is not None, ui.status.text()
        source = adapter.project / "core/original.py"
        source.rename(source.with_suffix(".unavailable"))
        ui.confirm_and_send()
        ui.accept_remote()
        until(qt, lambda: not ui.property("execution_active"))
        assert not (tmp_path / "fake-inputs").exists()
        assert not ui.property("execution_active")
        ui.cancel()
        ui.navigate(7)
        page.check.click()
        until(qt, lambda: not ui.property("execution_active"))
        page.candidates.setCurrentRow(row)
        assert "UNAVAILABLE" in page.details.toPlainText()
        source.with_suffix(".unavailable").rename(source)
        page.consult.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert "State: consulted" in page.details.toPlainText()
        ui.navigate(0)
        ui.question.setFocus()
        QTest.keyClick(ui.question, Qt.Key.Key_Escape)
        qt.processEvents()
        assert not window._assistant_dock.isVisible()
        action.trigger()
        qt.processEvents()
        assert window._llm_assist_panel is panel and panel.isVisible()
        assert not ui.property("execution_active")
    finally:
        window.close()
        qt.processEvents()


@pytest.mark.parametrize("intent", [c.Intent.EXPLAIN, c.Intent.TECHNICAL_REVIEW])
def test_s4_smoke_fake_supports_explain_review_and_cross_channel_refusal(tmp_path, intent):
    adapter = fixture_adapter(tmp_path)
    inputs = replace(inputs_for(adapter, "core/original.py"), intent=intent,
        target_path=adapter.project / "core/target.py", output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    outcome = execute(adapter, adapter.prepare(inputs), remote=True)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    from gui.pyxcybsim_workbench.services.llm_assist_service import workflow_sections
    audit = json.loads(dict(workflow_sections(outcome))["Provenance / diagnostics"])
    assert audit["source_transmissions"] and audit["source_dispatch"] == outcome.assistance.source_dispatch
    for conflicting in (replace(inputs, target_path=adapter.project / "core/original.py"),
            replace(inputs, attachments=(adapter.attachment(adapter.project / "core/original.py"),))):
        with pytest.raises(AssistanceError, match="source_context_overlap_or_unverifiable_choose_one"):
            adapter.prepare(conflicting)
    assert len(list((tmp_path / "fake-inputs").glob("*.json"))) == 1
