"""F6 reader qualification with the reconstructed author response and real math."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer
from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_chat import memory_bytes, settle_transcript
from tests.gui.test_workbench_llm_execution import until
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox
REPLAY_SHA = "4908dd33b1049559489788ec83da743843ddbe74992bcade3857b7c42913fe06"


@pytest.fixture
def replay():
    # JSON preserves the two spaces on blank Markdown lines in the pasted input.
    path = Path(__file__).parents[1] / "fixtures/assistant_scientific_replay.json"
    source = "\n".join(json.loads(path.read_text(encoding="utf-8")))
    assert hashlib.sha256(source.encode()).hexdigest() == REPLAY_SHA
    return source


@pytest.fixture
def view(qt):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtGui import QFont

    view = transcript.create_transcript()
    view.setFont(QFont("Segoe UI", 10))
    view.resize(550, 620)
    view.show()
    yield view
    view.clear()
    settle_transcript(qt, view)
    view.close()
    view.deleteLater()
    QCoreApplication.sendPostedEvents(view, QEvent.Type.DeferredDelete)


def test_literal_math_is_explained_in_the_visible_transcript(qt, view, monkeypatch):
    def fallback(*_args, **_kwargs):
        return renderer.RenderedAnswer(
            "<p>Original formula: <code>$x$</code></p>",
            diagnostics=("math_renderer_unavailable",),
            math_fallback=("math_renderer_unavailable", "$x$"),
        )

    monkeypatch.setattr(transcript, "render_answer", fallback)
    view.append_turn("literal-math", "assistant", "Original formula: $x$")
    until(qt, lambda: 0 in view.rows and view.rows[0].render_notice.isVisible())
    row = view.rows[0]
    assert "original notation" in row.render_notice.text()
    assert row.resume.isVisible()
    assert "$x$" in row.browser.toPlainText()


def _image_positions(browser):
    document = browser.document()
    cursor = document.find("\ufffc")
    while not cursor.isNull():
        image_format = cursor.charFormat().toImageFormat()
        yield cursor, image_format
        cursor = document.find("\ufffc", cursor.selectionEnd())


def _current_page(view, row):
    return view.cache[row.stamp[0]]


def _qt_image_bytes(row):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QTextDocument

    document = row.browser.document()
    return sum(document.resource(QTextDocument.ResourceType.ImageResource, QUrl(key)).sizeInBytes()
               for key in row.browser._answer_resources)


def _expanded(qt, view, source):
    view.append_turn("f6", "assistant", source)
    until(qt, lambda: 0 in view.rows and view.rows[0].more.isVisible())
    row = view.rows[0]
    row.more.click()
    settle_transcript(qt, view)
    assert row.stamp[1] and row.more.text() == "Show less"
    return row


def _advance(qt, view, row, direction):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    bar = row.browser.verticalScrollBar()
    bar.setValue(bar.maximum() if direction > 0 else 0)
    QTest.keyClick(row.browser, Qt.Key.Key_PageDown if direction > 0 else Qt.Key.Key_PageUp)
    settle_transcript(qt, view)


def test_author_replay_all_33_in_native_reader(case, qt, replay, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt, QTimer, QUrl
    from PySide6.QtGui import QFont, QTextDocument, QTextFormat
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMenu

    window, ui, _, calls = case
    dock = window._assistant_dock
    dock.resize(540, 820)
    ui.navigate(0)
    view = ui.session
    children, concurrency, beats = [], [], []
    real_start = renderer._start_math_worker

    @contextmanager
    def start(deadline, cancellation):
        with real_start(deadline, cancellation) as child:
            children.append(child)
            concurrency.append(sum(p.poll() is None for p in children))
            yield child

    monkeypatch.setattr(renderer, "_start_math_worker", start)
    heartbeat = QTimer()
    heartbeat.timeout.connect(lambda: beats.append(time.perf_counter()))
    heartbeat.start(10)
    rss_before = memory_bytes()
    t0 = time.perf_counter()
    view.append_turn("author-replay", "assistant", replay)
    try:
        until(qt, lambda: 0 in view.rows and bool(view.rows[0].browser.toPlainText()))
        first_text_ms = 1000 * (time.perf_counter() - t0)
        row = view.rows[0]
        font = QFont(row.browser.font())
        font.setPointSizeF(10)
        row.browser.setFont(font)
        settle_transcript(qt, view)
        preview_count = len(row.browser._answer_resources)
        launches_before = len(children)
        t1 = time.perf_counter()
        row.more.click()
        settle_transcript(qt, view)
        expanded_ms = 1000 * (time.perf_counter() - t1)
        spans = tuple((a, b) for a, b, _, _ in renderer._math_spans(replay))
        assert len(spans) == 33 and 0 < preview_count < len(spans)
        assert "3. Simplifying" in replay[spans[20][1]:spans[21][0]]
        assert view.style_key()[4] == 10 and view.style_key()[5] == row.browser.devicePixelRatioF()
        expected_dpr = os.environ.get("PYXCYBSIM_F6_EXPECTED_DPR")
        dpr = row.browser.devicePixelRatioF()
        dpi = row.browser.logicalDpiY()
        if expected_dpr:
            assert qt.platformName() == "windows" and dpr == pytest.approx(float(expected_dpr), abs=.01)
        bar = row.browser.verticalScrollBar()
        view.verticalScrollBar().setValue(0)
        assert _current_page(view, row).reading_range[0] == 0
        seen, qt_bytes, page_launch_start = [], 0, launches_before
        navigation_started = time.perf_counter()
        for _ in range(8):
            result = _current_page(view, row)
            assert 1 <= len(children) - page_launch_start <= renderer._MAX_WINDOW_BATCHES
            assert not result.math_fallback and set(result.diagnostics) <= {renderer.DISPLAY_DEFERRED}
            positions = {}
            document = row.browser.document()
            for span, (key, _, width, height), (cursor, fmt) in zip(
                result.image_spans, result.images, _image_positions(row.browser), strict=True,
            ):
                assert fmt.name() == key
                lo, hi = span
                alternative = replay[lo:hi].replace("\r", " ").replace("\n", " ")
                assert fmt.property(QTextFormat.Property.ImageAltText) == alternative
                image = document.resource(QTextDocument.ResourceType.ImageResource, QUrl(key))
                assert (image.width(), image.height()) == (width, height)
                positions[key] = (span, cursor)
            assert len(positions) == len(row.browser._answer_resources)
            page_bytes = _qt_image_bytes(row)
            assert page_bytes == row.browser._answer_image_bytes <= renderer.MAX_WINDOW_IMAGE_BYTES
            qt_bytes = max(qt_bytes, page_bytes)
            page_launch_start = len(children)

            bar.setValue(0)
            visible = set()
            for _ in range(40):
                height = row.browser.viewport().height()
                for key, (span, cursor) in positions.items():
                    if -row.browser.fontMetrics().height() <= row.browser.cursorRect(cursor).y() < height:
                        if span == spans[21] and key not in visible:
                            capture = tmp_path / f"f6-author-section-3-{dpr}.png"
                            assert dock.grab().save(str(capture))
                            print(f"F6_CAPTURE={capture}")
                        visible.add(key)
                if bar.value() == bar.maximum():
                    break
                previous = bar.value()
                QTest.keyClick(row.browser, Qt.Key.Key_PageDown)
                qt.processEvents()
                assert bar.value() > previous
            assert visible == set(positions)
            seen.extend(result.image_spans)
            if result.reading_range[0] == 0:
                for width in (510, 600, 540):
                    dock.resize(width, 820)
                    settle_transcript(qt, view)
                    assert _current_page(view, row) is result and bar.value() > 0
            assert len(children) == page_launch_start
            if result.reading_range[1] == len(replay):
                break
            _advance(qt, view, row, 1)
            assert _current_page(view, row).reading_range[1] > result.reading_range[1]
        assert tuple(seen) == spans
        launches_after_forward = len(children)
        forward_ms = 1000 * (time.perf_counter() - navigation_started)
        reverse = set(result.image_spans)
        for _ in range(8):
            if result.reading_range[0] == 0:
                break
            _advance(qt, view, row, -1)
            previous = result
            result = _current_page(view, row)
            assert result.reading_range[0] < previous.reading_range[0]
            reverse.update(result.image_spans)
        assert result.reading_range[0] == 0 and reverse == set(spans)
        launches_after_return = len(children)
        while bar.value() > 0:
            previous = bar.value()
            QTest.keyClick(row.browser, Qt.Key.Key_PageUp)
            assert bar.value() < previous
        assert bar.value() == 0 and _current_page(view, row) is result
        assert len(children) == launches_after_return

        copied = []
        def copy_original():
            for menu in row.findChildren(QMenu):
                for action in menu.actions():
                    if action.text() == "Copy original Markdown":
                        action.trigger()
                        copied.append(True)
                menu.close()
        QTimer.singleShot(0, copy_original)
        row.copy.click()
        assert copied == [True] and qt.clipboard().text().encode() == replay.encode()
        assert max(concurrency) == 1 and all(child.poll() == 0 for child in children)
        assert not calls and ui._job is None and len(beats) >= 10
        print("F6_NATIVE=" + json.dumps(dict(
            qpa=qt.platformName(), dpi=dpi, dpr=dpr, points=view.style_key()[4],
            first_text_ms=first_text_ms, expanded_ms=expanded_ms, forward_ms=forward_ms,
            max_heartbeat_gap_ms=max(1000 * (b - a) for a, b in zip(beats, beats[1:], strict=False)),
            launches=len(children), expanded_launches=launches_after_forward - launches_before,
            concurrency=max(concurrency), qt_image_bytes=qt_bytes, lru_bytes=view.cache_image_bytes(),
            rss_before=rss_before, rss_after=memory_bytes(), preview_images=preview_count,
            visible_images=len(seen), return_launches=launches_after_return - launches_after_forward,
        )))
    finally:
        heartbeat.stop()


def test_resident_image_limit_pages_forward_and_reverse(qt, view, replay, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    a, b, _, _ = list(renderer._math_spans(replay))[21]
    source = "\n".join(f"Equation {i} with its caption.\n{replay[a:b]}" for i in range(18))
    spans = {(a, b) for a, b, _, _ in renderer._math_spans(source)}
    assert len(source) < transcript.PAGE_CHARS
    row = _expanded(qt, view, source)
    first = _current_page(view, row)
    assert first.diagnostics == (renderer.DISPLAY_DEFERRED,) and first.math_fallback is None
    _, _, width, height = first.images[0]
    assert _qt_image_bytes(row) + width * height * 4 > renderer.MAX_WINDOW_IMAGE_BYTES

    def details(dialog):
        assert "as you scroll" in dialog.text()
        assert dialog.detailedText() == renderer.DISPLAY_DEFERRED
        assert all(button.text() != "Retry display" for button in dialog.buttons())

    monkeypatch.setattr(QMessageBox, "exec", details)
    row.resume.click()
    seen = set()
    for _ in range(8):
        result = _current_page(view, row)
        seen.update(result.image_spans)
        assert not result.math_fallback and result.diagnostics in ((), (renderer.DISPLAY_DEFERRED,))
        assert 0 < _qt_image_bytes(row) <= renderer.MAX_WINDOW_IMAGE_BYTES
        if result.reading_range[1] == len(source):
            break
        _advance(qt, view, row, 1)
        assert _current_page(view, row).reading_range[1] > result.reading_range[1]
    assert seen == spans
    for _ in range(8):
        result = _current_page(view, row)
        if result.reading_range[0] == 0:
            break
        _advance(qt, view, row, -1)
        assert _current_page(view, row).reading_range[0] < result.reading_range[0]
    assert _current_page(view, row).image_spans[0] == min(spans)
    assert view.copy_turn(0) == source and view.cache_image_bytes() <= transcript.MAX_CACHED_IMAGE_BYTES


def test_char_windows_keep_crossing_formula_and_overlap(qt, view):
    head = "Read the conserved amount.\n" * 147
    # Cross the source boundary while staying inside the individual STIX Two
    # raster limit at all three qualified DPRs.
    formula = r"\[\boxed{\frac{A_{c}(t)}{V_{c}}=" + r"x+x+" * 12 + r"x}\]"
    source = head + formula + "\n" + "At the next time step.\n" * 185 + "Final value $C_p$."
    assert len(head) < transcript.PAGE_CHARS < len(head) + len(formula)
    row = _expanded(qt, view, source)
    assert _current_page(view, row).reading_range == (0, len(head))
    _advance(qt, view, row, 1)
    middle = _current_page(view, row)
    assert not middle.diagnostics
    assert middle.reading_range[0] == len(head)
    assert middle.image_spans == ((len(head), len(head) + len(formula)),)
    _advance(qt, view, row, 1)
    tail = _current_page(view, row)
    assert tail.reading_range[1] == len(source) and tail.reading_range[0] < middle.reading_range[1]
    assert tail.image_spans
    _advance(qt, view, row, -1)
    assert _current_page(view, row).reading_range[0] < tail.reading_range[0]
    assert view.copy_turn(0) == source


@pytest.mark.parametrize("direction", [1, -1], ids=["forward-key", "reverse-wheel"])
def test_pending_edge_waits_for_admitted_math_range(qt, view, replay, monkeypatch, direction):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtTest import QTest

    lo, hi, _, _ = list(renderer._math_spans(replay))[21]
    equations = "\n".join(f"Equation {i} with its caption.\n{replay[lo:hi]}" for i in range(18))
    head = "Earlier analysis marker.\n" * 50 if direction < 0 else ""
    source = head + equations + "\n" + "Independent commentary about the next observation.\n" * 85
    view.append_turn("f6-pending-edge", "assistant", source)
    settle_transcript(qt, view)
    row = view.rows[0]
    assert row.more.isVisible()
    if direction < 0:
        row.more.click()
        settle_transcript(qt, view)
        after_equations = len(head) + len(equations) + 1
        row.reading_bar.setValue(after_equations)
        settle_transcript(qt, view)
        assert row._reading_range[0] == after_equations

    entered, release = threading.Event(), threading.Event()
    exchange = renderer._read_worker_reply
    children = []

    def delay_second_batch(process, request, deadline, cancellation):
        children.append(process)
        if len(children) == 2:
            entered.set()
            release.wait(5)
        return exchange(process, request, deadline, cancellation)

    def step_from_edge():
        bar = row.browser.verticalScrollBar()
        bar.setValue(bar.maximum() if direction > 0 else 0)
        if direction > 0:
            QTest.keyClick(row.browser, Qt.Key.Key_PageDown)
        else:
            viewport = row.browser.viewport()
            center = viewport.rect().center()
            wheel = QWheelEvent(QPointF(center), QPointF(viewport.mapToGlobal(center)), QPoint(), QPoint(0, 120),
                                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                Qt.ScrollPhase.NoScrollPhase, False)
            qt.sendEvent(viewport, wheel)

    monkeypatch.setattr(renderer, "_read_worker_reply", delay_second_batch)
    try:
        if direction > 0:
            row.more.click()
        else:
            step_from_edge()
        until(qt, entered.is_set, timeout=8)
        assert children[0].poll() == 0 and children[1].poll() is None
        requested = row._reading_range
        assert not row.stamp[1] and requested[1] - requested[0] == transcript.PAGE_CHARS
        owner, key = view.job[0], row.request_key
        for _ in range(3):
            step_from_edge()
            qt.processEvents()
        assert row.request_key == key and row._reading_range == requested
        assert view.job[0] is owner and not owner.cancelled
    finally:
        release.set()

    settle_transcript(qt, view)
    page = _current_page(view, row)
    assert row.request_key == key and page.diagnostics == (renderer.DISPLAY_DEFERRED,)
    assert page.reading_range != requested and _qt_image_bytes(row) > 0
    step_from_edge()
    settle_transcript(qt, view)
    adjacent = _current_page(view, row)
    if direction > 0:
        assert requested[0] < page.reading_range[1] == adjacent.reading_range[0] < requested[1]
        assert adjacent.image_spans[0][0] == adjacent.reading_range[0]
    else:
        assert requested[0] < adjacent.reading_range[1] == page.reading_range[0] < requested[1]
        assert adjacent.image_spans[-1][1] == adjacent.reading_range[1]
    assert _qt_image_bytes(row) > 0 and all(child.poll() == 0 for child in children)
    assert view.copy_turn(0) == source == qt.clipboard().text()


def test_encoded_eviction_keeps_visible_qimage_without_render_loop(qt, view, monkeypatch):
    source = r"\[\boxed{C_p=\frac{A_c}{V_c}}\]"
    view.append_turn("first", "assistant", source)
    settle_transcript(qt, view)
    row = view.rows[0]
    first_key = row.stamp[0]
    assert _qt_image_bytes(row) > 0 and view.cache_image_bytes()
    monkeypatch.setattr(transcript, "MAX_CACHED_IMAGE_BYTES", view.cache_image_bytes())
    view.append_turn("second", "assistant", source)
    settle_transcript(qt, view)
    assert len(view.cache) == 1 and first_key not in view.cache
    for width in (520, 565, 540, 550):
        view.resize(width, 620)
        settle_transcript(qt, view)
        assert row is view.rows[0] and row.stamp == (first_key, True)
        assert first_key not in view.cache and _qt_image_bytes(row) > 0
    assert sum(item.browser._answer_image_bytes for item in view.pool) <= 2 * renderer.MAX_WINDOW_IMAGE_BYTES


def test_selection_holds_original_projection_until_released(qt, view, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    actual = transcript.render_answer

    def delayed(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        return actual(*args, **kwargs)

    monkeypatch.setattr(transcript, "render_answer", delayed)
    source = r"Measured amount $A_c=12$ mg."
    view.append_turn("selection", "assistant", source)
    try:
        until(qt, entered.is_set)
        row = view.rows[0]
        row.browser.setTextCursor(row.browser.document().find("Measured amount"))
        view.resize(572, 590)
        release.set()
        settle_transcript(qt, view)
        assert row.browser.textCursor().selectedText() == "Measured amount"
        assert row.browser.toPlainText() == source and not row.browser._answer_resources
        cursor = row.browser.textCursor()
        cursor.clearSelection()
        row.browser.setTextCursor(cursor)
        until(qt, lambda: row.browser._answer_resources)
        assert view.copy_turn(0) == source
    finally:
        release.set()


def test_qt_decode_failure_leaves_literal_without_unresolved_image(qt, view, monkeypatch):
    from PySide6.QtGui import QImage

    monkeypatch.setattr(QImage, "fromData", staticmethod(lambda *args: QImage()))
    source = "Measured value $x=12$."
    view.append_turn("qt-decoder", "assistant", source)
    settle_transcript(qt, view)
    row = view.rows[0]
    assert row.browser.toPlainText() == source
    assert row._details[0] == ("math_image_decode_failed",)
    assert not row.browser._answer_resources and not list(_image_positions(row.browser))


@pytest.mark.parametrize("close", [False, True], ids=["switch", "close"])
def test_cancel_in_second_batch_reaps_without_stale_delivery(case, qt, replay, monkeypatch, close):
    from gui.pyxcybsim_workbench.widgets.assistant_math_windows import _start_worker

    window, ui, _, calls = case
    ui.navigate(0)
    view = ui.session
    view.append_turn("reused", "assistant", replay)
    settle_transcript(qt, view)
    row = view.rows[0]
    slow = "import sys, time\nsys.stdin.buffer.read()\ntime.sleep(20)\n"
    real_start = renderer._start_math_worker
    children = []

    @contextmanager
    def start(deadline, cancellation):
        if children:
            assert children[-1].poll() == 0
            launch = _start_worker(("-c", slow), deadline, cancellation)
        else:
            launch = real_start(deadline, cancellation)
        with launch as child:
            children.append(child)
            yield child

    monkeypatch.setattr(renderer, "_start_math_worker", start)
    row.more.click()
    until(qt, lambda: len(children) == 2, timeout=20)
    token = view.job[0]
    if close:
        window.close()
    else:
        view.clear()
        view.append_turn("reused", "assistant", "A different response.")
    until(qt, lambda: children[-1].poll() is not None)
    assert token.cancelled and children[-1].poll() != 0
    if not close:
        settle_transcript(qt, view)
        assert view.rows[0].browser.toPlainText() == "A different response."
        assert not view.rows[0].browser._answer_resources
    assert len(children) == 2 and not calls
