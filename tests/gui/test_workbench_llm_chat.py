"""RDX-1 bounded native transcript gate; fake presentation, no provider calls."""
from __future__ import annotations

import json
import time

import pytest
from test_workbench_llm_execution import until
from test_workbench_llm_workflows import qt  # noqa: F401

from gui.pyxcybsim_workbench.widgets.assistant_transcript import (
    MAX_CACHE,
    MAX_ROWS,
    code_blocks,
    create_transcript,
)

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def owned_transcript_lifetime(qt, monkeypatch):  # noqa: F811
    """Dispose standalone test widgets on GUI, never through later worker GC."""
    from PySide6.QtCore import QCoreApplication, QEvent, QThread
    from shiboken6 import isValid, ownedByPython

    original = create_transcript
    owned = []

    def create(*args, **kwargs):
        view = original(*args, **kwargs)
        if ownedByPython(view):
            owned.append(view)
        return view

    monkeypatch.setitem(globals(), 'create_transcript', create)
    yield
    for view in owned:
        if isValid(view):
            assert view.thread() == QThread.currentThread() == qt.thread()
            view.close()
            view.deleteLater()
            QCoreApplication.sendPostedEvents(view, QEvent.Type.DeferredDelete)
            assert not isValid(view)


@pytest.mark.parametrize('scenario', ['local', 'remote', 'switch', 'long', 'delayed', 'upward', 'floating'])
def test_r2_end_to_end_visible_delivery(qt, tmp_path, monkeypatch, scenario):  # noqa: F811
    import threading
    from dataclasses import replace

    from test_workbench_llm_execution import FakeProvider
    from test_workbench_llm_ux1 import workbench

    from core.llm import contracts as c
    from core.llm.providers.base import LLMResponse
    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript

    answer = '# Answer\n' + ('Bounded paragraph\n' * 300 if scenario == 'long' else 'Visible $x^2$ and `2 ** 3`.')
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(self.route_identity.runtime.locality)
            return LLMResponse(answer, kwargs['model'], {})
    window, adapter, _ = workbench(tmp_path, monkeypatch, remote=scenario in ('remote', 'switch'),
                                   factory=lambda r: Provider(r, []))
    if scenario == 'switch':
        remote, _ = adapter.service.state.selected_profile('fixture')
        route = replace(remote.generation, runtime=c.RuntimeIdentity('fixture', '1',
            'http://127.0.0.1:8080', c.Locality.LOCAL, 'fixture', True))
        adapter.service.state.put(replace(remote, profile_id='local-fixture', kind=c.ProfileKind.LOCAL,
            generation=route, embedding=replace(route, operation=c.Operation.EMBEDDING)))
    release = threading.Event()
    actual_render = transcript.render_answer
    if scenario == 'delayed':
        def delayed(*args, **kwargs):
            assert release.wait(8)
            return actual_render(*args, **kwargs)
        monkeypatch.setattr(transcript, 'render_answer', delayed)
    window.resize(1450, 900)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    if scenario == 'floating':
        window._assistant_dock.setFloating(True)
        window._assistant_dock.resize(700, 850)
    until(qt, lambda: not window.property('project_tree_refresh_running'))
    try:
        if scenario == 'upward':
            for i in range(30):
                ui.session.append_turn('prior-' + str(i), 'assistant', 'Earlier answer\n' * 8)
            settle_transcript(qt, ui.session)
            ui.session.verticalScrollBar().setValue(0)
        if scenario == 'switch':
            ui.profile.setCurrentText('local-fixture')
        conversation_id = ui.conversation.conversation_id
        for number in range(2 if scenario == 'switch' else 1):
            if number:
                ui.profile.setCurrentText('fixture')
            ui.question.setPlainText('Synthetic mathematical question ' + str(number))
            ui.chat_send()
            until(qt, lambda: not ui.property('execution_active'))
            if ui._consent_prepared:
                assert len(calls) == number
                ui.consent_accept.click()
                until(qt, lambda: not ui.property('execution_active'))
            assert 'completed' in ui.status.text() and not ui.question.toPlainText()
            assert ui.conversation.conversation_id == conversation_id
            turn = ui.conversation.turns[-1]
            assert turn.text == answer and turn.turn_id == ui.session.model.turns[-1].identity
            release.set()
            settle_transcript(qt, ui.session)
            if scenario == 'upward':
                assert ui.session.new_message.isVisible() and not ui.session._follow
                ui.session.new_message.click()
                settle_transcript(qt, ui.session)
            row = ui.session.rows[len(ui.session.model.turns) - 1]
            assert row.isVisible() and row.geometry().intersects(ui.session.viewport().rect())
            assert row.browser.toPlainText()
            assert ui.session.copy_turn(len(ui.session.model.turns) - 1) == answer
            ui.poll()
            assert len(ui.conversation.turns) == (number + 1) * 2
        if scenario == 'switch':
            assert calls == [c.Locality.LOCAL, c.Locality.REMOTE]
    finally:
        release.set()
        window.close()
        until(qt, lambda: ui.session.job is None, timeout=8)


def memory_bytes():
    import ctypes
    import os
    if os.name != "nt":
        return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ("peak", "working", "peak_paged", "paged",
                "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi")
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    assert psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
    return counters.working


def test_transcript_feasibility_gate(qt):  # noqa: F811
    from PySide6 import __version__
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextCursor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QTextBrowser, QWidget
    view = create_transcript()
    view.resize(680, 800)
    view.show()
    qt.processEvents()
    before = memory_bytes()
    sample = '# Explanation\n**Amounts** and units\n\n| x | y |\n|---|---|\n| 1 | 2 |\n\n' + (
        'A variable length scientific explanation. ' * 30) + '\n```python\nx = 2\n```\n'
    start = time.perf_counter()
    for i in range(1000):
        view.append_turn(str(i), "user" if i % 2 == 0 else "assistant", sample * (1 + i % 3))
    qt.processEvents()
    append_ms = (time.perf_counter() - start) * 1000
    try:
        until(qt, lambda: view.job is None and not view.layout_timer.isActive(), timeout=15)
        assert view.model.rowCount() == 1000
        assert len(view.pool) <= MAX_ROWS
        assert len(view.findChildren(QTextBrowser)) <= MAX_ROWS
        assert len(view.cache) <= MAX_CACHE
        assert not view.timer.isActive()
        # The original is available after the corresponding row is evicted.
        view.verticalScrollBar().setValue(0)
        qt.processEvents()
        assert 999 not in view.rows
        assert view.copy_turn(999) == sample
        assert QApplication.clipboard().text() == sample
        assert view.copy_turn(999, 0) == 'x = 2\n'
        row = view.rows[0]
        row.browser.setFocus()
        row.browser.selectAll()
        QTest.keyClick(row.browser, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        assert QApplication.clipboard().text()
        cursor = row.browser.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        row.browser.setTextCursor(cursor)
        QTest.keyClick(row.browser, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
        assert row.browser.textCursor().hasSelection()
        QTest.keyClick(view, Qt.Key.Key_PageDown)
        qt.processEvents()
        assert view.verticalScrollBar().value() > 0
        resize, keyboard = [], []
        for i in range(80):
            started = time.perf_counter()
            view.resize(680 + i % 2 * 40, 800 + i % 3 * 10)
            qt.processEvents()
            resize.append((time.perf_counter() - started) * 1000)
            started = time.perf_counter()
            QTest.keyClick(view, Qt.Key.Key_PageDown if i % 2 else Qt.Key.Key_PageUp)
            qt.processEvents()
            keyboard.append((time.perf_counter() - started) * 1000)
            assert len(view.pool) <= MAX_ROWS
        report = dict(platform=qt.platformName(), qt=__version__, dpi=view.logicalDpiY(),
            theme=view.style_key(), viewport=[view.viewport().width(), view.viewport().height()],
            turns=1000, append_ms=append_ms, memory_before=before, memory_after=memory_bytes(),
            widgets=len(view.findChildren(QWidget)), documents=len(view.pool), cache=len(view.cache),
            resize_samples_ms=resize, keyboard_event_to_paint_samples_ms=keyboard,
            resize_p95_ms=sorted(resize)[75], keyboard_p95_ms=sorted(keyboard)[75])
        print('RDX1_FEASIBILITY=' + json.dumps(report))
        assert sorted(resize)[75] < 50
        assert sorted(keyboard)[75] < 100
        view.cancel_render()
        view.clear()
        until(qt, lambda: view.job is None, timeout=5)
        assert not view.model.turns and not view.cache
    finally:
        view.cancel_render()
        view.close()


def test_math_theme_cancellation_and_copy(qt, tmp_path):  # noqa: F811
    from PySide6.QtGui import QColor, QPalette
    text = r"$$C_p=\frac{A_c}{V_c}, \qquad A_{\mathrm{total}}=A_c+A_p+A_{\mathrm{dep}}$$"
    view = create_transcript()
    view.resize(700, 800)
    view.show()
    view.append_turn("math", "assistant", text)
    try:
        until(qt, lambda: bool(view.cache), timeout=20)
        until(qt, lambda: view.rows[0].stamp[1])
        assert '<img' in view.rows[0].browser.toHtml()
        assert next(iter(view.cache.values())).images
        assert view.copy_turn(0) == text
        view.grab().save(str(tmp_path / "native-math-light.png"))
        palette = view.palette()
        palette.setColor(QPalette.ColorRole.Text, QColor('#eeeeee'))
        palette.setColor(QPalette.ColorRole.Base, QColor('#202020'))
        view.setPalette(palette)
        until(qt, lambda: bool(view.cache) and view.job is None, timeout=20)
        until(qt, lambda: view.rows[0].stamp[1])
        assert all(key[2][0] == '#eeeeee' for key in view.cache)
        assert next(iter(view.cache.values())).images
        view.grab().save(str(tmp_path / "native-math-dark.png"))
        print("RDX1_CAPTURES=" + str(tmp_path))
        view.append_turn("late", "assistant", text)
        qt.processEvents()
        view.clear()
        until(qt, lambda: view.job is None, timeout=5)
        assert not view.cache and not view.model.turns
        assert not view.timer.isActive()
        assert code_blocks('```python\nx=1\n```') == ('x=1\n',)
    finally:
        view.close()


def test_cancelled_render_cannot_restore_cleared_text(qt, monkeypatch):  # noqa: F811
    import threading

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import RenderedAnswer
    entered, release = threading.Event(), threading.Event()
    def delayed(text, token, **kwargs):
        entered.set()
        release.wait(5)
        return RenderedAnswer("<p>stale work</p>")
    monkeypatch.setattr(transcript, "render_answer", delayed)
    view = create_transcript()
    view.resize(600, 800)
    view.show()
    view.append_turn("old", "assistant", "old text")
    try:
        until(qt, entered.is_set)
        started = time.perf_counter()
        view.clear()
        qt.processEvents()
        elapsed = (time.perf_counter() - started) * 1000
        assert elapsed < 100
        assert view.empty.isVisible() and not view.rows
        release.set()
        until(qt, lambda: view.job is None)
        assert not view.cache and not view.model.turns and not view.timer.isActive()
        print("RDX1_CANCEL_VISUAL_EVENT_MS=" + str(elapsed))
    finally:
        release.set()
        view.close()


def test_chat_surface_attachment_audit_and_native_themes(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QFileDialog, QInputDialog, QPlainTextEdit
    from test_workbench_llm_execution import FakeProvider
    from test_workbench_llm_ux1 import workbench

    from core.llm.providers.base import LLMResponse
    answer = ('## Model explanation\nThe two amounts exchange material.\n\n'
              r'$$C_p=\frac{A_c}{V_c}, \qquad A_{\mathrm{total}}=A_c+A_p+A_{\mathrm{dep}}$$'
              '\n\n**Review the source** before applying any change.\n'
              '```python\nCp = Ac / Vc\n```\n| State | Unit |\n|---|---|\n| Ac | mg |')
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(answer, kwargs['model'], {})
    window, adapter, _ = workbench(tmp_path, monkeypatch, factory=lambda route: Provider(route, calls))
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    dock = window._assistant_dock
    dock.setFloating(True)
    dock.resize(720, 920)
    until(qt, lambda: not window.property('project_tree_refresh_running'))
    qt.processEvents()
    assert not calls and not ui.session.model.turns
    assert ui.session.empty.isVisible() and not ui.egress.isVisible()
    assert not ui.tabs.tabBar().isVisible()
    assert not ui.session.findChildren(QPlainTextEdit)
    window.grab().save(str(tmp_path / 'empty-main.png'))
    ui.grab().save(str(tmp_path / 'empty-chat.png'))
    external = tmp_path / 'explicit.txt'
    external.write_text('Explicitly chosen external context.', encoding='utf-8')
    monkeypatch.setattr(QFileDialog, 'getOpenFileNames', lambda *a, **k: ([str(external)], ''))
    monkeypatch.setattr(QInputDialog, 'getText', lambda *a, **k: (_ for _ in ()).throw(AssertionError('normal attachment must not request a range')))
    ui.choose_attachment()
    until(qt, lambda: not ui.property('execution_active'))
    assert len(ui._attachments) == 1 and not calls
    assert ui.attachment_button.text() == 'explicit.txt'
    assert ui._attachments[0].start == 0
    ui.question.setPlainText('Explain the model and its units.')
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property('execution_active'), timeout=8)
    assert len(calls) == 1
    assert [turn.role for turn in ui.session.model.turns] == ['user', 'assistant']
    assert ui.session.model.turns[-1].markdown == answer
    assert ui.session.copy_turn(1) == answer
    assert ui.session.copy_turn(1, 0) == 'Cp = Ac / Vc\n'
    assert not ui.timer.isActive() and not ui.activity_timer.isActive()
    assert not ui.session.findChildren(QPlainTextEdit)
    try:
        for theme in ('light', 'dark'):
            window.findChild(QAction, 'action_theme_' + theme).trigger()
            qt.processEvents()
            until(qt, lambda: ui.session.job is None and not ui.session.layout_timer.isActive() and
                  any(value.images for value in ui.session.cache.values()), timeout=20)
            assert any(value.images for value in ui.session.cache.values())
            from PySide6.QtGui import QColor
            foreground, background = ui.session.style_key()[:2]
            assert abs(QColor(foreground).lightness() - QColor(background).lightness()) > 120
            if theme == 'dark':
                assert QColor(foreground).lightness() > 150
            ui.grab().save(str(tmp_path / f'chat-{theme}.png'))
        ui.show_audit_records()
        assert ui.audit_session.isVisible() and not ui.session.isVisible()
        assert len(ui._session_cards) >= 3
        assert 'Exact' in ui.audit_details.tabText(0)
        ui.chat_button.click()
        assert ui.session.isVisible()
        ui.remove_snapshot(ui._attachments[0])
        assert not ui._attachments and len(calls) == 1
        assert not (adapter.service.state.locations.user / 'history').exists()
        print('RDX1_SURFACE_CAPTURES=' + str(tmp_path))
    finally:
        window.close()


def test_transcript_scroll_anchor_and_paged_original(qt):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    view = create_transcript()
    view.resize(600, 600)
    view.show()
    text = 'Long original text\n' * 700
    for i in range(50):
        view.append_turn(str(i), 'assistant', text)
    try:
        qt.processEvents()
        view.verticalScrollBar().setValue(0)
        until(qt, lambda: 0 in view.rows)
        row = view.rows[0]
        assert row.more.isVisible()
        row.more.click()
        assert 0 in view.expanded and view.copy_turn(0) == text
        view.append_turn('later', 'assistant', 'New reply')
        qt.processEvents()
        assert view.verticalScrollBar().value() == 0
        assert view.new_message.isVisible()
        QTest.keyClick(view, Qt.Key.Key_End)
        qt.processEvents()
        assert view.verticalScrollBar().value() == view.verticalScrollBar().maximum()
        assert len(view.pool) <= MAX_ROWS
    finally:
        view.close()


@pytest.mark.parametrize(('notation', 'diagnostic'), [
    (r'\input{x}', 'math_unsupported_command'),
    (r'\notallowed{x}', 'math_parse_failure'),
    (r'\frac{a}', 'math_parse_failure'),
    ('x' * 1900, 'math_resource_limit'),
])
def test_math_fallback_reasons_and_original(notation, diagnostic):
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import render_answer
    result = render_answer('$' + notation + '$')
    assert not result.images and diagnostic in result.diagnostics
    assert notation in result.markup and '[math fallback]' not in result.markup


def test_math_timeout_is_bounded_and_reported(monkeypatch):
    from contextlib import contextmanager

    from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer
    from gui.pyxcybsim_workbench.widgets.assistant_math_windows import _start_worker

    exchange = renderer._read_worker_reply
    children = []

    @contextmanager
    def start(deadline, cancellation):
        with _start_worker(("-c", "import time\ntime.sleep(10)\n"), deadline, cancellation) as child:
            children.append(child)
            yield child

    def short_exchange(process, request, deadline, cancellation):
        return exchange(process, request, min(deadline, time.monotonic() + .025), cancellation)

    monkeypatch.setattr(renderer, '_start_math_worker', start)
    monkeypatch.setattr(renderer, '_read_worker_reply', short_exchange)
    result = renderer.render_answer('$x^2$')
    assert len(children) == 1 and children[0].poll() not in (None, 0)
    assert not result.images and result.diagnostics == ('math_timeout',)
    assert '$x^2$' in result.markup


def test_copy_menu_keeps_original_across_row_recycling_and_is_bounded(qt, monkeypatch):  # noqa: F811
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QInputDialog, QMenu
    original = '# Original\n' + ''.join(f'```python\nblock_{i}\n```\n' for i in range(64))
    view = create_transcript()
    view.resize(600, 800)
    view.show()
    try:
        for chosen in ('Copy original Markdown', 'Choose another code block…'):
            view.clear()
            view.append_turn('old', 'assistant', original)
            until(qt, lambda: 0 in view.rows)
            failures = []
            def select_action(chosen=chosen, failures=failures):
                menu = QApplication.activePopupWidget()
                try:
                    assert isinstance(menu, QMenu)
                    actions = menu.actions()
                    assert len(actions) <= 35
                    view.clear()
                    view.append_turn('new', 'assistant', 'replacement')
                    qt.processEvents()
                    next(action for action in actions if action.text() == chosen).trigger()
                except Exception as exc:
                    failures.append(repr(exc))
                finally:
                    if menu is not None:
                        menu.close()
            monkeypatch.setattr(QInputDialog, 'getInt', lambda *a, **k: (64, True))
            QTimer.singleShot(0, select_action)
            view.rows[0].copy_menu()
            assert not failures
            assert QApplication.clipboard().text() == (original if chosen == 'Copy original Markdown' else 'block_63\n')
    finally:
        view.close()


def test_compact_remote_confirmation_keeps_exact_payload_and_decline(qt, tmp_path, monkeypatch):  # noqa: F811
    from test_workbench_llm_execution import setup, widget
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(700, 850)
    panel.show()
    ui = panel.execution
    ui.question.setPlainText('Only this deliberate request')
    try:
        ui.normal_send_button.click()
        until(qt, lambda: ui._consent_prepared is not None and not ui.property('execution_active'))
        text = privacy = ui.consent_summary.text()
        exact = ui.preview.toPlainText()
        assert 'https://fixture.invalid' in text and 'No additional fallback' in text
        assert 'Explicit history: 0' in privacy and 'history saving disabled' in privacy
        assert 'Only this deliberate request' in exact
        assert not ui.consent_accept.isDefault() and not ui.consent_accept.autoDefault()
        assert ui.consent.isVisible() and not calls
        ui.consent.grab().save(str(tmp_path / 'remote-consent.png'))
        ui.consent_decline.click()
        assert not calls and ui.prepared is None and not ui.egress.isChecked()
        assert not ui.session.model.turns  # Declined preparation is not an accepted message.
        print('RDX1_CONSENT_CAPTURE=' + str(tmp_path / 'remote-consent.png'))
    finally:
        panel.close()


def settle_transcript(app, view):
    """Drain layouts and the single worker, including its queued next layout."""
    for _ in range(3):
        until(app, lambda: view.job is None and not view.layout_timer.isActive(), timeout=15)
        app.processEvents()


def _assert_transcript_markers_visible(view, expected):
    """Structural visibility oracle; screenshot review remains a separate gate."""
    from PySide6.QtGui import QTextCursor
    for index, marker in expected:
        assert index in view.rows, f"Visible committed row {index} was not materialized"
        row = view.rows[index]
        assert row.isVisible() and row.geometry().intersects(view.viewport().rect())
        assert marker in row.browser.toPlainText()
        cursor = row.browser.document().find(marker)
        assert not cursor.isNull()
        cursor.setPosition(cursor.selectionStart(), QTextCursor.MoveMode.MoveAnchor)
        position = row.browser.cursorRect(cursor)
        assert row.browser.viewport().visibleRegion().intersects(position)
        assert view.viewport().rect().contains(row.browser.viewport().mapTo(view.viewport(), position.topLeft()))


def test_tall_answer_then_short_exchange_is_materialized(qt, tmp_path):  # noqa: F811
    """Regression: a tall preceding row must not hide the next short Q/A."""
    view = create_transcript()
    view.resize(680, 620)
    view.show()
    long_answer = '# A1-LONG\n' + ''.join(
        f'### Scientific section {i}\n- Amount, concentration and volume have different units.\n'
        for i in range(18))
    try:
        view.append_turn('q1', 'user', 'Q1-FIRST: Explain this example.')
        view.append_turn('a1', 'assistant', long_answer)
        settle_transcript(qt, view)
        assert view.heights[1] < view.viewport().height()  # D2 compact preview has bounded height.
        assert view.rows[1].more.text() == "Show more"
        view.append_turn('q2', 'user', 'Q2-ESPANOL: Continúa en español.')
        view.append_turn('a2', 'assistant', 'A2-ESPANOL: Sí, revisemos las unidades.')
        settle_transcript(qt, view)
        expected = ((2, 'Q2-ESPANOL'), (3, 'A2-ESPANOL'))
        _assert_transcript_markers_visible(view, expected)
        for action in ('top', 'bottom', 'hide-show'):
            if action == 'top':
                view.verticalScrollBar().setValue(0)
            elif action == 'bottom':
                view.scroll_to_end()
            else:
                view.hide()
                qt.processEvents()
                view.show()
            settle_transcript(qt, view)
            if action != 'top':
                _assert_transcript_markers_visible(view, expected)
        assert view.copy_turn(1) == long_answer
        assert view.grab().save(str(tmp_path / 'tall-answer-short-followup.png'))
        print('R3_TALL_SHORT_CAPTURE=' + str(tmp_path / 'tall-answer-short-followup.png'))
    finally:
        view.close()
        settle_transcript(qt, view)


def test_delayed_height_resize_and_recycling_keep_latest_rows(qt, monkeypatch):  # noqa: F811
    import threading

    from PySide6.QtWidgets import QTextBrowser

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript

    actual = transcript.render_answer
    started, release = threading.Event(), threading.Event()

    def delayed(text, token, **kwargs):
        if 'A1-DELAYED' in text:
            started.set()
            assert release.wait(10)
        return actual(text, token, **kwargs)

    monkeypatch.setattr(transcript, 'render_answer', delayed)
    view = create_transcript()
    view.resize(680, 650)
    view.show()
    long_answer = '### A1-DELAYED: Scientific section\n' * 22
    try:
        for index in range(40):
            view.append_turn(str(index), 'user' if index % 2 == 0 else 'assistant', f'Previous turn {index}.')
        view.append_turn('q1-delayed', 'user', 'Q1-DELAYED: Explain the sections.')
        view.append_turn('a1-delayed', 'assistant', long_answer)
        until(qt, started.is_set, timeout=8)
        plain_height = view.heights[41]
        view.append_turn('q2-delayed', 'user', 'Q2-LATEST: Continúa en español.')
        view.append_turn('a2-delayed', 'assistant', 'A2-LATEST: Sí; conservamos el texto.')
        for width in (380, 740, 680):
            view.resize(width, 650)
            qt.processEvents()
            assert len(view.pool) <= MAX_ROWS
        release.set()
        settle_transcript(qt, view)
        assert view.heights[41] <= max(plain_height, view.viewport().height())
        assert any(key[0] == 'a1-delayed' for key in view.cache)
        expected = ((42, 'Q2-LATEST'), (43, 'A2-LATEST'))
        _assert_transcript_markers_visible(view, expected)
        for width, height in ((360, 500), (740, 720), (490, 600), (680, 650)):
            view.resize(width, height)
            settle_transcript(qt, view)
            _assert_transcript_markers_visible(view, expected)
            assert view._follow and view.verticalScrollBar().value() == view.verticalScrollBar().maximum()
            assert len(view.pool) <= MAX_ROWS and len(view.cache) <= MAX_CACHE
            assert len(view.findChildren(QTextBrowser)) <= MAX_ROWS
        view.verticalScrollBar().setValue(0)
        settle_transcript(qt, view)
        assert 41 not in view.rows
        view.scroll_to_end()
        settle_transcript(qt, view)
        _assert_transcript_markers_visible(view, expected)
        assert view.copy_turn(41) == long_answer
        assert view.job is None and not view.layout_timer.isActive() and not view.timer.isActive()
    finally:
        release.set()
        view.close()
        settle_transcript(qt, view)


@pytest.mark.parametrize(('original', 'expected', 'blocks'), [
    ('# Answer\n**Power** example:\n```python\nresult = 2 ** 3\nmessage = "`value`"\n# Keep this code comment\n```\n',
     'Answer\nPower example:\nresult = 2 ** 3\nmessage = "`value`"\n# Keep this code comment\n',
     ('result = 2 ** 3\nmessage = "`value`"\n# Keep this code comment\n',)),
    ('## Adjacent\n- **first**\n  ```python\n    # α comment\n    result = 2 ** 3\n  ```\n'
     'After `**literal** # _x_ \\path` and ``"`value`"``.\n```text\n\t# β\n\\gamma\n```\n',
     'Adjacent\n- first\n    # α comment\n    result = 2 ** 3\n'
     'After **literal** # _x_ \\path and "`value`".\n\t# β\n\\gamma\n',
     ('    # α comment\n    result = 2 ** 3\n', '\t# β\n\\gamma\n')),
    ('**Unicode α** and $x_{i} ** 2$; \\(\\alpha_1 + \\beta\\).\n'
     '$$\n\\frac{dA_c}{dt} = -k A_c\n$$\n[Reference](https://example.invalid)\n',
     'Unicode α and $x_{i} ** 2$; \\(\\alpha_1 + \\beta\\).\n'
     '$$\n\\frac{dA_c}{dt} = -k A_c\n$$\nReference\n', ()),
    ('Before\n````python\nx = "```"\n# keep\n````\n~~~text\n**literal**\n~~~\n',
     'Before\nx = "```"\n# keep\n**literal**\n', ('x = "```"\n# keep\n', '**literal**\n')),
    ('Prose\n    # indented `code`\n    x = 2 ** 3\n```python\n# unfinished\nx = "`α`"',
     'Prose\n    # indented `code`\n    x = 2 ** 3\n```python\n# unfinished\nx = "`α`"', ()),
    ('```python\r\n    # comment\r\n    path = "C:\\α"\r\n```\r\n',
     '    # comment\r\n    path = "C:\\α"\r\n', ('    # comment\r\n    path = "C:\\α"\r\n',)),
    ('Unfinished math $x ** 2 + **y', 'Unfinished math $x ** 2 + **y', ()),
])
def test_copy_response_literals_clipboard(qt, original, expected, blocks):  # noqa: F811
    view = create_transcript()
    try:
        view.append_turn('literal', 'assistant', original)
        assert view.copy_turn(0, 'response') == expected
        assert qt.clipboard().text() == expected
        assert view.copy_turn(0) == original
        assert qt.clipboard().text() == original
        for index, block in enumerate(blocks):
            assert view.copy_turn(0, index) == block
            assert qt.clipboard().text() == block
        assert not view.pool and not view.cache  # Copy has no render dependency.
    finally:
        view.close()


def test_copy_response_folded_evicted_and_bounded_fallback(qt):  # noqa: F811
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import MAX_TEXT
    from gui.pyxcybsim_workbench.widgets.assistant_transcript import response_text
    code = '    # keep α\n    result = 2 ** 3\n    message = "`value`"\n'
    original = '# Answer\n' + 'paragraph\n' * 700 + '```python\n' + code + '```\n'
    expected = 'Answer\n' + 'paragraph\n' * 700 + code
    view = create_transcript()
    view.resize(600, 600)
    view.show()
    try:
        view.append_turn('folded', 'assistant', original)
        until(qt, lambda: 0 in view.rows)
        view.rows[0].more.click()
        assert 0 in view.expanded
        assert view.copy_turn(0, 'response') == expected == qt.clipboard().text()
        for index in range(50):
            view.append_turn(str(index), 'assistant', 'Other response')
        view.scroll_to_end()
        until(qt, lambda: 0 not in view.rows)
        assert view.copy_turn(0, 'response') == expected == qt.clipboard().text()
        assert view.copy_turn(0, 0) == code == qt.clipboard().text()
        assert view.copy_turn(0) == original == qt.clipboard().text()
        oversized = '**literal** ' * (MAX_TEXT // 10)
        assert response_text(oversized) == oversized
        assert response_text('*' * 4001) == '*' * 4001
    finally:
        view.close()
        settle_transcript(qt, view)


@pytest.mark.parametrize('reading_earlier', [False, True])
def test_delayed_render_preserves_reader_intent(qt, monkeypatch, reading_earlier):  # noqa: F811
    import bisect
    import threading

    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtTest import QTest

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
    actual = transcript.render_answer
    started, release = threading.Event(), threading.Event()
    def delayed(text, token, **kwargs):
        started.set()
        assert release.wait(5)
        return actual(text, token, **kwargs)
    monkeypatch.setattr(transcript, 'render_answer', delayed)
    view = create_transcript()
    view.resize(680, 800)
    view.show()
    qt.processEvents()
    try:
        for i in range(20):
            view.append_turn(str(i), 'assistant', '# Section heading\n\n' * 20 if i == 19 else 'Short answer.')
        qt.processEvents()
        assert started.wait(1)
        bar = view.verticalScrollBar()
        assert bar.value() == bar.maximum() and view._follow
        if reading_earlier:
            QTest.keyClick(view, Qt.Key.Key_PageUp)
            qt.processEvents()
            assert not view._follow
        anchor = bisect.bisect_right(view.offsets, bar.value()) - 1
        delta = bar.value() - view.offsets[anchor]
        release.set()
        settle_transcript(qt, view)
        if reading_earlier:
            assert not view._follow and bar.value() == view.offsets[anchor] + delta
        else:
            assert view._follow and bar.value() == bar.maximum()
        for i in range(4):
            view.append_turn(f'new-{i}', 'assistant', '# Additional answer\n\n' * (10 + i))
            view.resize(680 + 20 * (i % 2), 800 + 10 * i)
            view.schedule()
            settle_transcript(qt, view)
            if reading_earlier:
                assert not view._follow and bar.value() == view.offsets[anchor] + delta
                assert view.new_message.isVisible()
            else:
                assert view._follow and bar.value() == bar.maximum()
                assert not view.new_message.isVisible()
        palette = view.palette()
        palette.setColor(QPalette.ColorRole.Text, QColor('#eeeeee'))
        view.setPalette(palette)
        settle_transcript(qt, view)
        original_style = view.style_key()
        monkeypatch.setattr(view, 'style_key', lambda: (*original_style[:2], 144, *original_style[3:]))
        view.schedule()
        settle_transcript(qt, view)
        assert view._follow != reading_earlier
        if reading_earlier:
            assert bar.value() == view.offsets[anchor] + delta
            view.new_message.click()
            settle_transcript(qt, view)
        assert view._follow and bar.value() == bar.maximum()
        assert not view.new_message.isVisible()
    finally:
        release.set()
        view.close()
        settle_transcript(qt, view)


@pytest.mark.parametrize('trigger', ['retry', 'content', 'theme', 'dpi', 'clear'])
def test_explicit_render_cancel_requires_new_trigger(qt, monkeypatch, trigger):  # noqa: F811
    import threading

    from PySide6.QtGui import QColor, QPalette

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import RenderedAnswer
    started, release = threading.Event(), threading.Event()
    calls, activity = [], []
    def controlled(text, token, **kwargs):
        calls.append((text, kwargs))
        started.set()
        assert release.wait(5)
        return RenderedAnswer('<p>STALE</p>' if token.cancelled else '<p>fresh</p>')
    monkeypatch.setattr(transcript, 'render_answer', controlled)
    view = create_transcript()
    view.activityChanged.connect(activity.append)
    view.resize(680, 800)
    view.show()
    view.append_turn('cancel', 'assistant', '$x^2$')
    qt.processEvents()
    assert started.wait(1) and len(calls) == 1
    try:
        view.cancel_render()
        assert activity == [True, False]
        for i in range(3):
            view.resize(680 + i, 800)
            view.schedule()
            qt.processEvents()
        assert len(calls) == 1
        release.set()
        settle_transcript(qt, view)
        for _ in range(3):
            view.schedule()
            qt.processEvents()
        assert len(calls) == 1 and activity == [True, False]
        assert view.job is None and not view.timer.isActive()
        assert not view.cache and 'STALE' not in view.rows[0].browser.toPlainText()
        if trigger == 'retry':
            view.retry_render()
        elif trigger == 'content':
            view.append_turn('new', 'assistant', '$y^2$')
        elif trigger == 'theme':
            palette = view.palette()
            palette.setColor(QPalette.ColorRole.Text, QColor('#eeeeee'))
            view.setPalette(palette)
        elif trigger == 'dpi':
            style = view.style_key()
            monkeypatch.setattr(view, 'style_key', lambda: (*style[:2], 144, *style[3:]))
            view.schedule()
        else:
            view.clear()
            view.append_turn('replacement', 'assistant', '$z^2$')
        settle_transcript(qt, view)
        assert len(calls) > 1 and activity[-1] is False
        assert view.cache and all('STALE' not in value.markup for value in view.cache.values())
        if trigger == 'theme':
            assert all(key[2][0] == '#eeeeee' for key in view.cache)
        if trigger == 'dpi':
            assert all(key[2][2] == 144 for key in view.cache)
        if trigger == 'clear':
            assert all(key[0] == 'replacement' for key in view.cache)
        assert view.job is None and not view.timer.isActive()
    finally:
        release.set()
        view.close()
        settle_transcript(qt, view)


def test_assistant_cancel_and_destroy_does_not_restart_render(qt, tmp_path, monkeypatch):  # noqa: F811
    import threading

    from shiboken6 import delete
    from test_workbench_llm_execution import setup, widget

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import RenderedAnswer
    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    calls, activity = [], []
    def controlled(text, token, **kwargs):
        calls.append(text)
        started.set()
        release.wait(5)
        finished.set()
        return RenderedAnswer('<p>late</p>')
    monkeypatch.setattr(transcript, 'render_answer', controlled)
    adapter, provider_calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(700, 850)
    panel.show()
    panel.execution.chat_button.click()
    view = panel.execution.session
    view.activityChanged.connect(activity.append)
    view.append_turn('close', 'assistant', '$x^2$')
    try:
        until(qt, started.is_set)
        panel.execution.cancel()
        assert activity == [True, False] and not provider_calls
    finally:
        panel.close()
        delete(panel)
        release.set()
    assert finished.wait(1)
    for _ in range(5):
        qt.processEvents()
    assert len(calls) == 1 and activity == [True, False] and not provider_calls
