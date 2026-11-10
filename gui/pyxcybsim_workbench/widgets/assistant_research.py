"""Research controls within the existing Assistant. Shared core owns authorization."""
from __future__ import annotations

import re

from core.llm.research import (
    GRANT_REQUESTS,
    GRANT_SECONDS,
    MAX_SELECTED,
    Disclosure,
    ResearchError,
    ResearchOperation,
    ResearchPermissionError,
    ResearchStatus,
    SourceStatus,
)

_MESSAGES = {
    "research_disabled": "Enable research for this conversation to prepare a request.",
    "research_backend_unavailable": "No Internet research backend is configured.",
    "research_operation_unsupported": "This backend does not support the selected operation.",
    "research_invalid_query": "Enter a nonempty query of at most 800 UTF-8 bytes without control characters.",
    "research_possible_secret": "Remove possible credentials or sensitive URLs from the query and review it again.",
    "research_invalid_url": "Enter a canonical Europe PMC article URL.",
    "research_unsupported_retrieval_url": "Abstract retrieval supports https://europepmc.org/article/MED/<PMID>.",
    "research_permission_denied": "USER, PROJECT or the selected profile blocks remote access. Review Privacy / capabilities.",
    "research_profile_unavailable": "Select a configured Assistant profile and review its privacy settings.",
    "research_settings_changed": "The settings changed. Review a new research Preview.",
    "research_grant_unavailable_or_expired": "The reviewed public-data permission changed or expired. Review the exact request again.",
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
    "research_select_current_abstracts": "Select up to four current retrieved abstracts.",
    "research_duplicate_citation_marker": "Choose one retrieved excerpt per PMID.",
    "research_evidence_scope_changed": "The selected abstracts belong to a previous research session.",
    "research_excerpts_require_question_without_rag": "Use research excerpts with Question. Clear research selection to use other workflows or RAG.",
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
    citations = (f"[{source.handle}] · {citation_text(source)}\nRetrieved abstract" for source in sources)
    return "Attributed research sources\n\n" + "\n\n".join(citations)


def create_research_page(assistant):
    from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import (
        QCheckBox,
        QFormLayout,
        QGridLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QVBoxLayout,
        QWidget,
    )

    from .safe_wheel import form_control_classes

    Combo, _ = form_control_classes()
    key = Qt.ItemDataRole.UserRole
    checked = Qt.CheckState.Checked

    class Page(QScrollArea):
        def __init__(self):
            super().__init__()
            self.setObjectName("assistant_research")
            self.setWidgetResizable(True)
            self._session = self._scope = self._preview = self._displayed = None
            self._rendered_approval = None
            self._selected = ()
            self._busy = False
            self._permission_scope = None
            body = QWidget()
            self.setWidget(body)
            layout = QVBoxLayout(body)
            self.enabled = QCheckBox("Enable Internet research for this conversation")
            self.enabled.toggled.connect(self.toggle)
            layout.addWidget(self.enabled)
            self.backend = self.label(layout)
            self.label(layout, "Europe PMC covers biomedical and life-science literature. Full text, PDF and general web search are unavailable here.")
            form = QFormLayout()
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            layout.addLayout(form)
            self.query = QLineEdit()
            self.query.setAccessibleName("Exact research query")
            self.url = QLineEdit()
            self.url.setAccessibleName("Europe PMC article URL")
            self.url.setPlaceholderText("https://europepmc.org/article/MED/…")
            self.disclosure = Combo()
            self.disclosure.setAccessibleName("Research query disclosure")
            for value, label in (
                (Disclosure.REVIEW_EACH, "Review this exact request"),
                (Disclosure.PUBLIC, "I confirm this input contains only public data"),
                (Disclosure.PROJECT, "Includes project-derived or confidential text"),
            ):
                self.disclosure.addItem(label, value)
            self.disclosure.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            form.addRow("&Search terms", self.query)
            form.addRow("Article &URL", self.url)
            form.addRow("&Disclosure", self.disclosure)
            self.query.textChanged.connect(self.input_changed)
            self.url.textChanged.connect(self.input_changed)
            self.disclosure.currentIndexChanged.connect(self.clear_preview)
            controls = QGridLayout()
            layout.addLayout(controls)
            self.search = self.button(controls, 0, 0, "Review search", self.prepare_search)
            self.retrieve_url = self.button(controls, 0, 1, "Review URL", self.prepare_url)
            self.status = self.label(layout)
            self.status.setAccessibleName("Research status")
            self.permission_fix = QPushButton("Open permission settings…")
            self.permission_fix.setAutoDefault(False)
            self.permission_fix.clicked.connect(self.open_permission_settings)
            layout.addWidget(self.permission_fix)
            self.permission_fix.hide()
            self.preview = QPlainTextEdit()
            self.preview.setReadOnly(True)
            self.preview.setAccessibleName("Exact research Preview")
            self.preview.setMaximumHeight(125)
            self.preview.hide()
            layout.addWidget(self.preview)
            actions = QGridLayout()
            layout.addLayout(actions)
            self.send = self.button(actions, 0, 0, "Authorize search", self.execute)
            self.decline = self.button(actions, 0, 1, "Decline", self.deny)
            self.grant = self.button(actions, 1, 0,
                f"Allow {GRANT_REQUESTS} public requests for {GRANT_SECONDS // 60} min", self.grant_scope)
            self.revoke = self.button(actions, 1, 1, "Revoke research permission", self.revoke_scope)
            self.cancel = self.button(actions, 2, 0, "Cancel research", self.cancel_operation)
            self.audit = self.button(actions, 2, 1, "Research records", self.show_audit)
            self.permission = self.label(layout)
            self.label(layout, "Discovered records · metadata")
            self.results = QListWidget()
            self.results.setAccessibleName("Discovered literature records")
            self.results.setMaximumHeight(120)
            self.results.currentItemChanged.connect(self.discovery_changed)
            layout.addWidget(self.results)
            records = QGridLayout()
            layout.addLayout(records)
            self.retrieve = self.button(records, 0, 0, "Review selected abstract", self.prepare_selected)
            self.open_source = self.button(records, 0, 1, "Open record in default browser…", self.open_record)
            self.open_source.setToolTip("Open the displayed Europe PMC record in your default browser. "
                                        "The browser makes its own request using its settings.")
            self.label(layout, "Retrieved abstracts · check excerpts to use in your next answer")
            self.abstracts = QListWidget()
            self.abstracts.setAccessibleName("Select retrieved abstracts for the next Question")
            self.abstracts.setMaximumHeight(105)
            self.abstracts.currentItemChanged.connect(self.show_source)
            self.abstracts.itemChanged.connect(self.selected_changed)
            layout.addWidget(self.abstracts)
            self.excerpt = QPlainTextEdit()
            self.excerpt.setReadOnly(True)
            self.excerpt.setAccessibleName("Selected bibliographic details and abstract excerpt")
            self.excerpt.setMaximumHeight(145)
            layout.addWidget(self.excerpt)
            self.selection_status = self.label(layout)
            self.answer = QPushButton("Back to Question with selected excerpts")
            self.answer.setAutoDefault(False)
            self.answer.clicked.connect(lambda: assistant.navigate(0))
            layout.addWidget(self.answer)
            layout.addStretch()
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
                self.status.setText(research_message("research_profile_unavailable"))
            super().showEvent(event)

        def hideEvent(self, event):  # noqa: N802
            self._grant_timer.stop()
            super().hideEvent(event)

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
            self.reset_disclosure()
            self.clear_preview()

        def clear_preview(self, *_):
            self.clear_permission_blocker()
            self.discard_preview("Input changed. Review the current request again.")
            self.refresh()

        def reset_disclosure(self):
            with QSignalBlocker(self.disclosure):
                self.disclosure.setCurrentIndex(0)

        def discard_preview(self, message):
            if self._session is not None:
                self._session.cancel()
            if self._preview is not None or self._busy:
                self.status.setText(message)
            self._preview = None

        def reset(self):
            if self._session is not None:
                self._session.close()
            self._session = self._scope = self._preview = self._displayed = None
            assistant._lifetime["research"] = None
            self._busy = False
            self._selected = ()
            with QSignalBlocker(self.enabled), QSignalBlocker(self.disclosure), QSignalBlocker(self.query), QSignalBlocker(self.url):
                self.enabled.setChecked(False)
                self.disclosure.setCurrentIndex(0)
                self.query.clear()
                self.url.clear()
            with QSignalBlocker(self.abstracts), QSignalBlocker(self.results):
                self.abstracts.clear()
                self.results.clear()
            self.excerpt.clear()
            self.clear_permission_blocker()
            self.status.clear()
            self.refresh()

        def profile_changed(self, *_):
            if self._session is not None and self._session.enabled:
                self.revoke_scope(message="Assistant profile changed. Review the research request again.")

        def clear_permission_blocker(self):
            if self._permission_scope is not None:
                self._permission_scope = None
                self.permission_fix.hide()
                self.status.clear()

        def show_permission_blocker(self, operation, error):
            self._permission_scope = error.scope
            self.permission_fix.setText("Choose Assistant profile…" if error.scope == "profile" else
                                        "Open permission settings…")
            if error.scope == "profile":
                profile = f"Profile {error.profile_id}" if error.profile_id else "The selected Assistant profile"
                detail = f"{profile} disallows remote operations. Choose a profile that allows them."
            elif error.scope == "user":
                detail = "Your user settings disallow remote operations. In Profile, review Allow remote operations in user settings."
            else:
                detail = "This project disallows remote operations. Review the inherited restriction under Privacy / capabilities."
            self.status.setText(f"{operation.value.title()} blocked. {detail}")
            self.permission_fix.show()

        def open_permission_settings(self):
            if self._permission_scope == "profile":
                assistant.navigate(1)
                assistant.profile.setFocus()
            else:
                assistant.manage_profiles()

        def prepare_search(self):
            self.prepare(ResearchOperation.SEARCH, self.query.text())

        def prepare_url(self):
            self.prepare(ResearchOperation.RETRIEVE, self.url.text())

        def prepare_selected(self):
            item = self.results.currentItem()
            if item is not None:
                self.prepare(ResearchOperation.RETRIEVE, item.data(key))

        def prepare(self, operation, value):
            self.clear_permission_blocker()
            if not assistant.local_action_allowed():
                self.status.setText("Finish or cancel the current Assistant request first.")
                return
            self._preview = None
            try:
                profile_id = assistant.profile.currentText() if assistant.profile.currentIndex() else None
                self._preview = self.session().prepare(operation, value,
                    disclosure=Disclosure(self.disclosure.currentData()), profile_id=profile_id)
                self.status.setText("Review the exact request below. Preparation sends nothing.")
            except ResearchPermissionError as exc:
                self.show_permission_blocker(operation, exc)
            except ValueError as exc:
                self.status.setText(research_message(str(exc)))
            self.refresh()

        def deny(self):
            self.clear_preview()
            self.status.setText("Research permission declined. Nothing was sent for this Preview.")

        def grant_scope(self):
            try:
                self.session().grant(self._preview, explicit=True)
            except ResearchError as exc:
                self.status.setText(research_message(exc.code))
            self.refresh()

        def revoke_scope(self, *, message="Research permission revoked. A transmitted request may still be processed."):
            self.clear_permission_blocker()
            if self._session is not None:
                self._session.revoke()
            self._preview = None
            self.status.setText(message)
            self.refresh()

        def cancel_operation(self):
            self.clear_permission_blocker()
            if self._session is not None:
                self._session.cancel()
            self._preview = None
            self.status.setText(research_message("research_cancelled"))
            self.refresh()

        def detached(self):
            """Cancel when the containing Assistant invalidates its worker."""
            self._busy = False
            self.cancel_operation()

        def execute(self):
            preview = self._preview
            approval = self._rendered_approval
            if approval is None or approval[0] is not preview or not assistant.local_action_allowed():
                return
            try:
                session = self.session()
                authorization = session.authorize(preview, explicit=True, expected_grant_id=approval[1],
                    project_confirmed=preview.disclosure is Disclosure.PROJECT)
            except ResearchError as exc:
                self.failed(exc.code)
                return
            self._busy = True
            self.status.setText(f"{preview.operation.value.title()} in progress · {preview.route.label}")
            assistant.start_job("research", lambda token: session.execute(preview, authorization,
                cancellation=token, defer_publication=True), self.deliver, activity="Research request in progress…")
            self.refresh()

        def failed(self, code):
            self._busy = False
            self._preview = None
            self.status.setText(research_message(code))
            self.refresh()

        def deliver(self, result):
            self._busy = False
            self._preview = None
            receipt = result.receipt
            if receipt.diagnostic:
                self.status.setText(research_message(receipt.diagnostic))
            elif not self.session().publish(result):
                self.status.setText("Research result expired before delivery. Review a new Preview.")
            elif receipt.status is ResearchStatus.EMPTY:
                if receipt.preview.operation is ResearchOperation.SEARCH:
                    self.show_discovered(())
                    self.status.setText("No matching records returned.")
                else:
                    self.status.setText("No record was returned for this PMID.")
            else:
                self.prune_sources()
                if receipt.preview.operation is ResearchOperation.SEARCH:
                    self.show_discovered(result.sources)
                    self.status.setText(f"{len(result.sources)} discovered records. Select one to review abstract retrieval.")
                else:
                    source = result.sources[0]
                    if source.status is SourceStatus.ABSTRACT:
                        self.add_source(self.abstracts, source, selectable=True)
                        self.abstracts.setCurrentRow(self.abstracts.count() - 1)
                        self.status.setText("Abstract retrieved. Review the excerpt, then check it if useful for your question.")
                    else:
                        self.display_source(source)
                        self.status.setText("Record retrieved. This entry has no abstract to select.")
            self.refresh()

        def show_discovered(self, sources):
            with QSignalBlocker(self.results):
                self.results.clear()
                for source in sources:
                    self.add_source(self.results, source)
                self.results.setCurrentRow(0)
            self.reset_disclosure()
            item = self.results.currentItem()
            if item is None and self._displayed is not None:
                if self._displayed.status is not SourceStatus.DISCOVERED:
                    return
                item = self.abstracts.currentItem()
            self.display_source(None if item is None else item.data(key))

        @staticmethod
        def add_source(widget, source, *, selectable=False):
            item = QListWidgetItem(source.title)
            item.setData(key, source)
            if selectable:
                item.setCheckState(Qt.CheckState.Unchecked)
            widget.addItem(item)

        def show_source(self, item, _previous):
            if item is not None:
                self.display_source(item.data(key))
            elif self.results.currentItem() is None and self.abstracts.currentItem() is None:
                self.display_source(None)
            self.refresh()

        def discovery_changed(self, item, previous):
            self.reset_disclosure()
            if self._preview is not None or self._busy:
                self.discard_preview("Selected record changed. Review the current request again.")
            self.show_source(item, previous)

        def display_source(self, source):
            self._displayed = source
            if source is None:
                self.excerpt.clear()
            else:
                detail = f"{source.status.value.title()}\n{citation_text(source)}"
                if source.excerpt:
                    detail += "\n\n" + source.excerpt
                    if "excerpt_truncated" in source.omissions:
                        detail += "\n\n[Excerpt shortened to the displayed limit.]"
                self.excerpt.setPlainText(detail)

        def open_record(self):
            self.prune_sources()
            if self._displayed and _ARTICLE.fullmatch(self._displayed.canonical_url):
                QDesktopServices.openUrl(QUrl(self._displayed.canonical_url))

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
            retained = set(self._session.retained_sources)
            discovered = self.results.currentItem()
            if discovered is not None and discovered.data(key) not in retained:
                self.reset_disclosure()
                if self._preview is not None or self._busy:
                    self.discard_preview("Selected record expired. Review the current request again.")
            for widget in (self.results, self.abstracts):
                with QSignalBlocker(widget):
                    for index in reversed(range(widget.count())):
                        if widget.item(index).data(key) not in retained:
                            widget.takeItem(index)
            if self._displayed is not None and self._displayed not in retained:
                self.display_source(None)
            sources = self.checked_sources()
            if sources != self._selected:
                self._selected = sources
                assistant.invalidate()
                self.status.setText("A selected abstract expired. Review the remaining excerpts.")

        def selected_changed(self, item):
            sources = self.checked_sources()
            duplicate = len({source.handle for source in sources}) != len(sources)
            if len(sources) > MAX_SELECTED or duplicate:
                with QSignalBlocker(self.abstracts):
                    item.setCheckState(Qt.CheckState.Unchecked)
                code = "research_duplicate_citation_marker" if duplicate else "research_select_current_abstracts"
                self.status.setText(research_message(code))
                return
            if sources != self._selected:
                self._selected = sources
                assistant.invalidate()
            self.refresh()

        def selection(self):
            return None if not self._selected else self.session().select(self._selected)

        def clear_selection(self):
            with QSignalBlocker(self.abstracts):
                for index in range(self.abstracts.count()):
                    self.abstracts.item(index).setCheckState(Qt.CheckState.Unchecked)
            self._selected = ()
            self.refresh()

        def show_audit(self):
            receipts = () if self._session is None else self._session.receipts
            if receipts:
                sections = []
                for receipt in receipts[-8:]:
                    sections.append((receipt.preview.operation.value.title(), receipt.audit()))
                    for source in self._session.receipt_sources(receipt):
                        details = [citation_text(source), f"Observed {source.observed_at}",
                                   f"Final API URL {source.final_url}", f"Capture hash {source.identity}",
                                   f"Excerpt hash {source.excerpt_hash or 'none'}",
                                   "Limits " + ", ".join(source.omissions)]
                        if source.publication is not None:
                            details.append(f"Index record {source.publication.source}/{source.publication.record_id}")
                        if source.search_query is not None:
                            details.append(f"Discovery query {source.search_query}")
                        sections.append((source.status.value, "\n".join(details)))
                assistant.add_card("Internet research · session records", tuple(sections))
                assistant.show_audit_records()

        def refresh(self):
            self.prune_sources()
            session = self._session
            route = None if session is None else session.route
            self.backend.setText("Research is off by default." if session is None else (
                research_message("research_backend_unavailable") if route is None else
                f"{route.label} · {route.destination}" + (" · offline fixture" if route.fixture else "")))
            active = session is not None and session.enabled and route is not None
            grant = None if session is None else session.grant_status
            self.permission.setText("Session permission off · authorize each operation" if grant is None else
                f"Session permission · {grant.operation.value} · {grant.remaining} left · {grant.route.destination}")
            if grant is not None and self.isVisible():
                if not self._grant_timer.isActive():
                    self._grant_timer.start()
            else:
                self._grant_timer.stop()
            preview = self._preview
            pending = preview is not None and not self._busy
            grant_id = None
            if pending and grant is not None and grant.matches(preview) and preview.disclosure is Disclosure.PUBLIC:
                grant_id = grant.grant_id
            approval = self._rendered_approval
            if (pending and approval is not None and approval[0] is preview
                    and approval[1] is not None and approval[1] != grant_id):
                self.discard_preview(research_message("research_grant_unavailable_or_expired"))
                preview, pending = None, False
            self._rendered_approval = (preview, grant_id) if pending else None
            self.preview.setVisible(preview is not None)
            if preview is not None:
                review = preview.review()
                if self.preview.toPlainText() != review:
                    self.preview.setPlainText(review)
                operation = preview.operation.value
                self.send.setText(f"Use permission · {operation}" if grant_id is not None else
                    f"Approve project disclosure · {operation}" if preview.disclosure is Disclosure.PROJECT else
                    f"Authorize {operation}")
            elif not self.preview.document().isEmpty():
                self.preview.clear()
            self.send.setVisible(pending)
            self.decline.setVisible(pending)
            self.grant.setVisible(pending and preview.disclosure is Disclosure.PUBLIC)
            self.revoke.setEnabled(grant is not None or self._busy)
            self.cancel.setEnabled(self._busy or pending)
            self.audit.setEnabled(session is not None and bool(session.receipts))
            for control in (self.query, self.url, self.disclosure, self.search, self.retrieve_url):
                control.setEnabled(active and not self._busy)
            item = self.results.currentItem()
            source = None if item is None else item.data(key)
            self.retrieve.setEnabled(active and not self._busy and source is not None and source.pmid is not None)
            self.open_source.setEnabled(self._displayed is not None and
                                        bool(_ARTICLE.fullmatch(self._displayed.canonical_url)))
            count = len(self._selected)
            self.selection_status.setText("No excerpts selected." if not count else
                f"Selected excerpts {count} of {MAX_SELECTED}. Review them with your Question before Send.")
            self.answer.setEnabled(bool(count))
            assistant.update_research_badge(count)

    return Page()
