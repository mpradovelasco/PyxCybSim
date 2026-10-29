"""S2 bounded explicit reads and native Qt presentation; synthetic/offline only."""
from __future__ import annotations

import os
import socket
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm.assistance import AssistanceService
from core.llm.rag import EvidenceError, SourceSelection
from core.llm.source_context import SourceState
from core.llm.source_relationships import RelationshipScope
from core.llm.state import StateLocations, StateStore
from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import qt, until, widget  # noqa: F401

pytestmark = pytest.mark.sandbox


def adapter_for(tmp_path, *, project=True):
    root = tmp_path / "project"
    root.mkdir(parents=True, exist_ok=True)
    state = StateStore(StateLocations.resolve(user_root=tmp_path / "private-user",
                                             project_root=root if project else None))
    return WorkbenchAssistance(AssistanceService(state=state))


def write_source(adapter, relative="core/main.py", body="import core.extra\nimport uncertain_dependency\n"):
    path = adapter.project / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="")
    return path


def selected(discovery, path):
    return next(s for s in discovery.candidates if s.logical_path == path)


def test_discovery_and_suggestions_do_not_read_unselected_sources(tmp_path, monkeypatch):
    adapter = adapter_for(tmp_path)
    path = write_source(adapter, body="import core.extra\nimport os\nimport uncertain_dependency\n")
    extra = write_source(adapter, "core/extra.py", "raise RuntimeError('no execution')\n")
    write_source(adapter, "core/.private/hidden.py")
    write_source(adapter, "core/__pycache__/hidden.py")
    write_source(adapter, "private/hidden.py")
    original_open = Path.open
    reads = []
    def only_selected(candidate, *args, **kwargs):
        reads.append(candidate)
        assert candidate == path
        return original_open(candidate, *args, **kwargs)
    monkeypatch.setattr(Path, "open", only_selected)
    discovery = adapter.discover_sources()
    assert reads == []
    assert {s.logical_path for s in discovery.candidates} == {"core/main.py", "core/extra.py"}
    assert adapter.consult_sources(discovery, ()) == ()
    result, = adapter.consult_sources(discovery, (selected(discovery, "core/main.py"),))
    assert reads == [path]
    internal, external, unknown = result.analysis.relationships
    assert internal.scope is RelationshipScope.INTERNAL
    assert internal.candidates[0].handle == "core/extra.py"
    assert external.scope is RelationshipScope.EXTERNAL
    assert "hint only" in external.evidence
    assert unknown.scope is RelationshipScope.UNKNOWN
    assert result.fact.state is SourceState.CONSULTED and not result.fact.transmissions
    assert extra not in reads


@pytest.mark.parametrize("relative", ["../outside.py", "private/outside.py", "core/.private/hidden.py"])
def test_unauthorized_paths_are_not_opened(tmp_path, monkeypatch, relative):
    adapter = adapter_for(tmp_path)
    discovery = adapter.discover_sources()
    forged = SourceSelection(str(adapter.project), "workbench-sources", str(adapter.project), relative)
    # Even a caller-supplied discovery cannot expand the existing visible roots.
    discovery = replace(discovery, candidates=(forged,))
    monkeypatch.setattr(Path, "open", lambda *a, **k: pytest.fail("unauthorized body read"))
    result, = adapter.consult_sources(discovery, (forged,))
    assert result.fact is None and result.diagnostic == "source_outside_visible_project_scope"


def test_undiscovered_selection_scope_change_and_missing_source(tmp_path):
    adapter = adapter_for(tmp_path)
    path = write_source(adapter)
    discovery = adapter.discover_sources()
    chosen = selected(discovery, "core/main.py")
    result, = adapter.consult_sources(replace(discovery, candidates=()), (chosen,))
    assert result.fact is None and "not_discovered" in result.diagnostic
    result, = adapter.consult_sources(replace(discovery, project="other"), (chosen,))
    assert result.fact is None and "not_selected" in result.diagnostic
    path.unlink()
    result, = adapter.consult_sources(discovery, (chosen,))
    assert result.fact is None and "missing_denied" in result.diagnostic
    with pytest.raises(EvidenceError, match="explicit_project_required"):
        adapter_for(tmp_path / "no-project", project=False).discover_sources()


def test_os_denied_selected_read_is_explicit_not_substituted(tmp_path, monkeypatch):
    adapter = adapter_for(tmp_path)
    write_source(adapter)
    discovery = adapter.discover_sources()
    def denied(*args, **kwargs):
        raise PermissionError("private OS detail must not surface")
    monkeypatch.setattr(Path, "open", denied)
    result, = adapter.consult_sources(discovery, discovery.candidates)
    assert result.fact is None and result.diagnostic == "source_unavailable_invalid_or_sensitive"


@pytest.mark.parametrize("directory", [False, True])
def test_links_and_late_scope_escape_are_never_read(tmp_path, monkeypatch, directory):
    adapter = adapter_for(tmp_path)
    path = write_source(adapter)
    discovery = adapter.discover_sources()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "main.py"
    target.write_text("outside content", encoding="utf-8")
    path.unlink()
    try:
        if directory:
            path.parent.rmdir()
            path.parent.symlink_to(outside, target_is_directory=True)
        else:
            path.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"Native symlink unavailable: {exc.winerror if hasattr(exc, 'winerror') else exc.errno}")
    monkeypatch.setattr(Path, "open", lambda *a, **k: pytest.fail("linked body read"))
    result, = adapter.consult_sources(discovery, discovery.candidates)
    assert result.fact is None and "link_requires" in result.diagnostic
    assert adapter.discover_sources().candidates == ()


def test_native_windows_junction_rejected(tmp_path, monkeypatch):
    if os.name != "nt":
        pytest.skip("Windows junction check")
    adapter = adapter_for(tmp_path)
    path = write_source(adapter)
    discovery = adapter.discover_sources()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "main.py").write_text("outside", encoding="utf-8")
    path.unlink()
    path.parent.rmdir()
    # Only create a temporary directory junction; never change permissions.
    result = subprocess.run(["cmd", "/c", "mklink", "/J", str(path.parent), str(outside)],
                            capture_output=True, timeout=10)
    assert result.returncode == 0
    try:
        monkeypatch.setattr(Path, "open", lambda *a, **k: pytest.fail("junction body read"))
        observation, = adapter.consult_sources(discovery, discovery.candidates)
        assert observation.fact is None and "link_requires" in observation.diagnostic
        assert not adapter.discover_sources().candidates
    finally:
        path.parent.rmdir()  # Remove the temporary junction itself, not its target.
    assert outside.is_dir()


def test_currentness_is_raw_bytes_not_filename_size_or_timestamp(tmp_path):
    adapter = adapter_for(tmp_path)
    path = write_source(adapter, body="value = 1\n")
    discovery = adapter.discover_sources()
    observations = adapter.consult_sources(discovery, discovery.candidates)
    before = path.stat()
    path.write_text("value = 2\n", encoding="utf-8")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    checked, = adapter.check_sources_current(discovery, observations)
    assert checked.freshness.startswith("STALE")
    assert checked.fact == observations[0].fact  # Preserve the captured historical bytes.
    refreshed = adapter.consult_sources(discovery, discovery.candidates)
    assert refreshed[0].fact.content.identity != checked.fact.content.identity
    checked, = adapter.check_sources_current(discovery, refreshed)
    assert checked.freshness.startswith("CURRENT")
    path.unlink()
    checked, = adapter.check_sources_current(discovery, refreshed)
    assert checked.freshness.startswith("UNAVAILABLE")


@pytest.mark.parametrize("readable", [True, False])
def test_discovery_bounds_and_collection_limit_before_next_read(tmp_path, monkeypatch, readable):
    adapter = adapter_for(tmp_path)
    for name in ("a", "b", "c", "d", "e"):
        write_source(adapter, f"core/{name}.py", ("#" if readable else "\x00") + "x" * 499998 + "\n")
    discovery = adapter.discover_sources()
    observations = adapter.consult_sources(discovery, discovery.candidates)
    assert sum(o.fact is not None for o in observations) == (4 if readable else 0)
    assert observations[-1].diagnostic == "source_collection_size_limit"
    if readable:
        first = adapter.consult_sources(discovery, discovery.candidates[:4])
        last, = adapter.consult_sources(discovery, discovery.candidates[4:], retained=first)
        assert last.fact is None and last.diagnostic == "source_collection_size_limit"
    import gui.pyxcybsim_workbench.services.llm_assist_service as module
    monkeypatch.setattr(module, "MAX_CHUNKS", 2)
    bounded = adapter.discover_sources()
    assert len(bounded.candidates) <= 2
    assert "traversal_entry_limit_reached" in bounded.limitations


def test_consultation_does_not_prepare_execute_send_or_write(tmp_path, monkeypatch):
    adapter = adapter_for(tmp_path)
    write_source(adapter, body="raise RuntimeError('never run')\n")
    def forbidden(*args, **kwargs):
        pytest.fail("provider, network, execution or scientific write")
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(adapter.service, "prepare", forbidden)
    monkeypatch.setattr(adapter.service, "execute", forbidden)
    original_open = Path.open
    def readonly(path, mode="r", *args, **kwargs):
        assert not any(m in mode for m in "wax+")
        return original_open(path, mode, *args, **kwargs)
    monkeypatch.setattr(Path, "open", readonly)
    discovery = adapter.discover_sources()
    observations = adapter.consult_sources(discovery, discovery.candidates)
    assert observations[0].fact.state is SourceState.CONSULTED
    assert not (adapter.project / ".pyxcybsim").exists()
    assert adapter.explicit_context(LlmQuestionInput(question="Synthetic question")) == ()


def test_sources_gui_explicit_selection_suggestion_and_navigation(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter = adapter_for(tmp_path)
    write_source(adapter)
    write_source(adapter, "core/extra.py", "value = 1\n")
    panel = widget(adapter)
    ui, page = panel.execution, panel.execution.sources_page
    panel.resize(540, 740)
    panel.show()
    try:
        ui.question.setFocus()
        ui.navigate(7)
        assert ui.page_title.text() == "Sources"
        page.discover.click()
        until(qt, lambda: page.discovery is not None and not ui.property("execution_active"))
        row = next(i for i in range(page.candidates.count()) if page.candidates.item(i).text() == "core/main.py")
        page.candidates.setCurrentRow(row)
        page.candidates.setFocus()
        QTest.keyClick(page.candidates, Qt.Key.Key_Space)
        assert len(page.selections()) == 1 and not page.observations
        assert "NOT CONSULTED" in page.details.toPlainText()
        page.consult.click()
        until(qt, lambda: len(page.observations) == 1 and not ui.property("execution_active"))
        assert "State: consulted" in page.details.toPlainText()
        assert "TRANSMITTED: no" in page.details.toPlainText()
        assert ui.prepared is None and ui._attachments == ()
        internal = next(i for i in range(page.relations.count()) if page.relations.item(i).text().startswith("INTERNAL"))
        page.relations.setCurrentRow(internal)
        page.add_suggestion.click()
        assert len(page.selections()) == 2 and len(page.observations) == 1
        assert "NOT CONSULTED" in page.details.toPlainText()
        # Only the new source is checked; retain the previous consultation fact.
        page.candidates.item(row).setCheckState(Qt.CheckState.Unchecked)
        page.consult.click()
        until(qt, lambda: len(page.observations) == 2 and not ui.property("execution_active"))
        page.candidates.setCurrentRow(row)
        assert "State: consulted" in page.details.toPlainText()
        ui.navigate(0)
        assert ui.question.hasFocus()
        assert ui.backend().explicit_context(LlmQuestionInput(question="Synthetic question")) == ()
        ui.clear_session(confirmed=True)
        assert page.discovery is None and not page.observations
        page.set_discovery(adapter.discover_sources())
        ui.project.setText("")
        ui.scope_changed()
        assert page.discovery is None and not page.observations
    finally:
        panel.close()
        qt.processEvents()


def test_sources_gui_close_during_worker(qt, tmp_path, monkeypatch):  # noqa: F811
    from threading import Event
    adapter = adapter_for(tmp_path)
    write_source(adapter)
    panel = widget(adapter)
    ui = panel.execution
    entered, release = Event(), Event()
    original = WorkbenchAssistance.discover_sources
    def delayed(self):
        entered.set()
        assert release.wait(3)
        return original(self)
    monkeypatch.setattr(WorkbenchAssistance, "discover_sources", delayed)
    ui.sources_page.discover.click()
    until(qt, entered.is_set)
    panel.close()
    release.set()
    until(qt, lambda: not ui.property("execution_active"))
    panel.deleteLater()
    qt.processEvents()
