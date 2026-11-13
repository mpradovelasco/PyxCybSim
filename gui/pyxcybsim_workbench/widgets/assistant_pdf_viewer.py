"""Native controls for inspecting a captured PDF and reviewing a local extraction."""
from __future__ import annotations

from core.llm.research import ResearchError


def open_pdf_viewer(parent, session, source, *, selected_range=None, invalidate, add_to_question, message):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QImage, QPixmap
    from PySide6.QtWidgets import (
        QDialog,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSplitter,
        QVBoxLayout,
        QWidget,
    )

    from .assistant_pdf_render import render_pdf_page
    from .llm_execution_worker import LlmExecutionWorker
    from .safe_wheel import form_control_classes

    Combo, Spin = form_control_classes()
    count = source.pdf_page_count

    class Viewer(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setObjectName("assistant_pdf_viewer")
            self.setWindowTitle("PDF reader")
            self.setWindowModality(Qt.WindowModality.WindowModal)
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self._render_job = self._extract_job = self._review = self._pixmap = None
            self._timer = QTimer(self, interval=30)
            self._timer.timeout.connect(self.poll_jobs)
            self.finished.connect(self.stop_jobs)
            layout = QVBoxLayout(self)
            name = QLabel()
            name.setTextFormat(Qt.TextFormat.PlainText)
            name.setText(source.title)
            name.setWordWrap(True)
            font = name.font()
            font.setBold(True)
            font.setPointSizeF(font.pointSizeF() + 2)
            name.setFont(font)
            layout.addWidget(name)
            identity = QLabel()
            identity.setTextFormat(Qt.TextFormat.PlainText)
            identity.setText(f"{source.canonical_url}\n{count} physical pages · {source.content_bytes:,} bytes")
            identity.setWordWrap(True)
            identity.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            identity.setToolTip(f"SHA-256 {source.content_sha256}")
            identity.setAccessibleName("PDF source, page count and size")
            layout.addWidget(identity)

            navigation = QHBoxLayout()
            layout.addLayout(navigation)
            self.previous = QPushButton("Previous")
            self.previous.setAccessibleName("Previous PDF page")
            self.next = QPushButton("Next")
            self.next.setAccessibleName("Next PDF page")
            self.page = self.page_spin("Displayed PDF page")
            self.page.setObjectName("assistant_pdf_viewer_page")
            self.page.setSuffix(f" / {count}")
            navigation.addWidget(self.previous)
            navigation.addWidget(self.page)
            navigation.addWidget(self.next)
            navigation.addStretch()
            self.zoom = Combo()
            self.zoom.setAccessibleName("PDF zoom")
            self.zoom.addItem("Fit width", None)
            self.zoom.addItem("100%", 1.0)
            self.zoom.addItem("150%", 1.5)
            navigation.addWidget(self.zoom)
            self.previous.clicked.connect(lambda: self.page.setValue(self.page.value() - 1))
            self.next.clicked.connect(lambda: self.page.setValue(self.page.value() + 1))
            self.page.valueChanged.connect(self.render)
            self.zoom.currentIndexChanged.connect(self.update_image)

            self.split = QSplitter(Qt.Orientation.Horizontal)
            self.split.setChildrenCollapsible(False)
            layout.addWidget(self.split, 1)
            self.canvas = QLabel("Rendering page…")
            self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.canvas.setAccessibleName("Rendered PDF page")
            self.scroll = QScrollArea()
            self.scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            self.scroll.setWidget(self.canvas)
            self.split.addWidget(self.scroll)
            self.scroll.viewport().installEventFilter(self)
            review = QWidget()
            review_layout = QVBoxLayout(review)
            review_layout.setContentsMargins(0, 0, 0, 0)
            self.review_pages = QListWidget()
            self.review_pages.setAccessibleName("Extracted pages selected for the question")
            self.review_pages.setMaximumHeight(102)
            self.review_pages.currentItemChanged.connect(self.show_text)
            self.review_pages.itemChanged.connect(lambda _item: self.update_add())
            review_layout.addWidget(self.review_pages)
            self.text = QPlainTextEdit()
            self.text.setReadOnly(True)
            self.text.setAccessibleName("Text extracted from the selected review page")
            self.text.setPlaceholderText("Extract the selected interval to review its text here.")
            review_layout.addWidget(self.text, 1)
            self.split.addWidget(review)
            self.split.setSizes([540, 290])

            selection = QHBoxLayout()
            layout.addLayout(selection)
            self.scope = Combo()
            self.scope.setObjectName("assistant_pdf_range_mode")
            self.scope.setAccessibleName("PDF extraction selection")
            self.scope.addItem("Entire document", False)
            self.scope.addItem("Page range", True)
            selection.addWidget(self.scope)
            self.first = self.page_spin("First PDF page")
            self.last = self.page_spin("Last PDF page")
            self.first.setObjectName("assistant_pdf_range_first")
            self.last.setObjectName("assistant_pdf_range_last")
            self.first.setPrefix("From ")
            self.last.setPrefix("To ")
            first, last = selected_range or (1, count)
            self.first.setValue(first)
            self.last.setValue(last)
            self.scope.setCurrentIndex(int((first, last) != (1, count)))
            selection.addWidget(self.first)
            selection.addWidget(self.last)
            selection.addStretch()
            self.extract = QPushButton("Extract selected pages")
            self.extract.setObjectName("assistant_pdf_extract")
            self.extract.clicked.connect(self.extract_pages)
            selection.addWidget(self.extract)
            self.scope.currentIndexChanged.connect(self.range_changed)
            self.first.valueChanged.connect(self.range_changed)
            self.last.valueChanged.connect(self.range_changed)

            self.interval = QLabel()
            self.interval.setAccessibleName("Selected inclusive PDF page interval")
            layout.addWidget(self.interval)
            self.status = QLabel("Opening the PDF prepares a page image only.")
            self.status.setWordWrap(True)
            self.status.setAccessibleName("PDF extraction and evidence status")
            layout.addWidget(self.status)
            actions = QHBoxLayout()
            layout.addLayout(actions)
            actions.addStretch()
            close = QPushButton("Close")
            close.clicked.connect(self.reject)
            self.add = QPushButton("Add selected text to Conversation")
            self.add.setObjectName("assistant_pdf_add")
            self.add.clicked.connect(self.stage)
            self.add.setEnabled(False)
            actions.addWidget(close)
            actions.addWidget(self.add)
            for button in (self.previous, self.next, self.extract, close, self.add):
                button.setAutoDefault(False)
            self.update_range()
            available = self.screen().availableGeometry()
            self.resize(min(930, available.width() - 30), min(690, available.height() - 55))
            self.page.setFocus()
            self.render()

        @staticmethod
        def page_spin(label):
            box = Spin()
            box.setRange(1, count)
            box.setKeyboardTracking(False)
            box.setAccessibleName(label)
            return box

        def eventFilter(self, obj, event):
            from PySide6.QtCore import QEvent

            if obj is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
                self.update_image()
            return super().eventFilter(obj, event)

        def render(self):
            if self._render_job is not None:
                self._render_job.cancel()
            page = self.page.value()
            self.previous.setEnabled(page > 1)
            self.next.setEnabled(page < count)
            self._pixmap = None
            self.canvas.setText("Rendering page…")
            self.canvas.adjustSize()
            self._render_job = LlmExecutionWorker(lambda token:
                render_pdf_page(session.pdf_bytes(source), page, count, cancelled=lambda: token.cancelled))
            self._render_job.start()
            self._timer.start()

        def update_image(self):
            if self._pixmap is None:
                return
            factor = self.zoom.currentData()
            if factor is None:
                width = max(60, self.scroll.viewport().width() - 18)
            else:
                width = round(720 * factor)
            image = self._pixmap.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)
            self.canvas.setPixmap(image)
            self.canvas.resize(image.size())

        def selected_range(self):
            return (self.first.value(), self.last.value()) if self.scope.currentData() else (1, count)

        def update_range(self):
            first, last = self.selected_range()
            page_range = bool(self.scope.currentData())
            self.first.setVisible(page_range)
            self.last.setVisible(page_range)
            if first <= last:
                selected = last - first + 1
                self.interval.setText(f"Pages {first}–{last} of {count}, inclusive · {selected} selected.")
            else:
                self.interval.setText("Choose an end page at or after the start page.")
            self.extract.setEnabled(first <= last and self._extract_job is None)

        def range_changed(self):
            if self._extract_job is not None:
                self._extract_job.cancel()
                self._extract_job = None
            try:
                invalidate()
            except ResearchError as exc:
                self.status.setText(message(exc.code))
                return
            self.clear_review()
            self.update_range()
            self.status.setText("Selection changed. Extract the current interval to review its text.")

        def clear_review(self):
            self._review = None
            self.review_pages.clear()
            self.text.clear()
            self.update_add()

        def extract_pages(self):
            first, last = self.selected_range()
            if self._extract_job is not None or first > last:
                return
            try:
                invalidate()
            except ResearchError as exc:
                self.status.setText(message(exc.code))
                return
            self.clear_review()
            self.status.setText("Extracting the selected pages locally…")
            self._extract_job = LlmExecutionWorker(lambda token: session.extract_pdf_selection(
                source, first, last, cancelled=lambda: token.cancelled))
            self._extract_job.start()
            self.update_range()
            self._timer.start()

        def poll_jobs(self):
            if self._render_job is not None and (result := self._render_job.poll()) is not None:
                self._render_job = None
                ok, value = result
                if ok:
                    try:
                        session.pdf_bytes(source)
                    except ResearchError as exc:
                        self.canvas.setText(message(exc.code))
                    else:
                        width, height, rgb = value
                        image = QImage(rgb, width, height, width * 3, QImage.Format.Format_RGB888)
                        self._pixmap = QPixmap.fromImage(image.copy())
                        self.update_image()
                else:
                    self.canvas.setText(message(value))
                    self.canvas.adjustSize()
            if self._extract_job is not None and (result := self._extract_job.poll()) is not None:
                self._extract_job = None
                ok, value = result
                if ok:
                    self.show_review(value)
                else:
                    self.status.setText(message(value))
                self.update_range()
            if self._render_job is None and self._extract_job is None:
                self._timer.stop()

        def show_review(self, review):
            self._review = review
            for page in review.pages:
                if not page.text:
                    continue
                item = QListWidgetItem(f"Page {page.page_number} · {len(page.text):,} characters"
                                       + (" · shortened" if page.truncated else ""))
                item.setData(Qt.ItemDataRole.UserRole, page)
                item.setCheckState(Qt.CheckState.Checked)
                self.review_pages.addItem(item)
            self.review_pages.setCurrentRow(0)
            readable = sum(bool(page.text) for page in review.pages)
            details = [f"Pages {review.first_page}–{review.last_page}: "
                       f"{readable} with text, {review.character_count:,} characters."]
            if review.blank_pages:
                details.append("No readable text on pages " + ", ".join(map(str, review.blank_pages)) + ". No OCR.")
            if review.omitted_pages:
                details.append("Omitted by limits: " + ", ".join(map(str, review.omitted_pages)) + ".")
            if "pdf_page_limit_reached" in review.omissions:
                details.append("The configured page limit was reached.")
            if "pdf_character_limit_reached" in review.omissions:
                details.append("The configured total character limit was reached.")
            if "pdf_page_text_truncated" in review.omissions:
                details.append("Shortened pages are marked in the list. Review them before adding.")
            if readable:
                details.append("Only checked page text will be added to the draft.")
            else:
                details.append("Choose another range to find readable text.")
            self.status.setText(" ".join(details))
            self.update_add()

        def show_text(self, item, _previous):
            page = None if item is None else item.data(Qt.ItemDataRole.UserRole)
            self.text.setPlainText("" if page is None else page.text)

        def checked_pages(self):
            return tuple(item.data(Qt.ItemDataRole.UserRole).page_number
                         for index in range(self.review_pages.count())
                         if (item := self.review_pages.item(index)).checkState() == Qt.CheckState.Checked)

        def update_add(self):
            self.add.setEnabled(self._review is not None and bool(self.checked_pages()))

        def stage(self):
            if self._review is None:
                return
            try:
                pages = session.stage_pdf_selection(self._review, pages=self.checked_pages())
                add_to_question(pages)
            except ResearchError as exc:
                self.status.setText(message(exc.code))
                return
            self.accept()

        def stop_jobs(self, _result):
            self._timer.stop()
            for job in (self._render_job, self._extract_job):
                if job is not None:
                    job.cancel()

    viewer = Viewer()
    viewer.show()
    return viewer
