"""Normal Workbench entry point and editor/tree/Audit synchronization with the fake."""

import json
import os

import pytest
from test_model_spec_parser_linear import COMPLETE_LINEAR_SPEC

from gui.pyxcybsim_workbench.main_window import create_main_window
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import qt as qt
from tests.gui.test_workbench_llm_execution import until

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network"),
              pytest.mark.skipif(os.name != "nt", reason="Windows file authority")]


@pytest.fixture
def workbench(qt, tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "user"))
    window = create_main_window(project_root=project, explicit_project_root=True)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    try:
        yield window, ui, project
    finally:
        from PySide6.QtWidgets import QWidget

        # Dirty-buffer tests verify the rejection before explicitly discarding
        # their test-only edits during teardown.
        for editor in window.findChildren(QWidget, "source_editor"):
            editor.setProperty("document_dirty", False)
        window.close()
        qt.processEvents()


def propose(qt, ui, path, source, *, modify=False):
    from PySide6.QtWidgets import QPushButton

    ui.question.setPlainText(source)
    ui.findChild(QPushButton, "llm_supervised_linear").click()
    dialog = ui.a1_dialog
    dialog.path.setText(str(path))
    dialog.intent.setCurrentIndex(1 if modify else 0)
    dialog.ownership.setChecked(True)
    dialog.prepare_button.click()
    assert dialog.turn_button.isEnabled(), dialog.status.text()
    assert "create-model-linear-spec.prompt.md" in dialog.exact.toPlainText()
    assert not dialog.apply_button.isEnabled()
    dialog.turn_button.click()
    until(qt, lambda: dialog.review is not None)
    assert dialog.candidate.toPlainText() == source
    assert "validate_linear_model_spec" in dialog.validation.toPlainText()
    assert dialog.apply_button.isEnabled()
    return dialog


def latest_receipt(ui):
    title, sections, _ = ui._audit_records[-1]
    assert title == "Supervised LINEAR application"
    return json.loads(sections[0][1])


def test_create_modify_refresh_and_receipt(qt, workbench):
    from PySide6.QtWidgets import QPlainTextEdit, QTreeView

    from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path

    window, ui, project = workbench
    path = project / "models" / "models_py" / "single.modelspec"
    path.parent.mkdir(parents=True)
    dialog = propose(qt, ui, path, COMPLETE_LINEAR_SPEC)
    assert not path.exists()
    dialog.apply_button.click()
    assert latest_receipt(ui)["status"] == "applied"
    assert path.read_bytes() == COMPLETE_LINEAR_SPEC.encode()
    tree = window.findChild(QTreeView, "project_tree")
    until(qt, lambda: select_relative_path(tree, path.relative_to(project)))
    editor = window.findChild(QPlainTextEdit, "source_editor_text")
    assert editor.toPlainText() == COMPLETE_LINEAR_SPEC
    dialog.close_button.click()
    edited = COMPLETE_LINEAR_SPEC + "\n# Explicit edit.\n"
    dialog = propose(qt, ui, path, edited, modify=True)
    assert "Explicit edit." in dialog.diff.toPlainText()
    assert editor.toPlainText() == COMPLETE_LINEAR_SPEC
    dialog.apply_button.click()
    receipt = latest_receipt(ui)
    assert receipt["status"] == "applied"
    assert receipt["synchronization"] == "editor_reloaded_tree_refresh_requested"
    assert editor.toPlainText() == edited
    assert path.read_bytes() == edited.encode()
    assert path.with_name(receipt["backup_name"]).read_bytes() == COMPLETE_LINEAR_SPEC.encode()
    assert ui.question.toPlainText() == edited


@pytest.mark.parametrize("outcome", ["declined", "dirty_editor_buffer", "cancelled"])
def test_decline_dirty_editor_and_cancel_preserve_drafts(qt, workbench, outcome):
    from PySide6.QtWidgets import QPlainTextEdit

    window, ui, project = workbench
    path = project / "single.modelspec"
    path.write_bytes(COMPLETE_LINEAR_SPEC.encode())
    window._open_workbench_artifact_path(path, explicit=True)
    editor = window.findChild(QPlainTextEdit, "source_editor_text")
    proposal = COMPLETE_LINEAR_SPEC + "\n# Proposed.\n"
    dialog = propose(qt, ui, path, proposal, modify=True)
    if outcome == "dirty_editor_buffer":
        editor.setPlainText("Unsaved editor draft")
        dialog.apply_button.click()
        assert editor.toPlainText() == "Unsaved editor draft"
    elif outcome == "cancelled":
        # Hiding the Assistant revokes the unconsumed proposal.
        window._toggle_assistant(False)
        assert ui.a1_dialog is None
    else:
        dialog.close_button.click()
    assert latest_receipt(ui)["status"] == outcome
    assert ui.question.toPlainText() == proposal
    assert path.read_bytes() == COMPLETE_LINEAR_SPEC.encode()
