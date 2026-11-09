"""Explicit local History selection and reviewable RAM compaction dialogs."""
from core.llm import compaction
from core.llm.state import eligible_completed_pairs

from .safe_wheel import form_control_classes


class ManualHistory:
    def update_compaction_advice(self):
        if not hasattr(self, "compaction_notice"):
            return
        if hasattr(self, "context_status_button"):
            self.compaction_notice.hide()
            return
        omitted = bool(self.prepared and any("conversation_budget" in item
            for item in self.prepared.preview.context.omissions))
        key = (id(self.conversation), omitted)
        if getattr(self, "_compaction_advice_key", None) == key:
            return
        self._compaction_advice_key = key
        self._compaction_advice = compaction.detect(self.conversation, budget_omission=omitted)
        dismissed = getattr(self, "_compaction_dismissed", ())
        self.compaction_notice.setVisible(self._compaction_advice.recommended
            and self.conversation.conversation_id not in dismissed)

    def dismiss_compaction_advice(self):
        self._compaction_dismissed = (*getattr(self, "_compaction_dismissed", ())[-7:],
            self.conversation.conversation_id)
        self.compaction_notice.hide()

    def review_automatic_compaction(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QCheckBox,
            QDialog,
            QLabel,
            QListWidget,
            QListWidgetItem,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )

        from core.llm.state import eligible_completed_pairs
        if not self.local_action_allowed():
            return
        existing = getattr(self, "auto_compaction_dialog", None)
        if existing is not None:
            try:
                if existing.isVisible():
                    existing.raise_()
                    return
            except RuntimeError:
                pass
        if len(self._compactions) >= compaction.MAX_RECORDS:
            self.status.setText("RAM compaction limit reached; delete a record first.")
            return
        source = self.conversation
        self.refresh_session_selector()
        adapter = self.backend()
        dialog = QDialog(self)
        self.auto_compaction_dialog = dialog
        dialog.setWindowTitle("Review LLM compaction · RAM only")
        from .assistant_guidance import bind_dialog_help
        bind_dialog_help(dialog, "Compaction")
        dialog.resize(640, 700)
        box = QVBoxLayout(dialog)
        info = QLabel("Choose complete old exchanges from this conversation only, or your explicit History ranges. "
            "Recent exchanges are initially excluded. Originals remain intact. No Sources, attachments, Memory, "
            "RAG or private instructions are included. Preparation sends nothing. Route/model/effort use the "
            "Conversation controls; changing them requires a fresh Preview. Generation may transmit selected text remotely.")
        info.setWordWrap(True)
        box.addWidget(info)
        dialog.pairs = QListWidget()
        box.addWidget(dialog.pairs)
        pairs = eligible_completed_pairs(source.turns[:compaction.DETECTION_TURNS])
        defaults = {t.turn_id for t in compaction.default_turns(source)}
        for _, user, answer in pairs:
            item = QListWidgetItem(f"{user.text[:64]} · {len(user.text) + len(answer.text):,} chars")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if user.turn_id in defaults else Qt.CheckState.Unchecked)
            dialog.pairs.addItem(item)
        dialog.explicit = QCheckBox("Use my existing explicit History spans instead (review exact ranges below)")
        dialog.explicit.setEnabled(bool(self._history_selection))
        box.addWidget(dialog.explicit)
        selections = self._history_selection
        _, FormSpinBox = form_control_classes()
        dialog.ceiling = FormSpinBox()
        dialog.ceiling.setRange(1, 100_000)
        profile, _ = adapter.service.state.selected_profile(self.profile.currentText() if self.profile.currentIndex() else None)
        dialog.ceiling.setValue(self.output.value() if self._output_override else
            (profile.parameters.max_output_tokens if profile.parameters and profile.parameters.max_output_tokens else 800))
        dialog.ceiling.setAccessibleName("Compaction total output maximum including reasoning")
        dialog.ceiling.setToolTip("Maximum total output for this distinct summary operation. Uses the Conversation fixed/automatic policy; preparation shows the effective reservation. Incomplete output cannot be accepted; use a new explicitly authorized operation to retry.")
        box.addWidget(QLabel("Summary output maximum (total tokens, including reasoning where counted)"))
        box.addWidget(dialog.ceiling)
        dialog.exact = QPlainTextEdit()
        dialog.exact.setReadOnly(True)
        dialog.exact.setAccessibleName("Exact compaction originals or prepared payload")
        box.addWidget(dialog.exact, 1)
        dialog.feedback = QLabel()
        dialog.feedback.setWordWrap(True)
        dialog.feedback.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(dialog.feedback)
        dialog.remote = QCheckBox("I authorize remote transmission of this exact compaction payload to the listed routes")
        box.addWidget(dialog.remote)
        dialog.prepare = QPushButton("Prepare exact summary request (no Send)")
        dialog.generate = QPushButton("Authorize and generate summary proposal")
        dialog.cancel = QPushButton("Cancel / close")
        for button in (dialog.prepare, dialog.generate, dialog.cancel):
            box.addWidget(button)
        dialog.prepared = None
        def identity():
            return (self.conversation.conversation_id, self.conversation.revision, self.project.text(),
                self.profile.currentText(), self.selected_model_id(), self.effort.currentText(), self.budget_policy())
        def refresh(*_):
            from ..viewmodels.llm_assist import HistorySelection
            dialog.prepared = None
            dialog.generate.setEnabled(False)
            dialog.remote.setChecked(False)
            try:
                selected = selections if dialog.explicit.isChecked() else tuple(
                    HistorySelection(source, t.turn_id, 0, len(t.text))
                    for i, (_, u, a) in enumerate(pairs) if dialog.pairs.item(i).checkState() == Qt.CheckState.Checked
                    for t in (u, a))
                if any(s.conversation.project != source.project for s in selected):
                    raise ValueError("compaction_scope_mismatch")
                dialog.original = compaction.create(selected)
                dialog.exact.setPlainText(compaction.rendered_text(dialog.original))
                dialog.feedback.setText(f"Project: {source.project or 'none'} · {len(selected)} ranges · "
                    f"{sum(r.end-r.start for r in dialog.original.references):,} selected characters. "
                    "Exact omissions and source identities above. No provider activity.")
                dialog.prepare.setEnabled(True)
            except ValueError as exc:
                dialog.original = None
                dialog.exact.clear()
                dialog.feedback.setText(str(exc) + ". Select fewer complete exchanges or explicit smaller ranges; limit 16 ranges / 12,000 characters.")
                dialog.prepare.setEnabled(False)
        def prepare():
            if not dialog.original or not self.local_action_allowed():
                return
            frozen = identity()
            original, ceiling = dialog.original, dialog.ceiling.value()
            pid = self.profile.currentText() if self.profile.currentIndex() else None
            model, policy = self.selected_model_id(), self.budget_policy()
            effort = None if self.effort.currentIndex() == 0 else self.effort.currentText()
            self.invalidate()
            def operation(token):
                compaction.ensure_current(original, adapter.resolve_history_reference)
                return adapter.service.prepare_compaction(original, profile_id=pid, model_id=model,
                    max_output_tokens=ceiling, budget_policy=policy, reasoning_effort=effort)
            def delivered(value):
                if identity() != frozen or dialog.original != original or dialog.ceiling.value() != ceiling:
                    dialog.feedback.setText("Obsolete preparation discarded. Prepare again.")
                    return
                dialog.prepared, dialog.identity = value, frozen
                p = value.preview
                routes = "\n".join(f"{r.provider.adapter} · {r.model.requested} · {r.runtime.locality.value} · {r.runtime.endpoint}" for r in p.routes)
                import json
                from dataclasses import asdict
                details = dict(preview_hash=p.preview_hash, context=asdict(p.context),
                    budget=asdict(p.budget_assessment), estimated_input_budget_units=p.token_estimate,
                    message_transports=[asdict(x) for x in p.message_projections])
                exact = p.serialized_messages
                from core.llm.messages import body
                for projection, rule in zip(p.message_projections, value.generation.message_rules, strict=True):
                    if projection.mode == "native_messages":
                        exact += "\nEXACT NATIVE PROVIDER BODY — " + projection.endpoint + "\n" + body(
                            value.generation.message_plan, projection, rule).decode("utf-8")
                dialog.exact.setPlainText(exact + "\n\nPREVIEW DETAILS\n" + json.dumps(details, ensure_ascii=False, indent=2))
                dialog.remote.setChecked(False)
                dialog.remote.setEnabled(any(r.runtime.locality.value == "remote" for r in p.routes))
                dialog.feedback.setText(routes + f"\nEstimated input: {p.token_estimate:,} budget units (not a tokenizer count). "
                    f"Effective output: {p.budget_assessment.effective_output_tokens} total tokens. "
                    + ("Model capacity unverified; occupancy unavailable. " if not p.budget_assessment.capacity_complete else "Model capacity evidence in Preview details. ") +
                    "Exact payload above. Only this summary operation can be authorized. Output remains unverified; originals and omissions bind this Preview.")
                dialog.generate.setEnabled(True)
            self.start_job("compaction_prepare", operation, delivered)
        def generate():
            from core.llm import contracts as c
            if not self.local_action_allowed() or dialog.prepared is None:
                return
            prepared = dialog.prepared
            if identity() != dialog.identity:
                refresh()
                dialog.feedback.setText("Conversation or configuration changed. Prepare a new Preview.")
                return
            try:
                auth = adapter.service.authorize(prepared, explicit_action=True,
                    remote_egress_confirmed=dialog.remote.isChecked())
            except ValueError:
                dialog.feedback.setText("Authorization required: review the exact destinations and confirm remote transmission if applicable.")
                return
            frozen = dialog.identity
            dialog.prepared = None
            dialog.generate.setEnabled(False)
            dialog.remote.setChecked(False)
            def delivered(outcome):
                if identity() != frozen:
                    dialog.feedback.setText("Obsolete summary discarded; conversation/configuration changed.")
                    return
                from ..services.llm_assist_service import format_assistance_outcome
                self.add_card("History summary generation · " + outcome.result.status.value,
                    (("Operation / Preview", prepared.preview.request.request_id + "\n" + prepared.preview.preview_hash),
                     ("Received result / execution evidence", format_assistance_outcome(outcome))))
                if outcome.result.status is not c.CompletionStatus.COMPLETED:
                    dialog.feedback.setText("Summary not complete: " + outcome.result.status.value + ". "
                        + ", ".join(outcome.diagnostics) + ". Prepare and authorize a new operation to retry.")
                    return
                self.review_generated_compaction(prepared, outcome)
                dialog.accept()
            self.start_job("compaction_generate", lambda token: adapter.service.execute_compaction(
                prepared, auth, resolve=adapter.resolve_history_reference, cancellation=token), delivered)
            dialog.feedback.setText("Authorized summary generation active. Cancel discards late delivery; no follow-up question is sent.")
        dialog.prepare.clicked.connect(prepare)
        dialog.generate.clicked.connect(generate)
        dialog.cancel.clicked.connect(dialog.reject)
        dialog.pairs.itemChanged.connect(refresh)
        dialog.explicit.toggled.connect(refresh)
        dialog.ceiling.valueChanged.connect(refresh)
        def close(*_):
            if self._job is not None and self._job_kind.startswith("compaction_"):
                self.cancel()
            dialog.deleteLater()
        dialog.finished.connect(close)
        from .assistant_guidance import follow_text_palette
        for control in (dialog.explicit, dialog.remote):
            follow_text_palette(control, dialog.exact)
        refresh()
        dialog.open()

    def review_generated_compaction(self, prepared, outcome):
        try:
            record = compaction.from_generated(prepared, outcome)
            compaction.ensure_current(record, self.backend().resolve_history_reference)
        except ValueError as exc:
            self.status.setText(str(exc) + ". Summary cannot be accepted; prepare and authorize another operation.")
            return
        self.show_generated_review(record)

    def replace_ram_compaction(self, record):
        """Replace revisions everywhere and revoke all selections immediately."""
        self.invalidate()
        identity = record.compaction_id
        self._compactions = tuple(record if r.compaction_id == identity else r for r in self._compactions)
        self._compaction_selection = tuple(r for r in self._compaction_selection if r.compaction_id != identity)
        for snapshot in self._sessions.values():
            if snapshot:
                private = snapshot["private"]
                private["_compactions"] = tuple(record if r.compaction_id == identity else r for r in private["_compactions"])
                private["_compaction_selection"] = tuple(r for r in private["_compaction_selection"] if r.compaction_id != identity)

    def show_generated_review(self, record, *, existing=False):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QCheckBox,
            QDialog,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )
        if not self.local_action_allowed():
            return
        session_id = self.conversation.conversation_id
        previous = getattr(self, "generated_compaction_dialog", None)
        if previous is not None:
            try:
                if previous.isVisible():
                    previous.raise_()
                    return
            except RuntimeError:
                pass
        dialog = QDialog(self)
        self.generated_compaction_dialog = dialog
        dialog.setWindowTitle("Review unverified LLM summary · RAM only")
        from .assistant_guidance import bind_dialog_help
        bind_dialog_help(dialog, "Compaction")
        dialog.resize(640, 700)
        box = QVBoxLayout(dialog)
        info = QLabel("Inspect and edit the proposal, then explicitly accept it. Human review does not verify "
            "scientific correctness. Acceptance does not select context or send another question. "
            "Original messages and original generated text remain intact; edits revoke prior review and selection.")
        info.setWordWrap(True)
        box.addWidget(info)
        dialog.text = QPlainTextEdit(record.text)
        dialog.text.setAccessibleName("Editable unverified LLM summary")
        box.addWidget(dialog.text, 1)
        dialog.exact = QPlainTextEdit(compaction.rendered_text(record))
        dialog.exact.setReadOnly(True)
        dialog.exact.setAccessibleName("Summary provenance, original generated text and omissions")
        box.addWidget(dialog.exact, 1)
        dialog.reviewed = QCheckBox("I reviewed this exact summary, provenance and omissions")
        from .assistant_guidance import follow_text_palette
        follow_text_palette(dialog.reviewed, dialog.text)
        box.addWidget(dialog.reviewed)
        feedback = QLabel("Awaiting explicit human acceptance; nothing selected or sent.")
        feedback.setWordWrap(True)
        feedback.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(feedback)
        dialog.keep = QPushButton("Accept reviewed summary in RAM (no selection / Send)")
        dialog.keep.setEnabled(False)
        dialog.reject_button = QPushButton("Reject / close")
        dialog.regenerate = QPushButton("Review a new generation request…")
        for button in (dialog.keep, dialog.reject_button, dialog.regenerate):
            box.addWidget(button)
        dialog.record = record
        dialog.expected = record
        def changed():
            dialog.reviewed.setChecked(False)
            dialog.keep.setEnabled(False)
            # Revoke a previous acceptance even if the new text is invalid.
            if existing:
                from dataclasses import replace
                self.replace_ram_compaction(replace(dialog.record or record, reviewed_at=None))
            try:
                dialog.record = compaction.edit(record, dialog.text.toPlainText())
                if existing:
                    self.replace_ram_compaction(dialog.record)
                    dialog.expected = dialog.record
                dialog.exact.setPlainText(compaction.rendered_text(dialog.record))
                feedback.setText("User edit recorded; a new review checkbox and acceptance are required.")
            except ValueError as exc:
                dialog.record = None
                feedback.setText(str(exc) + ". Enter nonempty text within the 12,000-character bound.")
        def accept():
            if (not self.local_action_allowed() or self.conversation.conversation_id != session_id
                    or not dialog.reviewed.isChecked() or dialog.record is None):
                return
            try:
                compaction.ensure_current(dialog.record, self.backend().resolve_history_reference)
                reviewed = compaction.review(dialog.record)
                if existing:
                    live = (*self._compactions, *(r for s in self._sessions.values() if s
                        for r in s["private"]["_compactions"]))
                    if dialog.expected not in live:
                        raise ValueError("compaction_review_changed")
                    self.replace_ram_compaction(reviewed)
                elif len(self._compactions) < compaction.MAX_RECORDS:
                    self._compactions = (*self._compactions, reviewed)
                else:
                    raise ValueError("compaction_ram_limit")
                self.update_context_status()
                self.status.setText("Reviewed summary kept in RAM. Select it explicitly from History for a future question, then Preview and authorize separately.")
                dialog.accept()
            except ValueError as exc:
                feedback.setText(str(exc) + ". Acceptance blocked.")
                dialog.keep.setEnabled(False)
        def regenerate():
            dialog.reject()
            self.review_automatic_compaction()
        dialog.text.textChanged.connect(changed)
        dialog.reviewed.toggled.connect(lambda checked: dialog.keep.setEnabled(checked and dialog.record is not None))
        dialog.keep.clicked.connect(accept)
        dialog.reject_button.clicked.connect(dialog.reject)
        dialog.regenerate.clicked.connect(regenerate)
        dialog.finished.connect(lambda *_: dialog.deleteLater())
        dialog.open()

    def choose_history_context(self):
        from PySide6.QtWidgets import QInputDialog
        if not self.local_action_allowed():
            return
        records = [(self.conversation, False)]
        records.extend((v["private"]["conversation"], False) for v in self._sessions.values() if v
            and v["private"]["conversation"].project == self.conversation.project)
        index = self.history_list.currentRow()
        saved = self._history_records[index] if 0 <= index < len(self._history_records) else None
        labels = [f"{i + 1}. {r.title} · active in memory" for i, (r, _) in enumerate(records)]
        if saved:
            labels.append(f"{len(labels) + 1}. {saved.title} · selected saved record")
        label, ok = QInputDialog.getItem(self, "Choose History source", "Opening or selecting sends nothing:", labels, editable=False)
        if not ok:
            return
        index = labels.index(label)
        if index < len(records):
            self.show_history_selection(*records[index])
        else:
            adapter = self.backend()
            self.run_local(lambda token: adapter.service.state.read_conversation(adapter.project, saved.conversation_id),
                lambda record: self.show_history_selection(record, True), history=True)

    def show_history_selection(self, record, persisted=False):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QDialog,
            QHBoxLayout,
            QLabel,
            QListWidget,
            QPushButton,
            QVBoxLayout,
        )

        from ..viewmodels.llm_assist import HistorySelection, LlmQuestionInput
        if not self.local_action_allowed():
            return
        dialog = QDialog(self)
        self.history_selection_dialog = dialog
        dialog.setWindowTitle("Select original History messages or excerpts")
        from .assistant_guidance import bind_dialog_help
        bind_dialog_help(dialog, "History")
        dialog.resize(640, 600)
        box = QVBoxLayout(dialog)
        info = QLabel("Completed eligible exchanges only. Add whole messages or highlight exact spans. "
            "Selections apply to the next request; Preview and Send consent remain separate.")
        info.setWordWrap(True)
        box.addWidget(info)
        turns = [t for _, u, a in eligible_completed_pairs(record.turns) for t in (u, a)]
        dialog.turns = QListWidget()
        dialog.turns.setAccessibleName("Eligible original History messages")
        for turn in turns:
            dialog.turns.addItem(f"{turn.role} · {len(turn.text)} characters · {turn.text[:80]}")
        box.addWidget(dialog.turns)
        dialog.original = self._history_original_factory()
        box.addWidget(dialog.original, 1)
        _, FormSpinBox = form_control_classes()
        page = FormSpinBox()
        page.setAccessibleName("Original character page start")
        page.setSingleStep(4000)
        box.addWidget(page)
        status = QLabel()
        status.setWordWrap(True)
        status.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(status)
        def load(*_):
            index = dialog.turns.currentRow()
            if 0 <= index < len(turns):
                raw = turns[index].text
                page.setMaximum(max(0, len(raw) - 1))
                dialog.original.set_original(raw, page.value())
                status.setText(f"Showing original chars {page.value()}:{min(len(raw), page.value() + 4000)} / {len(raw)}. "
                    f"{len(record.turns) - len(turns)} ineligible turns omitted; nothing sent.")
        dialog.turns.currentRowChanged.connect(lambda *_: (page.setValue(0), load()))
        page.valueChanged.connect(load)
        def add(whole):
            index = dialog.turns.currentRow()
            if not 0 <= index < len(turns) or not self.local_action_allowed():
                return
            turn = turns[index]
            try:
                start, end = ((0, len(turn.text)) if whole else dialog.original.original_range()[:2])
                selection = HistorySelection(record, turn.turn_id, start, end, persisted)
                values = tuple(dict.fromkeys((*self._history_selection, selection)))
                if end - start > 12000 or len(values) > 16:
                    raise ValueError
                # Shared range/freshness checks, with no preparation or provider.
                adapter = self.backend()
                adapter.explicit_context(LlmQuestionInput("Local selection review", history=values))
                self.invalidate()
                self._history_selection = values
                self.update_context_status()
                status.setText(f"{len(values)} explicit selections · last chars {start}:{end}/{len(turn.text)}; "
                    "surrounding text omitted. Review exact context before Send.")
            except (ValueError, RuntimeError):
                status.setText("Selection unavailable, overlapping or over the 16-item / 12,000-character limit. Select a smaller exact range.")
        actions = QHBoxLayout()
        for label, action in (("Add whole message", lambda: add(True)), ("Add highlighted excerpt", lambda: add(False)), ("Done", dialog.accept)):
            button = QPushButton(label)
            button.clicked.connect(action)
            actions.addWidget(button)
        box.addLayout(actions)
        dialog.turns.setCurrentRow(0)
        dialog.finished.connect(lambda *_: dialog.deleteLater())
        dialog.open()

    def create_manual_compaction(self):
        from PySide6.QtWidgets import (
            QCheckBox,
            QDialog,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )
        if not self.local_action_allowed():
            return
        if not self._history_selection or len(self._compactions) >= compaction.MAX_RECORDS:
            self.status.setText("Select original History spans first. Up to 16 RAM compactions per conversation; delete one before adding more.")
            return
        selections = self._history_selection
        session_id = self.conversation.conversation_id
        dialog = QDialog(self)
        self.compaction_dialog = dialog
        dialog.setWindowTitle("Review manual History compaction · RAM only")
        from .assistant_guidance import bind_dialog_help
        bind_dialog_help(dialog, "Compaction")
        dialog.resize(640, 600)
        box = QVBoxLayout(dialog)
        info = QLabel("Local operation; no LLM summary. Originals remain unchanged. This derived record lasts in RAM only; "
            "saving History does not save it. Creation does not select it for Send.")
        info.setWordWrap(True)
        box.addWidget(info)
        FormComboBox, _ = form_control_classes()
        dialog.method = FormComboBox()
        dialog.method.addItems(("Exact extracts", "User-authored synthesis"))
        dialog.method.setAccessibleName("Manual compaction method")
        box.addWidget(dialog.method)
        dialog.synthesis = QPlainTextEdit()
        dialog.synthesis.setPlaceholderText("Write your synthesis. It will be labeled as user-authored, not an exact quote or verified scientific fact.")
        dialog.synthesis.setAccessibleName("User-authored synthesis")
        box.addWidget(dialog.synthesis)
        dialog.exact = QPlainTextEdit()
        dialog.exact.setReadOnly(True)
        dialog.exact.setAccessibleName("Exact derived text, provenance and omissions proposed for context")
        box.addWidget(dialog.exact, 1)
        dialog.reviewed = QCheckBox("I reviewed this exact derived content, references and omissions")
        box.addWidget(dialog.reviewed)
        status = QLabel()
        status.setWordWrap(True)
        box.addWidget(status)
        dialog.store = QPushButton("Keep reviewed compaction in this session")
        box.addWidget(dialog.store)
        def refresh(*_):
            dialog.reviewed.setChecked(False)
            try:
                record = compaction.create(selections, method="extractive" if dialog.method.currentIndex() == 0 else "user_synthesis",
                    text=dialog.synthesis.toPlainText())
                compaction.ensure_current(record, self.backend().resolve_history_reference)
                dialog.record = record
                dialog.exact.setPlainText(compaction.rendered_text(dialog.record))
                status.setText("Review state: awaiting your checkbox. Fidelity/scientific validity remain unverified. No context has been selected.")
            except (ValueError, RuntimeError) as exc:
                dialog.record = None
                dialog.exact.clear()
                status.setText(str(exc))
            dialog.synthesis.setEnabled(dialog.method.currentIndex() == 1)
            dialog.store.setEnabled(False)
        def keep():
            if (not self.local_action_allowed() or not dialog.reviewed.isChecked() or dialog.record is None
                    or self.conversation.conversation_id != session_id):
                return
            try:
                compaction.ensure_current(dialog.record, self.backend().resolve_history_reference)
            except ValueError as exc:
                status.setText(str(exc))
                return
            self.invalidate()
            self._compactions = (*self._compactions, dialog.record)
            self.status.setText("Reviewed RAM compaction retained. Select it explicitly to use it in one question; originals unchanged.")
            dialog.accept()
        def acknowledge(checked):
            from dataclasses import replace
            record = getattr(dialog, "record", None)
            if record is not None:
                dialog.record = compaction.review(record) if checked else replace(record, reviewed_at=None)
                dialog.exact.setPlainText(compaction.rendered_text(dialog.record))
                status.setText("Reviewed locally; no Send permission. Exact context below includes this review receipt." if checked else
                    "Awaiting user review. No context selected and no Send permission.")
            dialog.store.setEnabled(checked and record is not None)
        dialog.reviewed.toggled.connect(acknowledge)
        dialog.method.currentIndexChanged.connect(refresh)
        dialog.synthesis.textChanged.connect(refresh)
        dialog.store.clicked.connect(keep)
        refresh()
        dialog.finished.connect(lambda *_: dialog.deleteLater())
        dialog.open()

        # Native checkbox labels do not inherit the stylesheet's editor text
        # role. Use the same effective theme authority for all palette groups.
        from PySide6.QtGui import QPalette
        dialog.exact.ensurePolished()
        reference = dialog.exact.palette()
        palette = dialog.reviewed.palette()
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
            palette.setColor(group, QPalette.ColorRole.WindowText, reference.color(group, QPalette.ColorRole.Text))
        dialog.reviewed.setPalette(palette)

    def review_manual_compaction(self):
        from PySide6.QtWidgets import (
            QDialog,
            QInputDialog,
            QLabel,
            QPlainTextEdit,
            QPushButton,
            QVBoxLayout,
        )
        if not self.local_action_allowed():
            return
        available = list(self._compactions)
        available.extend(record for snapshot in self._sessions.values() if snapshot
            and snapshot["private"]["conversation"].project == self.conversation.project
            for record in snapshot["private"]["_compactions"])
        available = tuple(dict.fromkeys(available))
        if not available:
            self.status.setText("No RAM compaction in this conversation. Select original History spans and create one explicitly.")
            return
        labels = [f"{i + 1}. {r.method} · {r.created} · {len(r.references)} references" for i, r in enumerate(available)]
        label, ok = QInputDialog.getItem(self, "Review RAM compaction", "Choose derived content:", labels, editable=False)
        if not ok:
            return
        record = available[labels.index(label)]
        session_id = self.conversation.conversation_id
        dialog = QDialog(self)
        self.compaction_dialog = dialog
        dialog.setWindowTitle("Review derived context · originals remain separate")
        from .assistant_guidance import bind_dialog_help
        bind_dialog_help(dialog, "Compaction")
        dialog.resize(640, 540)
        box = QVBoxLayout(dialog)
        status = QLabel()
        status.setWordWrap(True)
        box.addWidget(status)
        exact = QPlainTextEdit(compaction.rendered_text(record))
        exact.setReadOnly(True)
        exact.setAccessibleName("Exact proposed compaction context")
        box.addWidget(exact, 1)
        use = QPushButton("Select for the next question instead of original spans (no Send)")
        box.addWidget(use)
        def current():
            if self.conversation.conversation_id != session_id:
                raise compaction.CompactionError("compaction_session_changed")
            live = (*self._compactions, *(r for s in self._sessions.values() if s for r in s["private"]["_compactions"]))
            if record not in live:
                raise compaction.CompactionError("compaction_review_changed")
            compaction.supplied(record, self.backend().resolve_history_reference)
        def select():
            if not self.local_action_allowed():
                return
            try:
                current()
                self.invalidate()
                self._history_selection = ()
                self._compaction_selection = (record,)
                self.update_context_status()
                self.status.setText("Reviewed derived History selected for one question. Prepare / Preview and authorize Send separately.")
                dialog.accept()
            except ValueError as exc:
                status.setText(str(exc))
                use.setEnabled(False)
        def delete():
            if self.conversation.conversation_id == session_id and self.local_action_allowed():
                self.invalidate()
                self._compactions = tuple(r for r in self._compactions if r != record)
                self._compaction_selection = tuple(r for r in self._compaction_selection if r != record)
                for snapshot in self._sessions.values():
                    if snapshot:
                        for name in ("_compactions", "_compaction_selection"):
                            snapshot["private"][name] = tuple(r for r in snapshot["private"][name] if r != record)
                self.update_context_status()
                dialog.accept()
        remove = QPushButton("Delete this RAM compaction")
        remove.clicked.connect(delete)
        box.addWidget(remove)
        if record.method == "llm_summary":
            edit = QPushButton("Edit / review LLM summary (revokes acceptance on edit)…")
            edit.clicked.connect(lambda: (dialog.accept(), self.show_generated_review(record, existing=True)))
            box.addWidget(edit)
        use.clicked.connect(select)
        try:
            current()
            status.setText("Originals current at inspection; checked again before use. Derived content is untrusted. No Send or scientific approval.")
        except ValueError as exc:
            status.setText(str(exc) + ": originals are unavailable/stale; reuse is blocked. The derived record remains inspectable.")
            use.setEnabled(False)
        dialog.finished.connect(lambda *_: dialog.deleteLater())
        dialog.open()
