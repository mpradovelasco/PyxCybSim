"""Offline notebook presentation with two native Workbench documents."""

import json
import os
from base64 import b64encode
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QBuffer, QEvent, QIODevice, QObject, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QAction, QColor, QImage, QPainter, QPen, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QListWidget, QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QTextBrowser, QToolButton, QWidget

from gui.pyxcybsim_workbench import main_window
from gui.pyxcybsim_workbench.actions import _click_focused_notebook_button
from gui.pyxcybsim_workbench.services.notebook_session_service import get_notebook_session_registry
from gui.pyxcybsim_workbench.widgets.experiment_workspace import add_experiment_document
from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_opening
from tests.gui.test_workbench_workspace_agent import qt, until


pytestmark = pytest.mark.sandbox


def saved_plot():
    image = QImage(180, 60, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setPen(QPen(QColor("#2463ac"), 2))
    painter.drawLine(14, 45, 55, 38)
    painter.drawLine(55, 38, 95, 20)
    painter.drawLine(95, 20, 165, 13)
    painter.end()
    buffer = QBuffer()
    assert buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    return b64encode(bytes(buffer.data())).decode("ascii")


def code_cell(identifier, source, outputs=()):
    return {"id": identifier, "cell_type": "code", "metadata": {}, "source": source,
            "outputs": list(outputs), "execution_count": 4 if outputs else None}


def notebook_fixture(path, *, long_scroll_regions=False):
    outputs = [
        {"output_type": "stream", "name": "stdout", "text": "saved stdout\n"},
        {"output_type": "stream", "name": "stderr", "text": "saved stderr\n"},
        {"output_type": "display_data", "metadata": {}, "data": {"text/html": "<table><tr><td>saved table</td></tr></table>"}},
        {"output_type": "display_data", "metadata": {}, "data": {"image/png": saved_plot()}},
        {"output_type": "display_data", "metadata": {}, "data": {"image/svg+xml": '<svg xmlns="http://www.w3.org/2000/svg" width="80" height="35"><rect width="80" height="35" fill="red"/></svg>'}},
        {"output_type": "error", "ename": "FixtureError", "evalue": "example", "traceback": ["saved traceback"]},
    ]
    source = "raise RuntimeError('must not run on open')\r\n"
    if long_scroll_regions:
        source = "# " + "long line " * 120 + "\n" + "value = 10\n" * 55
        outputs[0]["text"] *= 70
    cells = [
        code_cell("short", source, outputs),
        {"id": "notes", "cell_type": "markdown", "metadata": {}, "source": "# Fit test\n\n$E=mc^2$"},
        code_cell("long", ["value = 10\n"] * 54),
    ]
    path.write_text(json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": cells}),
                    encoding="utf-8")
    return path.read_bytes()


def capture(widget, name):
    folder = os.environ.get("PYXCYBSIM_UX_LOT3_CAPTURES")
    if folder:
        QTest.qWait(80)
        screenshot = widget.grab()
        print(f"CAPTURE={name} DPR={screenshot.devicePixelRatio()} px={screenshot.width()}x{screenshot.height()}")
        assert screenshot.save(str(Path(folder) / f"{name}.png"))


def wheel(widget, *, angle=QPoint(0, -120), pixels=QPoint(), phase=Qt.ScrollPhase.NoScrollPhase):
    point = QPointF(widget.rect().center())
    event = QWheelEvent(point, widget.mapToGlobal(point), pixels, angle,
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, phase, False)
    QApplication.sendEvent(widget, event)


def test_notebook_index_and_scroll_follow_explicit_activation(qt, tmp_path):
    paths = (tmp_path / "wheel.ipynb", tmp_path / "other.ipynb")
    before = tuple(notebook_fixture(path, long_scroll_regions=True) for path in paths)
    window = main_window.create_main_window(project_root=tmp_path, explicit_project_root=True)
    if theme := os.environ.get("PYXCYBSIM_UX_LOT3_THEME"):
        config = main_window.load_workbench_config(tmp_path)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    window.resize(1260, 850)
    window.show()
    window.activateWindow()
    workspace = window.findChild(QWidget, "experiment_workspace")
    host = workspace._document_host
    document, other = (add_experiment_document(workspace, plan_source_opening(path)) for path in paths)
    ids = tuple(widget.property("document_host_id") for widget in (document, other))
    host.activate_document(ids[0])
    registry = get_notebook_session_registry()
    keys = tuple(widget.property("notebook_session_key") for widget in (document, other))
    primary = document.findChild(QScrollArea, "notebook_cell_scroll_area")
    index = document.findChild(QListWidget, "notebook_cell_list")
    toggle = document.findChild(QToolButton, "notebook_toggle_cell_index")
    blocks = document.findChildren(QFrame, "notebook_cell_block")
    editor = blocks[0].findChild(QPlainTextEdit, "notebook_cell_source_editor")
    output = blocks[0].findChild(QScrollArea, "notebook_cell_output_view")
    stream = output.findChild(QPlainTextEdit, "notebook_cell_stream_output")
    markdown = blocks[1].findChild(QTextBrowser, "notebook_markdown_preview")
    third = blocks[2].findChild(QPlainTextEdit, "notebook_cell_source_editor")
    outer_bar = primary.verticalScrollBar()
    source_bar = editor.verticalScrollBar()
    output_bar = output.verticalScrollBar()
    stream_bar = stream.verticalScrollBar()
    try:
        until(qt, lambda: all(bar.maximum() > 0 for bar in (outer_bar, source_bar, output_bar, stream_bar)))
        window.activateWindow()
        primary.setFocus()
        until(qt, primary.hasFocus)
        outer_bar.setValue(27)
        shown_width = editor.width()
        index_width = index.width()
        assert index.isVisible() and toggle.arrowType() == Qt.ArrowType.LeftArrow
        assert toggle.accessibleName() == toggle.toolTip() == "Hide cell index"
        capture(document, "index-visible")
        QTest.mouseClick(toggle, Qt.MouseButton.LeftButton)
        until(qt, lambda: index.isHidden() and editor.width() > shown_width)
        print(f"INDEX_VISIBLE_CODE_WIDTH={shown_width} INDEX_HIDDEN_CODE_WIDTH={editor.width()}")
        assert primary.hasFocus() and outer_bar.value() == 27 and index.currentRow() == 0
        assert host.active_document() is document and toggle.isVisible()
        assert toggle.arrowType() == Qt.ArrowType.RightArrow
        assert toggle.accessibleName() == toggle.toolTip() == "Show cell index"
        capture(document, "index-hidden")
        QTest.keyClick(primary, Qt.Key.Key_Down)
        assert index.currentRow() == 1
        QTest.keyClick(primary, Qt.Key.Key_Up)
        assert index.currentRow() == 0
        qt.processEvents()
        toggle.setFocus()
        QTest.keyClick(toggle, Qt.Key.Key_Space)
        until(qt, lambda: index.isVisible() and index.width() == index_width)
        assert toggle.hasFocus() and index.currentRow() == 0

        def assert_document_wheel(target):
            outer_bar.setValue(0)
            old_inner = tuple(bar.value() for bar in (source_bar, output_bar, stream_bar))
            wheel(target, angle=QPoint(0, -60), pixels=QPoint(0, -20), phase=Qt.ScrollPhase.ScrollUpdate)
            wheel(target, angle=QPoint(0, -60), pixels=QPoint(0, -20), phase=Qt.ScrollPhase.ScrollUpdate)
            assert outer_bar.value() > 0
            assert tuple(bar.value() for bar in (source_bar, output_bar, stream_bar)) == old_inner

        assert_document_wheel(editor.viewport())
        assert_document_wheel(stream.viewport())
        assert_document_wheel(markdown.viewport())
        assert_document_wheel(output.findChild(QTextBrowser, "notebook_cell_html_output").viewport())

        if qt.platformName() == "windows":
            outer_bar.setValue(0)
            source_bar.setValue(0)
            view = editor.viewport()
            visible = QRect(view.mapTo(window, QPoint()), view.size()) & QRect(
                primary.viewport().mapTo(window, QPoint()), primary.viewport().size())
            assert not visible.isEmpty()
            point = visible.center()
            assert window.childAt(point) is view
            native_window = window.windowHandle()

            class ObserveWheel(QObject):
                received = False

                def eventFilter(self, watched, event):
                    if event.type() == QEvent.Type.Wheel and event.spontaneous():
                        self.received = True
                    return False

            spy = ObserveWheel()
            view.installEventFilter(spy)
            try:
                # QTest's window-system injection on Windows takes native coordinates.
                native_point = QPointF(point) * native_window.devicePixelRatio()
                QTest.wheelEvent(native_window, native_point, QPoint(0, -120))
            finally:
                view.removeEventFilter(spy)
            assert spy.received and outer_bar.value() > 0 and source_bar.value() == 0

        editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        QTest.mouseClick(editor.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(15, 30))
        assert editor.hasFocus() and document.property("notebook_editing_cell_index") == 0
        QTest.keyClick(editor, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
        assert editor.textCursor().hasSelection()
        source_bar.setValue(0)
        outer_bar.setValue(0)
        wheel(editor.viewport())
        assert source_bar.value() > 0 and outer_bar.value() == 0
        horizontal = editor.horizontalScrollBar()
        horizontal.setValue(0)
        wheel(editor.viewport(), angle=QPoint(-120, 0))
        assert horizontal.value() > 0 and outer_bar.value() == 0
        QTest.keyClick(editor, Qt.Key.Key_Escape)
        assert document.property("notebook_command_mode")
        assert_document_wheel(editor.viewport())

        index.setCurrentRow(2)
        qt.processEvents()
        stream_position = stream.viewport().mapTo(primary.widget(), QPoint(14, 20))
        outer_bar.setValue(stream_position.y() - 40)
        position_before_click = outer_bar.value()
        assert 0 < stream.viewport().mapTo(primary.viewport(), QPoint(14, 20)).y() < primary.viewport().height()
        QTest.mouseClick(stream.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(14, 20))
        qt.processEvents()
        assert index.currentRow() == 0 and outer_bar.value() == position_before_click
        QTest.mouseDClick(stream.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(14, 20))
        assert stream.textCursor().hasSelection() and stream.isReadOnly()
        outer_bar.setValue(0)
        stream_bar.setValue(0)
        output_bar.setValue(0)
        wheel(stream.viewport())
        assert stream_bar.value() > 0 and outer_bar.value() == output_bar.value() == 0
        QTest.keyClick(stream, Qt.Key.Key_Escape)
        assert_document_wheel(stream.viewport())

        short_output = output.findChild(QTextBrowser, "notebook_cell_html_output")
        QTest.mouseClick(short_output.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(8, 8))
        outer_bar.setValue(0)
        wheel(short_output.viewport())
        assert output_bar.value() > 0 and outer_bar.value() == 0
        QTest.mouseClick(index.viewport(), Qt.MouseButton.LeftButton, pos=index.visualItemRect(index.item(0)).center())
        assert index.currentRow() == 0
        assert_document_wheel(short_output.viewport())

        QTest.mouseClick(stream.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(14, 20))
        QTest.mouseClick(third.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(14, 20))
        assert index.currentRow() == 2
        assert_document_wheel(stream.viewport())
        QTest.keyClick(third, Qt.Key.Key_Escape)
        disclosure = blocks[0].findChild(QToolButton, "notebook_cell_toggle_output")
        disclosure.click()
        assert output.isHidden()
        disclosure.click()
        assert_document_wheel(stream.viewport())

        workspace.findChild(QPushButton, "experiment_workspace_maximize").click()
        index.setCurrentRow(0)
        qt.processEvents()
        outer_bar.setValue(0)
        editor.verticalScrollBar().setValue(0)
        editor.horizontalScrollBar().setValue(0)
        capture(document, "index-visible-focus")
        toggle.click()
        assert index.isHidden()
        capture(document, "index-hidden-focus")
        host.set_presentation_mode("subwindows")
        qt.processEvents()
        assert host.active_document() is document and index.isHidden()
        QTest.mouseClick(editor.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(14, 20))
        source_bar.setValue(0)
        wheel(editor.viewport())
        assert source_bar.value() > 0
        host.activate_document(ids[1])
        host.activate_document(ids[0])
        qt.processEvents()
        assert_document_wheel(editor.viewport())
        assert host.active_document() is document and index.isHidden()
        capture(document, "index-hidden-mdi")
        toggle.click()
        assert index.isVisible()
        host.set_presentation_mode("tabs")
        workspace.findChild(QPushButton, "experiment_workspace_restore").click()
        assert tuple(path.read_bytes() for path in paths) == before
        for key in keys:
            session = registry.get_session_by_key(key)
            assert not session.dirty and session.kernel_session is None
    finally:
        window.close()
        qt.processEvents()
        for key in keys:
            registry.close_session_by_key(key)


def test_notebook_visual_changes_preserve_document_and_session(qt, tmp_path):
    first = tmp_path / "first.ipynb"
    second = tmp_path / "second.ipynb"
    first_bytes = notebook_fixture(first)
    second_bytes = notebook_fixture(second)
    window = main_window.create_main_window(project_root=tmp_path, explicit_project_root=True)
    if theme := os.environ.get("PYXCYBSIM_UX_LOT3_THEME"):
        config = main_window.load_workbench_config(tmp_path)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    window.resize(int(os.environ.get("PYXCYBSIM_UX_LOT3_WIDTH", "1260")), 850)
    window.show()
    window.activateWindow()
    qt.processEvents()
    workspace = window.findChild(QWidget, "experiment_workspace")
    host = workspace._document_host
    document = add_experiment_document(workspace, plan_source_opening(first))
    other_document = add_experiment_document(workspace, plan_source_opening(second))
    host.activate_document(document.property("document_host_id"))
    qt.processEvents()
    registry = get_notebook_session_registry()
    session_key = document.property("notebook_session_key")
    other_key = other_document.property("notebook_session_key")
    session = registry.get_session_by_key(session_key)
    other_session = registry.get_session_by_key(other_key)
    try:
        blocks = document.findChildren(QFrame, "notebook_cell_block")
        editor = blocks[0].findChild(QPlainTextEdit, "notebook_cell_source_editor")
        tall_editor = blocks[2].findChild(QPlainTextEdit, "notebook_cell_source_editor")
        scroll = document.findChild(QScrollArea, "notebook_cell_scroll_area")
        output = blocks[0].findChild(QScrollArea, "notebook_cell_output_view")
        toggle = blocks[0].findChild(QToolButton, "notebook_cell_toggle_output")
        assert editor.height() < tall_editor.height() <= 256
        assert editor.width() >= scroll.viewport().width() - 28
        assert scroll.horizontalScrollBar().maximum() == 0
        print(f"SOURCE_WIDTH_SPLIT={editor.width()} viewport={scroll.viewport().width()}")
        capture(workspace, "notebook-split")
        assert session.document.cells[0].source.endswith("\r\n")
        assert not session.dirty and session.kernel_session is None
        assert [widget.toPlainText().strip() for widget in output.findChildren(QPlainTextEdit, "notebook_cell_stream_output")] == ["saved stdout", "saved stderr"]
        assert "saved table" in output.findChild(QTextBrowser, "notebook_cell_html_output").toPlainText()
        assert "saved traceback" in output.findChild(QPlainTextEdit, "notebook_cell_error_output").toPlainText()
        assert "stored vector source" in output.findChild(QTextBrowser, "notebook_cell_svg_output").toPlainText()
        assert output.findChild(QLabel, "notebook_cell_image_output") is not None
        markdown = blocks[1].findChild(QTextBrowser, "notebook_markdown_preview")
        assert "Fit test" in markdown.toPlainText()
        assert "data:image/png;base64" in markdown.toHtml()
        capture(output, "stored-outputs")

        output_count = len(session.document.cells[0].outputs)
        toggle.click()
        assert output.isHidden() and len(session.document.cells[0].outputs) == output_count
        capture(workspace, "notebook-collapsed")
        toggle.click()
        assert not output.isHidden()

        handles = [blocks[0].findChild(QFrame, name) for name in (
            "notebook_cell_source_resize_handle", "notebook_cell_output_resize_handle", "notebook_cell_resize_handle")]
        for handle, key in zip(handles, ("notebook_cell_source_user_height", "notebook_cell_output_user_height",
                                          "notebook_cell_user_height"), strict=True):
            assert handle.accessibleName().startswith("Resize cell 1")
            handle.setFocus()
            QTest.keyClick(handle, Qt.Key.Key_Down)
            assert int(handle.property(key)) > 0
            QTest.keyClick(handle, Qt.Key.Key_Home)
            assert handle.property(key) is None and "Automatic height" in handle.accessibleDescription()
        handle = handles[0]
        QTest.mousePress(handle, Qt.MouseButton.LeftButton, pos=QPoint(5, 2))
        QTest.mouseMove(handle, QPoint(5, 33))
        QTest.mouseRelease(handle, Qt.MouseButton.LeftButton, pos=QPoint(5, 33))
        assert handle.property("notebook_cell_source_user_height") is not None

        splitter = window.findChild(QSplitter, "experiment_model_splitter")
        split_before = splitter.sizes()
        window.activateWindow()
        scroll.setFocus()
        until(qt, scroll.hasFocus)
        workspace.findChild(QPushButton, "experiment_workspace_maximize").click()
        assert splitter.widget(1).isHidden()
        until(qt, scroll.hasFocus)
        print(f"SOURCE_WIDTH_FOCUS={editor.width()} viewport={scroll.viewport().width()}")
        capture(workspace, "notebook-focus")
        capture(markdown, "notebook-markdown")
        limit = document.findChild(QAction, "notebook_limit_cell_width")
        limit.trigger()
        qt.processEvents()
        assert blocks[0].maximumWidth() < 16777215 and editor.width() <= blocks[0].maximumWidth()
        limit.trigger()
        workspace.findChild(QPushButton, "experiment_workspace_restore").click()
        qt.processEvents()
        split_after = splitter.sizes()
        print(f"SPLIT_BEFORE={split_before} SPLIT_AFTER={split_after}")
        assert all(split_after)
        if sum(split_after) == sum(split_before):
            assert split_after == split_before
        else:
            assert abs(split_after[0] / sum(split_after) - split_before[0] / sum(split_before)) <= 0.04
        assert scroll.hasFocus()

        host.set_presentation_mode("subwindows")
        qt.processEvents()
        assert host.active_document() is document and scroll.hasFocus()
        subwindow = host.mdi_area.activeSubWindow()
        subwindow.setGeometry(QRect(12, 14, subwindow.width(), subwindow.height()))
        geometry = subwindow.geometry()
        capture(workspace, "notebook-mdi")
        host.set_presentation_mode("tabs")
        host.set_presentation_mode("subwindows")
        qt.processEvents()
        assert host.mdi_area.activeSubWindow().geometry() == geometry
        assert host.active_document() is document
        host.set_presentation_mode("tabs")
        qt.processEvents()

        scroll.setFocus()
        QTest.keyClick(scroll, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
        until(qt, lambda: document.property("notebook_last_revealed_cell_index") == 2)
        header = blocks[2].findChild(QLabel, "notebook_cell_header")
        top = header.mapTo(scroll.viewport(), QPoint()).y()
        assert 0 <= top < scroll.viewport().height()
        QTest.keyClick(scroll, Qt.Key.Key_Return)
        assert document.property("notebook_editing_cell_index") == 2
        QTest.keyClick(tall_editor, Qt.Key.Key_Escape)
        assert document.property("notebook_command_mode")
        assert registry.get_session_by_key(session_key) is session
        assert registry.get_session_by_key(other_key) is other_session and session is not other_session
        assert all(not item.dirty and item.kernel_session is None for item in (session, other_session))
        assert first.read_bytes() == first_bytes and second.read_bytes() == second_bytes

        called = []
        for key, widget in (("first", document), ("second", other_document)):
            action = widget.findChild(QPushButton, "notebook_capture_outputs")
            action.clicked.disconnect()
            action.clicked.connect(lambda _checked=False, target=key: called.append(target))
            action.setEnabled(True)
        host.activate_document(other_document.property("document_host_id"))
        workspace.findChild(QPushButton, "experiment_document_mode_tabs").setFocus()
        _click_focused_notebook_button(window, "notebook_capture_outputs")
        assert called == ["second"]
        host.activate_document(document.property("document_host_id"))
        tall_editor.appendPlainText("edited = 42")
        assert session.dirty and first.read_bytes() == first_bytes
        document.findChild(QPushButton, "source_editor_save").click()
        assert not session.dirty
        saved_cells = json.loads(first.read_bytes())["cells"]
        original_cells = json.loads(first_bytes)["cells"]
        assert saved_cells[:2] == original_cells[:2]
        assert saved_cells[2]["id"] == original_cells[2]["id"]
        document_id = document.property("document_host_id")
        assert host.close_document(document_id)
        registry.close_session_by_key(session_key)
        reopened = add_experiment_document(workspace, plan_source_opening(first))
        assert "edited = 42" in reopened.findChildren(QPlainTextEdit, "notebook_cell_source_editor")[2].toPlainText()
        assert registry.get_session_by_key(session_key).kernel_session is None
        assert second.read_bytes() == second_bytes
    finally:
        window.close()
        qt.processEvents()
        registry.close_session_by_key(session_key)
        registry.close_session_by_key(other_key)
