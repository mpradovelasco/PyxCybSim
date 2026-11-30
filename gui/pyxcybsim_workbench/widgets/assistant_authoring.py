"""Conversation entry and review for supervised LINEAR source authoring."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.authoring import LIMITATIONS, FakeAuthoringBackend, run_authoring
from core.llm.prompts import PromptError

from ..services.a1_source_application import SourceAuthoring, capture_destination, check_destination_current
from ..services.source_persistence import SourceFormatError, editor_text
from .llm_execution_worker import LlmExecutionWorker
from .source_editor import reload_clean_text_source, source_buffer_text


_STATUS = {
    "applied": "Applied the reviewed source.",
    "declined": "Proposal declined. Your draft and source are preserved.",
    "cancelled": "Authoring cancelled.",
    "destination_occupied": "The creation destination is occupied.",
    "destination_revision_changed": "The saved revision changed. Prepare a fresh proposal.",
    "dirty_editor_buffer": "An open editor has unsaved changes.",
    "incompatible_editor_buffer": "An open editor does not match the reviewed saved revision.",
    "file_operation_rolled_back": "Publication failed and the original was restored.",
    "publication_conflict_backup_retained": "Publication conflicted with another writer. The original is in the recovery file.",
}


def _editors(window, path):
    from PySide6.QtWidgets import QPlainTextEdit, QWidget

    found = []
    for widget in window.findChildren(QWidget, "source_editor"):
        source = widget.property("source_path")
        if source and Path(str(source)).resolve() == path:
            found.append((widget, widget.findChild(QPlainTextEdit, "source_editor_text")))
    return found


def _check_editor(window, destination):
    for widget, buffer in _editors(window, destination.path):
        if widget.property("document_dirty"):
            raise AssistanceError("dirty_editor_buffer")
        try:
            expected = editor_text(destination.original.encode("utf-8")) if destination.original is not None else None
        except SourceFormatError as exc:
            raise AssistanceError("incompatible_editor_buffer") from exc
        if buffer is None or source_buffer_text(buffer) != expected:
            raise AssistanceError("incompatible_editor_buffer")


def _sync(window, destination, receipt):
    try:
        window._refresh_project_tree(full_rescan=False, dirty_paths=(destination.path.parent,))
    except Exception:
        return "tree_refresh_failed"
    try:
        saved = capture_destination(destination.root, destination.path, c.Intent.REFINE, user_owned=True)
        if saved.revision != receipt.applied_hash:
            return "disk_changed_after_apply"
        _check_editor(window, destination)
        for widget, buffer in _editors(window, saved.path):
            reload_clean_text_source(widget, buffer, saved.original, expected_identity=saved.file_id[0])
        window._open_workbench_artifact_path(saved.path, explicit=True)
    except (AssistanceError, OSError, RuntimeError):
        return "editor_reload_failed"
    return "editor_reloaded_tree_refresh_requested"


def show_authoring_dialog(owner, window, selected_path):
    """The dialog reads the existing draft without claiming or replacing it."""
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import (
        QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
        QPlainTextEdit, QPushButton, QTabWidget, QVBoxLayout,
    )

    class AuthoringDialog(QDialog):
        def __init__(self):
            super().__init__(window)
            self.setObjectName("assistant_linear_authoring")
            self.setWindowTitle("Supervised LINEAR authoring")
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self.resize(750, 570)
            self.turn = self.review = self.worker = None
            self.review_closed = False
            self.started = False
            self.cancelled = False
            self.conversation_id = owner.conversation.conversation_id
            self.project = Path(owner.project.text())

            layout = QVBoxLayout(self)
            form = QFormLayout()
            layout.addLayout(form)
            project = QLabel(str(self.project))
            project.setTextFormat(Qt.TextFormat.PlainText)
            project.setWordWrap(True)
            form.addRow("Active project", project)
            self.intent = QComboBox()
            self.intent.addItem("Create", c.Intent.CREATE.value)
            self.intent.addItem("Modify", c.Intent.REFINE.value)
            self.path = QLineEdit()
            self.path.setObjectName("a1_destination")
            self.path.setPlaceholderText("Project-relative .modelspec path")
            selected = Path(selected_path) if selected_path else None
            if selected and selected.suffix.lower() == ".modelspec" and selected.is_relative_to(self.project):
                self.path.setText(selected.relative_to(self.project).as_posix())
                self.intent.setCurrentIndex(1 if selected.exists() else 0)
            form.addRow("Operation", self.intent)
            form.addRow("Destination", self.path)
            self.ownership = QCheckBox("I own this source and authorize this destination.")
            self.ownership.setObjectName("a1_ownership")
            form.addRow(self.ownership)
            self.status = QLabel("Offline fake. Paste the complete proposed LINEAR source in the Conversation draft.")
            self.status.setObjectName("a1_status")
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setWordWrap(True)
            layout.addWidget(self.status)

            tabs = QTabWidget()
            self.exact = QPlainTextEdit()
            self.candidate = QPlainTextEdit()
            self.diff = QPlainTextEdit()
            self.validation = QPlainTextEdit()
            for title, control in (("Exact input and guide", self.exact), ("Candidate", self.candidate),
                                   ("Exact diff", self.diff), ("Validation", self.validation)):
                control.setReadOnly(True)
                tabs.addTab(control, title)
            self.candidate.setObjectName("a1_candidate")
            self.diff.setObjectName("a1_diff")
            self.validation.setObjectName("a1_validation")
            self.tabs = tabs
            layout.addWidget(tabs, 1)

            actions = QHBoxLayout()
            layout.addLayout(actions)
            self.prepare_button = QPushButton("Prepare proposal")
            self.turn_button = QPushButton("Run fake turn")
            self.apply_button = QPushButton("Apply reviewed source")
            self.close_button = QPushButton("Cancel")
            for name, button, action in (
                ("a1_prepare", self.prepare_button, self.prepare),
                ("a1_run", self.turn_button, self.run_turn),
                ("a1_apply", self.apply_button, self.apply_review),
                ("a1_decline", self.close_button, self.reject),
            ):
                button.setObjectName(name)
                button.setAutoDefault(False)
                button.clicked.connect(action)
                actions.addWidget(button)
            self.turn_button.setEnabled(False)
            self.apply_button.setEnabled(False)
            self.timer = QTimer(self)
            self.timer.setInterval(25)
            self.timer.timeout.connect(self.poll)

        def check_scope(self):
            if (not self.project.is_absolute()
                    or self.project != Path(str(window.property("project_root")))
                    or owner.project.text() != str(self.project)
                    or self.conversation_id != owner.conversation.conversation_id):
                raise AssistanceError("active_project_or_conversation_changed")
            if self.turn is not None and owner.question.toPlainText() != self.turn.request.question:
                raise AssistanceError("draft_changed_prepare_again")

        def prepare(self):
            try:
                self.check_scope()
                if not self.path.text().strip():
                    raise AssistanceError("explicit_destination_required")
                path = self.project / Path(self.path.text())
                destination = capture_destination(self.project, path, c.Intent(self.intent.currentData()),
                                                  user_owned=self.ownership.isChecked())
                _check_editor(window, destination)
                self.turn = SourceAuthoring(destination, FakeAuthoringBackend(), "workbench-offline-fake",
                                            owner.question.toPlainText())
            except (AssistanceError, PromptError, OSError, ValueError) as exc:
                self.set_status(str(exc))
                return
            for control in (self.path, self.intent, self.ownership, self.prepare_button):
                control.setEnabled(False)
            request = self.turn.request
            self.exact.setPlainText(request.composition.system + "\n\nEXACT USER INPUT\n" + request.composition.user)
            self.set_status("Review the exact input and installed guide, then run the local fake turn.")
            self.turn_button.setEnabled(True)

        def run_turn(self):
            self.turn_button.setEnabled(False)
            try:
                self.check_scope()
                _check_editor(window, self.turn.destination)
                check_destination_current(self.turn.destination)
            except (AssistanceError, OSError) as exc:
                self.turn.backend.close_session(self.turn.request.session)
                self.record(self.turn.reject(str(exc)))
                return
            turn = self.turn
            self.started = True
            self.worker = LlmExecutionWorker(lambda token: run_authoring(turn.backend, turn.request, token))
            self.worker.start()
            self.timer.start()
            self.set_status("Waiting for the local fake proposal…")

        def poll(self):
            value = self.worker.poll()
            if value is None:
                return
            self.timer.stop()
            self.worker = None
            ok, review = value
            if not ok:
                self.record(self.turn.reject("backend_failed"))
                return
            try:
                self.check_scope()
                check_destination_current(self.turn.destination)
                self.turn.receive(review)
            except (AssistanceError, OSError) as exc:
                self.record(self.turn.reject(str(exc)))
                return
            self.review = review
            if review.candidate is None:
                self.record(self.turn.reject(review.status))
                return
            self.candidate.setPlainText(review.candidate.text)
            self.diff.setPlainText(review.diff)
            self.validation.setPlainText("\n".join(
                f"{check.status.value.upper()} · {check.api} · {', '.join(check.diagnostics)}"
                for check in review.validation) + "\n\n" + LIMITATIONS)
            self.tabs.setCurrentWidget(self.diff)
            self.apply_button.setEnabled(review.applicable)
            self.close_button.setText("Decline")
            self.set_status("Review the complete candidate and exact diff."
                            if review.applicable else "This proposal cannot be applied. See Validation.")

        def apply_review(self):
            self.apply_button.setEnabled(False)
            permit = self.turn.authorize(self.review, explicit_action=True)
            receipt = self.turn.apply(permit, check_scope=self.check_scope,
                                      check_editor=lambda dest: _check_editor(window, dest))
            self.review_closed = True
            if receipt.status == "applied":
                receipt = replace(receipt, synchronization=_sync(window, self.turn.destination, receipt))
            self.record(receipt)

        def set_status(self, text):
            self.status.setText(_STATUS.get(text, text))

        def record(self, receipt):
            self.review_closed = True
            if self.conversation_id == owner.conversation.conversation_id:
                owner.add_card("Supervised LINEAR application",
                               (("Application receipt", json.dumps(asdict(receipt), indent=2)),))
            self.close_button.setText("Close")
            message = _STATUS.get(receipt.status, receipt.status)
            if receipt.backup_name:
                message += " Recovery file: " + str(self.turn.destination.path.with_name(receipt.backup_name))
            if receipt.staging_name:
                message += " Retained staging file: " + receipt.staging_name
            if receipt.status == "applied":
                message += " · " + receipt.synchronization.replace("_", " ")
            self.set_status(message)

        def done(self, result):
            self.timer.stop()
            if self.worker is not None:
                self.worker.cancel()
                self.worker = None
            if self.turn is not None and not self.review_closed:
                if not self.started:
                    self.turn.backend.close_session(self.turn.request.session)
                status = "declined" if self.review and not self.cancelled else "cancelled"
                self.record(self.turn.reject(status))
            super().done(result)

        def cancel_turn(self):
            self.cancelled = True
            self.reject()

    dialog = AuthoringDialog()
    dialog.show()
    return dialog
