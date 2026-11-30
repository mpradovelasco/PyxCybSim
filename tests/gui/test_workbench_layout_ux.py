"""Exercise the shared Workbench layout without launching scientific or agent work."""

import json
import os
from dataclasses import replace
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSplitter, QStyle, QStyleOptionButton,
    QToolButton, QTreeView, QWidget,
)

from gui.pyxcybsim_workbench import main_window
from gui.pyxcybsim_workbench.services import a1_windows_files, source_persistence
from gui.pyxcybsim_workbench.services.notebook_session_service import get_notebook_session_registry
from gui.pyxcybsim_workbench.services.workspace_routing import WorkspaceTarget
from gui.pyxcybsim_workbench.widgets.monitor_workspace import populate_monitor_with_execution_result
from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path
from gui.pyxcybsim_workbench.widgets.source_editor import (
    create_source_editor_for_path, create_source_editor_widget, plan_source_editor, reload_clean_text_source,
)
from gui.pyxcybsim_workbench.viewmodels.execution import ExperimentExecutionResult, ExperimentExecutionStatus
from gui.pyxcybsim_workbench.viewmodels.results import (
    ExperimentResultArtifactIndex, ExperimentResultSummary, ResultArtifactSummary, ResultTableSummary,
)
from tests.gui.test_workbench_workspace_agent import interact_source_conflict, until
from tests.gui.test_workbench_workspace_agent import qt as qt


pytestmark = pytest.mark.sandbox


def synthetic_result(path):
    table = ResultTableSummary(key="data", row_count=3, column_names=("TIME", "VALUE"),
                               shape=(3, 2), numeric_column_names=("TIME", "VALUE"))
    artifact = ResultArtifactSummary(category="dataset", name="observations", kind="long", tables=(table,))
    summary = ExperimentResultSummary(experiment_name="Synthetic profile", source_path=path,
                                      execution_backend="fixture", outcome_count=1, materialized_case_count=1,
                                      dataset_names=("observations",), metric_names=(), summary_names=(),
                                      provenance_keys=("execution_backend",), artifact_index=ExperimentResultArtifactIndex(
                                          dataset_artifacts=(artifact,)))
    raw_artifact = SimpleNamespace(name="observations", kind="long",
                                   tables={"data": {"TIME": [0, 1, 2], "VALUE": [0.0, 1.4, 1.1]}},
                                   provenance={"source": "fixture"})
    raw = SimpleNamespace(spec=SimpleNamespace(name="Synthetic profile"),
                          dataset_artifacts={"observations": raw_artifact}, metric_artifacts={}, summary_artifacts={},
                          datasets={"observations": object()}, metrics={}, provenance={"execution_backend": "fixture"},
                          outcomes=(object(),), materialized_cases=(object(),))
    return ExperimentExecutionResult(requested_path=path, status=ExperimentExecutionStatus.SUCCEEDED,
                                     experiment_name="Synthetic profile", summary=summary, raw_result=raw)


def test_compact_workspaces_and_session_restore(qt, tmp_path):
    folder = tmp_path / "models" / "models_py" / "long-folder-name-for-source-path-details"
    folder.mkdir(parents=True)
    model_path = folder / "receptor-binding.modelspec"
    experiment_path = folder / "profile.experimentspec"
    notebook_path = folder / "analysis.ipynb"
    python_path = folder / "companion.py"
    model_path.write_text("MODEL fixture\n", encoding="utf-8")
    experiment_path.write_text("EXPERIMENT fixture\n", encoding="utf-8")
    python_path.write_text("raise AssertionError('never run')\n", encoding="utf-8")
    notebook_path.write_text(json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
        {"id": "source", "cell_type": "code", "metadata": {}, "source": "raise AssertionError('never run')",
         "execution_count": None, "outputs": []},
    ]}), encoding="utf-8")
    original = {path: path.read_bytes() for path in (model_path, experiment_path, notebook_path, python_path)}
    window = main_window.create_main_window(project_root=tmp_path, explicit_project_root=True)
    if theme := os.environ.get("PYXCYBSIM_UX_LOT4_THEME"):
        config = main_window.load_workbench_config(tmp_path)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    window.resize(1024, 780)
    window.show()
    restarted = None
    try:
        tree = window.findChild(QTreeView, "project_tree")
        experiment = window._experiment_workspace_widget
        model = window._model_workspace_widget
        monitor = window._monitor_workspace_widget
        experiment_host = experiment._document_host
        model_host = model._document_host
        monitor_host = monitor._document_host
        split = window.findChild(QSplitter, "experiment_model_splitter")
        root = window.findChild(QSplitter, "workbench_root_splitter")
        assert select_relative_path(tree, model_path.relative_to(tmp_path))
        assert model_host.active_document() is None
        info = window._selection_info_panel
        detail_toggle = info.findChild(QToolButton, "selection_info_details_toggle")
        details = info.findChild(QWidget, "selection_info_details")
        assert details.isHidden()
        QTest.keyClick(detail_toggle, Qt.Key.Key_Space)
        assert not details.isHidden()
        window.activateWindow()
        tree.setFocus()
        until(qt, tree.hasFocus)
        QTest.keyClick(tree, Qt.Key.Key_Return)
        until(qt, lambda: model_host.active_document() is not None)
        model_source = model_host.active_document()
        assert model_source.property("source_path") == str(model_path)
        assert window._selection_info_panel.findChild(QToolButton, "selection_info_details_toggle").isChecked()
        path = model_source.findChild(QLineEdit, "source_editor_path")
        assert path.text() == model_path.name and path.toolTip() == str(model_path)

        window._open_workbench_artifact_path(experiment_path, explicit=True)
        window._open_workbench_artifact_path(notebook_path, explicit=True)
        notebook = experiment_host.active_document()
        notebook_key = notebook.property("notebook_session_key")
        session = get_notebook_session_registry().get_session_by_key(notebook_key)
        assert session.kernel_session is None
        index = notebook.findChild(QToolButton, "notebook_toggle_cell_index")
        index.click()
        assert index.accessibleName() == "Show cell index"
        more_exp = experiment.findChild(QToolButton, "experiment_workspace_more")
        more_exp.menu().aboutToShow.emit()
        actions = {action.objectName(): action for action in more_exp.menu().actions()}
        bind = actions["menu_experiment_action_bind_lower"]
        assert not bind.isEnabled() and "ExperimentSpec" in bind.toolTip()
        experiment_host.activate_document(str(experiment_path))
        more_exp.menu().aboutToShow.emit()
        assert bind.isEnabled()
        assert actions["menu_experiment_action_generate_runner"].isEnabled()
        assert not actions["menu_experiment_action_generate_notebook"].isEnabled()
        assert experiment.findChild(QLabel, "experiment_workspace_diagnostics").text() == "Not validated"

        more_model = model.findChild(QToolButton, "model_workspace_more")
        menu = more_model.menu()
        popup_opened = []

        def dismiss():
            popup_opened.append(menu.isVisible())
            QTest.keyClick(menu, Qt.Key.Key_Escape)

        window.activateWindow()
        more_model.setFocus()
        until(qt, more_model.hasFocus)
        menu.aboutToShow.connect(lambda: QTimer.singleShot(30, dismiss))
        QTest.keyClick(more_model, Qt.Key.Key_Space)
        until(qt, lambda: popup_opened)
        until(qt, more_model.hasFocus)
        assert popup_opened == [True]

        assert not monitor.findChild(QPushButton, "monitor_save_artifacts").isEnabled()
        result = synthetic_result(experiment_path)
        populate_monitor_with_execution_result(monitor, result)
        assert monitor.findChild(QPushButton, "monitor_save_artifacts").isEnabled()
        more_monitor = monitor.findChild(QToolButton, "monitor_workspace_more")
        more_monitor.menu().aboutToShow.emit()
        views = next(action.menu() for action in more_monitor.menu().actions() if action.menu() is not None)
        tables = monitor._last_result_table_data
        next(action for action in views.actions() if action.text() == "Provenance").trigger()
        assert monitor_host.active_document() is not None
        assert monitor_host.tabs.tabText(monitor_host.tabs.currentIndex()) == "Provenance"
        assert monitor._last_execution_result is result and monitor._last_result_table_data is tables

        for width in (1024, 1320):
            window.resize(width, 780)
            qt.processEvents()
            expected_dpr = os.environ.get("PYXCYBSIM_UX_LOT4_EXPECTED_DPR")
            if expected_dpr:
                assert window.devicePixelRatioF() == pytest.approx(float(expected_dpr))
            for outer, names in (
                (experiment, ("experiment_action_validate", "experiment_action_execute", "experiment_workspace_more")),
                (model, ("model_action_validate", "model_action_generate", "model_workspace_more")),
                (monitor, ("monitor_save_artifacts", "monitor_workspace_more")),
                (model_source, ("source_editor_save", "source_editor_more")),
            ):
                for name in names:
                    item = outer.findChild(QWidget, name)
                    assert item.isVisible()
                    assert item.mapTo(outer, item.rect().topRight()).x() < outer.width()
                    label_width = item.fontMetrics().horizontalAdvance(item.text())
                    if isinstance(item, QPushButton):
                        option = QStyleOptionButton()
                        item.initStyleOption(option)
                        content = item.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, option, item)
                        icon_width = item.iconSize().width() + 4 if not item.icon().isNull() else 0
                        assert content.width() >= label_width + icon_width
                    else:
                        assert item.width() >= label_width + 12
            print(f"LAYOUT requested={width} effective={window.width()} DPR={window.devicePixelRatioF()} "
                  f"theme={os.environ.get('PYXCYBSIM_UX_LOT4_THEME', 'default')}", flush=True)

        experiment_host.activate_document(str(notebook_path))
        experiment.findChild(QPushButton, "experiment_workspace_maximize").click()
        assert model.isHidden() and experiment_host.active_document() is notebook
        experiment.findChild(QPushButton, "experiment_workspace_restore").click()
        assert not model.isHidden() and split.sizes()[1] > 0
        main_window._set_project_panel_visible(window, False)
        monitor.findChild(QPushButton, "monitor_workspace_maximize").click()
        assert root.widget(1).isHidden()
        monitor.findChild(QPushButton, "monitor_workspace_restore").click()
        assert root.widget(0).isHidden() and not root.widget(1).isHidden()
        assert monitor._last_execution_result is result and monitor._last_result_table_data is tables
        window._toggle_assistant(True)
        dock = window._assistant_dock
        dock.setFloating(False)
        qt.processEvents()
        assert dock.isVisible() and not dock.isFloating()
        dock.setFloating(True)
        qt.processEvents()
        assert dock.isVisible() and dock.isFloating()
        window._toggle_assistant(False)
        assert experiment_host.active_document() is notebook
        assert monitor._last_execution_result is result
        main_window._set_lower_panel_visible(window, False)
        window._open_workbench_artifact_path(python_path, explicit=True, force_target=WorkspaceTarget.MODEL)
        window._open_workbench_artifact_path(python_path, explicit=True, force_target=WorkspaceTarget.EXPERIMENT)
        experiment_host.activate_document(str(notebook_path))
        model_host.activate_document(str(model_path))
        model_host.set_presentation_mode("subwindows")
        qt.processEvents()
        assert model_host.active_document() is model_source
        assert experiment_host.active_document() is notebook
        assert index.accessibleName() == "Show cell index"
        assert not session.dirty and session.kernel_session is None
        assert all(path.read_bytes() == data for path, data in original.items())

        assert window.close()
        qt.processEvents()
        restarted = main_window.create_main_window(project_root=tmp_path, explicit_project_root=True)
        restarted.show()
        qt.processEvents()
        assert restarted.property("layout_restored")
        restored_model = restarted._model_workspace_widget._document_host
        restored_experiment = restarted._experiment_workspace_widget._document_host
        assert restored_model.presentation_mode == "subwindows"
        assert restored_model.source_paths() == (str(model_path), str(python_path))
        assert restored_experiment.source_paths() == (str(experiment_path), str(notebook_path), str(python_path))
        assert restored_model.active_document().property("source_path") == str(model_path)
        assert restored_experiment.active_document().property("source_path") == str(notebook_path)
        assert restarted.findChild(QSplitter, "workbench_root_splitter").widget(0).isHidden()
        assert restarted.findChild(QSplitter, "center_workspace_splitter").widget(1).isHidden()
        reopened = restored_experiment.document_for_source_path(str(notebook_path))
        reopened_session = get_notebook_session_registry().get_session_by_key(reopened.property("notebook_session_key"))
        assert not reopened_session.dirty and reopened_session.kernel_session is None
        main_window._set_project_panel_visible(restarted, True)
        lower_toggle = restarted.findChild(QPushButton, "lower_panel_minimize_restore")
        assert not lower_toggle.isChecked() and lower_toggle.text() == "Lower +"
        lower_toggle.click()
        assert not restarted.findChild(QSplitter, "workbench_root_splitter").widget(0).isHidden()
        assert not restarted.findChild(QSplitter, "center_workspace_splitter").widget(1).isHidden()
        assert all(path.read_bytes() == data for path, data in original.items())
    finally:
        if restarted is not None:
            restarted.close()
        if window.isVisible():
            window.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
def test_source_save_leaves_external_changes_and_dirty_buffer_intact(qt, tmp_path):
    path = tmp_path / "fixture.modelspec"
    path.write_bytes(b"MODEL original\r\n")
    widget = create_source_editor_for_path(path)
    try:
        editor = widget.findChild(QPlainTextEdit, "source_editor_text")
        save = widget.findChild(QPushButton, "source_editor_save")
        status = widget.findChild(QLabel, "source_editor_save_status")
        editor.setPlainText("MODEL edited")
        path.write_bytes(b"MODEL external\r\n")
        interact_source_conflict(qt, save, confirm=False, expected_disk="MODEL external")
        assert "changed on disk" in status.text()
        assert editor.toPlainText() == "MODEL edited" and widget.property("document_dirty")
        assert path.read_bytes() == b"MODEL external\r\n"
        path.unlink()
        save.click()
        assert "missing" in status.text() and widget.property("document_dirty")
        assert not path.exists()
        incoming = tmp_path / "replacement.modelspec"
        incoming.write_bytes(b"MODEL original\r\n")
        incoming.replace(path)
        interact_source_conflict(qt, save, confirm=True, expected_disk="MODEL original")
        assert not widget.property("document_dirty") and path.read_text() == "MODEL edited"
        editor.setPlainText("MODEL edited again\n")
        save.click()
        assert not widget.property("document_dirty") and path.read_text() == "MODEL edited again\n"
        truncated = plan_source_editor(path, max_bytes=6)
        assert truncated.truncated and not truncated.save_allowed
        assert "Open the complete source externally" in truncated.read_only_reason
    finally:
        widget.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
def test_source_save_rechecks_the_revision_confirmed_in_the_dialog(qt, tmp_path):
    path = tmp_path / "source.modelspec"
    path.write_bytes(b"MODEL baseline\n")
    widget = create_source_editor_for_path(path)
    if theme := os.environ.get("PYXCYBSIM_UX_LOT4_THEME"):
        config = main_window.load_workbench_config(tmp_path)
        widget.setStyleSheet(main_window.build_theme_application_plan(config, requested_theme=theme).stylesheet)
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")
    status = widget.findChild(QLabel, "source_editor_save_status")
    widget.show()
    widget.activateWindow()
    editor.setFocus()
    try:
        until(qt, editor.hasFocus)
        if expected_dpr := os.environ.get("PYXCYBSIM_UX_LOT4_EXPECTED_DPR"):
            assert widget.devicePixelRatioF() == pytest.approx(float(expected_dpr))
            print(f"Source conflict Qt={qt.platformName()} theme={theme} DPR={widget.devicePixelRatioF()}")
        editor.setPlainText("MODEL draft\n")
        path.write_bytes(b"MODEL reviewed\n")
        interact_source_conflict(
            qt, save, confirm=True, expected_disk="MODEL reviewed",
            before_decision=lambda: path.write_bytes(b"MODEL newer\n"),
        )
        assert path.read_bytes() == b"MODEL newer\n"
        assert editor.toPlainText() == "MODEL draft\n"
        assert widget.property("document_dirty") and save.isEnabled()
        assert "changed on disk again" in status.text() and not status.text().startswith("Saved")
        interact_source_conflict(qt, save, confirm=False, expected_disk="MODEL newer")
        until(qt, editor.hasFocus)
        assert path.read_bytes() == b"MODEL newer\n" and widget.property("document_dirty")
    finally:
        widget.setProperty("document_dirty", False)
        widget.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
@pytest.mark.parametrize("reason", ["Invalid UTF-8", "line breaks"])
def test_source_previews_text_it_cannot_losslessly_save(qt, tmp_path, reason):
    path = tmp_path / "source.modelspec"
    data = b"MODEL baseline\n# an\xe1lisis\n" if reason == "Invalid UTF-8" else b"MODEL baseline\n# mixed\r\n"
    path.write_bytes(data)
    widget = create_source_editor_for_path(path)
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")
    try:
        assert editor.isReadOnly()
        assert reason in widget.property("read_only_reason")
        assert "external editor" in widget.property("read_only_reason")
        assert not save.isEnabled()
        save.click()
        assert path.read_bytes() == data
    finally:
        widget.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_source_edit_preserves_bom_endings_and_unedited_unicode(qt, tmp_path, newline):
    path = tmp_path / "source.modelspec"
    original = f"\ufeffMODEL baseline{newline}# Keep\u00a0this\u2028text{newline}"
    path.write_bytes(original.encode())
    widget = create_source_editor_for_path(path)
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")
    try:
        position = editor.textCursor()
        position.movePosition(position.MoveOperation.Start)
        position.movePosition(position.MoveOperation.Right, position.MoveMode.MoveAnchor, len("MODEL "))
        position.movePosition(position.MoveOperation.Right, position.MoveMode.KeepAnchor, len("baseline"))
        position.insertText("edited")
        save.click()
        assert path.read_bytes() == original.replace("baseline", "edited").encode()
        assert not widget.property("document_dirty")
    finally:
        widget.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
@pytest.mark.parametrize("failure", ["write", "generated", "installed", "volume"])
def test_source_save_failure_keeps_draft_with_no_success(qt, tmp_path, monkeypatch, failure):
    path = tmp_path / "source.py"
    original = b"# generated\nx = 1\n"
    path.write_bytes(original)
    widget = create_source_editor_widget(plan_source_editor(path, allow_unknown_python_edit=True))
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")
    status = widget.findChild(QLabel, "source_editor_save_status")
    draft = "x = 42\n"
    editor.setPlainText(draft)
    if failure == "generated":
        path.with_suffix(".experimentspec").write_bytes(b"EXPERIMENT generated\n")
    elif failure == "installed":
        monkeypatch.setattr(source_persistence, "is_inside_installation", lambda _path: True)
    elif failure == "volume":
        def refuse_volume(_fd):
            raise OSError("Safe saving requires a local fixed NTFS volume.")

        monkeypatch.setattr(a1_windows_files, "require_ntfs", refuse_volume)
    else:
        def fail_write(_fd, _data):
            raise OSError("injected write failure")

        monkeypatch.setattr(a1_windows_files, "write_verified_staging", fail_write)
    try:
        assert save.isEnabled()
        save.click()
        assert path.read_bytes() == original
        assert widget.property("document_dirty") and save.isEnabled()
        assert editor.toPlainText() == draft
        assert status.text().startswith("Save failed:")
        assert not list(tmp_path.glob(".source-*"))
    finally:
        widget.setProperty("document_dirty", False)
        widget.close()
        qt.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows source publication")
def test_agent_reload_rejects_replacement_with_the_same_bytes(qt, tmp_path):
    path = tmp_path / "source.modelspec"
    path.write_bytes(b"MODEL baseline\n")
    widget = create_source_editor_for_path(path)
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    reviewed = b"MODEL agent\n"
    path.write_bytes(reviewed)
    verified = source_persistence.read_source_revision(path)
    incoming = tmp_path / "replacement.modelspec"
    incoming.write_bytes(reviewed)
    incoming.replace(path)
    try:
        with pytest.raises(source_persistence.SourceConflict):
            reload_clean_text_source(widget, editor, reviewed.decode(), expected_identity=verified.identity)
        assert editor.toPlainText() == "MODEL baseline\n"
        assert path.read_bytes() == reviewed
    finally:
        widget.close()
        qt.processEvents()
