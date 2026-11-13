"""S4-UX1: user-facing Sources states and the existing question/Preview path.

Synthetic saved files, fake providers and private Qt settings only. Native runs
produce unmodified widget captures; none of these tests is author acceptance.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm import contracts as c
from core.llm.rag import EmbeddingRecipe
from tests.gui.test_workbench_llm_execution import setup, until, widget
from tests.gui.test_workbench_source_context import write_source
from tests.gui.test_workbench_source_integration import execute, source_inputs
from tests.gui.test_workbench_source_integration import qt as _qt_fixture

pytestmark = pytest.mark.sandbox


@pytest.fixture
def qt(monkeypatch):
    application = _qt_fixture.__wrapped__(monkeypatch)
    # Match the existing workflow fixture: offscreen may lack system font enumeration.
    from PySide6.QtGui import QFont, QFontDatabase
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"
    if path.is_file():
        identity = QFontDatabase.addApplicationFont(str(path))
        families = QFontDatabase.applicationFontFamilies(identity)
        if families:
            application.setFont(QFont(families[0], 9))
    return application


def row_for(page, relative):
    from PySide6.QtCore import Qt
    return next(i for i in range(page.candidates.count())
        if page.candidates.item(i).data(Qt.ItemDataRole.UserRole).logical_path == relative)


def choose(page, relative, *, checked=True):
    from PySide6.QtCore import Qt
    row = row_for(page, relative)
    page.candidates.setCurrentRow(row)
    page.candidates.item(row).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
    return row


@pytest.mark.parametrize("size", [(480, 700), (540, 740), (740, 900)])
def test_ux1_files_space_adjustment_plain_text_and_on_demand_evidence(qt, tmp_path, size):  # noqa: F811
    adapter, calls = setup(tmp_path)
    write_source(adapter, body="# User-readable saved café\nimport core.related\nimport unknown_dependency\n")
    write_source(adapter, "core/related.py", "# RELATED_NOT_READ\n")
    panel = widget(adapter)
    panel.resize(*size)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        ui.navigate(7)
        page.discover.click()
        until(qt, lambda: page.discovery is not None and not ui.property("execution_active"))
        choose(page, "core/main.py")
        assert "Selected · Not read" in page.source_summary.text()
        assert not page.review.isEnabled()
        page.consult.click()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        assert page.source_tabs.currentIndex() == 0
        assert page.source_text.isVisible() and not page.details.isVisible()
        assert "User-readable saved café" in page.source_text.toPlainText()
        assert "SHA256" not in page.source_summary.text() and "SHA256" not in page.source_text.toPlainText()
        assert page.candidates.height() >= 120, (size, panel.size(), page.candidates.size())
        assert panel.width() <= size[0] + 20, (size, panel.size())
        assert page.candidates.height() >= page.height() * .28
        assert page.info.height() <= page.info.fontMetrics().height() * 2
        assert "read_limits" not in page.info.text()
        assert "read_limits" in page.discovery_details.toPlainText()
        before = page.splitter.sizes()
        page.splitter.setSizes([before[0] + 35, max(120, before[1] - 35)])
        qt.processEvents()
        assert page.splitter.sizes()[0] >= before[0]
        page.source_tabs.setCurrentIndex(1)
        assert page.relations.isVisible() and page.relations.height() >= 75
        assert "UNKNOWN:" in " ".join(page.relations.item(i).text() for i in range(page.relations.count()))
        page.source_tabs.setCurrentIndex(2)
        assert page.details.isVisible() and "Raw SHA256:" in page.details.toPlainText()
        assert "State: consulted" in page.details.toPlainText()
        page.technical_tabs.setCurrentIndex(1)
        assert page.discovery_details.isVisible()
        assert page.counts() == (1, 1, 0, 0) and not calls
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_highlight_check_read_related_and_review_never_read_silently(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="import core.related\nimport unknown_dependency\n")
    related = write_source(adapter, "core/related.py", "# Related body\n")
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    opened = []
    original_open = Path.open

    def observe(candidate, mode="r", *args, **kwargs):
        if mode == "rb" and candidate in (path, related):
            opened.append(candidate)
        return original_open(candidate, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", observe)
    try:
        ui.navigate(7)
        page.discover.click()
        until(qt, lambda: page.discovery is not None and not ui.property("execution_active"))
        page.candidates.setCurrentRow(row_for(page, "core/main.py"))
        assert page.counts() == (0, 0, 0, 0) and "Not selected" in page.source_summary.text()
        assert not opened
        page.candidates.setFocus()
        QTest.keyClick(page.candidates, Qt.Key.Key_Space)
        assert page.counts() == (1, 0, 0, 0)
        page.request_review()
        assert ui.tabs.currentIndex() == 7 and not opened
        assert "Read locally" in page.guidance.text()
        page.consult.click()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        assert opened == [path] and page.review.isEnabled()
        page.source_tabs.setCurrentIndex(1)
        unknown = next(i for i in range(page.relations.count()) if page.relations.item(i).text().startswith("UNKNOWN:"))
        page.relations.setCurrentRow(unknown)
        assert not page.add_suggestion.isEnabled()
        internal = next(i for i in range(page.relations.count()) if page.relations.item(i).text().startswith("INTERNAL:"))
        page.relations.setCurrentRow(internal)
        page.add_suggestion.click()
        assert page.counts() == (2, 1, 0, 0) and opened == [path]
        assert "not read" in page.guidance.text() and not page.review.isEnabled()
        choose(page, "core/related.py", checked=False)
        QTest.keyClick(page.candidates, Qt.Key.Key_Tab)
        assert page.consult.hasFocus()
        page.review.click()
        assert ui.tabs.currentIndex() == 0 and ui.question.hasFocus()
        assert opened == [path] and ui.prepared is None and not calls
        assert ui.source_context_bar.isVisible() and "Separate from Memory" in ui.source_context_label.text()
        assert not ui._memory_owner.snapshot()[0].heads
    finally:
        panel.close()
        qt.processEvents()


@pytest.mark.parametrize("change", ["selection", "question", "cancel", "hide"])
def test_ux1_actual_preview_counts_invalidation_and_separate_send(qt, tmp_path, change):  # noqa: F811
    adapter, calls = setup(tmp_path, remote=True)
    write_source(adapter)
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        page.set_discovery(adapter.discover_sources())
        choose(page, "core/main.py")
        ui.consult_project_sources()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        ui.navigate(7)
        page.review.click()
        ui.source_preview_button.click()  # Empty question: no invented input or preparation.
        assert ui.prepared is None and "Write your question" in ui.status.text()
        ui.question.setPlainText("Explain these saved sources")
        ui.source_preview_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is not None, ui.status.text()
        assert ui.tabs.currentIndex() == 2 and not ui._consent_prepared
        assert page.counts() == (1, 1, 1, 0)
        assert page.prepared_hash == ui.prepared.preview.preview_hash
        assert "Included in current Preview" in page.candidates.item(0).text()
        assert not calls and not ui._memory_owner.snapshot()[0].heads
        ui.confirm_and_send()
        assert ui._consent_prepared is ui.prepared and not calls and page.counts()[3] == 0
        if change == "selection":
            choose(page, "core/main.py", checked=False)
        elif change == "question":
            ui.question.setPlainText("A different question")
        elif change == "cancel":
            ui.cancel()
        else:
            panel.hide()
            qt.processEvents()
            panel.show()
        assert ui.prepared is None and ui._consent_prepared is None
        assert page.counts()[2:] == (0, 0) and page.prepared_hash is None and not calls
        ui.navigate(7)
        assert "Included in current Preview" not in page.candidates.item(0).text()
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_sent_counts_only_real_operation_evidence_and_cache_is_not_a_send(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path, persistent=True)
    write_source(adapter)
    inputs = source_inputs(adapter)
    prepared = adapter.prepare(inputs)
    panel = widget(adapter)
    page = panel.execution.sources_page
    try:
        page.set_discovery(inputs.source_discovery)
        page.set_observations(inputs.source_observations)
        choose(page, "core/main.py")
        page.record_prepared(prepared)
        assert page.counts() == (1, 1, 1, 0)
        outcome = execute(adapter, prepared)
        cached = execute(adapter, prepared)
        assert cached.cached and len(calls) == 1
        page.record_outcome(cached)
        assert page.counts() == (1, 1, 0, 0)
        assert "Sent · See Audit" not in page.candidates.item(0).text()
        page.record_outcome(outcome)
        assert page.counts() == (1, 1, 0, 1)
        assert "Sent · See Audit" in page.candidates.item(0).text()
        page.record_outcome(cached)
        assert page.counts()[3] == 1
        assert page.dispatch_status == "cache_reuse_no_new_dispatch"
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_multiple_selected_read_files_enter_one_shared_preview(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path)
    write_source(adapter, "core/a.py", "# First saved source\n")
    write_source(adapter, "core/b.py", "# Second saved source\n")
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        page.set_discovery(adapter.discover_sources())
        choose(page, "core/a.py")
        choose(page, "core/b.py")
        assert page.counts() == (2, 0, 0, 0)
        ui.consult_project_sources()
        until(qt, lambda: len(page.observations) == 2 and not ui.property("execution_active"))
        ui.question.setPlainText("Compare the two saved files")
        ui.review_sources_in_question()
        ui.source_preview_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is not None and page.counts() == (2, 2, 2, 0)
        context = json.loads(json.loads(ui.prepared.preview.serialized_messages)["user"])["context"]
        assert [x["text"] for x in context if x["role"] == "selected_source"] == [
            "# First saved source\n", "# Second saved source\n"]
        choose(page, "core/a.py", checked=False)
        assert ui.prepared is None and page.counts() == (1, 1, 0, 0) and not calls
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_embedding_preview_does_not_mark_held_sources_included(qt, tmp_path):  # noqa: F811
    adapter, _ = setup(tmp_path)
    write_source(adapter)
    evidence = adapter.project / "evidence.md"
    evidence.write_text("Explicit RAG evidence", encoding="utf-8")
    inputs = replace(source_inputs(adapter), rag_requested=True, evidence_paths=(evidence,),
        recipe=EmbeddingRecipe(2, "", "", None, None), model_windows=(("fixture", 100000),))
    prepared = adapter.prepare(inputs)
    assert prepared.preview.action is c.Action.BUILD_INDEX
    panel = widget(adapter)
    page = panel.execution.sources_page
    try:
        page.set_discovery(inputs.source_discovery)
        page.set_observations(inputs.source_observations)
        choose(page, "core/main.py")
        page.record_prepared(prepared)
        assert page.counts() == (1, 1, 0, 0)
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_summary_refresh_uses_capture_evidence_without_rehashing_bodies(qt, tmp_path, monkeypatch):  # noqa: F811
    adapter, _ = setup(tmp_path)
    write_source(adapter, body="#" + "x" * 100000)
    inputs = source_inputs(adapter)
    panel = widget(adapter)
    ui, page = panel.execution, panel.execution.sources_page
    try:
        page.set_discovery(inputs.source_discovery)
        page.set_observations(inputs.source_observations)
        choose(page, "core/main.py")
        with monkeypatch.context() as guard:
            guard.setattr(type(inputs.source_observations[0].fact.content), "identity",
                property(lambda _: pytest.fail("Summary refresh must not rehash source bodies")))
            ui.update_source_context_notice()
            assert page.counts() == (1, 1, 0, 0)
    finally:
        panel.close()
        qt.processEvents()


@pytest.mark.parametrize("issue", ["missing", "changed", "invalid"])
def test_ux1_unavailable_changed_and_invalid_readable_source(qt, tmp_path, issue):  # noqa: F811
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="def broken(:\n" if issue == "invalid" else "# Saved source\n")
    panel = widget(adapter)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        page.set_discovery(adapter.discover_sources())
        choose(page, "core/main.py")
        ui.consult_project_sources()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        if issue == "invalid":
            assert page.review.isEnabled() and "def broken(:" in page.source_text.toPlainText()
            assert "python_syntax_unknown" in page.details.toPlainText()
        else:
            if issue == "missing":
                path.unlink()
            else:
                path.write_text("# Changed source\n", encoding="utf-8")
            ui.check_project_sources()
            until(qt, lambda: not ui.property("execution_active"))
            assert not page.review.isEnabled() and "Read again" in page.source_summary.text()
            assert page.counts()[2:] == (0, 0)
        assert not calls
    finally:
        panel.close()
        qt.processEvents()


def test_ux1_native_capable_main_window_layout_and_question_transition(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtGui import QAction

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    adapter, calls = setup(tmp_path, remote=True)
    write_source(adapter, body="import core.related\nimport unknown_dependency\n# Visible saved text café\n")
    write_source(adapter, "core/related.py", "# Related\n")
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda root: adapter.service)
    window = create_workbench_window(project_root=adapter.project)
    window.show()
    try:
        window.findChild(QAction, "action_llm_assist").trigger()
        ui = window._llm_assist_panel.execution
        dock = window._assistant_dock
        dock.setFloating(True)
        dock.resize(500, 800)
        next(action for action in ui.more_button.menu().actions() if action.text() == "Sources…").trigger()
        page = ui.sources_page
        assert page.isVisible()
        page.discover.click()
        until(qt, lambda: page.discovery is not None and not ui.property("execution_active"))
        choose(page, "core/main.py")
        page.consult.click()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        qt.processEvents()
        assert page.candidates.height() >= 150
        assert dock.width() <= 520, dock.size()
        captures = []
        for tab, name in ((0, "sources"), (1, "related"), (2, "technical")):
            page.source_tabs.setCurrentIndex(tab)
            qt.processEvents()
            destination = tmp_path / f"s4ux1-{name}-{qt.platformName()}.png"
            assert dock.grab().save(str(destination))
            captures.append(str(destination))
        page.review.click()
        assert ui.question.hasFocus() and ui.source_context_bar.isVisible()
        ui.question.setPlainText("Inspect the selected saved file")
        ui.source_preview_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is not None and page.counts()[2] == 1 and not calls
        assert not ui._consent_prepared  # Review is not authorization or remote confirmation.
        ui.cancel()
        print("S4UX1_LAYOUT=" + json.dumps(dict(platform=qt.platformName(),
            dock=dock.size().toTuple(), files=page.candidates.size().toTuple(), captures=captures)))
    finally:
        window.close()
        qt.processEvents()


def test_ux1_long_filename_does_not_enlarge_the_available_panel(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path)
    relative = "core/" + "long_path_" * 20 + "original.py"
    write_source(adapter, relative, "# Long filename, saved text\n")
    panel = widget(adapter)
    panel.resize(480, 740)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        ui.navigate(7)
        page.set_discovery(adapter.discover_sources())
        row = choose(page, relative)
        ui.consult_project_sources()
        until(qt, lambda: page.observations and not ui.property("execution_active"))
        qt.processEvents()
        assert panel.width() <= 500, panel.size()
        assert page.candidates.height() >= 120
        assert "…" in page.source_summary.text()
        assert page.source_summary.toolTip() == relative
        assert relative in page.candidates.item(row).toolTip()
        assert "Long filename" in page.source_text.toPlainText() and not calls
        panel.resize(540, 740)
        qt.processEvents()
        assert panel.width() <= 560 and page.source_summary.toolTip() == relative
    finally:
        panel.close()
        qt.processEvents()
