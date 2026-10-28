"""Lazy native context presentation. No I/O, bodies, preparation or domain rules."""
from __future__ import annotations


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
