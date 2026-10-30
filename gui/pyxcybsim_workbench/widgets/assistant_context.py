"""Lazy native context presentation. No I/O, bodies, preparation or domain rules."""
from __future__ import annotations


def create_sources_inventory(parent=None):
    """Ephemeral Sources presentation; signals request existing local workers.

    Checking a candidate never reads it. Suggestions only check another row;
    consultation needs the separate explicit read action. No request DTO, store,
    provider route or authorization is created here.
    """
    from PySide6.QtCore import Qt, Signal
    from PySide6.QtWidgets import (
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    class Sources(QWidget):
        discoveryRequested = Signal()
        consultationRequested = Signal()
        currentnessRequested = Signal()
        selectionChanged = Signal()

        def __init__(self, parent):
            super().__init__(parent)
            self.setObjectName("llm_sources_inventory")
            self.discovery = None
            self.observations = ()
            layout = QVBoxLayout(self)
            self.info = QLabel()
            self.info.setWordWrap(True)
            self.info.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.info)
            self.filter = QLineEdit()
            self.filter.setPlaceholderText("Filter discovered source names")
            self.filter.setAccessibleName("Filter Sources candidates")
            layout.addWidget(self.filter)
            self.candidates = QListWidget()
            self.candidates.setAccessibleName("Sources candidates; Space selects for later consultation")
            layout.addWidget(self.candidates, 1)
            actions = QVBoxLayout()
            self.discover = QPushButton("&Discover project sources")
            self.consult = QPushButton("&Consult checked saved sources")
            self.check = QPushButton("&Recheck captured bytes")
            for button, signal in ((self.discover, self.discoveryRequested),
                                   (self.consult, self.consultationRequested), (self.check, self.currentnessRequested)):
                button.setAutoDefault(False)
                button.clicked.connect(signal.emit)
                actions.addWidget(button)
            layout.addLayout(actions)
            self.details = QPlainTextEdit()
            self.details.setReadOnly(True)
            self.details.setAccessibleName("Source state, captured identity, extent, omissions and saved text")
            layout.addWidget(self.details, 2)
            self.relations = QListWidget()
            self.relations.setAccessibleName("Informative static source relationships; completeness unknown")
            layout.addWidget(self.relations, 1)
            self.add_suggestion = QPushButton("Select highlighted internal candidate (no read)")
            self.add_suggestion.setAutoDefault(False)
            layout.addWidget(self.add_suggestion)
            self.add_suggestion.clicked.connect(self.select_suggestion)
            self.candidates.currentRowChanged.connect(self.show_source)
            self.candidates.itemChanged.connect(self.selection_changed)
            self.filter.textChanged.connect(self.filter_names)
            for a, b in ((self.filter, self.candidates), (self.candidates, self.consult),
                         (self.consult, self.check), (self.check, self.details),
                         (self.details, self.relations), (self.relations, self.add_suggestion)):
                QWidget.setTabOrder(a, b)
            self.reset()

        def reset(self):
            self.discovery = None
            self.observations = ()
            self._selection = ()
            self.transmissions = {}
            self.dispatch_status = "No provider operation recorded."
            self.candidates.clear()
            self.relations.clear()
            self.details.clear()
            self.info.setText("Sources: choose a project association, then Discover. No sources acquired. "
                "Checking names sends and reads nothing. Consult explicitly reads checked saved files "
                "(all saved notebook cells; outputs omitted). Checked consulted sources enter the next Preview. "
                "Review and Send require separate authorization.")
            self.selectionChanged.emit()

        def set_discovery(self, discovery):
            self.reset()
            self.discovery = discovery
            self.info.setText("Project: " + discovery.project + "\n" + "\n".join(discovery.limitations)
                + "\nChecked consulted sources enter Preview; unconsulted selections block preparation. "
                "Consulting and Preview never authorize transmission.")
            for candidate in discovery.candidates:
                item = QListWidgetItem(candidate.logical_path)
                item.setData(Qt.ItemDataRole.UserRole, candidate)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.candidates.addItem(item)
            self.filter_names()

        def selections(self):
            return tuple(self.candidates.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.candidates.count())
                if self.candidates.item(i).checkState() == Qt.CheckState.Checked)

        def selection_changed(self, *_):
            selected = self.selections()
            if selected != self._selection:
                self._selection = selected
                self.selectionChanged.emit()

        def record_outcome(self, outcome):
            """Present existing shared operation evidence, never infer from Preview."""
            self.dispatch_status = outcome.source_dispatch
            for handle, evidence in outcome.source_transmissions:
                self.transmissions.setdefault((handle, evidence.content_identity), []).append(evidence)
            self.show_source()

        def record_pending(self):
            self.dispatch_status = "Authorized operation; dispatch unknown until the shared result is observed"
            self.show_source()

        def set_observations(self, observations):
            merged = {o.selection: o for o in self.observations}
            merged.update((o.selection, o) for o in observations)
            self.observations = observations = tuple(merged.values())
            for i in range(self.candidates.count()):
                item = self.candidates.item(i)
                selection = item.data(Qt.ItemDataRole.UserRole)
                observation = next((o for o in observations if o.selection == selection), None)
                state = ("REFERENCED · not consulted" if observation is None else
                         "READ FAILED: " + observation.diagnostic if observation.fact is None else
                         "CONSULTED · " + observation.freshness)
                item.setText(selection.logical_path + " [" + state + "]")
            if self.candidates.currentRow() < 0 and observations:
                for i in range(self.candidates.count()):
                    if self.candidates.item(i).data(Qt.ItemDataRole.UserRole) == observations[0].selection:
                        self.candidates.setCurrentRow(i)
                        break
            self.show_source()
            self.selectionChanged.emit()

        def filter_names(self, *_):
            for i in range(self.candidates.count()):
                item = self.candidates.item(i)
                item.setHidden(self.filter.text().casefold() not in item.text().casefold())

        def show_source(self, *_):
            self.relations.clear()
            item = self.candidates.currentItem()
            if item is None:
                self.details.clear()
                return
            selected = item.data(Qt.ItemDataRole.UserRole)
            observation = next((o for o in self.observations if o.selection == selected), None)
            if observation is None:
                self.details.setPlainText(selected.logical_path + "\nREFERENCED candidate: name only; "
                    "content NOT CONSULTED. No content hash. TRANSMITTED: no.")
                return
            if observation.fact is None:
                self.details.setPlainText(selected.logical_path + "\nAcquisition failed: " + observation.diagnostic
                    + "\nNo substitute acquired. TRANSMITTED: no.")
                return
            fact, analysis = observation.fact, observation.analysis
            content = fact.content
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
                    break

    return Sources(parent)


def create_context_summary(parent=None, *, reference=None):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QSizePolicy, QToolButton, QVBoxLayout

    class ContextSummary(QToolButton):
        def resizeEvent(self, event):  # noqa: N802
            super().resizeEvent(event)
            if hasattr(self, 'view'):
                self.fit_summary()

        def fit_summary(self):
            baseline = reference.sizeHint().height() if reference is not None else self.fontMetrics().height() + 10
            height = baseline
            if self.view.items or self.view.preview_hash:
                height = max(height, self.label.heightForWidth(max(1, self.width() - 12)) + 6)
            if self.minimumHeight() != height or self.maximumHeight() != height:
                self.setFixedHeight(height)

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            if reference is not None:
                reference.ensurePolished()
            if hasattr(self, 'view'):
                self.set_view(self.view)

        def set_view(self, view):
            self.view = view
            compact = 'Expired' if view.state.startswith('Expired') else view.state
            self.label.setText(view.summary if view.items or view.preview_hash
                else compact + ' · Memory: 0…')
            self.fit_summary()
            self.setAccessibleName(view.summary + '. Open context details')
            self.setAccessibleDescription('R: Required; O: Optional; X: Excluded. ' + '\n'.join(view.details))
            self.setToolTip(view.summary + '\nClick for inclusion, omissions and exact payload access.')

    button = ContextSummary(parent)
    layout = QVBoxLayout(button)
    layout.setContentsMargins(6, 3, 6, 3)
    button.label = QLabel(button)
    button.label.setTextFormat(Qt.TextFormat.PlainText)
    button.label.setWordWrap(True)
    button.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    button.label.setMinimumWidth(0)
    layout.addWidget(button.label)
    button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    button.setMinimumWidth(85)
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
                    f"{row.requested} · {row.outcome} · {', '.join(row.reasons) or 'freshness not assessed'}")
            if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleDescriptionRole):
                return '\n'.join((row.kind, row.statement, row.requested, row.outcome, *row.reasons, *row.origins))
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
