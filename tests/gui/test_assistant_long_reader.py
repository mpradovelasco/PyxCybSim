"""D2 bounded windows over original text; fake rendering, native Qt events."""
import json
import threading
import time

import pytest

from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
from gui.pyxcybsim_workbench.widgets.assistant_rendering import RenderedAnswer
from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_chat import memory_bytes, settle_transcript
from tests.gui.test_workbench_llm_execution import until
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


@pytest.fixture
def reader(qt, monkeypatch):
    import html
    # Structure/copy/scaling tests do not qualify the separate math renderer.
    monkeypatch.setattr(transcript, "render_answer", lambda text, token, **kw: RenderedAnswer("<pre>" + html.escape(text) + "</pre>"))
    view = transcript.create_transcript()
    view.resize(600, 650)
    view.show()
    yield view
    view.clear()
    settle_transcript(qt, view)
    view.close()
    view.deleteLater()
    qt.processEvents()


def test_expansion_continuous_keyboard_and_complete_copy(qt, reader):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    text = "# Scientific hypotheses\n" + "μ α 漢 😀 CL=1.2 L/h, unverified; $x^2$.\n" * 20_000 + "```python\nx = 2 ** 3\n```\nEND"
    reader.append_turn("long", "assistant", text)
    until(qt, lambda: 0 in reader.rows)
    row = reader.rows[0]
    assert row.more.text() == "Show more" and row.browser.height() <= 8 * row.browser.fontMetrics().height()
    row.more.click()
    until(qt, lambda: row.more.text() == "Show less" and row.stamp[1])
    assert row.browser.height() <= max(120, reader.viewport().height() * 2 // 3)
    for _ in range(20):
        QTest.keyClick(row.browser, Qt.Key.Key_PageDown)
        qt.processEvents()
    assert reader.pages[0] > 0
    assert row.browser.document().characterCount() <= 2 * transcript.PAGE_CHARS + 2  # Qt uses UTF-16 units.
    row.reading_bar.setValue(row.reading_bar.maximum())
    until(qt, lambda: "END" in row.browser.toPlainText())
    assert reader.copy_turn(0) == text == qt.clipboard().text()
    assert reader.copy_turn(0, "response") == text  # Bounded literal fallback for oversized responses.
    assert reader.copy_turn(0, 0) == "x = 2 ** 3\n"
    row.more.click()
    until(qt, lambda: row.more.text() == "Show more")
    assert not reader.expanded and reader.pages[0] == 0
    assert reader.copy_turn(0) == text


def test_selection_survives_render_resize_and_scroll_boundary(qt, reader):
    from PySide6.QtGui import QTextCursor
    reader.append_turn("selection", "assistant", "Selected value 12 mg/L\n" * 5000)
    until(qt, lambda: reader.job is None and 0 in reader.rows and reader.rows[0].stamp[1])
    row = reader.rows[0]
    row.more.click()
    until(qt, lambda: reader.job is None and row.stamp[1])
    cursor = row.browser.textCursor()
    cursor.setPosition(10)
    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 6)
    row.browser.setTextCursor(cursor)
    selected = cursor.selectedText()
    reader.resize(620, 700)
    qt.processEvents()
    row.browser.verticalScrollBar().setValue(row.browser.verticalScrollBar().maximum())
    row.read_step(1, page=True)
    assert row.browser.textCursor().selectedText() == selected and reader.pages[0] == 0


def test_delayed_window_never_replaces_new_owner(qt, reader, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    def blocked(text, token, **kwargs):
        entered.set()
        assert release.wait(4)
        return RenderedAnswer("<p>OLD_OWNER_ONLY</p>")
    monkeypatch.setattr(transcript, "render_answer", blocked)
    reader.append_turn("reused-logical-id", "assistant", "old " * 10000)
    until(qt, entered.is_set)
    reader.clear()
    reader.append_turn("reused-logical-id", "assistant", "NEW_OWNER_ONLY")
    reader.cancel_render()
    release.set()
    until(qt, lambda: reader.job is None)
    qt.processEvents()
    assert all("OLD_OWNER_ONLY" not in row.browser.toPlainText() for row in reader.rows.values())
    assert not reader.expanded and not reader.pages


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_long_reader_bounded_residency_and_latency(qt, reader, theme):
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtWidgets import QTextBrowser
    palette = reader.palette()
    palette.setColor(QPalette.ColorRole.Text, QColor("#eee" if theme == "dark" else "#111"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#222" if theme == "dark" else "#fff"))
    reader.setPalette(palette)
    before = memory_bytes()
    text = "Unicode 漢 μ 😀; contradiction unresolved.\n" * 30_000
    for index in range(100):
        reader.append_turn(str(index), "assistant", text)
    qt.processEvents()
    reader.verticalScrollBar().setValue(0)
    until(qt, lambda: 0 in reader.rows)
    row = reader.rows[0]
    row.more.click()
    samples = []
    for index in range(50):
        started = time.perf_counter()
        row.reading_bar.setValue(index * len(text) // 50)
        qt.processEvents()
        samples.append(1000 * (time.perf_counter() - started))
        assert row.browser.document().characterCount() <= 2 * transcript.PAGE_CHARS + 2
        assert len(reader.pool) <= transcript.MAX_ROWS and len(reader.cache) <= transcript.MAX_CACHE
    p95 = sorted(samples)[47]
    delta = memory_bytes() - before
    print("D2_READER=" + json.dumps(dict(theme=theme, qpa=qt.platformName(), dpi=reader.logicalDpiY(),
        dpr=reader.devicePixelRatioF(), text_characters=len(text), p95_ms=p95,
        browser_count=len(reader.findChildren(QTextBrowser)), max_window=transcript.PAGE_CHARS, rss_delta=delta)))
    assert p95 < 100
    assert delta < 64 * 1024 * 1024


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_docked_floating_reader_keyboard_and_capture(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    window, ui, _, calls = case
    dock = window._assistant_dock
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock.setFloating(floating)
    if floating:
        dock.resize(550, 850)
    active = dock if floating else window
    active.activateWindow()
    active.raise_()
    qt.processEvents()
    ui.navigate(0)
    text = "## Hypothesis, unverified\nCL=1.2 L/h; V=20 L; prior claim conflicts.\n" * 600
    ui.session.append_turn("reader-native", "assistant", text)
    until(qt, lambda: 0 in ui.session.rows)
    row = ui.session.rows[0]
    row.more.setFocus()
    QTest.keyClick(row.more, Qt.Key.Key_Space)
    until(qt, lambda: row.more.text() == "Show less")
    if qt.platformName() == "windows":
        assert row.browser.hasFocus()
    else:
        # Offscreen cannot reliably activate a floating native window. Native
        # runs above assert actual focus; this checks the navigation contract.
        assert row.browser.focusPolicy() == Qt.FocusPolicy.StrongFocus
    assert row.reading_bar.isVisible()
    assert row.browser.height() <= max(120, ui.session.viewport().height() * 2 // 3)
    assert ui.session.copy_turn(0) == text and not calls
    settle_transcript(qt, ui.session)
    capture = tmp_path / f"d2-reader-{theme}-{floating}-{qt.platformName()}-{ui.devicePixelRatioF()}.png"
    assert dock.grab().save(str(capture))
    print(f"D2_CAPTURE={capture}; QPA={qt.platformName()}; DPR={ui.devicePixelRatioF()}")
