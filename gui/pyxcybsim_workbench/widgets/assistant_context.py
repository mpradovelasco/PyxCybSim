"""Lazy native context presentation. No I/O, bodies, preparation or domain rules."""
from __future__ import annotations

import json


def memory_reason_text(reasons):
    labels = {
        "memory_conflict": "Conflicting records need review",
        "memory_withdrawn": "Approval withdrawn",
        "memory_unsupported_statement": "Original support or paraphrase fidelity is unconfirmed",
        "memory_superseded": "Superseded revision",
        "memory_stale_dependency": "Dependent revision changed",
        "memory_source_not_currently_selected": "Original source is no longer selected",
        "memory_source_changed": "Original source changed",
        "memory_origin_changed": "Original message changed",
        "memory_scope_mismatch": "Original belongs to another scope",
    }
    return "; ".join(dict.fromkeys(labels.get(reason, "Original or revision needs review") for reason in reasons))


def ordinary_context_summary(view):
    """Keep diagnostic codes/identities in the existing explicit Audit details."""
    if view.summary.startswith("Blocked:") or view.state.startswith("Blocked"):
        return (f"Request blocked · Memory: {sum(r.requested == 'Required' for r in view.items)} required, "
                f"{sum(r.requested == 'Optional' for r in view.items)} optional. Review inputs and prepare again.")
    return view.summary


def create_sources_inventory(parent=None):
    """Ephemeral Sources presentation; signals request existing local workers.

    Checking a candidate never reads it. Suggestions only check another row;
    consultation needs the separate explicit read action. No request DTO, store,
    provider route or authorization is created here.
    """
    from PySide6.QtCore import QSignalBlocker, Qt, Signal
    from PySide6.QtWidgets import (
        QComboBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QPlainTextEdit,
        QPushButton,
        QSizePolicy,
        QSplitter,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    class Sources(QWidget):
        discoveryRequested = Signal()
        consultationRequested = Signal()
        currentnessRequested = Signal()
        selectionChanged = Signal()
        reviewRequested = Signal()
        presentationChanged = Signal()
        datasetRequested = Signal()
        resultRemovalRequested = Signal(object)
        resultDeclarationRequested = Signal(object)

        def __init__(self, parent):
            super().__init__(parent)
            self.setObjectName("llm_sources_inventory")
            self.discovery = None
            self.observations = ()
            self._observations_by_selection = {}
            self._actions_busy = False
            layout = QVBoxLayout(self)
            self.info = QLabel()
            self.info.setWordWrap(True)
            self.info.setTextFormat(Qt.TextFormat.PlainText)
            self.info.setAccessibleName("Sources project")
            self.info.setMinimumWidth(0)
            self.info.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.discover = QPushButton("&Discover")
            top = QHBoxLayout()
            top.addWidget(self.info, 1)
            top.addWidget(self.discover)
            layout.addLayout(top)
            self.attach_dataset = QPushButton("Attach dataset…")
            self.attach_dataset.setObjectName("llm_attach_dataset")
            self.attach_dataset.setAutoDefault(False)
            self.attach_dataset.setToolTip("Choose a CSV or TSV dataset, or an existing external metadata record. Inspect it before Send.")
            self.attach_dataset.clicked.connect(self.datasetRequested.emit)
            layout.addWidget(self.attach_dataset, alignment=Qt.AlignmentFlag.AlignLeft)
            self.result_controls = QWidget()
            result_layout = QVBoxLayout(self.result_controls)
            result_layout.setContentsMargins(0, 0, 0, 0)
            result_actions = QHBoxLayout()
            self.result_choices = QComboBox()
            self.result_choices.setObjectName("llm_scientific_results")
            self.result_choices.setAccessibleName("Selected scientific results")
            self.result_choices.setMinimumWidth(65)
            self.result_choices.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            result_actions.addWidget(self.result_choices, 1)
            self.declare_result_unit = QPushButton("Declare unit…")
            self.declare_result_unit.setObjectName("llm_declare_result_unit")
            self.declare_result_unit.setAutoDefault(False)
            self.declare_result_unit.setToolTip("Optionally record the unit you assign to these result values.")
            self.declare_result_unit.clicked.connect(
                lambda: self.resultDeclarationRequested.emit(self.result_choices.currentData()))
            result_actions.addWidget(self.declare_result_unit)
            self.remove_result = QPushButton("Remove")
            self.remove_result.setObjectName("llm_remove_scientific_result")
            self.remove_result.setAutoDefault(False)
            self.remove_result.setToolTip("Remove the displayed result from the next question.")
            self.remove_result.clicked.connect(
                lambda: self.resultRemovalRequested.emit(self.result_choices.currentData()))
            result_actions.addWidget(self.remove_result)
            result_layout.addLayout(result_actions)
            self.result_summary = QPlainTextEdit()
            self.result_summary.setObjectName("llm_scientific_result_summary")
            self.result_summary.setAccessibleName("Selected result status and available scientific information")
            self.result_summary.setReadOnly(True)
            self.result_summary.setMaximumHeight(84)
            self.result_summary.setTabChangesFocus(True)
            result_layout.addWidget(self.result_summary)
            layout.addWidget(self.result_controls)
            self.result_controls.hide()
            self._result_rows = ()
            self._result_editable = True
            self.result_choices.currentIndexChanged.connect(self.show_result)
            self.selection_summary = QLabel()
            self.selection_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.selection_summary.setWordWrap(True)
            self.selection_summary.setAccessibleName("Selected, locally read, prepared and sent source counts")
            layout.addWidget(self.selection_summary)
            self.guidance = QLabel("Check files for your next question. Reading locally is separate from Memory and Send.")
            self.guidance.setWordWrap(True)
            self.guidance.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.guidance)
            self.filter = QLineEdit()
            self.filter.setPlaceholderText("Filter discovered source names")
            self.filter.setAccessibleName("Filter Sources candidates")
            layout.addWidget(self.filter)
            self.splitter = QSplitter(Qt.Orientation.Vertical)
            self.splitter.setAccessibleName("Resize files and source information")
            self.splitter.setChildrenCollapsible(False)
            self.splitter.setHandleWidth(6)
            files = QWidget()
            files.setMinimumHeight(140)
            file_layout = QVBoxLayout(files)
            file_layout.setContentsMargins(0, 0, 0, 0)
            self.candidates = QListWidget()
            self.candidates.setMinimumHeight(90)
            self.candidates.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.candidates.setAccessibleName("Sources files; highlight to inspect, Space checks for the next question")
            file_layout.addWidget(self.candidates, 1)
            actions = QHBoxLayout()
            self.consult = QPushButton("&Read locally")
            self.consult.setToolTip("Explicitly read checked saved files. Does not add Memory, prepare a request or send.")
            self.check = QPushButton("Recheck &files")
            for button, signal in ((self.discover, self.discoveryRequested),
                                   (self.consult, self.consultationRequested), (self.check, self.currentnessRequested)):
                button.setAutoDefault(False)
                button.clicked.connect(signal.emit)
            actions.addWidget(self.consult)
            actions.addWidget(self.check)
            self.review = QPushButton("Review in &question")
            self.review.setAutoDefault(False)
            self.review.clicked.connect(self.request_review)
            actions.addWidget(self.review)
            file_layout.addLayout(actions)
            self.splitter.addWidget(files)
            self.source_tabs = QTabWidget()
            self.source_tabs.setAccessibleName("Source information: saved text, related files, technical details")
            self.source_tabs.setMinimumHeight(120)
            text_page = QWidget()
            text_layout = QVBoxLayout(text_page)
            text_layout.setContentsMargins(4, 4, 4, 4)
            self.source_summary = QLabel()
            self.source_summary.setTextFormat(Qt.TextFormat.PlainText)
            self.source_summary.setWordWrap(True)
            self.source_summary.setMinimumWidth(0)
            self.source_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.source_summary.setAccessibleName("Highlighted file status")
            text_layout.addWidget(self.source_summary)
            self.source_text = QPlainTextEdit()
            self.source_text.setReadOnly(True)
            self.source_text.setAccessibleName("Saved source text read locally")
            self.source_text.setPlaceholderText("Highlight a file to inspect it. Check it, then choose Read locally to see saved text.")
            text_layout.addWidget(self.source_text, 1)
            self.source_tabs.addTab(text_page, "Saved text")
            related_page = QWidget()
            related_layout = QVBoxLayout(related_page)
            related_layout.setContentsMargins(4, 4, 4, 4)
            related_info = QLabel("Suggestions may be incomplete. Select an INTERNAL file, then Read locally. EXTERNAL / UNKNOWN are information only.")
            related_info.setWordWrap(True)
            related_info.setTextFormat(Qt.TextFormat.PlainText)
            related_layout.addWidget(related_info)
            self.relations = QListWidget()
            self.relations.setMinimumHeight(75)
            self.relations.setAccessibleName("Related files; informative static relationships, completeness unknown")
            related_layout.addWidget(self.relations, 1)
            self.add_suggestion = QPushButton("Select related file (no read)")
            self.add_suggestion.setAutoDefault(False)
            self.add_suggestion.setToolTip("Check the highlighted internal candidate for the next question. Read locally is a separate action.")
            related_layout.addWidget(self.add_suggestion)
            self.add_suggestion.clicked.connect(self.select_suggestion)
            self.relations.itemSelectionChanged.connect(self.update_suggestion_action)
            self.source_tabs.addTab(related_page, "Related files")
            self.technical_tabs = QTabWidget()
            self.technical_tabs.setAccessibleName("Technical source evidence and discovery policy")
            self.details = QPlainTextEdit()
            self.details.setReadOnly(True)
            self.details.setAccessibleName("Source state, captured identity, extent, omissions and saved text")
            self.technical_tabs.addTab(self.details, "Source evidence")
            self.discovery_details = QPlainTextEdit()
            self.discovery_details.setReadOnly(True)
            self.discovery_details.setAccessibleName("Discovery scope, limits and reading policy")
            self.technical_tabs.addTab(self.discovery_details, "Discovery policy")
            self.source_tabs.addTab(self.technical_tabs, "Technical details")
            self.splitter.addWidget(self.source_tabs)
            self.splitter.setStretchFactor(0, 3)
            self.splitter.setStretchFactor(1, 2)
            self.splitter.setSizes([330, 220])
            layout.addWidget(self.splitter, 1)
            self.candidates.currentRowChanged.connect(self.show_source)
            self.candidates.itemChanged.connect(self.selection_changed)
            self.filter.textChanged.connect(self.filter_names)
            for a, b in ((self.discover, self.attach_dataset), (self.attach_dataset, self.result_choices),
                         (self.result_choices, self.declare_result_unit), (self.declare_result_unit, self.remove_result),
                         (self.remove_result, self.result_summary), (self.result_summary, self.filter),
                         (self.filter, self.candidates), (self.candidates, self.consult),
                         (self.consult, self.check), (self.check, self.review),
                         (self.review, self.source_text), (self.relations, self.add_suggestion)):
                QWidget.setTabOrder(a, b)
            self.reset()

        def session_snapshot(self):
            return (self.discovery, self.observations, self.selections(),
                    dict(self.transmissions), self.dispatch_status)

        def restore_session(self, snapshot):
            discovery, observations, selections, transmissions, status = snapshot
            if discovery is None:
                self.reset()
                return
            self.set_discovery(discovery)
            self.set_observations(observations)
            with QSignalBlocker(self.candidates):
                for index in range(self.candidates.count()):
                    item = self.candidates.item(index)
                    item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in selections
                                       else Qt.CheckState.Unchecked)
            self._selection = selections
            self.transmissions, self.dispatch_status = transmissions, status
            self.refresh_presentation()

        def reset(self):
            self.discovery = None
            self.observations = ()
            self._observations_by_selection = {}
            self._selection = ()
            self.prepared_sources = frozenset()
            self.prepared_hash = None
            self.transmissions = {}
            self.dispatch_status = "No provider operation recorded."
            self.candidates.clear()
            self.relations.clear()
            self.details.clear()
            self.source_text.clear()
            self.source_summary.setText("No file highlighted. Discover, then check files for your next question.")
            self.source_tabs.setCurrentIndex(0)
            self.discovery_details.setPlainText("No discovery yet. No files read or sent. Saved notebook reading uses all saved cells; outputs are omitted.")
            self.info.setText("Project sources")
            self.info.setToolTip("Choose a project association, then Discover.")
            self.refresh_presentation()
            self.selectionChanged.emit()

        def set_discovery(self, discovery):
            self.reset()
            self.discovery = discovery
            name = discovery.project.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
            self.info.setText(f"{name} · {len(discovery.candidates)} files")
            self.info.setToolTip(discovery.project)
            self.discovery_details.setPlainText("Project: " + discovery.project + "\n" + "\n".join(discovery.limitations)
                + "\nChecked consulted sources enter Preview; unconsulted selections block preparation. "
                "Reading locally is not Memory or transmission permission. Saved notebook cells only; outputs omitted.")
            for candidate in discovery.candidates:
                item = QListWidgetItem(candidate.logical_path)
                item.setData(Qt.ItemDataRole.UserRole, candidate)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.candidates.addItem(item)
            self.refresh_presentation()
            self.filter_names()

        def observation(self, selection):
            return self._observations_by_selection.get(selection)

        @staticmethod
        def content_key(observation):
            return (observation.fact.target.handle, observation.fact.consultation.content_identity)

        def ready_for_review(self):
            selected = self.selections()
            return bool(selected) and all((o := self.observation(s)) is not None
                and o.fact is not None and not o.freshness.startswith(("STALE", "UNAVAILABLE")) for s in selected)

        def counts(self):
            selected = self.selections()
            read = sum((o := self.observation(s)) is not None and o.fact is not None for s in selected)
            prepared = sum((o := self.observation(s)) is not None and o.fact is not None
                and self.content_key(o) in self.prepared_sources for s in selected)
            sent = sum(o.fact is not None and bool(self.transmissions.get(self.content_key(o))) for o in self.observations)
            return len(selected), read, prepared, sent

        def row_status(self, selection, checked):
            observation = self.observation(selection)
            if observation is None:
                return "Selected · Not read" if checked else "Not selected"
            if observation.fact is None:
                return ("Selected · " if checked else "Not selected · ") + "Read failed"
            if observation.freshness.startswith("STALE"):
                return ("Selected · " if checked else "Not selected · ") + "Changed · Read again"
            if observation.freshness.startswith("UNAVAILABLE"):
                return ("Selected · " if checked else "Not selected · ") + "Unavailable · Restore access · Read again"
            key = self.content_key(observation)
            if checked and key in self.prepared_sources:
                return "Included in current Preview"
            if self.transmissions.get(key):
                return ("" if checked else "Not selected · ") + "Sent · See Audit"
            return "Read locally · Ready for Preview" if checked else "Not selected · Read locally"

        def refresh_presentation(self):
            with QSignalBlocker(self.candidates):
                for index in range(self.candidates.count()):
                    item = self.candidates.item(index)
                    selection = item.data(Qt.ItemDataRole.UserRole)
                    state = self.row_status(selection, item.checkState() == Qt.CheckState.Checked)
                    item.setText(selection.logical_path + " [" + state + "]")
                    item.setToolTip(selection.logical_path + "\n" + state)
            selected, read, prepared, sent = self.counts()
            self.selection_summary.setText(
                f"Project files — Selected: {selected} · Read: {read} · In Preview: {prepared} · Sent: {sent}")
            self.selection_summary.setToolTip("Read counts selected local captures. Preview counts actual prepared source entries. Sent counts captured revisions with provider-operation evidence; full delivery is not attested. See Audit.")
            self.review.setEnabled(self.ready_for_review())
            self.review.setToolTip("Return to the question; then review the existing Preview before authorizing Send. No automatic reading or sending.")
            self.guidance.setText("Choose Read locally for checked files before reviewing the question. No files are read silently."
                if selected and not self.ready_for_review() else
                "Read locally is separate from Memory and Send. Review the question before authorizing transmission."
                if selected else "Check files for your next question. Highlighting only shows details; it does not select context.")
            self.show_source()
            self.filter_names()
            self.presentationChanged.emit()

        def request_review(self):
            if self.ready_for_review():
                self.reviewRequested.emit()
            else:
                self.guidance.setText("Check files and choose Read locally first. Nothing has been read or sent by this action.")

        def clear_prepared(self):
            self.prepared_sources = frozenset()
            self.prepared_hash = None
            self.refresh_presentation()

        def record_prepared(self, prepared):
            # Projection of the actual shared manifest only; no alternative plan.
            sources = set()
            for item in prepared.preview.context.items:
                if item.role == "selected_source":
                    locator = json.loads(item.locator)
                    sources.add((locator["target"]["handle"], locator["content_identity"]))
            self.prepared_sources = frozenset(sources)
            self.prepared_hash = prepared.preview.preview_hash
            self.refresh_presentation()

        def selections(self):
            return tuple(self.candidates.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.candidates.count())
                if self.candidates.item(i).checkState() == Qt.CheckState.Checked)

        def deselect(self, selection):
            """Use the inventory's existing selection/invalidation signal path."""
            for index in range(self.candidates.count()):
                item = self.candidates.item(index)
                if item.data(Qt.ItemDataRole.UserRole) == selection:
                    item.setCheckState(Qt.CheckState.Unchecked)
                    return

        def selection_changed(self, *_):
            selected = self.selections()
            if selected != self._selection:
                self._selection = selected
                self.clear_prepared()
                self.selectionChanged.emit()

        def record_outcome(self, outcome):
            """Present existing shared operation evidence, never infer from Preview."""
            self.dispatch_status = outcome.source_dispatch
            for handle, evidence in outcome.source_transmissions:
                self.transmissions.setdefault((handle, evidence.content_identity), []).append(evidence)
            self.clear_prepared()

        def record_pending(self):
            self.dispatch_status = "Authorized operation; dispatch unknown until the shared result is observed"
            self.show_source()

        def set_observations(self, observations):
            merged = {o.selection: o for o in self.observations}
            merged.update((o.selection, o) for o in observations)
            self._observations_by_selection = merged
            self.observations = observations = tuple(merged.values())
            if self.candidates.currentRow() < 0 and observations:
                for i in range(self.candidates.count()):
                    if self.candidates.item(i).data(Qt.ItemDataRole.UserRole) == observations[0].selection:
                        self.candidates.setCurrentRow(i)
                        break
            self.clear_prepared()
            self.selectionChanged.emit()

        def filter_names(self, *_):
            for i in range(self.candidates.count()):
                item = self.candidates.item(i)
                item.setHidden(self.filter.text().casefold() not in item.text().casefold())

        def show_source(self, *_):
            self.relations.clear()
            self.source_tabs.setTabText(1, "Related files")
            self.source_text.setPlaceholderText("Check this file, then choose Read locally to inspect its saved text. Nothing is added to Memory or sent.")
            item = self.candidates.currentItem()
            if item is None:
                self.details.clear()
                self.source_text.clear()
                self.source_summary.setText("Highlight a file to inspect it; check it to select context.")
                return
            selected = item.data(Qt.ItemDataRole.UserRole)
            observation = next((o for o in self.observations if o.selection == selected), None)
            self.update_source_heading()
            self.source_text.clear()
            if observation is None:
                self.details.setPlainText(selected.logical_path + "\nREFERENCED candidate: name only; "
                    "content NOT CONSULTED. No content hash. TRANSMITTED: no.")
                return
            if observation.fact is None:
                self.details.setPlainText(selected.logical_path + "\nAcquisition failed: " + observation.diagnostic
                    + "\nNo substitute acquired. TRANSMITTED: no.")
                self.source_text.setPlaceholderText("This file could not be read. Restore access, then choose Read locally. Technical details contain the diagnostic; no substitute was used.")
                return
            fact, analysis = observation.fact, observation.analysis
            content = fact.content
            self.source_text.setPlainText("\n\n".join(
                (f"Saved cell {f.cell_index + 1} ({f.cell_kind})\n" if f.cell_index is not None else "") + f.text
                for f in content.fragments))
            sent = self.transmissions.get((fact.target.handle, content.identity), ())
            self.details.setPlainText("\n".join((selected.logical_path,
                "State: " + fact.state.value + ("; TRANSMITTED: evidenced provider operation (see exact extents in Audit)"
                    if sent else "; TRANSMITTED: no evidence recorded"),
                "Latest operation: " + self.dispatch_status + "; Preview is never transmission evidence.",
                "Kind: " + fact.target.kind.value + "; authority: " + fact.target.ownership.value,
                "Upstream: " + (fact.target.source_handle or "unknown / not recorded")
                    + " (not consulted through this relationship; freshness unknown)",
                "Freshness: " + observation.freshness,
                f"Raw SHA256: {content.revision.raw_hash}; bytes: {content.revision.byte_length}",
                "Extraction identity: " + content.identity + "; representation: " + content.representation,
                "Transformations: " + (", ".join(content.transformations) or "none"),
                "Omissions: " + (", ".join(content.omissions) or "none"),
                "Limitations: " + "; ".join((*fact.limitations, *content.limitations, *analysis.limitations)),
                *(f"\nConsulted extent: cell={f.cell_index}, id={f.cell_id}, kind={f.cell_kind}, "
                  f"characters={f.start}:{f.end}, text SHA256={f.content_hash}\n{f.text}" for f in content.fragments))))
            for relation in analysis.relationships:
                row = QListWidgetItem(f"{relation.scope.value.upper()}: {relation.reference} · {relation.kind}")
                row.setToolTip(relation.evidence + "\n" + "; ".join(relation.limitations))
                row.setData(Qt.ItemDataRole.UserRole,
                    relation.candidates[0].handle if relation.scope.value == "internal" else None)
                self.relations.addItem(row)
            self.source_tabs.setTabText(1, f"Related files ({len(analysis.relationships)})")
            self.update_suggestion_action()

        def update_source_heading(self):
            item = self.candidates.currentItem()
            if item is None:
                self.source_summary.setText("Highlight a file to inspect it; check it to select context.")
                return
            selected = item.data(Qt.ItemDataRole.UserRole)
            filename = selected.logical_path.rsplit("/", 1)[-1]
            name = self.source_summary.fontMetrics().elidedText(filename, Qt.TextElideMode.ElideMiddle,
                                                               max(60, self.width() - 64))
            text = name + "\n" + self.row_status(selected, item.checkState() == Qt.CheckState.Checked)
            observation = self.observation(selected)
            if observation is not None and observation.fact is not None:
                target = observation.fact.target
                kind = {"modelspec": "Declarative model", "experimentspec": "Declarative experiment",
                        "notebook": "Saved notebook · outputs omitted", "python": "Saved Python source"}.get(target.kind.value, "Saved source")
                if target.ownership.value == "generated":
                    kind = "Derived Python · upstream not read through this relation"
                text += "\n" + kind
            self.source_summary.setText(text)
            self.source_summary.setToolTip(selected.logical_path)

        def resizeEvent(self, event):  # noqa: N802 - Qt API
            super().resizeEvent(event)
            if hasattr(self, "source_summary"):
                self.update_source_heading()

        def update_suggestion_action(self):
            row = self.relations.currentItem()
            self.add_suggestion.setEnabled(not self._actions_busy and row is not None
                                          and row.data(Qt.ItemDataRole.UserRole) is not None)

        def set_actions_busy(self, busy):
            self._actions_busy = busy
            self.update_suggestion_action()
            self.show_result()

        def set_results(self, rows, *, editable):
            """Present the current selection and its actual preparation receipt."""
            self._result_editable = editable
            if rows == self._result_rows:
                self.show_result()
                return
            current = self.result_choices.currentData()
            self._result_rows = rows
            with QSignalBlocker(self.result_choices):
                self.result_choices.clear()
                for index, (name, item, _, admitted, _) in enumerate(rows):
                    status = "In Preview" if admitted else "Selected"
                    self.result_choices.addItem(f"{name} · {status}", item)
                    self.result_choices.setItemData(index, name, Qt.ItemDataRole.ToolTipRole)
                index = self.result_choices.findData(current)
                if index >= 0:
                    self.result_choices.setCurrentIndex(index)
            self.result_controls.setVisible(bool(rows))
            self.show_result()

        def show_result(self, *_):
            self.attach_dataset.setEnabled(self._result_editable)
            index = self.result_choices.currentIndex()
            if index < 0:
                self.result_summary.clear()
                return
            name, _, summary, admitted, can_declare = self._result_rows[index]
            state = "Included in the current Context Preview." if admitted else "Selected locally for the next question."
            text = f"{state}\n{summary}"
            if self.result_summary.toPlainText() != text:
                self.result_summary.setPlainText(text)
            self.result_choices.setToolTip(name)
            self.declare_result_unit.setVisible(can_declare)
            self.declare_result_unit.setEnabled(self._result_editable)
            self.remove_result.setEnabled(self._result_editable)

        def select_suggestion(self):
            row = self.relations.currentItem()
            handle = None if row is None else row.data(Qt.ItemDataRole.UserRole)
            for i in range(self.candidates.count()):
                item = self.candidates.item(i)
                if item.data(Qt.ItemDataRole.UserRole).logical_path == handle:
                    item.setCheckState(Qt.CheckState.Checked)
                    self.filter.clear()
                    self.candidates.setCurrentRow(i)
                    self.candidates.setFocus()
                    self.guidance.setText("Related file selected, not read. Choose Read locally before reviewing the question.")
                    break

    return Sources(parent)


def create_context_summary(parent=None):
    from PySide6.QtWidgets import QPushButton

    class ContextSummary(QPushButton):
        def set_view(self, view, *, summary=None, details=None):
            self.view = view
            summary = summary or 'Context'
            self.setText(summary)
            self.setAccessibleName(summary + '. Open context details')
            self.setAccessibleDescription('Review selected material, context budget and omissions.')
            self.setToolTip(details or summary + '\nClick for inclusion, omissions and exact payload access.')

    button = ContextSummary('Context', parent)
    button.setAutoDefault(False)
    return button


def create_memory_inventory(parent=None):
    from PySide6.QtCore import QAbstractListModel, Qt, Signal
    from PySide6.QtWidgets import (
        QButtonGroup,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListView,
        QPushButton,
        QRadioButton,
        QVBoxLayout,
        QWidget,
    )

    class RecordsModel(QAbstractListModel):
        def __init__(self, parent):
            super().__init__(parent)
            self.rows = ()

        def rowCount(self, parent=None):  # noqa: N802
            return 0 if parent is not None and parent.isValid() else len(self.rows)

        def data(self, index, role=Qt.ItemDataRole.DisplayRole):
            if not index.isValid() or not 0 <= index.row() < len(self.rows):
                return None
            row = self.rows[index.row()]
            if role == Qt.ItemDataRole.UserRole:
                return row.record_id
            if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
                statement = ' '.join(row.statement.split())
                approval = 'Approved for reuse' if row.approval == 'approved_for_context' else row.approval.replace('_', ' ')
                return (f"{row.kind.replace('_', ' ')} · {statement[:85]}\n"
                    f"{row.disposition.replace('_', ' ')} · {approval} · Unverified\n"
                    f"{row.requested} · {row.outcome} · {memory_reason_text(row.reasons) or 'freshness not assessed'}")
            if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleDescriptionRole):
                return '\n'.join((row.kind, row.statement, row.requested, row.outcome,
                    memory_reason_text(row.reasons),
                    'Scientific validation: Unverified. Inspect selected record for origin and fidelity review.'))
            return None

    class RecordsView(QListView):
        currentRowChanged = Signal(int)

        def currentChanged(self, current, previous):  # noqa: N802
            super().currentChanged(current, previous)
            self.currentRowChanged.emit(current.row())

        def setCurrentRow(self, row):  # noqa: N802
            self.setCurrentIndex(self.model().index(row, 0))

        def currentItem(self):  # noqa: N802
            value = self.currentIndex()
            return value if value.isValid() else None

    class Inventory(QWidget):
        modeRequested = Signal(str)
        excludeOptionalRequested = Signal()
        captureRequested = Signal()

        def __init__(self, parent):
            super().__init__(parent)
            self.rows, self.selected_key = (), None
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.filter = QLineEdit()
            self.filter.setPlaceholderText('Filter kind, statement, status or mode…')
            self.filter.setAccessibleName('Filter scientific memory; visibility only')
            label = QLabel('&Find records:')
            label.setBuddy(self.filter)
            layout.addWidget(label)
            layout.addWidget(self.filter)
            self.count = QLabel()
            self.count.setAccessibleName('Visible and hidden memory record counts')
            layout.addWidget(self.count)
            self.records = RecordsView()
            self.records.setAccessibleName('Scientific memory inventory')
            self.records.setAccessibleDescription('Arrow, Home, End and Page keys navigate. Filtering never changes request modes.')
            self.records.setUniformItemSizes(True)
            self.records.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.model = RecordsModel(self.records)
            self.records.setModel(self.model)
            layout.addWidget(self.records, 1)
            self.inspect = QPushButton('Inspect selected record')
            self.inspect.setAutoDefault(False)
            layout.addWidget(self.inspect)
            self.capture = QPushButton('Add from original…')
            self.capture.setAutoDefault(False)
            self.capture.clicked.connect(self.captureRequested)
            layout.addWidget(self.capture)
            modes = QHBoxLayout()
            self.group = QButtonGroup(self)
            self.required, self.optional, self.exclude = (QRadioButton(name) for name in ('Required', 'Optional', 'Excluded'))
            for button in (self.required, self.optional, self.exclude):
                self.group.addButton(button)
                button.setAccessibleName('Selected record request mode: ' + button.text())
                button.setAccessibleDescription('Changes this request only; never approves a record.')
                modes.addWidget(button)
                button.clicked.connect(lambda checked=False, b=button: self.modeRequested.emit(b.text()))
            layout.addLayout(modes)
            self.bulk = QPushButton('Exclude optional for this request')
            self.bulk.setAutoDefault(False)
            self.bulk.clicked.connect(self.excludeOptionalRequested)
            layout.addWidget(self.bulk)
            self.lifetime = QLabel('Required pins stay until changed. Exclusions reset after this request/reset. No mode approves reuse.')
            self.lifetime.setWordWrap(True)
            layout.addWidget(self.lifetime)
            self.history_disclosure = QLabel('Excluded as memory. Its original text can still be included '
                'through previous messages or explicit History selections.')
            self.history_disclosure.setWordWrap(True)
            self.history_disclosure.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.history_disclosure)
            self.filter.textChanged.connect(self.apply_filter)
            self.records.currentRowChanged.connect(self.remember_selection)
            for first, second in ((self.filter, self.records), (self.records, self.required),
                    (self.required, self.optional), (self.optional, self.exclude), (self.exclude, self.inspect)):
                QWidget.setTabOrder(first, second)

        def remember_selection(self, *_):
            item = self.records.currentItem()
            if item is not None:
                self.selected_key = item.data(Qt.ItemDataRole.UserRole)

        def set_rows(self, rows):
            self.rows = rows
            self.apply_filter()

        def apply_filter(self, *_):
            selected = self.selected_key
            scroll = self.records.verticalScrollBar().value()
            text = self.filter.text().casefold()
            visible = tuple(row for row in self.rows if text in ' '.join((row.kind, row.kind.replace('_', ' '), row.statement,
                row.disposition, row.approval, 'approved for reuse' if row.approval == 'approved_for_context' else '',
                row.requested, row.outcome, *row.reasons)).casefold())
            self.records.blockSignals(True)
            self.model.beginResetModel()
            self.model.rows = visible
            self.model.endResetModel()
            chosen = next((i for i, row in enumerate(visible) if row.record_id == selected), -1)
            self.records.setCurrentRow(chosen)
            self.records.verticalScrollBar().setValue(scroll)
            self.records.blockSignals(False)
            self.count.setText(f'{len(visible)} visible · {len(self.rows) - len(visible)} hidden · {len(self.rows)} session records')
            self.selected_key = selected

        def show_mode(self, mode):
            for button in (self.required, self.optional, self.exclude):
                button.setChecked(button.text() == mode)

    return Inventory(parent)
