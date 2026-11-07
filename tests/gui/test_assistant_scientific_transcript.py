"""Native Qt presentation using the real renderer and synthetic conversations."""
from __future__ import annotations

import base64

import pytest
from test_assistant_scientific_rendering import (
    BOXED_SYSTEM,
    COPIED_SMOKE_BLOCKS,
    LONG_EQUATION,
    _rgba_png,
)

from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer
from gui.pyxcybsim_workbench.widgets.assistant_transcript import (
    MAX_CACHE,
    MAX_ROWS,
    create_transcript,
)
from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_chat import settle_transcript
from tests.gui.test_workbench_llm_execution import until
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox
WIDE_EQUATION = LONG_EQUATION + r",\quad \mathrm{AUC}_{0-\infty}=\int_{0}^{\infty}C_p(t)\,dt"


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_scientific_conversation_geometry_and_capture(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QFontMetricsF, QPalette, QTextCursor, QTextImageFormat
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QToolButton

    window, ui, _, calls = case
    dock = window._assistant_dock
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock.setFloating(floating)
    if not floating:
        window.resize(1840, 900)
        for name in ("quick_toggle_project_tree", "quick_toggle_monitor"):
            button = window.findChild(QToolButton, name)
            if button.isChecked():
                button.click()
    (dock if floating else window).activateWindow()
    ui.navigate(0)
    view = ui.session
    first = r"Let $A_c$ and $A_p$ denote central and peripheral amounts." "\n\n" r"\[" + BOXED_SYSTEM + r"\]"
    second = "The trapezoid estimate and the integral use different endpoints.\n\n" r"\[" + WIDE_EQUATION + r"\]"
    original = ui.conversation
    view.append_turn("boxed-pk", "assistant", first)
    view.append_turn("wide-auc", "assistant", second)
    for width in (425, 820):
        if floating:
            dock.resize(width, 820)
        else:
            window.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
        until(qt, lambda: view.job is None and all(
            i in view.rows and view.rows[i].stamp[1] for i in (0, 1)), timeout=20)
        settle_transcript(qt, view)
        first_row, wide_row = view.rows[0], view.rows[1]
        first_value, wide_value = [view.cache[row.stamp[0]] for row in (first_row, wide_row)]
        assert len(first_value.images) == 3 and len(wide_value.images) == 1
        assert not first_value.diagnostics and not wide_value.diagnostics
        palette = first_row.browser.palette()
        assert abs(palette.color(QPalette.ColorRole.Text).lightness()
                   - palette.color(QPalette.ColorRole.Base).lightness()) > 120
        assert first_row.stamp[0][2][5] == first_row.browser.devicePixelRatioF() == dock.devicePixelRatioF()
        first_inline = first_row.browser.document().find("\ufffc")
        image_format = first_inline.charFormat().toImageFormat()
        assert image_format.verticalAlignment() == QTextImageFormat.VerticalAlignment.AlignBaseline
        assert abs(QFontMetricsF(image_format.font()).descent() - first_value.descents[0][1]) < 1.5
        assert first_row.geometry().bottom() < wide_row.geometry().top()
        print("UX2M_GEOMETRY=", [
            (row.browser.viewport().width(), row.browser.viewport().height(), row.browser.document().size().toTuple(),
             row.browser.horizontalScrollBar().maximum(), row.browser.verticalScrollBar().maximum())
            for row in (first_row, wide_row)
        ])
        assert first_row.browser.verticalScrollBar().maximum() == 0
        assert wide_row.browser.verticalScrollBar().maximum() == 0

        horizontal = wide_row.browser.horizontalScrollBar()
        if width == 425:
            narrow = wide_row.browser.viewport().width()
            assert horizontal.isVisible() and horizontal.maximum() > 0
            assert wide_row.render_notice.isVisible() and "horizontally" in wide_row.render_notice.text()
            horizontal.setFocus()
            QTest.keyClick(horizontal, Qt.Key.Key_Right)
            assert horizontal.value() > 0
            QTest.keyClick(horizontal, Qt.Key.Key_End)
            assert horizontal.value() == horizontal.maximum()
            end_capture = tmp_path / f"ux2-m-{theme}-{floating}-narrow-right.png"
            assert dock.grab().save(str(end_capture))
            print(f"UX2M_CAPTURE={end_capture}")
            horizontal.setValue(0)
        else:
            assert wide_row.browser.viewport().width() > narrow + 100
            assert not horizontal.maximum()
            assert not wide_row.render_notice.isVisible()
        first_row.browser.setFocus()
        first_row.browser.moveCursor(QTextCursor.MoveOperation.Start)
        QTest.keyClick(first_row.browser, Qt.Key.Key_End, Qt.KeyboardModifier.ShiftModifier)
        assert "Let " in first_row.browser.textCursor().selectedText()
        first_row.browser.moveCursor(QTextCursor.MoveOperation.Start)
        assert view.copy_turn(0) == view.copy_turn(0, "response") == first == qt.clipboard().text()
        assert view.copy_turn(1) == second
        capture = tmp_path / f"ux2-m-{theme}-{floating}-{width}.png"
        assert dock.grab().save(str(capture))
        print(f"UX2M_CAPTURE={capture}; QPA={qt.platformName()}; DPR={dock.devicePixelRatioF()}; "
              f"logical_dpi={first_row.browser.logicalDpiY()}; viewport_width={wide_row.browser.viewport().width()}")
    assert ui.conversation is original and not calls and ui._job is None


def test_qt_checks_actual_png_size_before_decode(qt, monkeypatch):
    from PySide6.QtGui import QImage

    calls = []
    decode = QImage.fromData

    def record_decode(*args):
        calls.append(args)
        return decode(*args)

    monkeypatch.setattr(QImage, "fromData", staticmethod(record_decode))
    encoded = base64.b64encode(_rgba_png(512, 512)).decode("ascii")
    render = renderer.RenderedAnswer("<p>original</p>", images=(("assistant-math:0", encoded, 1, 1),))
    browser = renderer.create_answer_browser(render)
    try:
        print(f"UX2M_QT_PREDECODE_QPA={qt.platformName()}; DPR={browser.devicePixelRatioF()}")
        assert browser.toPlainText() == "original"
        assert not calls and not browser._answer_resources
    finally:
        browser.deleteLater()


def test_row_recycling_releases_real_images_and_keeps_original_copy(qt):
    from PySide6.QtCore import QCoreApplication, QEvent

    view = create_transcript()
    view.resize(520, 600)
    view.show()
    code = "equation = '$x$' # literal α\n"
    source = r"\[" + BOXED_SYSTEM + r"\]" + "\n````python\n" + code + "````\n"
    try:
        view.append_turn("reuse", "assistant", source)
        until(qt, lambda: 0 in view.rows and view.rows[0].browser._answer_resources, timeout=20)
        for i in range(50):
            view.append_turn(f"later-{i}", "assistant", f"Later turn {i}")
        view.scroll_to_end()
        until(qt, lambda: 0 not in view.rows and len(view.rows) > 1)
        assert all(not row.browser._answer_resources for row in view.pool)
        assert len(view.pool) <= MAX_ROWS and len(view.cache) <= MAX_CACHE
        assert view.copy_turn(0) == source and view.copy_turn(0, 0) == code
        assert BOXED_SYSTEM in view.copy_turn(0, "response")
        view.clear()
        other = "Z" * len(source)
        view.append_turn("reuse", "assistant", other)
        until(qt, lambda: 0 in view.rows and view.rows[0].stamp[1], timeout=20)
        assert view.rows[0].browser.toPlainText() == other
        assert not view.rows[0].browser._answer_resources
    finally:
        view.close()
        view.deleteLater()
        QCoreApplication.sendPostedEvents(view, QEvent.Type.DeferredDelete)


def test_actual_browser_font_and_palette_rebuild_math_cache(qt):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtGui import QColor, QFont, QPalette

    view = create_transcript()
    view.resize(600, 500)
    view.show()
    try:
        view.append_turn("style", "assistant", r"The response is $\frac{A_c}{V_c}$.")
        until(qt, lambda: 0 in view.rows and view.rows[0].stamp[1], timeout=20)
        row = view.rows[0]
        before = row.stamp[0]
        old_width = view.cache[before].images[0][2]
        font = QFont(row.browser.font())
        font.setPointSizeF(view.style_key()[4] + 5)
        palette = row.browser.palette()
        palette.setColor(QPalette.ColorRole.Text, QColor("#ededed"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#202020"))
        row.browser.setFont(font)
        row.browser.setPalette(palette)
        until(qt, lambda: row.stamp[1] and row.stamp[0] != before and view.job is None, timeout=20)
        after = row.stamp[0]
        assert before not in view.cache
        assert after[2][0] == "#ededed" and after[2][3] != before[2][3]
        assert after[2][4] == font.pointSizeF() and view.cache[after].images[0][2] > old_width
    finally:
        view.close()
        view.deleteLater()
        QCoreApplication.sendPostedEvents(view, QEvent.Type.DeferredDelete)


def test_tall_formula_can_be_read_through_the_bounded_keyboard_reader(qt):
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtGui import QFont
    from PySide6.QtTest import QTest

    row_source = r"\frac{\frac{A_c}{V_c}}{\frac{A_p}{V_p}} &= C_p"
    source = r"\[\boxed{\begin{aligned}" + r"\\".join([row_source] * 6) + r"\end{aligned}}\]"
    view = create_transcript()
    view.setFont(QFont("Segoe UI", 12))
    view.resize(510, 360)
    view.show()
    try:
        view.append_turn("tall", "assistant", source)
        until(qt, lambda: 0 in view.rows and view.rows[0].stamp[1], timeout=20)
        row = view.rows[0]
        assert view.cache[row.stamp[0]].images
        assert row.more.isVisible()
        row.more.click()
        until(qt, lambda: row.reading_bar.isVisible() and row.more.text() == "Show less")
        vertical = row.browser.verticalScrollBar()
        assert vertical.maximum() > 0
        while vertical.value() < vertical.maximum():
            previous = vertical.value()
            QTest.keyClick(row.browser, Qt.Key.Key_PageDown)
            assert vertical.value() > previous
        assert view.copy_turn(0) == source
    finally:
        view.close()
        view.deleteLater()
        QCoreApplication.sendPostedEvents(view, QEvent.Type.DeferredDelete)


def test_fake_send_survives_renderer_failure_and_local_retry(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from core.llm.providers.base import LLMResponse
    from gui.pyxcybsim_workbench.widgets import assistant_rendering
    from tests.gui.test_workbench_llm_execution import FakeProvider, setup, widget

    answer = "The system is given by\n" + r"\[" + BOXED_SYSTEM + r"\]"
    calls = []

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs["model"])
            return LLMResponse(answer, kwargs["model"], {})

    real_typeset = assistant_rendering.typeset
    fail_render = True

    def typeset(expressions, *args, **kwargs):
        if expressions and fail_render:
            kwargs["diagnostics"].extend(["math_renderer_unavailable"] * len(expressions))
            return [None] * len(expressions)
        return real_typeset(expressions, *args, **kwargs)

    monkeypatch.setattr(assistant_rendering, "typeset", typeset)
    adapter, _ = setup(tmp_path, factory=lambda route: Provider(route, calls))
    panel = widget(adapter)
    panel.resize(500, 780)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Show the two compartment equations.")
        ui.normal_send_button.click()
        view = ui.session
        until(qt, lambda: 1 in view.rows and view.rows[1].stamp[1] and ui._job is None, timeout=20)
        original = ui.conversation
        row = view.rows[1]
        assert len(calls) == 1 and BOXED_SYSTEM in row.browser.toPlainText()
        assert view.copy_turn(1) == answer
        assert not ui.property("execution_active")
        fail_render = False

        def retry(dialog):
            assert "local math runtime is missing or could not be verified" in dialog.text()
            assert r"\boxed{" in dialog.text() and "The system is given by" not in dialog.text()
            assert dialog.detailedText() == "math_renderer_unavailable"
            next(button for button in dialog.buttons() if button.text() == "Retry display").click()

        monkeypatch.setattr(QMessageBox, "exec", retry)
        row.resume.click()
        panel.resize(660, 790)
        until(qt, lambda: view.job is None and row.browser._answer_resources, timeout=20)
        assert len(calls) == 1 and ui.conversation is original
        assert not ui.property("execution_active") and ui._consent_prepared is None
        assert view.copy_turn(1, "response") == answer
    finally:
        panel.close()


def test_author_copied_excerpts_and_original_markdown_through_fake_send(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QMenu, QMessageBox

    from core.llm.providers.base import LLMResponse
    from tests.gui.test_workbench_llm_execution import FakeProvider, setup, widget

    rejected = r"\left(\lambda\_{1,2}=1"
    fenced = "\\[\\input{example.tex} \\lambda\\_{1,2}\\=1\\]\r\n"
    answer = "\r\n\r\n".join(("Copied equations.", *COPIED_SMOKE_BLOCKS,
                             r"\[" + rejected + r"\]", "~~~latex\r\n" + fenced + "~~~"))
    calls = []

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs["model"])
            return LLMResponse(answer, kwargs["model"], {})

    adapter, _ = setup(tmp_path, factory=lambda route: Provider(route, calls))
    panel = widget(adapter)
    panel.resize(650, 820)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Show the copied scientific equations.")
        ui.normal_send_button.click()
        view = ui.session
        until(qt, lambda: 1 in view.rows and view.rows[1].stamp[1] and ui._job is None, timeout=20)
        row = view.rows[1]
        assert view.cache[row.stamp[0]].math_fallback == ("math_parse_failure", rejected)
        assert len(row.browser._answer_resources) == len(COPIED_SMOKE_BLOCKS)
        assert rejected in row.browser.toPlainText() and fenced.rstrip() in row.browser.toPlainText()
        assert ui.conversation.turns[-1].text == view.model.turns[1].markdown == answer

        copied = []

        def copy_original():
            # QMenu.exec uses a nested Qt event loop. Select its real action.
            for menu in row.findChildren(QMenu):
                for action in menu.actions():
                    if action.text() == "Copy original Markdown":
                        action.trigger()
                        copied.append(True)
                menu.close()

        QTimer.singleShot(0, copy_original)
        row.copy.click()
        assert copied == [True]
        assert qt.clipboard().text().encode("utf-8") == answer.encode("utf-8")
        assert view.copy_turn(1, 0) == fenced

        def inspect_details(dialog):
            assert dialog.textFormat() == Qt.TextFormat.PlainText
            assert "could not parse this formula" in dialog.text() and rejected in dialog.text()
            assert "Copied equations." not in dialog.text() and "example.tex" not in dialog.text()
            assert dialog.detailedText() == "math_parse_failure"
            dialog.show()
            qt.processEvents()
            capture = tmp_path / "ux2-m-f-display-details.png"
            assert dialog.grab().save(str(capture))
            print(f"UX2MF_CAPTURE={capture}; QPA={qt.platformName()}; DPR={dialog.devicePixelRatioF()}")
            dialog.close()

        monkeypatch.setattr(QMessageBox, "exec", inspect_details)
        row.resume.click()
        if row.more.isVisible():
            row.more.click()
            settle_transcript(qt, view)
        row.browser.verticalScrollBar().setValue(row.browser.verticalScrollBar().maximum())
        capture = tmp_path / "ux2-m-f-copied-equations.png"
        assert panel.grab().save(str(capture))
        print(f"UX2MF_CAPTURE={capture}; QPA={qt.platformName()}; DPR={panel.devicePixelRatioF()}")
        assert len(calls) == 1 and ui._job is None
    finally:
        panel.close()
