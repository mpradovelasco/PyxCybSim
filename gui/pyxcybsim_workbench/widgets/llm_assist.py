"""Optional PySide6 widgets for LLM assistance prompt previews."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.llm_assist_service import build_llm_prompt_bundle, summarize_llm_prompt_bundle
from ..viewmodels.llm_assist import LlmAssistMode, LlmAssistRequest, LlmPromptBundle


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
        def shutdown(self):
            self.execution.cancel()

        def hideEvent(self, event):  # noqa: N802
            if cancel_on_hide:
                self.shutdown()
            super().hideEvent(event)

        def closeEvent(self, event):  # noqa: N802
            self.shutdown()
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
                                                current_artifact=current_artifact)
    widget.execution.tabs.addTab(preview, "Offline plan")
    layout.addWidget(widget.execution, 1)
    return widget


def _prompt_preview_text(bundle: LlmPromptBundle) -> str:
    lines = ["Summary:"]
    lines.extend(f"{key}: {value}" for key, value in summarize_llm_prompt_bundle(bundle))
    lines.append("")
    lines.append(bundle.prompt_text)
    return "\n".join(lines)


def _create_execution_widget(*, project_root, mode, service_factory, current_artifact=None):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import (
        QCheckBox,
        QFileDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLayout,
        QLineEdit,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QTabWidget,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    from core.llm import contracts as c
    from core.llm.rag import EmbeddingRecipe
    from core.llm.workflows import WorkflowOutcome

    from ..services.llm_assist_service import (
        WorkbenchAssistance,
        create_assistance_service,
        format_assistance_outcome,
        workflow_freshness_text,
        workflow_sections,
        workflow_source_freshness,
    )
    from ..viewmodels.llm_assist import LlmQuestionInput
    from .llm_execution_worker import LlmExecutionWorker
    from .safe_wheel import form_control_classes

    QComboBox, QSpinBox = form_control_classes()

    factory = service_factory or create_assistance_service

    class SessionCard(QWidget):
        """Keep immutable workflow provenance separate from observed source status."""

        workflow: WorkflowOutcome | None = None

        def refresh_source(self):
            if self.workflow is not None:
                self.freshness = workflow_source_freshness(self.workflow)
                self.source_status.setText(workflow_freshness_text(self.workflow, self.freshness))

    class ExecutionWidget(QWidget):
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
            self._current_preview_heading = None
            self._lifetime = {"job": None}
            # The destruction callback captures no widget, including when the parent dies.
            lifetime = self._lifetime
            self.destroyed.connect(lambda *_: lifetime["job"].cancel() if lifetime["job"] else None)
            layout = QVBoxLayout(self)
            self.tabs = QTabWidget()
            layout.addWidget(self.tabs, 1)
            self.session = QScrollArea()
            self.session.setObjectName("llm_session")
            self.session.setWidgetResizable(True)
            self.session_body = QWidget()
            self.session_layout = QVBoxLayout(self.session_body)
            self.session_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            self.session_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            self.session.setWidget(self.session_body)
            self.tabs.addTab(self.session, "Assistant")
            self.scroll_timer = QTimer(self)
            self.scroll_timer.setSingleShot(True)
            self.scroll_timer.timeout.connect(self.scroll_to_latest)
            form_widget = QWidget()
            form = QFormLayout(form_widget)
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)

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
            self.question.setPlaceholderText("Ask a question or describe the candidate/review you need…")
            self.question.setMinimumHeight(65)
            self.project = line("project", "" if project_root is None else str(project_root))
            self.mode = combo("mode", ["standard", "advanced"])
            self.mode.setCurrentText(mode)
            self.profile = combo("profile", ["(effective default)"])
            self.persona = combo("persona", ["(effective default)"])
            self.custom = editor("custom_system")
            self.target = line("target")
            self.target.textEdited.connect(lambda *_: setattr(self, "_bound_selection", None))
            self.target.setPlaceholderText("Explicit source or new destination (absolute path)")
            self.intent = combo("intent", [intent.value for intent in c.Intent])
            self.user_owned = QCheckBox("I confirm this Python/notebook is user-owned")
            self.user_owned.toggled.connect(self.invalidate)
            self.family = combo("family", ["(automatic)"])
            self.context = editor("context")
            self.output = QSpinBox()
            self.output.setObjectName("llm_output_budget")
            self.output.setRange(1, 100000)
            self.output.setValue(800)
            self.output.valueChanged.connect(self.invalidate)
            for label, control in (("Explicit project (optional)", self.project),
                ("Mode", self.mode), ("Profile", self.profile), ("Persona", self.persona),
                ("Custom system instructions", self.custom), ("Advanced source ownership", self.user_owned),
                ("Prompt family (model specs require a choice)", self.family),
                ("Explicit context text", self.context), ("Output token allowance", self.output)):
                form.addRow(label, control)
            choose = QPushButton("Select artifact…")
            choose.clicked.connect(self.choose_artifact)
            form.addRow(choose)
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
            for label, control in (("Optional RAG", self.rag), ("Evidence files", self.sources),
                ("Embedding dimension", self.dimension), ("Document prefix", self.document_prefix),
                ("Query prefix", self.query_prefix), ("Document task (optional)", self.document_task),
                ("Query task (optional)", self.query_task), ("Generation model windows", self.windows)):
                form.addRow(label, control)
            choose_evidence = QPushButton("Select evidence files…")
            choose_evidence.clicked.connect(self.choose_evidence)
            form.addRow(choose_evidence)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(form_widget)
            self.tabs.addTab(scroll, "Settings / Context")
            self.preview = QPlainTextEdit()
            self.preview.setObjectName("llm_execution_preview")
            self.preview.setReadOnly(True)
            details = QTabWidget()
            details.addTab(self.preview, "Exact preview")
            self.result = QPlainTextEdit()
            self.result.setObjectName("llm_execution_result")
            self.result.setReadOnly(True)
            details.addTab(self.result, "Last result details")
            self.tabs.addTab(details, "Details")
            self._state_tab()
            controls = QHBoxLayout()
            controls.addWidget(self.intent, 1)
            self.current_button = QPushButton("Use current artifact")
            self.current_button.setEnabled(current_artifact is not None)
            self.current_button.clicked.connect(self.use_current_artifact)
            controls.addWidget(self.current_button)
            layout.addLayout(controls)
            layout.addWidget(self.target)
            hint = QLabel("Source is read from disk. Selection never sends. CREATE needs a new destination.")
            hint.setWordWrap(True)
            layout.addWidget(hint)
            layout.addWidget(self.question)
            self.egress = QCheckBox("I confirm remote egress for this exact preview and its destinations")
            self.egress.setObjectName("llm_remote_confirmation")
            self.egress.setEnabled(False)
            self.egress.setToolTip("Applies only to the displayed immutable stage, including RAG stages.")
            self.egress.setText("Confirm remote egress for this exact preview")
            layout.addWidget(self.egress)
            buttons = QHBoxLayout()
            self.prepare_button = QPushButton("Prepare / Review")
            self.prepare_button.setObjectName("llm_prepare")
            self.send_button = QPushButton("Send")
            self.send_button.setObjectName("llm_send")
            self.send_button.setEnabled(False)
            self.cancel_button = QPushButton("Cancel")
            self.cancel_button.setObjectName("llm_cancel")
            self.clear_button = QPushButton("New session")
            self.clear_button.setObjectName("llm_clear_session")
            self.clear_button.clicked.connect(self.clear_session)
            for button in (self.prepare_button, self.send_button, self.cancel_button, self.clear_button):
                buttons.addWidget(button)
            layout.addLayout(buttons)
            self.status = QLabel("Offline. Prepare never contacts a provider.")
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setObjectName("llm_status")
            self.status.setWordWrap(True)
            layout.addWidget(self.status)
            self.prepare_button.clicked.connect(self.prepare_request)
            self.send_button.clicked.connect(self.send)
            self.cancel_button.clicked.connect(self.cancel)
            self.timer = QTimer(self)
            self.timer.setInterval(20)
            self.timer.timeout.connect(self.poll)
            # Retained-source I/O is bounded to 60 cards and is never in poll().
            # Parenting/disconnecting with this widget also protects destruction.
            self.freshness_timer = QTimer(self)
            self.freshness_timer.setInterval(5000)
            self.freshness_timer.timeout.connect(self.refresh_retained_cards)
            self.refresh_selections()

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            self.refresh_retained_cards()
            self.freshness_timer.start()

        def hideEvent(self, event):  # noqa: N802
            self.freshness_timer.stop()
            super().hideEvent(event)

        def refresh_retained_cards(self):
            if self.isVisible():
                for card in self._session_cards:
                    card.refresh_source()

        def add_card(self, title, sections, *, workflow=None):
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
            for index, (name, text) in enumerate(sections):
                toggle = QToolButton()
                toggle.setText(name)
                toggle.setToolTip(name)
                toggle.setCheckable(True)
                toggle.setChecked(index == 0)
                toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
                toggle.setMinimumHeight(26)
                toggle.setArrowType(Qt.ArrowType.DownArrow if index == 0 else Qt.ArrowType.RightArrow)
                # Collapsed sections retain plain data, not expensive text
                # documents/viewports. Construct once on deliberate expansion.
                container = QWidget()
                content = QVBoxLayout(container)
                content.setContentsMargins(0, 0, 0, 0)
                def expand(checked, container=container, content=content, text=text, toggle=toggle):
                    if checked and content.count() == 0:
                        body = QPlainTextEdit()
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
                expand(index == 0)
            self.session_layout.addWidget(card)
            self._session_cards.append(card)
            # Bounded in-memory presentation only; no history is provider context.
            while len(self._session_cards) > 60:
                old = self._session_cards.pop(0)
                self.session_layout.removeWidget(old)
                old.deleteLater()
            self.tabs.setCurrentWidget(self.session)
            self.scroll_timer.start(0)
            return heading

        def scroll_to_latest(self):
            if self._session_cards:
                self.session.verticalScrollBar().setValue(self._session_cards[-1].y())

        def clear_session(self):
            self.invalidate()
            for card in self._session_cards:
                self.session_layout.removeWidget(card)
                card.deleteLater()
            self._session_cards.clear()
            self.question.clear()
            self.status.setText("New in-memory session. Prior turns are never sent implicitly. Last 60 cards retained.")

        def use_current_artifact(self):
            path = current_artifact() if current_artifact is not None else None
            if path:
                self.target.setText(str(path))
                self._bound_selection = str(path)
                self.status.setText("Current artifact selected explicitly. Choose intent, then Prepare / Review.")
            else:
                self.status.setText("Select or open an artifact in the Workbench first.")

        def selection_is_current(self):
            return self._bound_selection is None or str(current_artifact() or "") == self._bound_selection

        def invalidate(self, *_):
            self.shutdown()
            if self._current_preview_heading is not None:
                self._current_preview_heading.setText("Previous preview — expired")
                self._current_preview_heading = None
            self.prepared = self.previous = self.stage_outcome = None
            if hasattr(self, "egress"):
                self.egress.setChecked(False)
                self.egress.setEnabled(False)
                self.send_button.setEnabled(False)
                self.prepare_button.setEnabled(True)
                self.preview.clear()
                self.result.clear()
                self.status.setText("Inputs changed. Prepare and review again.")

        def shutdown(self):
            if hasattr(self, "timer"):
                self.timer.stop()
            if self._job is not None:
                self._job.cancel()
            self._job = self._lifetime["job"] = None
            self.setProperty("execution_active", False)

        def closeEvent(self, event):  # noqa: N802
            self.shutdown()
            super().closeEvent(event)

        def cancel(self):
            self.invalidate()
            self.status.setText("Cancelled. Late results discarded; a new preview is required.")

        def backend(self):
            scope = self.project.text().strip() or None
            if scope != self._scope:
                if scope is not None and not Path(scope).is_absolute():
                    raise ValueError("absolute project required")
                self.adapter = WorkbenchAssistance(factory(None if scope is None else Path(scope)))
                self._scope = scope
            return self.adapter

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

        def inputs(self):
            profile_id = self.profile.currentText() if self.profile.currentIndex() else None
            recipe = None
            windows = ()
            if self.rag.isChecked():
                windows = tuple(json.loads(self.windows.text()).items())
                recipe = EmbeddingRecipe(self.dimension.value(), self.document_prefix.text(),
                    self.query_prefix.text(), self.document_task.text() or None,
                    self.query_task.text() or None)
            return LlmQuestionInput(self.question.toPlainText(), c.Mode(self.mode.currentText()),
                profile_id, self.persona.currentText() if self.persona.currentIndex() else None,
                self.custom.toPlainText(), Path(self.target.text()) if self.target.text() else None,
                self.family.currentText() if self.family.currentIndex() else None,
                self.context.toPlainText(), self.output.value(),
                tuple(Path(p.strip()) for p in self.sources.toPlainText().splitlines() if p.strip())
                if self.rag.isChecked() else (), self.rag.isChecked(), recipe, None,
                c.Intent(self.intent.currentText()), self.user_owned.isChecked(), windows)

        def start_job(self, kind, operation):
            self.shutdown()
            self._job_kind = kind
            self._job = self._lifetime["job"] = LlmExecutionWorker(operation)
            self.setProperty("execution_active", True)
            self.send_button.setEnabled(False)
            self.prepare_button.setEnabled(False)
            self._job.start()
            self.timer.start()

        def prepare_request(self):
            try:
                inputs, adapter = self.inputs(), self.backend()
                previous, outcome = self.previous, self.stage_outcome
                self.prepared = None
                self.egress.setChecked(False)
                self.egress.setEnabled(False)
                self.preview.clear()
                def prepare(token):
                    value = adapter.prepare(inputs, previous=previous, outcome=outcome)
                    return value, adapter.preview_text(value), adapter.preview_summary(value)
                self.add_card("You · " + inputs.intent.value.replace("_", " "), (("Request", inputs.question),))
                self.start_job("prepare", prepare)
                self.status.setText("Preparing selected input; no provider activity.")
            except Exception:
                self.invalidate()
                self.status.setText("Invalid question/state/RAG configuration. Review explicit inputs.")

        def send(self):
            if self.prepared is None or self._job is not None:
                return
            try:
                adapter, prepared = self.backend(), self.prepared
                if self.inputs() != prepared.inputs or not self.selection_is_current():
                    raise ValueError("changed inputs")
                authorization = adapter.service.authorize(prepared.shared, explicit_action=True,
                    remote_egress_confirmed=self.egress.isChecked())
                self.start_job("execute", lambda token: adapter.execute(
                    prepared, authorization, cancellation=token))
                self.status.setText("Executing authorized stage. Cancel remains available.")
            except Exception:
                self.invalidate()
                self.status.setText("Authorization rejected. Prepare and confirm the current preview.")

        def check_selection(self):
            if not self.selection_is_current():
                self._bound_selection = None
                self.invalidate()
                self.status.setText("Workbench selection changed. Explicitly select context and prepare again.")

        def poll(self):
            self.check_selection()
            if self._job is None:
                return
            message = self._job.poll()
            if message is None:
                return
            kind = self._job_kind
            self.shutdown()
            self.prepare_button.setEnabled(True)
            ok, value = message
            if not ok:
                self.invalidate()
                self.status.setText(value)
                self.add_card("Assistant · diagnostic", (("Preparation / execution stopped", value),))
                return
            if kind == "prepare":
                value, review_text, summary = value
                self.prepared = value
                self.preview.setPlainText(review_text)
                self.egress.setChecked(False)
                self.egress.setEnabled(any(r.runtime.locality is c.Locality.REMOTE for r in value.preview.routes))
                self.send_button.setText({c.Action.SEND: "Send", c.Action.BUILD_INDEX: "Build index",
                                          c.Action.QUERY_EMBEDDING: "Embed query"}[value.preview.action])
                self.send_button.setEnabled(not value.preview.diagnostics)
                self._current_preview_heading = self.add_card("Review before sending",
                    (("Consent summary", summary), ("Exact preview / payload", review_text)))
                self.status.setText("Review summary and optional details. Send explicitly authorizes this stage.")
            else:
                self.result.setPlainText(format_assistance_outcome(value))
                sections = (workflow_sections(value) if isinstance(value, WorkflowOutcome) else
                    (("Answer (unvalidated)", value.result.answer),
                     ("Status / provenance", format_assistance_outcome(value))) if hasattr(value, "result") else
                    (("Evidence stage report", format_assistance_outcome(value)),))
                self.add_card("Assistant · reviewable result", sections,
                              workflow=value if isinstance(value, WorkflowOutcome) else None)
                if self._current_preview_heading is not None:
                    self._current_preview_heading.setText("Authorized stage — finished")
                    self._current_preview_heading = None
                status = value.result.status if hasattr(value, "result") else value.status
                if status is c.CompletionStatus.COMPLETED and self.prepared.preview.action is not c.Action.SEND:
                    self.previous, self.stage_outcome = self.prepared, value
                    self.status.setText("Evidence stage completed. Prepare / Preview the next stage, then authorize it.")
                else:
                    self.previous = self.stage_outcome = None
                    self.status.setText(status.value + ". A new preparation is required for another request.")
                self.prepared = None
                self.egress.setChecked(False)
                self.egress.setEnabled(False)

        def choose_artifact(self):
            path, _ = QFileDialog.getOpenFileName(self, "Select explicit artifact")
            if path:
                self.target.setText(path)

        def choose_evidence(self):
            paths, _ = QFileDialog.getOpenFileNames(self, "Select explicit evidence files")
            if paths:
                self.sources.setPlainText("\n".join(paths))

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
                button.clicked.connect(operation)
                layout.addWidget(button)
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
            self.tabs.addTab(tab, "Shared state")

        def export_state(self):
            try:
                self.state_text.setPlainText(self.backend().service.state.export(c.StateOwner(self.state_owner.currentText())))
            except Exception:
                self.status.setText("State export unavailable for the explicit scope.")

        def import_state(self):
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
