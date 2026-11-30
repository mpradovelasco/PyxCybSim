"""Offline notebook presentation with two native Workbench documents."""

import json
import os
from base64 import b64encode
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QBuffer, QIODevice, QPoint, QRect, Qt
from PySide6.QtGui import QAction, QColor, QImage, QPainter, QPen
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFrame, QLabel, QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QTextBrowser, QToolButton, QWidget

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


def notebook_fixture(path):
    outputs = [
        {"output_type": "stream", "name": "stdout", "text": "saved stdout\n"},
        {"output_type": "stream", "name": "stderr", "text": "saved stderr\n"},
        {"output_type": "display_data", "metadata": {}, "data": {"text/html": "<table><tr><td>saved table</td></tr></table>"}},
        {"output_type": "display_data", "metadata": {}, "data": {"image/png": saved_plot()}},
        {"output_type": "display_data", "metadata": {}, "data": {"image/svg+xml": '<svg xmlns="http://www.w3.org/2000/svg" width="80" height="35"><rect width="80" height="35" fill="red"/></svg>'}},
        {"output_type": "error", "ename": "FixtureError", "evalue": "example", "traceback": ["saved traceback"]},
    ]
    cells = [
        code_cell("short", "raise RuntimeError('must not run on open')\r\n", outputs),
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
