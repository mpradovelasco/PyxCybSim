"""Explicit local History selection and reviewable RAM compaction dialogs."""
from core.llm import compaction
from core.llm.state import eligible_completed_pairs


class ManualHistory:
    def update_compaction_advice(self):
        if not hasattr(self, "compaction_notice"):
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
        self.status.setText("Review compaction: generation requires a separate exact Preview and explicit authorization.")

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
            QSpinBox,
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
        page = QSpinBox()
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
            QComboBox,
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
        dialog.method = QComboBox()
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
        use.clicked.connect(select)
        try:
            current()
            status.setText("Originals current at inspection; checked again before use. Derived content is untrusted. No Send or scientific approval.")
        except ValueError as exc:
            status.setText(str(exc) + ": originals are unavailable/stale; reuse is blocked. The derived record remains inspectable.")
            use.setEnabled(False)
        dialog.finished.connect(lambda *_: dialog.deleteLater())
        dialog.open()
