"""Source editor signals must stop at their QObject lifetime boundary."""
import json
import os
import sys
import traceback

import pytest

pytestmark = pytest.mark.sandbox


@pytest.fixture(scope="module")
def qt():
    from gui.pyxcybsim_workbench.app import create_application

    application = create_application(["source-editor-lifecycle"])
    assert application.platformName() == os.environ.get("QT_QPA_PLATFORM", application.platformName())
    return application


@pytest.fixture
def callback_errors(monkeypatch, qt):
    from PySide6.QtCore import QCoreApplication, QEvent

    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *exc: errors.append("".join(traceback.format_exception(*exc))))
    yield errors
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()
    assert not errors, "\n".join(errors)


def flush_deletes(qt):
    from PySide6.QtCore import QCoreApplication, QEvent

    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()


def make_source(tmp_path, kind):
    path = tmp_path / ("analysis.ipynb" if kind == "notebook" else "analysis.experimentspec")
    if kind == "notebook":
        path.write_text(json.dumps({
            "nbformat": 4, "nbformat_minor": 5, "metadata": {},
            "cells": [{"id": "cell-1", "cell_type": "code", "metadata": {},
                       "source": ["print(1)\n"], "outputs": [], "execution_count": None}],
        }), encoding="utf-8")
    else:
        path.write_text("print(1)\n", encoding="utf-8")
    return path


def connect_trace(owner, editor):
    from shiboken6 import isValid

    events = []
    owner.destroyed.connect(lambda: events.append(("owner.destroyed", isValid(owner), isValid(editor))))
    editor.destroyed.connect(lambda: events.append(("editor.destroyed", isValid(owner), isValid(editor))))
    editor.document().destroyed.connect(
        lambda: events.append(("document.destroyed", isValid(owner), isValid(editor))))
    editor.textChanged.connect(lambda: events.append(("textChanged", isValid(owner), isValid(editor))))
    return events


@pytest.mark.parametrize("kind", ["text", "notebook"])
@pytest.mark.parametrize("destroy", ["owner", "editor"])
def test_source_editor_destruction_does_not_edit_or_raise(tmp_path, monkeypatch, qt, callback_errors, kind, destroy):
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton
    from shiboken6 import isValid

    from gui.pyxcybsim_workbench.services import workbench_config_service
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        get_notebook_session_registry,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
    )

    monkeypatch.setattr(workbench_config_service, "find_project_root_for_config", lambda _: tmp_path)
    path = make_source(tmp_path, kind)
    owner = create_source_editor_widget(plan_source_editor(path))
    editor = owner.findChild(QPlainTextEdit)
    session = None
    if kind == "notebook":
        session = get_notebook_session_registry().get_session_by_key(str(owner.property("notebook_session_key")))
    editor.setPlainText("print(2)\n")
    assert owner.property("document_dirty")
    owner.findChild(QPushButton, "source_editor_save").click()
    assert not owner.property("document_dirty")
    saved = path.read_bytes()
    before = None if session is None else session.document
    events = connect_trace(owner, editor)
    if destroy == "editor":
        editor.deleteLater()
        flush_deletes(qt)
        assert not isValid(editor)
        assert not owner.property("document_dirty")
    owner.deleteLater()
    flush_deletes(qt)
    assert not isValid(owner)
    assert path.read_bytes() == saved
    if session is not None:
        assert session.document == before and session.kernel_session is None
        get_notebook_session_registry().close_session_by_key(session.key)
    print("SOURCE_LIFETIME_TRACE=" + json.dumps(events))
    assert not callback_errors, "\n".join(callback_errors)


@pytest.mark.parametrize("kind", ["text", "notebook"])
def test_workbench_normal_document_shutdown_has_no_stale_callbacks(tmp_path, monkeypatch, qt, callback_errors, kind):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QMessageBox, QPlainTextEdit
    from shiboken6 import isValid

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.widgets.experiment_workspace import add_experiment_document
    from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_opening

    path = make_source(tmp_path, kind)
    window = create_workbench_window(project_root=tmp_path)
    window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    owner = add_experiment_document(window._experiment_workspace_widget, plan_source_opening(path))
    editor = owner.findChild(QPlainTextEdit)
    assert not owner.property("document_dirty")
    saved = path.read_bytes()
    events = connect_trace(owner, editor)
    window.show()
    qt.processEvents()
    def discard_if_prompted():
        dialog = qt.activeModalWidget()
        if isinstance(dialog, QMessageBox):
            dialog.button(QMessageBox.StandardButton.Discard).click()

    QTimer.singleShot(0, window, discard_if_prompted)
    assert window.close()
    flush_deletes(qt)
    assert not isValid(window) and not isValid(owner)
    assert path.read_bytes() == saved
    print("WORKBENCH_CLOSE_TRACE=" + json.dumps(events))
    assert not callback_errors, "\n".join(callback_errors)

def test_retired_notebook_cell_signals_do_not_dirty_rebuilt_view(tmp_path, monkeypatch, qt, callback_errors):
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton
    from shiboken6 import isValid

    from gui.pyxcybsim_workbench.services import workbench_config_service
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        get_notebook_session_registry,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
        set_source_execution_controls_enabled,
    )

    monkeypatch.setattr(workbench_config_service, "find_project_root_for_config", lambda _: tmp_path)
    path = make_source(tmp_path, "notebook")
    owner = create_source_editor_widget(plan_source_editor(path))
    retired = owner.findChild(QPlainTextEdit, "notebook_cell_source_editor")
    session = get_notebook_session_registry().get_session_by_key(str(owner.property("notebook_session_key")))
    set_source_execution_controls_enabled(owner, True)
    owner.findChild(QPushButton, "notebook_split_cell").click()
    assert len(session.document.cells) == 2
    owner.findChild(QPushButton, "source_editor_save").click()
    assert not owner.property("document_dirty")
    before, saved = session.document, path.read_bytes()
    flush_deletes(qt)
    assert not isValid(retired)
    assert not owner.property("document_dirty")
    assert session.document == before and session.kernel_session is None
    assert path.read_bytes() == saved
    owner.deleteLater()
    flush_deletes(qt)
    get_notebook_session_registry().close_session_by_key(session.key)
    assert not callback_errors, "\n".join(callback_errors)
