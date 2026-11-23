"""Optional PySide6 widgets for LLM assistance prompt previews."""

from __future__ import annotations

import json
import time
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..app import require_qt_runtime
from ..services.llm_assist_service import build_llm_prompt_bundle, summarize_llm_prompt_bundle
from ..viewmodels.llm_assist import LlmAssistMode, LlmAssistRequest, LlmPromptBundle


def _project_settings_failure_message(error, project, fallback):
    """Classify the protected association without exposing raw storage errors."""
    from core.config.paths import is_inside_installation
    from core.llm.state import StateError

    if isinstance(error, StateError) and error.args == ("state_inside_installation_forbidden",) and project:
        try:
            protected = is_inside_installation(project)
        except (OSError, ValueError):
            protected = False
        if protected:
            return ('The project association points inside the PyxCybSim installation. In Settings → Project association, '
                    'select a folder outside the installation, or clear the field to work without a project. '
                    'Click "Use this project association", then reopen Manage LLM profiles.')
    return fallback


def _history_failure_message(code):
    """Whitelist persistence diagnostics; never echo an exception or file content."""
    reasons = {
        "history_persistence_not_permitted": "Effective policy does not permit saving.",
        "history_revision_changed_or_deleted": "The saved revision changed or was deleted; no overwrite was made.",
        "history_creation_conflict": "A saved record already exists; no overwrite was made.",
        "history_quota_review_deletion_required": "The local history quota was reached. Review retention or deletion in History.",
        "history_record_limit": "The complete conversation exceeds the saved-record byte limit shown in History. Nothing was truncated. Keep this conversation open to retain unsaved messages.",
        "invalid_history_record": "The conversation does not meet the History record contract; the previous saved version is unchanged.",
        "invalid_history_turn": "A message or its provenance does not meet the History validation contract; the previous saved version is unchanged.",
        "invalid_history_provenance": "Conversation provenance could not be verified; the previous saved version is unchanged.",
        "state_storage_unavailable": "Local storage could not complete the write. Check storage access and retry Save.",
        "state_storage_unavailable_or_locked": "Local storage is inaccessible or busy. Check access or retry Save after the other operation finishes.",
        "history_save_cancelled": "Saving was cancelled. Check the last committed version in History.",
        "history_committed_turn_changed": "An already saved message changed; no overwrite was made.",
        "history_commit_identity_mismatch": "The saved conversation identity changed; no overwrite was made.",
    }
    if code not in reasons:
        return "History unsaved: local persistence could not complete. Existing messages remain in Conversation."
    return f"History unsaved: {reasons[code]} [{code}]"


def create_llm_assist_placeholder() -> Any:
    """Create a compact placeholder for PyxCybSim LLM assistance."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("llm_assist_placeholder")
    widget.setProperty("llm_assist_available", True)
    widget.setProperty("provider_execution", False)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("LLM Assist")
    title.setObjectName("llm_assist_placeholder_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget


def create_llm_assist_widget(
    bundle: LlmPromptBundle | None = None,
    *,
    parent: Any | None = None,
    project_root: Path | None = None,
    mode: str = "standard",
    service_factory=None,
    current_artifact=None,
    cancel_on_hide: bool = True,
    authoring_workspace=None,
    workspace_agent_binding=None,
) -> Any:
    """Keep offline planning alongside separately authorized shared execution."""

    require_qt_runtime()
    from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

    if bundle is None:
        bundle = build_llm_prompt_bundle(
            LlmAssistRequest(
                mode=LlmAssistMode.REVIEW,
                instruction="Review the selected PyxCybSim artifact.",
            )
        )

    class AssistancePanel(QWidget):
        def add_scientific_result(self, result):
            """Explicit local handoff of a materialized result to this conversation."""
            return self.execution.add_scientific_result(result)

        def shutdown(self, *, closing=False):
            self.execution.cancel()
            if closing:
                page = getattr(self.execution, "workspace_agent_page", None)
                if page is not None:
                    page.shutdown()
                self.execution.research_page.reset()
                self.execution.revoke_all_continuity_permissions()
                self.execution.revoke_all_generation_permissions()

        def hideEvent(self, event):  # noqa: N802
            if cancel_on_hide:
                self.shutdown()
            super().hideEvent(event)

        def closeEvent(self, event):  # noqa: N802
            self.shutdown(closing=True)
            super().closeEvent(event)

        def set_mode(self, value):
            self.execution.mode.setCurrentText(value)

    widget = AssistancePanel(parent)
    widget.setObjectName("llm_assist")
    widget.setProperty("llm_assist_available", True)
    widget.setProperty("provider_execution", False)
    widget.setProperty("provider_status", bundle.provider_status.value)
    widget.setProperty("mode", bundle.mode.value)
    widget.setProperty("target_path", "" if bundle.target_path is None else str(bundle.target_path))
    widget.setProperty("source_status", "" if bundle.source_status is None else bundle.source_status)
    widget.setProperty("prompt_layer_count", len(bundle.prompt_layers))
    widget.setProperty("context_snippet_count", len(bundle.context_snippets))

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    preview = QPlainTextEdit()
    preview.setObjectName("llm_assist_prompt_preview")
    preview.setReadOnly(True)
    preview.setPlainText(_prompt_preview_text(bundle))
    widget.execution = _create_execution_widget(project_root=project_root, mode=mode,
                                                service_factory=service_factory,
                                                current_artifact=current_artifact,
                                                authoring_workspace=authoring_workspace)
    widget.execution.tabs.addTab(preview, "Offline plan")
    widget.execution.diagnostics_menu.addAction("Offline prompt plan", lambda: widget.execution.navigate(6))
    from .assistant_context import create_sources_inventory
    execution = widget.execution
    execution.sources_page = create_sources_inventory(execution)
    execution.tabs.addTab(execution.sources_page, "Sources")
    execution.more_menu.addAction("Sources…", lambda: execution.navigate(7))
    execution.sources_page.discoveryRequested.connect(execution.discover_project_sources)
    execution.sources_page.consultationRequested.connect(execution.consult_project_sources)
    execution.sources_page.currentnessRequested.connect(execution.check_project_sources)
    execution.sources_page.selectionChanged.connect(execution.invalidate)
    execution.sources_page.reviewRequested.connect(execution.review_sources_in_question)
    execution.sources_page.presentationChanged.connect(execution.update_source_context_notice)
    execution.sources_page.datasetRequested.connect(lambda: execution.choose_attachment(scientific=True))
    execution.sources_page.resultRemovalRequested.connect(execution.remove_scientific_result)
    execution.sources_page.resultDeclarationRequested.connect(execution.declare_scientific_result_unit)
    execution.update_source_context_notice()
    execution._local_buttons.extend((execution.sources_page.discover, execution.sources_page.consult,
                                    execution.sources_page.check, execution.sources_page.add_suggestion))
    from .assistant_research import create_research_page
    execution.research_page = create_research_page(execution)
    research_index = execution.tabs.addTab(execution.research_page, "Research")
    execution.more_menu.addAction("Internet research…", lambda: execution.navigate(research_index))
    execution.research_button.clicked.connect(lambda: execution.navigate(research_index))
    execution.tabs.addTab(execution.prepared_context_page, "Context Preview")
    if workspace_agent_binding is not None and authoring_workspace is not None:
        from .assistant_workspace_agent import install_workspace_agent

        execution.workspace_agent_page = install_workspace_agent(execution, authoring_workspace, workspace_agent_binding)
        execution.agent_mode_button.show()
        execution.page_changed(execution.tabs.currentIndex())
    execution.install_action_guidance()
    execution.update_context_status()
    preview.setPlaceholderText("Static offline plan; not the current authorized provider request.")
    layout.addWidget(widget.execution, 1)
    return widget


def _prompt_preview_text(bundle: LlmPromptBundle) -> str:
    lines = ["Summary:"]
    lines.extend(f"{key}: {value}" for key, value in summarize_llm_prompt_bundle(bundle))
    lines.append("")
    lines.append(bundle.prompt_text)
    return "\n".join(lines)


def _create_execution_widget(*, project_root, mode, service_factory, current_artifact=None,
                             authoring_workspace=None):
    from weakref import ref as weakref_ref

    from PySide6.QtCore import QEvent, QSignalBlocker, Qt, QTimer
    from PySide6.QtGui import QPalette, QResizeEvent, QShortcut
    from PySide6.QtWidgets import (
        QAbstractScrollArea,
        QApplication,
        QCheckBox,
        QDialog,
        QDialogButtonBox,
        QFileDialog,
        QFormLayout,
        QGridLayout,
        QHBoxLayout,
        QInputDialog,
        QLabel,
        QLayout,
        QLineEdit,
        QListWidget,
        QMenu,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QTabWidget,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    from core.llm import contracts as c
    from core.llm import scientific_memory as memory
    from core.llm.context import selection_budget
    from core.llm.rag import EmbeddingRecipe
    from core.llm.research import ResearchError
    from core.llm.state import Conversation, HistoryTurn, StateError
    from core.llm.workflows import WorkflowOutcome

    from ..services.llm_assist_service import (
        WorkbenchAssistance,
        attachment_context_handle,
        create_assistance_service,
        format_assistance_outcome,
        workflow_freshness_text,
        workflow_sections,
        workflow_source_freshness,
    )
    from ..services.scientific_file_context import scientific_file_label, scientific_file_summary
    from ..services.scientific_result_context import ScientificResult, capture_experiment_result
    from ..viewmodels.llm_assist import (
        AttachmentRejection,
        AttachmentSelection,
        ConversationWrites,
        HistorySelection,
        LlmQuestionInput,
        ScientificMemoryOwner,
        replace_attachment_snapshots,
    )
    from .assistant_context import create_context_summary, create_memory_inventory
    from .assistant_transcript import create_transcript
    from .llm_execution_worker import LlmExecutionWorker
    from .safe_wheel import form_control_classes

    QComboBox, QSpinBox = form_control_classes()
    response_formats = {
        c.OutputMode.JSON_SCHEMA: ("Provider JSON Schema", "The provider is asked to enforce this workflow schema."),
        c.OutputMode.JSON_OBJECT: ("Provider JSON object", "The provider is asked for a JSON object. The Assistant validates the workflow report locally."),
        c.OutputMode.PROMPT_ONLY_JSON: ("Prompt-only JSON", "The prompt asks for JSON without provider enforcement."),
        c.OutputMode.TEXT: ("Text", "Ordinary text generation."),
    }

    def response_format_text(output):
        label, explanation = response_formats[output.mode]
        if output.schema_name:
            label += f" · {output.schema_name}"
        return f"{label}. {explanation}"

    factory = service_factory or create_assistance_service

    class SessionCard(QWidget):
        """Keep immutable workflow provenance separate from observed source status."""

        workflow: WorkflowOutcome | None = None

        def refresh_source(self):
            if self.workflow is not None:
                self.freshness = workflow_source_freshness(self.workflow)
                self.source_status.setText(workflow_freshness_text(self.workflow, self.freshness))

    class ExactPreview(QPlainTextEdit):
        """Keep exact Audit text without laying out an unseen large document."""

        def __init__(self):
            super().__init__()
            self._pending_text = None
            # Exact JSON/payload lines can be very long. Horizontal navigation
            # avoids reflowing the entire payload on every native resize.
            self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            self._resize_layout_timer = QTimer(self)
            self._pending_resize = None
            self._resize_layout_timer.setSingleShot(True)
            self._resize_layout_timer.timeout.connect(self.finish_resize_layout)

        def finish_resize_layout(self):
            self._resize_layout_timer.stop()
            pending, self._pending_resize = self._pending_resize, None
            if pending is not None:
                super().resizeEvent(QResizeEvent(*pending))
                self.viewport().update()

        def resizeEvent(self, event):  # noqa: N802
            # Qt still invalidates long NoWrap blocks during viewport resizing.
            # Keep their already shaped lines while the scroll-area geometry
            # changes, then do one text-control resize after the burst. Cursor,
            # text and viewport navigation remain in the existing Qt control.
            if (hasattr(self, "_resize_layout_timer") and self.document().characterCount() > 32768
                    and self.lineWrapMode() == QPlainTextEdit.LineWrapMode.NoWrap):
                self._pending_resize = (event.size(), event.oldSize())
                self._resize_layout_timer.start(40)
                QAbstractScrollArea.resizeEvent(self, event)
            else:
                super().resizeEvent(event)

        def setPlainText(self, text):
            self._resize_layout_timer.stop()
            self._pending_resize = None
            if self.isVisible():
                self._pending_text = None
                super().setPlainText(text)
            else:
                super().clear()
                self._pending_text = text

        def toPlainText(self):
            return self._pending_text if self._pending_text is not None else super().toPlainText()

        def clear(self):
            self._resize_layout_timer.stop()
            self._pending_resize = None
            self._pending_text = None
            super().clear()

        def showEvent(self, event):
            self.finish_resize_layout()
            if self._pending_text is not None:
                text, self._pending_text = self._pending_text, None
                super().setPlainText(text)
            super().showEvent(event)

        def keyPressEvent(self, event):  # noqa: N802
            self.finish_resize_layout()
            super().keyPressEvent(event)

        def wheelEvent(self, event):  # noqa: N802
            self.finish_resize_layout()
            super().wheelEvent(event)

        def mousePressEvent(self, event):  # noqa: N802
            self.finish_resize_layout()
            super().mousePressEvent(event)

    class OriginalSpanEdit(QPlainTextEdit):
        """Visible control markers keep a bijection to unmodified original code points."""

        def __init__(self):
            super().__init__()
            self.setReadOnly(True)
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse |
                Qt.TextInteractionFlag.TextSelectableByKeyboard)
            self.setAccessibleName("Exact original text. Visible ␟ means BOM; ␍ means carriage return.")
            self.raw, self.page_start, self.display = "", 0, ""

        def set_original(self, raw, start=0):
            from .assistant_transcript import PAGE_CHARS
            self.raw, self.page_start = raw, start
            page = raw[start:start + PAGE_CHARS]
            markers = {"\ufeff": "␟", "\r": "␍", "\u2028": "↵", "\u2029": "¶"}
            self.display = "".join(markers.get(char, char) for char in page)
            self.setPlainText(self.display)
            if self.toPlainText() != self.display:
                self.clear()
                raise memory.MemoryError("original_document_mapping_unavailable")

        def original_range(self):
            cursor = self.textCursor()
            start = self.page_start + memory.utf16_to_codepoint(self.display, cursor.selectionStart())
            end = self.page_start + memory.utf16_to_codepoint(self.display, cursor.selectionEnd())
            memory._range(start, end, len(self.raw))
            return start, end, self.raw[start:end]

    class MemoryDialog(QDialog):
        """Feature-local capture/review; it never owns an execution path."""

        def __init__(self, owner):
            super().__init__(owner)
            self.ui = owner
            self.setWindowTitle("Scientific working memory · this session")
            self.resize(1000, 740)
            self.draft = None
            self._inspected_revision = None
            self._projection_job = None
            self._projection_view = None
            self._projection_prepared_ref = None
            self._projection_timer = QTimer(self)
            self._projection_timer.setInterval(20)
            self._projection_timer.timeout.connect(self.poll_projection)
            outer = QVBoxLayout(self)
            explanation = QLabel("Derived claims only. Approval permits conversational reuse; scientific validation remains unknown. "
                "SEND consent is separate. No memory store; existing request Audit and answer/cache retention are independent.")
            explanation.setWordWrap(True)
            outer.addWidget(explanation)
            from PySide6.QtWidgets import QSplitter
            self.splitter = QSplitter()
            self.inventory = create_memory_inventory(self)
            self.records = self.inventory.records
            self.filter = self.inventory.filter
            self.required, self.optional, self.exclude = self.inventory.required, self.inventory.optional, self.inventory.exclude
            self.inventory.modeRequested.connect(self.request_changed)
            self.inventory.excludeOptionalRequested.connect(self.exclude_optional)
            self.inventory.inspect.clicked.connect(self.show_detail)
            self.inventory.captureRequested.connect(self.show_detail)
            self.records.activated.connect(lambda *_: self.show_detail())
            self.splitter.addWidget(self.inventory)
            self.detail_scroll = QScrollArea()
            self.detail_scroll.setWidgetResizable(True)
            self.detail_scroll.setMinimumWidth(0)
            self.detail_body = QWidget()
            self.detail_scroll.setWidget(self.detail_body)
            layout = QVBoxLayout(self.detail_body)
            # Let the feature-local scroll area grow its content to the controls'
            # minimum sizes instead of squeezing expanded scientific fields.
            layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            self.back = QPushButton("Back to records")
            self.back.setAutoDefault(False)
            self.back.clicked.connect(self.show_inventory)
            layout.addWidget(self.back)
            self.splitter.addWidget(self.detail_scroll)
            self.splitter.setSizes([390, 610])
            outer.addWidget(self.splitter, 1)
            source_row = QHBoxLayout()
            self.origins = QComboBox()
            self.origins.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.origins.setAccessibleName("Original retained message or selected source")
            source_row.addWidget(self.origins, 1)
            self.page_start = QSpinBox()
            self.page_start.setAccessibleName("Original page start character")
            source_row.addWidget(QLabel("Page start:"))
            source_row.addWidget(self.page_start)
            layout.addLayout(source_row)
            grid = self.review_grid = QGridLayout()
            grid.addWidget(QLabel("Original · ␟ = BOM, ␍ = CR; exact original preserved"), 0, 0)
            grid.addWidget(QLabel("Proposed statement · editable, individually reviewed"), 0, 1)
            self.original = OriginalSpanEdit()
            self.statement = QPlainTextEdit()
            self.original.setTabChangesFocus(True)
            self.statement.setTabChangesFocus(True)
            self.statement.setReadOnly(True)
            self.statement.setAccessibleName("Proposed scientific memory statement")
            grid.addWidget(self.original, 1, 0)
            grid.addWidget(self.statement, 1, 1)
            layout.addLayout(grid, 1)
            form = QFormLayout()
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
            self.review_form = QWidget()
            self.review_form.setLayout(form)
            self.kind = QComboBox()
            self.kind.addItems([k.value for k in memory.MemoryKind])
            self.kind.setAccessibleName("Scientific memory kind")
            form.addRow("&Kind:", self.kind)
            self.disposition = QComboBox()
            self.disposition.addItems(["proposed", "adopted_for_work", "rejected_for_work"])
            self.disposition.setAccessibleName("User working disposition, not scientific truth")
            form.addRow("&Disposition:", self.disposition)
            range_row = QHBoxLayout()
            self.range_start, self.range_end = QLineEdit(), QLineEdit()
            self.range_start.setAccessibleName("Exact original selection start, zero based")
            self.range_end.setAccessibleName("Exact original selection end, exclusive")
            range_row.addWidget(self.range_start)
            range_row.addWidget(QLabel("to"))
            range_row.addWidget(self.range_end)
            form.addRow("Original range:", range_row)
            self.units, self.scientific_scope = QLineEdit(), QLineEdit()
            self.units.setAccessibleName("Unit qualifier. Unchanged evidence retained; edits are user assertions")
            self.scientific_scope.setAccessibleName("Scientific scope qualifier. Unchanged evidence retained; edits are user assertions")
            self.omissions = QLineEdit()
            self.omissions.setReadOnly(True)
            self.omissions.setAccessibleName("Declared omissions preview; inspect exact list in provenance or edit as JSON")
            self.omissions_json = QPlainTextEdit()
            self.omissions_json.setTabChangesFocus(True)
            self.omissions_json.setMaximumHeight(90)
            self.omissions_json.setAccessibleName("Declared omissions JSON array of strings; spaces and order are significant")
            self.omissions_json.hide()
            self.edit_omissions = QPushButton("Edit omissions as JSON…")
            self.edit_omissions.setAutoDefault(False)
            self.edit_omissions.clicked.connect(lambda: self.run(self.begin_omissions_edit))
            omission_editor = QWidget()
            omission_layout = QVBoxLayout(omission_editor)
            omission_layout.setContentsMargins(0, 0, 0, 0)
            for control in (self.omissions, self.omissions_json, self.edit_omissions):
                omission_layout.addWidget(control)
            self.relations = QLineEdit()
            self.relations.setPlaceholderText("depends_on|record_id|revision; contradicts|record_id|revision")
            self.relations.setAccessibleName("Explicit dependency, contradiction or supersession relations")
            self.versions = QComboBox()
            self.versions.setAccessibleName("Retained immutable revisions for explicit restoration")
            retained_label = QLabel("Retained immutable revision · inspect only; Restore requires a new review")
            retained_label.setWordWrap(True)
            layout.addWidget(retained_label)
            layout.addWidget(self.versions)
            self.versions.activated.connect(lambda *_: self.inspect_record(revision=self.versions.currentData()))
            layout.addWidget(self.review_form)
            details = QWidget()
            detail_layout = QVBoxLayout(details)
            detail_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            for _index, (label, control) in enumerate((("Unit (edits are user assertions)", self.units),
                    ("Scope (edits are user assertions)", self.scientific_scope),
                    ("Declared omissions", omission_editor), ("Relations (optional)", self.relations))):
                buddy = QLabel(label)
                buddy.setWordWrap(True)
                buddy.setBuddy(control)
                detail_layout.addWidget(buddy)
                detail_layout.addWidget(control)
            self.provenance = QPlainTextEdit()
            self.provenance.setTabChangesFocus(True)
            self.provenance.setReadOnly(True)
            self.provenance.setAccessibleName("Exact origin references, dependencies, omissions and review identity")
            self.provenance.setMaximumHeight(140)
            detail_layout.addWidget(QLabel("Inspect exact provenance (read only)"))
            detail_layout.addWidget(self.provenance)
            details.hide()
            toggle_details = QPushButton("Scientific details…")
            toggle_details.setAutoDefault(False)
            toggle_details.clicked.connect(lambda: details.setVisible(not details.isVisible()))
            layout.addWidget(toggle_details)
            layout.addWidget(details)
            checks = QVBoxLayout()
            self.review_checks = QWidget()
            self.review_checks.setLayout(checks)
            self.fidelity = QCheckBox("I reviewed this paraphrase against its original")
            self.supported = QCheckBox("Original supports this statement")
            self.supported.setChecked(True)
            self.adopted = QCheckBox("I explicitly adopt this decision for work")
            for control in (self.fidelity, self.supported, self.adopted):
                control.setAccessibleName(control.text())
                checks.addWidget(control, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(self.review_checks)
            self.review_checks.hide()
            self.review_form.hide()
            actions = self.memory_actions = QGridLayout()
            self.buttons = {}
            for label, callback in (("Create proposal", self.capture), ("Approve revision", self.approve),
                    ("Reject draft", self.reject_draft), ("Withdraw", self.withdraw),
                    ("Supersede revision", self.edit_head), ("Restore revision", self.restore),
                    ("Delete derived record", self.delete_record), ("Edit and review", self.edit_head)):
                button = QPushButton(label)
                button.setAutoDefault(False)
                button.setAccessibleName(label)
                button.clicked.connect(lambda checked=False, callback=callback: self.run(callback))
                actions.addWidget(button, len(self.buttons) // 2, len(self.buttons) % 2)
                self.buttons[label] = button
            self.buttons['Approve revision'].setText("Approve this revision for reuse")
            self.buttons['Create proposal'].setText("Capture from original")
            help_text = {
                "Create proposal": "Select an exact original span first. Capture creates an unapproved local proposal; it sends nothing.",
                "Approve revision": "Review the original and statement individually. Approval permits reuse; scientific validation remains unverified. Send consent is separate.",
                "Reject draft": "Discard this unapproved proposal without publishing a revision.",
                "Withdraw": "Select a record to withdraw its approval. Dependent memory must be reviewed again.",
                "Supersede revision": "Select a record and review a new revision. Earlier approval cannot approve changed content.",
                "Restore revision": "Select a retained revision. Restoration creates a draft requiring fresh review.",
                "Delete derived record": "Select a derived record. Deletion also removes dependent memory; original sources remain.",
                "Edit and review": "Select a record, compare with its original and approve changes individually.",
            }
            for name, button in self.buttons.items():
                button.setToolTip(help_text[name])
                button.setWhatsThis(help_text[name])
            self.buttons['Approve revision'].setStyleSheet("font-weight: 600;")
            self.help_shortcut = QShortcut("F1", self)
            self.help_shortcut.activated.connect(owner.show_control_help)
            layout.addLayout(actions)
            self.info = QLabel("Select an exact original span, then create a local proposal. Coverage: selected span only.")
            self.info.setWordWrap(True)
            self.info.setAccessibleName("Memory provenance, freshness, coverage and operation status")
            layout.addWidget(self.info)
            close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            for button in close.buttons():
                button.setAutoDefault(False)
            close.rejected.connect(self.close)
            disclosure = QLabel("Excluded as memory. Its original text can still be included through previous messages or explicit History selections.")
            disclosure.setWordWrap(True)
            layout.addWidget(disclosure)
            outer.addWidget(close)
            review_order = (self.original, self.statement, self.kind, self.disposition,
                self.range_start, self.range_end, toggle_details, self.units, self.scientific_scope,
                self.edit_omissions, self.omissions_json, self.relations, self.provenance,
                self.fidelity, self.supported, self.adopted, self.buttons['Approve revision'],
                self.buttons['Reject draft'])
            for first, second in zip(review_order, review_order[1:], strict=False):
                QWidget.setTabOrder(first, second)
            self.origins.currentIndexChanged.connect(self.load_origin)
            self.page_start.valueChanged.connect(self.load_page)
            self.original.selectionChanged.connect(self.selection_changed)
            self.records.currentRowChanged.connect(self.inspect_record)
            self.refresh()
            self.clamp_geometry()

        def clamp_geometry(self, *_):
            if getattr(self, '_clamping', False):
                return
            self._clamping = True
            try:
                available = self.screen().availableGeometry()
                frame = self.frameGeometry()
                extra_width = max(0, frame.width() - self.width())
                extra_height = max(0, frame.height() - self.height())
                handle = self.windowHandle()
                if handle is not None:
                    margins = handle.frameMargins()
                    extra_width = max(extra_width, margins.left() + margins.right())
                    extra_height = max(extra_height, margins.top() + margins.bottom())
                self.resize(min(self.width(), max(1, available.width() - extra_width)),
                    min(self.height(), max(1, available.height() - extra_height)))
                frame = self.frameGeometry()
                self.move(max(available.left(), min(self.x(), available.right() - frame.width() + 1)),
                          max(available.top(), min(self.y(), available.bottom() - frame.height() + 1)))
            finally:
                self._clamping = False

        def sync_memory_palette(self):
            # The Workbench stylesheet colors document panes, but has no radio
            # rule. Derive feature-local checks from that existing authority.
            self.provenance.ensurePolished()
            palette = self.provenance.palette()
            foreground = palette.color(QPalette.ColorRole.Text).name()
            background = palette.color(QPalette.ColorRole.Base).name()
            colors = (foreground, background)
            if getattr(self, '_memory_colors', None) == colors:
                return
            self._memory_colors = colors
            self.inventory.setStyleSheet(f'QRadioButton {{ color: {foreground}; }} '
                f'QRadioButton::indicator:unchecked {{ border: 1px solid {foreground}; '
                f'background: {background}; border-radius: 6px; width: 12px; height: 12px; }}')
            self.review_checks.setStyleSheet(f'QCheckBox {{ color: {foreground}; }} '
                f'QCheckBox::indicator:unchecked {{ border: 1px solid {foreground}; background: {background}; }}')

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            self.sync_memory_palette()
            if not getattr(self, '_screen_bound', False) and self.windowHandle() is not None:
                self.windowHandle().screenChanged.connect(self.clamp_geometry)
                self._screen_bound = True
            self.clamp_geometry()

        def changeEvent(self, event):  # noqa: N802
            super().changeEvent(event)
            if event.type() == QEvent.Type.StyleChange and hasattr(self, 'provenance'):
                self.sync_memory_palette()

        def resizeEvent(self, event):  # noqa: N802
            super().resizeEvent(event)
            if not hasattr(self, 'back'):
                return
            narrow = self.width() < 760
            self.back.setVisible(narrow)
            if not narrow:
                self.inventory.show()
                self.detail_scroll.show()
            elif self.inventory.isVisible():
                self.detail_scroll.hide()
            labels = [self.review_grid.itemAtPosition(0, i) for i in (0, 1)]
            # Move the existing panes; never reconstruct an original document.
            if not hasattr(self, '_pane_labels'):
                self._pane_labels = tuple(item.widget() for item in labels)
                for label in self._pane_labels:
                    label.setWordWrap(True)
            for widget in (*self._pane_labels, self.original, self.statement):
                self.review_grid.removeWidget(widget)
            for index, (label, pane) in enumerate(zip(self._pane_labels, (self.original, self.statement), strict=True)):
                label.setBuddy(pane)
                self.review_grid.addWidget(label, index * 2 if narrow else 0, 0 if narrow else index)
                self.review_grid.addWidget(pane, index * 2 + 1 if narrow else 1, 0 if narrow else index)
            columns = 1 if narrow else 2
            for index, button in enumerate(self.buttons.values()):
                self.memory_actions.removeWidget(button)
                self.memory_actions.addWidget(button, index // columns, index % columns)

        def show_inventory(self):
            self.reject_draft()
            self.inventory.show()
            if self.width() < 760:
                self.detail_scroll.hide()
            self.records.setFocus()

        def show_detail(self):
            self.detail_scroll.show()
            if self.width() < 760:
                self.inventory.hide()
            self.original.setFocus()

        def closeEvent(self, event):  # noqa: N802
            self.reject_draft()
            self._projection_timer.stop()
            if self._projection_job is not None:
                self._projection_job.cancel()
                self._projection_job = None
            super().closeEvent(event)
            self.ui.memory_button.setFocus()

        def reject(self):
            self.reject_draft()
            self._projection_timer.stop()
            if self._projection_job is not None:
                self._projection_job.cancel()
                self._projection_job = None
            super().reject()
            self.ui.memory_button.setFocus()

        def poll_projection(self):
            if self._projection_job is None:
                self._projection_timer.stop()
                return
            result = self._projection_job.poll()
            if result is None:
                return
            self._projection_job = None
            self._projection_timer.stop()
            ok, value = result
            state, view = self.ui._memory_owner.snapshot()
            bound_prepared = None if self._projection_prepared_ref is None else self._projection_prepared_ref()
            same_prepared = (self.ui.prepared is None if self._projection_prepared_ref is None
                else bound_prepared is not None and bound_prepared is self.ui.prepared)
            if ok and same_prepared and self._projection_identity == (state.owner_epoch, state.revision, view.revision,
                    self.ui._memory_required, self.ui._memory_excluded, self.ui._memory_optional):
                self.inventory.set_rows(value.items)
                self._projection_view = value if self.ui.prepared is not None else None

        def run(self, operation):
            if operation.__name__ in {"withdraw", "edit_head", "restore", "delete_record"} and self.selected_id() is None:
                self.info.setText("Select a memory record first. No record was changed.")
                return
            try:
                operation()
            except (ValueError, TypeError) as exc:
                code = str(exc) if isinstance(exc, memory.MemoryError) else "invalid_memory_review_input"
                reason = {"memory_omissions_json_array_required": "Omissions must be a JSON array of strings. Your draft is preserved.",
                    "memory_draft_required": "Select an exact original span and capture a proposal first.",
                    "memory_displayed_original_mismatch": "The displayed original changed. Select the original again and review a new proposal."}.get(
                        code, "Select an exact original span or review the current revision.")
                self.info.setText("No record was published. " + reason + " Technical details are in Review / Audit.")
                self.ui.add_card("Memory review stopped", (("Diagnostic", code),))

        def snapshot(self):
            self.ui.sync_memory_origins()
            return self.ui._memory_owner.snapshot()

        def selected_id(self):
            item = self.records.currentItem()
            return None if item is None else item.data(Qt.ItemDataRole.UserRole)

        def refresh(self):
            session, view = self.snapshot()
            request = memory.MemoryRequest(session, view, self.ui._memory_required,
                self.ui._memory_excluded, self.ui._memory_optional)
            from ..services.llm_assist_service import effective_context_view
            prepared = self.ui.prepared
            identity = (session.owner_epoch, session.revision, view.revision, self.ui._memory_required,
                self.ui._memory_excluded, self.ui._memory_optional)
            reusable = (prepared is not None and self._projection_prepared_ref is not None
                and self._projection_prepared_ref() is prepared
                and getattr(self, '_projection_identity', None) == identity and self._projection_view is not None)
            projection = self._projection_view if reusable else self.ui._context_view or effective_context_view(request)
            if self.inventory.rows != projection.items:
                self.inventory.set_rows(projection.items)
            if self._projection_job is not None:
                self._projection_job.cancel()
                self._projection_job = None
            if reusable:
                self._projection_timer.stop()
            else:
                self._projection_identity = identity
                self._projection_view = None
                self._projection_prepared_ref = None if prepared is None else weakref_ref(prepared)
                self._projection_job = LlmExecutionWorker(lambda token: effective_context_view(request, prepared, assess=True))
                self._projection_job.start()
                self._projection_timer.start()
            # A visibility/mode refresh must never rebind a live review draft.
            # Its captured CAS/origin identity remains authoritative, including
            # when stale; publication must reject rather than silently rebase it.
            if self.draft is not None:
                return
            chosen, page = self.origins.currentData(), self.page_start.value()
            original_identity = (session.owner_epoch, view.revision)
            if getattr(self, '_origin_inventory_identity', None) != original_identity:
                self.origins.blockSignals(True)
                self.origins.clear()
                for ordinal, turn in enumerate(view.conversation.turns):
                    label = turn.text[:65].replace("\r", "␍").replace("\n", " ")
                    self.origins.addItem(f"{ordinal + 1}: {turn.role} · {turn.status} · {label}", ("turn", ordinal))
                for source in view.sources:
                    self.origins.addItem(f"Selected source · {Path(source.selected_path).name}", ("source", source.handle))
                found = next((i for i in range(self.origins.count()) if self.origins.itemData(i) == chosen), -1)
                if found >= 0:
                    self.origins.setCurrentIndex(found)
                self.origins.blockSignals(False)
                self._origin_inventory_identity = original_identity
            else:
                found = self.origins.currentIndex()
            if self.selected_id() is not None:
                revision = None if getattr(self, '_inspection_was_head', True) else self._inspected_revision
                self.inspect_record(revision=revision)
            else:
                self.load_origin()
                if found >= 0:
                    self.page_start.setValue(page)

        def load_origin(self, *_):
            if self.draft is not None:
                self.reject_draft()
            _, view = self.snapshot()
            chosen = self.origins.currentData()
            self.origin_text = ""
            if chosen:
                self.origin_text = (view.conversation.turns[chosen[1]].text if chosen[0] == "turn" else
                    next(s.text for s in view.sources if s.handle == chosen[1]))
            self.page_start.blockSignals(True)
            self.page_start.setRange(0, max(0, len(self.origin_text) - 1))
            self.page_start.setValue(0)
            self.page_start.blockSignals(False)
            self.load_page()

        def load_page(self, *_):
            if self.draft is not None:
                self.reject_draft()
            self.original.set_original(self.origin_text, self.page_start.value())

        def selection_changed(self):
            try:
                start, end, _ = self.original.original_range()
            except memory.MemoryError:
                if self.draft is not None:
                    self.reject_draft()
                return
            self.range_start.setText(str(start))
            self.range_end.setText(str(end))
            if self.draft is not None:
                ref = self.draft.content.origins[0]
                offset = ref.start if type(ref) is memory.TurnSpanRef else ref.start - self._draft_source_start
                if (start, end) != (offset, offset + ref.end - ref.start):
                    self.reject_draft()

        def capture(self):
            session, view = self.snapshot()
            start, end = int(self.range_start.text()), int(self.range_end.text())
            chosen = self.origins.currentData()
            if chosen is None:
                raise memory.MemoryError("memory_origin_missing")
            ref = (memory.turn_span(view, chosen[1], start, end) if chosen[0] == "turn" else
                memory.source_span(next(s for s in view.sources if s.handle == chosen[1]), start, end))
            self.draft = memory.propose_capture(session, view, ref, record_id=uuid4().hex, kind=self.kind.currentText())
            self.load_content(self.draft.content)
            self.begin_review()
            self.info.setText("Local proposal · unreviewed · unverified. Inspect original, edit, then approve individually.")

        def load_content(self, content, *, revision=None):
            self._draft_display_identity = (self.origins.currentData(), self.original.raw, self.original.page_start)
            _, view = self.snapshot()
            ref = content.origins[0]
            self._draft_source_start = (0 if type(ref) is memory.TurnSpanRef else
                next((s.start for s in view.sources if s.handle == ref.handle), 0))
            start = ref.start - self._draft_source_start
            self.range_start.setText(str(start))
            self.range_end.setText(str(start + ref.end - ref.start))
            self.provenance.setPlainText(json.dumps(dict(content_hash=content.content_hash,
                origins=memory._plain(content.origins), qualifiers=memory._plain(content.qualifiers),
                relations=memory._plain(content.relations), evidence=content.evidence,
                omissions=content.declared_omissions, scientific_validation=content.validation_status,
                parent_revision=content.parent_revision, derivation=content.derivation,
                statement_form=content.statement_form, fidelity_attested=content.fidelity_attested,
                supported_by_origin=content.supported_by_origin,
                revision=None if revision is None else revision.revision_hash,
                review_receipt=None if revision is None else memory._plain(revision.receipt)),
                ensure_ascii=True, indent=2))
            self.statement.setPlainText(content.statement)
            self._loaded_statement_display = self.statement.toPlainText()
            self.kind.setCurrentText(content.kind.value)
            self.disposition.setCurrentText(content.disposition)
            self.units.setText(next((q.value for q in content.qualifiers if q.name == "unit_text"), ""))
            self.scientific_scope.setText(next((q.value for q in content.qualifiers if q.name == "scope_text"), ""))
            self._loaded_qualifier_text = dict(unit_text=self.units.text(), scope_text=self.scientific_scope.text())
            self.omissions.setText("; ".join(content.declared_omissions))
            self._omissions_editing = False
            self.omissions.show()
            self.omissions_json.clear()
            self.omissions_json.hide()
            self.relations.setText("; ".join(f"{r.kind}|{r.record_id}|{r.revision}" for r in content.relations))
            self._loaded_relations_display = self.relations.text()
            self.fidelity.setChecked(False)
            self.supported.setChecked(content.supported_by_origin)
            self.adopted.setChecked(False)

        def begin_omissions_edit(self):
            if self.draft is None:
                raise memory.MemoryError("memory_draft_required")
            if not self._omissions_editing:
                # JSON escaping keeps embedded CR/LF, Unicode and delimiters exact
                # across Qt's displayed-text normalization. Never parse the preview.
                self.omissions_json.setPlainText(json.dumps(self.draft.content.declared_omissions,
                    ensure_ascii=True, indent=2))
                self._omissions_editing = True
                self.omissions.hide()
                self.omissions_json.show()
            self.omissions_json.setFocus()
            self.info.setText("Edit a JSON array of strings. Spaces inside strings and order are preserved; "
                "[] explicitly removes all omissions. Approval reviews this exact list.")

        def inspect_record(self, *_, revision=None):
            session, view = self.snapshot()
            row = session.head(self.selected_id())
            if row is None:
                return
            self._inspection_was_head = revision is None or revision == row.revision_hash
            if revision is not None:
                row = next((r for r in session.revisions if r.revision_hash == revision
                    and r.content.record_id == row.content.record_id), row)
            self.reject_draft()
            ref = row.content.origins[0]
            choice = (("turn", ref.ordinal) if type(ref) is memory.TurnSpanRef else ("source", ref.handle))
            found = next((i for i in range(self.origins.count()) if self.origins.itemData(i) == choice), -1)
            if found >= 0:
                self.origins.setCurrentIndex(found)
                self.load_origin()
                start = ref.start if type(ref) is memory.TurnSpanRef else ref.start - next(
                    s.start for s in view.sources if s.handle == ref.handle)
                self.page_start.setValue(start)
            else:
                self.origin_text = ""
                self.original.set_original("")
            self.load_content(row.content, revision=row)
            self._inspected_revision = row.revision_hash
            self.statement.setReadOnly(True)
            self.versions.clear()
            for old in session.revisions:
                if old.content.record_id == row.content.record_id:
                    self.versions.addItem(f"Revision {self.versions.count() + 1} · {old.state}", old.revision_hash)
            self.versions.setCurrentIndex(self.versions.findData(row.revision_hash))
            mode = ('Required' if row.content.record_id in self.ui._memory_required else 'Excluded'
                if row.content.record_id in self.ui._memory_excluded or not self.ui._memory_optional else 'Optional')
            self.inventory.show_mode(mode)
            reasons = memory.reasons(session, row, view)
            from .assistant_context import memory_reason_text
            self.info.setText(f"{row.state.replace('_', ' ').title()} · {row.content.statement_form.replace('_', ' ')} · "
                f"paraphrase fidelity: {'reviewed' if row.content.fidelity_attested else 'not attested'}; "
                f"original support: {'confirmed' if row.content.supported_by_origin else 'unconfirmed'}; "
                f"Evidence: {', '.join(row.content.evidence)}; scientific validation: unverified; "
                f"coverage: selected span only. {memory_reason_text(reasons) or 'Current origins.'}")
            self.original.setToolTip("Exact original span. Scientific details contains the full origin reference and review identity.")
            if self.width() >= 760:
                self.detail_scroll.show()

        def begin_review(self):
            self.statement.setReadOnly(False)
            for control in (self.units, self.scientific_scope, self.relations):
                control.setReadOnly(False)
            self.kind.setEnabled(True)
            self.disposition.setEnabled(True)
            self.review_form.show()
            self.review_checks.show()
            self.show_detail()

        def approve(self):
            session, view = self.snapshot()
            if self.draft is None:
                raise memory.MemoryError("memory_draft_required")
            old = self.draft.content
            ref = old.origins[0]
            choice = (("turn", ref.ordinal) if type(ref) is memory.TurnSpanRef else ("source", ref.handle))
            start = ref.start - self._draft_source_start
            if (choice != self.origins.currentData()
                    or self._draft_display_identity != (self.origins.currentData(), self.original.raw, self.original.page_start)
                    or self.original.toPlainText() != self.original.display
                    or (int(self.range_start.text()), int(self.range_end.text())) != (start, start + ref.end - ref.start)
                    or self.original.raw[start:start + ref.end - ref.start] != memory.resolve(ref, view)):
                raise memory.MemoryError("memory_displayed_original_mismatch")
            displayed = self.statement.toPlainText()
            statement = old.statement if displayed == self._loaded_statement_display else displayed
            form = old.statement_form if statement == old.statement else "user_paraphrase"
            qualifiers = list(old.qualifiers)
            for name, control in (("unit_text", self.units), ("scope_text", self.scientific_scope)):
                if control.text() != self._loaded_qualifier_text[name]:
                    index = next((i for i, q in enumerate(qualifiers) if q.name == name), len(qualifiers))
                    if index < len(qualifiers):
                        qualifiers.pop(index)
                    if control.text():
                        qualifiers.insert(index, memory.Qualifier(name, control.text(), user_assertion=True))
            relations = (old.relations if self.relations.text() == self._loaded_relations_display else
                tuple(memory.Relation(*part.strip().split("|")) for part in self.relations.text().split(";") if part.strip()))
            omissions = old.declared_omissions
            if self._omissions_editing:
                try:
                    edited = json.loads(self.omissions_json.toPlainText())
                except ValueError as exc:
                    raise memory.MemoryError("memory_omissions_json_array_required") from exc
                if type(edited) is not list or any(type(item) is not str for item in edited):
                    raise memory.MemoryError("memory_omissions_json_array_required")
                omissions = tuple(edited)
            content = replace(old, statement=statement, statement_form=form,
                kind=memory.MemoryKind(self.kind.currentText()), disposition=self.disposition.currentText(),
                qualifiers=tuple(qualifiers), relations=relations, fidelity_attested=self.fidelity.isChecked(),
                supported_by_origin=self.supported.isChecked(),
                declared_omissions=omissions)
            draft = replace(self.draft, content=content)
            updated = memory.publish_review(session, view, draft, action_id=uuid4().hex, explicit_action=True,
                decision_adopted=self.adopted.isChecked())
            self.ui.publish_memory(updated, session, view)
            self.reject_draft()
            self.refresh()
            self.info.setText("Revision approved for conversational reuse. Scientific validation remains unverified; SEND consent is separate.")

        def reject_draft(self):
            self.draft = None
            self.statement.clear()
            for control in (self.units, self.scientific_scope, self.omissions, self.relations):
                control.clear()
            self._omissions_editing = False
            self.omissions_json.clear()
            self.omissions_json.hide()
            self.omissions.show()
            self.versions.clear()
            self.original.setToolTip("")
            self.provenance.clear()
            self.statement.setReadOnly(True)
            for control in (self.units, self.scientific_scope, self.relations):
                control.setReadOnly(True)
            self.kind.setEnabled(False)
            self.disposition.setEnabled(False)
            self.review_form.hide()
            self.review_checks.hide()
            self.info.setText("Draft discarded. No new revision published.")

        def edit_head(self):
            self.inspect_record()
            session, view = self.snapshot()
            self.draft = memory.revise_record(session, view, self.selected_id())
            self.begin_review()
            self.info.setText("Edit and approve a new revision to supersede this exact head. Old approval cannot approve changed content.")

        def restore(self):
            selected = self.versions.currentData()
            self.inspect_record(revision=selected)
            session, view = self.snapshot()
            self.draft = memory.revise_record(session, view, self.selected_id(), from_revision=selected)
            self.load_content(self.draft.content)
            self.begin_review()
            self.info.setText("Restoration is a new draft; fresh individual approval required.")

        def withdraw(self):
            session, view = self.snapshot()
            updated = memory.withdraw(session, self.selected_id(), expected_revision=session.revision, action_id=uuid4().hex)
            self.ui.publish_memory(updated, session, view)
            self.reject_draft()
            self.refresh()

        def delete_record(self):
            session, view = self.snapshot()
            key = self.selected_id()
            if key is None:
                return
            updated = memory.delete_payloads(session, (key,))
            self.ui.publish_memory(updated, session, view)
            self.original.set_original("")
            self.reject_draft()
            self.refresh()
            self.info.setText("Affected scientific-memory records and all dependent revisions removed. "
                "Original Conversation and existing request Audit/answer/cache records follow their own retention; New clears the active session.")

        def request_changed(self, mode):
            key = self.selected_id()
            required, excluded = set(self.ui._memory_required), set(self.ui._memory_excluded)
            session, _ = self.snapshot()
            if not self.ui._memory_optional:
                excluded.update(k for k, _ in session.heads if k not in required)
            if key:
                required.discard(key)
                excluded.discard(key)
                if mode == 'Excluded':
                    excluded.add(key)
                elif mode == 'Required':
                    required.add(key)
            self.ui.invalidate()
            self.ui._memory_required = tuple(sorted(required))
            self.ui._memory_excluded = tuple(sorted(excluded))
            self.ui._memory_optional = True
            self.ui.update_memory_presentation()
            self.refresh()
            self.info.setText("Request selection changed; prepare again. Required invalid memory blocks; optional memory uses residual budget.")

        def exclude_optional(self):
            session, _ = self.snapshot()
            self.ui.invalidate()
            self.ui._memory_excluded = tuple(key for key, _ in session.heads if key not in self.ui._memory_required)
            self.ui._memory_optional = True
            self.ui.update_memory_presentation()
            self.refresh()

    from .assistant_continuity import ConversationalContinuity
    from .assistant_generation_consent import RemoteGenerationConsent
    from .assistant_history import ManualHistory
    from .assistant_recovery import AssistedContextRecovery
    from .assistant_sessions import ConversationSessions

    class ExecutionWidget(AssistedContextRecovery, ConversationalContinuity, RemoteGenerationConsent,
                          ManualHistory, ConversationSessions, QWidget):
        def __init__(self):
            super().__init__()
            self.setObjectName("llm_execution")
            self.adapter = None
            self.prepared = self.previous = self.stage_outcome = None
            self._job = None
            self._job_kind = ""
            self._scope = object()
            self._bound_selection = None
            self._session_cards = []
            self._audit_records = []
            self._current_preview_heading = None
            self._lifetime = {"job": None, "research": None}
            self._automatic_send = False
            self._public_generation_send = False
            self._history_saving_at_preview = False
            self._attachments = ()
            self._scientific_results = ()
            self._scientific_attachment_summaries = {}
            self._history_selection = ()
            from ..viewmodels.llm_assist import SessionHistoryOwner
            self._session_history_owner = SessionHistoryOwner()
            self._compactions, self._compaction_selection = (), ()
            self.reset_continuity()
            self._history_original_factory = OriginalSpanEdit
            self.conversation = Conversation.new(project_root)
            self._sessions = {self.conversation.conversation_id: None}
            self.reset_generation_owner()
            self._memory_owner = ScientificMemoryOwner(memory.MemorySession(uuid4().hex,
                self.conversation.conversation_id, self.conversation.project), memory.OriginView(self.conversation))
            self._memory_required, self._memory_excluded, self._memory_optional = (), (), True
            self.memory_dialog = None
            self._context_view = self._last_context_view = None
            self._memory_state = "Not prepared"
            self._memory_diagnostic = ""
            self._history_writes = ConversationWrites()
            self._history_records = ()
            self._history_page = 0
            self._delivery = None
            self._active_inputs = None
            self._conversation_notice = ""
            self._active_user_id = None
            self._consent_prepared = None
            self._recoverable_draft = ""
            self._attachment_rejections = {}
            self._page_focus = None
            self._history_loaded = False
            self._history_policy = None
            self._history_save_permitted = False
            self._saving_summary = "Local history policy not queried."
            self._saving_result = ""
            self._history_error_operation = None
            self._saving_refresh_pending = True
            self._local_history_operation = False
            self._local_buttons = []
            # The destruction callback captures no widget, including when the parent dies.
            lifetime = self._lifetime
            def dispose(*_):
                if lifetime["job"] is not None:
                    lifetime["job"].cancel()
                if lifetime["research"] is not None:
                    lifetime["research"].close()
            self.destroyed.connect(dispose)
            layout = QVBoxLayout(self)
            layout.setSpacing(1)
            layout.setContentsMargins(2, 0, 2, 0)
            self.session_selector = QComboBox()
            self.session_selector.setObjectName("llm_active_conversation")
            self.session_selector.setProperty("elideCurrentText", True)
            self.session_selector.setAccessibleName("Active conversation in memory")
            self.session_selector.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.session_selector.setMinimumWidth(80)
            self.session_selector.setMaxVisibleItems(8)
            self.session_selector.setMinimumContentsLength(12)
            self.session_selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            self.session_selector.activated.connect(self.switch_session)
            self.close_session_button = QPushButton("Close conversation…")
            self.close_session_button.clicked.connect(self.close_session)
            self.tabs = QTabWidget()
            # Hidden secondary pages must not force the Conversation/dock minimum height.
            self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
            self.tabs.setMinimumHeight(184)  # Preserve a 180-logical-pixel transcript viewport.
            self.tabs.tabBar().hide()
            layout.addWidget(self.tabs, 1)
            self.session = create_transcript(self)
            self.session.setObjectName("llm_session")
            self.tabs.addTab(self.session, "Chat")
            self.audit_session = QScrollArea()
            self.audit_session.setWidgetResizable(True)
            self.session_body = QWidget()
            self.session_layout = QVBoxLayout(self.session_body)
            self.session_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            self.session_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            self.audit_empty = QLabel("No execution records in this conversation yet.")
            self.audit_empty.setWordWrap(True)
            self.session_layout.addWidget(self.audit_empty)
            self.audit_session.setWidget(self.session_body)
            self.scroll_timer = QTimer(self)
            self.scroll_timer.setSingleShot(True)
            self.scroll_timer.timeout.connect(self.scroll_to_latest)
            from .assistant_settings import settings_page, settings_section

            form_widget = QWidget()
            form = QFormLayout(form_widget)
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)

            sections = []

            def section(title, summary):
                sections.append(settings_section(form, title, summary))

            def settings_action(label, action, tip):
                button = QPushButton(label)
                button.setAutoDefault(False)
                button.setToolTip(tip)
                button.clicked.connect(action)
                form.addRow(button)
                return button

            def line(name, value=""):
                control = QLineEdit(value)
                control.setObjectName("llm_" + name)
                control.textChanged.connect(self.invalidate)
                return control

            def combo(name, values):
                control = QComboBox()
                control.setObjectName("llm_" + name)
                control.addItems(values)
                control.currentTextChanged.connect(self.invalidate)
                return control

            def editor(name):
                control = QPlainTextEdit()
                control.setObjectName("llm_" + name)
                control.setMaximumHeight(95)
                control.textChanged.connect(self.invalidate)
                return control

            self.question = editor("question")
            self.question.textChanged.disconnect(self.invalidate)
            self.question.textChanged.connect(self.draft_changed)
            self.question.setPlaceholderText("Ask a question…")
            self.question.setAccessibleName("Question or next conversation draft")
            self.question.setMinimumHeight(95)
            self.project = line("project", "" if project_root is None else str(project_root))
            self.project.setParent(self)
            self.project.hide()  # Committed scope; the visible field is an unapplied draft.
            self.project_edit = QLineEdit(self.project.text())
            self.project_edit.setAccessibleName("Project association draft")
            project_box = QWidget()
            project_layout = QVBoxLayout(project_box)
            project_layout.setContentsMargins(0, 0, 0, 0)
            project_layout.addWidget(self.project_edit)
            self.project_apply = QPushButton("Use this project association")
            self.project_apply.clicked.connect(self.apply_project)
            project_layout.addWidget(self.project_apply)
            self.mode = combo("mode", ["standard", "advanced"])
            self.mode.setCurrentText(mode)
            self.profile = combo("profile", ["(effective default)"])
            self.profile.setAccessibleName("Provider profile for the next request")
            self.persona = combo("persona", ["(effective default)"])
            self.custom = editor("custom_system")
            self.target = line("target")
            self.target.textEdited.connect(lambda *_: setattr(self, "_bound_selection", None))
            self.target.setPlaceholderText("Explicit source or new destination (absolute path)")
            self.intent = combo("intent", [intent.value.replace("_", " ").title() for intent in c.Intent])
            for index, intent in enumerate(c.Intent):
                self.intent.setItemData(index, intent.value)
            self.intent.setToolTip("Question discusses selected text. Explain and reviews are read-only; Create/Refine produce proposals for human review.")
            self.user_owned = QCheckBox("I confirm this Python/notebook is user-owned")
            self.user_owned.toggled.connect(self.invalidate)
            self.family = combo("family", ["(automatic)"])
            self.context = editor("context")
            self._output_override = False
            self.output = QSpinBox()
            self.output.setObjectName("llm_output_budget")
            from core.llm.context import PRODUCT_OUTPUT_LIMIT
            self.output.setRange(1, PRODUCT_OUTPUT_LIMIT)
            self.output.setValue(800)
            self.output.valueChanged.connect(self.invalidate)
            self.effort = combo("reasoning_effort", ["Default"])
            self.effort_reason = QLabel("Capability evidence unavailable")
            self.effort_reason.setWordWrap(True)
            self.effort_reason.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.effort_reason.setTextFormat(Qt.TextFormat.PlainText)
            self.output_preset = combo("output_preset", ["Brief · 800", "Balanced · 2,048", "Detailed · 4,096", "Extended · 8,192", "Custom maximum…"])
            self.output_preset.addItem("Profile default · 800")
            self.output_preset.setCurrentIndex(5)
            self.output_preset.currentIndexChanged.connect(self.select_output_preset)
            self.output.valueChanged.connect(self.output_ceiling_changed)
            self.output_mode = combo("output_mode", ["Fixed max", "Automatic"])
            self.selection_envelope = combo("selection_envelope", ["Compact · 12k/file", "Full files · 96k/file", "Documents · up to 512k selected chars"])
            self.selection_envelope.setAccessibleName("File selection scope and size limit")
            self.selection_envelope.setCurrentIndex(1)
            self._capacity_declarations = ()
            self.capacity_button = QPushButton("Declare session capacity…")
            self.capacity_button.clicked.connect(self.declare_capacity)
            self.capacity_status = QLabel("Model window unverified; fit is not established.")
            self.capacity_status.setWordWrap(True)
            self.capacity_status.setTextFormat(Qt.TextFormat.PlainText)
            section("Models and providers",
                "Choose the profile, model and reasoning for your next request in the controls above.")
            form.addRow("Persona", self.persona)
            form.addRow("Reasoning capability", self.effort_reason)
            self.manage_profiles_button = settings_action("Manage LLM profiles…", self.manage_profiles,
                "Manage provider routes, profile defaults and model preferences.")
            self.profile_summary = QLabel()
            self.profile_summary.setWordWrap(True)
            self.profile_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.profile_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.profile_summary.setAccessibleName("Active profile, generation and embedding status")
            form.addRow(self.profile_summary)
            self._local_buttons.append(self.manage_profiles_button)

            section("Privacy and permissions",
                "Choose how to confirm remote model requests. Changing this preference grants no permission.")
            self.create_generation_preference(form)
            section("Research and documents",
                "Choose public research providers or review how the Assistant handles PDF documents.")
            self.research_settings_button = settings_action("Research settings…",
                lambda: self.research_page.open_settings(),
                "Choose literature and Web providers and review research permission.")
            self.pdf_settings_button = settings_action("PDF processing limits…",
                lambda: self.research_page.open_pdf_settings(),
                "Set local PDF processing and evidence limits. Opening settings does not download a document.")

            section("Workflows and sources",
                "Select the source or destination and response format for this request.")
            form.addRow("Project association (absolute path; blank = no project)", project_box)
            form.addRow("Scientific source mode", self.mode)
            form.addRow("Advanced source ownership", self.user_owned)
            self.settings_workflow_picker = QPushButton()
            self.persona.setToolTip("Choose the assistance persona for the next request. Its instructions affect the prepared prompt; changing it invalidates the previous Preview and grants no permissions.")
            self.effort_reason.setToolTip("Inspect capability evidence and restrictions for the current model, adapter and routes. Unknown support is not verified support; inspection sends nothing.")
            self.settings_workflow_picker.clicked.connect(self.choose_artifact)
            form.addRow(self.settings_workflow_picker)
            self.current_button = QPushButton("Select open artifact as source")
            self.current_button.clicked.connect(self.use_current_artifact)
            form.addRow(self.current_button)
            self.settings_workflow_target = QLabel()
            self.settings_workflow_target.setTextFormat(Qt.TextFormat.PlainText)
            self.settings_workflow_target.setWordWrap(True)
            self.settings_workflow_target.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            form.addRow(self.settings_workflow_target)
            formats = (c.OutputMode.JSON_SCHEMA, c.OutputMode.JSON_OBJECT, c.OutputMode.PROMPT_ONLY_JSON)
            self.workflow_format = combo("workflow_format", [response_formats[mode][0] for mode in formats])
            self.workflow_format.setAccessibleName("Workflow response format")
            for index, output_mode in enumerate(formats):
                self.workflow_format.setItemData(index, output_mode.value)
            self.workflow_format.setToolTip("Native formats require a qualified provider, model and endpoint. "
                "Prompt-only JSON requests a report without provider enforcement and has lower assurance. "
                "Every response still undergoes workflow validation.")
            form.addRow("Response format", self.workflow_format)
            self.workflow_format_details = QLabel()
            self.workflow_format_details.setTextFormat(Qt.TextFormat.PlainText)
            self.workflow_format_details.setWordWrap(True)
            self.workflow_format_details.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            form.addRow(self.workflow_format_details)
            self.workflow_format.currentIndexChanged.connect(self.refresh_workflow_format)
            self.ownership_requirement = QLabel("Advanced Create/Refine needs a concrete Python/notebook target before ownership can be confirmed.")
            self.ownership_requirement.setWordWrap(True)
            self.ownership_requirement.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            form.addRow(self.ownership_requirement)

            section("Context and memory", "Choose additional context and how older messages are summarized.")
            form.addRow("Additional request text", self.context)
            settings_action("Scientific working memory…", self.show_memory,
                "Inspect and select reviewed scientific memory for this conversation.")
            settings_action("Budget and model details…", self.show_request_details,
                "Inspect context usage, model capacity and the response ceiling for this request.")
            self.rag = QCheckBox("Use only the explicitly selected evidence below")
            self.rag.setObjectName("llm_rag")
            self.rag.toggled.connect(self.invalidate)
            self.sources = editor("evidence_paths")
            self.sources.setPlaceholderText("Absolute file paths, one per line; no directories or discovery")
            self.dimension = QSpinBox()
            self.dimension.setRange(0, 100000)
            self.dimension.setSpecialValueText("Select embedding dimension")
            self.dimension.valueChanged.connect(self.invalidate)
            self.document_prefix = line("document_prefix")
            self.query_prefix = line("query_prefix")
            self.document_task = line("document_task")
            self.query_task = line("query_task")
            self.windows = line("model_windows")
            self.windows.setPlaceholderText('Explicit model windows as JSON: {"model-id": 32768}')
            advanced = QCheckBox("Show advanced context / RAG settings")
            from .assistant_guidance import follow_text_palette
            follow_text_palette(advanced, self.question)
            form.addRow(advanced)
            advanced_box = QWidget()
            advanced_form = QFormLayout(advanced_box)
            advanced_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
            for label, control in (("Custom system instructions", self.custom),
                ("Session declaration (unverified)", self.capacity_button),
                ("Optional RAG", self.rag), ("Evidence files", self.sources),
                ("Embedding dimension", self.dimension), ("Document prefix", self.document_prefix),
                ("Query prefix", self.query_prefix), ("Document task (optional)", self.document_task),
                ("Query task (optional)", self.query_task), ("Generation model windows", self.windows)):
                advanced_form.addRow(label, control)
            choose_evidence = QPushButton("Select evidence files…")
            choose_evidence.clicked.connect(self.choose_evidence)
            advanced_form.addRow(choose_evidence)
            excerpt = QPushButton("Attach explicit character range…")
            excerpt.clicked.connect(lambda: self.choose_attachment(advanced=True))
            advanced_form.addRow(excerpt)
            form.addRow(advanced_box)
            advanced_box.hide()
            advanced.toggled.connect(advanced_box.setVisible)
            self.settings_form = form
            self.context.setToolTip("Additional text incorporated into this request. Inspect it in Exact Preview; "
                "sending requires the corresponding authorization. Pasting text grants no consent.")
            self.context.setAccessibleName("Additional request text")
            self._ownership_target = None
            for signal in (self.target.textChanged, self.mode.currentTextChanged, self.intent.currentTextChanged):
                signal.connect(self.refresh_ownership_control)
            self.refresh_ownership_control()
            from .assistant_guidance import install_assistant_tooltips
            install_assistant_tooltips(self)
            self.settings_scroll = QScrollArea()
            self.settings_scroll.setWidgetResizable(True)
            self.settings_scroll.setWidget(form_widget)
            self.settings_page, add_section = settings_page(self.settings_scroll)
            self.tabs.addTab(self.settings_page, "Settings")
            self.preview = ExactPreview()
            self.preview.setObjectName("llm_execution_preview")
            self.preview.setReadOnly(True)
            self.preview.setPlaceholderText("No current exact preview. Prepare a request to inspect its payload.")
            details = QTabWidget()
            details.addTab(self.preview, "Exact preview")
            self.result = QPlainTextEdit()
            self.result.setObjectName("llm_execution_result")
            self.result.setReadOnly(True)
            self.result.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            self.result.setPlaceholderText("No previous result in this conversation.")
            details.addTab(self.result, "Last result details")
            details.addTab(self.audit_session, "Execution records")
            self.audit_details = details
            audit = QWidget()
            audit_layout = QVBoxLayout(audit)
            self.audit_state = QLabel("No current prepared request.")
            self.audit_state.setWordWrap(True)
            audit_layout.addWidget(self.audit_state)
            self.audit_sources = QLabel()
            self.audit_sources.setWordWrap(True)
            self.audit_sources.setTextFormat(Qt.TextFormat.PlainText)
            audit_layout.addWidget(self.audit_sources)
            self.audit_wrap = QCheckBox("Wrap technical text (large payloads may resize more slowly)")
            self.audit_wrap.setToolTip("Local display only. Off uses horizontal scrolling and preserves exact copy/search; no content is changed or sent.")
            def wrap_audit(checked):
                mode = QPlainTextEdit.LineWrapMode.WidgetWidth if checked else QPlainTextEdit.LineWrapMode.NoWrap
                for editor in (*self.findChildren(ExactPreview), self.result):
                    if isinstance(editor, ExactPreview):
                        editor.finish_resize_layout()
                    editor.setLineWrapMode(mode)
            self.audit_wrap.toggled.connect(wrap_audit)
            audit_layout.addWidget(self.audit_wrap)
            self.review_summary = QLabel("Prepare a request to review its sources, destinations and response allowance.")
            self.review_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.review_summary.setWordWrap(True)
            self.review_summary.setMinimumWidth(0)
            self.review_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            audit_layout.addWidget(self.review_summary)
            conversation_review = QPushButton("Review in Conversation")
            conversation_review.setToolTip("Use the same prepared request and consent controls beside the conversation. Exact Preview remains accessible.")
            conversation_review.clicked.connect(lambda: self.navigate(0))
            audit_layout.addWidget(conversation_review)
            audit_layout.addWidget(details)
            details.setTabToolTip(0, "Exact immutable payload and identities for the current prepared stage. Inspection grants no authorization.")
            details.setTabToolTip(1, "The last completed, failed or incomplete operation, with its own provenance and diagnostics.")
            details.setTabToolTip(2, "Retained preparation, consent and execution evidence. Earlier records do not authorize a new draft.")
            self.tabs.addTab(audit, "Review / Audit")
            self._state_tab()
            self._history_tab()
            self.context_page = QWidget()
            context_layout = QVBoxLayout(self.context_page)
            self.context_summary = QLabel()
            self.context_summary.setWordWrap(True)
            self.context_summary.setTextFormat(Qt.TextFormat.PlainText)
            context_layout.addWidget(self.context_summary)
            self.context_preview = QPlainTextEdit()
            self.context_preview.setReadOnly(True)
            self.context_preview.setPlaceholderText("No inspected text. Refresh when the request is inactive.")
            self.context_preview.setAccessibleName("Locally selected context text")
            context_layout.addWidget(self.context_preview, 1)
            for text, action in (("Refresh selected text", self.inspect_context),
                    ("Choose message from current conversation…", self.select_history),
                    ("Clear selected history context", self.clear_history_context)):
                button = QPushButton(text)
                button.clicked.connect(action)
                context_layout.addWidget(button)
                self._local_buttons.append(button)
            self.tabs.addTab(self.context_page, "Context")
            header = QHBoxLayout()
            self.chat_button = QPushButton("Conversation")
            self.chat_button.setAutoDefault(False)
            self.chat_button.clicked.connect(lambda: self.navigate(0))
            self.back_shortcut = QShortcut("Alt+Left", self)
            self.back_shortcut.activated.connect(lambda: self.navigate(0))
            header.addWidget(self.chat_button)
            self.agent_mode_button = QPushButton("Codex Agent")
            self.agent_mode_button.setObjectName("llm_agent_mode")
            self.agent_mode_button.setAutoDefault(False)
            self.agent_mode_button.setCheckable(True)
            self.agent_mode_button.setToolTip("Switch to Codex Workspace Agent")
            self.agent_mode_button.clicked.connect(
                lambda: self.navigate(self.tabs.indexOf(self.workspace_agent_page)))
            header.addWidget(self.agent_mode_button)
            self.agent_mode_button.hide()
            self.prepared_context_button = QPushButton("Context Preview")
            self.prepared_context_button.setObjectName("llm_open_context_preview")
            self.prepared_context_button.setAutoDefault(False)
            self.prepared_context_button.setToolTip("Inspect the text included in the next prepared request.")
            self.prepared_context_button.clicked.connect(
                lambda: self.navigate(self.tabs.indexOf(self.prepared_context_page)))
            header.addWidget(self.prepared_context_button)
            self.prepared_context_page = QWidget()
            prepared_layout = QVBoxLayout(self.prepared_context_page)
            prepared_layout.setContentsMargins(2, 2, 2, 2)
            self.prepared_context_status = QLabel()
            self.prepared_context_status.setWordWrap(True)
            prepared_layout.addWidget(self.prepared_context_status)
            self.prepared_context_text = QPlainTextEdit()
            self.prepared_context_text.setObjectName("llm_prepared_context_text")
            self.prepared_context_text.setAccessibleName("Text included in the prepared request")
            self.prepared_context_text.setReadOnly(True)
            self.prepared_context_text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
            prepared_layout.addWidget(self.prepared_context_text, 1)
            prepared_actions = QHBoxLayout()
            self.prepared_context_prepare = QPushButton("Prepare / Review")
            self.prepared_context_prepare.setAutoDefault(False)
            self.prepared_context_prepare.clicked.connect(self.prepare_request)
            self.prepared_context_exact = QPushButton("Exact Preview")
            self.prepared_context_exact.setAutoDefault(False)
            self.prepared_context_exact.clicked.connect(self.show_exact_preview)
            prepared_actions.addWidget(self.prepared_context_prepare)
            prepared_actions.addWidget(self.prepared_context_exact)
            prepared_actions.addStretch()
            prepared_layout.addLayout(prepared_actions)
            self._shown_context_preparation = None
            self._prepared_context_body = ""
            self._prepared_context_dispatched = False
            self.project_label = QLabel("No project" if project_root is None else Path(project_root).name)
            self.project_label.setTextFormat(Qt.TextFormat.PlainText)
            header.addWidget(self.project_label, 1)
            self.more_button = QToolButton()
            self.more_button.setText("Details / settings")
            self.more_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            self.more_menu = QMenu(self.more_button)
            for index, title in ((4, "History"), (1, "Assistant settings"), (5, "Context"), (2, "Review / Audit")):
                self.more_menu.addAction(title, lambda checked=False, index=index: self.navigate(index))
            self.diagnostics_menu = self.more_menu.addMenu("Diagnostic tools")
            self.diagnostics_menu.addAction("State management", lambda: self.navigate(3))
            self.more_button.setMenu(self.more_menu)
            self.more_button.setToolTip("Open Sources, History, Settings, Context and Review / Audit. Navigation sends nothing; Alt+Left returns to Conversation.")
            header.addWidget(self.more_button)
            layout.insertLayout(0, header)
            self.page_title = QLabel()
            self.page_title.setWordWrap(True)
            self.page_title.setStyleSheet("font-weight: bold; font-size: 16px;")
            self.page_description = QLabel()
            self.page_description.setWordWrap(True)
            layout.insertWidget(1, self.page_title)
            layout.insertWidget(2, self.page_description)
            compact = QHBoxLayout()
            compact.setContentsMargins(0, 0, 0, 0)
            compact.addWidget(self.profile, 1)
            self.model = QComboBox()
            self.model.setObjectName("llm_model")
            self.model.setEditable(True)
            self.model.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
            self.model.setMinimumContentsLength(10)
            self.model.setMinimumWidth(80)
            self.model.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            self.model.setAccessibleName("Model for the next request")
            self.model.currentIndexChanged.connect(self.select_model)
            self.model.currentTextChanged.connect(self.model_text_changed)
            compact.addWidget(self.model, 1)
            self.quick_profiles = QPushButton("Profiles…")
            self.quick_profiles.clicked.connect(self.manage_profiles)
            compact.addWidget(self.quick_profiles)
            self._local_buttons.append(self.quick_profiles)
            self._listed_models = ()
            self._listing_result = None
            self._listing_prepared = None
            self.profile_controls = QWidget()
            self.profile_controls.setLayout(compact)
            layout.insertWidget(3, self.profile_controls)
            self.route_status = QLabel("Provider/model unavailable · effort unavailable (UNKNOWN)")
            self.route_status.setTextFormat(Qt.TextFormat.PlainText)
            self.route_status.setWordWrap(True)
            layout.insertWidget(4, self.route_status)
            self.profile.currentTextChanged.connect(self.refresh_models)
            self.project.textChanged.connect(self.scope_changed)
            self.chat_controls = QWidget()
            chat_layout = QVBoxLayout(self.chat_controls)
            chat_layout.setContentsMargins(0, 0, 0, 0)
            chat_layout.setSpacing(0)
            layout.addWidget(self.chat_controls)
            self.request_details_dialog = None
            self.request_details_body = QWidget(self)
            self.request_details_body.hide()
            details = QVBoxLayout(self.request_details_body)
            details.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            self.request_context_quick_summary = QLabel()
            self.request_context_quick_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.request_context_quick_summary.setWordWrap(True)
            details.addWidget(self.request_context_quick_summary)
            self.request_advanced_toggle = QPushButton("Advanced context and budget")
            self.request_advanced_toggle.setCheckable(True)
            self.request_advanced_toggle.setAutoDefault(False)
            details.addWidget(self.request_advanced_toggle)
            self.request_advanced = QWidget()
            advanced_details = QVBoxLayout(self.request_advanced)
            advanced_details.setContentsMargins(0, 0, 0, 0)
            class ContextSummaryLabel(QLabel):
                def resizeEvent(self, event):  # noqa: N802
                    super().resizeEvent(event)
                    if event.size().width() != event.oldSize().width():
                        self.fit_text()

                def setText(self, text):  # noqa: N802
                    super().setText(text)
                    if self.isVisible():
                        self.fit_text()

                def fit_text(self):
                    self.setMinimumHeight(self.heightForWidth(self.width()))

            self.request_context_summary = ContextSummaryLabel()
            self.request_context_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.request_context_summary.setWordWrap(True)
            self.request_context_summary.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeading)
            summary_policy = self.request_context_summary.sizePolicy()
            summary_policy.setVerticalPolicy(QSizePolicy.Policy.Minimum)
            self.request_context_summary.setSizePolicy(summary_policy)
            advanced_details.addWidget(self.request_context_summary)
            context_details = QPushButton('Inspect prepared context and memory details…')
            context_details.setAutoDefault(False)
            context_details.clicked.connect(self.show_effective_context)
            advanced_details.addWidget(context_details)
            self.request_advanced_toggle.toggled.connect(self.request_advanced.setVisible)
            self.request_advanced.hide()
            details.addWidget(self.request_advanced)
            details.setAlignment(Qt.AlignmentFlag.AlignTop)
            request_options = QGridLayout()
            request_options.setContentsMargins(0, 0, 0, 0)
            request_options.setHorizontalSpacing(4)
            request_options.setVerticalSpacing(0)
            self.effort_box = QWidget()
            effort_layout = QHBoxLayout(self.effort_box)
            effort_layout.setContentsMargins(0, 0, 0, 0)
            effort_layout.setSpacing(2)
            effort_layout.addWidget(self.effort, 1)
            self.effort_help = QToolButton()
            self.effort_help.setText("?")
            self.effort_help.setAccessibleName("Reasoning effort explanation")
            self.effort_help.clicked.connect(self.show_reasoning_help)
            effort_layout.addWidget(self.effort_help)
            compact.removeWidget(self.model)
            task_label = QLabel("Task")
            task_label.setBuddy(self.intent)
            compact.insertWidget(1, task_label)
            compact.insertWidget(2, self.intent)
            for row, entries in enumerate((("Model", self.model, "Reasoning", self.effort),
                    ("Response", self.output_preset, "Length", self.output_mode))):
                for column in range(0, len(entries), 2):
                    label = QLabel(entries[column])
                    control = entries[column + 1]
                    label.setBuddy(control)
                    control.setMinimumContentsLength(15 if control is self.output_preset else 10)
                    control.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                    request_options.addWidget(label, row, column)
                    request_options.addWidget(self.effort_box if control is self.effort else control, row, column + 1)
            request_options.setColumnStretch(1, 3)
            request_options.setColumnStretch(3, 2)
            self.output_custom_label = QLabel("Custom maximum")
            self.output_custom_label.setBuddy(self.output)
            request_options.addWidget(self.output_custom_label, 2, 0)
            request_options.addWidget(self.output, 2, 1, 1, 3)
            self.output_custom_label.hide()
            self.output.hide()
            chat_layout.addLayout(request_options)
            self.compaction_notice = QWidget(self)
            compaction_layout = QVBoxLayout(self.compaction_notice)
            compaction_layout.setContentsMargins(0, 0, 0, 0)
            advice = QLabel("This conversation contains older messages that could be summarized to save context.")
            advice.setWordWrap(True)
            compaction_layout.addWidget(advice)
            compaction_actions = QHBoxLayout()
            for label, action in (("Review compaction…", self.review_automatic_compaction),
                                  ("Not now", self.dismiss_compaction_advice)):
                button = QPushButton(label)
                button.clicked.connect(action)
                compaction_actions.addWidget(button)
            compaction_layout.addLayout(compaction_actions)
            # Legacy advice/dialogs remain under Advanced History only.
            self.compaction_notice.hide()
            self.create_continuity_controls(chat_layout, form)
            section("Conversation and History",
                "Review local saving and retention. Saving a conversation does not select it as request context.")
            for heading in sections:
                add_section(heading)
            form.addRow(self.history_storage_toggle)
            form.addRow(self.history_storage_settings)
            self.profile.currentTextChanged.connect(self.continuity_route_changed)
            self.model.currentTextChanged.connect(self.continuity_route_changed)
            self.output_summary = QLabel()
            self.output_summary.setWordWrap(True)
            self.output_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.output_summary.setAccessibleName("Selected and effective output ceiling")
            compact.insertWidget(compact.count() - 1, self.output_summary)
            self.effort_hint = QLabel()
            self.effort_hint.setWordWrap(True)
            self.effort_hint.setTextFormat(Qt.TextFormat.PlainText)
            details.addWidget(self.effort_hint)
            self.route_details = QLabel()
            self.route_details.setTextFormat(Qt.TextFormat.PlainText)
            self.route_details.setWordWrap(True)
            self.route_details.setAccessibleName("Resolved generation route")
            details.addWidget(self.route_details)
            attachments = QGridLayout()
            attach = QPushButton("Attach…")
            attach.clicked.connect(self.choose_attachment)
            self.attachment_button = QToolButton()
            self.attachment_button.setText("No attachments")
            self.attachment_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            self.attachment_button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.attachment_button.setMinimumWidth(60)
            self.attachment_menu = QMenu(self.attachment_button)
            self.attachment_button.setMenu(self.attachment_menu)
            self.conversation_context_button = QToolButton()
            self.conversation_context_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            context_menu = QMenu(self.conversation_context_button)
            self.include_previous_action = context_menu.addAction("Include previous messages for this request")
            self.include_previous_action.setCheckable(True)
            self.include_previous_action.setChecked(True)
            self.include_previous_action.toggled.connect(self.conversation_context_changed)
            context_menu.addAction("Scientific working memory…", self.show_memory)
            context_menu.addAction("Inspect sources and context…", self.inspect_context)
            context_menu.addAction("Budget and model details…", self.show_request_details)
            context_menu.addAction("Document strategies…", self.show_document_strategies)
            context_menu.addAction("Inspect accumulated summary…", self.inspect_continuity)
            self.conversation_context_button.setMenu(context_menu)
            self.memory_button = QPushButton("Memory: 0 · Add…")
            self.memory_button.setAccessibleName("Memory: 0 · Add scientific working memory for this session")
            self.memory_button.clicked.connect(self.show_memory)
            for column, button in enumerate((attach, self.attachment_button, self.conversation_context_button, self.memory_button)):
                attachments.addWidget(button, 0, column)
            self.excerpt_button = QPushButton("Excerpt…")
            self.excerpt_button.clicked.connect(lambda: self.choose_attachment(advanced=True))
            attachments.addWidget(self.excerpt_button, 1, 0)
            attachments.addWidget(self.selection_envelope, 1, 1, 1, 3)
            chat_layout.addLayout(attachments)
            self.capacity_status.setToolTip("Source/pin limits: 16 items; Full files 96,000 characters each / 128,000 total; "
                "Compact 12,000 each / 32,000 total. Complete input 160,000 characters; serialized request 1 MiB. "
                "Documents preset: 512,000 selected chars total, 640,000 composed chars, 4 MiB wire; "
                "8 MiB/file, 16 MiB acquired collection. Every effective route must admit the request. "
                "These are resource limits, not verified model capacity. Output includes reasoning.")
            advanced_details.addWidget(self.capacity_status)
            self.listing_status = QLabel("Models from saved profiles. Refresh queries this account/server only when requested.")
            self.listing_status.setWordWrap(True)
            self.listing_status.setTextFormat(Qt.TextFormat.PlainText)
            self.listing_status.hide()
            self.listing_feedback = QWidget()
            listing_layout = QHBoxLayout(self.listing_feedback)
            listing_layout.setContentsMargins(0, 0, 0, 0)
            self.listing_status.setMinimumWidth(0)
            self.listing_status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            listing_layout.addWidget(self.listing_status, 1)
            self.listing_manage = QPushButton("Manage profiles…")
            self.listing_manage.setToolTip("Open the existing LLM Profile Manager. Inspection does not start a provider or resolve credentials.")
            self.listing_manage.clicked.connect(self.manage_profiles)
            listing_layout.addWidget(self.listing_manage)
            layout.insertWidget(5, self.listing_feedback)
            self.listing_feedback.hide()
            self.context_status = QLabel("Previous completed messages are included automatically in this conversation.")
            self.context_status.setTextFormat(Qt.TextFormat.PlainText)
            self.context_status.setWordWrap(True)
            advanced_details.addWidget(self.context_status)
            controls = QGridLayout()
            self.workflow_controls = QWidget()
            self.workflow_controls.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            workflow_layout = QVBoxLayout(self.workflow_controls)
            workflow_layout.setContentsMargins(0, 0, 0, 0)
            controls.addWidget(self.target, 0, 0)
            workflow_layout.addLayout(controls)
            self.workflow_picker = QPushButton()
            self.workflow_picker.clicked.connect(self.choose_artifact)
            self.workflow_picker.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            controls.addWidget(self.workflow_picker, 0, 1)
            self.remove_source_button = QPushButton("Remove source")
            self.remove_source_button.setAutoDefault(False)
            self.remove_source_button.clicked.connect(self.remove_selected_source)
            controls.addWidget(self.remove_source_button, 0, 2)
            controls.setColumnStretch(0, 1)
            self.target.setAccessibleName("Workflow source or new destination")
            self.family_controls = QWidget()
            family_layout = QHBoxLayout(self.family_controls)
            family_layout.setContentsMargins(0, 0, 0, 0)
            self.family_label = QLabel("Model family")
            self.family_label.setBuddy(self.family)
            self.family.setAccessibleName("Prompt family for the selected source")
            family_layout.addWidget(self.family_label)
            family_layout.addWidget(self.family, 1)
            workflow_layout.addWidget(self.family_controls)
            chat_layout.addWidget(self.workflow_controls)
            self.target.textChanged.connect(self.refresh_source_controls)
            self.intent.currentIndexChanged.connect(self.refresh_source_controls)
            self.intent.currentIndexChanged.connect(self.refresh_workflow_format)
            self.refresh_source_controls()
            self.refresh_workflow_format()
            self.question_slot = QVBoxLayout()
            chat_layout.addLayout(self.question_slot)
            self.question_slot.addWidget(self.question)
            if authoring_workspace is not None:
                from .assistant_authoring import show_authoring_dialog

                self.a1_dialog = None
                authoring_button = QPushButton("Supervised LINEAR…")
                authoring_button.setObjectName("llm_supervised_linear")
                authoring_button.setAutoDefault(False)

                def open_authoring():
                    if self.a1_dialog is None:
                        selected = self.target.text() or (current_artifact() if current_artifact else None)
                        dialog = show_authoring_dialog(self, authoring_workspace, selected)
                        self.a1_dialog = dialog
                        dialog.finished.connect(lambda _: setattr(self, "a1_dialog", None))
                    else:
                        self.a1_dialog.raise_()
                        self.a1_dialog.activateWindow()

                authoring_button.clicked.connect(open_authoring)
                chat_layout.addWidget(authoring_button)
            self.source_context_bar = QWidget()
            source_context_layout = QHBoxLayout(self.source_context_bar)
            source_context_layout.setContentsMargins(0, 0, 0, 0)
            self.source_context_label = QLabel()
            self.source_context_label.setTextFormat(Qt.TextFormat.PlainText)
            self.source_context_label.setWordWrap(True)
            self.source_context_label.setAccessibleName("Sources for this question; separate from Memory")
            source_context_layout.addWidget(self.source_context_label, 1)
            source_files = QPushButton("Sources…")
            source_files.setAutoDefault(False)
            source_files.clicked.connect(lambda: self.navigate(7))
            source_context_layout.addWidget(source_files)
            self.source_preview_button = QPushButton("Review / Preview")
            self.source_preview_button.setAutoDefault(False)
            self.source_preview_button.clicked.connect(self.review_sources_preview)
            source_context_layout.addWidget(self.source_preview_button)
            self.source_context_bar.hide()
            chat_layout.addWidget(self.source_context_bar)
            self.selected_sources_box = QWidget()
            selected_layout = QHBoxLayout(self.selected_sources_box)
            selected_layout.setContentsMargins(0, 0, 0, 0)
            self.selected_sources = QComboBox()
            self.selected_sources.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.selected_sources.setAccessibleName("Selected Sources for this question")
            self.selected_sources.setToolTip("Checked Sources only. Selection and local reading grant no Send permission.")
            selected_layout.addWidget(self.selected_sources, 1)
            self.remove_selected_source_button = QPushButton("Remove selected")
            self.remove_selected_source_button.setAutoDefault(False)
            self.remove_selected_source_button.setToolTip("Uncheck this source and invalidate Preview and consent. Local consultation evidence remains in Sources / Audit.")
            self.remove_selected_source_button.clicked.connect(self.remove_context_source)
            selected_layout.addWidget(self.remove_selected_source_button)
            self.selected_sources_box.hide()
            chat_layout.addWidget(self.selected_sources_box)
            self.compact_review = QWidget()
            compact_layout = QVBoxLayout(self.compact_review)
            compact_layout.setContentsMargins(0, 0, 0, 0)
            self.compact_summary = QLabel()
            self.compact_summary.setWordWrap(True)
            self.compact_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.compact_summary.setAccessibleName("Prepared request review; preparation grants no Send permission")
            review_scroll = QScrollArea()
            review_scroll.setWidgetResizable(True)
            review_scroll.setMinimumHeight(60)
            review_scroll.setMaximumHeight(110)
            review_scroll.setWidget(self.compact_summary)
            compact_layout.addWidget(review_scroll)
            review_actions = QHBoxLayout()
            self.compact_exact = QPushButton("Exact Preview")
            self.compact_exact.clicked.connect(self.show_exact_preview)
            self.compact_send = QPushButton("Send reviewed")
            self.compact_send.clicked.connect(self.confirm_and_send)
            self.compact_send.setToolTip("Use the existing prepared stage. Required remote consent is shown before any dispatch.")
            self.compact_send.setStyleSheet("font-weight: 600;")
            self.compact_discard = QPushButton("Discard Preview")
            self.compact_discard.clicked.connect(self.invalidate)
            for button in (self.compact_exact, self.compact_send, self.compact_discard):
                button.setAutoDefault(False)
                button.setDefault(False)
                review_actions.addWidget(button)
            compact_layout.addLayout(review_actions)
            self.compact_review.hide()
            chat_layout.addWidget(self.compact_review)
            self.assistant_feedback = QWidget()
            feedback = QVBoxLayout(self.assistant_feedback)
            feedback.setContentsMargins(0, 0, 0, 0)
            feedback.setSpacing(layout.spacing())
            layout.addWidget(self.assistant_feedback)
            self.notice = QLabel()
            self.notice.setTextFormat(Qt.TextFormat.PlainText)
            self.notice.setWordWrap(True)
            self.notice.setObjectName("llm_request_notice")
            self.notice.hide()
            feedback.addWidget(self.notice)
            self.workflow_target_recovery = QPushButton()
            self.workflow_target_recovery.clicked.connect(self.choose_artifact)
            self.workflow_target_recovery.hide()
            feedback.addWidget(self.workflow_target_recovery)
            self.create_context_recovery(feedback)
            self._blocking_memory_id = None
            self.blocker_controls = QWidget()
            blocker_layout = QGridLayout(self.blocker_controls)
            blocker_layout.setContentsMargins(0, 0, 0, 0)
            for index, (name, label, callback) in enumerate((
                ('review_memory_button', 'Review memory', self.review_blocked_memory),
                ('optional_memory_button', 'Make Optional', lambda: self.recover_memory_mode('Optional')),
                ('exclude_memory_button', 'Exclude for this request', lambda: self.recover_memory_mode('Excluded')),
                ('choose_family_button', 'Choose model family', self.focus_model_family),
                ('retry_prepare_button', 'Prepare again', self.prepare_request))):
                button = QPushButton(label)
                button.setAutoDefault(False)
                button.clicked.connect(callback)
                setattr(self, name, button)
                row, column = (0, 0) if index == 3 else (1, 1) if index == 4 else (index // 2, index % 2)
                blocker_layout.addWidget(button, row, column)
            self.blocker_controls.hide()
            feedback.addWidget(self.blocker_controls)
            recovery = QHBoxLayout()
            self.restore_draft_button = QPushButton("Restore unsent question")
            self.restore_draft_button.clicked.connect(self.restore_draft)
            self.restore_draft_button.hide()
            recovery.addWidget(self.restore_draft_button)
            self.dismiss_context_button = QPushButton("Continue without rejected attachment")
            self.dismiss_context_button.clicked.connect(self.dismiss_context_rejection)
            self.dismiss_context_button.hide()
            recovery.addWidget(self.dismiss_context_button)
            chat_layout.addLayout(recovery)
            self.consent = QWidget()
            consent_layout = QVBoxLayout(self.consent)
            consent_layout.setContentsMargins(0, 0, 0, 0)
            self.consent_summary = QLabel()
            self.consent_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.consent_summary.setWordWrap(True)
            consent_text = QScrollArea()
            consent_text.setWidgetResizable(True)
            consent_text.setMinimumHeight(85)
            consent_text.setMaximumHeight(150)
            consent_text.setWidget(self.consent_summary)
            consent_layout.addWidget(consent_text)
            consent_actions = QHBoxLayout()
            self.consent_details = QPushButton("Inspect exact payload")
            self.consent_details.clicked.connect(self.show_exact_preview)
            self.consent_decline = QPushButton("Do not send")
            self.consent_decline.clicked.connect(self.decline_remote)
            self.consent_accept = QPushButton("Send this request")
            self.consent_accept.clicked.connect(self.accept_remote)
            for button in (self.consent_details, self.consent_decline, self.consent_accept):
                button.setAutoDefault(False)
                button.setDefault(False)
                consent_actions.addWidget(button)
            consent_layout.addLayout(consent_actions)
            self.consent.hide()
            # Keep the decision visible even when the transcript, draft and
            # expanded sources fill a short dock or restored window.
            layout.insertWidget(layout.indexOf(self.tabs), self.consent)
            self.consent_escape = QShortcut("Escape", self)
            self.consent_escape.activated.connect(self.decline_remote)
            self.consent_escape.setEnabled(False)
            self.egress = QCheckBox("I confirm remote egress for this exact preview and its destinations")
            self.egress.setObjectName("llm_remote_confirmation")
            self.egress.setEnabled(False)
            self.egress.setToolTip("Applies only to the displayed immutable stage, including RAG stages.")
            self.egress.setText("Confirm remote egress for this exact preview")
            audit_layout.addWidget(self.egress)
            buttons = QHBoxLayout()
            self.prepare_button = QPushButton("Prepare / Review")
            self.prepare_button.setObjectName("llm_prepare")
            self.send_button = QPushButton("Send")
            self.send_button.setObjectName("llm_send")
            self.send_button.setEnabled(False)
            self.normal_send_button = QPushButton("Send")
            self.normal_send_button.setObjectName("llm_chat_send")
            self.normal_send_button.clicked.connect(self.chat_send)
            self.normal_send_button.setToolTip("Send the current question. Remote stages require exact approval or an active conversation permission for this public question.")
            self.normal_send_button.setStyleSheet("font-weight: 600;")
            self.consent_accept.setStyleSheet("font-weight: 600;")
            self.consent_accept.setToolTip("Authorize only this prepared stage and its displayed destinations. Changed input requires a new Preview and confirmation.")
            self.consent_decline.setToolTip("Decline this request. Your question stays available; no remote stage is authorized.")
            self.source_preview_button.setToolTip("Review selected saved sources in the existing request Preview. Preparation sends nothing.")
            self.effort.setWhatsThis("Reasoning support depends on both the model and provider integration. The response maximum includes reasoning tokens where applicable.")
            self.output_preset.setToolTip("Maximum total response tokens, including reasoning. Automatic length can use less than this ceiling; Budget details shows the effective amount.")
            self.cancel_button = QPushButton("Cancel")
            self.cancel_button.setObjectName("llm_cancel")
            self.clear_button = QPushButton("New conversation")
            self.clear_button.setObjectName("llm_clear_session")
            self.clear_button.clicked.connect(self.clear_session)
            self.send_button.setText("Authorize reviewed stage")
            header.insertWidget(3, self.clear_button)
            header.removeWidget(self.project_label)
            self.project_label.hide()
            conversations = QHBoxLayout()
            self.conversations_label = QLabel("&Conversations (1)")
            self.conversations_label.setBuddy(self.session_selector)
            conversations.addWidget(self.conversations_label)
            conversations.addWidget(self.session_selector, 1)
            layout.insertLayout(1, conversations)
            # Closing is an explicit menu action; no additional permanent row.
            self.close_session_button.hide()
            context_menu.insertAction(context_menu.actions()[0],
                self.close_session_button.addAction("Close current conversation…"))
            context_menu.actions()[0].triggered.connect(self.close_session)
            audit_buttons = QHBoxLayout()
            audit_buttons.addWidget(self.prepare_button)
            audit_buttons.addWidget(self.send_button)
            audit_layout.addLayout(audit_buttons)
            chat_layout.addLayout(buttons)
            global_actions = QHBoxLayout()
            global_actions.addWidget(self.normal_send_button)
            self.context_summary_button = create_context_summary(self)
            self.request_details_button = self.context_summary_button
            self.context_summary_button.clicked.connect(self.show_request_details)
            global_actions.addWidget(self.context_summary_button)
            self.research_button = QPushButton("Research…")
            self.research_button.setAutoDefault(False)
            self.research_button.setToolTip("Open literature and Web results, retrieved evidence and Audit.")
            self.update_research_badge(0)
            global_actions.addWidget(self.research_button)
            self.response_available = QPushButton("Response available — return to Conversation")
            self.response_available.clicked.connect(lambda: self.navigate(0))
            self.response_available.hide()
            global_actions.addWidget(self.response_available, 1)
            global_actions.addStretch()
            global_actions.addWidget(self.cancel_button)
            feedback.addLayout(global_actions)
            self.status = QLabel("Ready")
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setObjectName("llm_status")
            self.status.setWordWrap(True)
            self.create_generation_controls(feedback, consent_layout)
            self.profile.currentTextChanged.connect(self.generation_route_changed)
            self.model.currentTextChanged.connect(self.generation_route_changed)
            feedback.addWidget(self.status)
            self.prepare_button.clicked.connect(self.prepare_request)
            self.send_button.clicked.connect(self.send)
            self.cancel_button.clicked.connect(self.cancel)
            self.timer = QTimer(self)
            self.timer.setInterval(20)
            self.timer.timeout.connect(self.poll)
            self.activity = QLabel()
            self.activity.setTextFormat(Qt.TextFormat.PlainText)
            self.activity.setAccessibleName("Assistant activity")
            self.activity.setWordWrap(True)
            feedback.addWidget(self.activity)
            self.activity.hide()
            self.activity_timer = QTimer(self)
            self.activity_timer.setInterval(1000)
            self.activity_timer.timeout.connect(self.update_activity)
            self.session.activityChanged.connect(self.render_activity_changed)
            # Retained-source I/O is bounded to 60 cards and is never in poll().
            # Parenting/disconnecting with this widget also protects destruction.
            self.freshness_timer = QTimer(self)
            self.freshness_timer.setInterval(5000)
            self.freshness_timer.timeout.connect(self.refresh_retained_cards)
            self.freshness_timer.timeout.connect(self.refresh_generation_permission)
            self.refresh_selections()
            self.refresh_models()
            self.update_context_status()
            self.refresh_generation_permission()
            self._palette_timer = QTimer(self)
            self._palette_timer.setSingleShot(True)
            self._palette_timer.timeout.connect(self.sync_surface_palette)
            self._palette_timer.start(0)
            self.tabs.currentChanged.connect(self.page_changed)
            self.page_changed(0)
            self.help_shortcut = QShortcut("F1", self)
            self.help_shortcut.activated.connect(self.show_context_help)
            self.more_menu.addAction("Help for this page (F1)", self.show_context_help)

        def show_context_help(self):
            if self.tabs.currentWidget() is getattr(self, "workspace_agent_page", None):
                self.show_workflow_page_help("Codex Agent")
                return
            pages = ("Conversation", "Settings", "Review / Audit", "Local state management",
                     "History", "Context", "Offline prompt plan", "Sources", "Research", "Context Preview")
            self.show_workflow_page_help(pages[self.tabs.currentIndex()])

        def show_workflow_page_help(self, page):
            from .assistant_guidance import show_workflow_help
            prior = getattr(self, "workflow_help_dialog", None)
            if prior is not None:
                prior.close()
            availability = (self.workspace_agent_page.status.text() if page == "Codex Agent" else
                "Operation active: Cancel is available; local selection changes wait until completion. Navigation and inspection remain available."
                if self._job else "A current prepared stage exists. Inspect Context Preview or Exact Preview; authorize only that stage or Discard/Cancel."
                if self.prepared else "No request is prepared. Local selection and navigation are available; prepare before authorizing.")
            dialog = show_workflow_help(self, page, availability)
            self.workflow_help_dialog = dialog
            def closed():
                if self.workflow_help_dialog is dialog:
                    self.workflow_help_dialog = None
            dialog.finished.connect(closed)

        def show_control_help(self):
            from PySide6.QtWidgets import QWhatsThis
            control = QApplication.focusWidget()
            text = (control.whatsThis() or control.toolTip()) if control is not None else ""
            if not text:
                text = "Inspect selected results or read project files in Sources. Write a question and use Context Preview before sending. Review / Audit keeps exact request and execution evidence. Alt+Left returns to Conversation."
            target = control or self.normal_send_button
            QWhatsThis.showText(target.mapToGlobal(target.rect().bottomLeft()), text, target)

        def install_action_guidance(self):
            from .assistant_guidance import button_guidance
            descriptions = (
                (self.normal_send_button, "primary", "Prepare your question and selected context. Review remote transmission when needed. An approved public-question permission applies to eligible Sends."),
                (self.prepare_button, "primary", "Prepare the current stage locally for review. No provider call or Send permission is granted."),
                (self.compact_send, "primary", "Continue through the existing authorization path for this current Preview; remote destinations require confirmation."),
                (self.send_button, "primary", "Authorize only the current reviewed stage when its required confirmation is present."),
                (self.consent_accept, "primary", self.consent_accept.toolTip()),
                (self.cancel_button, "cancel", "Cancel pending work and expire its preparation and one-operation approval. "
                    "Use Revoke session grant in Settings for a session grant. Already transmitted content cannot be recalled."),
                (self.consent_decline, "cancel", self.consent_decline.toolTip()),
                (self.history_open, "primary", "Open the selected saved conversation locally. Selection and Open never send content."),
                (self.history_delete_selected, "destructive", "Review and confirm deletion of the selected saved record. Active RAM content is separate."),
                (self.manage_profiles_button, "secondary", "Inspect or edit profiles in the existing Profile Manager. Inspection starts no provider and reads no credentials."),
                (self.sources_page.discover, "primary", "Discover saved source names in the explicit project. Does not read file bodies or contact a provider."),
                (self.sources_page.consult, "primary", "Read checked saved sources locally. Requires a checked file; does not send or approve Memory."),
                (self.sources_page.review, "primary", self.sources_page.review.toolTip() or "Prepare checked, locally consulted sources for review in your question; no transmission yet."),
                (self.clear_button, "secondary", "Create a new RAM conversation, preserving the previous active conversation. Save History separately for persistence."),
                (self.conversation_context_button, "secondary", "Choose recent-message inclusion, inspect Context or discover manual RAM compaction. Selection is separate from Send consent."),
                (self.memory_button, "secondary", "Review Scientific Memory for this session. Explicit approval and request selection are separate from Send consent."),
                (self.context_summary_button, "secondary", "Inspect all context selections, preparation state, budgets and capacity. Inspection sends nothing."),
            )
            for button, role, description in descriptions:
                button_guidance(button, role, description)
            for button in self.findChildren(QPushButton):
                if not button.toolTip():
                    button.setToolTip(button.text().replace("&", "") + ". Local changes require no pending request; prepare again after input changes.")
                if not button.accessibleName():
                    button.setAccessibleName(button.text().replace("&", ""))
                button.setAccessibleDescription(button.toolTip())
                button.setProperty("assistant_tooltip", button.toolTip())

        def navigate(self, index):
            if self.tabs.currentIndex() == 0 and index != 0:
                from PySide6.QtWidgets import QApplication
                focus = QApplication.focusWidget()
                self._page_focus = focus if focus is not None and self.isAncestorOf(focus) else self.question
            changed = self.tabs.currentIndex() != index
            self.tabs.setCurrentIndex(index)
            if not changed:
                self.page_changed(index)
            if index == 4 and not self.secondary_busy():
                self.refresh_history()

        def page_changed(self, index):
            agent = getattr(self, "workspace_agent_page", None)
            in_agent = agent is not None and self.tabs.widget(index) is agent
            if agent is not None:
                self.agent_mode_button.setChecked(in_agent)
                self.chat_button.setCheckable(True)
                self.chat_button.setChecked(not in_agent)
                slot = agent.composer if in_agent else self.question_slot
                if slot.indexOf(self.question) == -1:
                    slot.addWidget(self.question)
                    self.question.show()
                    if in_agent:
                        QWidget.setTabOrder(self.question, agent.run_button)
                self.question.setPlaceholderText("Give Codex an instruction…" if in_agent else "Ask a question…")
                self.question.setAccessibleName("Instruction for Codex Agent" if in_agent else
                                                "Question or next conversation draft")
                self.question.setTabChangesFocus(in_agent)
                self.question.setFixedHeight(70 if in_agent else 95)
            self.prepared_context_button.setVisible(not in_agent)
            self.clear_button.setVisible(not in_agent)
            self.more_button.setVisible(not in_agent)
            self.conversations_label.setVisible(not in_agent)
            self.session_selector.setVisible(not in_agent)
            self.assistant_feedback.setVisible(not in_agent)
            self.chat_button.setText(
                ("Assistant" if index == 0 or in_agent else "← Assistant") if agent is not None
                else ("Conversation" if index == 0 else "← Conversation")
            )
            titles = ("Conversation", "Assistant settings", "Review / Audit", "Local state management",
                      "Conversation history", "Context for this request", "Offline prompt plan", "Sources",
                      "Internet research", "Context Preview")
            descriptions = ("", "Choose request options and review your privacy, research and local storage preferences.",
                "Exact preview is current preparation; Last result belongs to its recorded request, profile and route.",
                "Expert tools: export/import reference settings or review an exact local deletion scope.",
                "Active conversations stay in memory until closed. Saved History is separate; Open sends nothing.",
                "Selected locally is not authorized for transmission. Opening this page sends nothing.",
                "Static planning bundle, not the current provider payload or execution authorization.",
                "Inspect selected results or read project files before preparing a question.",
                "Search literature and the public Web, then review abstracts, full-text sections or selected pages. "
                "Answering uses separate Send consent.",
                "Inspect the evidence included in the next prepared request.")
            if not in_agent:
                self.page_title.setText(titles[index])
                self.page_title.setAccessibleName(titles[index])
                self.page_description.setText(descriptions[index])
            self.page_title.setVisible(index != 0 and not in_agent)
            self.page_description.setVisible(index != 0 and not in_agent)
            self.chat_controls.setVisible(index == 0)
            self.normal_send_button.setVisible(index == 0)
            self.research_button.setVisible(index == 0)
            self.profile_controls.setVisible(index in (0, 1))
            self.route_status.setVisible(index == 1)
            self.continuity_controls.setVisible(index == 0)
            self.status.setVisible(index != 0 or not self._context_rejection)
            if in_agent:
                self.question.setFocus()
            elif index == 0:
                self.response_available.hide()
                focus = self._page_focus or self.question
                focus.setFocus()
            elif self.tabs.currentWidget() is self.prepared_context_page:
                self.prepared_context_text.setFocus()
            else:
                self.chat_button.setFocus()
            if index == 4:
                self.history_current.setText(self.current_history_text())
            if index == 5:
                self.update_context_summary()
            if index in (1, 4):
                self.refresh_privacy_display()
            if index == 1:
                self.refresh_source_controls()
            self.update_secondary_actions()

        def secondary_busy(self):
            return (self.workspace_agent_busy() or self._job is not None or self.prepared is not None or self.previous is not None
                    or self._consent_prepared is not None or self._active_inputs is not None
                    or getattr(self, "continuity_consent_dialog", None) is not None)

        def workspace_agent_busy(self):
            page = getattr(self, "workspace_agent_page", None)
            return page is not None and page.active

        def local_action_allowed(self):
            if self.secondary_busy():
                self.status.setText("This action is unavailable while a request or reviewed stage is pending. "
                                    "Continue or Cancel explicitly; navigation remains available.")
                return False
            return True

        def update_secondary_actions(self):
            page = getattr(self, "workspace_agent_page", None)
            busy = self.secondary_busy()
            request_busy = (self.workspace_agent_busy() or self._job is not None
                            or getattr(self, "continuity_consent_dialog", None) is not None)
            self.prepare_button.setEnabled(not request_busy)
            self.prepared_context_prepare.setEnabled(not request_busy and self.prepared is None)
            self.prepared_context_exact.setEnabled(self.prepared is not None)
            self.update_prepared_context()
            self.normal_send_button.setEnabled(not request_busy)
            self.cancel_button.setEnabled(busy or getattr(self, "reduced_compaction_dialog", None) is not None)
            self.refresh_continuity_controls()
            self.session_selector.setEnabled(not busy)
            self.close_session_button.setEnabled(not busy)
            self.refresh_session_selector()
            if page is not None:
                page.sync_context()
            self.compact_review.setVisible(self.prepared is not None and self._job is None
                                           and self._consent_prepared is None)
            self.compact_send.setEnabled(self.prepared is not None and not self.prepared.preview.diagnostics)
            self.audit_state.setText("Authorized operation active. Execution outcome pending."
                if self._job is not None and self._job_kind == "execute" else
                "Awaiting exact remote confirmation; viewing never authorizes." if self._consent_prepared else
                "Current prepared stage: " + self.prepared.preview.action.value if self.prepared else
                "Request activity in progress." if self._job is not None else
                "No current prepared request. Last result retains its original request identity.")
            selected, read, prepared, sent = self.sources_page.counts() if hasattr(self, "sources_page") else (0, 0, 0, 0)
            self.audit_sources.setText(f"Current Sources: {selected} selected locally; {read} selected files read locally; "
                f"{prepared} in current Preview. {sent} files have recorded transmission evidence in this session. "
                "Last result and execution records belong to earlier operations. Model references are unverified claims, never proof of reading or transmission.")
            for button in self._local_buttons:
                button.setEnabled(not busy)
                button.setToolTip("Finish or cancel the pending request first." if busy else button.property("assistant_tooltip") or "")
            if hasattr(self, "sources_page"):
                self.sources_page.set_actions_busy(busy)
            self.update_source_context_notice()
            self.project_apply.setEnabled(not busy)
            self.history_open.setEnabled(not busy and 0 <= self.history_list.currentRow() < len(self._history_records))
            selected_history = 0 <= self.history_list.currentRow() < len(self._history_records)
            self.history_rename.setEnabled(not busy and selected_history and self._history_save_permitted)
            self.history_delete_selected.setEnabled(not busy and selected_history)
            self.history_previous.setEnabled(not busy and self._history_page > 0)
            self.history_next.setEnabled(not busy and len(self._history_records) == 60)
            self.history_save.setEnabled(not busy and self._history_save_permitted)
            self.history_delete.setEnabled(not busy and self._saved_revision is not None)
            self.render_saving_status()

        def update_prepared_context(self):
            from .assistant_prepared_context import EMPTY_CONTEXT_PREVIEW

            if self._shown_context_preparation is not self.prepared or self.prepared_context_text.document().isEmpty():
                text = self._prepared_context_body if self.prepared is not None else EMPTY_CONTEXT_PREVIEW
                self.prepared_context_text.setPlainText(text)
                self._shown_context_preparation = self.prepared
            if self.prepared is None:
                self._prepared_context_body = ""
                status = "Preparing locally…" if self._job_kind == "prepare" else "No current prepared request"
            elif self._job_kind == "execute":
                status = ("Model request started · Waiting for the result" if self._prepared_context_dispatched
                          else "Authorized · Sending or checking the current request")
            elif self._consent_prepared is not None:
                status = "Prepared · Not yet sent · Waiting for remote confirmation"
            elif self.prepared.preview.diagnostics:
                status = "Prepared for inspection · Sending blocked · Inspect the request diagnostic"
            else:
                status = "Prepared · Not yet sent"
            self.prepared_context_status.setText(status)

        def history_can_save(self):
            try:
                adapter = self.backend()
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                profile, _ = adapter.service.state.selected_profile(identity)
                return adapter.service.state.history_policy(adapter.project)["enabled"] and profile.persistent_payloads
            except Exception:
                return False

        def refresh_privacy_display(self):
            if self.secondary_busy():
                self._saving_refresh_pending = True
                self.render_saving_status()
                return
            self._saving_refresh_pending = False
            self._history_save_permitted = False
            try:
                adapter = self.backend()
                state = adapter.service.state
                policy = state.history_policy(adapter.project)
                self._history_policy = policy
                from core.llm.state import HISTORY_LIMITS
                owner_limits = state.read(c.StateOwner.USER).get("history_policy", {}).get("limits", HISTORY_LIMITS)
                self._history_advice_limits = dict(policy["limits"],
                    total_bytes=min(policy["limits"]["total_bytes"], owner_limits["total_bytes"]),
                    conversations=min(policy["limits"]["conversations"], owner_limits["conversations"]))
                if getattr(self, "_history_usage_scope", None) != (str(state.locations.user), str(adapter.project)):
                    self._history_usage = None
                self.update_history_advice()
                self._saving_summary = "Local saving: " + ("enabled" if policy["enabled"] else "disabled")
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                try:
                    profile, _ = state.selected_profile(identity)
                except Exception:
                    self._saving_summary += (" · Permission unavailable: the selected profile could not be resolved or validated. "
                        "Review profile/privacy configuration; no permission change is made here.")
                else:
                    self._history_save_permitted = bool(policy["enabled"] and profile.persistent_payloads)
                    if profile.persistent_payloads:
                        self._saving_summary += " · Content persistence permitted."
                    else:
                        # Explanation only; the shared resolved profile above decides permission.
                        user = state.read(c.StateOwner.USER)
                        project = state.read(c.StateOwner.PROJECT) if state.locations.project is not None else None
                        reasons = []
                        if not user["privacy"]["persistent_payloads"]:
                            reasons.append("USER privacy policy")
                        if project is not None and not project["context_policy"].get("persistent_payloads", True):
                            reasons.append("PROJECT privacy policy")
                        raw = user["profiles"].get(profile.profile_id)
                        if raw is not None and not raw["persistent_payloads"]:
                            reasons.append("selected profile")
                        self._saving_summary += " · Content persistence blocked by " + (", ".join(reasons) or "effective policy") + "."
                    if not policy["enabled"]:
                        self._saving_summary += " Enable local saving explicitly before saving."
            except Exception:
                self._history_save_permitted = False
                self._saving_summary = "Local history policy unavailable; permission is unknown. Saving is unavailable."
            self.update_secondary_actions()

        def render_saving_status(self):
            text = self._saving_summary + f"\nAssociation: {self.project_label.text()}. "
            if self.secondary_busy():
                text += "Save temporarily unavailable while an operation or reviewed stage is pending."
            elif self._saving_refresh_pending:
                text += "Permission refresh pending."
            elif self._history_save_permitted:
                text += "Save available; storage, quota and revision checks still apply."
            else:
                text += "Save unavailable."
            if self._saving_result:
                text += "\n" + self._saving_result.split(" [", 1)[0]
            self.privacy_status.setText(text)
            self.history_saving_status.setText(text)
            self.history_save.setToolTip(text)
            self.history_current.setText(self.current_history_text())

        def history_operation_failed(self, code):
            self._history_error_operation = self._local_history_operation
            reason = _history_failure_message(code)
            self._saving_result = ("Local history operation failed; existing answers remain in Conversation. "
                + reason + " See the policy status above and Audit for the storage diagnostic.")
            self.history_info.setText("Could not read or update history. Existing list may be out of date.")
            self.status.setText(self._saving_result.split(" [", 1)[0])
            self.add_card("Local history operation failed", (("Storage diagnostic", reason),))
            self.refresh_privacy_display()

        def current_history_text(self):
            committed = self._history_writes.committed
            active = self.conversation
            count = len(active.turns)
            if committed is None:
                state = f"only in memory · active: {count} messages · no confirmed saved version"
            elif committed.conversation_id != active.conversation_id or committed.project != active.project:
                state = f"active: {count} messages · saved relationship unknown"
            else:
                saved = len(committed.turns)
                relationship = ("saved locally" if committed == active else
                    "has unsaved changes" if active.turns[:saved] == committed.turns else
                    "active and last committed versions differ; restore or save explicitly")
                state = f"{relationship} · active: {count} messages · last committed: {saved} messages"
            return f"Current: {active.title}\n{state} · {self.project_label.text()}"

        def confirm_replace(self):
            if not self.local_action_allowed():
                return False
            unsaved = bool(self.conversation.turns and self._history_writes.committed != self.conversation)
            draft = bool(self.question.toPlainText() or self._recoverable_draft)
            local = bool(self.context.toPlainText() or self.target.text() or self.sources.toPlainText()
                or self._attachments or self._scientific_results or self._compactions
                or self._history_selection or self._compaction_selection
                or self._memory_owner.snapshot()[0].heads
                or (hasattr(self, "sources_page") and (self.sources_page.observations or self.sources_page.selections())))
            if not unsaved and not draft and not local:
                return True
            buttons = QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
            if unsaved and self.history_can_save():
                buttons |= QMessageBox.StandardButton.Save
            confirmation = QMessageBox(self)
            confirmation.setWindowTitle("Close active conversation?")
            confirmation.setTextFormat(Qt.TextFormat.PlainText)
            confirmation.setText("Close and discard this conversation's unsaved content and/or draft? "
                "Other active conversations remain in memory. Cancel keeps everything. "
                "Save, when available, saves conversation turns only and returns without discarding your draft. "
                "RAM compactions, Memory and selected local context are not saved by that action.")
            confirmation.setStandardButtons(buttons)
            confirmation.button(QMessageBox.StandardButton.Discard).setText("Continue without saving")
            confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
            answer = confirmation.exec()
            if answer == QMessageBox.StandardButton.Save:
                self.save_history()
            return answer == QMessageBox.StandardButton.Discard

        def apply_project(self):
            value = self.project_edit.text().strip()
            if value and not Path(value).is_absolute():
                self.status.setText("Choose an absolute project path, or leave it blank for no project.")
                return
            if value != self.project.text() and self.clear_session(confirmed=True):
                self.project.setText(value)

        def update_context_summary(self):
            if hasattr(self, "sources_page"):
                from .assistant_guidance import context_overview
                _, detail = context_overview(self, self.context_summary_button.view)
                self.context_summary.setText(detail)
                return
            lines = [f"Files: {len(self._attachments)} · pasted text: {len(self.context.toPlainText())} characters",
                     "Automatic previous messages: " + ("enabled; bounded during preparation" if self.include_previous_action.isChecked() else "excluded for one request"),
                     f"Previous messages explicitly selected: {len(self._history_selection)}",
                     f"Derived History selected for one question: {len(self._compaction_selection)} (RAM records: {len(self._compactions)})",
                     f"Explicit RAG evidence files: {len(self.sources.toPlainText().splitlines()) if self.rag.isChecked() else 0}"]
            self.context_summary.setText("\n".join(lines))

        def sync_surface_palette(self):
            # Derive colors from the existing Workbench stylesheet authority.
            self.question.ensurePolished()
            palette = self.question.palette()
            palette.setColor(QPalette.ColorRole.Window, palette.color(QPalette.ColorRole.Base))
            palette.setColor(QPalette.ColorRole.WindowText, palette.color(QPalette.ColorRole.Text))
            self.setPalette(palette)
            self.setAutoFillBackground(True)
            self.session.setPalette(palette)

        def changeEvent(self, event):  # noqa: N802
            super().changeEvent(event)
            if hasattr(self, "_palette_timer") and event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange):
                self._palette_timer.start(0)

        def show_audit_records(self):
            self.navigate(2)
            self.audit_details.setCurrentWidget(self.audit_session)

        def show_activity(self, text):
            self.activity.setText(text)
            self.activity.setAccessibleDescription(text)
            self.activity.setVisible(bool(text))

        def render_activity_changed(self, active):
            if (self._job is None and self._consent_prepared is None
                    and getattr(self, "continuity_consent_dialog", None) is None):
                self.show_activity("Preparing display…" if active else "")

        def update_activity(self):
            if self._job is not None:
                stage = "Working with selected local data" if self._job_kind == "local" else "Waiting for the authorized stage"
                self.show_activity(f"{stage} · {int(time.monotonic() - self._started)} s")

        def record_answer_dispatch(self, request_id):
            if (self._job is not None and self._job_kind == "execute" and self.prepared is not None
                    and self.prepared.preview.request.request_id == request_id):
                self._prepared_context_dispatched = True
                self.update_prepared_context()
                self.show_activity("Generating the ordinary answer…")

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            self.refresh_retained_cards()
            self.refresh_generation_permission()
            self.freshness_timer.start()

        @property
        def _saved_revision(self):
            return self._history_writes.revision

        def hideEvent(self, event):  # noqa: N802
            self.freshness_timer.stop()
            if self._consent_prepared is not None:
                self.decline_remote()
            if getattr(self, "continuity_consent_dialog", None) is not None:
                self.cancel()
            super().hideEvent(event)

        def refresh_retained_cards(self):
            if self.isVisible():
                for card in self._session_cards:
                    card.refresh_source()

        def add_card(self, title, sections, *, workflow=None, rendered=None):
            self._audit_records.append((title, tuple(sections), workflow))
            self._audit_records[:] = self._audit_records[-60:]
            self.audit_empty.hide()
            card = SessionCard()
            card.workflow = workflow
            box = QVBoxLayout(card)
            box.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            heading = QLabel(title)
            heading.setTextFormat(Qt.TextFormat.PlainText)
            heading.setWordWrap(True)
            heading.setStyleSheet("font-weight: bold;")
            box.addWidget(heading)
            if workflow is not None:
                card.source_status = QLabel()
                card.source_status.setObjectName("llm_card_source_freshness")
                card.source_status.setTextFormat(Qt.TextFormat.PlainText)
                card.source_status.setWordWrap(True)
                card.source_status.setStyleSheet("font-weight: bold;")
                box.addWidget(card.source_status)
                # This separate label never derives validation from source freshness.
                candidate_status = QLabel("CANDIDATE VALIDATION\n" + (
                    "\n".join(f"{v.status.value.upper()} · {v.api} · candidate {v.candidate_hash}"
                              for v in workflow.validation) or "Not run: no candidate evidence."))
                candidate_status.setObjectName("llm_card_candidate_validation")
                candidate_status.setTextFormat(Qt.TextFormat.PlainText)
                candidate_status.setWordWrap(True)
                box.addWidget(candidate_status)
                card.refresh_source()  # Includes a source change before late result delivery.
            for name, text in sections:
                initially_open = False  # Evidence documents exist only after deliberate expansion.
                toggle = QToolButton()
                toggle.setText(name)
                toggle.setToolTip(name)
                toggle.setCheckable(True)
                toggle.setChecked(initially_open)
                toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
                toggle.setMinimumHeight(26)
                toggle.setArrowType(Qt.ArrowType.DownArrow if initially_open else Qt.ArrowType.RightArrow)
                # Collapsed sections retain plain data, not expensive text
                # documents/viewports. Construct once on deliberate expansion.
                container = QWidget()
                content = QVBoxLayout(container)
                content.setContentsMargins(0, 0, 0, 0)
                def expand(checked, container=container, content=content, text=text, toggle=toggle):
                    if checked and content.count() == 0:
                        body = ExactPreview()
                        if self.audit_wrap.isChecked():
                            body.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
                        body.setReadOnly(True)
                        body.setPlainText(text)
                        body.setMinimumHeight(90)
                        body.setMaximumHeight(260)
                        content.addWidget(body)
                    container.setVisible(checked)
                    toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)
                toggle.toggled.connect(expand)
                box.addWidget(toggle)
                box.addWidget(container)
                expand(initially_open)
            self.session_layout.addWidget(card)
            self._session_cards.append(card)
            # Bounded in-memory presentation only; no history is provider context.
            while len(self._session_cards) > 60:
                old = self._session_cards.pop(0)
                self.session_layout.removeWidget(old)
                old.deleteLater()
            return heading

        def scroll_to_latest(self):
            self.session.scroll_to_end()

        def show_reasoning_help(self):
            existing = getattr(self, "reasoning_help_dialog", None)
            if existing is not None:
                existing.raise_()
                return
            dialog = QDialog(self)
            self.reasoning_help_dialog = dialog
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.setWindowTitle("Reasoning effort")
            layout = QVBoxLayout(dialog)
            text = QPlainTextEdit("Reasoning effort guides how much work a supported model spends thinking through a response. "
                "Response maximum sets the total output allowance in tokens, including reasoning tokens where the provider counts them.\n\n"
                + self._reasoning_explanation)
            text.setObjectName("llm_reasoning_explanation")
            text.setAccessibleName("Reasoning effort and route evidence")
            text.setReadOnly(True)
            text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
            layout.addWidget(text)
            close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            close.rejected.connect(dialog.reject)
            layout.addWidget(close)
            dialog.finished.connect(lambda *_: setattr(self, "reasoning_help_dialog", None))
            dialog.resize(440, 300)
            dialog.open()

        def show_request_details(self):
            """Bounded, on-demand presentation; no idle dialog residency or new reads."""
            if self.request_details_dialog is not None:
                self.request_details_dialog.raise_()
                return
            dialog = QDialog(self)
            self.request_details_dialog = dialog
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.setWindowTitle("Request details")
            from .assistant_guidance import bind_dialog_help
            bind_dialog_help(dialog, "Context")
            self.update_memory_presentation()
            self.request_advanced_toggle.setChecked(False)
            dialog.resize(440, 360)
            layout = QVBoxLayout(dialog)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(self.request_details_body)
            self.request_details_body.show()
            layout.addWidget(scroll)

            def reveal_advanced_start(checked):
                if not checked:
                    return

                def reveal():
                    self.request_context_summary.fit_text()
                    self.request_details_body.layout().activate()
                    summary = self.request_context_summary
                    top = summary.mapTo(self.request_details_body, summary.rect().topLeft()).y()
                    scroll.ensureVisible(0, top + summary.fontMetrics().lineSpacing(), 0, 0)

                QTimer.singleShot(0, dialog, reveal)

            self.request_advanced_toggle.toggled.connect(reveal_advanced_start)
            close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            close.rejected.connect(dialog.reject)
            layout.addWidget(close)
            def restore_focus():
                if self.request_details_dialog is not None:
                    return
                active_window = QApplication.activeWindow()
                if active_window is None or active_window is dialog:
                    self.window().activateWindow()
                self.request_details_button.setFocus()

            def finished():
                self.request_advanced_toggle.toggled.disconnect(reveal_advanced_start)
                scroll.takeWidget()
                self.request_details_body.setParent(self)
                self.request_details_body.hide()
                self.request_details_dialog = None
                self.request_details_button.setFocus()
                # Activation inside finished can be rejected until modal teardown ends.
                QTimer.singleShot(0, self, restore_focus)
            dialog.finished.connect(finished)
            dialog.open()

        def _reset_active_session(self, checked=False, *, confirmed=False):
            if not confirmed and not self.confirm_replace():
                return
            self.invalidate()
            self._attachments = self._scientific_results = ()
            if hasattr(self, "research_page"):
                self.research_page.reset()
            if hasattr(self, "sources_page"):
                self.sources_page.reset()
            for card in self._session_cards:
                self.session_layout.removeWidget(card)
                card.deleteLater()
            self._session_cards.clear()
            self._audit_records.clear()
            self.audit_empty.show()
            self.session.clear()
            self._page_focus = self.question
            self.question.clear()
            self.result.clear()
            self._recoverable_draft = ""
            self.restore_draft_button.hide()
            self.notice.hide()
            self._attachment_rejections = {}
            self.dismiss_context_button.hide()
            self.conversation = Conversation.new(self.project.text().strip() or None)
            self.reset_generation_owner()
            self._memory_owner = ScientificMemoryOwner(memory.MemorySession(uuid4().hex,
                self.conversation.conversation_id, self.conversation.project), memory.OriginView(self.conversation))
            # Reset request modes with their new owner before control signals
            # project the empty session; old Required IDs belong to the snapshot.
            self._memory_required, self._memory_excluded, self._memory_optional = (), (), True
            self._history_writes = ConversationWrites()
            self._saving_result = ""
            self._history_error_operation = None
            self._history_selection = ()
            self._bound_selection = None
            self._compactions, self._compaction_selection = (), ()
            self.reset_continuity()
            self.context.clear()
            self.target.clear()
            self._output_override = False
            self.apply_profile_output()
            self.sources.clear()
            self.custom.clear()
            self._capacity_declarations = ()
            self.reset_memory()
            self.reset_conversation_context()
            self.update_context_status()
            self.refresh_generation_permission()
            self.navigate(0)
            self.status.setText("New conversation. Follow-ups will include its completed messages automatically.")

        def refresh_ownership_control(self, *_):
            path = Path(self.target.text().strip())
            relevant = (self.mode.currentText() == "advanced" and self.intent.currentData() in ("create", "refine"))
            valid = (relevant and path.is_absolute() and path.suffix.lower() in (".py", ".ipynb")
                and (path.is_file() if self.intent.currentData() == "refine" else not path.exists() and path.parent.is_dir()))
            identity = str(path) if valid else None
            if identity != self._ownership_target:
                self._ownership_target = identity
                self.user_owned.setChecked(False)
            self.settings_form.setRowVisible(self.user_owned, valid)
            self.user_owned.setEnabled(valid)
            self.user_owned.setText("I confirm this target is user-owned: " + (path.name if valid else "no valid target"))
            self.user_owned.setToolTip((str(path) + "\n" if valid else "")
                + "Ownership is your declaration for this proposal only. It grants no automatic write permission; source checks still apply.")
            self.ownership_requirement.setVisible(relevant and not valid)

        def refresh_source_controls(self, *_):
            path = self.target.text()
            model_source = bool(path) and Path(path).suffix.lower() == ".modelspec"
            intent = c.Intent(self.intent.currentData())
            workflow = intent is not c.Intent.QUESTION
            destination = intent is c.Intent.CREATE
            role = "New destination" if destination else "Workflow source" if workflow else "Selected artifact"
            if destination:
                action = "Choose new destination…"
                help_text = "Choose a path for a new proposal. Selection creates no file and sends nothing."
            elif workflow:
                action = "Select source file…"
                help_text = "Choose the saved file this task will work on. Optional context and attachments are separate."
            else:
                action = "Select artifact…"
                help_text = "Select an explicit artifact for this question. Selection sends nothing."
            clear_action = "Clear destination" if destination else "Remove source"
            clear_help = ("Clear the path selected for the proposal." if destination else
                          "Remove the source selected for this request.")
            for button, label, guidance in (
                (self.workflow_picker, action, help_text),
                (self.settings_workflow_picker, action, help_text),
                (self.remove_source_button, clear_action, clear_help + " Prepare again after changing the selection."),
            ):
                button.setText(label)
                button.setToolTip(guidance)
                button.setAccessibleName(label)
                button.setAccessibleDescription(guidance)
                button.setProperty("assistant_tooltip", guidance)
            self.target.setPlaceholderText(f"{role} (absolute path)")
            self.target.setAccessibleName(role)
            target_label = f"{role} · none selected"
            if path:
                selected = Path(path)
                target_label = f"{role} · {selected.name or path}"
                if selected.parent.name:
                    target_label += f" · in {selected.parent.name}"
            if workflow and not destination:
                target_label += ". Optional context and attachments are separate."
            self.settings_workflow_target.setText(target_label)
            self.settings_workflow_target.setToolTip(path)
            self.settings_form.setRowVisible(self.settings_workflow_target, bool(path) or workflow)
            self.workflow_controls.setVisible(bool(path) or workflow)
            self.settings_form.setRowVisible(
                self.current_button, not destination and current_artifact is not None and bool(current_artifact()))
            self.remove_source_button.setVisible(bool(path))
            self.family_controls.setVisible(model_source)
            self.family_label.setText(
                "Model family" if model_source else "Prompt family")
            self.family.setToolTip("Choose modelspec_linear or modelspec_nonlinear explicitly for a selected model source. Remove source to ask a general question.")
            self.workflow_controls.setMinimumHeight(self.workflow_controls.minimumSizeHint().height())
            self.target.setToolTip(path)

        def refresh_workflow_format(self, *_):
            from core.llm.workflows import workflow_output_format

            intent = c.Intent(self.intent.currentData())
            workflow = intent is not c.Intent.QUESTION
            output = (workflow_output_format(intent, c.OutputMode(self.workflow_format.currentData()))
                      if workflow else c.TEXT_OUTPUT_FORMAT)
            self.settings_form.setRowVisible(self.workflow_format, workflow)
            self.workflow_format_details.setText(response_format_text(output) if workflow else
                                                 f"Response format · {response_format_text(output)}")

        def remove_selected_source(self):
            destination = self.intent.currentData() == c.Intent.CREATE
            self._bound_selection = None
            self.target.clear()
            self.refresh_source_controls()
            self.status.setText(("Destination cleared." if destination else "Selected source removed from this request.")
                                + " Memory and attachments remain selected; prepare again.")
            self.question.setFocus()

        def focus_model_family(self):
            self.navigate(0)
            self.refresh_source_controls()
            self.workflow_controls.show()
            self.family_controls.show()
            self.workflow_controls.setMinimumHeight(self.workflow_controls.minimumSizeHint().height())
            self.family.setFocus()
            self.family.showPopup()

        def review_blocked_memory(self, *, edit=True):
            key = self._blocking_memory_id
            if not key:
                self.show_memory()
                return
            self.show_memory()
            dialog = self.memory_dialog
            dialog.filter.clear()
            index = next((i for i, row in enumerate(dialog.inventory.rows) if row.record_id == key), None)
            if index is None:
                return
            dialog.records.setCurrentRow(index)
            if edit:
                dialog.run(dialog.edit_head)

        def recover_memory_mode(self, mode):
            key = self._blocking_memory_id
            state, _ = self._memory_owner.snapshot()
            if key not in dict(state.heads) or key not in self._memory_required:
                self.invalidate()
                return
            self.review_blocked_memory(edit=False)
            self.memory_dialog.request_changed(mode)  # Existing sole mode-changing path.
            self.memory_dialog.close()
            self.notice.setText("Memory changed to " + mode + ". " +
                ("Invalid Optional memory will be omitted; review it to reuse it. " if mode == 'Optional' else
                 "Excluded as memory; original text may still occur in previous messages or History. ") +
                "Prepare again or Send when ready.")
            self.notice.show()

        def show_request_recovery(self, code):
            self.blocker_controls.hide()
            self._blocking_memory_id = None
            required = code.startswith('required_memory_invalid:')
            changed = code == 'memory_live_state_changed'
            family = code.split(';', 1)[0] in ('explicit_model_family_required', 'target_prompt_family_mismatch')
            if not (required or changed or family):
                return
            for button in (self.review_memory_button, self.optional_memory_button, self.exclude_memory_button):
                button.setVisible(required or changed)
            self.choose_family_button.setVisible(family)
            self.retry_prepare_button.show()
            if required:
                reason, _, encoded_id = code.partition(';memory_id=')
                try:
                    key = json.loads(encoded_id)
                except (ValueError, TypeError):
                    key = None
                state, _ = self._memory_owner.snapshot()
                row = state.head(key) if type(key) is str and key in dict(state.heads) else None
                self._blocking_memory_id = key if row is not None and key in self._memory_required else None
                descriptions = {
                    'memory_unsupported_statement': 'The paraphrase has not been confirmed as supported by its original. Review original and statement; approval alone does not confirm fidelity.',
                    'memory_withdrawn': 'This revision was withdrawn. Review a new revision before reuse.',
                    'memory_conflict': 'This record conflicts with another current record. Review the conflict before reuse.',
                    'memory_stale_dependency': 'A required dependency changed or is no longer eligible. Review its original and dependencies.',
                    'memory_source_not_currently_selected': 'The original source is no longer among the selected attachments. Select the original source again or review this memory.',
                }
                cause = reason.partition(':')[2]
                message = descriptions.get(cause, 'This memory is no longer eligible. Review its original, revision and scientific details.')
                name = 'Selected Required memory' if row is None else f'Required memory {key}: {row.content.statement[:100]}'
                self.notice.setText(name + '\n' + message + '\nReview memory, make it Optional, or Exclude it for this request.')
            elif changed:
                self.notice.setText('Scientific memory changed since this request was captured. Review memory and prepare again.')
            else:
                self.notice.setText('Selected source: ' + Path(self.target.text()).name + '\nChoose its matching family above, or Remove source for a general question. No family is inferred.')
                self.refresh_source_controls()
                self.family_controls.show()
                self.workflow_controls.setMinimumHeight(self.workflow_controls.minimumSizeHint().height())
            self.optional_memory_button.setVisible(self._blocking_memory_id is not None)
            self.exclude_memory_button.setVisible(self._blocking_memory_id is not None)
            self._memory_diagnostic = ('Required memory needs review or an explicit mode change' if required else
                'Memory changed; review and prepare again' if changed else 'Choose model family or remove selected source')
            self.status.setText('Request blocked. Resolve the selected input, then prepare again.')
            self.update_memory_presentation()
            self.blocker_controls.show()

        def use_current_artifact(self):
            path = current_artifact() if current_artifact is not None else None
            if path:
                self.target.setText(str(path))
                self._bound_selection = str(path)
                self.status.setText("Source selected for this request. Choose Task and write your question, then Send.")
            else:
                self.status.setText("Select or open an artifact in the Workbench first.")

        def selection_is_current(self):
            return self._bound_selection is None or str(current_artifact() or "") == self._bound_selection

        def invalidate(self, *_):
            self.invalidate_reduced_compaction()
            self._continuity_resume = False
            self._continuity_budget = None
            if hasattr(self, 'blocker_controls'):
                self.blocker_controls.hide()
                self._blocking_memory_id = None
            if hasattr(self, "workflow_target_recovery") and not self.workflow_target_recovery.isHidden():
                self.workflow_target_recovery.hide()
                self.notice.hide()
            self.close_effective_context()
            self._memory_state = "Expired—prepare again" if self._context_view is not None else "Not prepared"
            self._context_view = None
            self._memory_diagnostic = ""
            if self._conversation_notice and self.notice.text() == self._conversation_notice:
                self.notice.hide()
            self._conversation_notice = ""
            if self._active_inputs is not None:
                self._recoverable_draft = self._active_inputs.question
                self.restore_draft_button.show()
                self.show_error("request_invalidated")
                self.reset_conversation_context()
            self._active_inputs = None
            self._active_user_id = None
            self.clear_consent()
            self.shutdown()
            self._automatic_send = False
            self._public_generation_send = False
            self.cancel_continuity()
            if self._current_preview_heading is not None:
                self._current_preview_heading.setText("Previous preview — expired")
                self._current_preview_heading = None
            self.prepared = self.previous = self.stage_outcome = None
            self._prepared_context_body = ""
            if hasattr(self, "sources_page"):
                self.sources_page.clear_prepared()
            if hasattr(self, "egress"):
                self.egress.setChecked(False)
                self.egress.setEnabled(False)
                self.send_button.setEnabled(False)
                self.prepare_button.setEnabled(True)
                self.preview.clear()
                self.compact_summary.clear()
                self.review_summary.setText("Prepare a request to review its sources, destinations and response allowance.")
                if hasattr(self, "context_preview"):
                    self.context_preview.clear()
                self.status.setText("Inputs changed. Prepare and review again.")
                self.update_output_summary()
                self.normal_send_button.setEnabled(True)
                self.update_question_send_label()
                if hasattr(self, "page_title"):
                    self.update_secondary_actions()
            self.update_memory_presentation()

        def draft_changed(self):
            # After dispatch this editor owns the NEXT draft, not the frozen request.
            if self._active_inputs is None:
                self.invalidate()

        def restore_draft(self):
            if self.question.toPlainText():
                self.notice.setText("Your new draft is preserved. Clear it deliberately before restoring the previous question.")
                self.notice.show()
                return
            self.question.setPlainText(self._recoverable_draft)
            self.restore_draft_button.hide()

        @property
        def _context_rejection(self):
            return bool(self._attachment_rejections or WorkbenchAssistance.attachment_collection_diagnostic(self._attachments, self.budget_policy()))

        def dismiss_context_rejection(self):
            """Explicit omission of named selections, including any stale snapshot."""
            if not self.local_action_allowed() or not self._context_rejection:
                return
            if not self._attachment_rejections:
                self.remove_attachment()
                return
            rejected = tuple(self._attachment_rejections.values())
            chosen = rejected[0]
            if len(rejected) > 1:
                labels = [f"{item.selection.selected_path} · {item.selection.start}:{item.selection.end or 'end'}"
                          for item in rejected]
                label, ok = QInputDialog.getItem(self, "Continue without a source",
                    "Choose the rejected selection to omit. Other rejections still block Send.", labels, editable=False)
                if not ok:
                    return
                chosen = rejected[labels.index(label)]
            identity = chosen.selection.identity
            self._attachment_rejections.pop(identity)
            self._attachments = tuple(item for item in self._attachments if item.selection.identity != identity)
            self.invalidate()
            self.add_card("Attachment omitted explicitly", (("Selection", chosen.selection.selected_path +
                f"; chars={chosen.selection.start}:{chosen.selection.end}"),))
            self.update_context_status()
            self.refresh_attachment_rejections()

        def refresh_attachment_rejections(self):
            # The actionable source notice already explains why Send is blocked.
            self.status.setVisible(self.tabs.currentIndex() != 0 or not self._context_rejection)
            self.dismiss_context_button.setVisible(self._context_rejection)
            if not self._context_rejection:
                self.show_conversation_notice()
                return
            if not self._attachment_rejections:
                self.dismiss_context_button.setText("Remove an attachment…")
                self.notice.setText(self.attachment_error_text(
                    WorkbenchAssistance.attachment_collection_diagnostic(self._attachments, self.budget_policy())))
                self.notice.show()
                return
            self.dismiss_context_button.setText("Continue without rejected attachment")
            rejected = tuple(self._attachment_rejections.values())
            item = rejected[0]
            name = Path(item.selection.selected_path).name
            name = name if len(name) <= 45 else name[:42] + "…"
            message = self.attachment_error_text(item.diagnostic)
            prefix = f"{len(rejected)} sources need attention. " if len(rejected) > 1 else ""
            self.notice.setText(prefix + name + " not included. " + message)
            self.notice.setToolTip("\n".join(f"{item.selection.selected_path}: {self.attachment_error_text(item.diagnostic)}"
                                           for item in rejected))
            self.notice.show()

        @staticmethod
        def attachment_error_text(code):
            reasons = {
                "attachment_selection_limit": "Selection exceeds the file limit. Choose Excerpt or continue without it.",
                "attachment_file_size_limit": "File exceeds 512,000 bytes. Attach a smaller explicit text source.",
                "attachment_collection_size_limit": "Files exceed 2,000,000 raw bytes. Remove a file or select a smaller source.",
                "attachment_invalid_utf8": "Invalid UTF-8. Save and select a separate UTF-8 copy.",
                "attachment_sensitive_content": "Text or path resembles a credential. Review it and select a safe excerpt.",
                "binary_attachment_rejected": "Binary control bytes found. Select an inert UTF-8 text source.",
                "unsupported_attachment_use_inert_utf8_text": "Unsupported file type. Select a supported UTF-8 text source.",
                "invalid_explicit_attachment_range": "Range is outside the file. Choose a valid character excerpt.",
                "attachment_changed_select_again": "File changed. Attach it again to use the current content.",
            }
            values = dict(part.split("=", 1) for part in code.split(";")[1:] if "=" in part)
            measured = (f" {int(values['actual']):,} characters; limit {int(values['limit']):,}."
                if values.get("actual", "").isdigit() and values.get("limit", "").isdigit() else "")
            if code.split(";", 1)[0] == "attachment_selection_limit" and measured:
                return (f"{int(values['actual']):,} characters; limit {int(values['limit']):,}. "
                    "Choose Excerpt or continue without it.")
            return reasons.get(code.split(";", 1)[0], "Missing or unreadable source. Select its resolved path again.") + measured

        def show_error(self, code):
            messages = {
                "credential_missing": "This profile has no available credential. Configure its credential reference in provider settings, then try again.",
                "provider_sdk_unavailable": "This provider integration is not installed in the current environment. Select an available profile.",
                "connection_unavailable": "Cannot reach the configured server. Check that it is running and reachable, or select another profile.",
                "provider_configuration_invalid": "The provider rejected the model or configuration. Refresh its model list or check the selected model and account.",
                "invalid_model_identifier": "Enter a model identifier or choose one from Refresh. Spaces, URLs and credentials are not model identifiers.",
                "authentication_or_permission": "The provider rejected access. Check the selected account and credential; your draft is preserved.",
                "empty_generation_response": "The provider returned no usable answer. Nothing was accepted as a successful answer.",
                "empty_cached_generation_response": "The saved cache entry contains no usable answer. No provider was contacted. Review cache management before trying again.",
                "explicit_context_budget_exceeded": "Selected context exceeds its per-item, item-count or total selection limit. Local reading and model capacity have separate limits. Choose a smaller explicit excerpt; nothing was sent. Conversation compaction cannot shrink selected documents. Budget details lists the selection limits; Audit retains exact measurements.",
                "continuity_mandatory_context_exceeds_budget": "Mandatory documents, instructions and output allowance exceed the effective budget even without conversation history. Reduce explicit document selections or output allowance, or choose a route with more capacity. Compact now cannot recover this space; nothing was sent.",
                "selected_artifact_unavailable_or_unreadable": "The selected source is missing or unreadable. Select it again; nothing was sent.",
                "selected_sources_must_be_consulted": "Open Sources and consult every checked source before preparing. Checking a name grants no transmission permission.",
                "selected_sources_changed_consult_again": "Saved Sources changed since consultation. Consult them again, then prepare and review the new content.",
                "advanced_user_owned_target_required": "To propose Python/notebook changes, select Advanced mode and confirm source ownership in Settings. For read-only discussion, choose Explain or Review. Nothing was sent or changed.",
                "explicit_model_family_required": "Select the linear or nonlinear model family in Settings for this .modelspec workflow, then Send again. Ordinary attachments do not require a family selection.",
                "generated_artifact_redirect_to_source": "This is a generated artifact. Select its authoritative declaration for this workflow; use Question with an inert attachment for read-only discussion.",
                "request_invalidated": "The active request was cancelled or invalidated. Its late answer will not be applied. The question remains recoverable.",
                "delivery_failed": "The answer could not be displayed normally. Open Last result details in Audit to recover the result.",
                "incomplete_generation_response": "The provider did not finish within its response conditions. No successful answer was saved. Audit contains the reason and available usage; any larger budget requires a new explicit request.",
                "complete_route_capacity_required": "This evidence operation requires an established generation window for every fallback. Declare it in Advanced settings or use ordinary attachments; nothing was sent.",
                "mandatory_prompt_and_output_exceed_model_budget": "The complete selected sources and output allowance exceed a route's budget. Choose a smaller explicit selection or output ceiling; nothing was truncated or sent.",
                "auto_output_below_floor": "Too little capacity remains for Auto output. Review the input selection and each route's declared window; nothing was sent.",
                "canonical_serialized_request_limit": "The complete serialized request exceeds the 1 MiB allocation guard. Reduce the explicit selection; nothing was split or sent.",
                "compaction_original_unavailable": "An original for this derived History is unavailable or its RAM conversation was closed. Inspect or recreate the compaction; nothing was sent.",
                "compaction_original_stale": "An original for this derived History changed. Review the current originals and create a new compaction; nothing was sent.",
                "compaction_user_review_required": "Review the exact derived History content and omissions before selecting it. Send consent is separate.",
                "continuity_covered_turn_changed_or_deleted": "Messages covered by the accumulated summary changed or were deleted. Inspect Context status, discard the stale summary and compact again. Originals and your question are preserved.",
                "continuity_duplicates_explicit_history": "An explicit History selection overlaps the accumulated summary. Remove that selection or discard the summary in Context status before preparing.",
                "complete_prompt_exceeds_input_budget": "The complete composed input exceeds the selected application resource limit, including instructions and escaped metadata. Choose smaller explicit excerpts or review the document preset; nothing was sent.",
                "supplied_context_budget_or_identity": "The selected evidence and other explicit context exceed capacity or have duplicate identities. Review your selections before sending.",
                "model_remote_egress_disabled": "Model remote egress disabled. Review the model profile and USER / PROJECT policies before sending.",
                "capacity_declaration_route_mismatch": "A session capacity declaration belongs to a previous model or destination. Review or remove it in Advanced settings, then Send again; nothing was sent.",
                "selected_artifact_exceeds_context_budget": "The selected source exceeds the selected file limit. Choose Full files or an explicit excerpt; nothing was sent.",
                "reasoning_effort_unavailable": "The requested effort is not supported by every configured route. Review the capability explanation in Settings; no parameter was silently removed.",
                "reasoning_effort_sampling_conflict": "The requested reasoning behavior conflicts with temperature or top-p. Review the effective settings before preparing again.",
                "structured_output_route_unqualified": "The selected route or a fallback is unqualified for this format. Choose a qualified route or select Prompt-only JSON under Response format in Settings.",
                "structured_output_adapter_unsupported": "The selected provider or a fallback has no native format integration. Choose a qualified route or select Prompt-only JSON under Response format in Settings.",
                "structured_output_transport_unverified": "The transport could not be verified. Review the integration or select Prompt-only JSON under Response format in Settings.",
                "structured_output_route_restricted": "The selected route or a fallback restricts native response formats. Review the profile before preparing again.",
                "structured_output_stop_sequences_incompatible": "Provider JSON formats in this workflow require omitted stop sequences. Review the profile before preparing again.",
                "structured_schema_not_supported": "The provider schema uses unsupported features. Choose a supported response format in Settings and prepare again.",
                "provider_invalid_response": "The provider returned an invalid response. Open Review / Audit for the diagnostic.",
                "provider_refusal": "The provider declined the request. No workflow candidate was created.",
            }
            key = code.split(";", 1)[0]
            if key.startswith("research_"):
                from .assistant_research import research_message
                messages[key] = research_message(key)
            self.workflow_target_recovery.hide()
            if key == "explicit_workflow_target_required":
                intent = c.Intent(self.intent.currentData())
                if intent is c.Intent.CREATE:
                    message = "Choose a new destination for this proposal."
                elif intent is c.Intent.EXPLAIN:
                    message = "Select a source file to explain. Optional context does not select the workflow source."
                else:
                    message = "Select an existing source file for this task. Optional context does not select the workflow source."
                self.status.setText("Preparation blocked. Nothing was sent.")
                self.workflow_target_recovery.setText(self.workflow_picker.text())
                self.workflow_target_recovery.show()
            elif "attachment" in key:
                values = dict(part.split("=", 1) for part in code.split(";")[1:] if "=" in part)
                for item in self._attachments:
                    if item.selection.identity == values.get("selection"):
                        self._attachment_rejections[item.selection.identity] = AttachmentRejection(item.selection, code)
                message = "File not included. " + self.attachment_error_text(code)
                self.status.setText("Attachment needs attention; nothing sent.")
            elif key.startswith("model_listing_"):
                from .assistant_guidance import model_listing_feedback
                message = model_listing_feedback(key)
                self.listing_status.setText(message)
                self.listing_status.show()
                self.listing_manage.show()
                self.listing_feedback.show()
            else:
                message = messages.get(key, "Request stopped. Check the selected inputs and provider configuration; no successful answer was delivered. Open Review / Audit for technical details.")
            self.notice.setText(message)
            self.notice.show()
            self.show_request_recovery(code)
            self.show_context_recovery(code, primary=True)
            identity = self.prepared.preview.request.request_id if self.prepared else "preparation"
            self.notice.setProperty("request_id", identity)
            self.add_card("Request stopped", (("Request / diagnostic", f"{identity}\n{code}"),))
            if self._context_rejection:
                self.refresh_attachment_rejections()

        def clear_consent(self):
            if self._consent_prepared is not None and self._job is None:
                self.show_activity("")
            self._consent_prepared = None
            if hasattr(self, "consent"):
                self.consent.hide()
                self.consent_escape.setEnabled(False)
            if hasattr(self, "generation_offer"):
                self.generation_offer.hide()

        def show_exact_preview(self):
            self.navigate(2)
            self.audit_details.setCurrentWidget(self.preview)

        def decline_remote(self):
            if self._consent_prepared is not None:
                self.cancel()
                self.status.setText("Remote permission declined. Your question is preserved.")
                self.notice.setText("Remote request not sent. Your question is still available.")
                self.notice.show()

        def accept_remote(self):
            prepared = self._consent_prepared
            if prepared is None or self.prepared is not prepared or self._job is not None:
                return
            self.clear_consent()
            self.egress.setChecked(True)
            self.send()

        def release_job(self, job):
            """Detach only the worker whose result was consumed or cancelled."""
            if self._job is not job:
                return
            generation_job = getattr(self, "_generation_job", None)
            if generation_job is not None and generation_job[0] is job:
                _, owner, permit = generation_job
                owner.finish(permit)
                self._generation_job = None
            if hasattr(self, "timer"):
                self.timer.stop()
            if hasattr(self, "activity_timer"):
                self.activity_timer.stop()
                self.show_activity("")
            self._job = self._lifetime["job"] = None
            self._job_kind = ""
            self._job_conversation = None
            self._delivery = None
            self.setProperty("execution_active", False)

        def shutdown(self):
            if getattr(self, "a1_dialog", None) is not None:
                self.a1_dialog.cancel_turn()
            job = self._job
            if self._job_kind == "research":
                self.research_page.detached()
            self.release_job(job)
            if job is not None:
                job.cancel()

        def closeEvent(self, event):  # noqa: N802
            self.shutdown()
            if hasattr(self, "research_page"):
                self.research_page.reset()
            self.cancel_continuity()
            self.revoke_all_continuity_permissions()
            self.revoke_all_generation_permissions()
            super().closeEvent(event)

        def cancel(self):
            page = getattr(self, "workspace_agent_page", None)
            if page is not None:
                page.cancel()
            self.invalidate()
            if hasattr(self, "research_page"):
                self.research_page.clear_preview()
            self.cancel_continuity()
            self.session.cancel_render()
            self._history_selection = ()
            self._compaction_selection = ()
            self.update_context_status()
            self.refresh_privacy_display()
            self.status.setText("Cancelled. Late results discarded; a new preview is required.")

        def backend(self):
            scope = self.project.text().strip() or None
            if scope != self._scope:
                if scope is not None and not Path(scope).is_absolute():
                    raise ValueError("absolute project required")
                self.adapter = WorkbenchAssistance(factory(None if scope is None else Path(scope)))
                self._scope = scope
            self.adapter.memory_owner = self._memory_owner
            self.adapter.history_owner = self._session_history_owner
            return self.adapter

        def memory_origins(self):
            return memory.OriginView(self.conversation, WorkbenchAssistance.memory_sources(self._attachments))

        def reset_memory(self):
            if hasattr(self, 'blocker_controls'):
                self.blocker_controls.hide()
                self._blocking_memory_id = None
                self.notice.clear()
            if self.memory_dialog is not None:
                dialog = self.memory_dialog
                dialog.close()
                dialog.inventory.set_rows(())
                dialog.inventory.selected_key = None
                # Disposal is terminal for this view. Keep signals blocked
                # through deferred Qt child/model destruction as well.
                for control in (dialog.origins, dialog.page_start, dialog.original, dialog.records):
                    control.blockSignals(True)
                dialog.origin_text = ""
                dialog.original.set_original("")
                dialog.origins.clear()
                dialog._inspected_revision = None
                dialog._draft_display_identity = None
                dialog._loaded_statement_display = ''
                dialog._loaded_relations_display = ''
                dialog._loaded_qualifier_text = {}
                dialog._projection_identity = None
                dialog._projection_view = dialog._projection_prepared_ref = None
                dialog._origin_inventory_identity = None
                with QSignalBlocker(dialog.filter):
                    dialog.filter.clear()
                dialog.deleteLater()
                self.memory_dialog = None
            self.close_effective_context()
            self._memory_owner.reset(self.memory_origins(), owner_epoch=uuid4().hex)
            self._memory_required, self._memory_excluded, self._memory_optional = (), (), True
            self._context_view = self._last_context_view = None
            self._memory_state, self._memory_diagnostic = "Not prepared", ""
            self.update_memory_presentation()

        def sync_memory_origins(self):
            state, current = self._memory_owner.snapshot()
            sources = WorkbenchAssistance.memory_sources(self._attachments)
            if current.conversation is self.conversation and current.sources == sources:
                return  # Same immutable originals; keep their validated revision cache.
            view = memory.OriginView(self.conversation, sources)
            if (state.conversation_id, state.project) != (view.conversation.conversation_id, view.conversation.project):
                if state.heads:
                    raise memory.MemoryError("memory_owner_scope_changed")
                self._memory_owner.reset(view, owner_epoch=uuid4().hex)
            else:
                self._memory_owner.update_origins(view)

        def memory_request(self):
            state, _ = self._memory_owner.snapshot()
            if not state.heads:
                return None
            self.sync_memory_origins()
            state, view = self._memory_owner.snapshot()
            return memory.MemoryRequest(state, view, self._memory_required, self._memory_excluded, self._memory_optional)

        def publish_memory(self, updated, previous, view):
            self._memory_owner.publish(updated, expected_revision=previous.revision, expected_origins=view.revision)
            ids = dict(updated.heads)
            self._memory_required = tuple(key for key in self._memory_required if key in ids)
            self._memory_excluded = tuple(key for key in self._memory_excluded if key in ids)
            self.invalidate()
            self.update_context_status()

        def show_memory(self):
            self.sync_memory_origins()
            if self.memory_dialog is None:
                dialog = MemoryDialog(self)
                self.memory_dialog = dialog
            else:
                self.memory_dialog.refresh()
            self.memory_dialog.show()
            self.memory_dialog.raise_()
            self.memory_dialog.activateWindow()
            self.memory_dialog.clamp_geometry()
            self.memory_dialog.filter.setFocus()

        def update_memory_presentation(self):
            if not hasattr(self, 'memory_button'):
                return
            from ..services.llm_assist_service import effective_context_view
            session, origins = self._memory_owner.snapshot()
            request = memory.MemoryRequest(session, origins, self._memory_required,
                self._memory_excluded, self._memory_optional)
            self.memory_button.setText(f"Memory: {len(session.heads)} · this session" if session.heads else "Memory: 0 · Add…")
            self.memory_button.setAccessibleName(self.memory_button.text())
            view = self._context_view or effective_context_view(request,
                state=self._memory_state, diagnostic=self._memory_diagnostic)
            if hasattr(self, 'context_summary_button'):
                from .assistant_guidance import context_overview
                short, detail = context_overview(self, view)
                self.context_summary_button.set_view(view, summary=short, details=detail)
                self.request_context_quick_summary.setText(self.request_context_overview())
                self.request_context_summary.setText(detail)
                self.context_summary.setText(detail)
            if self.memory_dialog is not None and self.memory_dialog.isVisible():
                self.memory_dialog.inventory.set_rows(view.items)

        def request_context_overview(self):
            lines = [f"Model · {self.model.currentText().strip() or 'Unavailable'}"]
            research = getattr(self, "research_page", None)
            attached = 0 if research is None else research.staged_source_count()
            sources = getattr(self, "sources_page", None)
            files = len(self._attachments) + bool(self.target.text().strip())
            if sources is not None:
                files += sources.counts()[0]
            lines.append(f"Selected context · {files} file selections · {attached} research sources"
                         + (f" · {len(self._scientific_results)} scientific results" if self._scientific_results else ""))
            if self.prepared is None:
                lines.append("Prepare a question to estimate context use.")
            else:
                context = self.prepared.preview.context
                omissions = sum(not item.startswith("memory_selection:") for item in context.omissions)
                if omissions:
                    lines.append(f"{omissions} context omissions · see Advanced for details.")
                lines.append(self.capacity_status.text())
                if self.prepared.preview.diagnostics:
                    lines.append("Preparation needs attention · see Review / Audit.")
                if any(route.runtime.locality is c.Locality.REMOTE for route in self.prepared.preview.routes):
                    lines.append("This request requires separate remote Send approval.")
            return "\n\n".join(lines)

        def show_effective_context(self):
            self.close_effective_context()
            self.update_memory_presentation()
            view = self.context_summary_button.view
            dialog = QDialog(self)
            self._effective_context_dialog = dialog
            dialog.setWindowTitle("Context beside Send · requested, prepared and authorized")
            box = QVBoxLayout(dialog)
            text = QPlainTextEdit()
            dialog.context_text = text
            text.setReadOnly(True)
            text.setAccessibleName('Exact prepared context summary; readable display, not source JSON')
            from .assistant_context import ordinary_context_summary
            lines = [view.state, ordinary_context_summary(view),
                "Approval permits conversational reuse; scientific validation remains unverified.",
                "Memory approval, source consultation and Send consent are separate.",
                "Transmission authorization: none granted by preparation or inspection. Authorization and actual dispatch/cache outcomes are recorded separately in Audit."]
            evidence = [view.state, view.summary, *view.details]
            for row in view.items:
                lines.extend((f"{row.kind}: {row.statement}", f"{row.requested} · {row.outcome}",
                    f"Approval: {row.approval}; disposition: {row.disposition}; coverage: {row.coverage}",
                    "Origins: " + "; ".join(origin if not origin.startswith("Source ") else
                        "Selected source span (see exact provenance in Audit)" for origin in row.origins)))
                evidence.extend((f"{row.kind}: {row.statement}",
                    f"{row.record_id} · revision {row.revision} · {row.requested} · {row.outcome}",
                    f"Coverage: {row.coverage}; reasons: {', '.join(row.reasons) or 'none reported'}", *row.origins))
            if self._last_context_view is not None:
                last = self._last_context_view
                lines.extend(('LAST AUTHORIZED REQUEST (separate from next draft)', last.summary,
                    'Authorization is recorded; inspect Audit for dispatch and cache evidence.'))
                evidence.extend(('LAST AUTHORIZED REQUEST (separate from next draft)', last.request_id,
                    last.preview_hash, last.summary, 'Authorization is recorded; generation dispatch is unknown here. See exact Audit/attempt/cache evidence.'))
            text.setPlainText('\n'.join(lines))
            box.addWidget(text)
            technical = QPlainTextEdit()
            dialog.audit_context_text = technical
            technical.setReadOnly(True)
            technical.setPlainText('\n'.join(evidence))
            technical.hide()
            technical_toggle = QCheckBox("Review / Audit: exact context identities and diagnostics")
            technical_toggle.toggled.connect(technical.setVisible)
            box.addWidget(technical_toggle)
            box.addWidget(technical)
            for label, callback in (("Inspect exact payload / Audit", self.show_exact_preview),
                    ("Prepare this request (no execution)", self.prepare_request),
                    ("Memory records…", self.show_memory), ("Budget and capabilities…", self.show_request_details)):
                button = QPushButton(label)
                button.setAutoDefault(False)
                button.clicked.connect(lambda checked=False, callback=callback: (dialog.close(), callback()))
                box.addWidget(button)
            close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            close.rejected.connect(dialog.close)
            box.addWidget(close)
            available = dialog.screen().availableGeometry()
            dialog.resize(min(720, available.width()), min(640, available.height()))
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.finished.connect(lambda *_: setattr(self, '_effective_context_dialog', None))
            dialog.show()

        def close_effective_context(self):
            dialog = getattr(self, '_effective_context_dialog', None)
            if dialog is not None:
                dialog.context_text.clear()
                dialog.audit_context_text.clear()
                dialog.close()
                self._effective_context_dialog = None

        def refresh_selections(self):
            try:
                adapter = self.backend()
                names = adapter.service.selections()
                for control, values in ((self.profile, names["profiles"]),
                                        (self.persona, names["personas"]), (self.family, names["families"])):
                    current = control.currentText()
                    control.blockSignals(True)
                    default = control.itemText(0)
                    control.clear()
                    control.addItems([default, *values])
                    if control.findText(current) >= 0:
                        control.setCurrentText(current)
                    control.blockSignals(False)
                locations = adapter.service.state.locations
                self.state_info.setPlainText(
                    f"User state: {locations.user}\nProject state: {locations.project}\n"
                    "Precedence: request > explicit project > user > shipped.\n"
                    "Privacy is intersected with user/project policy. No implicit writes.\n"
                    "Export/import contains references only, never credential values.\n"
                    "A missing profile/runtime is diagnosed; nothing is installed or started.")
            except Exception:
                self.status.setText("State/resources unavailable. Correct explicit scope or shared state.")
            if hasattr(self, "privacy_status"):
                self.refresh_privacy_display()

        def inputs(self):
            profile_id = self.profile.currentText() if self.profile.currentIndex() else None
            recipe = None
            windows = ()
            if self.rag.isChecked():
                windows = tuple(json.loads(self.windows.text()).items())
                recipe = EmbeddingRecipe(self.dimension.value(), self.document_prefix.text(),
                    self.query_prefix.text(), self.document_task.text() or None,
                    self.query_task.text() or None)
            question = self.question.toPlainText() if self._active_inputs is None else self._active_inputs.question
            return LlmQuestionInput(question, c.Mode(self.mode.currentText()),
                profile_id, self.persona.currentText() if self.persona.currentIndex() else None,
                self.custom.toPlainText(), Path(self.target.text()) if self.target.text() else None,
                (self.family.currentText() if self.family.currentIndex() else None)
                if self.target.text() or self.intent.currentData() != 'question' else None,
                self.context.toPlainText(), self.output.value() if self._output_override else None,
                tuple(Path(p.strip()) for p in self.sources.toPlainText().splitlines() if p.strip())
                if self.rag.isChecked() else (), self.rag.isChecked(), recipe, None,
                c.Intent(self.intent.currentData()), self.user_owned.isChecked(), windows,
                self._attachments, self._history_selection,
                None if self.effort.currentIndex() == 0 else self.effort.currentText(),
                self.budget_policy(), self.selected_model_id(), self.conversation,
                self.include_previous_action.isChecked(), self.memory_request(), *self.source_inputs(),
                self._compaction_selection, self._continuity_summary,
                None if self.intent.currentData() == "question" else c.OutputMode(self.workflow_format.currentData()),
                self.research_page.selection(), self._scientific_results)

        def update_research_badge(self, count):
            self.research_button.setText(f"Research ({count})" if count else "Research…")
            selected = f"{count} research excerpts selected for the next Question" if count else "No evidence selected"
            self.research_button.setAccessibleName("Open Internet research. " + selected + ".")
            if self.normal_send_button.text() in ("Send", "Send answer", "Send public question"):
                self.update_question_send_label()

        def update_question_send_label(self):
            selected = hasattr(self, "research_page") and self.research_page.has_selection()
            if selected:
                label = "Send answer"
            else:
                label = "Send public question" if self.can_label_public_send() else "Send"
            self.normal_send_button.setText(label)
            self.question.setPlaceholderText("Ask about the attached evidence…" if selected else "Ask a question…")

        def source_inputs(self):
            from core.llm.assistance import AssistanceError
            from core.llm.source_context import SourceContextSelection
            page = getattr(self, "sources_page", None)
            if page is None or not page.selections():
                return None, (), ()
            observations = {o.selection: o for o in page.observations}
            selected = tuple(observations.get(s) for s in page.selections())
            if any(o is None or o.fact is None for o in selected):
                raise AssistanceError("selected_sources_must_be_consulted")
            return page.discovery, selected, tuple(SourceContextSelection(o.fact, o.fact.content.fragments)
                                                   for o in selected)

        def update_source_context_notice(self):
            page = getattr(self, "sources_page", None)
            if page is None:
                return
            result_rows = self.scientific_result_rows()
            page.set_results(result_rows, editable=self.scientific_selection_editable())
            selected, read, prepared, _ = page.counts()
            self.source_context_bar.setVisible(bool(selected or result_rows))
            self.selected_sources_box.setVisible(bool(selected))
            current = self.selected_sources.currentData()
            with QSignalBlocker(self.selected_sources):
                self.selected_sources.clear()
                for selection in page.selections():
                    self.selected_sources.addItem(selection.logical_path + " · " + page.row_status(selection, True), selection)
                index = self.selected_sources.findData(current)
                if index >= 0:
                    self.selected_sources.setCurrentIndex(index)
            self.source_context_label.setText(f"Sources: {selected} selected · {read} read locally · {prepared} in Preview. Separate from Memory.")
            if result_rows:
                self.source_context_label.setText(
                    f"Scientific results: {len(result_rows)} selected · {sum(row[3] for row in result_rows)} in Preview."
                    + (f" Project sources: {selected} selected." if selected else ""))
            self.source_preview_button.setText("Context Preview" if result_rows else
                "Exact Preview" if self.prepared is not None else "Review sources")
            self.source_preview_button.setEnabled(self._job is None)

        def remove_context_source(self):
            selection = self.selected_sources.currentData()
            if selection is None:
                self.status.setText("No selected Source to remove. Choose Sources to select saved files.")
                return
            self.sources_page.deselect(selection)
            self.status.setText("Source removed from this question. Preview and consent expired; prepare again. Local reading evidence remains available.")
            (self.selected_sources if self.selected_sources.count() else self.question).setFocus()

        def review_sources_in_question(self):
            if not self.sources_page.ready_for_review():
                self.sources_page.request_review()
                return
            self.navigate(0)
            self.question.setFocus()
            self.status.setText("Sources read locally. Write your question, then choose Review / Preview. Reading does not add Memory or authorize Send.")

        def review_sources_preview(self):
            if self.scientific_result_rows():
                self.navigate(self.tabs.indexOf(self.prepared_context_page))
                return
            if not self.sources_page.ready_for_review() or self._job is not None:
                self.status.setText("Read checked Sources locally before reviewing. No request was sent." if self._job is None else "Wait for the current operation or cancel it before preparing another Preview.")
                return
            if self.prepared is None:
                if not self.question.toPlainText().strip():
                    self.question.setFocus()
                    self.status.setText("Write your question before reviewing its Preview. Nothing sent.")
                    return
                self._automatic_send = False
                self.prepare_request()
            self.show_exact_preview()

        def budget_policy(self):
            return c.BudgetPolicy(expanded_selection=self.selection_envelope.currentIndex() >= 1,
                output_mode="auto" if self.output_mode.currentIndex() == 1 else "manual",
                declarations=self._capacity_declarations, allow_unverified_capacity=True,
                documents=c.DocumentResourcePolicy() if self.selection_envelope.currentIndex() == 2 else None)

        def select_output_preset(self, index):
            self._output_override = index != 5
            if index == 5:
                self.apply_profile_output()
                return
            if index < 4:
                self.output.setValue((800, 2048, 4096, 8192)[index])
            self.output.setVisible(index == 4)
            self.output_custom_label.setVisible(index == 4)
            self.update_output_summary()
            if index == 4:
                self.output.setFocus()

        def output_ceiling_changed(self, value):
            self._output_override = True
            values = (800, 2048, 4096, 8192)
            index = values.index(value) if value in values and self.output_preset.currentIndex() != 4 else 4
            with QSignalBlocker(self.output_preset):
                self.output_preset.setCurrentIndex(index)
            self.output.setVisible(index == 4)
            self.output_custom_label.setVisible(index == 4)
            self.update_output_summary()

        def apply_profile_output(self):
            try:
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                profile, _ = self.backend().service.state.selected_profile(identity)
                default = (800 if profile.parameters is None or profile.parameters.max_output_tokens is None
                    else profile.parameters.max_output_tokens)
            except Exception:
                default = 800
            self.output_preset.setItemText(5, f"Profile default · {default:,}")
            if not self._output_override:
                with QSignalBlocker(self.output):
                    self.output.setValue(default)
                with QSignalBlocker(self.output_preset):
                    self.output_preset.setCurrentIndex(5)
                self.output.hide()
                self.output_custom_label.hide()
            self.update_output_summary()

        def update_output_summary(self):
            if not hasattr(self, "output_summary"):
                return
            from core.llm.context import PRODUCT_OUTPUT_LIMIT
            assessment = None if self.prepared is None else self.prepared.preview.budget_assessment
            selected = self.output.value() if assessment is None else assessment.output_ceiling
            effective = (f"Prepared effective maximum: {assessment.effective_output_tokens:,}. " if assessment else
                "Effective budget determined by preparation. ")
            source = 'Conversation override' if self._output_override else 'Profile default'
            summary = f"{source}: {selected:,} total output tokens. " + effective
            self.output_summary.setText(f"{selected:,} → {assessment.effective_output_tokens:,}" if assessment else
                f"{selected:,} {'request' if self._output_override else 'profile'}")
            self.output_summary.setToolTip(summary + f"Application ceiling: {PRODUCT_OUTPUT_LIMIT:,}. Includes reasoning where counted; visible answer length is not guaranteed. "
                "Route limits/headroom and Automatic length can reduce the budget. Unknown route capacity is not a verified limit. "
                "Budget details / Exact Preview show the prepared route restrictions. An incomplete result is not accepted or retried automatically.")
            self.output_summary.setAccessibleDescription(summary)

        def declare_capacity(self):
            from core.llm.profiles import with_session_model
            from core.llm.providers.base import effective_capabilities

            if self.secondary_busy():
                self.status.setText("Finish or cancel the current request before declaring capacity.")
                return
            try:
                adapter = self.backend()
                profile, _ = adapter.model_choices(self.profile.currentText() if self.profile.currentIndex() else None)
                profile = with_session_model(profile, self.selected_model_id())
                caps = tuple(item for route in (profile.generation, *profile.fallback_routes)
                    if route is not None and route.operation is c.Operation.GENERATION
                    for item in effective_capabilities(route, adapter.service.config))
                if not caps:
                    raise ValueError("generation_route_required")
                dialog = QDialog(self)
                dialog.setWindowTitle("Session capacity declarations — not runtime verification")
                form = QFormLayout(dialog)
                form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
                explanation = QLabel("Enter each route's active window in token-budget units. Zero removes its declaration. "
                    "A declaration cannot override a smaller documented restriction or configure the server.")
                explanation.setWordWrap(True)
                form.addRow(explanation)
                rows = []
                for cap in caps:
                    spin = QSpinBox()
                    spin.setRange(0, 2_000_000_000)
                    spin.setSpecialValueText("No declaration")
                    previous = next((d for d in self._capacity_declarations if
                        (d.route_hash, d.endpoint, d.api_flavor) == (c.contract_hash(cap.route), cap.endpoint, cap.api_flavor)), None)
                    spin.setValue(0 if previous is None else previous.context_window)
                    label = QLabel(cap.route.model.requested + " · " + cap.endpoint + " · " + cap.api_flavor)
                    label.setWordWrap(True)
                    label.setTextFormat(Qt.TextFormat.PlainText)
                    form.addRow(label, spin)
                    rows.append((cap, spin))
                buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
                buttons.accepted.connect(dialog.accept)
                buttons.rejected.connect(dialog.reject)
                form.addRow(buttons)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self._capacity_declarations = tuple(c.CapacityDeclaration(c.contract_hash(cap.route),
                        cap.endpoint, cap.api_flavor, spin.value()) for cap, spin in rows if spin.value())
                    self.invalidate()
                    self.refresh_capability_controls()
                dialog.deleteLater()
            except (ValueError, RuntimeError):
                self.status.setText("Generation route unavailable; capacity was not changed.")

        def start_job(self, kind, operation, delivery=None, *, activity=None):
            if self._job is not None or self.workspace_agent_busy():
                raise RuntimeError("Assistant operation already active")
            self._job_kind = kind
            self._job_conversation = (self.conversation.conversation_id, self.conversation.project)
            self._delivery = delivery
            self._job = self._lifetime["job"] = LlmExecutionWorker(operation)
            self.setProperty("execution_active", True)
            self.send_button.setEnabled(False)
            self._job.start()
            self.timer.start()
            stage = activity or {
                "prepare": "Preparing conversation context…",
                "continuity_prepare": "Preparing conversation context…",
                "continuity_permission": "Preparing compaction permission locally…",
                "continuity_loss_prepare": "Preparing a reduced-fidelity proposal locally…",
                "continuity_loss_pins": "Preparing protected quotations locally…",
                "continuity_generate": "Checking prepared compaction before provider dispatch…",
            }.get(kind)
            if stage:
                self.show_activity(stage)
            else:
                self._started = time.monotonic()
                self.activity_timer.start()
                self.update_activity()
            self.update_secondary_actions()
            self.update_memory_presentation()

        def prepare_request(self):
            if self._job is not None or getattr(self, "continuity_consent_dialog", None) is not None:
                return
            if self._context_rejection:
                self._automatic_send = False
                self.notice.show()
                return
            if self.intent.currentData() != c.Intent.QUESTION and not self.target.text():
                self.invalidate()
                self.show_error("explicit_workflow_target_required")
                return
            try:
                inputs, adapter = self.inputs(), self.backend()
                if inputs.research is not None:
                    self.notice.hide()
                previous, outcome = self.previous, self.stage_outcome
                continuity_update = inputs.continuity if self._continuity_resume else None
                self._continuity_resume = False
                self.prepared = None
                self._prepared_context_body = ""
                self._continuity_budget = None
                self.sources_page.clear_prepared()
                self.egress.setChecked(False)
                self.egress.setEnabled(False)
                self.preview.clear()
                def prepare(token):
                    from .assistant_prepared_context import prepared_context_text

                    value = adapter.prepare(inputs, previous=previous, outcome=outcome, cancellation=token,
                        **({} if continuity_update is None else {"continuity_update": continuity_update}))
                    saving = (adapter.service.state.history_policy(adapter.project)["enabled"]
                              and value.preview.request.profile.persistent_payloads)
                    return (value, adapter.preview_text(value), adapter.preview_summary(value), saving,
                            adapter.effective_context_view(inputs.memory, value), prepared_context_text(value))
                self.add_card("You · " + inputs.intent.value.replace("_", " "), (("Request", inputs.question),))
                self.start_job("prepare", prepare, activity="Resuming the pending request…" if continuity_update is not None else None)
                self._memory_state = "Preparing"
                self._context_view = None
                self.update_memory_presentation()
                self.status.setText("Preparing selected input; no provider activity.")
            except ResearchError as exc:
                self.invalidate()
                self.show_error(exc.code)
            except Exception:
                self.invalidate()
                self.status.setText("Invalid question/state/RAG configuration. Review explicit inputs.")
                self.show_error("invalid_preparation")

        def send(self, checked=False, *, generation_choice=None):
            if self.prepared is None or self._job is not None or self._context_rejection:
                self.status.setText("Prepare and review a current request first. Resolve rejected inputs before sending." if self._job is None else "An operation is active. Wait or cancel before sending again.")
                return
            generation_permission = None
            try:
                adapter, prepared = self.backend(), self.prepared
                if self.inputs() != prepared.inputs or not self.selection_is_current():
                    raise ValueError("changed inputs")
                authorization = adapter.service.authorize(prepared.shared, explicit_action=True,
                    remote_egress_confirmed=self.egress.isChecked() or generation_choice is not None)
                if generation_choice is not None:
                    generation_permission = self.begin_generation_permission(prepared, generation_choice)
                    self.present_generation_permission_use(prepared, generation_choice)
                self._last_context_view = self._context_view
                conversation, writes = self.conversation, self._history_writes
                user_id = self._active_user_id or str(uuid4())
                dispatch = {}
                if prepared.preview.action is c.Action.SEND and prepared.workflow is None:
                    if not hasattr(self, "_answer_dispatch_bridge"):
                        from .llm_execution_worker import create_dispatch_bridge
                        self._answer_dispatch_bridge = create_dispatch_bridge(self, self.record_answer_dispatch)
                    emit = self._answer_dispatch_bridge.notice.emit
                    request_id = prepared.preview.request.request_id
                    dispatch["on_dispatch"] = lambda route: emit(request_id)
                if generation_permission is not None:
                    dispatch["generation_permission"] = generation_permission
                def execute(token):
                    diagnostic = ""
                    saved = writes.revision
                    if saved is None and adapter.service.state.history_policy(adapter.project)["enabled"]:
                        try:
                            saved = writes.save(adapter.service.state, conversation,
                                profile_id=prepared.inputs.profile_id, cancellation=token)
                        except StateError as exc:
                            diagnostic = _history_failure_message(str(exc))
                        except Exception:
                            diagnostic = _history_failure_message("")
                    outcome = adapter.execute(prepared, authorization, cancellation=token, **dispatch)
                    rendered = None
                    updated = conversation
                    if hasattr(outcome, "result"):
                        result = outcome.result
                        # Actual provider text stays separate from immutable request context.
                        user = HistoryTurn(user_id, result.request_id, "user", prepared.inputs.question,
                            result.status.value, prepared.inputs.intent.value)
                        retained_answer = result.answer
                        if isinstance(outcome, WorkflowOutcome) and result.status is not c.CompletionStatus.COMPLETED:
                            retained_answer = "Workflow response rejected; inspect session Audit. Raw output is not retained in history."
                        assistance = outcome.assistance if isinstance(outcome, WorkflowOutcome) else outcome
                        actual = result.provenance.actual
                        answer = HistoryTurn(str(uuid4()), result.request_id, "assistant", retained_answer,
                            result.status.value, prepared.inputs.intent.value,
                            getattr(assistance, "resolved_model", None) or "",
                            "" if actual is None else actual.provider.adapter, prepared.preview.preview_hash,
                            tuple(item.content_hash for item in prepared.preview.context.items),
                            requested_model=prepared.preview.routes[0].model.requested,
                            actual_route="" if actual is None else actual.runtime.endpoint,
                            cache_origin=result.provenance.cache_origin or "",
                            context_locators=tuple(item.locator for item in prepared.preview.context.items))
                        updated = replace(conversation, title=conversation.title if conversation.turns else user.text[:200],
                            updated=datetime.now(UTC).isoformat(), turns=conversation.turns + (user, answer))
                        # Presentation is independently bounded to visible transcript rows.
                        if result.status is c.CompletionStatus.COMPLETED:
                            # UX1 keeps completed workflow evidence with a separate
                            # current-source label; new explicit selections still
                            # need their freshness check after bounded rendering.
                            adapter.explicit_context(prepared.inputs)
                            if (generation_permission is not None and assistance.cached is False
                                    and actual == prepared.preview.routes[0]):
                                owner, permit = generation_permission
                                owner.remember_exchange(permit, user, answer)
                        if saved is not None:
                            try:
                                saved = writes.save(adapter.service.state, updated,
                                    profile_id=prepared.inputs.profile_id, cancellation=token)
                                diagnostic = ""
                            except StateError as exc:
                                diagnostic = _history_failure_message(str(exc))
                            except Exception:
                                diagnostic = _history_failure_message("")
                    return outcome, rendered, updated, saved, diagnostic
                if prepared.inputs.source_selections:
                    self.sources_page.record_pending()
                self._prepared_context_dispatched = False
                self.start_job("execute", execute, activity="Checking prepared request before provider dispatch…" if dispatch else None)
                if generation_permission is not None:
                    self._generation_job = (self._job, *generation_permission)
                if self._active_inputs is None:
                    self._active_inputs = prepared.inputs
                    self._active_user_id = user_id
                    self._recoverable_draft = prepared.inputs.question
                    with QSignalBlocker(self.question):
                        self.question.clear()
                    self.session.append_turn(user_id, "user", prepared.inputs.question)
                self.show_conversation_notice()
                self.restore_draft_button.hide()
                self.clear_consent()
                self.navigate(0)
                self.question.setFocus()
                self.status.setText("Request authorized. Cancel remains available.")
            except Exception:
                if generation_permission is not None:
                    owner, permit = generation_permission
                    owner.finish(permit)
                self.invalidate()
                self.status.setText("Authorization rejected. Prepare and confirm the current preview.")
                self.show_error("authorization_rejected")

        def check_selection(self):
            if not self.selection_is_current():
                self._bound_selection = None
                self.invalidate()
                self.status.setText("Workbench selection changed. Explicitly select context and prepare again.")

        def poll(self):
            job = self._job
            kind = self._job_kind
            try:
                self.poll_result()
            except Exception:
                # A delivery callback can start the next operation.
                if self._job is not None and self._job is not job:
                    self.add_card("Earlier delivery failed", (("Diagnostic", "delivery_failed"),))
                elif kind.startswith("continuity_"):
                    if self._job is job and job is not None:
                        self.release_job(job)
                        job.cancel()
                    self.continuity_failed("continuity_delivery_failed")
                else:
                    self.invalidate()
                    self.status.setText("Delivery failed. Recover the answer or diagnostic in Audit.")
                    self.show_error("delivery_failed")
            finally:
                if self._saving_refresh_pending and not self.secondary_busy():
                    self.refresh_privacy_display()
                self.update_secondary_actions()
                if job is not self._job:
                    self.update_memory_presentation()
                    self.refresh_generation_permission()

        def poll_result(self):
            self.check_selection()
            job = self._job
            if job is None:
                return
            message = job.poll()
            if message is None:
                return
            if self._job_conversation != (self.conversation.conversation_id, self.conversation.project):
                self.invalidate()
                self.status.setText("Obsolete session delivery discarded. Prepare again.")
                return
            kind = self._job_kind
            delivery = self._delivery
            self.release_job(job)
            ok, value = message
            if not ok:
                if kind == "research":
                    self.research_page.failed(value)
                    return
                if kind.startswith("continuity_"):
                    self.continuity_failed(value)
                    return
                if kind == "prepare" and self.recover_continuity_preparation(value):
                    return
                if kind in ("model_listing", "model_listing_prepare") and not value.startswith("model_listing_"):
                    value = "model_listing_" + value
                if kind == "local" and self._local_history_operation:
                    self.history_operation_failed(value)
                    return
                if kind == "local" and getattr(self, "_local_page", None) == 4:
                    self.history_info.setText("Could not read or update history. Existing list may be out of date; "
                                              "your active conversation remains available. See Audit for diagnostics.")
                self.invalidate()
                self._memory_diagnostic = value
                self._memory_state = "Blocked—prepare again"
                self.update_memory_presentation()
                self.status.setText('Request blocked. Review the selected input.' if value.startswith((
                    'required_memory_invalid:', 'memory_live_state_changed', 'explicit_model_family_required',
                    'target_prompt_family_mismatch')) else "Request failed. Review the explanation and Audit for details.")
                self.show_error(value)
                return
            if delivery is not None:
                delivery(value)
                return
            if kind == "prepare":
                value, review_text, summary, saving, context_view, self._prepared_context_body = value
                self._history_saving_at_preview = saving
                self.prepared = value
                if value.inputs.research is not None:
                    self.research_page.refresh()
                self.update_output_summary()
                self.sources_page.record_prepared(value)
                self._context_view = context_view
                from .assistant_context import ordinary_context_summary
                routes = "\n".join(f"{r.provider.adapter} · {r.model.requested} · {r.runtime.locality.value} · {r.runtime.endpoint}"
                    for r in value.preview.routes)
                review = (f"Prepared {value.preview.action.value.replace('_', ' ')} stage · "
                    f"{value.inputs.intent.value.replace('_', ' ')}\n{routes}\n"
                    + ordinary_context_summary(context_view)
                    + "\nPreparing this stage sent nothing. Exact Preview contains the complete payload and omissions. Memory approval is not scientific validation.")
                if value.preview.action is c.Action.SEND:
                    review += f"\nResponse format · {response_format_text(value.preview.output_format)}"
                self.compact_summary.setText(review)
                self.review_summary.setText(review)
                self._memory_state = "Prepared for this request"
                self.update_memory_presentation()
                self.preview.setPlainText(review_text)
                selection = getattr(value.shared, "conversation_selection", None)
                self._conversation_notice = (self.backend().conversation_summary(value)
                    if selection is not None and (selection.omitted_pairs or not selection.enabled) else "")
                self.update_compaction_advice()
                self.show_conversation_notice()
                assessment = value.preview.budget_assessment
                if assessment is not None:
                    self.capacity_status.setText(f"Prepared: {assessment.selected_count} source/pin selections · "
                        f"{assessment.dialogue_count} previous messages · response up to {assessment.effective_output_tokens:,} "
                        f"of your {assessment.output_ceiling:,}-token maximum (includes reasoning). " +
                        ("Model size unverified; the server may reject." if not assessment.capacity_complete else "Fit is estimated."))
                self.egress.setChecked(False)
                self.egress.setEnabled(any(r.runtime.locality is c.Locality.REMOTE for r in value.preview.routes))
                self.send_button.setText({c.Action.SEND: "Send", c.Action.BUILD_INDEX: "Build index",
                                          c.Action.QUERY_EMBEDDING: "Embed query"}[value.preview.action])
                self.send_button.setEnabled(not value.preview.diagnostics)
                self._current_preview_heading = self.add_card("Review before sending",
                    (("Consent summary", summary), ("Exact preview / payload", review_text)))
                self.status.setText("Review summary and optional details. Send explicitly authorizes this stage.")
                if value.preview.diagnostics:
                    self.show_error(value.preview.diagnostics[0])
                if not value.preview.diagnostics and self.maybe_compact_prepared(value):
                    return
                if self._automatic_send:
                    self._automatic_send = False
                    if not value.preview.diagnostics:
                        self.confirm_and_send()
            else:
                rendered, diagnostic = None, ""
                if isinstance(value, tuple):
                    value, rendered, conversation, saved, diagnostic = value
                    if conversation.conversation_id != self.conversation.conversation_id:
                        return  # An obsolete delivery never replaces another conversation.
                    if (hasattr(value, "result") and self.prepared is not None
                            and value.result.request_id != self.prepared.preview.request.request_id):
                        self.invalidate()
                        self.show_error("delivery_failed")
                        return
                    self.conversation = conversation
                    if self._memory_owner.snapshot()[0].heads:
                        self.sync_memory_origins()
                if hasattr(value, "result"):
                    self.result.setPlainText(value.result.answer)  # Safe recovery even if detail formatting fails.
                self.result.setPlainText(format_assistance_outcome(value))
                assistance = value.assistance if isinstance(value, WorkflowOutcome) else value
                if hasattr(assistance, "source_dispatch"):
                    self.sources_page.record_outcome(assistance)
                sections = (workflow_sections(value) if isinstance(value, WorkflowOutcome) else
                    (("Answer (unvalidated)", value.result.answer),
                     ("Status / provenance", format_assistance_outcome(value))) if hasattr(value, "result") else
                    (("Evidence stage report", format_assistance_outcome(value)),))
                self.add_card("Assistant · reviewable result", sections,
                              workflow=value if isinstance(value, WorkflowOutcome) else None, rendered=rendered)
                delivery_failed = False
                if hasattr(value, "result") and value.result.status is c.CompletionStatus.COMPLETED:
                    research = self.prepared.inputs.research
                    try:
                        if research is None:
                            self.present_answer(value.result)
                        else:
                            self.present_answer(value.result, citations=assistance.research_citations,
                                                supplied_research=research.sources)
                    except Exception:
                        delivery_failed = True
                        self.show_error("delivery_failed")
                    if research is not None:
                        self.research_page.complete_answer(research.sources)
                if self._current_preview_heading is not None:
                    self._current_preview_heading.setText("Authorized stage — finished")
                    self._current_preview_heading = None
                status = value.result.status if hasattr(value, "result") else value.status
                if status is c.CompletionStatus.COMPLETED and self.prepared.preview.action is not c.Action.SEND:
                    self.previous, self.stage_outcome = self.prepared, value
                    self.status.setText("Evidence stage completed. Prepare / Preview the next stage, then authorize it.")
                    self.normal_send_button.setText("Continue evidence stage")
                else:
                    self.previous = self.stage_outcome = None
                    self._history_selection = ()
                    self._compaction_selection = ()
                    self.reset_conversation_context()
                    self.update_context_status()
                    self.status.setText(("Delivery failed; shared result remains in Audit" if delivery_failed else status.value)
                                        + ". A new preparation is required for another request.")
                    if status is not c.CompletionStatus.COMPLETED:
                        diagnostics = getattr(value, "diagnostics", ())
                        code = diagnostics[0] if diagnostics else "execution_failed"
                        self.show_error(code)
                        assistance = value.assistance if isinstance(value, WorkflowOutcome) else value
                        incomplete = getattr(assistance, "incomplete", None)
                        if incomplete is not None:
                            usage = incomplete.usage
                            reason = {"max_output_tokens": "The response reached its output limit.",
                                      "content_filter": "The provider stopped this response for content filtering."}.get(
                                          incomplete.reason, "The provider reported an incomplete response without a known cause.")
                            self.notice.setText(reason + f" Reported output: {usage.output_tokens if usage.output_tokens is not None else 'unknown'} tokens "
                                f"(reasoning subset: {usage.reasoning_tokens if usage.reasoning_tokens is not None else 'unknown'}). "
                                "No answer was accepted. Change the question or explicitly select a different response maximum before trying again.")
                        self.restore_draft_button.setVisible(bool(self._recoverable_draft))
                        if code == "connection_unavailable" and self.prepared.inputs.research is not None:
                            if not self.question.toPlainText() and self._recoverable_draft:
                                self.question.setPlainText(self._recoverable_draft)
                                self.restore_draft_button.hide()
                            route = self.prepared.preview.routes[0]
                            server = "Ollama" if route.runtime.runtime.casefold() == "ollama" else "The model server"
                            self.notice.setText(f"{server} could not be reached. Your evidence is still attached. "
                                                "Choose Send answer when the server is available.")
                            self.status.setText("Answer failed · Evidence attached")
                    else:
                        self._recoverable_draft = ""
                        self.restore_draft_button.hide()
                    self._active_inputs = None
                    self._active_user_id = None
                    self.update_question_send_label()
                if diagnostic:
                    self._saving_result = diagnostic
                    self.status.setText(self.status.text() + " " + diagnostic.split(" [", 1)[0])
                    self.add_card("History not saved", (("Storage diagnostic", diagnostic),))
                elif self._history_writes.committed == self.conversation:
                    self._saving_result = "Conversation saved locally; all committed messages are in the last saved revision."
                self.prepared = None
                self._prepared_context_body = ""
                self.preview.clear()
                self.sources_page.clear_prepared()
                self.compact_summary.clear()
                self.update_output_summary()
                self.review_summary.setText("No current prepared request. Inspect Last result details or Execution records for the previous operation.")
                self._context_view = None
                self._memory_state = "Not prepared"
                self.update_memory_presentation()
                self.egress.setChecked(False)
                self.egress.setEnabled(False)
                self.refresh_privacy_display()

        def present_answer(self, result, *, citations=None, supplied_research=()):
            """Project a committed logical turn; Qt row residency is not authority."""
            turns = [t for t in self.conversation.turns
                     if t.request_id == result.request_id and t.role == "assistant"]
            if len(turns) != 1 or not result.answer.strip() or turns[0].text != result.answer:
                raise ValueError("answer_delivery_identity_invalid")
            turn = turns[0]
            if citations is None:
                self.session.append_turn(turn.turn_id, turn.role, turn.text)
            else:
                from .assistant_research import research_attribution
                self.session.append_turn(turn.turn_id, turn.role, turn.text,
                                         research_attribution=research_attribution(citations, supplied=supplied_research))
            self.history_current.setText(self.current_history_text())
            if self.tabs.currentWidget() is self.session:
                self.question.setFocus()
            else:
                self.response_available.show()

        def chat_send(self):
            if self._job is not None or getattr(self, "continuity_consent_dialog", None) is not None:
                return
            self._public_generation_send = False
            draft = self.question.toPlainText()
            if self.research_page.has_selection():
                if draft.strip():
                    self.send_draft()
                else:
                    self.status.setText("Write a question about the attached evidence, then choose Send answer.")
                    self.question.setFocus()
                return
            if (self.prepared is None and self.intent.currentData() == c.Intent.QUESTION
                    and self.research_page.handle_chat_request(draft)):
                return
            self._public_generation_send = self.normal_send_button.text() == "Send public question"
            self.send_draft()

        def send_draft(self):
            if self.workspace_agent_busy():
                return
            if self.prepared is not None:
                self.confirm_and_send()
            else:
                from core.llm.continuity import Recovery
                self._continuity_recovery = Recovery()
                self._automatic_send = True
                self.prepare_request()

        def confirm_and_send(self):
            prepared = self.prepared
            if prepared is None:
                return
            self._automatic_send = True
            if self.maybe_compact_prepared(prepared):
                return
            self._automatic_send = False
            public_send, self._public_generation_send = self._public_generation_send, False
            if any(route.runtime.locality is c.Locality.REMOTE for route in prepared.preview.routes):
                generation_choice = self.generation_choice(prepared)
                if generation_choice == "reuse" and public_send:
                    self.send(generation_choice=generation_choice)
                    return
                routes = "\n".join(f"{route.provider.adapter} · {route.model.requested} · {route.runtime.locality.value} · {route.runtime.endpoint}"
                    for route in prepared.preview.routes)
                summary = (f"Confirm this prepared remote {prepared.preview.action.value} request. "
                    f"Profile: {prepared.preview.request.profile.profile_id}\n{routes}\n"
                    f"Selected context: {len(prepared.preview.context.items)} items. "
                    + ("Includes the configured fallback destinations above." if len(prepared.preview.routes) > 1 else "No additional fallback destination."))
                if prepared.inputs.research is not None:
                    from .assistant_research import citation_text
                    sources = prepared.inputs.research.sources
                    summary += (f"\nIncludes {len(sources)} selected research excerpts. "
                                "Approve this Send to transmit the exact prepared content to the model destination above.\n"
                                + "\n".join(f"[{s.handle}] {citation_text(s)}"
                                            + (f" · {s.section_heading}" if s.section_heading else "") for s in sources))
                cache = json.loads(prepared.preview.serialized_messages)["cache"]
                privacy = (
                    f"Explicit history: {len(prepared.inputs.history)} selections"
                    + (" (held for generation, not sent in this embedding stage)." if prepared.preview.action is not c.Action.SEND else ".")
                    + f" Local cache {'enabled' if cache else 'disabled'}; history saving {'enabled' if self._history_saving_at_preview else 'disabled'}. "
                    "Provider retention follows its external policy. Inspect exact payload before confirming. Declining sends nothing.")
                self._consent_prepared = prepared
                self.egress.setChecked(False)
                self.consent_summary.setText(summary + "\n" + self.capacity_status.text() + "\n"
                    + (self._context_view.summary if self._context_view is not None else "Prepared context details are in Audit.")
                    + "\n" + self.backend().conversation_summary(prepared) + "\n" + privacy
                    + ("\n" + self.generation_offer_text(prepared) if generation_choice == "offer" else ""))
                self.generation_offer.setVisible(generation_choice == "offer")
                self.compact_review.hide()
                self.consent.show()
                self.consent_escape.setEnabled(True)
                self.consent_decline.setFocus()
                self.show_activity("Waiting for remote request approval…")
                self.status.setText("This prepared request requires remote approval before provider dispatch.")
                self.update_prepared_context()
                return
            self.send()

        def choose_artifact(self):
            intent = c.Intent(self.intent.currentData())
            if intent is c.Intent.CREATE:
                path, _ = QFileDialog.getSaveFileName(self, "Choose new destination",
                    options=QFileDialog.Option.DontConfirmOverwrite)
            else:
                path, _ = QFileDialog.getOpenFileName(self, self.workflow_picker.text())
            if path:
                rebound = self._bound_selection is not None
                self._bound_selection = None
                if rebound and self.target.text() == path:
                    self.invalidate()
                self.target.setText(path)
                if intent is not c.Intent.QUESTION and self._job is None:
                    role = "Destination" if intent is c.Intent.CREATE else "Source file"
                    self.status.setText(f"{role} selected locally. Use Prepare / Review to inspect the request.")

        def choose_evidence(self):
            paths, _ = QFileDialog.getOpenFileNames(self, "Select explicit evidence files")
            if paths:
                self.sources.setPlainText("\n".join(paths))

        def discover_project_sources(self):
            adapter = self.backend()
            self.run_local(lambda token: adapter.discover_sources(), self.sources_page.set_discovery)

        def consult_project_sources(self):
            page = self.sources_page
            selections = page.selections()
            if page.discovery is None or not selections:
                page.details.setPlainText("Discover and explicitly check saved sources before consulting.")
                page.guidance.setText("Discover and check saved files first, then choose Read locally. Nothing read or sent.")
                self.status.setText("No checked Sources to read. Discover and select saved files first.")
                return
            adapter = self.backend()
            discovery, retained = page.discovery, page.observations
            self.run_local(lambda token: adapter.consult_sources(discovery, selections, retained=retained), page.set_observations)

        def check_project_sources(self):
            page = self.sources_page
            if page.discovery is None or not page.observations:
                page.details.setPlainText("No captured sources to recheck.")
                page.guidance.setText("Read checked files locally before rechecking their saved state. Nothing read or sent.")
                self.status.setText("No captured Sources to recheck. Read checked files locally first.")
                return
            adapter = self.backend()
            discovery, observations = page.discovery, page.observations
            self.run_local(lambda token: adapter.check_sources_current(discovery, observations), page.set_observations)

        def run_local(self, operation, delivery, *, history=False, scientific=False):
            if not (self.scientific_selection_editable() if scientific else self.local_action_allowed()):
                return
            self.invalidate()
            self._local_page = self.tabs.currentIndex()
            self._local_history_operation = history
            association = (self.project.text(), self.profile.currentText(), self.conversation.conversation_id)
            def deliver_current(value):
                if not history or association == (self.project.text(), self.profile.currentText(), self.conversation.conversation_id):
                    delivery(value)
            self.start_job("local", operation, deliver_current)
            self.status.setText("Reading/writing explicitly selected local data; no provider activity.")

        def conversation_context_changed(self):
            chosen = self.include_previous_action.isChecked()
            self.invalidate()
            with QSignalBlocker(self.include_previous_action):
                self.include_previous_action.setChecked(chosen)
            self.update_context_status()

        def reset_conversation_context(self):
            with QSignalBlocker(self.include_previous_action):
                self.include_previous_action.setChecked(True)
            self.update_context_status()
            self._memory_excluded, self._memory_optional = (), True
            self.update_memory_presentation()
            if self.memory_dialog is not None:
                self.memory_dialog.inventory.lifetime.setText('One-request exclusions reset. Required pins remain. No mode approves reuse.')

        def show_conversation_notice(self):
            if self._context_rejection:
                return  # Actionable source rejection always has priority.
            self.notice.setText(self._conversation_notice)
            self.notice.setToolTip("")
            self.notice.setVisible(bool(self._conversation_notice))

        def update_context_status(self):
            self.update_compaction_advice()
            self.refresh_continuity_controls()
            if self._memory_owner.snapshot()[0].heads:
                self.sync_memory_origins()
            self.update_memory_presentation()
            if hasattr(self, "context_preview"):
                self.update_context_summary()
                self.context_preview.clear()
            if hasattr(self, "context_status"):
                automatic = self.include_previous_action.isChecked()
                history = ("Previous completed messages: automatic, within request limits." if automatic else
                           "Previous messages excluded for the next request; active files and explicit selections remain.")
                self.conversation_context_button.setText("Recent: auto" if automatic else "Recent: off")
                self.conversation_context_button.setAccessibleName("Previous conversation context: " + ("automatic" if automatic else "excluded for one request"))
                self.conversation_context_button.setToolTip(history + " Inspect exact inclusion after preparation.")
                self.context_status.setText(history + f" Explicit selections: {len(self._history_selection)} earlier messages · {len(self._attachments)} files · "
                    f"{sum(len(item.text) for item in self._attachments):,} file characters, awaiting preparation")
                self.context_status.setVisible(True)
                self.context_status.setToolTip("Selection is not consent.\n" + "\n".join(
                    f"{Path(item.resolved_path).name} ({Path(item.resolved_path).suffix}) · {item.byte_count:,} raw bytes · "
                    f"{len(item.text):,} selected characters · " + ("whole file" if item.start == 0 and item.end == item.total_chars else
                    f"explicit excerpt {item.start}:{item.end} of {item.total_chars} characters")
                    for item in self._attachments))
                self.attachment_button.setToolTip(self.context_status.toolTip())
                self.attachment_button.setAccessibleName(self.context_status.text())
                self.attachment_button.setText(Path(self._attachments[0].resolved_path).name if len(self._attachments) == 1 else
                    f"{len(self._attachments)} files" if self._attachments else "No attachments")
                self.attachment_button.setEnabled(bool(self._attachments))
                self.attachment_menu.clear()
                for item in self._attachments:
                    action = self.attachment_menu.addAction(f"Remove {Path(item.resolved_path).name} · {item.scope} · {item.start}:{item.end}")
                    action.triggered.connect(lambda checked=False, item=item: self.remove_snapshot(item))
                self.attachment_menu.addAction("Inspect actual selected text", self.inspect_context)

        def remove_snapshot(self, item):
            self._attachments = tuple(value for value in self._attachments if value != item)
            self._attachment_rejections.pop(item.selection.identity, None)
            self.invalidate()
            self.update_context_status()
            self.refresh_attachment_rejections()

        def scope_changed(self):
            prior_identity = self.conversation.conversation_id
            self._continuity_consent.revoke()
            self._generation_consent.revoke()
            if hasattr(self, "research_page"):
                self.research_page.reset()
            self._attachments = self._scientific_results = ()
            if hasattr(self, "sources_page"):
                self.sources_page.reset()
            self.project_edit.setText(self.project.text())
            self.project_label.setText(Path(self.project.text()).name if self.project.text().strip() else "No project")
            self._history_selection = ()
            self._history_writes = ConversationWrites()
            self._compactions, self._compaction_selection = (), ()
            self.reset_continuity()
            self._history_records = ()
            self._history_page = 0
            self._history_loaded = False
            self._history_policy = None
            self._history_save_permitted = False
            self._saving_result = ""
            self._history_error_operation = None
            self.history_info.setText("History not queried for this association. Open History when the request is inactive.")
            for card in self._session_cards:
                self.session_layout.removeWidget(card)
                card.deleteLater()
            self._session_cards.clear()
            self._audit_records.clear()
            self.audit_empty.show()
            self.session.clear()
            self.history_list.clear()
            try:
                self.conversation = Conversation.new(self.project.text().strip() or None)
            except Exception:
                self.conversation = Conversation.new()
            self.reset_generation_owner()
            self._sessions.pop(prior_identity, None)
            self._sessions[self.conversation.conversation_id] = None
            self.reset_memory()
            self.reset_conversation_context()
            self.update_context_status()
            self.refresh_models()
            self.refresh_generation_permission()

        def refresh_models(self):
            if not hasattr(self, "model"):
                return
            self.model.blockSignals(True)
            self.model.clear()
            try:
                profile, _ = self.backend().service.state.selected_profile(self.profile.currentText() if self.profile.currentIndex() else None)
                from core.llm.profiles import favorite_models
                selected = -1
                if profile.generation:
                    default = profile.generation.model.requested
                    self.model.addItem(default, ("default", default))
                    selected = 0
                    for model in favorite_models(profile):
                        if model != default:
                            self.model.addItem(model, ("favorite", model))
                self.model.setToolTip("Model for the next request only. Availability and capabilities remain unknown until separately evidenced. "
                    "Manage persistent favorites in Profiles; selection never refreshes or changes the saved default.")
                self.model.setCurrentIndex(selected)
                self._listed_models = ()
                self._listing_result = None
                if hasattr(self, "listing_status"):
                    self.listing_status.hide()
                    self.listing_feedback.hide()
            except Exception:
                self.model.setEditText("")
            self.model.blockSignals(False)
            self.refresh_capability_controls()
            self.refresh_profile_summary()
            self.apply_profile_output()
            if hasattr(self, "privacy_status"):
                self.refresh_privacy_display()

        def refresh_profile_summary(self):
            if not hasattr(self, "profile_summary"):
                return
            try:
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                profile, scope = self.backend().service.state.selected_profile(identity)
                routes = [f"{title}: disabled" if route is None else
                    f"{title}: {route.model.requested} ({route.provider.adapter}, {route.runtime.locality.value})"
                    for title, route in (("Generation", profile.generation), ("Embeddings", profile.embedding))]
                self.profile_summary.setText(f"Profile defaults: {profile.profile_id} ({scope.value}). "
                    + " · ".join(routes) + ". Conversation overrides are shown in its controls. "
                    "Model qualification remains unknown; open Profiles for capabilities and restrictions.")
            except Exception:
                self.profile_summary.setText("Profile unavailable or restricted. Open Manage LLM profiles to configure a model "
                    "or review user/project permissions. Your Conversation and draft remain open.")

        def selected_model_id(self):
            text = self.model.currentText().strip()
            index = self.model.currentIndex()
            data = self.model.itemData(index)
            if index >= 0 and text == self.model.itemText(index):
                return data[1] if isinstance(data, (tuple, list)) else None
            return text or None

        def refresh_capability_controls(self):
            from core.llm.context import route_windows
            from core.llm.profiles import profile_config, with_session_model
            from core.llm.providers.base import effective_capabilities

            if not hasattr(self, "model"):
                return
            try:
                profile, _ = self.backend().model_choices(self.profile.currentText() if self.profile.currentIndex() else None)
                profile = with_session_model(profile, self.selected_model_id())
                effective_config = profile_config(profile, self.backend().service.config)
                route = profile.generation
                caps = tuple(item for destination in (route, *profile.fallback_routes)
                    if destination is not None and destination.operation is c.Operation.GENERATION
                    for item in effective_capabilities(destination, effective_config))
                self.update_reasoning_controls(caps, temperature=effective_config.temperature,
                                               top_p=effective_config.top_p)
                try:
                    windows = route_windows(caps, self.budget_policy())
                    complete = bool(windows) and all(window is not None for _, window, _, _ in windows)
                    capacity = ("; ".join(dict.fromkeys(provenance for _, _, provenance, _ in windows))
                        if complete else "UNKNOWN: model window unverified; input fit is not established")
                except ValueError:
                    complete, capacity = False, "Session declaration does not match this route; review or remove it."
                self.output_mode.model().item(1).setEnabled(True)
                self.selection_envelope.model().item(1).setEnabled(True)
                self.capacity_status.setText("Model size unverified. Send attempts within the displayed limits; the server may reject."
                    if not complete else "Context assessed against " + capacity + "; exact fit remains an estimate.")
                self.output_mode.setToolTip("Fixed max keeps your ceiling. Automatic targets 800 tokens for Question, 2,048 for Explain and 4,096 for other tasks, bounded by your ceiling and route headroom. Output includes reasoning; a larger ceiling alone does not increase the Automatic target.")
                self.selection_envelope.setToolTip(self.capacity_status.toolTip())
                self.selection_envelope.setAccessibleDescription(self.capacity_status.text())
                self.route_details.setText(self.effort_reason.text() + ("" if route is None else
                    f" Model: {route.model.requested}; runtime: {route.runtime.runtime}; endpoint: {route.runtime.endpoint}"))
            except Exception:
                self.route_details.setText("No verified generation route. Select a configured profile and valid model.")
                self.update_reasoning_controls(())

        def update_reasoning_controls(self, caps, *, temperature=None, top_p=None):
            from core.llm.providers.base import explicit_effort_options, reasoning_effort_issue

            from ..services.llm_profile_service import effort_reason_text, evidence_review_note

            requested = self.effort.currentData()
            documented = explicit_effort_options(caps)
            available = explicit_effort_options(caps, temperature=temperature, top_p=top_p)
            default_ok = all(reasoning_effort_issue(item, None, temperature=temperature, top_p=top_p) is None
                             for item in caps)
            default = "Default omits the effort parameter."
            defaults = tuple(dict.fromkeys(item.evidence.default_effort for item in caps
                if item.evidence is not None and item.evidence.default_effort is not None))
            if defaults:
                default += " Documented provider default for the qualified route is " + ", ".join(defaults) + "."
            accepted = tuple(value for value in documented
                if all(value in item.evidence.historically_accepted_efforts for item in caps))
            verification = ""
            if documented:
                reason = "Documented and offline serialization verified for the selected routes."
                if accepted:
                    verification = ("Real provider accepted " + ", ".join(accepted)
                        + " in the recorded UX3-2 requests. ")
                verification += "Current account acceptance and behavioral effects are unverified."
                reviews = tuple(dict.fromkeys(evidence_review_note(item.evidence)
                    for item in caps if item.evidence is not None))
                if reviews:
                    verification += " " + " ".join(reviews)
                hint = ""
            elif not caps:
                reason = "UNKNOWN: no verified generation route."
                hint = "Select a configured profile and a valid model identifier."
            else:
                reason = ("UNSUPPORTED by this adapter or a configured fallback."
                    if any(item.adapter_effort is c.Support.UNSUPPORTED for item in caps)
                    else "UNKNOWN: explicit effort is unavailable on the selected route or a fallback.")
                hint = " ".join(dict.fromkeys(effort_reason_text(item.reason)
                    for item in caps if item.route_effort is not c.Support.SUPPORTED))
                if not hint:
                    hint = "The profile restricts explicit effort."
            if not default_ok:
                hint = ("Temperature/top-p conflicts with the provider default and active reasoning. "
                        + ("Select explicit none or change sampling in Profiles." if available else
                           "Review sampling and fallback routes in Profiles."))

            with QSignalBlocker(self.effort):
                self.effort.clear()
                self.effort.addItem("Default")
                self.effort.model().item(0).setEnabled(default_ok)
                self.effort.setItemData(0, default, Qt.ItemDataRole.ToolTipRole)
                for value in available:
                    self.effort.addItem(value, value)
                    detail = "Documented and serialized offline."
                    if value in accepted:
                        detail += " Real provider accepted this value in UX3-2."
                    else:
                        detail += " Real provider acceptance is unverified."
                    self.effort.setItemData(self.effort.count() - 1, detail, Qt.ItemDataRole.ToolTipRole)
                self.effort.setCurrentIndex(self.effort.findData(requested) if requested in available else 0)
            self.effort.setEnabled(bool(available))
            self.effort_reason.setText(reason)
            self.effort_hint.setText(hint)
            self.effort_hint.setVisible(bool(hint))
            tooltip = " ".join(part for part in (default, hint or reason) if part)
            for control in (self.effort, self.effort_help):
                control.setToolTip(tooltip)
                control.setAccessibleDescription(tooltip)
            self._reasoning_explanation = "\n\n".join(part for part in (
                default + " Explicit none sends a provider parameter.",
                reason + (" " + verification if verification else ""), hint,
                "Every configured fallback must support the chosen effort.") if part)

            identity = (tuple(item.identity for item in caps), temperature, top_p)
            previous = getattr(self, "_reasoning_route_identity", None)
            self._reasoning_route_identity = identity
            if ((requested is not None and requested not in available)
                    or (self.prepared is not None and previous is not None and previous != identity)):
                self.invalidate()

        def select_model(self, index):
            identity = self.model.itemData(index)
            if isinstance(identity, str) and self.profile.findText(identity) >= 0:
                self.profile.setCurrentText(identity)

        def model_text_changed(self, *_):
            self.invalidate()
            self.refresh_capability_controls()

        def show_document_strategies(self):
            from .assistant_documents import show_document_strategies
            return show_document_strategies(self)

        def choose_attachment(self, checked=False, *, advanced=False, scientific=False):
            if scientific:
                if not self.scientific_selection_editable():
                    return
                title = "Attach a dataset or an existing external metadata record"
                filters = "Scientific files (*.csv *.tsv *.json)"
            else:
                title = "Explicit inert UTF-8 text attachments"
                filters = "Text (*.md *.tex *.py *.modelspec *.experimentspec *.txt *.json *.csv *.tsv)"
            paths, _ = QFileDialog.getOpenFileNames(self, title, filter=filters)
            if not paths:
                return
            range_text = ""
            if advanced:
                range_text, ok = QInputDialog.getText(self, "Attachment excerpt", "Character start:end (exclusive); blank = entire file. No silent truncation.")
                if not ok:
                    return
            try:
                start, end = (tuple(int(v) for v in range_text.split(":")) if range_text else (0, None))
                adapter, existing = self.backend(), self._attachments
                policy = self.budget_policy()
                def snapshot(token):
                    return adapter.attachments(paths, start=start, end=end, budget_policy=policy, cancellation=token)
                def selected(batch):
                    self._attachments = replace_attachment_snapshots(existing, batch.accepted)
                    for item in batch.accepted:
                        for identity, rejection in tuple(self._attachment_rejections.items()):
                            if item.selection.incorporates(rejection.selection):
                                self._attachment_rejections.pop(identity)
                                if item.selection.identity != identity:
                                    self._attachments = tuple(value for value in self._attachments
                                        if value.selection.identity != identity)
                    for rejection in batch.rejected:
                        self._attachment_rejections[rejection.selection.identity] = rejection
                        self.show_error(rejection.diagnostic)
                    self.update_context_status()
                    self.refresh_attachment_rejections()
                    if scientific:
                        self.update_source_context_notice()
                        choices = self.sources_page.result_choices
                        for item in reversed(batch.accepted):
                            index = choices.findData(item)
                            if index >= 0:
                                choices.setCurrentIndex(index)
                                choices.setFocus()
                                break
                    self.status.setText("Resolve rejected sources before Send." if self._context_rejection else
                        "Attachments selected locally. Remote transmission needs consent.")
                self.run_local(snapshot, selected, scientific=scientific)
            except (ValueError, TypeError):
                self.invalidate()
                for path in paths:
                    selection = AttachmentSelection(str(Path(path).absolute()))
                    self._attachment_rejections[selection.identity] = AttachmentRejection(
                        selection, "invalid_explicit_attachment_range")
                self.refresh_attachment_rejections()
                self.status.setText("Invalid excerpt: use start:end character offsets.")

        def clear_attachments(self):
            self._attachments = ()
            self._attachment_rejections.clear()
            self.invalidate()
            self.update_context_status()
            self.refresh_attachment_rejections()

        def scientific_selection_editable(self):
            return (self._job is None and self._active_inputs is None and self.previous is None
                    and self._consent_prepared is None
                    and getattr(self, "continuity_consent_dialog", None) is None)

        def scientific_result_rows(self):
            admitted = (set() if self.prepared is None else
                        {item.handle for item in self.prepared.preview.context.items})
            rows = [(result.name, result, result.summary, result.key in admitted, result.can_declare_unit)
                    for result in self._scientific_results]
            self._scientific_attachment_summaries = {
                item: self._scientific_attachment_summaries[item]
                if item in self._scientific_attachment_summaries else scientific_file_summary(item)
                for item in self._attachments
            }
            for item, summary in self._scientific_attachment_summaries.items():
                if summary is not None:
                    rows.append((scientific_file_label(item), item, summary,
                                 attachment_context_handle(item) in admitted, False))
            return tuple(rows)

        def add_monitor_result(self, result, table):
            if not self.scientific_selection_editable():
                self.status.setText("Finish or cancel the pending request before adding a result.")
                return
            self.navigate(self.tabs.indexOf(self.sources_page))
            budget = selection_budget(self.budget_policy(), self.backend().service.budget)

            def capture(_token):
                try:
                    return capture_experiment_result(result.raw_result, table,
                        source_path=result.source_path, max_chars=budget.max_item_chars)
                except ValueError as exc:
                    return str(exc)

            def display(captured):
                if isinstance(captured, str):
                    self.status.setText(captured)
                else:
                    self.add_scientific_result(captured)

            self.run_local(capture, display, scientific=True)

        def add_scientific_result(self, result):
            if not self.scientific_selection_editable():
                return False
            capture_key = result.with_declared_unit("").key
            existing = next((item for item in self._scientific_results
                             if item.with_declared_unit("").key == capture_key), None)
            if existing is None:
                budget = selection_budget(self.budget_policy(), self.backend().service.budget)
                if len(self._scientific_results) >= budget.max_items:
                    self.status.setText("Too many scientific results selected. Remove a result before adding another.")
                    return False
                self._scientific_results = (*self._scientific_results, result)
                self.invalidate()
            else:
                result = existing
            self.navigate(self.tabs.indexOf(self.sources_page))
            self.update_source_context_notice()
            index = self.sources_page.result_choices.findData(result)
            self.sources_page.result_choices.setCurrentIndex(index)
            self.sources_page.result_choices.setFocus()
            self.status.setText("Result selected locally. Prepare a question to review its included content.")
            return True

        def remove_scientific_result(self, item):
            if not self.scientific_selection_editable() or item is None:
                return
            if isinstance(item, ScientificResult):
                self._scientific_results = tuple(result for result in self._scientific_results if result != item)
                self.invalidate()
                self.update_source_context_notice()
            else:
                self.remove_snapshot(item)

        def declare_scientific_result_unit(self, item):
            if not self.scientific_selection_editable() or item not in self._scientific_results:
                return
            unit, accepted = QInputDialog.getText(self, "Declare a value unit",
                "Unit of the displayed result values. Leave blank to clear your declaration.",
                text=item.declared_unit or "")
            if not accepted or item not in self._scientific_results:
                return
            try:
                updated = item.with_declared_unit(unit)
            except ValueError as exc:
                self.status.setText(str(exc))
                return
            if updated != item:
                self._scientific_results = tuple(updated if result == item else result
                                                 for result in self._scientific_results)
                self.invalidate()
                self.update_source_context_notice()
                index = self.sources_page.result_choices.findData(updated)
                self.sources_page.result_choices.setCurrentIndex(index)
                self.sources_page.declare_result_unit.setFocus()

        def remove_attachment(self):
            if not self._attachments:
                return
            choices = [f"{item.resolved_path} · chars {item.start}:{item.end}" for item in self._attachments]
            label, ok = QInputDialog.getItem(self, "Remove explicit context", "Choose an attachment; removal grants no execution consent.",
                [*choices, "All attachments"], editable=False)
            if ok:
                if label == "All attachments":
                    self.clear_attachments()
                else:
                    self.remove_snapshot(self._attachments[choices.index(label)])

        def inspect_context(self):
            self.navigate(5)
            if not self.local_action_allowed():
                return
            try:
                inputs, adapter = self.inputs(), self.backend()
                def inspect(token):
                    target, source = adapter._source(inputs)
                    context = (*source, *adapter.explicit_context(inputs))
                    manifest = ["Selected locally; this inspection authorizes no transmission.", "ATTACHED FILES"]
                    conversation = adapter.conversation_input(inputs)
                    if conversation is not None:
                        manifest.insert(1, f"AUTOMATIC CONVERSATION: {'enabled' if conversation.enabled else 'excluded for this request'}; "
                            f"{len(conversation.pairs)} eligible completed exchanges. Preparation selects the recent complete "
                            "exchanges that fit alongside mandatory sources. Exact selected messages appear in Audit/preview.")
                    manifest.extend(f"{item.resolved_path} · {item.scope} · {item.byte_count} bytes · "
                        f"characters {item.start}:{item.end} of {item.total_chars}; omitted outside selected range"
                        for item in inputs.attachments)
                    manifest.append("PREVIOUS MESSAGES EXPLICITLY SELECTED")
                    manifest.extend(f"{item.conversation.title} · characters {item.start}:{item.end} · "
                        + ("saved source" if item.persisted else "in-memory source") for item in inputs.history)
                    manifest.append("EXPLICIT RAG EVIDENCE")
                    manifest.extend(str(path) for path in inputs.evidence_paths)
                    manifest.append("RAG file contents, sizes and omissions are inspected by staged preparation, "
                        "not by this view. Inspect each exact stage before authorization.")
                    return "\n".join(manifest) + "\n\nSELECTED TEXT (including pasted context)\n" + (
                        "\n\n".join(f"{item.handle}\n{item.locator}\n{len(item.text)} characters; "
                        f"omitted outside selection={item.truncated}\n{item.text}" for item in context) or "No explicit context."
                    )
                def show(text):
                    self.context_preview.setPlainText(text)
                    self.update_context_summary()
                    self.status.setText("Local context inspection only; prepare to inspect the exact provider payload.")
                self.run_local(inspect, show)
            except Exception:
                self.status.setText("Context inspection rejected; review inputs.")

        def _history_tab(self):
            tab = QWidget()
            box = QVBoxLayout(tab)
            box.setContentsMargins(6, 6, 6, 6)
            box.setSpacing(3)
            self.history_saving_status = QLabel()
            self.history_saving_status.setWordWrap(True)
            self.history_saving_status.setTextFormat(Qt.TextFormat.PlainText)
            self.history_saving_status.setAccessibleName("Local history saving status")
            box.addWidget(self.history_saving_status)
            self.storage_configuration = QPushButton("Configure local content storage…")
            self.storage_configuration.clicked.connect(self.configure_storage)
            box.addWidget(self.storage_configuration)
            self._local_buttons.append(self.storage_configuration)
            self.history_info = QLabel("History has not been queried. Open this page when no request is pending.")
            self.history_info.setWordWrap(True)
            self.history_info.setTextFormat(Qt.TextFormat.PlainText)
            box.addWidget(self.history_info)
            self.history_current = QLabel()
            self.history_current.setWordWrap(True)
            self.history_current.setTextFormat(Qt.TextFormat.PlainText)
            box.addWidget(self.history_current)
            self.history_list = QListWidget()
            self.history_list.setAccessibleName("Saved conversations in this project association")
            self.history_list.setWordWrap(True)
            self.history_list.hide()
            self.history_list.currentRowChanged.connect(lambda *_: self.update_secondary_actions())
            self.history_list.itemDoubleClicked.connect(lambda *_: self.open_conversation())
            box.addWidget(self.history_list, 1)
            self.history_page_label = QLabel("Not queried")
            box.addWidget(self.history_page_label)
            self.history_search = QLineEdit()
            self.history_search.setMaxLength(200)
            self.history_search.setPlaceholderText("Search titles or date in this project association; Enter to apply")
            self.history_search.setAccessibleName("Search saved conversation titles and dates")
            def search():
                self._history_page = 0
                self.refresh_history()
            self.history_search.returnPressed.connect(search)
            box.addWidget(self.history_search)
            pagination = QHBoxLayout()
            self.history_previous = QPushButton("Previous page")
            self.history_previous.clicked.connect(self.previous_history_page)
            self.history_next = QPushButton("Next page")
            self.history_next.clicked.connect(self.next_history_page)
            pagination.addWidget(self.history_previous)
            pagination.addWidget(self.history_next)
            box.addLayout(pagination)
            self.legacy_compactions_toggle = QCheckBox("Advanced: legacy explicit compactions")
            box.addWidget(self.legacy_compactions_toggle)
            for name, label, action in (("history_refresh", "Refresh saved conversations", self.refresh_history),
                    ("history_open", "Open selected saved conversation", self.open_conversation),
                    ("history_choose", "Select original messages or excerpts…", self.choose_history_context),
                    ("history_compact", "Create manual compaction from selected spans…", self.create_manual_compaction),
                    ("history_auto_compact", "Review LLM compaction…", self.review_automatic_compaction),
                    ("history_review_compaction", "Review / select / delete RAM compaction…", self.review_manual_compaction),
                    ("history_rename", "Rename selected saved conversation…", self.rename_history),
                    ("history_delete_selected", "Delete selected saved conversation…", lambda: self.delete_conversation(selected=True))):
                button = QPushButton(label)
                setattr(self, name, button)
                button.clicked.connect(action)
                box.addWidget(button)
                self._local_buttons.append(button)
                if name in {"history_compact", "history_auto_compact", "history_review_compaction"}:
                    button.hide()
                    self.legacy_compactions_toggle.toggled.connect(button.setVisible)
            current_actions = QToolButton()
            current_actions.setText("Current conversation actions")
            current_actions.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            menu = QMenu(current_actions)
            self.history_save = menu.addAction("Save CURRENT conversation", self.save_history)
            self.history_delete = menu.addAction("Delete CURRENT saved conversation…", self.delete_conversation)
            self._local_buttons.extend((self.history_save, self.history_delete))
            current_actions.setMenu(menu)
            box.addWidget(current_actions)
            privacy = QPushButton("Privacy and retention settings")
            privacy.clicked.connect(self.show_history_storage_settings)
            box.addWidget(privacy)
            self.tabs.addTab(tab, "History")

            self.history_storage_toggle = QToolButton()
            self.history_storage_toggle.setText("Advanced History storage")
            self.history_storage_toggle.setCheckable(True)
            self.history_storage_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.history_storage_toggle.setArrowType(Qt.ArrowType.RightArrow)
            self.history_storage_settings = QWidget()
            self.history_storage_settings.hide()
            storage = QFormLayout(self.history_storage_settings)
            storage.setContentsMargins(0, 0, 0, 0)
            storage.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
            self.history_storage_toggle.toggled.connect(self.history_storage_settings.setVisible)
            self.history_storage_toggle.toggled.connect(lambda expanded: self.history_storage_toggle.setArrowType(
                Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow))
            explanation = QLabel("Saving is OFF by default and never selects history as request context. "
                "Local deletion does not delete provider records or external backups. "
                "Saving also requires the active profile to permit retained payloads.")
            explanation.setWordWrap(True)
            storage.addRow(explanation)
            self.privacy_status = QLabel("History policy not queried.")
            self.privacy_status.setWordWrap(True)
            self.privacy_status.setTextFormat(Qt.TextFormat.PlainText)
            storage.addRow(self.privacy_status)
            self.settings_storage_configuration = QPushButton("Configure local content storage…")
            self.settings_storage_configuration.clicked.connect(self.configure_storage)
            storage.addRow(self.settings_storage_configuration)
            self._local_buttons.append(self.settings_storage_configuration)
            self.history_limit_values = {}
            from core.llm.state import HISTORY_LIMITS
            for key, title in (("retention_days", "Retention (days)"),
                    ("conversations", "Maximum saved conversations"),
                    ("total_bytes", "Total History limit (bytes)"),
                    ("record_bytes", "Single conversation limit (bytes)")):
                limit = HISTORY_LIMITS[key]
                control = QSpinBox()
                control.setRange(1, limit)
                control.setValue(limit)
                control.setAccessibleName(title)
                control.setToolTip("Draft local storage quota. Applied only by the existing explicit saving configuration action. "
                    "It is independent of model tokens and does not trigger deletion.")
                self.history_limit_values[key] = control
                storage.addRow(title, control)
            self.history_advice = QLabel()
            self.history_advice.setWordWrap(True)
            self.history_advice.setTextFormat(Qt.TextFormat.PlainText)
            self.history_advice.setAccessibleName("History quota recommendations and measured local occupancy")
            storage.addRow(self.history_advice)
            self._history_usage = None
            self.history_usage_button = QPushButton("Measure local History storage")
            self.history_usage_button.clicked.connect(self.measure_history_usage)
            storage.addRow(self.history_usage_button)
            self._local_buttons.append(self.history_usage_button)
            self.update_history_advice()
            for label, action in (("Enable saving and save conversation…", self.enable_history),
                    ("Disable saving and keep saved conversations", self.disable_history),
                    ("Remove expired local history", self.purge_history),
                    ("Delete reviewed history association…", lambda: self.delete_conversation(whole_scope=True))):
                button = QPushButton(label)
                button.clicked.connect(action)
                storage.addRow(button)
                self._local_buttons.append(button)

        def show_history_storage_settings(self):
            self.history_storage_toggle.setChecked(True)
            self.navigate(1)
            self.settings_scroll.ensureWidgetVisible(self.history_storage_toggle)
            self.history_storage_toggle.setFocus()

        def update_history_advice(self):
            if not hasattr(self, "history_advice"):
                return
            from ..viewmodels.llm_assist import history_quota_advice
            policy = getattr(self, "_history_policy", None)
            if policy is None:
                self.history_advice.setText("Effective storage policy unavailable; refresh History before using recommendations.")
                return
            self.history_advice.setText(history_quota_advice(getattr(self, "_history_advice_limits", policy["limits"]), self._history_usage))

        def measure_history_usage(self):
            if not self.local_action_allowed():
                return
            adapter = self.backend()
            def show(usage):
                self._history_usage = usage
                self._history_usage_scope = (str(adapter.service.state.locations.user), str(adapter.project))
                self.update_history_advice()
                self.status.setText("Local physical storage snapshot measured. No policy, payload, consent or file changed.")
            self.run_local(lambda token: adapter.service.state.history_storage_usage(adapter.project, cancellation=token), show)

        def refresh_history(self):
            if not self.local_action_allowed():
                return
            try:
                adapter = self.backend()
                offset = self._history_page * 60
                query = self.history_search.text().strip()
                selected = self.history_list.currentRow()
                selected_id = (self._history_records[selected].conversation_id
                    if 0 <= selected < len(self._history_records) else None)
                def read(token):
                    return (adapter.service.state.list_conversations(adapter.project, offset=offset,
                                query=query, summaries=True, cancellation=token),
                            adapter.service.state.history_policy(adapter.project))
                def show(value):
                    (records, diagnostics), policy = value
                    self._history_loaded = True
                    self._history_policy = policy
                    self._history_records = records
                    self.history_list.clear()
                    self.history_list.setVisible(bool(records))
                    for record in records:
                        date = datetime.fromisoformat(record.updated).astimezone().strftime("%Y-%m-%d %H:%M")
                        current = " · current" if record.conversation_id == self.conversation.conversation_id else ""
                        count = record.turn_count if hasattr(record, "turn_count") else len(record.turns)
                        self.history_list.addItem(f"{record.title}\n{date} · {self.project_label.text()} · saved{current} · {count} messages")
                        if record.conversation_id == selected_id:
                            self.history_list.setCurrentRow(self.history_list.count() - 1)
                    empty = ("No saved conversations on this page." if self._history_page else
                             "No saved matches in this association. Unsaved conversations are in the active conversation selector.") if not records else ""
                    self.history_info.setText("Saved conversation titles are listed below. Open shows all questions and answers "
                        + "in Conversation; row selection and opening send nothing. Metadata only; Open validates content.\n"
                        + empty + (" Some records could not be read or have expired; inspect Audit execution records." if diagnostics else ""))
                    self.history_info.setToolTip(f"USER storage: {adapter.service.state.locations.user}\n"
                        f"Project association: {adapter.project or 'no-project'}\n"
                        f"Retention: {policy['limits']['retention_days']} days. Cleanup is explicit; opening never enables saving. "
                        "Originals remain subject to existing retention/deletion. No secure-erasure guarantee.")
                    self.history_current.setText(self.current_history_text())
                    self.history_page_label.setText(f"Page {self._history_page + 1} · {len(records)} saved conversations"
                        + (" · end of inspected matches" if len(records) < 60 else " · next page may be empty")
                        + " · title/date search, at most 100 files in this association; unreadable/expired records excluded")
                    for key, control in self.history_limit_values.items():
                        control.setValue(policy["limits"][key])
                    self.update_history_advice()
                    if diagnostics:
                        self.add_card("Local history diagnostics", (("Read diagnostics", "\n".join(diagnostics)),))
                    self.status.setText("Local history loaded. Opening grants no provider authorization.")
                    if self._history_error_operation == "read":
                        self._saving_result = "Local history list loaded successfully."
                        self._history_error_operation = None
                    self.refresh_privacy_display()
                self.run_local(read, show, history="read")
            except Exception:
                self.history_info.setText("History storage is unavailable for this association. Current conversation remains in memory.")
                self.status.setText("History scope unavailable; memory only.")

        def next_history_page(self):
            if not self.local_action_allowed() or len(self._history_records) < 60:
                return
            self._history_page += 1
            self.refresh_history()

        def previous_history_page(self):
            if not self.local_action_allowed() or self._history_page == 0:
                return
            self._history_page -= 1
            self.refresh_history()

        def rename_history(self):
            if not self.local_action_allowed():
                return
            index = self.history_list.currentRow()
            if not 0 <= index < len(self._history_records):
                return
            summary = self._history_records[index]
            title, ok = QInputDialog.getText(self, "Rename saved conversation", "Title (maximum 200 characters):", text=summary.title)
            if not ok:
                return
            adapter = self.backend()
            profile = self.profile.currentText() if self.profile.currentIndex() else None
            def renamed(value):
                before, after = value
                from .assistant_sessions import PRIVATE_FIELDS
                active = {name: getattr(self, name) for name in PRIVATE_FIELDS}
                for private in (active, *(v["private"] for v in self._sessions.values() if v)):
                    record, writes = private["conversation"], private["_history_writes"]
                    if record.conversation_id == after.conversation_id and writes.committed == before:
                        private["conversation"] = replace(record, title=after.title, updated=after.updated)
                        private["_history_writes"] = ConversationWrites(after)
                self.conversation, self._history_writes = active["conversation"], active["_history_writes"]
                self.refresh_session_selector()
                self.refresh_history()
            self.run_local(lambda token: adapter.service.state.rename_conversation(adapter.project,
                summary.conversation_id, title, expected_storage_hash=summary.storage_hash,
                profile_id=profile, cancellation=token), renamed, history=True)

        def open_conversation(self):
            index = self.history_list.currentRow()
            if not 0 <= index < len(self._history_records):
                return
            if not self.local_action_allowed():
                return
            adapter = self.backend()
            identity = self._history_records[index].conversation_id
            if identity in self._sessions:
                self.switch_session(self.session_selector.findData(identity))
                self.status.setText("This conversation is already active. Its unsaved work is preserved; opening sends nothing.")
                return
            if not self.session_transition_allowed(adding=True):
                return
            def show(record):
                # The read has completed; the same one-job coordinator now owns delivery.
                from .assistant_sessions import MAX_RESIDENT_BYTES, resident_bytes
                if resident_bytes((tuple(self._sessions.values()), self.session_snapshot(), record)) > MAX_RESIDENT_BYTES:
                    self.status.setText("Opening exceeds the 32 MiB residence limit. Close another session first; current work is preserved.")
                    return
                self.clear_session(confirmed=True)
                self._sessions.pop(self.conversation.conversation_id, None)
                self.conversation = record
                self._sessions[record.conversation_id] = None
                self.reset_generation_owner()
                self.reset_memory()
                self._history_writes = ConversationWrites(record)
                self.refresh_session_selector()
                for turn in record.turns[-60:]:
                    self.add_card(turn.role + " · historical", (("Saved text (not request context)", turn.text),))
                for turn in record.turns:
                    self.session.append_turn(turn.turn_id, turn.role, turn.text)
                self.navigate(0)
                self.update_context_status()
                self.status.setText("Restored locally. Completed messages are available to follow-ups; sources, consent and validation are not restored.")
            self.run_local(lambda token: adapter.service.state.read_conversation(adapter.project, identity), show, history=True)

        def select_history(self):
            if not self.local_action_allowed():
                return
            turns = self.conversation.turns
            if not turns:
                self.status.setText("This conversation has no prior messages.")
                return
            labels = [f"{i + 1}: {turn.role} · {turn.text[:80]}" for i, turn in enumerate(turns)]
            label, ok = QInputDialog.getItem(self, "Explicit history context", "Pin a message range (overrides automatic replay of its exchange):", labels, editable=False)
            if not ok:
                return
            turn = turns[labels.index(label)]
            span, ok = QInputDialog.getText(self, "Explicit history range", f"Character start:end, end exclusive; full message has {len(turn.text)} characters.",
                text=f"0:{len(turn.text)}")
            if not ok:
                return
            try:
                start, end = (int(v) for v in span.split(":"))
                if not 0 <= start < end <= len(turn.text) or end - start > 12000:
                    raise ValueError
                committed = self._history_writes.committed
                record = self.conversation
                selection = HistorySelection(record, turn.turn_id, start, end, committed == record)
                self.invalidate()
                self._history_selection = tuple(dict.fromkeys((*self._history_selection, selection)))
                self.update_context_status()
            except Exception:
                self.status.setText("Select a valid history excerpt of at most 12000 characters.")

        def clear_history_context(self):
            if self._job is not None or self._active_inputs is not None:
                self.status.setText("Finish or Cancel the active operation before changing History selection.")
                return
            self.invalidate()
            self._history_selection = ()
            self._compaction_selection = ()
            self.update_context_status()

        def manage_profiles(self):
            if not self.local_action_allowed():
                return
            from ..services.llm_profile_service import ProfileConfiguration
            from .llm_profile_editor import ProfileEditor

            existing = getattr(self, "profile_editor", None)
            if existing is not None:
                existing.raise_()
                return
            try:
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                service = ProfileConfiguration(self.backend().service, active_id=identity)
                dialog = ProfileEditor(service, self)
            except Exception as exc:
                self.status.setText(_project_settings_failure_message(exc, self.project.text().strip(),
                    "Profile settings are unreadable or unavailable. Check user/project storage access and schema before retrying."))
                return
            self.profile_editor = dialog
            dialog.setPalette(self.palette())
            def changed():
                self.invalidate()
                self.continuity_route_changed()
                self.refresh_selections()
                self.refresh_models()
            dialog.changed.connect(changed)
            dialog.changed.connect(self.research_page.clear_permission_blocker)
            dialog.use_profile.connect(self.profile.setCurrentText)
            def closed(*_):
                self.profile_editor = None
                if not self.secondary_busy():
                    changed()
            dialog.finished.connect(closed)
            dialog.show()

        def configure_storage(self):
            """Review existing raw permissions; mutate only through StateStore's conditional update."""
            if not self.local_action_allowed():
                return
            try:
                adapter = self.backend()
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                review = adapter.service.state.review_storage_permissions(identity)
            except Exception as exc:
                self.status.setText(_project_settings_failure_message(exc, self.project.text().strip(),
                    "Storage configuration unavailable. Select an existing valid profile and readable settings. "
                    "No permissions changed; open Manage LLM profiles in Settings to create or repair a profile."))
                self.refresh_privacy_display()
                return
            class StorageDialog(QDialog):
                def event(self, event):
                    # The dock owns an Escape shortcut for its children. A modal
                    # review must cancel itself, not hide/cancel its Assistant.
                    if event.type() == QEvent.Type.ShortcutOverride and event.key() == Qt.Key.Key_Escape:
                        event.accept()
                        return True
                    return super().event(event)

            dialog = StorageDialog(self)
            self.sync_surface_palette()
            dialog.setPalette(self.palette())
            dialog.setObjectName("llm_storage_configuration")
            dialog.setWindowTitle("Configure local content storage")
            layout = QVBoxLayout(dialog)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            body = QWidget()
            form = QVBoxLayout(body)

            def explanation(text, name=""):
                label = QLabel(text)
                label.setTextFormat(Qt.TextFormat.PlainText)
                label.setWordWrap(True)
                label.setObjectName(name)
                form.addWidget(label)
                return label

            def flag(value):
                return "Allowed" if value else "Not allowed"

            explanation("Local content storage permissions", "storage_title")
            explanation("USER settings for this account apply across profiles. Each profile and project can further restrict storage. "
                        "These controls do not authorize remote transmission.")
            user_choice = QCheckBox("Allow local content storage for my USER account")
            user_choice.setObjectName("storage_user_permission")
            user_choice.setChecked(review.user_permitted)
            form.addWidget(user_choice)
            explanation(f"Selected existing profile: {review.profile_id}\n"
                        f"Stored profile permission: {flag(review.profile_permitted)}. "
                        f"Current effective permission: {flag(review.effective_permitted)}.")
            profile_choice = QCheckBox("Allow local content storage for this profile")
            profile_choice.setObjectName("storage_profile_permission")
            profile_choice.setChecked(review.profile_permitted)
            form.addWidget(profile_choice)
            foreground = self.question.palette().color(QPalette.ColorRole.Text).name()
            background = self.question.palette().color(QPalette.ColorRole.Base).name()
            for control in (user_choice, profile_choice):
                control.setStyleSheet(f"QCheckBox {{ color: {foreground}; }} "
                    f"QCheckBox::indicator:unchecked {{ border: 1px solid {foreground}; "
                    f"background-color: {background}; border-radius: 3px; }}")
            explanation(f"Project association: {self.project_label.text()}. PROJECT restriction (read-only): "
                + ("no additional denial." if review.project_permitted else
                   "storage denied. This dialog cannot change PROJECT policy; project-policy management is not available here."))
            explanation("History opt-in: " + ("enabled" if review.history_enabled else "OFF")
                + ". It will not change here. Enable History separately before saving a conversation.")
            config = adapter.service.config
            explanation("This is not a History-only permission. It can also permit separately configured generation/embedding "
                "caches and explicit index metadata persistence. No such setting is changed here.\n"
                f"Current cache settings: generation {'ON' if config.use_cache else 'OFF'}; "
                f"embedding {'ON' if config.use_embed_cache else 'OFF'}. Index metadata still requires its separate explicit setting.")
            explanation("Revoking permission prevents future storage under the effective policy. Existing conversations, caches "
                "and index data remain until separately deleted or expired. Provider-side records and backups are not erased. "
                "Stored answers may contain sensitive context. Cache and History retention limits are separate.")
            summary = explanation("", "storage_change_review")
            feedback = explanation("", "storage_configuration_feedback")
            form.addStretch(1)
            scroll.setWidget(body)
            layout.addWidget(scroll, 1)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
            cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
            apply = buttons.addButton("Confirm reviewed changes", QDialogButtonBox.ButtonRole.ActionRole)
            apply.setObjectName("storage_confirm")
            apply.setAutoDefault(False)
            apply.setDefault(False)
            cancel.setDefault(True)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            valid_selection = True

            def refresh_review():
                effective = user_choice.isChecked() and profile_choice.isChecked() and review.project_permitted
                summary.setText(f"Review changes for USER and profile {review.profile_id}:\n"
                    f"USER: {flag(review.user_permitted)} → {flag(user_choice.isChecked())}\n"
                    f"Profile: {flag(review.profile_permitted)} → {flag(profile_choice.isChecked())}\n"
                    f"Effective local storage after confirmation: {flag(effective)}. "
                    "History, remote permissions and cache settings remain unchanged.")
                apply.setEnabled(valid_selection and (user_choice.isChecked() != review.user_permitted
                    or profile_choice.isChecked() != review.profile_permitted))

            def selection_changed(*_):
                nonlocal valid_selection
                valid_selection = False
                feedback.setText("Profile or project changed. Cancel and reopen to review the current configuration.")
                refresh_review()

            def commit():
                if not valid_selection or not self.local_action_allowed():
                    feedback.setText("Configuration cannot be applied during a pending request or after a selection change. "
                                     "Cancel and reopen at a safe boundary.")
                    apply.setEnabled(False)
                    return
                try:
                    current_identity = self.profile.currentText() if self.profile.currentIndex() else None
                    if self.backend() is not adapter or current_identity != identity:
                        raise StateError("storage_review_changed")
                    adapter.service.state.update_storage_permissions(review,
                        user_permitted=user_choice.isChecked() if user_choice.isChecked() != review.user_permitted else None,
                        profile_permitted=profile_choice.isChecked() if profile_choice.isChecked() != review.profile_permitted else None)
                except Exception as exc:
                    changed = isinstance(exc, StateError) and str(exc) == "storage_review_changed"
                    feedback.setText("Configuration changed since review. No update applied; cancel and review again." if changed else
                        "Storage update could not be confirmed. Inspect the refreshed permission status, "
                        "then cancel and review current settings before retrying.")
                    apply.setEnabled(False)
                    user_choice.setEnabled(False)
                    profile_choice.setEnabled(False)
                    self.refresh_privacy_display()
                    return
                self.invalidate()  # Only reached at an inactive boundary; never cancels an active request.
                self._history_error_operation = None
                self._saving_result = "Storage permissions updated. History opt-in is unchanged; saved content was not deleted."
                self.refresh_privacy_display()
                self.status.setText(self._saving_result)
                dialog.accept()

            user_choice.toggled.connect(refresh_review)
            profile_choice.toggled.connect(refresh_review)
            apply.clicked.connect(commit)
            self.profile.currentTextChanged.connect(selection_changed)
            self.project.textChanged.connect(selection_changed)
            refresh_review()
            area = self.screen().availableGeometry()
            dialog.resize(min(540, int(area.width() * .9)), min(680, int(area.height() * .9)))
            cancel.setFocus()
            try:
                dialog.exec()
            finally:
                self.profile.currentTextChanged.disconnect(selection_changed)
                self.project.textChanged.disconnect(selection_changed)
                dialog.deleteLater()

        def enable_history(self):
            if not self.local_action_allowed():
                return
            self.refresh_privacy_display()
            try:
                adapter = self.backend()
                identity = self.profile.currentText() if self.profile.currentIndex() else None
                storage_review = adapter.service.state.review_storage_permissions(identity)
                if not storage_review.effective_permitted:
                    self.status.setText("History opt-in and saving are unchanged. " + self._saving_summary
                        + " Use Configure local content storage to review USER/profile permissions. "
                        "PROJECT restrictions remain read-only.")
                    return
            except Exception:
                self.status.setText("History opt-in unavailable: select a valid profile and readable settings. No changes made.")
                return
            if QMessageBox.question(self, "Enable plaintext local history",
                "Explicitly migrate USER settings v2→v3 if necessary and enable saving for this scope? "
                "Answers may quote sensitive context. Existing payload privacy must also permit saving. "
                "History will never be submitted automatically.") != QMessageBox.StandardButton.Yes:
                return
            if not self.local_action_allowed():
                return
            try:
                if self.backend() is not adapter:
                    raise StateError("storage_review_changed")
                record, writes = self.conversation, self._history_writes
                limits = {key: control.value() for key, control in self.history_limit_values.items()}
                profile_id = self.profile.currentText() if self.profile.currentIndex() else None
                def save(token):
                    state = adapter.service.state
                    if state.review_storage_permissions(profile_id) != storage_review:
                        raise StateError("storage_review_changed")
                    if state.read(c.StateOwner.USER)["schema_version"] == 2:
                        # Absent storage is explicitly created only by this opt-in.
                        if not state._path(c.StateOwner.USER).exists():
                            state.save(c.StateOwner.USER, state.empty(c.StateOwner.USER))
                        state.migrate(c.StateOwner.USER, target_version=3)
                    state.configure_history(adapter.project, enabled=True, limits=limits)
                    return writes.save(state, record, profile_id=profile_id, cancellation=token)
                self.run_local(save, self.history_saved, history=True)
            except Exception:
                self.status.setText("Invalid local history policy; saving unavailable.")

        def history_saved(self, revision):
            self._history_error_operation = None
            self._saving_result = "Conversation saved locally. History is not request context. Showing saved list from page 1."
            self.refresh_privacy_display()
            self._history_page = 0
            self.refresh_history()

        def save_history(self):
            adapter, record, writes = self.backend(), self.conversation, self._history_writes
            profile_id = self.profile.currentText() if self.profile.currentIndex() else None
            self.run_local(lambda token: writes.save(adapter.service.state, record,
                profile_id=profile_id, cancellation=token), self.history_saved, history=True)

        def disable_history(self):
            adapter = self.backend()
            def disabled(value):
                self._history_save_permitted = False
                self._saving_result = "Future saving disabled; existing saved records retained."
                self._history_error_operation = None
                self.refresh_privacy_display()
                self.status.setText("Future saving disabled; existing records retained. Delete is separate.")
            self.run_local(lambda token: adapter.service.state.configure_history(adapter.project, enabled=False), disabled, history=True)

        def purge_history(self):
            adapter = self.backend()
            def report(value):
                self.status.setText(f"Removed {value.removed_records} expired records and "
                    f"{value.removed_temporary_files} owned temporary copies. Remaining temporary copies: "
                    f"{value.remaining_temporary_files} / {value.remaining_temporary_bytes} bytes; "
                    f"orphans requiring reviewed deletion: {value.orphan_temporary_files}; "
                    f"unreadable/corrupt/newer records retained: {value.skipped_records}.")
            self.run_local(lambda token: adapter.service.state.purge_expired_history(adapter.project, details=True), report, history=True)

        def delete_conversation(self, checked=False, *, whole_scope=False, selected=False):
            if not self.local_action_allowed():
                return
            adapter = self.backend()
            identity = None if whole_scope else self.conversation.conversation_id
            if selected:
                index = self.history_list.currentRow()
                if not 0 <= index < len(self._history_records):
                    return
                identity = self._history_records[index].conversation_id
            def review(value):
                scope, inventory = value
                confirmation = QMessageBox(self)
                confirmation.setWindowTitle("Delete exact local history scope")
                confirmation.setTextFormat(Qt.TextFormat.PlainText)
                confirmation.setText(f"USER / {adapter.project or 'no-project'}\n{len(inventory)} history files (including any recovery residue); "
                    f"{sum(item[1] for item in inventory)} bytes\n{scope.selection_id}\n"
                    "Provider records, sources, caches and RAG indices are unchanged. No secure-erasure guarantee.")
                confirmation.setDetailedText(json.dumps(inventory, indent=2))
                confirmation.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                confirmation.setDefaultButton(QMessageBox.StandardButton.No)
                if confirmation.exec() != QMessageBox.StandardButton.Yes:
                    return
                def deleted(value):
                    self.refresh_history()
                    self.status.setText("Reviewed local history deleted. Late append work cannot recreate those records.")
                self.run_local(lambda token: adapter.service.state.delete(scope,
                    confirmed_scope_hash=c.contract_hash(scope)), deleted, history=True)
            self.run_local(lambda token: adapter.service.state.history_deletion(adapter.project, identity), review, history=True)

        def _state_tab(self):
            tab = QWidget()
            layout = QVBoxLayout(tab)
            self.state_info = QPlainTextEdit()
            self.state_info.setReadOnly(True)
            self.state_info.setMaximumHeight(125)
            layout.addWidget(self.state_info)
            self.state_owner = QComboBox()
            self.state_owner.addItems(["user", "project"])
            layout.addWidget(self.state_owner)
            self.state_text = QPlainTextEdit()
            self.state_text.setObjectName("llm_state_text")
            layout.addWidget(self.state_text)
            for text, operation in (("Refresh selections", self.refresh_selections),
                                    ("Export shared state to view", self.export_state),
                                    ("Import reviewed shared state", self.import_state)):
                button = QPushButton(text)
                button.clicked.connect(lambda checked=False, operation=operation:
                    operation() if self.local_action_allowed() else None)
                layout.addWidget(button)
                self._local_buttons.append(button)
            self.delete_category = QComboBox()
            self.delete_category.addItems([category.value for category in c.StateCategory
                if category not in {c.StateCategory.DEFAULT_RESOURCES, c.StateCategory.HISTORY_DRAFTS}])
            self.delete_selection = QLineEdit()
            self.delete_selection.setPlaceholderText("Exact scope: profiles:name, personas:name, generation, embedding, index…")
            layout.addWidget(self.delete_category)
            layout.addWidget(self.delete_selection)
            delete = QPushButton("Review and delete exact scope…")
            delete.clicked.connect(self.delete_state)
            layout.addWidget(delete)
            self.tabs.addTab(tab, "State")

        def export_state(self):
            try:
                self.state_text.setPlainText(self.backend().service.state.export(c.StateOwner(self.state_owner.currentText())))
            except Exception:
                self.status.setText("State export unavailable for the explicit scope.")

        def import_state(self):
            if not self.local_action_allowed():
                return
            self.invalidate()
            if QMessageBox.question(self, "Import shared LLM state",
                "Replace this owner’s shared settings with the reviewed reference-only state?") != QMessageBox.StandardButton.Yes:
                return
            try:
                self.backend().service.state.import_state(c.StateOwner(self.state_owner.currentText()), self.state_text.toPlainText())
                self.refresh_selections()
                self.status.setText("Shared state imported.")
            except Exception:
                self.status.setText("State import rejected or storage unavailable. No fallback store.")

        def delete_state(self):
            if not self.local_action_allowed():
                return
            self.invalidate()
            try:
                adapter = self.backend()
                owner = c.StateOwner(self.state_owner.currentText())
                scope = c.DeletionScope(c.StateContract(owner, c.StateCategory(self.delete_category.currentText())),
                    self.delete_selection.text(), str(adapter.project) if owner is c.StateOwner.PROJECT and adapter.project else None)
                confirmation = QMessageBox(self)
                confirmation.setWindowTitle("Delete exact shared state scope")
                confirmation.setTextFormat(Qt.TextFormat.PlainText)
                confirmation.setText(str(scope) + "\nSources and external credentials are not deleted.")
                confirmation.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                confirmation.setDefaultButton(QMessageBox.StandardButton.No)
                if confirmation.exec() != QMessageBox.StandardButton.Yes:
                    return
                adapter.service.state.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
                self.refresh_selections()
                self.status.setText("Exact shared state scope deleted.")
            except Exception:
                self.status.setText("Scoped deletion rejected or storage unavailable.")

    return ExecutionWidget()
