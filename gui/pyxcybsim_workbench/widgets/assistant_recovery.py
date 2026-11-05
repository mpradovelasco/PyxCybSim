"""Actionable context recovery and deliberate, one-operation historical loss.

No alternate provider, permission store, persistence or automatic retry loop.
"""
from __future__ import annotations

from ..services.llm_assist_service import WorkbenchAssistance


class AssistedContextRecovery:
    recovery_decision = staticmethod(WorkbenchAssistance.context_recovery)

    def create_context_recovery(self, layout):
        from PySide6.QtGui import QAction
        from PySide6.QtWidgets import QHBoxLayout, QMenu, QToolButton, QWidget

        self.context_recovery_controls = QWidget()
        row = QHBoxLayout(self.context_recovery_controls)
        row.setContentsMargins(0, 0, 0, 0)
        self.context_recovery_actions = {}
        for key, title, callback in (
            ("documents", "Document options…", self.show_document_strategies),
            ("settings", "Review settings…", self.open_recovery_settings),
            ("retry", "Compact again", self.compact_now),
            ("loss", "Review reduced fidelity…", self.offer_reduced_compaction),
            ("details", "Inspect Audit", self.show_audit_records),
        ):
            action = QAction(title, self.context_recovery_controls)
            action.triggered.connect(callback)
            self.context_recovery_actions[key] = action
        self.context_recovery_primary = QToolButton()
        self.context_recovery_more = QToolButton()
        self.context_recovery_more.setText("More options")
        self.context_recovery_more.setAccessibleName("More context recovery options")
        self.context_recovery_more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.context_recovery_more.setMenu(QMenu(self.context_recovery_more))
        row.addWidget(self.context_recovery_primary)
        row.addWidget(self.context_recovery_more)
        row.addStretch(1)
        layout.addWidget(self.context_recovery_controls)
        self.context_recovery_controls.hide()
        self._last_continuity_diagnostic = ""

    def show_context_recovery(self, diagnostic, *, primary=False):
        if not hasattr(self, "context_recovery_controls"):
            return
        if hasattr(self, "blocker_controls") and not self.blocker_controls.isHidden():
            # Existing Memory/model-family recovery owns its explanation and
            # independently authorized actions; do not replace it with a generic
            # document/staleness choice merely because its diagnostic says changed.
            self.context_recovery_controls.hide()
            return
        decision = self.recovery_decision(diagnostic)
        self._context_recovery_decision = decision
        menu = self.context_recovery_more.menu()
        menu.clear()
        actions = tuple(key for key in decision.actions
            if self._active_inputs is None or key not in {"retry", "loss"})
        if actions:
            recommended, *alternatives = actions
            self.context_recovery_primary.setDefaultAction(self.context_recovery_actions[recommended])
            for key in alternatives:
                menu.addAction(self.context_recovery_actions[key])
            self.context_recovery_more.setVisible(bool(alternatives))
        self.context_recovery_controls.setVisible(bool(actions) and (decision.cause != "other" or not primary))
        if self._context_rejection:
            # Rejected attachments already have the source-specific selection /
            # removal controls, Excerpt and request details. Duplicating a second
            # action grid crowds the supported small dock and hides the reader.
            self.context_recovery_controls.hide()
        if primary and decision.cause != "other":
            self.notice.setText(decision.message)
            self.notice.show()

    def open_recovery_settings(self):
        cause = self._context_recovery_decision.cause
        if cause == "summary size":
            self.navigate(1)
            self.compaction_level.setFocus()
        elif cause == "unknown capacity":
            self.show_request_details()
        else:
            self.navigate(0)
            control = (self.model if cause in {"summary format", "scientific fidelity",
                "mandatory pins", "invented quantity", "incomplete output", "provider failure"} else self.output_preset)
            control.setFocus()

    def invalidate_reduced_compaction(self):
        owner = getattr(self, "_continuity_consent", None)
        if owner is not None:
            owner.invalidate_loss()
        dialog = getattr(self, "reduced_compaction_dialog", None)
        if dialog is not None:
            dialog.reject()
        if hasattr(self, "context_recovery_controls"):
            self.context_recovery_controls.hide()

    def offer_reduced_compaction(self):
        from core.llm import continuity
        from core.llm.state import eligible_completed_pairs
        if self._job is not None or self._active_inputs is not None:
            return
        diagnostic = self._last_continuity_diagnostic
        if not self.recovery_decision(diagnostic).permits_loss_proposal:
            self.show_context_recovery(diagnostic, primary=True)
            return
        self.invalidate()
        self._continuity_recovery = continuity.Recovery()
        source, previous = self.conversation, self._continuity_summary
        owner, adapter = self._continuity_consent, self.backend()
        key = self.continuity_request_key()
        level, policy = self.compaction_level.currentText(), self.budget_policy()
        profile = self.profile.currentText() if self.profile.currentIndex() else None
        model = self.selected_model_id()
        effort = None if self.effort.currentIndex() == 0 else self.effort.currentText()
        covered = set() if previous is None else {ref.turn_id for ref in previous.coverage}
        recompress = previous is not None and not any(user.turn_id not in covered
            for _, user, _ in eligible_completed_pairs(source.turns)[:-2])
        def prepare(token):
            return continuity.prepare_fitting(adapter.service, source, previous, level=level,
                target=max(500, len(previous.text) * 3 // 4) if recompress else None,
                fidelity="reduced", profile_id=profile, model_id=model, budget_policy=policy,
                max_output_tokens=min(4096, continuity.LEVELS[level].target_characters), reasoning_effort=effort)
        def delivered(prepared):
            if self._continuity_consent is owner and self.continuity_request_key() == key:
                if isinstance(prepared, continuity.Unchanged):
                    self.continuity_unchanged(prepared)
                else:
                    self.show_reduced_compaction(prepared, source, owner, key, diagnostic)
        self.start_job("continuity_loss_prepare", prepare, delivered)
        self.status.setText("Preparing a reduced-fidelity proposal locally; nothing sent or approved.")

    def show_reduced_compaction(self, prepared, source, owner, key, diagnostic):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QCheckBox,
            QDialog,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QScrollArea,
            QVBoxLayout,
            QWidget,
        )

        from core.llm import continuity
        from core.llm.contracts import Locality, contract_hash

        dialog = QDialog(self)
        self.reduced_compaction_dialog = dialog
        dialog.setWindowTitle("Review historical information loss · one operation")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        outer = QVBoxLayout(dialog)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        scroll.setWidget(body)
        layout = QVBoxLayout(body)
        outer.addWidget(scroll, 1)
        cause = self.recovery_decision(diagnostic)
        explanation = QLabel(cause.message + f"\n\nAffected: {len(prepared.original.coverage) // 2} old exchanges and any prior summary. "
            f"Target: {prepared.original.target_characters:,} characters. Unpinned material, including scientific detail, may be lost. "
            "We cannot determine all semantic omissions in advance. Exact protected quotations remain mandatory; "
            "other quantities, assumptions, decisions/corrections, verification status, contradictions and open questions are prioritized. "
            "Omission permission never permits invented facts. Originals and the previous valid summary remain intact on rejection. "
            "An accepted result is labeled reduced fidelity, remains unverified, and applies only to historical conversation. "
            "No attachments, Sources, RAG, Memory or tools are covered. Then review Send independently for your pending question.")
        explanation.setTextFormat(Qt.TextFormat.PlainText)
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        pin_label = QLabel("Optional mandatory pins: one unique exact quotation from an affected original turn per line. "
            "At most 16 quotations / 4,000 characters. A pin is not a capacity guarantee. Prepare pins before accepting.")
        pin_label.setWordWrap(True)
        layout.addWidget(pin_label)
        pins = QPlainTextEdit()
        pins.setAccessibleName("Mandatory original quotations for reduced-fidelity summary")
        pins.setMaximumHeight(90)
        layout.addWidget(pins)
        status = QLabel("No loss permission or transmission permission has been granted.")
        status.setWordWrap(True)
        status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(status)
        routes = "\n".join(dict.fromkeys(f"{cap.route.model.requested} · {cap.endpoint} · {cap.api_flavor}"
            for cap in prepared.preview.effective_capabilities))
        remote = any(route.runtime.locality is Locality.REMOTE for route in prepared.preview.routes)
        remote_permission = QCheckBox("Separately authorize this remote compaction only")
        remote_permission.setToolTip("Authorize the exact prepared historical payload for the destinations and fallbacks shown here. This is separate from accepting information loss.")
        remote_permission.setChecked(False)
        remote_permission.setVisible(remote)
        layout.addWidget(remote_permission)
        cost = QLabel("This may consume additional tokens/cost. One operation uses the configured bounded retry/fallback envelope "
            f"(retry ceiling {self.backend().service.config.max_retries}); it does not start an ordinary question.\n" + routes)
        cost.setWordWrap(True)
        cost.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(cost)
        prepare_pins = QPushButton("Prepare protected quotations")
        inspect = QPushButton("Inspect affected history and known omissions")
        proceed = QPushButton("Continue with reduced-fidelity compaction")
        preserve = QPushButton("Preserve all information and choose another method")
        cancel = QPushButton("Cancel and keep the question")
        for button in (prepare_pins, inspect, proceed, preserve, cancel):
            button.setAutoDefault(False)
            button.setDefault(False)
            (layout if button in (prepare_pins, inspect) else outer).addWidget(button)
        current = [prepared, owner.propose_loss(prepared)]
        dirty = [False]
        def live():
            return self._continuity_consent is owner and self.continuity_request_key() == key
        def refresh():
            proceed.setEnabled(live() and self._job is None and not dirty[0] and (not remote or remote_permission.isChecked()))
        def edited():
            owner.invalidate_loss()
            dirty[0] = True
            refresh()
            status.setText("Protected quotations changed. Prepare them locally before making a decision.")
        pins.textChanged.connect(edited)
        remote_permission.toggled.connect(refresh)
        def prepare_selected():
            if not live() or self._job is not None:
                return
            pin_input = pins.toPlainText()
            quotes = tuple(line for line in pin_input.splitlines() if line.strip())
            adapter = self.backend()
            base = prepared.original
            owner.invalidate_loss()
            dirty[0] = True
            proceed.setEnabled(False)
            pins.setReadOnly(True)
            prepare_pins.setEnabled(False)
            def operation(token):
                try:
                    value = continuity.with_pin_quotes(base, source, quotes)
                    result = adapter.service.prepare_continuity(value, profile_id=prepared.profile_id,
                        model_id=prepared.model_id, max_output_tokens=prepared.ceiling,
                        budget_policy=prepared.budget_policy, reasoning_effort=prepared.reasoning_effort)
                    return result, ""
                except ValueError as exc:
                    return None, str(exc)
            def delivered(value):
                if not live():
                    dialog.reject()
                    return
                pins.setReadOnly(False)
                prepare_pins.setEnabled(True)
                if pins.toPlainText() != pin_input:
                    status.setText("Protected quotations changed during preparation. Prepare the visible quotations again.")
                    return
                result, error = value
                if result is None:
                    self.add_card("Reduced-fidelity pin preparation rejected", (("Diagnostic", error),))
                    status.setText(self.recovery_decision(error).message
                        if "exceed" in error else "Pins must be unique exact facts in the affected originals. Inspect details and correct the quotations.")
                    return
                current[:] = [result, owner.propose_loss(result)]
                dirty[0] = False
                remote_permission.setChecked(False)
                status.setText(f"{len(result.original.pins)} protected quotations prepared; none may be waived by loss consent.")
                refresh()
            self.start_job("continuity_loss_pins", operation, delivered)
        prepare_pins.clicked.connect(prepare_selected)
        def inspect_originals():
            details = QDialog(dialog)
            details.setWindowTitle("Affected historical data · unverified")
            box = QVBoxLayout(details)
            previous = current[0].original.previous
            omissions = () if previous is None else previous.known_omissions
            note = QLabel(f"Known prior lexical omissions: {len(omissions)}. This is not a complete inventory of semantic loss.")
            note.setWordWrap(True)
            box.addWidget(note)
            original = QPlainTextEdit(current[0].original.original_text + "\nKnown prior omitted quantities:\n" + ", ".join(omissions))
            original.setReadOnly(True)
            box.addWidget(original)
            close = QPushButton("Close details")
            close.clicked.connect(details.reject)
            box.addWidget(close)
            details.resize(620, 520)
            details.show()
            dialog.details = details
        inspect.clicked.connect(inspect_originals)
        def accept():
            if not live() or self._job is not None or dirty[0]:
                dialog.reject()
                return
            value, proposal = current
            try:
                decision = owner.approve_loss(self.backend().service, value, proposal,
                    explicit_loss=True, remote_confirmed=remote_permission.isChecked())
            except ValueError as exc:
                status.setText("The decision expired or transmission is not authorized. Prepare and review a fresh operation.")
                self.add_card("Reduced-fidelity authorization rejected", (("Diagnostic", str(exc)),))
                proceed.setEnabled(False)
                return
            self.add_card("Reduced-fidelity decision", (("Decision", contract_hash(decision)),
                ("Scope", f"One operation; {len(value.original.coverage) // 2} old exchanges; {len(value.original.pins)} mandatory quotations"),
                ("Lifecycle", "Explicit information-loss acceptance and independently checked transmission authorization; result not accepted.")))
            dialog.accept()
            self._execute_continuity(value, resume=False, loss_decision=decision)
        proceed.clicked.connect(accept)
        def rejected():
            owner.invalidate_loss()
            if self._continuity_consent is owner:
                if self._job is not None and self._job_kind == "continuity_loss_pins":
                    self.shutdown()
                    self.prepare_button.setEnabled(True)
                    self.normal_send_button.setEnabled(True)
                self.cancel_continuity(force=True)
                self.status.setText("Reduced-fidelity operation declined. Originals, previous summary and question preserved.")
        dialog.rejected.connect(rejected)
        def finished():
            if self.reduced_compaction_dialog is dialog:
                self.reduced_compaction_dialog = None
                self.update_secondary_actions()
                self.update_memory_presentation()
        dialog.finished.connect(finished)
        cancel.clicked.connect(dialog.reject)
        preserve.clicked.connect(lambda: (dialog.reject(), self.show_document_strategies()))
        refresh()
        dialog.proceed, dialog.remote_permission, dialog.pins = proceed, remote_permission, pins
        dialog.prepare_pins, dialog.current = prepare_pins, current
        available = self.screen().availableGeometry()
        dialog.resize(min(620, available.width() - 40), min(700, available.height() - 80))
        dialog.open()
        self.update_secondary_actions()
