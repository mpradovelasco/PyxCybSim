"""Workbench presentation for the ordinary remote-generation permission."""

from math import ceil
from time import monotonic

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.generation_consent import (
    GENERATION_LIFETIME_SECONDS,
    MAX_GENERATION_REQUESTS,
    GenerationConsent,
    public_question_candidate,
)
from core.llm.profiles import digest

SCOPE_TEXT = (
    "Use Send public question to declare that your question is suitable for this remote provider. "
    "The permission also covers earlier exchanges completed under this same permission. "
    "Keep private or confidential text and credentials out of the question. Files, selected history, "
    "custom context, project sources and research evidence require their own approval."
)


class RemoteGenerationConsent:
    def reset_generation_owner(self):
        record = self.conversation
        self._generation_consent = GenerationConsent(record.conversation_id, record.project)

    def create_generation_preference(self, form):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QComboBox, QLabel, QSizePolicy

        from .safe_wheel import form_control_classes

        FormComboBox, _ = form_control_classes()
        self.generation_confirmation = FormComboBox()
        self.generation_confirmation.setObjectName("llm_remote_generation_preference")
        self.generation_confirmation.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.generation_confirmation.setMinimumContentsLength(12)
        self.generation_confirmation.addItem("Ask for every request", c.RemoteGenerationConfirmation.EACH)
        self.generation_confirmation.addItem("Allow approved requests during this conversation",
                                             c.RemoteGenerationConfirmation.SESSION)
        self.generation_confirmation.setAccessibleName("Remote model confirmation")
        self.generation_confirmation.activated.connect(self.save_generation_confirmation)
        form.addRow("&Remote model confirmation", self.generation_confirmation)

        self.generation_settings_status = QLabel()
        self.generation_settings_status.setTextFormat(Qt.TextFormat.PlainText)
        self.generation_settings_status.setWordWrap(True)
        self.generation_settings_status.setAccessibleName("Remote-generation permission status and scope")
        self.generation_settings_status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        form.addRow(self.generation_settings_status)

    def create_generation_controls(self, layout, consent_layout):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

        self.generation_offer = QPushButton("Allow public questions and send")
        self.generation_offer.setObjectName("llm_allow_remote_generation_session")
        self.generation_offer.setAutoDefault(False)
        self.generation_offer.setToolTip(SCOPE_TEXT)
        self.generation_offer.clicked.connect(self.accept_generation_permission)
        self.generation_offer.hide()
        consent_layout.addWidget(self.generation_offer)

        self.generation_status = QWidget()
        row = QHBoxLayout(self.generation_status)
        row.setContentsMargins(0, 0, 0, 0)
        self.generation_badge = QLabel()
        self.generation_badge.setTextFormat(Qt.TextFormat.PlainText)
        self.generation_badge.setWordWrap(True)
        row.addWidget(self.generation_badge, 1)
        self.generation_revoke = QPushButton("Revoke")
        self.generation_revoke.setObjectName("llm_revoke_remote_generation_session")
        self.generation_revoke.setAutoDefault(False)
        self.generation_revoke.setAccessibleName("Revoke remote-generation permission for this conversation")
        self.generation_revoke.clicked.connect(self.revoke_generation_permission)
        row.addWidget(self.generation_revoke)
        layout.addWidget(self.generation_status)
        self.generation_status.hide()

    def save_generation_confirmation(self, index):
        state = self.backend().service.state
        try:
            previous = state.remote_generation_confirmation()
            preference = c.RemoteGenerationConfirmation(self.generation_confirmation.itemData(index))
            state.set_remote_generation_confirmation(preference)
        except (ValueError, RuntimeError):
            self.refresh_generation_permission()
            self.status.setText("Could not save the remote model confirmation preference.")
            return
        if previous != preference:
            self.revoke_all_generation_permissions()
            self.invalidate()
            self.status.setText("Remote model confirmation preference saved. A deliberate approval is required to grant permission.")
        self.refresh_generation_permission()

    def refresh_generation_permission(self):
        if not hasattr(self, "generation_confirmation"):
            return
        try:
            state = self.backend().service.state
            preference = state.remote_generation_confirmation()
            grant = self._generation_consent.status()
            if grant is not None:
                grant = self._generation_consent.status(epoch=digest(state.profile_configuration()))
        except (ValueError, RuntimeError):
            preference, grant = c.RemoteGenerationConfirmation.EACH, None
            self._generation_consent.revoke()
        index = self.generation_confirmation.findData(preference)
        self.generation_confirmation.setCurrentIndex(index)
        self.generation_confirmation.setToolTip(self.generation_confirmation.itemText(index)
            + ". This preference controls how approval is offered. Saving it grants no permission.")
        if grant is None:
            self.generation_settings_status.setText("No remote-generation permission for this conversation.")
        else:
            remaining = f"{grant.remaining} model-generation requests left"
            lifetime = f"expires in {max(1, ceil((grant.expires_at - monotonic()) / 60))} min"
            self.generation_badge.setText(f"Remote generation · {remaining} · {lifetime}")
            scope = grant.scope
            description = (
                f"{scope.profile_id} · {scope.route.model.requested} · {scope.endpoint}\n{SCOPE_TEXT}\n"
                "The counter counts approved Sends. Cancellation or local cache use can consume an approval."
            )
            self.generation_settings_status.setText(f"{remaining} · {lifetime}\n{description}")
            self.generation_badge.setToolTip(description)
            self.generation_badge.setAccessibleDescription(description)
        self.generation_status.setVisible(grant is not None)
        if self.normal_send_button.text() in ("Send", "Send answer", "Send public question"):
            self.update_question_send_label()

    def can_label_public_send(self):
        grant = self._generation_consent.status()
        return bool(grant is not None and grant.remaining
            and self.intent.currentData() == c.Intent.QUESTION
            and not (self.target.text() or self._attachments or self._history_selection
                     or self.context.toPlainText() or self.custom.toPlainText() or self.rag.isChecked()
                     or self.sources_page.selections() or self._memory_owner.snapshot()[0].heads
                     or self._continuity_summary is not None and self.include_previous_action.isChecked())
            and public_question_candidate(self.question.toPlainText()))

    def revoke_all_generation_permissions(self):
        self._generation_consent.revoke()
        for snapshot in self._sessions.values():
            if snapshot:
                snapshot["private"]["_generation_consent"].revoke()
        self.refresh_generation_permission()

    def revoke_generation_permission(self, checked=False):
        self._generation_consent.revoke()
        active = getattr(self, "_generation_job", None)
        if active is not None and self._job is active[0]:
            self.cancel()
        elif self._consent_prepared is not None:
            self.generation_offer.setVisible(self.generation_choice(self._consent_prepared) == "offer")
        self.refresh_generation_permission()
        self.status.setText("Remote-generation permission revoked.")

    def generation_route_changed(self, *_):
        self._generation_consent.revoke()
        self.refresh_generation_permission()

    def generation_choice(self, prepared):
        if prepared.workflow is not None or prepared.preview.action is not c.Action.SEND:
            return None
        state = self.backend().service.state
        try:
            if (state.remote_generation_confirmation() is c.RemoteGenerationConfirmation.SESSION
                    and digest(state.profile_configuration()) == prepared.preview.authorization_epoch):
                return self._generation_consent.choice(prepared.shared)
        except (ValueError, RuntimeError):
            pass
        return None

    def accept_generation_permission(self):
        prepared = self._consent_prepared
        if (prepared is not None and self.prepared is prepared and self._job is None
                and self.generation_choice(prepared) == "offer"):
            self.send(generation_choice="offer")

    def begin_generation_permission(self, prepared, choice):
        if self.generation_choice(prepared) != choice:
            raise AssistanceError("remote_generation_session_permission_required")
        owner = self._generation_consent
        permit = owner.begin(prepared.shared, explicit_action=True, approve=choice == "offer")
        return owner, permit

    def present_generation_permission_use(self, prepared, choice):
        self.refresh_generation_permission()
        self.add_card("Request authorized with conversation permission", (
            ("Approval", "Conversation permission granted" if choice == "offer" else "Existing conversation permission"),
            ("Destination", prepared.preview.effective_capabilities[0].endpoint),
            ("Request", prepared.preview.request.request_id),
            ("Disclosure scope", SCOPE_TEXT),
        ))
    @staticmethod
    def generation_offer_text(prepared):
        destination = prepared.preview.effective_capabilities[0]
        return (f"Permission applies to {destination.endpoint} ({destination.api_flavor}).\n"
                f"{SCOPE_TEXT}\nAllow up to {MAX_GENERATION_REQUESTS} explicit Sends, including this one, "
                f"for {GENERATION_LIFETIME_SECONDS // 60} minutes. Each Send allows one provider invocation.")
