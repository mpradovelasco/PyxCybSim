"""Research controls within the existing Assistant. Shared core owns authorization."""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote

from core.llm import contracts as c
from core.llm.context import selection_budget
from core.llm.research import (
    GRANT_REQUESTS,
    GRANT_SECONDS,
    Disclosure,
    ResearchError,
    ResearchOperation,
    ResearchPermissionError,
    ResearchSource,
    ResearchStatus,
    SourceStatus,
)
from core.llm.research_request import ResearchRequest, interpret_research, prepare_public_request


@dataclass(frozen=True)
class _PublicAction:
    request: ResearchRequest
    source: ResearchSource | None = None
    draft: str | None = None

_MESSAGES = {
    "research_disabled": "Enable research for this conversation to prepare a request.",
    "research_backend_unavailable": "No Internet research backend is configured.",
    "research_busy": "Finish or cancel the current research operation before requesting another.",
    "research_operation_unsupported": "This backend does not support the selected operation.",
    "research_invalid_query": "Enter a nonempty query of at most 800 UTF-8 bytes without control characters.",
    "research_possible_secret": "Remove possible credentials or sensitive URLs from the query and review it again.",
    "research_invalid_url": "Enter a canonical Europe PMC article URL.",
    "research_unsupported_retrieval_url": "Abstract retrieval supports https://europepmc.org/article/MED/<PMID>.",
    "research_user_policy_blocks_external_access": "Your user settings disallow remote operations. Review the USER outbound setting in Profile.",
    "research_project_policy_blocks_external_access": "This project disallows remote operations. Review the PROJECT policy under Privacy / capabilities.",
    "research_destination_not_permitted": "Research destination not permitted. This conversation supports Europe PMC literature.",
    "research_project_disclosure_required": "Project-derived disclosure requires specific approval. Use Details / Audit in Research to review the exact input.",
    "research_policy_unavailable": "Research policy is unavailable. Review your USER and PROJECT settings.",
    "research_settings_changed": "Research settings changed. Prepare the current request again.",
    "research_grant_unavailable_or_expired": "Public research permission changed or expired. Renew it before continuing.",
    "research_redirect_forbidden": "The service returned a redirect. Research stopped at the approved destination.",
    "research_timeout": "The research request timed out.",
    "research_rate_limited": "The local research rate limit is active. Wait before reviewing another request.",
    "research_quota_or_rate_limit": "The search service rejected the request because of a quota or rate limit.",
    "research_response_too_large": "The response exceeded the byte limit.",
    "research_http_response_too_large": "The response exceeded the HTTP byte limit, which includes framing.",
    "research_content_type_unsupported": "The service returned an unsupported content type.",
    "research_malformed_results": "The service returned malformed bibliographic results.",
    "research_record_identity_mismatch": "The returned publication identifiers conflict with the requested record. No evidence was added.",
    "research_ambiguous_publication": "The service returned duplicate or ambiguous records. No evidence was added.",
    "research_network_unavailable": "The approved HTTPS service was unreachable or TLS verification failed.",
    "research_forbidden_address": "The service resolved to a forbidden network address.",
    "research_cancelled": "Cancelled. An already transmitted request may still be processed by the service.",
    "research_choose_one_publication": "Choose a publication below or give one PMID in your request.",
    "research_content_choice_required": "Choose abstract only or full text for this request.",
    "research_explicit_public_request_required": "Give a single explicit public Europe PMC request when you want to send a query.",
    "research_search_terms_required": "Give one PMID or use “Search publications about …” with public search terms.",
    "research_select_current_evidence": "Select current retrieved abstracts or full-text sections.",
    "research_duplicate_citation_marker": "Choose one capture of each abstract or section.",
    "research_selection_over_budget": "This excerpt would exceed the existing context capacity and was left out. Deselect evidence to make room.",
    "research_evidence_scope_changed": "The selected evidence belongs to a previous research session.",
    "research_excerpts_require_question_without_rag": "Use research excerpts with Question. Clear research selection to use other workflows or RAG.",
    "research_full_text_unavailable": "Full text is unavailable through Europe PMC for this record. You can request the abstract or open the publisher link when available.",
    "research_full_text_license_unconfirmed": "Full text was received, but its license could not be confirmed for this workflow. You can request the abstract.",
    "research_full_text_structure_limit": "The full-text XML exceeded the supported structure limits.",
    "research_full_text_unsafe_xml": "The full-text XML contained unsupported entity declarations.",
    "research_full_text_malformed": "The service returned unsupported or malformed full-text XML.",
    "research_source_not_current": "This capture expired. Select a current record.",
}
_ARTICLE = re.compile(r"https://europepmc\.org/article/[A-Z]{2,5}/[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def research_message(code):
    return _MESSAGES.get(code, "Research stopped. Review the current input and the research records in Audit.")


def citation_text(source):
    publication = source.publication
    identity = " · ".join(part for part in (
        f"PMID {source.pmid}" if source.pmid else "",
        f"PMCID {publication.pmcid}" if publication and publication.pmcid else "",
        f"DOI {source.doi} (indexed)" if source.doi else "") if part)
    lines = [source.title, source.canonical_url, identity]
    if publication is not None:
        journal = " · ".join(part for part in (
            publication.journal, publication.publication_date,
            f"vol. {publication.volume}" if publication.volume else None,
            f"issue {publication.issue}" if publication.issue else None,
            f"pages {publication.pages}" if publication.pages else None) if part)
        lines.extend((publication.authors, journal))
    return "\n".join(line for line in lines if line)


def research_attribution(sources):
    if not sources:
        return "Research attribution\nThe answer used no recognized citation markers."
    citations = (f"[{source.handle}] · {citation_text(source)}\n"
                 + (f"Retrieved full-text section · {source.section_heading}\nLicense {source.license_url}" if source.section is not None
                    else "Retrieved abstract") for source in sources)
    return "Attributed research sources\n\n" + "\n\n".join(citations)


def create_research_page(assistant):
    from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import (
        QCheckBox,
        QFormLayout,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QVBoxLayout,
        QWidget,
    )

    from .safe_wheel import embedded_reader_class, form_control_classes

    Combo, _ = form_control_classes()
    Reader = embedded_reader_class()
    key = Qt.ItemDataRole.UserRole
    checked = Qt.CheckState.Checked

    class Page(QScrollArea):
        def __init__(self):
            super().__init__()
            self.setObjectName("assistant_research")
            self.setWidgetResizable(True)
            self._session = self._scope = self._preview = self._displayed = None
            self._pending_public = self._running_public = self._chat_source = None
            self._running_grant_id = None
            self._activity = ""
            self._research_draft = self._answer_question = ""
            self._answer_capture = None
            self._selected = ()
            self._busy = False
            self._permission_scope = None
            body = QWidget()
            self.setWidget(body)
            layout = QVBoxLayout(body)
            self.backend = self.label(layout)
            form = QFormLayout()
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            layout.addLayout(form)
            self.query = QLineEdit()
            self.query.setAccessibleName("Exact research query")
            self.query.setPlaceholderText("Public search terms")
            self.url = QLineEdit()
            self.url.setAccessibleName("Europe PMC article URL")
            self.url.setPlaceholderText("https://europepmc.org/article/MED/…")
            self.disclosure = Combo()
            self.disclosure.setAccessibleName("Research query disclosure")
            for value, label in (
                (Disclosure.PUBLIC, "Public terms or publication identifiers"),
                (Disclosure.REVIEW_EACH, "Review this exact public request"),
                (Disclosure.PROJECT, "Includes project-derived or confidential text"),
            ):
                self.disclosure.addItem(label, value)
            self.disclosure.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            form.addRow("&Search terms", self.query)
            self.query.textChanged.connect(self.input_changed)
            self.url.textChanged.connect(self.input_changed)
            self.disclosure.currentIndexChanged.connect(self.clear_preview)
            controls = QGridLayout()
            layout.addLayout(controls)
            self.search = self.button(controls, 0, 0, "Search", self.prepare_search)
            self.grant = self.button(controls, 0, 1, "Allow public research", self.grant_scope)
            self.revoke = self.button(controls, 0, 2, "Revoke", self.revoke_scope)
            self.permission = self.label(layout)
            self.operation_activity = self.label(layout)
            self.operation_activity.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.status = self.label(layout)
            self.status.setAccessibleName("Research status")
            self.permission_fix = QPushButton("Open permission settings…")
            self.permission_fix.setAutoDefault(False)
            self.permission_fix.clicked.connect(self.open_permission_settings)
            layout.addWidget(self.permission_fix)
            self.permission_fix.hide()
            self.details = QCheckBox("Details / Audit")
            self.details.setAccessibleName("Expand research details and audit")
            self.details.toggled.connect(self.refresh)
            self.details_box = QWidget()
            details_layout = QVBoxLayout(self.details_box)
            details_form = QFormLayout()
            details_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            details_layout.addLayout(details_form)
            self.enabled = QCheckBox("Enable individually reviewed research")
            self.enabled.toggled.connect(self.toggle)
            details_layout.addWidget(self.enabled)
            details_form.addRow("Article &URL", self.url)
            details_form.addRow("&Disclosure", self.disclosure)
            self.preview = Reader()
            self.preview.setReadOnly(True)
            self.preview.setAccessibleName("Exact research Preview")
            self.preview.setMaximumHeight(125)
            self.preview.hide()
            details_layout.addWidget(self.preview)
            actions = QGridLayout()
            details_layout.addLayout(actions)
            self.send = self.button(actions, 0, 0, "Authorize search", self.execute)
            self.decline = self.button(actions, 0, 1, "Decline", self.deny)
            self.retrieve_url = self.button(actions, 1, 0, "Get abstract by URL", self.prepare_url)
            self.audit = self.button(actions, 1, 1, "Research records", self.show_audit)
            self.cancel = self.button(controls, 1, 0, "Cancel research", self.cancel_operation)
            self.results = QListWidget()
            self.results.setAccessibleName("Discovered literature records")
            self.results.setMaximumHeight(120)
            self.results.currentItemChanged.connect(self.discovery_changed)
            layout.addWidget(self.results)
            records = QGridLayout()
            layout.addLayout(records)
            self.retrieve = self.button(records, 0, 0, "Get abstract", self.prepare_selected)
            self.full_text = self.button(records, 0, 1, "Get full text", self.prepare_full_text)
            self.open_source = self.button(records, 1, 0, "Open source…", self.open_record)
            self.publisher = self.button(records, 1, 1, "Open publisher…", lambda: self.open_publisher(self._displayed))
            self.open_source.setToolTip("Open the displayed Europe PMC record in your default browser. "
                                        "The browser makes its own request using its settings.")
            self.evidence_label = self.label(layout, "Retrieved evidence · check abstracts or sections to use")
            self.abstracts = QListWidget()
            self.abstracts.setAccessibleName("Select retrieved abstracts or sections for the next Question")
            self.abstracts.setMaximumHeight(105)
            self.abstracts.currentItemChanged.connect(self.show_source)
            self.abstracts.itemChanged.connect(self.selected_changed)
            layout.addWidget(self.abstracts)
            self.excerpt = Reader()
            self.excerpt.setReadOnly(True)
            self.excerpt.setAccessibleName("Selected citation and retrieved evidence")
            self.excerpt.setMaximumHeight(145)
            layout.addWidget(self.excerpt)
            self.selection_status = self.label(layout)
            self.answer = QPushButton("Add selected evidence to question")
            self.answer.setAutoDefault(False)
            self.answer.clicked.connect(self.answer_selected)
            layout.addWidget(self.answer)
            layout.addWidget(self.details)
            layout.addWidget(self.details_box)
            layout.addStretch()
            self.build_conversation()
            self._grant_timer = QTimer(self)
            self._grant_timer.setInterval(1500)
            self._grant_timer.timeout.connect(self.refresh)
            self.refresh()

        @staticmethod
        def label(layout, text=""):
            label = QLabel(text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
            return label

        @staticmethod
        def button(layout, row, column, text, callback):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(callback)
            layout.addWidget(button, row, column)
            return button

        def build_conversation(self):
            box = QFrame(assistant.chat_controls)
            box.setFrameShape(QFrame.Shape.StyledPanel)
            box.setObjectName("conversation_research")
            layout = QVBoxLayout(box)
            layout.setContentsMargins(8, 6, 8, 6)
            layout.setSpacing(4)
            heading = QHBoxLayout()
            layout.addLayout(heading)
            self.chat_permission = self.label(heading)
            font = self.chat_permission.font()
            font.setBold(True)
            self.chat_permission.setFont(font)
            heading.addStretch()
            self.chat_revoke = QPushButton("Revoke access")
            self.chat_revoke.setAutoDefault(False)
            self.chat_revoke.clicked.connect(self.revoke_scope)
            heading.addWidget(self.chat_revoke)
            controls = QGridLayout()
            layout.addLayout(controls)
            self.chat_grant = self.button(controls, 0, 0, "Allow Europe PMC", self.grant_scope)
            self.chat_grant.setFont(font)
            self.chat_cancel = self.button(controls, 0, 1, "Cancel research", self.cancel_operation)
            self.chat_fix = self.button(controls, 0, 1, "Permission settings…", self.open_permission_settings)
            self.chat_source_heading = self.label(layout)
            self.chat_source_heading.setFont(font)
            self.chat_availability = self.label(layout)
            self.chat_reader = QScrollArea()
            self.chat_reader.setFrameShape(QFrame.Shape.NoFrame)
            self.chat_reader.setWidgetResizable(True)
            reading = QWidget()
            self.chat_reader.setWidget(reading)
            reading_layout = QVBoxLayout(reading)
            reading_layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self.chat_reader)
            self.chat_status = self.label(reading_layout)
            self.chat_status.setAccessibleName("Conversation research activity")
            self.chat_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.chat_records = Combo()
            self.chat_records.setAccessibleName("Choose a discovered publication")
            self.chat_records.currentIndexChanged.connect(self.choose_chat_record)
            reading_layout.addWidget(self.chat_records)
            self.chat_sections = Combo()
            self.chat_sections.setAccessibleName("Choose a full-text section")
            self.chat_sections.currentIndexChanged.connect(self.show_chat_source)
            reading_layout.addWidget(self.chat_sections)
            for combo in (self.chat_records, self.chat_sections):
                combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.chat_excerpt = Reader()
            self.chat_excerpt.setAccessibleName("Research citation and content in Conversation")
            self.chat_excerpt.setReadOnly(True)
            self.chat_excerpt.setMaximumHeight(115)
            reading_layout.addWidget(self.chat_excerpt)
            choices = QGridLayout()
            layout.addLayout(choices)
            self.chat_abstract = self.button(choices, 0, 0, "Get abstract", lambda: self.chat_get(ResearchOperation.RETRIEVE))
            self.chat_full = self.button(choices, 0, 1, "Get full text", lambda: self.chat_get(ResearchOperation.FULL_TEXT))
            self.chat_answer = self.button(choices, 1, 0, "Add to question", self.use_chat_source)
            self.chat_answer.setFont(font)
            self.chat_answer.setToolTip("Attach the displayed evidence to an editable question. Send answer starts preparation.")
            self.chat_open = self.button(choices, 1, 1, "Open source…", lambda: self.open_source_record(self._chat_source))
            self.chat_publisher = self.button(choices, 1, 1, "Publisher…", lambda: self.open_publisher(self._chat_source))
            selection = QHBoxLayout()
            layout.addLayout(selection)
            self.chat_selection = self.label(selection)
            self.chat_remove = QPushButton("Remove evidence")
            self.chat_remove.setAutoDefault(False)
            self.chat_remove.clicked.connect(self.remove_answer_evidence)
            selection.addWidget(self.chat_remove)
            chat_layout = assistant.chat_controls.layout()
            chat_layout.insertWidget(chat_layout.indexOf(assistant.question) + 1, box)
            assistant.question.textChanged.connect(self.chat_draft_changed)

        def session(self):
            adapter = assistant.backend()
            scope = (adapter, assistant.conversation.conversation_id)
            if self._scope != scope:
                if self._session is not None:
                    self.reset()
                self._session = adapter.new_research_session(conversation_id=scope[1])
                self._scope = scope
                assistant._lifetime["research"] = self._session
            return self._session

        def showEvent(self, event):  # noqa: N802
            try:
                self.session()
                self.refresh()
            except ValueError:
                self.status.setText(research_message("research_policy_unavailable"))
            super().showEvent(event)

        def toggle(self, enabled):
            self.clear_permission_blocker()
            try:
                self.session().enable(enabled)
                self._preview = None
                self.status.clear()
            except ValueError as exc:
                self.status.setText(research_message(str(exc)))
            self.refresh()

        def input_changed(self):
            self.clear_preview()

        def clear_preview(self, *_):
            self.clear_permission_blocker()
            self.discard_preview("Input changed. Review the current request again.")
            self.refresh()

        def discard_preview(self, message):
            if self._session is not None:
                self._session.cancel()
            if self._preview is not None or self._busy or self._pending_public is not None:
                self.status.setText(message)
            self._preview = None
            self._pending_public = None

        def reset(self):
            if self._session is not None:
                self._session.close()
            self._session = self._scope = self._preview = self._displayed = None
            self._pending_public = self._running_public = self._chat_source = None
            self._research_draft = self._answer_question = self._activity = ""
            self._answer_capture = None
            assistant._lifetime["research"] = None
            self._busy = False
            self._selected = ()
            with QSignalBlocker(self.enabled), QSignalBlocker(self.disclosure), QSignalBlocker(self.query), QSignalBlocker(self.url):
                self.enabled.setChecked(False)
                self.disclosure.setCurrentIndex(0)
                self.query.clear()
                self.url.clear()
            with QSignalBlocker(self.abstracts), QSignalBlocker(self.results), QSignalBlocker(self.chat_records):
                self.abstracts.clear()
                self.results.clear()
                self.chat_records.clear()
            self.set_chat_source(None)
            self.excerpt.clear()
            self.clear_permission_blocker()
            self.status.clear()
            self.refresh()

        def chat_draft_changed(self):
            pending = self._pending_public
            if pending is not None and pending.draft is not None:
                self._pending_public = None
                self._activity = ""
                self.status.clear()
                self.refresh()

        def handle_chat_request(self, text):
            try:
                request = interpret_research(text)
            except ResearchError as exc:
                self.clear_preview()
                self.status.setText(research_message(exc.code))
                self.refresh()
                return True
            if request is None:
                return False
            source = self._chat_source if request.target is None and self.chat_records.currentData() else None
            self.start_public(_PublicAction(request, source, text))
            return True

        def clear_permission_blocker(self):
            if self._permission_scope is not None:
                self._permission_scope = None
                self.permission_fix.hide()
                self.chat_fix.hide()
                self.status.clear()
                self.chat_status.setText(self._activity)
                self.chat_status.setVisible(bool(self._activity))

        def show_permission_blocker(self, operation, error):
            self._permission_scope = error.scope
            self.status.setText(f"{operation.value.capitalize()} blocked. {research_message(error.code)}")
            self.permission_fix.show()

        def open_permission_settings(self):
            assistant.manage_profiles()

        def prepare_search(self):
            self.prepare(ResearchOperation.SEARCH, self.query.text())

        def prepare_url(self):
            self.prepare(ResearchOperation.RETRIEVE, self.url.text())

        def prepare_selected(self):
            if self._displayed is not None:
                self.prepare(ResearchOperation.RETRIEVE, self._displayed)

        def prepare_full_text(self):
            if self._displayed is not None:
                self.start_public(_PublicAction(ResearchRequest(ResearchOperation.FULL_TEXT, None), self._displayed))

        def prepare(self, operation, value):
            disclosure = Disclosure(self.disclosure.currentData())
            if disclosure is Disclosure.PUBLIC:
                source = value if isinstance(value, ResearchSource) else None
                self.start_public(_PublicAction(ResearchRequest(operation, None if source else value), source))
                return
            self.clear_permission_blocker()
            if not assistant.local_action_allowed():
                self.status.setText("Finish or cancel the current Assistant request first.")
                return
            self._preview = None
            try:
                self._pending_public = None
                self._preview = self.session().prepare(operation, value, disclosure=disclosure)
                self._activity = self._preview.activity()
                self.status.setText("Review the exact request below. Preparation sends nothing.")
                self.details.setChecked(True)
            except ResearchPermissionError as exc:
                self.show_permission_blocker(operation, exc)
            except ValueError as exc:
                self.status.setText(research_message(str(exc)))
            self.refresh()

        def deny(self):
            self.clear_preview()
            self.status.setText("Research permission declined. Nothing was sent for this Preview.")
            self.refresh()

        def grant_scope(self):
            if not assistant.local_action_allowed():
                return
            action = self._pending_public
            if action is not None and action.draft is not None and action.draft != assistant.question.toPlainText():
                self.chat_draft_changed()
                return
            self.clear_permission_blocker()
            try:
                self.session().grant_public(explicit=True)
            except ResearchPermissionError as exc:
                operation = ResearchOperation.SEARCH if action is None else action.request.operation
                self.show_permission_blocker(operation, exc)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))
            else:
                self.status.setText("Public Europe PMC research is enabled for this conversation.")
                if action is not None:
                    self.start_public(action)
            self.refresh()

        def start_public(self, action):
            self.clear_permission_blocker()
            if not assistant.local_action_allowed():
                return
            self._preview = self._pending_public = None
            self._activity = ""
            try:
                session = self.session()
                request = action.request
                value = request.target if action.source is None else action.source.canonical_url
                if value is None:
                    raise ResearchError("research_choose_one_publication")
                grant = session.grant_status
                if grant is None:
                    if session.route is None:
                        raise ResearchError("research_backend_unavailable")
                    self._pending_public = action
                    self._activity = f"{request.intent.value.capitalize()} · {session.route.label}\n{value}"
                    self.status.setText("Research permission disabled. Allow Europe PMC to send this request.")
                else:
                    preview = prepare_public_request(session, request, source=action.source)
                    self.dispatch(preview, grant_id=grant.grant_id, action=action)
            except ResearchPermissionError as exc:
                self.show_permission_blocker(action.request.operation, exc)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))
            self.refresh()

        def revoke_scope(self, *, message="Research permission revoked. A transmitted request may still be processed."):
            self.clear_permission_blocker()
            if self._session is not None:
                self._session.revoke()
            self._preview = self._pending_public = None
            self.status.setText(message)
            self.refresh()

        def cancel_operation(self):
            self.clear_permission_blocker()
            if self._session is not None:
                self._session.cancel()
            self._preview = self._pending_public = None
            self.status.setText(research_message("research_cancelled"))
            self.refresh()

        def detached(self):
            """Cancel when the containing Assistant invalidates its worker."""
            self._busy = False
            self._running_public = None
            self.cancel_operation()

        def execute(self):
            preview = self._preview
            if (preview is None or preview.disclosure is Disclosure.PUBLIC
                    or not assistant.local_action_allowed()):
                return
            try:
                self.dispatch(preview, project_confirmed=preview.disclosure is Disclosure.PROJECT)
            except ResearchError as exc:
                self.failed(exc.code)

        def dispatch(self, preview, *, grant_id=None, project_confirmed=False, action=None):
            session = self.session()
            authorization = session.authorize(preview, explicit=True, expected_grant_id=grant_id,
                                                project_confirmed=project_confirmed)
            self._preview = preview
            self._busy = True
            self._running_public = action
            self._running_grant_id = grant_id
            self._activity = preview.activity()
            self.status.setText("Request queued. Waiting for Europe PMC.")
            self.refresh()
            # Publish the effective selector on the visible surface before the worker can dispatch.
            if self.isVisible():
                self.widget().layout().activate()
                self.ensureWidgetVisible(self.operation_activity, 0, 0)
                self.operation_activity.repaint()
            if self.chat_reader.isVisible():
                self.chat_reader.widget().layout().activate()
                self.chat_reader.verticalScrollBar().setValue(0)
                self.chat_status.repaint()
            assistant.start_job("research", lambda token: session.execute(preview, authorization,
                cancellation=token, defer_publication=True), self.deliver, activity="Research request in progress…")

        def failed(self, code):
            self._busy = False
            self._preview = self._running_public = None
            self.status.setText(research_message(code))
            self.refresh()

        def deliver(self, result):
            self._busy = False
            self._preview = None
            action, self._running_public = self._running_public, None
            receipt = result.receipt
            operation = receipt.preview.operation
            if receipt.diagnostic:
                self.status.setText(research_message(receipt.diagnostic))
            elif not self.session().publish(result):
                self.status.setText("Research result expired before delivery. Request it again if needed.")
            elif receipt.status is ResearchStatus.EMPTY:
                if operation is ResearchOperation.SEARCH:
                    self.show_discovered(())
                    self.status.setText("No matching records returned.")
                else:
                    self.status.setText("No record was returned for this PMID.")
            else:
                self.prune_sources()
                if action is not None and action.draft is not None:
                    self._research_draft = action.draft
                    self._answer_question = action.request.answer_question
                if operation is ResearchOperation.SEARCH:
                    self.show_discovered(result.sources)
                    self.status.setText(f"{len(result.sources)} records found. Choose one to get its abstract or full text.")
                else:
                    source = result.sources[0]
                    if action is not None and action.request.answer_question:
                        self._answer_capture = source.identity
                    else:
                        self._answer_capture = None
                    self.display_source(source)
                    self.set_chat_source(source)
                    if operation is ResearchOperation.FULL_TEXT_LOOKUP:
                        self.continue_full_text(result, source, action)
                    elif source.status is SourceStatus.FULL_TEXT:
                        for number in range(1, len(source.sections) + 1):
                            self.add_source(self.abstracts, source.section_capture(number), selectable=True)
                        self.status.setText("Full-text XML received. Choose a section to preview or use as evidence.")
                    elif source.status is SourceStatus.ABSTRACT:
                        self.add_source(self.abstracts, source, selectable=True)
                        self.abstracts.setCurrentRow(self.abstracts.count() - 1)
                        self.status.setText("Abstract retrieved.")
                    else:
                        self.status.setText("Record retrieved. This entry has no abstract to select.")
                if (action is not None and action.draft is not None
                        and operation is not ResearchOperation.FULL_TEXT_LOOKUP
                        and any(source.status is not SourceStatus.MISSING for source in result.sources)
                        and assistant.question.toPlainText() == action.draft):
                    # The published result owns the completed research request.
                    with QSignalBlocker(assistant.question):
                        assistant.question.clear()
            if not self._busy:
                outcome = ("Response received" if receipt.response_received else "Dispatch attempted"
                           if receipt.attempted_at else "Request unsent")
                self._activity = f"{receipt.preview.activity()}\n{outcome}"
            self.refresh()

        def continue_full_text(self, result, source, action):
            try:
                session = self.session()
                preview = session.continue_full_text(result)
                grant = session.grant_status
                if grant is None or grant.grant_id != self._running_grant_id:
                    if action is not None:
                        self._pending_public = _PublicAction(action.request, source, action.draft)
                    self.status.setText("Full text is eligible. Renew public permission for the XML request.")
                    return
                self.dispatch(preview, grant_id=grant.grant_id, action=action)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))

        def show_discovered(self, sources):
            with QSignalBlocker(self.results):
                self.results.clear()
                for source in sources:
                    self.add_source(self.results, source)
                self.results.setCurrentRow(0)
            with QSignalBlocker(self.chat_records):
                self.chat_records.clear()
                if sources:
                    self.chat_records.addItem("Choose a publication…", None)
                    for source in sources:
                        self.chat_records.addItem(self.source_label(source), source)
            self.set_chat_source(None)
            item = self.results.currentItem()
            if item is None and self._displayed is not None:
                if self._displayed.status is not SourceStatus.DISCOVERED:
                    return
                item = self.abstracts.currentItem()
            self.display_source(None if item is None else item.data(key))

        @staticmethod
        def add_source(widget, source, *, selectable=False):
            item = QListWidgetItem(Page.source_label(source))
            item.setData(key, source)
            if selectable:
                item.setCheckState(Qt.CheckState.Unchecked)
            widget.addItem(item)

        @staticmethod
        def source_label(source):
            identity = f" · PMID {source.pmid}" if source.pmid else ""
            section = f" · {source.section_heading}" if source.section is not None else ""
            return source.title + identity + section

        def show_source(self, item, _previous):
            if item is not None:
                self.display_source(item.data(key))
            elif self.results.currentItem() is None and self.abstracts.currentItem() is None:
                self.display_source(None)
            self.refresh()

        def discovery_changed(self, item, previous):
            if self._preview is not None or self._busy or self._pending_public is not None:
                self.discard_preview("Selected record changed. Review the current request again.")
            self.show_source(item, previous)

        def display_source(self, source):
            self._displayed = source
            if source is None:
                self.excerpt.clear()
            else:
                self.excerpt.setPlainText(self.source_content(source))

        @staticmethod
        def source_content(source):
            detail = f"{source.status.value.title()}\n{citation_text(source)}"
            if source.license_url:
                detail += f"\nLicense {source.license_url}\nBounded body prose. Figures, tables, formulas, supplements and references are omitted."
            if source.sections:
                detail += f"\n{len(source.sections)} captured body sections."
                if "additional_sections_omitted" in source.omissions:
                    detail += " Additional sections omitted at the capture limit."
            if source.excerpt:
                if source.section_heading:
                    detail += f"\n\n{source.section_heading}"
                detail += "\n\n" + source.excerpt
                if "excerpt_truncated" in source.omissions:
                    detail += "\n\n[Excerpt shortened to the displayed limit.]"
            return detail

        def choose_chat_record(self):
            if self._pending_public is not None:
                self.discard_preview("Publication changed. Request the desired content again.")
            self.set_chat_source(self.chat_records.currentData())
            self.refresh()

        def set_chat_source(self, source):
            self._chat_source = source
            chosen = self.chat_records.currentData()
            if source is None or (chosen is not None and not chosen.matches_publication(source)):
                with QSignalBlocker(self.chat_records):
                    self.chat_records.setCurrentIndex(0)
            with QSignalBlocker(self.chat_sections):
                self.chat_sections.clear()
                if source is not None and source.sections:
                    self.chat_sections.addItem("Choose a full-text section…", None)
                    for number, section in enumerate(source.sections, 1):
                        self.chat_sections.addItem(f"{number}. {section.heading}", number)
            self.show_chat_source()

        def chat_evidence(self):
            source = self._chat_source
            number = self.chat_sections.currentData()
            return source.section_capture(number) if source is not None and number is not None else source

        def show_chat_source(self):
            source = self.chat_evidence()
            self.chat_excerpt.setPlainText("" if source is None else self.source_content(source))
            self.chat_excerpt.setVisible(source is not None)
            self.chat_sections.setVisible(self.chat_sections.count() > 0)
            if source is not None and source.selectable:
                self.chat_answer.setText("Add abstract to question" if source.section is None else "Add section to question")
            self.chat_answer.setVisible(source is not None and source.selectable and source not in self._selected)
            self.resize_chat_reader()

        def resize_chat_reader(self):
            visible = any(not widget.isHidden() for widget in
                          (self.chat_status, self.chat_records, self.chat_sections, self.chat_excerpt))
            self.chat_reader.setVisible(visible)
            if visible:
                height = self.chat_reader.widget().layout().sizeHint().height()
                self.chat_reader.setFixedHeight(min(160, max(42, height)))

        def chat_get(self, operation):
            if self._chat_source is not None:
                self.start_public(_PublicAction(ResearchRequest(operation, None), self._chat_source))

        def use_chat_source(self):
            source = self.chat_evidence()
            if source is None or not source.selectable or not assistant.local_action_allowed():
                return
            for index in range(self.abstracts.count()):
                item = self.abstracts.item(index)
                if item.data(key) == source:
                    break
            else:
                return
            item.setCheckState(checked)
            if source in self._selected:
                self.answer_selected()

        def answer_selected(self):
            if not self._selected or not assistant.local_action_allowed():
                return
            if assistant.intent.currentData() != c.Intent.QUESTION or assistant.rag.isChecked():
                self.status.setText(research_message("research_excerpts_require_question_without_rag"))
                self.refresh()
                return
            draft = assistant.question.toPlainText()
            pending = self._pending_public
            if pending is not None:
                self.discard_preview("")
                self._activity = ""
                if draft == pending.draft:
                    draft = ""
            if not draft.strip() or draft == self._research_draft:
                use_question = any((source.document_revision or source.identity) == self._answer_capture
                                   for source in self._selected)
                assistant.question.setPlainText(self._answer_question if use_question else "")
            assistant.navigate(0)
            assistant.question.setFocus()
            assistant.status.setText("Evidence attached. Write or edit your question, then choose Send answer.")
            self.refresh()

        def is_research_answer_draft(self, draft):
            """A deliberate selection can turn the original retrieval ask into an answer."""
            return bool(self._answer_question and draft == self._answer_question and any(
                (source.document_revision or source.identity) == self._answer_capture for source in self._selected))

        def remove_answer_evidence(self):
            if assistant.local_action_allowed():
                self.clear_selection()
                assistant.invalidate()
                assistant.question.setFocus()

        def open_record(self):
            self.prune_sources()
            self.open_source_record(self._displayed)

        @staticmethod
        def open_source_record(source):
            if source is not None and _ARTICLE.fullmatch(source.canonical_url):
                QDesktopServices.openUrl(QUrl(source.canonical_url))

        @staticmethod
        def open_publisher(source):
            if source is not None and source.doi:
                QDesktopServices.openUrl(QUrl(f"https://doi.org/{quote(source.doi, safe='/')}"))

        def checked_sources(self):
            sources = []
            for index in range(self.abstracts.count()):
                item = self.abstracts.item(index)
                if item.checkState() == checked:
                    sources.append(item.data(key))
            return tuple(sources)

        def prune_sources(self):
            if self._session is None:
                return
            retained = {source.identity for source in self._session.retained_sources}

            def current(source):
                return (source.document_revision or source.identity) in retained

            for widget in (self.results, self.abstracts):
                with QSignalBlocker(widget):
                    for index in reversed(range(widget.count())):
                        if not current(widget.item(index).data(key)):
                            widget.takeItem(index)
            with QSignalBlocker(self.chat_records):
                for index in reversed(range(1, self.chat_records.count())):
                    if not current(self.chat_records.itemData(index)):
                        self.chat_records.removeItem(index)
            if self._displayed is not None and not current(self._displayed):
                self.display_source(None)
            if self._chat_source is not None and not current(self._chat_source):
                self.set_chat_source(None)
            sources = self.checked_sources()
            if sources != self._selected:
                self._selected = sources
                assistant.invalidate()
                self.status.setText("A selected capture expired. Review the remaining evidence before preparing.")

        def selected_changed(self, item):
            sources = self.checked_sources()
            if item.checkState() == checked:
                try:
                    self.session().select(sources, budget=self.context_budget())
                except ResearchError as exc:
                    with QSignalBlocker(self.abstracts):
                        item.setCheckState(Qt.CheckState.Unchecked)
                    self.status.setText(research_message(exc.code))
                    self.refresh()
                    return
            if sources != self._selected:
                self._selected = sources
                assistant.invalidate()
            self.refresh()

        def selection(self):
            return None if not self._selected else self.session().select(self._selected, budget=self.context_budget())

        def context_budget(self):
            return selection_budget(assistant.budget_policy(), assistant.backend().service.budget)

        def has_selection(self):
            return bool(self._selected)

        def clear_selection(self):
            with QSignalBlocker(self.abstracts):
                for index in range(self.abstracts.count()):
                    self.abstracts.item(index).setCheckState(Qt.CheckState.Unchecked)
            self._selected = ()
            self.refresh()

        def show_audit(self):
            receipts = () if self._session is None else self._session.receipts
            sections = []
            if self._preview is not None:
                sections.append(("Current request", self._preview.review(audit=True)))
            if receipts:
                for receipt in receipts[-8:]:
                    sections.append((receipt.preview.operation.value.title(), receipt.audit()))
                    for source in self._session.receipt_sources(receipt):
                        details = [citation_text(source), f"Observed {source.observed_at}",
                                   f"Final API URL {source.final_url}", f"Capture hash {source.identity}",
                                   f"Excerpt hash {source.excerpt_hash or 'none'}",
                                   "Limits " + ", ".join(source.omissions)]
                        if source.publication is not None:
                            details.append(f"Index record {source.publication.source}/{source.publication.record_id}")
                        if source.license_url:
                            details.extend((f"License {source.license_url}", f"Captured sections {len(source.sections)}"))
                        if source.search_query is not None:
                            details.append(f"Discovery query {source.search_query}")
                        sections.append((source.status.value, "\n".join(details)))
            if sections:
                assistant.add_card("Internet research · session records", tuple(sections))
                assistant.show_audit_records()

        def refresh(self):
            self.prune_sources()
            session = self._session
            route = None if session is None else session.route
            self.backend.setText("Research is off by default." if session is None else (
                research_message("research_backend_unavailable") if route is None else
                f"{route.label} · {route.destination}" + (" · offline fixture" if route.fixture else "")))
            grant = None if session is None else session.grant_status
            permission = ("Europe PMC research off" if grant is None else
                          f"Europe PMC research active · {grant.remaining} left")
            self.permission.setText(f"{permission} · {GRANT_REQUESTS} public requests / {GRANT_SECONDS // 60} min")
            self.chat_permission.setText(self.permission.text() if self._pending_public is not None else permission)
            self.operation_activity.setText(self._activity)
            self.operation_activity.setVisible(bool(self._activity))
            if grant is not None or self._busy:
                if not self._grant_timer.isActive():
                    self._grant_timer.start()
            else:
                self._grant_timer.stop()
            preview = self._preview
            pending = preview is not None and preview.disclosure is not Disclosure.PUBLIC and not self._busy
            self.details_box.setVisible(self.details.isChecked())
            self.preview.setVisible(preview is not None)
            if preview is not None:
                review = preview.review()
                if self.preview.toPlainText() != review:
                    self.preview.setPlainText(review)
                operation = preview.operation.value
                self.send.setText(f"Approve project disclosure · {operation}" if preview.disclosure is Disclosure.PROJECT
                                  else f"Authorize {operation}")
            elif not self.preview.document().isEmpty():
                self.preview.clear()
            self.send.setVisible(pending)
            self.decline.setVisible(pending)
            self.grant.setVisible(grant is None and not self._busy)
            self.revoke.setVisible(grant is not None or self._busy)
            self.cancel.setVisible(self._busy or pending or self._pending_public is not None)
            self.audit.setEnabled(preview is not None or (session is not None and bool(session.receipts)))
            usable = self.disclosure.currentData() == Disclosure.PUBLIC or self.enabled.isChecked()
            for control in (self.query, self.url, self.disclosure, self.search, self.retrieve_url):
                control.setEnabled(not self._busy)
            self.search.setEnabled(usable and not self._busy)
            self.retrieve_url.setEnabled(usable and not self._busy)
            self.results.setVisible(bool(self.results.count()))
            self.results.setEnabled(not self._busy)
            source = self._displayed
            has_record = source is not None and source.pmid is not None
            self.retrieve.setVisible(has_record and source.status is not SourceStatus.ABSTRACT)
            self.retrieve.setEnabled(usable and not self._busy)
            self.full_text.setVisible(has_record and source.status is not SourceStatus.FULL_TEXT
                                      and not self.full_text_unavailable(source))
            self.full_text.setEnabled(not self._busy)
            self.open_source.setVisible(self._displayed is not None)
            self.publisher.setVisible(bool(self._displayed and self._displayed.doi))
            self.excerpt.setVisible(self._displayed is not None)
            self.evidence_label.setVisible(bool(self.abstracts.count()))
            self.abstracts.setVisible(bool(self.abstracts.count()))
            self.abstracts.setEnabled(not self._busy)
            count = len(self._selected)
            self.selection_status.setVisible(bool(self.abstracts.count()))
            self.selection_status.setText(self.selection_summary())
            self.chat_selection.setText(f"Evidence attached · {count} excerpt{'s' if count != 1 else ''}" if count else "")
            self.chat_selection.setVisible(bool(count))
            self.chat_remove.setVisible(bool(count))
            self.chat_remove.setEnabled(not self._busy)
            self.answer.setVisible(bool(count))
            self.answer.setEnabled(bool(count) and not self._busy)
            assistant.update_research_badge(count)
            self.refresh_conversation(grant)

        def selection_summary(self):
            if not self._selected:
                return "No evidence selected."
            try:
                selection = self.selection()
            except ResearchError:
                return (f"{len(self._selected)} staged excerpts. Review the selected evidence and "
                        "context capacity before preparing your Question.")
            sources = len({source.canonical_url for source in selection.sources})
            prepared = assistant.prepared
            admitted = (prepared is not None and prepared.inputs.research is not None
                        and prepared.inputs.research.manifest_hash == selection.manifest_hash)
            state = "Admitted to prepared Question" if admitted else "Selected for next Question · preparation pending"
            shortened = sum("excerpt_truncated" in source.omissions for source in selection.sources)
            omitted = f" · {shortened} shortened at capture" if shortened else ""
            return (f"{state} · {sources} sources · {len(selection.sources)} excerpts · "
                    f"{selection.context_characters:,} of {self.context_budget().max_total_chars:,} context characters"
                    f"{omitted}")

        def refresh_conversation(self, grant):
            status = self.status.text()
            if self._busy and self._session is not None and self._session.dispatch_started:
                status = "Request dispatched. Waiting for Europe PMC."
            self.chat_status.setText("\n".join(line for line in (self._activity, status) if line))
            self.chat_status.setVisible(bool(self.chat_status.text()))
            awaiting = grant is None and self._pending_public is not None and not self._busy
            self.chat_grant.setVisible(awaiting)
            if awaiting:
                verb = "search" if self._pending_public.request.operation is ResearchOperation.SEARCH else "retrieve"
                self.chat_grant.setText(f"Allow Europe PMC and {verb}")
                self.chat_grant.setToolTip(f"Send this request. Allow up to {GRANT_REQUESTS} public requests "
                                           f"over {GRANT_SECONDS // 60} minutes in this conversation.")
            self.chat_revoke.setVisible(grant is not None or self._busy)
            self.chat_cancel.setVisible(self._busy or self._pending_public is not None)
            self.chat_fix.setVisible(self._permission_scope is not None)
            self.chat_records.setVisible(self.chat_records.count() > 1)
            self.chat_records.setEnabled(not self._busy)
            self.chat_sections.setEnabled(not self._busy)
            self.chat_answer.setEnabled(not self._busy)
            source = self._chat_source
            evidence = self.chat_evidence()
            self.chat_answer.setVisible(bool(evidence and evidence.selectable and evidence not in self._selected))
            self.chat_source_heading.setVisible(source is not None)
            self.chat_source_heading.setText("" if source is None else
                f"{source.status.value.capitalize()} · PMID {source.pmid}" if source.pmid else source.status.value.capitalize())
            unavailable = self.full_text_unavailable(source)
            self.chat_availability.setText("Full text unavailable through Europe PMC." if unavailable else "")
            self.chat_availability.setVisible(unavailable)
            self.chat_abstract.setVisible(bool(source and source.pmid and source.status is not SourceStatus.ABSTRACT))
            self.chat_full.setVisible(bool(source and source.pmid and source.status is not SourceStatus.FULL_TEXT
                                           and not unavailable))
            self.chat_abstract.setEnabled(not self._busy)
            self.chat_full.setEnabled(not self._busy)
            publisher = unavailable and source.doi is not None
            self.chat_open.setVisible(source is not None and not publisher)
            self.chat_publisher.setVisible(publisher)
            self.resize_chat_reader()

        @staticmethod
        def full_text_unavailable(source):
            metadata = None if source is None else source.publication
            return metadata is not None and (metadata.is_open_access is False or metadata.in_europe_pmc is False)

    return Page()
