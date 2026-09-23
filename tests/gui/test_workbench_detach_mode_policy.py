"""Detaching generated artifacts is an Advanced-mode workflow, in both GUI affordances.

The effective permission is the conjunction of the artifact policy
(`ArtifactActionPolicy.can_detach`) and the mode policy
(`WorkbenchMode.can_detach_generated_artifacts`).
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench import WorkbenchSettings, app
from gui.pyxcybsim_workbench.modes import WorkbenchMode
from gui.pyxcybsim_workbench.services.action_policy import (
    DETACH_REQUIRES_ADVANCED_MESSAGE,
    detach_action_tooltip,
    effective_can_detach,
    effective_detach_allowed,
    plan_artifact_action_policy,
)

pytestmark = pytest.mark.sandbox


def _generated_notebook_policy(tmp_path: Path):
    return plan_artifact_action_policy(
        node_kind="artifact",
        artifact_kind="generated_notebook",
        source_status="generated",
        path=tmp_path / "case.ipynb",
    )


def _source_spec_policy(tmp_path: Path):
    return plan_artifact_action_policy(
        node_kind="artifact",
        artifact_kind="experiment_spec",
        source_status="source",
        path=tmp_path / "case.experimentspec",
    )


# --- Policy composition, no Qt ---------------------------------------------------


def test_effective_detach_is_the_conjunction_of_artifact_and_mode_policy(tmp_path: Path) -> None:
    generated = _generated_notebook_policy(tmp_path)
    source = _source_spec_policy(tmp_path)

    assert generated.can_detach and not source.can_detach
    assert effective_can_detach(generated, WorkbenchMode.ADVANCED)
    assert not effective_can_detach(generated, WorkbenchMode.STANDARD)
    assert not effective_can_detach(source, WorkbenchMode.ADVANCED)
    assert not effective_can_detach(source, WorkbenchMode.STANDARD)
    for artifact in (False, True):
        for mode in WorkbenchMode:
            assert effective_detach_allowed(artifact, mode) == (
                artifact and mode.can_detach_generated_artifacts
            )


def test_detach_composition_accepts_mode_strings_as_stored_on_the_window(tmp_path: Path) -> None:
    generated = _generated_notebook_policy(tmp_path)

    assert effective_can_detach(generated, "advanced")
    assert not effective_can_detach(generated, "standard")


def test_detach_tooltip_names_the_mode_only_when_the_mode_is_the_obstacle(tmp_path: Path) -> None:
    generated = _generated_notebook_policy(tmp_path)
    source = _source_spec_policy(tmp_path)

    assert detach_action_tooltip(generated, "standard") == DETACH_REQUIRES_ADVANCED_MESSAGE
    assert detach_action_tooltip(generated, "advanced").startswith("Detach Copy:")
    assert detach_action_tooltip(source, "advanced") != DETACH_REQUIRES_ADVANCED_MESSAGE
    assert "Advanced" in DETACH_REQUIRES_ADVANCED_MESSAGE


def test_artifact_policy_itself_is_unchanged_by_mode(tmp_path: Path) -> None:
    """The mode gates the affordance; it does not rewrite artifact detachability."""

    assert _generated_notebook_policy(tmp_path).can_detach is True
    assert _generated_notebook_policy(tmp_path).is_generated_or_protected
    assert not _generated_notebook_policy(tmp_path).can_rename


# --- GUI harness -----------------------------------------------------------------


def _prepare_qt_offscreen(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    # QSettings(organization, application) ignores setDefaultFormat and would use the
    # real per-user store (the Windows registry), leaking a remembered mode between
    # runs. Pin the window's session store to this test's own file.
    from gui.pyxcybsim_workbench import main_window

    ini = str(settings_root / "workbench_session.ini")
    monkeypatch.setattr(
        main_window,
        "_layout_settings",
        lambda: QSettings(ini, QSettings.Format.IniFormat),
    )
    app.create_application(["test"])


def _process_qt_until(predicate: Callable[[], bool], *, timeout_ms: int = 5000) -> bool:
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QThread

    timer = QElapsedTimer()
    timer.start()
    while timer.elapsed() < timeout_ms:
        QCoreApplication.processEvents()
        if predicate():
            return True
        QThread.msleep(10)
    QCoreApplication.processEvents()
    return bool(predicate())


def _write_project(root: Path) -> dict[str, Path]:
    (root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    folder = root / "experiments" / "tutorial"
    folder.mkdir(parents=True)
    spec = folder / "case.experimentspec"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner = folder / "case.py"
    runner.write_text("# generated runner; do not edit\n", encoding="utf-8")
    notebook = folder / "case.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "cells": [
                    {
                        "cell_type": "code",
                        "execution_count": None,
                        "metadata": {},
                        "outputs": [],
                        "source": ["print('hello')\n"],
                    }
                ],
                "metadata": {},
                "nbformat": 4,
                "nbformat_minor": 5,
            }
        ),
        encoding="utf-8",
    )
    return {"spec": spec, "runner": runner, "notebook": notebook}


def _create_window(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[object, dict]:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    paths = _write_project(tmp_path)
    window = app.create_workbench_window(settings=WorkbenchSettings.create(), project_root=tmp_path)
    window.resize(1200, 800)
    window.show()
    return window, paths


def _set_mode(window: object, mode: str) -> None:
    from PySide6.QtWidgets import QComboBox

    selector = window.findChild(QComboBox, "workbench_mode_selector")
    assert selector is not None
    selector.setCurrentText(mode)
    assert window.property("active_workbench_mode") == mode


def _editor_for(window: object, path: Path):
    from PySide6.QtWidgets import QWidget

    for widget in window.findChildren(QWidget, "source_editor"):
        if widget.property("source_path") == str(path):
            return widget
    return None


def _notebook_detach_button(editor: object):
    from PySide6.QtWidgets import QPushButton

    return editor.findChild(QPushButton, "source_editor_detach_notebook")


def _tree_index_for(window: object, relative_path: str):
    from PySide6.QtCore import QModelIndex
    from PySide6.QtWidgets import QTreeView

    from gui.pyxcybsim_workbench.widgets.project_tree import (
        NODE_RELATIVE_PATH_ROLE,
        project_tree_item_data,
    )

    tree = window.findChild(QTreeView, "project_tree")
    model = tree.model()

    def walk(index):
        if project_tree_item_data(index, NODE_RELATIVE_PATH_ROLE) == relative_path:
            return index
        for _attempt in range(20):  # bounded: lazy nodes may keep reporting more
            if not model.canFetchMore(index):
                break
            model.fetchMore(index)
        for row in range(model.rowCount(index)):
            found = walk(model.index(row, 0, index))
            if found is not None:
                return found
        return None

    found = walk(model.index(0, 0, QModelIndex()))
    return tree, found


def _open_tree_context_menu(monkeypatch: pytest.MonkeyPatch, window: object, relative: str) -> None:
    """Right-click a tree item, closing the modal menu as soon as it is shown.

    Patching `QMenu.exec` does not reach the PySide6 binding, so the menu really
    opens; a bounded single-shot timer closes it and `exec` returns.
    """

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    window.setProperty("last_project_refresh_reason", "test_detach_mode")
    window._refresh_project_tree(full_rescan=False)
    assert _process_qt_until(lambda: window.property("project_tree_refresh_running") is False)
    tree, index = _tree_index_for(window, relative)
    assert index is not None, f"{relative} not in project tree"
    parent = index.parent()
    while parent.isValid():
        tree.expand(parent)
        parent = parent.parent()
    tree.scrollTo(index)
    window.setProperty("last_context_menu_detach_enabled", None)

    attempts = {"left": 300}

    def close_menu() -> None:
        popup = QApplication.activePopupWidget()
        if popup is not None:
            popup.close()
        elif attempts["left"] > 0:
            attempts["left"] -= 1
            QTimer.singleShot(10, close_menu)

    QTimer.singleShot(0, close_menu)
    tree.customContextMenuRequested.emit(tree.visualRect(index).center())


# --- Project-tree Detach Copy ----------------------------------------------------


def test_tree_detach_copy_follows_the_mode_and_updates_without_reopening(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, _paths = _create_window(monkeypatch, tmp_path)
    relative = "experiments/tutorial/case.ipynb"
    try:
        assert window.property("active_workbench_mode") == "standard"
        _open_tree_context_menu(monkeypatch, window, relative)
        assert window.property("last_context_menu_detach_enabled") is False
        assert window.property("last_context_menu_detach_tooltip") == DETACH_REQUIRES_ADVANCED_MESSAGE

        _set_mode(window, "advanced")
        _open_tree_context_menu(monkeypatch, window, relative)
        assert window.property("last_context_menu_detach_enabled") is True

        _set_mode(window, "standard")
        _open_tree_context_menu(monkeypatch, window, relative)
        assert window.property("last_context_menu_detach_enabled") is False
    finally:
        window.close()


def test_tree_detach_copy_stays_disabled_in_advanced_for_non_detachable_artifacts(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, _paths = _create_window(monkeypatch, tmp_path)
    try:
        _set_mode(window, "advanced")
        _open_tree_context_menu(monkeypatch, window, "experiments/tutorial/case.experimentspec")
        assert window.property("last_context_menu_detach_enabled") is False
        assert window.property("last_context_menu_detach_tooltip") != DETACH_REQUIRES_ADVANCED_MESSAGE
    finally:
        window.close()


# --- Generated-notebook Detach button ----------------------------------------------


def test_generated_notebook_detach_button_follows_mode_switches_in_place(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, paths = _create_window(monkeypatch, tmp_path)
    try:
        window._open_workbench_artifact_path(paths["notebook"], explicit=True)
        editor = _editor_for(window, paths["notebook"])
        assert editor is not None
        button = _notebook_detach_button(editor)
        assert button is not None

        assert not button.isEnabled()
        assert button.toolTip() == DETACH_REQUIRES_ADVANCED_MESSAGE

        _set_mode(window, "advanced")
        assert _editor_for(window, paths["notebook"]) is editor  # same document, not reopened
        assert button.isEnabled()
        assert editor.property("generated_artifact_detach_enabled") is True

        _set_mode(window, "standard")
        assert not button.isEnabled()
        assert editor.property("generated_artifact_detach_enabled") is False
    finally:
        window.close()


def test_generated_notebook_opened_in_advanced_starts_with_detach_available(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, paths = _create_window(monkeypatch, tmp_path)
    try:
        _set_mode(window, "advanced")
        window._open_workbench_artifact_path(paths["notebook"], explicit=True)
        button = _notebook_detach_button(_editor_for(window, paths["notebook"]))
        assert button is not None and button.isEnabled()
    finally:
        window.close()


def test_generated_notebook_detach_still_performs_the_existing_copy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, paths = _create_window(monkeypatch, tmp_path)
    try:
        _set_mode(window, "advanced")
        window._open_workbench_artifact_path(paths["notebook"], explicit=True)
        editor = _editor_for(window, paths["notebook"])
        original = paths["notebook"].read_text(encoding="utf-8")

        _notebook_detach_button(editor).click()

        assert editor.property("last_detached_copy_ok") is True
        assert Path(str(editor.property("last_detached_copy_path"))).name == "case__detached.ipynb"
        assert paths["notebook"].read_text(encoding="utf-8") == original
    finally:
        window.close()


def test_non_generated_documents_have_no_detach_button(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    window, paths = _create_window(monkeypatch, tmp_path)
    try:
        _set_mode(window, "advanced")
        window._open_workbench_artifact_path(paths["spec"], explicit=True)
        editor = _editor_for(window, paths["spec"])
        assert editor is not None
        assert _notebook_detach_button(editor) is None
    finally:
        window.close()


def test_generated_artifacts_stay_read_only_in_both_modes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from PySide6.QtWidgets import QPushButton

    window, paths = _create_window(monkeypatch, tmp_path)
    try:
        for mode in ("standard", "advanced", "standard"):
            _set_mode(window, mode)
            for key in ("notebook", "runner"):
                window._open_workbench_artifact_path(paths[key], explicit=True)
                editor = _editor_for(window, paths[key])
                assert editor is not None, (mode, key)
                assert editor.property("editable_source") is False, (mode, key)
                assert editor.property("source_status") in {"generated", "stale_generated"}
                save = editor.findChild(QPushButton, "source_editor_save")
                assert save is not None and not save.isEnabled(), (mode, key)
    finally:
        window.close()
