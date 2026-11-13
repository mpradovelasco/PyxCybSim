"""Research controls within the existing Assistant. Shared core owns authorization."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from core.llm import contracts as c
from core.llm.context import selection_budget
from core.llm.research import (
    GRANT_REQUESTS,
    GRANT_SECONDS,
    Disclosure,
    ResearchChannel,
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
    "research_invalid_url": "Enter a valid public HTTPS source or publication URL.",
    "research_unsupported_retrieval_url": "Enter a publication URL supported by the selected scientific provider.",
    "research_user_policy_blocks_external_access": "Your user settings disallow remote operations. Review the USER outbound setting in Profile.",
    "research_project_policy_blocks_external_access": "This project disallows remote operations. Review the PROJECT policy under Privacy / capabilities.",
    "research_destination_not_permitted": "Research destination not permitted. Choose a provider in Research settings.",
    "research_general_backend_unavailable": "Configure a general Web provider in Research settings.",
    "research_marginalia_unavailable": "Marginalia’s shared public search is unavailable. Review your provider in Research settings.",
    "research_result_query_mismatch": "The search service returned results for a different query. The results were discarded.",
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
    "research_malformed_results": "The service returned malformed search or publication results.",
    "research_record_identity_mismatch": "The returned publication identifiers conflict with the requested record. No evidence was added.",
    "research_ambiguous_publication": "The service returned duplicate or ambiguous records. No evidence was added.",
    "research_network_unavailable": "The approved HTTPS service was unreachable or TLS verification failed.",
    "research_forbidden_address": "The service resolved to a forbidden network address.",
    "research_cancelled": "Cancelled. An already transmitted request may still be processed by the service.",
    "research_choose_one_publication": "Choose a publication below or give one PMID in your request.",
    "research_content_choice_required": "Choose abstract only or full text for this request.",
    "research_explicit_public_request_required": "Give a single explicit request with public terms or a selected public source.",
    "research_search_terms_required": "Give one PMID or use “Search publications about …” with public search terms.",
    "research_select_current_evidence": "Select a current retrieved excerpt.",
    "research_duplicate_citation_marker": "Choose one capture of each excerpt.",
    "research_selection_over_budget": "This excerpt would exceed the existing context capacity and was left out. Deselect evidence to make room.",
    "research_evidence_scope_changed": "The selected evidence belongs to a previous research session.",
    "research_excerpts_require_question_without_rag": "Use research excerpts with Question. Clear research selection to use other workflows or RAG.",
    "research_full_text_unavailable": "Eligible Europe PMC full-text XML is unavailable for this record. Check the publisher link when available.",
    "research_full_text_provider_unsupported": "The selected scientific provider does not retrieve full text. Check the DOI / publisher link when available.",
    "research_choose_one_document": "Choose one public result or provide its exact HTTPS URL.",
    "research_pdf_mime_mismatch": "The response’s media type and PDF signature disagree. The source was not read.",
    "research_pdf_expected": "The selected link returned a different media type. No PDF text was extracted.",
    "research_pdf_explicit_download_required": "This link serves a PDF. Use “Read PDF at” with the exact URL to apply the PDF limits.",
    "research_document_access_restricted": "The site refused public retrieval. The original link is still available.",
    "research_pdf_signature_invalid": "The response did not contain a valid PDF header. The source was not read.",
    "research_pdf_malformed": "The PDF was downloaded but is incomplete or malformed. The source was not read.",
    "research_pdf_encrypted": "The PDF is encrypted. Open the source link if you have access.",
    "research_pdf_external_content_blocked": "The PDF parser blocked an attempt to load external content.",
    "research_pdf_parser_unavailable": "PDF text extraction is unavailable in this installation. The source link is still available.",
    "research_pdf_resource_limit": "PDF text extraction stopped at its resource limit.",
    "research_pdf_timeout": "PDF text extraction timed out.",
    "research_pdf_parser_failed": "The PDF was downloaded but text extraction failed. The source link is still available.",
    "research_pdf_viewer_unavailable": "The PDF viewer is unavailable. Install the optional pdf-viewer extra.",
    "research_pdf_viewer_failed": "This page could not be displayed. You can still extract readable text.",
    "research_pdf_viewer_busy": "The viewer is still finishing a page. Choose a page again in a moment.",
    "research_pdf_range_invalid": "Choose an inclusive page range within the physical document.",
    "research_pdf_selection_stale": "This PDF selection changed. Extract the current interval again.",
    "research_pdf_source_not_current": "This download expired. Download the PDF again to inspect it.",
    "research_pdf_evidence_over_budget": "The selected text exceeds the PDF evidence limit. Uncheck pages or review the PDF and context limits.",
    "research_searxng_configuration_required": "Set the SearXNG instance and one engine in Research settings.",
    "research_searxng_json_unavailable": "The configured SearXNG instance did not provide usable search JSON.",
    "research_searxng_engine_mismatch": "The instance reported a different engine. The results were discarded.",
    "research_searxng_engine_unavailable": "The selected search engine did not respond.",
    "research_searxng_query_control_unsupported": "Remove exclamation marks from the query. SearXNG can use them to change the search route.",
    "research_full_text_license_unconfirmed": "Full text was received, but its license could not be confirmed for this workflow. You can request the abstract.",
    "research_full_text_structure_limit": "The full-text XML exceeded the supported structure limits.",
    "research_full_text_unsafe_xml": "The full-text XML contained unsupported entity declarations.",
    "research_full_text_malformed": "The service returned unsupported or malformed full-text XML.",
    "research_source_not_current": "This capture expired. Select a current record.",
}


def research_message(code):
    return _MESSAGES.get(code, "Research stopped. Review the current input and the research records in Audit.")


def pdf_link(source):
    if source is None:
        return None
    return source.publisher_pdf_url or (
        source.canonical_url if urlsplit(source.canonical_url).path.lower().endswith(".pdf") else None)


def is_pdf(source):
    return source is not None and source.content_type == "application/pdf"


def is_downloaded_pdf(source):
    return is_pdf(source) and getattr(source, "pdf_page_count", None) is not None and source.section is None


def research_requests_left(remaining):
    return f"{remaining} research request{'s' if remaining != 1 else ''} left"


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


def research_attribution(sources, *, supplied):
    def describe(source):
        if is_pdf(source):
            content = f"Extracted PDF text · {source.section_heading}"
        elif source.section is not None:
            content = f"Retrieved full-text section · {source.section_heading}\nLicense {source.license_url}"
        elif source.status is SourceStatus.DOCUMENT:
            content = "Retrieved public page excerpt"
        else:
            content = "Retrieved abstract"
        return f"[{source.handle}] · {citation_text(source)}\n{content}"

    groups = []
    if sources:
        groups.append("Attributed research sources\n\n" + "\n\n".join(map(describe, sources)))
    cited = {source.identity for source in sources}
    other = [describe(source) for source in supplied if source.identity not in cited]
    if other:
        groups.append("Research evidence supplied with the question\n\n" + "\n\n".join(other))
    return "\n\n".join(groups)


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

    from .assistant_guidance import follow_checkbox_palette
    from .safe_wheel import embedded_reader_class, form_control_classes, form_text_label_class

    Combo, _ = form_control_classes()
    Reader = embedded_reader_class()
    FormTextLabel = form_text_label_class()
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
            self._discovery_question = ""
            self._answer_capture = None
            self._selected = ()
            self._used_sources = set()
            self._last_answer_source_count = 0
            self._last_answer_provider = ""
            self._busy = False
            self._permission_scope = None
            self._pdf_dialog = self._pdf_settings_dialog = None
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
            self.url.setAccessibleName("Publication or public page URL")
            self.url.setPlaceholderText("https://…")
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
            self.channel = Combo()
            self.channel.addItem("Scientific", ResearchChannel.SCHOLARLY)
            self.channel.addItem("General Web", ResearchChannel.WEB)
            self.channel.currentIndexChanged.connect(self.clear_preview)
            form.addRow("Search &type", self.channel)
            self.query.textChanged.connect(self.input_changed)
            self.url.textChanged.connect(self.input_changed)
            self.disclosure.currentIndexChanged.connect(self.clear_preview)
            controls = QGridLayout()
            layout.addLayout(controls)
            self.search = self.button(controls, 0, 0, "Search", self.prepare_search)
            self.grant = self.button(controls, 0, 1, "Allow public research", self.grant_scope)
            self.revoke = self.button(controls, 0, 2, "Revoke", self.revoke_scope)
            self.settings = self.button(controls, 1, 2, "Research settings…", self.open_settings)
            self._settings_dialog = None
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
            follow_checkbox_palette(self.details, self.query)
            self.details.toggled.connect(self.refresh)
            self.details_box = QWidget()
            details_layout = QVBoxLayout(self.details_box)
            details_form = QFormLayout()
            details_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            details_layout.addLayout(details_form)
            self.enabled = QCheckBox("Enable individually reviewed research")
            follow_checkbox_palette(self.enabled, self.query)
            self.enabled.toggled.connect(self.toggle)
            details_layout.addWidget(self.enabled)
            details_form.addRow("Source &URL", self.url)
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
            self.document_url = self.button(actions, 2, 0, "Read public page by URL", self.prepare_document_url)
            self.cancel = self.button(controls, 1, 0, "Cancel research", self.cancel_operation)
            self.results = QListWidget()
            self.results.setAccessibleName("Search results")
            self.results.setMaximumHeight(120)
            self.results.currentItemChanged.connect(self.discovery_changed)
            layout.addWidget(self.results)
            records = QGridLayout()
            layout.addLayout(records)
            self.retrieve = self.button(records, 0, 0, "Get abstract", self.prepare_selected)
            self.full_text = self.button(records, 0, 1, "Get full text", self.prepare_full_text)
            self.open_source = self.button(records, 1, 0, "Open source…", self.open_record)
            self.publisher = self.button(records, 1, 1, "Open DOI / publisher…", lambda: self.open_publisher(self._displayed))
            self.publisher_pdf = self.button(records, 2, 0, "Read publisher PDF", lambda: self.read_pdf_link(self._displayed))
            self.pdf_viewer = self.button(records, 2, 1, "Open downloaded PDF",
                                          lambda: self.open_downloaded_pdf(self._displayed))
            self.pdf_library = self.button(records, 3, 0, "Downloaded PDFs…", self.choose_downloaded_pdf)
            self.open_source.setToolTip("Open the displayed source in your default browser. "
                                        "The browser makes its own request using its settings.")
            self.evidence_label = self.label(layout, "Retrieved evidence · check abstracts, sections or page excerpts")
            self.abstracts = QListWidget()
            self.abstracts.setAccessibleName("Select retrieved abstracts, sections or page excerpts for the next Question")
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
            box = QWidget(assistant.chat_controls)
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
            heading.setStretchFactor(self.chat_permission, 1)
            self.chat_view_sources = QPushButton("View sources")
            self.chat_view_sources.setAutoDefault(False)
            self.chat_view_sources.setCheckable(True)
            self.chat_view_sources.toggled.connect(self.refresh)
            heading.addWidget(self.chat_view_sources)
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
            self.chat_reader.setMinimumHeight(42)
            reading = QWidget()
            self.chat_reader.setWidget(reading)
            reading_layout = QVBoxLayout(reading)
            reading_layout.setContentsMargins(0, 0, 0, 0)
            self.chat_status = self.label(reading_layout)
            self.chat_status.setAccessibleName("Conversation research activity")
            self.chat_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.chat_records = Combo()
            self.chat_records.setAccessibleName("Choose a search result")
            self.chat_records.currentIndexChanged.connect(self.choose_chat_record)
            layout.addWidget(self.chat_records)
            self.chat_sections = Combo()
            self.chat_sections.setAccessibleName("Choose a full-text section")
            self.chat_sections.currentIndexChanged.connect(self.show_chat_source)
            layout.addWidget(self.chat_sections)
            layout.addWidget(self.chat_reader)
            for combo in (self.chat_records, self.chat_sections):
                combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.chat_excerpt = FormTextLabel()
            self.chat_excerpt.setTextFormat(Qt.TextFormat.PlainText)
            self.chat_excerpt.setWordWrap(True)
            self.chat_excerpt.setAccessibleName("Research citation and content in Conversation")
            self.chat_excerpt.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard)
            self.chat_excerpt.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.chat_excerpt.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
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
            self.chat_pdf = self.button(choices, 2, 0, "Read publisher PDF", lambda: self.read_pdf_link(self._chat_source))
            self.chat_pdf_viewer = self.button(choices, 1, 0, "Open downloaded PDF",
                                               lambda: self.open_downloaded_pdf(self._chat_source))
            self.chat_pdf_library = self.button(choices, 3, 0, "Downloaded PDFs…", self.choose_downloaded_pdf)
            selection = QHBoxLayout()
            layout.addLayout(selection)
            selection.addStretch()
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
            if self._pdf_dialog is not None:
                self._pdf_dialog.reject()
            if self._session is not None:
                self._session.close()
            self._session = self._scope = self._preview = self._displayed = None
            self._pending_public = self._running_public = self._chat_source = None
            self._research_draft = self._answer_question = self._discovery_question = self._activity = ""
            self._answer_capture = None
            assistant._lifetime["research"] = None
            self._busy = False
            self._selected = ()
            self._used_sources.clear()
            self._last_answer_source_count = 0
            self._last_answer_provider = ""
            with QSignalBlocker(self.chat_view_sources):
                self.chat_view_sources.setChecked(False)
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
                self.discard_preview("")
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
            source = self._chat_source if request.target is None else None
            if request.operation is ResearchOperation.DOCUMENT and request.target is None:
                if not self.chat_view_sources.isChecked() or source is None or source.pmid is not None:
                    source = None
                elif source.status is SourceStatus.DOCUMENT:
                    self.status.setText("This page is already available. Add or reuse its excerpt in View sources.")
                    self.refresh()
                    return True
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

        def open_settings(self):
            from .assistant_research_settings import show_research_settings

            if self._settings_dialog is not None and self._settings_dialog.isVisible():
                self._settings_dialog.raise_()
                return
            self._settings_dialog = show_research_settings(
                self, assistant.backend().service.state, permission_summary=lambda: self.permission.text(),
                revoke=self.revoke_scope, saved=self.settings_changed)
            self._settings_dialog.destroyed.connect(self.clear_settings_dialog)

        def clear_settings_dialog(self):
            self._settings_dialog = None

        def open_pdf_settings(self):
            from .assistant_pdf_settings import show_pdf_settings

            if self._pdf_settings_dialog is not None and self._pdf_settings_dialog.isVisible():
                self._pdf_settings_dialog.raise_()
                return
            self._pdf_settings_dialog = show_pdf_settings(
                self, assistant.backend().service.state, saved=self.settings_changed)
            self._pdf_settings_dialog.finished.connect(self.clear_pdf_settings_dialog)

        def clear_pdf_settings_dialog(self, _result):
            self._pdf_settings_dialog = None

        def settings_changed(self):
            self.revoke_scope(message="Research settings saved. Review any pending request again.")
            assistant.invalidate()

        def prepare_search(self):
            self.prepare(ResearchOperation.SEARCH, self.query.text(), channel=ResearchChannel(self.channel.currentData()))

        def prepare_url(self):
            self.prepare(ResearchOperation.RETRIEVE, self.url.text())

        def prepare_document_url(self):
            self.prepare(ResearchOperation.DOCUMENT, self.url.text(), channel=ResearchChannel.WEB)

        def prepare_selected(self):
            if self._displayed is not None:
                operation, channel = self.source_operation(self._displayed)
                self.prepare(operation, self._displayed, channel=channel)

        def prepare_full_text(self):
            if self._displayed is not None:
                self.start_public(_PublicAction(ResearchRequest(ResearchOperation.FULL_TEXT, None), self._displayed))

        def read_pdf_link(self, source):
            url = pdf_link(source)
            if url is not None:
                self.start_public(_PublicAction(ResearchRequest(ResearchOperation.DOCUMENT, url,
                                                               channel=ResearchChannel.WEB, expect_pdf=True), source))

        def pdf_reader_available(self):
            return (not assistant.secondary_busy() or (assistant.prepared is not None
                    and assistant._job is None and assistant._consent_prepared is None
                    and assistant.previous is None and assistant._active_inputs is None
                    and getattr(assistant, "continuity_consent_dialog", None) is None))

        def open_downloaded_pdf(self, source):
            if not is_downloaded_pdf(source) or not self.pdf_reader_available():
                return
            if self._pdf_dialog is not None and self._pdf_dialog.isVisible():
                self._pdf_dialog.raise_()
                return
            from .assistant_pdf_viewer import open_pdf_viewer

            session = self.session()
            try:
                session.pdf_bytes(source)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))
                self.refresh()
                return
            selected_range = next((page.pdf_selected_range for page in self._selected
                                   if page.document_revision == source.identity), None)
            self._pdf_dialog = open_pdf_viewer(
                self, session, source,
                selected_range=selected_range,
                invalidate=lambda: self.invalidate_pdf_range(session, source),
                add_to_question=lambda pages: self.add_pdf_pages(session, pages),
                message=research_message)
            self._pdf_dialog.finished.connect(self.clear_pdf_dialog)

        def downloaded_pdfs(self):
            if self._session is None:
                return ()
            return tuple(source for source in self._session.retained_sources if is_downloaded_pdf(source))

        def choose_downloaded_pdf(self):
            from PySide6.QtWidgets import QInputDialog

            downloads = self.downloaded_pdfs()
            if not downloads or not self.pdf_reader_available():
                return
            if len(downloads) == 1:
                self.open_downloaded_pdf(downloads[0])
                return
            labels = tuple(f"{index}. {source.title} · {source.pdf_page_count} pages"
                           for index, source in enumerate(downloads, 1))
            chosen, accepted = QInputDialog.getItem(self, "Downloaded PDFs", "Open a retained document",
                                                    labels, 0, False)
            if accepted:
                self.open_downloaded_pdf(downloads[labels.index(chosen)])

        def clear_pdf_dialog(self, _result):
            self._pdf_dialog = None

        def invalidate_pdf_range(self, session, source):
            if session is not self._session or not self.pdf_reader_available():
                raise ResearchError("research_pdf_selection_stale")
            session.invalidate_pdf_selection(source)
            with QSignalBlocker(self.abstracts):
                for index in reversed(range(self.abstracts.count())):
                    item = self.abstracts.item(index)
                    if item.data(key).document_revision == source.identity:
                        self.abstracts.takeItem(index)
            self._selected = self.checked_sources()
            assistant.invalidate()
            self.refresh()

        def add_pdf_pages(self, session, pages):
            if session is not self._session or not assistant.local_action_allowed():
                raise ResearchError("research_pdf_selection_stale")
            if assistant.intent.currentData() != c.Intent.QUESTION or assistant.rag.isChecked():
                raise ResearchError("research_excerpts_require_question_without_rag")
            chosen = (*self._selected, *(page for page in pages if page not in self._selected))
            session.select(chosen, budget=self.context_budget())
            with QSignalBlocker(self.abstracts):
                for page in pages:
                    for index in range(self.abstracts.count()):
                        item = self.abstracts.item(index)
                        if item.data(key) == page:
                            break
                    else:
                        self.add_source(self.abstracts, page, selectable=True)
                        item = self.abstracts.item(self.abstracts.count() - 1)
                    item.setCheckState(checked)
            self._selected = self.checked_sources()
            assistant.invalidate()
            self.answer_selected()

        def prepare(self, operation, value, *, channel=ResearchChannel.SCHOLARLY):
            disclosure = Disclosure(self.disclosure.currentData())
            if disclosure is Disclosure.PUBLIC:
                source = value if isinstance(value, ResearchSource) else None
                self.start_public(_PublicAction(ResearchRequest(operation, None if source else value,
                                                               channel=channel), source))
                return
            self.clear_permission_blocker()
            if not assistant.local_action_allowed():
                self.status.setText("Finish or cancel the current Assistant request first.")
                return
            self._preview = None
            try:
                self._pending_public = None
                self._preview = self.session().prepare(operation, value, disclosure=disclosure, channel=channel)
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
                session = self.session()
                preview = self._preview if action is not None else None
                if preview is not None and preview.operation is ResearchOperation.DOCUMENT and session.enabled:
                    # This click approves the exact URL independently of a search grant.
                    self._pending_public = None
                    self.dispatch(preview, action=action)
                    self.refresh()
                    return
                grant = session.grant_public(explicit=True, preview=preview, allow_selected_documents=True)
                if action is not None:
                    self._pending_public = None
                    self.dispatch(preview, grant_id=grant.grant_id, action=action)
                else:
                    self.status.setText(f"Public research enabled for {grant.route.label}.")
            except ResearchPermissionError as exc:
                operation = ResearchOperation.SEARCH if action is None else action.request.operation
                self.show_permission_blocker(operation, exc)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))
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
                grant = session.grant_status
                preview = prepare_public_request(session, request, source=action.source, review_disabled=True)
                if grant is None or not grant.matches(preview):
                    self._preview = preview
                    self._pending_public = action
                    self._activity = preview.activity()
                    note = preview.route.recipient_note
                    destination = preview.route.destination
                    scope = (" The grant also covers deliberate reads of public links from searches under this permission."
                             if preview.channel is ResearchChannel.WEB and preview.operation is ResearchOperation.SEARCH
                             else "")
                    self.status.setText(f"Approve this request to {destination}." + scope + (f" {note}" if note else ""))
                else:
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
            self.status.setText(f"Request queued. Waiting for {preview.route.label}.")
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
                    self.status.setText("No content was returned for this source.")
            else:
                self.prune_sources()
                self._last_answer_source_count = 0
                if action is not None and action.draft is not None:
                    self._research_draft = action.draft
                    self._answer_question = action.request.answer_question
                if operation is ResearchOperation.SEARCH:
                    self._discovery_question = "" if action is None else action.request.answer_question
                    self.show_discovered(result.sources)
                    next_action = ("Choose a result to read its page or PDF." if receipt.preview.channel is ResearchChannel.WEB
                                   else "Choose one to get its abstract or full text.")
                    self.status.setText(f"{len(result.sources)} records found. {next_action}")
                else:
                    source = result.sources[0]
                    if action is not None:
                        self._answer_question = action.request.answer_question
                    if self._answer_question:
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
                    elif is_downloaded_pdf(source):
                        self.status.setText("PDF downloaded. Open it to inspect pages and choose what to extract.")
                    elif is_pdf(source):
                        for number in range(1, len(source.sections) + 1):
                            self.add_source(self.abstracts, source.section_capture(number), selectable=True)
                        self.status.setText(
                            "PDF downloaded. Text extracted. Choose a page excerpt to use as evidence."
                            if source.sections else "PDF downloaded. No readable text was extracted.")
                    elif source.status is SourceStatus.DOCUMENT:
                        self.add_source(self.abstracts, source, selectable=True)
                        self.abstracts.setCurrentRow(self.abstracts.count() - 1)
                        self.status.setText("Public page retrieved. Select its excerpt to use in an answer.")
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
                        self._preview = preview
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
                    self.chat_records.addItem("Choose a publication…" if sources[0].pmid else "Choose a page…", None)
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
            found = " · PDF link" if source.status is SourceStatus.DISCOVERED and pdf_link(source) else ""
            return source.title + identity + section + found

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
            availability = Page.full_text_message(source)
            if availability:
                detail += "\n" + availability
            if source.publisher_url:
                detail += f"\nDOI / publisher link {source.publisher_url}"
            if pdf_link(source) and source.status is SourceStatus.DISCOVERED:
                detail += "\nPDF link found. The file has not been downloaded."
            if source.publisher_pdf_url and source.publisher_pdf_url != source.canonical_url:
                detail += f"\nPublisher PDF link {source.publisher_pdf_url} · retrieval not verified by this record"
            if source.content_type:
                detail += f"\n{source.content_type} · {source.content_bytes:,} bytes captured"
            if source.status is SourceStatus.DISCOVERED and source.excerpt:
                detail += "\nSearch snippet · the page has not been retrieved."
            if source.license_url:
                label = "Search result metadata license" if source.status is SourceStatus.DISCOVERED else "License"
                detail += f"\n{label} {source.license_url}"
                if source.status is SourceStatus.FULL_TEXT:
                    detail += "\nBounded body prose. Figures, tables, formulas, supplements and references are omitted."
            if is_downloaded_pdf(source):
                detail += f"\nPDF downloaded · {source.pdf_page_count} physical pages."
                detail += "\nOpen the PDF to inspect its pages and extract a selection."
            elif is_pdf(source) and source.section is None:
                detail += (f"\nPDF downloaded. Text extracted from {len(source.sections)} pages."
                           if source.sections else "\nPDF downloaded. No readable text was extracted.")
                detail += "\nOnly selected page excerpts can be used in an answer."
            elif source.sections:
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
                    self.chat_sections.addItem("Choose a PDF page…" if is_pdf(source) else
                                               "Choose a full-text section…", None)
                    self.chat_sections.setAccessibleName("Choose a PDF page" if is_pdf(source) else
                                                         "Choose a full-text section")
                    for number, section in enumerate(source.sections, 1):
                        self.chat_sections.addItem(f"{number}. {section.heading}", number)
            self.show_chat_source()

        def chat_evidence(self):
            source = self._chat_source
            number = self.chat_sections.currentData()
            return source.section_capture(number) if source is not None and number is not None else source

        def show_chat_source(self):
            source = self.chat_evidence()
            self.chat_excerpt.setText("" if source is None else self.source_content(source))
            self.refresh_conversation(None if self._session is None else self._session.grant_status)

        def resize_chat_reader(self):
            visible = any(not widget.isHidden() for widget in (self.chat_status, self.chat_excerpt))
            self.chat_reader.setVisible(visible)
            if visible:
                reading = self.chat_reader.widget().layout()
                height = reading.heightForWidth(self.chat_reader.viewport().width())
                if height < 0:
                    height = reading.sizeHint().height()
                self.chat_reader.setMaximumHeight(min(160, max(42, height)))

        @staticmethod
        def source_operation(source):
            return ((ResearchOperation.DOCUMENT, ResearchChannel.WEB) if source.pmid is None
                    else (ResearchOperation.RETRIEVE, ResearchChannel.SCHOLARLY))

        def chat_get(self, operation):
            if self._chat_source is not None:
                channel = ResearchChannel.SCHOLARLY
                if operation is ResearchOperation.RETRIEVE:
                    operation, channel = self.source_operation(self._chat_source)
                question = self._discovery_question if operation is ResearchOperation.RETRIEVE else ""
                self.start_public(_PublicAction(ResearchRequest(operation, None, question, channel), self._chat_source))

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
            self._answer_capture = None
            self._answer_question = ""
            with QSignalBlocker(self.chat_view_sources):
                self.chat_view_sources.setChecked(False)
            assistant.navigate(0)
            assistant.question.setFocus()
            assistant.status.setText("Evidence attached. Write or edit your question, then choose Send answer.")
            self.refresh()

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
            if source is not None:
                url = QUrl(source.canonical_url, QUrl.ParsingMode.StrictMode)
                if url.isValid() and url.scheme() == "https" and url.host() and not url.userInfo():
                    QDesktopServices.openUrl(url)

        @staticmethod
        def open_publisher(source):
            if source is not None and source.publisher_url:
                QDesktopServices.openUrl(QUrl(source.publisher_url))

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
                if getattr(source, "pdf_selected_range", None) is not None:
                    return self._session.has_source(source)
                return (source.document_revision or source.identity) in retained

            for widget in (self.results, self.abstracts):
                with QSignalBlocker(widget):
                    for index in reversed(range(widget.count())):
                        if not current(widget.item(index).data(key)):
                            widget.takeItem(index)
            self._used_sources.intersection_update(
                self.abstracts.item(index).data(key).identity for index in range(self.abstracts.count()))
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
            if assistant._job is not None:
                with QSignalBlocker(self.abstracts):
                    item.setCheckState(checked if item.data(key) in self._selected else Qt.CheckState.Unchecked)
                return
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

        def staged_source_count(self):
            return len({source.canonical_url for source in self._selected})

        def clear_selection(self):
            with QSignalBlocker(self.abstracts):
                for index in range(self.abstracts.count()):
                    self.abstracts.item(index).setCheckState(Qt.CheckState.Unchecked)
            self._selected = ()
            self.refresh()

        def complete_answer(self, sources):
            self._last_answer_source_count = len({source.canonical_url for source in sources})
            self._last_answer_provider = self.capture_provider(sources)
            consumed = {source.identity for source in sources}
            self._used_sources.update(consumed)
            self._answer_capture = None
            self._answer_question = ""
            with QSignalBlocker(self.abstracts), QSignalBlocker(self.chat_view_sources):
                for index in range(self.abstracts.count()):
                    item = self.abstracts.item(index)
                    source = item.data(key)
                    if source.identity in consumed:
                        item.setCheckState(Qt.CheckState.Unchecked)
                        item.setText(self.source_label(source) + " · Used")
                self.chat_view_sources.setChecked(False)
            self._selected = self.checked_sources()
            self.refresh()

        def capture_provider(self, sources):
            if self._session is None:
                return ""
            receipt_labels = {receipt.preview.preview_id: receipt.preview.route.label.partition(" · ")[0]
                              for receipt in self._session.receipts}
            labels = {receipt_labels[source.receipt_id] for source in sources if source.receipt_id in receipt_labels}
            return "Multiple providers" if len(labels) > 1 else next(iter(labels), "")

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
                                   f"Effective URL {source.final_url}", f"Capture hash {source.identity}",
                                   f"Excerpt hash {source.excerpt_hash or 'none'}",
                                   "Limits " + ", ".join(source.omissions)]
                        if source.sections and is_pdf(source):
                            details.append("Extracted pages " + ", ".join(section.heading for section in source.sections))
                        if source.publication is not None:
                            details.append(f"Index record {source.publication.source}/{source.publication.record_id}")
                        if source.license_url:
                            label = ("Search result metadata license" if source.status is SourceStatus.DISCOVERED
                                     else "License")
                            details.append(f"{label} {source.license_url}")
                            if source.status is SourceStatus.FULL_TEXT:
                                details.append(f"Captured sections {len(source.sections)}")
                        if source.search_query is not None:
                            details.append(f"Discovery query {source.search_query}")
                        if source.content_type:
                            details.extend((f"Content {source.content_type} · {source.content_bytes} bytes",
                                            f"Content SHA-256 {source.content_sha256}",
                                            f"Redirects {', '.join(source.redirects) or 'none'}"))
                        sections.append((source.status.value, "\n".join(details)))
            if sections:
                assistant.add_card("Internet research · session records", tuple(sections))
                assistant.show_audit_records()

        def refresh(self):
            self.prune_sources()
            session = self._session
            route = self.search_route()
            self.backend.setText("Research is off by default." if session is None else (
                research_message("research_backend_unavailable") if route is None else
                f"{route.label} · {route.destination}" + (" · offline fixture" if route.fixture else "")))
            grant = None if session is None else session.grant_status
            end_reason = "" if session is None else session.grant_end_reason
            permission = ((end_reason or "Public research permission off") if grant is None else
                          f"{grant.route.label} · {research_requests_left(grant.remaining)}")
            self.permission.setText(permission)
            if grant is None:
                expiration = ""
            else:
                minutes, seconds = divmod(session.grant_seconds_remaining(grant), 60)
                expiration = f"Public research permission expires in {minutes}:{seconds:02d}."
                if grant.allow_selected_documents:
                    expiration += " Covers public links from searches made under this permission."
            self.permission.setToolTip(expiration)
            self.permission.setAccessibleDescription(expiration)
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
            self.grant.setVisible(not self._busy and (self._pending_public is not None
                                  or (grant is None and route is not None
                                      and self.channel.currentData() == ResearchChannel.SCHOLARLY)))
            self.grant.setText("Approve this request" if self._pending_public is not None else
                               f"Allow {route.label.split(' · ')[0]}" if route is not None else "Allow public research")
            self.grant.setAccessibleName(self.grant.text())
            self.revoke.setVisible(grant is not None or self._busy)
            self.cancel.setVisible(self._busy or pending or self._pending_public is not None)
            self.audit.setEnabled(preview is not None or (session is not None and bool(session.receipts)))
            usable = self.disclosure.currentData() == Disclosure.PUBLIC or self.enabled.isChecked()
            for control in (self.query, self.url, self.disclosure, self.channel):
                control.setEnabled(not self._busy)
            self.search.setEnabled(usable and not self._busy)
            self.retrieve_url.setEnabled(usable and not self._busy)
            self.document_url.setEnabled(usable and not self._busy)
            self.results.setVisible(bool(self.results.count()))
            self.results.setEnabled(not self._busy)
            source = self._displayed
            has_record = source is not None and source.pmid is not None
            self.retrieve.setText("Get abstract" if has_record else
                                  "Download public PDF" if pdf_link(source) else "Read public page")
            self.retrieve.setAccessibleName(self.retrieve.text())
            self.retrieve.setVisible(source is not None and (source.status is SourceStatus.DISCOVERED
                                     or (has_record and source.status is SourceStatus.MISSING)))
            self.retrieve.setEnabled(usable and not self._busy)
            self.full_text.setVisible(has_record and self.supports_europe_pmc_xml(source)
                                      and source.status is not SourceStatus.FULL_TEXT
                                      and not self.full_text_unavailable(source))
            self.full_text.setEnabled(not self._busy)
            self.open_source.setVisible(self._displayed is not None)
            self.publisher.setVisible(bool(self._displayed and self._displayed.publisher_url))
            self.publisher_pdf.setVisible(bool(has_record and pdf_link(source)))
            self.publisher_pdf.setEnabled(not self._busy)
            self.publisher_pdf.setText("Download publisher PDF")
            self.pdf_viewer.setVisible(is_downloaded_pdf(source))
            self.pdf_viewer.setEnabled(not self._busy and self.pdf_reader_available())
            self.pdf_library.setVisible(bool(self.downloaded_pdfs()))
            self.pdf_library.setEnabled(not self._busy and self.pdf_reader_available())
            self.excerpt.setVisible(self._displayed is not None)
            self.evidence_label.setVisible(bool(self.abstracts.count()))
            self.abstracts.setVisible(bool(self.abstracts.count()))
            self.abstracts.setEnabled(not self._busy)
            count = len(self._selected)
            self.selection_status.setVisible(bool(self.abstracts.count()))
            self.selection_status.setText(self.selection_summary())
            self.chat_remove.setVisible(bool(count))
            self.chat_remove.setEnabled(not self._busy)
            self.answer.setVisible(bool(count))
            self.answer.setEnabled(bool(count) and not self._busy)
            assistant.update_research_badge(count)
            self.refresh_conversation(grant)

        def search_route(self):
            if self._session is None:
                return None
            try:
                return self._session.route_for(ResearchChannel(self.channel.currentData()))
            except ResearchError:
                return None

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
            expanded = self.chat_view_sources.isChecked()
            source = self._chat_source
            downloads = self.downloaded_pdfs()
            has_downloads = bool(downloads)
            has_sources = source is not None or self.chat_records.count() > 1 or has_downloads
            self.chat_view_sources.setVisible(has_sources)
            self.chat_view_sources.setText("Hide sources" if expanded else "View sources")
            self.chat_view_sources.setAccessibleName(self.chat_view_sources.text())
            route = (self._preview.route if self._preview is not None else
                     grant.route if grant is not None else
                     self._session.route if self._session is not None else None)
            provider = "" if route is None else route.label.partition(" · ")[0]
            if self._busy:
                state = "Research in progress"
            elif self._pending_public is not None:
                state = "Permission needed"
            elif self._selected:
                provider = self.capture_provider(self._selected)
                count = self.staged_source_count()
                state = f"{count} source{'s' if count != 1 else ''} attached"
            elif self._last_answer_source_count:
                provider = self._last_answer_provider
                count = self._last_answer_source_count
                state = f"{count} source{'s' if count != 1 else ''} used"
            elif source is not None or self.chat_records.count() > 1:
                first = source if source is not None else self.chat_records.itemData(1)
                provider = self.capture_provider((first,))
                if is_downloaded_pdf(source):
                    state = f"PDF downloaded · {source.pdf_page_count} pages"
                elif is_pdf(source):
                    state = "PDF text ready" if source.sections else "PDF downloaded · no readable text"
                elif source is not None and source.status is not SourceStatus.DISCOVERED:
                    state = {
                        SourceStatus.ABSTRACT: "Abstract ready",
                        SourceStatus.FULL_TEXT: "Full-text sections ready",
                        SourceStatus.DOCUMENT: "Page excerpt ready",
                    }.get(source.status, "Publication record ready")
                else:
                    count = max(1, self.chat_records.count() - 1)
                    state = f"{count} result{'s' if count != 1 else ''}"
            elif has_downloads:
                provider = "Public document"
                state = f"{len(downloads)} downloaded PDF{'s' if len(downloads) != 1 else ''}"
            else:
                state = "Research active" if grant is not None else "Research off"
            remaining = (research_requests_left(grant.remaining) if grant is not None else
                         "" if self._session is None else self._session.grant_end_reason)
            if state == "Research off" and remaining:
                state, remaining = remaining, ""
            self.chat_permission.setText(" · ".join(part for part in (provider, state, remaining) if part))
            self.chat_permission.setToolTip(self.permission.toolTip())
            self.chat_permission.setAccessibleDescription(self.permission.accessibleDescription())
            status = self.status.text()
            if self._busy and self._session is not None and self._session.dispatch_started:
                status = f"Request dispatched. Waiting for {provider}."
            transient = self._busy or self._pending_public is not None
            self.chat_status.setText("\n".join(line for line in
                (self._activity if expanded or transient else "", status) if line))
            warning = bool(status) and not status.startswith(
                ("Public research enabled", "Research settings saved.", "Abstract retrieved.", "Full-text XML received",
                 "Record retrieved.", "Public page retrieved.", "PDF downloaded. Text extracted.",
                 f"{self.results.count()} records found."))
            self.chat_status.setVisible(bool(self.chat_status.text()) and (transient or warning))
            awaiting = self._pending_public is not None and not self._busy
            self.chat_grant.setVisible(awaiting)
            if awaiting:
                operation = self._pending_public.request.operation
                if operation is ResearchOperation.DOCUMENT:
                    self.chat_grant.setText("Allow and download PDF" if self._preview.expect_pdf else
                                            "Allow and read this page")
                    self.chat_grant.setToolTip("Allow one request for this exact URL.")
                else:
                    verb = "search" if operation is ResearchOperation.SEARCH else "retrieve"
                    self.chat_grant.setText(f"Allow {provider} and {verb}")
                    scope = (" Includes selected public links from searches under this permission."
                             if self._pending_public.request.channel is ResearchChannel.WEB else "")
                    self.chat_grant.setToolTip(f"Allow up to {GRANT_REQUESTS} public requests "
                                               f"over {GRANT_SECONDS // 60} minutes in this conversation." + scope)
                self.chat_grant.setAccessibleName(self.chat_grant.text())
            self.chat_cancel.setVisible(self._busy or self._pending_public is not None)
            self.chat_fix.setVisible(self._permission_scope is not None)
            self.chat_records.setVisible(expanded and self.chat_records.count() > 1)
            self.chat_records.setEnabled(not self._busy)
            self.chat_sections.setVisible(expanded and self.chat_sections.count() > 0)
            self.chat_sections.setEnabled(not self._busy)
            self.chat_answer.setEnabled(not self._busy)
            evidence = self.chat_evidence()
            self.chat_excerpt.setVisible(expanded and evidence is not None)
            if evidence is not None and evidence.selectable:
                self.chat_answer.setText("Reuse source" if evidence.identity in self._used_sources else
                    "Add PDF page to question" if is_pdf(evidence) else
                    "Add page excerpt to question" if evidence.status is SourceStatus.DOCUMENT else
                    "Add abstract to question" if evidence.section is None else "Add section to question")
                self.chat_answer.setAccessibleName(self.chat_answer.text())
            self.chat_answer.setVisible(bool(expanded and evidence and evidence.selectable and evidence not in self._selected))
            self.chat_source_heading.setVisible(expanded and source is not None)
            self.chat_source_heading.setText("" if source is None else
                f"{source.status.value.capitalize()} · PMID {source.pmid}" if source.pmid else source.status.value.capitalize())
            unavailable = self.full_text_unavailable(source)
            availability = self.full_text_message(source)
            self.chat_availability.setText(availability)
            self.chat_availability.setVisible(expanded and bool(availability))
            self.chat_abstract.setText(("Download public PDF" if pdf_link(source) else "Read public page")
                                       if source is not None and source.pmid is None else "Get abstract")
            self.chat_abstract.setAccessibleName(self.chat_abstract.text())
            self.chat_abstract.setVisible(bool(expanded and source and source.status in
                                              {SourceStatus.DISCOVERED, SourceStatus.MISSING}))
            self.chat_full.setVisible(bool(expanded and self.supports_europe_pmc_xml(source)
                                           and source.status is not SourceStatus.FULL_TEXT and not unavailable))
            self.chat_abstract.setEnabled(not self._busy)
            self.chat_full.setEnabled(not self._busy)
            publisher = bool(source and source.publisher_url)
            self.chat_open.setVisible(expanded and source is not None and not publisher)
            self.chat_publisher.setVisible(expanded and publisher)
            self.chat_pdf.setVisible(bool(expanded and source and source.pmid and pdf_link(source)))
            self.chat_pdf.setEnabled(not self._busy)
            self.chat_pdf.setText("Download publisher PDF")
            self.chat_pdf_viewer.setVisible(expanded and is_downloaded_pdf(source))
            self.chat_pdf_viewer.setEnabled(not self._busy and self.pdf_reader_available())
            self.chat_pdf_library.setVisible(expanded and has_downloads and not is_downloaded_pdf(source))
            self.chat_pdf_library.setEnabled(not self._busy and self.pdf_reader_available())
            self.resize_chat_reader()

        @staticmethod
        def full_text_unavailable(source):
            metadata = None if source is None else source.publication
            return metadata is not None and (metadata.is_open_access is False or metadata.in_europe_pmc is False)

        @staticmethod
        def full_text_message(source):
            if source is None or source.provider != "europe-pmc" or source.status is SourceStatus.FULL_TEXT:
                return ""
            metadata = source.publication
            if metadata and metadata.in_europe_pmc is False:
                return "Europe PMC full-text XML unavailable. Publisher access is separate."
            if metadata and metadata.is_open_access is False:
                return "Europe PMC did not report open-access eligibility for XML retrieval. Publisher access is separate."
            if metadata and metadata.full_text_eligible:
                return "Europe PMC lists open-access coverage. The XML has not been read."
            return ""

        def supports_europe_pmc_xml(self, source):
            route = None if self._session is None else self._session.route
            return (source is not None and source.pmid is not None and source.provider == "europe-pmc"
                    and route is not None and ResearchOperation.FULL_TEXT in route.operations)

    return Page()
