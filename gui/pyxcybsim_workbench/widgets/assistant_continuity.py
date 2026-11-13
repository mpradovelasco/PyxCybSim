"""Conversation continuity UX over the existing one-job execution coordinator."""
from dataclasses import asdict, replace

from core.llm import continuity
from core.llm.compaction_consent import ConsentOwner
from core.llm.contracts import CompactionConfirmation, Locality


def historical_text_reduction(before: int, after: int) -> str:
    if before <= after:
        return "No historical text reduction in UTF-8 bytes"
    return f"Historical text reduced by {before - after:,} UTF-8 bytes"


def read_compaction_policy(state, owners):
    """Read both owners' policy and clear strict grants on observed Ask each time."""
    policy = state.strict_compaction_policy()
    if policy[0] is CompactionConfirmation.EACH:
        for owner in owners:
            owner.revoke_strict()
    return policy


class ConversationalContinuity:
    def reset_continuity(self):
        for name in ("continuity_consent_dialog", "continuity_inspector"):
            dialog = getattr(self, name, None)
            if dialog is not None:
                dialog.reject()
        self._continuity_summary = None
        self._continuity_consent = ConsentOwner()
        self._continuity_recovery = continuity.Recovery()
        self._continuity_failed = ()
        self._continuity_automatic = False
        self._continuity_budget = None
        self._continuity_text_bytes = None
        self._continuity_state = "idle"
        self._continuity_resume = False
        self._continuity_operation_id = None
        self._last_continuity_diagnostic = ""

    def create_continuity_controls(self, layout, form):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QCheckBox,
            QHBoxLayout,
            QSizePolicy,
            QToolButton,
            QWidget,
        )

        from .safe_wheel import form_control_classes

        FormComboBox, _ = form_control_classes()
        self.continuity_controls = QWidget()
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.continuity_controls.setLayout(row)
        row.setSpacing(4)
        self.context_status_button = QToolButton()
        self.context_status_button.setText("Context status")
        self.context_status_button.setAccessibleName("Context status and conversation summary")
        self.context_status_button.clicked.connect(self.inspect_continuity)
        row.addWidget(self.context_status_button)
        self.automatic_compaction = QCheckBox("Automatic compaction")
        self.automatic_compaction.toggled.connect(self.toggle_continuity)
        self.automatic_compaction.setToolTip("Allow context recovery before sending a question. Local compaction uses the current route policy. "
            "Remote compaction requires approval in the mode chosen in Settings. Turn this off to revoke the session grant.")
        from .assistant_guidance import follow_text_palette
        follow_text_palette(self.automatic_compaction, self.question)
        row.addWidget(self.automatic_compaction)
        self.settings_automatic_compaction = QCheckBox(self.automatic_compaction.text())
        self.settings_automatic_compaction.setToolTip(self.automatic_compaction.toolTip())
        follow_text_palette(self.settings_automatic_compaction, self.question)
        self.settings_automatic_compaction.toggled.connect(self.toggle_continuity)
        self.compact_now_button = QToolButton()
        self.compact_now_button.setText("Compact now")
        self.compact_now_button.clicked.connect(self.compact_now)
        row.addWidget(self.compact_now_button)
        row.addStretch(1)
        self.layout().insertWidget(4, self.continuity_controls)
        # Reuse the existing header status surface; do not consume a second
        # transcript-height row for estimates. Full route detail stays in Settings.
        self.context_usage = self.route_status
        self.context_usage.setWordWrap(True)
        self.context_usage.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.context_usage.setFixedHeight(2 * self.question.fontMetrics().lineSpacing())
        self.context_usage.setTextFormat(Qt.TextFormat.PlainText)
        self.context_usage.setAccessibleName("Model-context estimate and historical text reduction")
        self.compaction_level = FormComboBox()
        self.compaction_level.addItems(tuple(continuity.LEVELS))
        self.compaction_level.setCurrentText("Normal")
        self.compaction_level.setAccessibleName("Conversation compaction level")
        for index, setting in enumerate(continuity.LEVELS.values()):
            self.compaction_level.setItemData(index, setting.retained_detail
                + " Strict checks require recognized quantities and protected quotations.", Qt.ItemDataRole.ToolTipRole)
        self.compaction_level.currentTextChanged.connect(self.continuity_level_changed)
        form.addRow("Compaction level", self.compaction_level)
        form.addRow(self.settings_automatic_compaction)
        self.compaction_confirmation = FormComboBox()
        self.compaction_confirmation.addItem("Ask each time", CompactionConfirmation.EACH)
        self.compaction_confirmation.addItem("Offer session approval", CompactionConfirmation.SESSION)
        self.compaction_confirmation.setAccessibleName("Remote compaction consent preference")
        confirmation_help = ("Saved for this user. Applies to strict compaction of older conversation only. "
            "Ask each time reviews one prepared compaction. Offer session approval asks for an explicit grant "
            "for this conversation, profile, model and destinations. Ordinary remote requests and reduced fidelity require separate decisions. "
            "Changing this preference revokes recorded grants and invalidates pending preparation.")
        self.compaction_confirmation.setToolTip(confirmation_help)
        self.compaction_confirmation.setAccessibleDescription(confirmation_help)
        self.compaction_confirmation.activated.connect(self.save_compaction_confirmation)
        form.addRow("Remote compaction consent", self.compaction_confirmation)
        self.revoke_compaction_grant = QToolButton()
        self.revoke_compaction_grant.setText("Revoke session grant")
        self.revoke_compaction_grant.clicked.connect(self.revoke_continuity_permission)
        form.addRow(self.revoke_compaction_grant)
        self.project_compaction_confirmation(CompactionConfirmation.SESSION)
        # Local configuration projection only: opening never prepares or calls a provider.
        try:
            self.project_compaction_confirmation(self.backend().service.state.compaction_confirmation())
            profile, _ = self.backend().model_choices()
            self._continuity_automatic = bool(profile.generation) and all(
                route.runtime.locality is Locality.LOCAL for route in (profile.generation, *profile.fallback_routes))
        except (ValueError, RuntimeError):
            pass
        self.refresh_continuity_controls()

    def refresh_continuity_controls(self):
        from PySide6.QtCore import QSignalBlocker
        if not hasattr(self, "automatic_compaction"):
            return
        caption, details = self.continuity_metrics()
        budget = self._continuity_budget
        summary_caption = ("Awaiting budget assessment" if budget is None or budget.state == "not assessed" else
            "Model context estimate" if budget.occupied_units is not None else "Model capacity unverified")
        if self._continuity_text_bytes is not None:
            before, after = self._continuity_text_bytes
            summary_caption = f"{before - after:,} fewer UTF-8 bytes" if before > after else "No UTF-8 byte reduction"
        self.context_status_button.setText("Context status\n" + summary_caption)
        self.context_usage.setText(caption)
        for control in (self.context_status_button, self.context_usage):
            control.setToolTip(details)
            control.setAccessibleDescription(details)
        pending = self._job is not None or getattr(self, "continuity_consent_dialog", None) is not None
        self.compact_now_button.setEnabled(not pending and self._active_inputs is None)
        for control in (self.automatic_compaction, self.settings_automatic_compaction):
            with QSignalBlocker(control):
                control.setChecked(self._continuity_automatic)
            control.setEnabled(not pending or self._continuity_automatic)
        recorded = self._continuity_consent.has_grant
        self.revoke_compaction_grant.setEnabled(recorded)
        description = ("Revoke the recorded grant for this active conversation. Its scope is rechecked before dispatch."
            if recorded else "No strict remote compaction grant is recorded for this conversation.")
        self.revoke_compaction_grant.setToolTip(description)
        self.revoke_compaction_grant.setAccessibleDescription(description)

    def continuity_metrics(self):
        budget = self._continuity_budget
        caption = ("Context budget not assessed" if budget is None or budget.state == "not assessed" else
            "Model capacity unverified" if budget.occupied_units is None else
            f"Estimated context use {budget.occupied_units:,} budget units")
        details = ("Context budget has not been assessed for the current draft. Prepare a question to see its estimated use."
            if budget is None else budget.text if budget.state == "not assessed" else "Last generation preparation. " + budget.text)
        if self._continuity_text_bytes is not None:
            before, after = self._continuity_text_bytes
            reduction = historical_text_reduction(before, after)
            caption = reduction + "\n" + caption
            details = (f"{reduction}. The last accepted compaction replaced {before:,} UTF-8 bytes of older message "
                f"and prior summary text with {after:,} UTF-8 bytes of summary text. Context estimates include "
                "the request framing and response reservation.\n\n" + details)
        return caption, details

    def project_compaction_confirmation(self, preference):
        self._compaction_confirmation = preference
        self.compaction_confirmation.setCurrentIndex(self.compaction_confirmation.findData(preference))

    def continuity_consent_owners(self):
        return (self._continuity_consent, *(snapshot["private"]["_continuity_consent"]
            for snapshot in self._sessions.values() if snapshot))

    def save_compaction_confirmation(self, index):
        previous = self._compaction_confirmation
        try:
            preference = CompactionConfirmation(self.compaction_confirmation.itemData(index))
            self.backend().service.state.set_compaction_confirmation(preference)
        except (ValueError, RuntimeError):
            self.project_compaction_confirmation(previous)
            self.status.setText("Could not save the compaction consent preference. Review user configuration access.")
            return
        self.project_compaction_confirmation(preference)
        if preference == previous:
            return
        self.invalidate()
        self.revoke_all_continuity_permissions()
        self.status.setText("Compaction consent preference saved. Session grants revoked. Enable automatic compaction again if desired.")

    def revoke_all_continuity_permissions(self):
        self._continuity_consent.revoke()
        self._continuity_automatic = False
        for snapshot in self._sessions.values():
            if snapshot:
                private = snapshot["private"]
                private["_continuity_consent"].revoke()
                private["_continuity_automatic"] = False
        self.refresh_continuity_controls()

    def revoke_continuity_permission(self, checked=False):
        self._continuity_consent.revoke()
        self._continuity_automatic = False
        cancelled = ((self._job is not None and self._job_kind.startswith("continuity_"))
                or getattr(self, "continuity_consent_dialog", None) is not None
                or getattr(self, "reduced_compaction_dialog", None) is not None)
        if cancelled:
            self.cancel()
        self.refresh_continuity_controls()
        self.status.setText("Pending compaction cancelled and session permission revoked." if cancelled else
            "Session compaction permission revoked. Automatic compaction is off.")

    def continuity_level_changed(self, *_):
        self.invalidate()
        self._continuity_recovery = continuity.Recovery()

    def continuity_route_changed(self, *_):
        if not hasattr(self, "_continuity_consent"):
            return
        self.revoke_continuity_permission()
        self._continuity_state = "idle"
        self._continuity_budget = None
        self.refresh_continuity_controls()

    def toggle_continuity(self, enabled):
        if not enabled:
            self.revoke_continuity_permission()
            return
        if self._job is not None:
            self.refresh_continuity_controls()
            return
        self._prepare_continuity(permission_only=True)

    def compact_now(self, checked=False):
        if (self._job is not None or self._active_inputs is not None
                or getattr(self, "continuity_consent_dialog", None) is not None):
            return
        from core.llm.state import eligible_completed_pairs
        previous = self._continuity_summary
        covered = set() if previous is None else {ref.turn_id for ref in previous.coverage}
        recompress = previous is not None and not any(user.turn_id not in covered
            for _, user, _ in eligible_completed_pairs(self.conversation.turns)[:-2])
        self._continuity_recovery = continuity.Recovery()
        self.invalidate()
        self._prepare_continuity(recompress=recompress)

    def _prepare_continuity(self, *, resume=False, baseline=None, permission_only=False, recompress=False):
        pending = getattr(self, "continuity_consent_dialog", None)
        if pending is not None:
            pending.raise_()
            return
        self.refresh_session_selector()
        self._continuity_operation_id = None
        adapter = self.backend()
        source, previous, owner = self.conversation, self._continuity_summary, self._continuity_consent
        owners = self.continuity_consent_owners()
        level = self.compaction_level.currentText()
        profile = self.profile.currentText() if self.profile.currentIndex() else None
        model, policy = self.selected_model_id(), self.budget_policy()
        # A separate output reservation, within the same configured resource ceilings.
        ceiling = min(4096, continuity.LEVELS[level].target_characters)
        effort = None if self.effort.currentIndex() == 0 else self.effort.currentText()
        selected_turns = frozenset(item.turn_id for item in self._history_selection
            if resume and item.conversation.conversation_id == source.conversation_id)
        def operation(token):
            confirmation = read_compaction_policy(adapter.service.state, owners)
            if permission_only:
                if confirmation[0] is CompactionConfirmation.EACH:
                    return None, confirmation
                value = continuity.Plan(source.conversation_id, source.project, None, (),
                    "No historical content is sent while enabling session permission.", level,
                    continuity.LEVELS[level].target_characters)
            else:
                return continuity.prepare_fitting(adapter.service, source, previous, level=level,
                    target=max(1, len(previous.text) * 3 // 4) if recompress and previous is not None else None,
                    stop_before_turns=selected_turns, profile_id=profile, model_id=model, budget_policy=policy,
                    max_output_tokens=ceiling, reasoning_effort=effort), confirmation
            return adapter.service.prepare_continuity(value, profile_id=profile, model_id=model,
                budget_policy=policy, max_output_tokens=ceiling, reasoning_effort=effort), confirmation
        def delivered(result):
            prepared, confirmation = result
            current = read_compaction_policy(adapter.service.state, owners)
            preference, revisions = current
            self.project_compaction_confirmation(preference)
            if isinstance(prepared, continuity.Unchanged):
                self.continuity_unchanged(prepared, resume=resume, baseline=baseline)
                return
            if current != confirmation or (prepared is not None and prepared.compaction_policy_revisions != revisions):
                self.continuity_failed("compaction_approval_expired")
                self.status.setText("Compaction configuration changed. Prepare again for fresh approval.")
                return
            session_grant = preference is CompactionConfirmation.SESSION
            remote = prepared is not None and any(r.runtime.locality is Locality.REMOTE for r in prepared.preview.routes)
            if remote and not session_grant:
                self.show_continuity_consent(prepared, resume=resume, baseline=baseline,
                    permission_only=False, session_grant=False)
                return
            try:
                if remote:
                    owner.check(prepared)
            except ValueError:
                self.show_continuity_consent(prepared, resume=resume, baseline=baseline,
                    permission_only=permission_only, session_grant=True)
                return
            if permission_only:
                self._continuity_automatic = True
                self.refresh_continuity_controls()
                self.status.setText("Automatic compaction enabled for this conversation. Remote compaction will require approval."
                    if prepared is None else "Automatic compaction enabled for this active conversation session.")
            else:
                self._execute_continuity(prepared, resume=resume, baseline=baseline)
        self.start_job("continuity_permission" if permission_only else "continuity_prepare", operation, delivered)
        if not permission_only:
            self._continuity_state = "compacting"
            self._continuity_budget = None
        self.refresh_continuity_controls()
        self.status.setText("Preparing compaction permission locally." if permission_only else
            "Preparing conversation compaction locally. Provider dispatch is pending.")

    def show_continuity_consent(self, prepared, *, resume, baseline, permission_only, session_grant):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QDialog,
            QDialogButtonBox,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )
        dialog = QDialog(self)
        self.continuity_consent_dialog = dialog
        dialog.prepared = prepared
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowTitle("Review session compaction permission" if session_grant else "Authorize this compaction")
        box = QVBoxLayout(dialog)
        primary = prepared.preview.routes[0]
        routes = "\n".join(dict.fromkeys(f"{'Primary' if cap.route == primary else 'Fallback'} · {cap.route.model.requested} · "
            f"{cap.route.runtime.locality.value} · {cap.endpoint} · {cap.api_flavor}"
            for cap in prepared.preview.effective_capabilities))
        scope_text = ("Approve strict compaction of eligible older exchanges and the accumulated summary for this active conversation only. "
            "Changes to the project, profile, model, destinations or effective policy expire the grant. "
            "Turn off Automatic compaction or use Revoke session grant in Settings. Closing the conversation or Workbench clears the grant."
            if session_grant else "Approve this exact prepared strict compaction of older exchanges and any previous summary. "
            "A different preparation requires another confirmation.")
        text = QLabel(scope_text + "\n\nCompaction may contact the remote destinations below and use additional tokens. "
            "Ordinary questions, attachments, Sources, RAG, Scientific Memory, tools and reduced fidelity require their own decisions.\n\nProject: "
            + (prepared.original.project or "No project") + "\nProfile: " + prepared.preview.request.profile.profile_id + "\n" + routes)
        text.setWordWrap(True)
        text.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(text)
        if not permission_only:
            details = QPushButton("Inspect exact compaction payload")
            payload = QPlainTextEdit(prepared.preview.serialized_messages)
            payload.setReadOnly(True)
            payload.setAccessibleName("Exact prepared compaction payload")
            payload.hide()
            details.clicked.connect(lambda: payload.setVisible(payload.isHidden()))
            details.setAutoDefault(False)
            box.addWidget(details)
            box.addWidget(payload)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Allow for this conversation" if session_grant else "Authorize this compaction")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Do not authorize")
        for button in buttons.buttons():
            button.setAutoDefault(False)
            button.setDefault(False)
        box.addWidget(buttons)
        buttons.rejected.connect(dialog.reject)
        session = self.conversation.conversation_id
        owner = self._continuity_consent
        diagnostic = "compaction_authorization_declined"
        def finished(result):
            if self.continuity_consent_dialog is not dialog:
                return
            self.continuity_consent_dialog = None
            self.show_activity("")
            if result != QDialog.DialogCode.Accepted:
                self._continuity_operation_id = prepared.preview.request.request_id
                self.continuity_failed(diagnostic)
                self.status.setText("Remote compaction permission declined. Your question is preserved."
                    if diagnostic == "compaction_authorization_declined" else
                    "Compaction configuration changed. Prepare again for fresh approval.")
            self.update_secondary_actions()
            self.update_memory_presentation()
        def accept():
            nonlocal diagnostic
            if self.continuity_consent_dialog is not dialog:
                return
            if self._continuity_consent is not owner or self.conversation.conversation_id != session or self._job is not None:
                diagnostic = "compaction_approval_expired"
                dialog.reject()
                return
            try:
                service = self.backend().service
                current, _ = read_compaction_policy(service.state, self.continuity_consent_owners())
                if session_grant and current is CompactionConfirmation.SESSION:
                    service.ensure_continuity_current(prepared)
                elif not session_grant and current is CompactionConfirmation.EACH:
                    service.ensure_compaction_policy_current(prepared)
            except (ValueError, RuntimeError):
                diagnostic = "compaction_approval_expired"
                dialog.reject()
                return
            if (current is CompactionConfirmation.SESSION) != session_grant:
                diagnostic = "compaction_approval_expired"
                dialog.reject()
                self.project_compaction_confirmation(current)
                self.refresh_continuity_controls()
                self.status.setText("Compaction consent preference changed. Review the current setting and prepare again.")
                return
            if session_grant:
                owner.grant(prepared, explicit=True)
            if permission_only:
                self._continuity_automatic = True
            dialog.accept()
            if permission_only:
                self.status.setText("Automatic compaction enabled. Strict compaction grant recorded for this conversation.")
            else:
                self._execute_continuity(prepared, resume=resume, baseline=baseline, explicit_once=not session_grant)
        dialog.finished.connect(finished)
        buttons.accepted.connect(accept)
        self.show_activity("Waiting for remote compaction approval…")
        self.status.setText("This compaction requires remote approval before provider dispatch.")
        self.update_secondary_actions()
        self.update_memory_presentation()
        dialog.resize(540, 320)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setFocus()
        dialog.open()

    def _execute_continuity(self, prepared, *, resume, baseline=None, loss_decision=None, explicit_once=False):
        owner, adapter = self._continuity_consent, self.backend()
        try:
            self._continuity_recovery = self._continuity_recovery.next(prepared.original)
            authorization = (owner.authorize(adapter.service, prepared, explicit_once=explicit_once) if loss_decision is None
                else loss_decision.authorization)
        except ValueError as exc:
            self.continuity_failed(str(exc))
            return
        remote = any(r.runtime.locality is Locality.REMOTE for r in prepared.preview.routes)
        owners = self.continuity_consent_owners()
        def check_session_grant():
            _, revisions = read_compaction_policy(adapter.service.state, owners)
            if revisions != prepared.compaction_policy_revisions:
                owner.revoke_strict()
            owner.check(prepared)
        consent_check = check_session_grant if remote and loss_decision is None and not explicit_once else None
        if not hasattr(self, "_continuity_dispatch_bridge"):
            from .llm_execution_worker import create_dispatch_bridge
            self._continuity_dispatch_bridge = create_dispatch_bridge(self, self.record_continuity_dispatch)
        emit = self._continuity_dispatch_bridge.notice.emit
        identity = (owner.session_id, prepared.original.conversation_id, prepared.original.project,
            prepared.preview.request.request_id)
        self._continuity_operation_id = identity[3]
        self.add_card("Conversation compaction authorized", (("Operation", identity[3]),
            ("Fidelity", prepared.original.fidelity),
            ("Lifecycle", "Authorized; no provider dispatch evidenced yet; result not accepted.")))
        def dispatched(route):
            from core.llm.contracts import contract_hash
            emit((*identity, contract_hash(route), route.runtime.locality.value))
        def resolve(value):
            return adapter.history_owner.resolve(value.project, value.conversation_id)
        pending = self.inputs() if resume else None
        previous, stage_outcome = self.previous, self.stage_outcome
        def operation(token):
            outcome = adapter.service.execute_continuity(prepared, authorization, resolve=resolve,
                cancellation=token, consent_check=consent_check,
                on_dispatch=dispatched, loss_decision=loss_decision,
                loss_owner=owner if loss_decision is not None else None)
            current = resolve(prepared.original)
            try:
                record = continuity.from_generated(prepared, outcome, current, loss_decision=loss_decision)
                if pending is not None and isinstance(record, continuity.Summary):
                    record = self._check_continuity_progress(
                        adapter, pending, record, baseline, previous, stage_outcome, token)
                    adapter.service.ensure_continuity_current(prepared)
                return outcome, record, ""
            except ValueError as exc:
                return outcome, None, str(exc)
        def delivered(value):
            outcome, record, diagnostic = value
            from ..services.llm_assist_service import format_assistance_outcome
            self.add_card("Conversation compaction generation", (
                ("Immutable preparation / exact payload", prepared.preview.serialized_messages),
                ("Execution evidence", format_assistance_outcome(outcome))))
            if record is not None:
                try:
                    if self._continuity_summary is not prepared.original.previous:
                        raise ValueError("continuity_previous_summary_changed")
                    continuity.ensure_current(prepared.original, self.conversation)
                    if consent_check is not None:
                        consent_check()
                    else:
                        adapter.service.ensure_compaction_policy_current(prepared)
                except (ValueError, RuntimeError) as exc:
                    record, diagnostic = None, str(exc)
            if record is None:
                self.add_card("Compaction summary rejected", (("Admission diagnostic", diagnostic),))
                self.continuity_failed(diagnostic)
                return
            self._continuity_operation_id = None
            if isinstance(record, continuity.Unchanged):
                self.continuity_unchanged(record, resume=resume, baseline=baseline,
                    request_id=prepared.preview.request.request_id)
                return
            self._continuity_summary = record
            self._continuity_state = "compacted"
            old = continuity.replaced_text_bytes(prepared.original, self.conversation)
            new = len(record.text.encode("utf-8"))
            self._continuity_text_bytes = old, new
            self._continuity_budget = None
            self.context_recovery_controls.hide()
            self.notice.hide()
            self.add_card("Conversation compaction completed", (("Outcome", "COMPACTED"),
                ("Historical text reduction", historical_text_reduction(old, new)),
                ("Operation / lifecycle", prepared.preview.request.request_id + "; result accepted/applied"),
                ("Fidelity / omissions", f"{record.fidelity}; known lexical omissions: {len(record.known_omissions)}; semantic omissions not exhaustively known"),
                ("Measured text sizes", f"UTF-8 bytes {old:,} → {new:,}. RDX-2 assesses model context separately."),
                ("Technical provenance / generation", str(asdict(record))),
                ("Received generation status", outcome.result.status.value)))
            self.refresh_continuity_controls()
            self.update_memory_presentation()
            self.status.setText("Compaction completed. " + historical_text_reduction(old, new) + ".")
            if resume:
                self._automatic_send = True
                self._continuity_resume = True
                self.prepare_request()
        self.start_job("continuity_generate", operation, delivered)
        self._continuity_state = "compacting"
        self._continuity_budget = None
        self.refresh_continuity_controls()
        self.status.setText("Compaction authorized. Cancel remains available.")

    @staticmethod
    def _check_continuity_progress(adapter, pending, record, baseline, previous, stage_outcome, token):
        """Locally admit the real pending stage before installing a replacement."""
        from core.llm.assistance import AssistanceError
        from core.llm.context import _ADMISSION_ERRORS

        try:
            candidate = adapter.prepare(replace(pending, continuity=record), previous=previous,
                outcome=stage_outcome, continuity_update=record, cancellation=token)
        except AssistanceError as exc:
            if exc.code.split(";", 1)[0] not in _ADMISSION_ERRORS | {
                    "continuity_mandatory_context_exceeds_budget", "supplied_context_budget_or_identity"}:
                raise
            return continuity.Unchanged("continuity_summary_does_not_admit_request;" + exc.code)
        if candidate.preview.diagnostics:
            raise AssistanceError(candidate.preview.diagnostics[0])
        generation = candidate.generation_admission
        baseline_generation = None if baseline is None else baseline.generation_admission
        if generation is not None and generation.diagnostics:
            raise AssistanceError(generation.diagnostics[0])
        if (generation is None or generation.selection is None or generation.assessment is None
                or (baseline is not None and (baseline_generation is None or baseline_generation.assessment is None))):
            raise AssistanceError("continuity_pending_generation_unavailable")
        selection = generation.selection
        before = None if baseline_generation is None else baseline_generation.selection
        if (selection.eligible_pairs - selection.omitted_pairs < min(2, selection.eligible_pairs)
                or (before is not None and selection.omitted_pairs > before.omitted_pairs)):
            return continuity.Unchanged("continuity_summary_does_not_admit_request;binding=conversation_coverage")
        if baseline_generation is not None:
            old, new = baseline_generation.assessment, generation.assessment
            if new.effective_output_tokens < old.effective_output_tokens:
                return continuity.Unchanged("continuity_summary_does_not_admit_request;binding=output_allowance")
            # More context may fit after compaction. With the same omission
            # count, the pending request must not become more expensive.
            # The reservation may grow under Automatic response length.
            output_digits = len(str(new.effective_output_tokens)) - len(str(old.effective_output_tokens))
            if before is not None and selection.omitted_pairs == before.omitted_pairs and (
                    new.input_characters > old.input_characters
                    or new.input_utf8_bytes > old.input_utf8_bytes
                    or new.serialized_request_bytes - output_digits > old.serialized_request_bytes
                    or any(after.estimated_input_units > prior.estimated_input_units
                           for prior, after in zip(old.routes, new.routes, strict=True))
                    or any(after - output_digits > previous_size for previous_size, after in zip(
                        baseline_generation.wire_bytes, generation.wire_bytes, strict=True))):
                return continuity.Unchanged("continuity_summary_does_not_admit_request;binding=pending_input")
        return record

    def record_continuity_dispatch(self, event):
        """Route to the originating RAM owner; discard notifications for disposed owners."""
        session_id, conversation_id, project, request_id, route_hash, locality = event
        title = "Conversation compaction provider dispatch"
        sections = (("Operation", request_id), ("Route", route_hash + "; " + locality),
            ("Lifecycle", "Provider invocation dispatched; at dispatch, result not accepted / final outcome unknown. "
             "Cancellation or revocation can discard the result. Network receipt is not independently confirmed."))
        if (self._continuity_consent.session_id == session_id
                and (self.conversation.conversation_id, self.conversation.project) == (conversation_id, project)):
            if (self._job is not None and self._job_kind == "continuity_generate"
                    and self._continuity_operation_id == request_id):
                self.show_activity("Compacting earlier conversation…")
                self.status.setText("Compaction in progress. Cancel remains available.")
                self.update_memory_presentation()
            self.add_card(title, sections)
        else:
            snapshot = self._sessions.get(conversation_id)
            if (snapshot and snapshot["private"]["conversation"].project == project
                    and snapshot["private"]["_continuity_consent"].session_id == session_id):
                snapshot["audit"] = (*snapshot["audit"], (title, sections, None))[-60:]
        # Logical identity can recur after History reopening. No matching live
        # owner means its RAM-only Audit was disposed; never redirect to a successor.

    def continuity_request_key(self):
        """Explicit preparation/recovery points only; retain immutable RAM snapshots."""
        inputs = self.inputs()
        state = self.backend().service.state
        profile, _ = state.selected_profile(inputs.profile_id)
        return inputs, profile, self.compaction_level.currentText(), state.strict_compaction_policy()

    def previous_continuity_outcome(self):
        key = self.continuity_request_key()
        return next((outcome for old, outcome in reversed(self._continuity_failed) if old == key), None)

    def remember_continuity_outcome(self, outcome):
        try:
            key = self.continuity_request_key()
        except (ValueError, RuntimeError):
            # A bad current profile or draft cannot prevent terminal delivery.
            return
        self._continuity_failed = (*tuple(row for row in self._continuity_failed if row[0] != key)[-7:], (key, outcome))

    def continuity_unchanged(self, result, *, resume=False, baseline=None, request_id=None):
        self.remember_continuity_outcome(result)
        self._last_continuity_diagnostic = result.diagnostic
        self._continuity_state = "unchanged"
        self._automatic_send = False
        self._continuity_resume = False
        self.context_recovery_controls.hide()
        self.notice.hide()
        self.add_card("Conversation compaction unchanged", (
            ("Outcome", "UNCHANGED"), ("Operation", request_id or "Local feasibility check"),
            ("Diagnostic", result.diagnostic)))
        self.status.setText(self.recovery_decision(result.diagnostic).message)
        self.refresh_continuity_controls()
        if resume:
            selection = None if baseline is None else baseline.shared.conversation_selection
            if baseline is not None and not (selection and selection.omitted_pairs):
                self._automatic_send = True
                self.prepare_request()
            else:
                self.show_pending_context_recovery()

    def show_pending_context_recovery(self):
        self._automatic_send = False
        self.status.setText("Your pending question needs more context space.")
        self.show_context_recovery("continuity_pending_needs_space", primary=True)

    def continuity_failed(self, diagnostic, *, remember=True):
        if diagnostic == "stale_preparation":
            diagnostic = "compaction_approval_expired;stale_preparation"
        self._last_continuity_diagnostic = diagnostic
        if remember:
            self.remember_continuity_outcome(diagnostic)
            self.add_card("Conversation compaction failed", (("Outcome", "FAILED"),
                ("Operation", self._continuity_operation_id or "Local preparation"),
                ("Diagnostic", self._last_continuity_diagnostic)))
        self._continuity_operation_id = None
        self._automatic_send = False
        self._continuity_resume = False
        self._continuity_state = "failed"
        self._continuity_budget = None
        self.refresh_continuity_controls()
        self.status.setText("Compaction stopped." if remember else "Automatic compaction paused for this request.")
        self.notice.setText(self.recovery_decision(diagnostic).message)
        self.notice.show()
        self.show_context_recovery(diagnostic)

    def cancel_continuity(self, *, force=False):
        dialog = getattr(self, "continuity_consent_dialog", None)
        if dialog is not None:
            self.continuity_consent_dialog = None
            dialog.reject()
        if not force and dialog is None and self._continuity_state != "compacting":
            return
        request_id = self._continuity_operation_id
        if request_id is not None or self._continuity_state == "compacting":
            self.add_card("Conversation compaction cancelled", (("Operation", request_id or "Local preparation or approval"),
                ("Lifecycle", "Cancelled/invalidated; result not accepted/applied. "
                 "Provider dispatch is evidenced only by a separate dispatch receipt.")))
            self._continuity_operation_id = None
        self._continuity_state = "cancelled"
        self.refresh_continuity_controls()

    def maybe_compact_prepared(self, prepared):
        status = continuity.budget_status(prepared)
        self._continuity_budget = status
        self.refresh_continuity_controls()
        if (prepared.inputs.research is not None or not prepared.inputs.include_previous
                or not status.needs_compaction):
            return False
        selection = getattr(prepared.shared, "conversation_selection", None)
        recent_blocked = bool(self._continuity_summary is not None and selection
            and selection.eligible_pairs - selection.omitted_pairs < min(2, selection.eligible_pairs))
        if recent_blocked and not self._continuity_automatic:
            self.show_pending_context_recovery()
            return True
        if self._automatic_send and self._continuity_automatic:
            failure = self.previous_continuity_outcome()
            if failure and not recent_blocked and not (selection and selection.omitted_pairs):
                # A headroom warning cannot block a fully admitted complete context
                # forever after an unsuccessful optional compaction. Ordinary Send
                # still requires its independent authorization.
                self.notice.hide()
                self.context_recovery_controls.hide()
                return False
            # Proactive headroom advice must not block an admitted request when
            # no additional old pair is available and recent pairs already fit.
            from core.llm.state import eligible_completed_pairs
            covered = set() if self._continuity_summary is None else {r.turn_id for r in self._continuity_summary.coverage}
            old = eligible_completed_pairs(self.conversation.turns)[:-2]
            if not recent_blocked and not (selection and selection.omitted_pairs) and not any(
                    user.turn_id not in covered for _, user, _ in old):
                return False
            self.prepared = None
            self.preview.clear()
            self.sources_page.clear_prepared()
            self.send_button.setEnabled(False)
            if isinstance(failure, continuity.Unchanged):
                self.show_pending_context_recovery()
            elif failure:
                self.continuity_failed(failure, remember=False)
            else:
                self._prepare_continuity(resume=True, baseline=prepared, recompress=recent_blocked)
            return True
        return False

    def recover_continuity_preparation(self, diagnostic):
        """Only capacity/admission failures may initiate summary recompression."""
        capacity_errors = {"complete_prompt_exceeds_input_budget", "canonical_serialized_request_limit",
            "mandatory_prompt_and_output_exceed_model_budget", "auto_output_below_floor"}
        code = diagnostic.split(";", 1)[0]
        if (self.research_page.has_selection() or code not in capacity_errors or self._continuity_summary is None
                or not self._automatic_send or not self._continuity_automatic
                or not self.include_previous_action.isChecked()):
            return False
        failure = self.previous_continuity_outcome()
        if isinstance(failure, continuity.Unchanged):
            self.show_pending_context_recovery()
        elif failure:
            self.continuity_failed(failure, remember=False)
        else:
            self._prepare_continuity(resume=True, recompress=True)
        return True

    def inspect_continuity(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QDialog,
            QDialogButtonBox,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )
        existing = getattr(self, "continuity_inspector", None)
        if existing is not None:
            existing.raise_()
            return
        dialog = QDialog(self)
        self.continuity_inspector = dialog
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.finished.connect(lambda *_: setattr(self, "continuity_inspector", None))
        dialog.setWindowTitle("Conversation context summary · RAM only")
        box = QVBoxLayout(dialog)
        record, owner = self._continuity_summary, self._continuity_consent
        coverage = "No active summary."
        valid = False
        if record is not None:
            try:
                continuity.ensure_current(record, self.conversation)
            except ValueError:
                coverage = "Summary coverage expired. Discard the summary to use the originals."
            else:
                valid = True
                first, last = record.coverage[0].ordinal + 1, record.coverage[-1].ordinal + 1
                fidelity = {"strict": "Strict", "reduced": "Reduced", "user-edited": "User-edited"}[record.fidelity]
                coverage = (f"Covered complete exchanges: {len(record.coverage) // 2:,}. "
                    f"First and last covered messages in Conversation: {first:,} and {last:,}. Only the counted pairs are covered.\n"
                    f"Compaction level {record.level} · Fidelity {fidelity} · Known lexical omissions {len(record.known_omissions):,}. "
                    "Fidelity reflects the summary and its lineage. Semantic omissions cannot be fully determined.")
        scope_text = ("This RAM summary condenses eligible older completed conversation exchanges. Recent exchanges stay intact "
            "and separate, and all original messages remain available.\n\n"
            "Attachments and explicitly selected documents have their own context. Sources, RAG and Scientific Memory "
            "are independent. A document mention reflects the discussion only. Review the separate document selection for any included content.")
        for name, text in (("llm_summary_scope", scope_text), ("llm_summary_coverage", coverage),
                           ("llm_summary_metrics", self.continuity_metrics()[1])):
            info = QLabel(text)
            info.setObjectName(name)
            info.setWordWrap(True)
            info.setTextFormat(Qt.TextFormat.PlainText)
            box.addWidget(info)
        dialog.text = QPlainTextEdit("" if record is None else record.text)
        dialog.text.setReadOnly(not valid)
        dialog.text.setTabChangesFocus(True)
        dialog.text.setAccessibleName("Accumulated summary of older conversation exchanges")
        dialog.text.setAccessibleDescription(scope_text + "\n\n" + coverage)
        box.addWidget(dialog.text, 1)
        error = QLabel(f"Keep mandatory quotations and all nine sections within the {continuity.MAX_SUMMARY_CHARACTERS:,}-character limit.")
        error.setWordWrap(True)
        error.hide()
        box.addWidget(error)
        save = QPushButton("Apply summary edit")
        save.setEnabled(valid and self._job is None)
        def current():
            return self._job is None and self._continuity_consent is owner and self._continuity_summary is record
        def apply():
            if not current():
                return
            try:
                continuity.ensure_current(record, self.conversation)
                edited = continuity.edit(record, dialog.text.toPlainText())
            except ValueError:
                error.show()
                return
            self.invalidate()
            self._continuity_summary = edited
            if edited != record:
                self._continuity_text_bytes = None
            self.refresh_continuity_controls()
            dialog.accept()
        save.clicked.connect(apply)
        box.addWidget(save)
        discard = QPushButton("Discard summary; keep all original messages")
        discard.setEnabled(record is not None and self._job is None)
        def discard_summary():
            if not current():
                return
            self.invalidate()
            self._continuity_summary = None
            self._continuity_text_bytes = None
            self._continuity_recovery = continuity.Recovery()
            self._continuity_state = "idle"
            self.status.setText("Summary discarded. Original messages remain available.")
            self.refresh_continuity_controls()
            dialog.accept()
        discard.clicked.connect(discard_summary)
        box.addWidget(discard)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(dialog.reject)
        box.addWidget(close)
        dialog.resize(620, 560)
        dialog.open()
