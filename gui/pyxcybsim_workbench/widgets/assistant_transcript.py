"""Bounded Qt transcript projection. Original turns never live in row widgets.

No Qt import until construction. This module owns presentation only; it never
reads files, persists history, prepares requests or authorizes provider work.
"""
from __future__ import annotations

import bisect
import re
from collections import OrderedDict
from dataclasses import dataclass
from queue import Queue
from threading import Thread

from .assistant_rendering import (
    DISPLAY_DEFERRED,
    MAX_TEXT,
    RenderedAnswer,
    _inline_code_spans,
    _inline_parts,
    _markdown_blocks,
    _math_spans,
    clear_answer_browser,
    create_answer_browser,
    populate_answer_browser,
    render_answer,
)

MAX_ROWS = 24
MAX_CACHE = 24
MAX_CACHED_IMAGE_BYTES = 2 * 1024 * 1024
PAGE_CHARS = 4000
PAGE_LINES = 50
READER_OVERLAP = 200

_MATH_EXPLANATIONS = {
    "math_unsupported_command": "This formula uses a mathematical command outside the supported notation.",
    "math_html_entity": "This formula contains an HTML entity, which is preserved as literal text.",
    "math_unsupported_glyph": "A character in this formula has no supported display glyph.",
    "math_parse_failure": "The local renderer could not parse this formula.",
    "math_unsafe_svg": "The local renderer did not produce usable mathematical geometry.",
    "math_resource_limit": "This formula exceeds a size, complexity or raster limit for a single formula.",
    "math_renderer_unavailable": "The local math runtime is missing or could not be verified.",
    "math_process_failed": "The local math renderer did not return a usable result.",
    "math_transport_limit": "The local math renderer exceeded a reply limit.",
    "math_cancelled": "Local math rendering was cancelled.",
    "math_timeout": "The local math renderer ran out of time.",
}
_RETRYABLE = frozenset({
    "math_cancelled", "math_timeout", "math_renderer_unavailable", "math_process_failed",
    "math_transport_limit", "math_image_decode_failed", "render_failed",
})


@dataclass(frozen=True)
class TranscriptTurn:
    identity: str
    role: str
    markdown: str
    research_attribution: str = ""


def text_page(text, start=0):
    """Explicit visual pages only. Copy and request context retain the original."""
    end = min(len(text), start + PAGE_CHARS)
    pos = start - 1
    for _ in range(PAGE_LINES):
        pos = text.find("\n", pos + 1, end)
        if pos < 0:
            break
    else:
        end = pos + 1
    return text[start:end], end


def code_blocks(text):
    return tuple(text[start:end] for kind, start, end in _markdown_blocks(text) if kind == "pre")


def response_text(text):
    """Readable copy, preserving literal code and mathematical source exactly.

    No Qt document, fetching or typesetting. Parsing is capped at the existing
    renderer text limit; oversized/unsupported constructs retain their original
    notation rather than truncating or guessing. Line-level prose work is capped
    at PAGE_CHARS. Fences and literal spans are never sent through prose rules.
    """
    if len(text) > MAX_TEXT:
        return text
    return "".join(_copy_inline(value) if kind == 'prose' else value for kind, value in _copy_blocks(text))


def _copy_blocks(text):
    for kind, start, end in _markdown_blocks(text):
        value = text[start:end]
        if kind != "prose":
            yield kind, value
            continue
        if not re.search(r"^(?: {4}|\t)", value, re.MULTILINE):
            yield "prose", value
            continue
        displays = ((lo, hi) for part, lo, hi, _ in _inline_parts(value) if part == "display")
        display = next(displays, None)
        offset = 0
        prose = []
        for line in value.splitlines(keepends=True):
            while display is not None and display[1] <= offset:
                display = next(displays, None)
            end_of_line = offset + len(line)
            inside_display = display is not None and display[0] < end_of_line
            if line.startswith(("    ", "\t")) and not inside_display:
                yield "prose", "".join(prose)
                prose.clear()
                yield "literal", line
            else:
                prose.append(line)
            offset = end_of_line
        yield "prose", "".join(prose)


def _copy_inline(text):
    output, cursor = [], 0
    for start, end, code in _inline_code_spans(text):
        output.extend((_copy_math(text[cursor:start]), code))
        cursor = end
    output.append(_copy_math(text[cursor:]))
    return "".join(output)


def _copy_math(text):
    output, cursor = [], 0
    for start, end, _, _ in _math_spans(text):
        output.extend((_copy_prose(text[cursor:start]), text[start:end]))
        cursor = end
    output.append(_copy_prose(text[cursor:]))
    return "".join(output)


def _copy_prose(text):
    output = []
    for line in text.splitlines(keepends=True):
        # Preserve indented code, escaped syntax and long/adversarial lines.
        if len(line) > PAGE_CHARS or line.startswith(('    ', '\t')) or '\\' in line or '$' in line:
            output.append(line)
            continue
        line = re.sub(r"^ {0,3}#{1,6}[ \t]+", "", line)
        line = re.sub(r"^([ \t]*)>[ \t]?", r"\1", line)
        line = re.sub(r"\[([^\]\n]+)\]\([^\s)]+\)", r"\1", line)
        # Keep list bullets/numbers and table separators as readable structure.
        # Only paired emphasis with non-whitespace contents is presentation.
        for marker in ('**', '__', '~~', '*', '_'):
            escaped = re.escape(marker)
            line = re.sub(r"(?<!\w)" + escaped + r"(\S(?:.*?\S)?)" + escaped + r"(?!\w)", r"\1", line)
        output.append(line)
    return "".join(output)


def create_transcript(parent=None):
    from PySide6.QtCore import QAbstractListModel, QEvent, QModelIndex, Qt, QTimer, Signal
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import (
        QAbstractScrollArea,
        QApplication,
        QHBoxLayout,
        QInputDialog,
        QLabel,
        QMenu,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QScrollBar,
        QVBoxLayout,
        QWidget,
    )

    from core.llm.client import CancellationToken

    style_events = {
        QEvent.Type.PaletteChange, QEvent.Type.FontChange, QEvent.Type.StyleChange,
        QEvent.Type.DevicePixelRatioChange,
    }

    class TurnModel(QAbstractListModel):
        def __init__(self, owner):
            super().__init__(owner)
            self.turns = []

        def rowCount(self, parent=None):  # noqa: N802
            return 0 if parent is not None and parent.isValid() else len(self.turns)

        def data(self, index, role=Qt.ItemDataRole.DisplayRole):
            if index.isValid() and role == Qt.ItemDataRole.DisplayRole:
                return self.turns[index.row()].markdown
            return None

    class Row(QWidget):
        def __init__(self, view):
            super().__init__(view.viewport())
            self.view, self.index, self.stamp = view, -1, None
            self.request_key = None
            self._details = (), None
            box = QVBoxLayout(self)
            box.setContentsMargins(14, 12, 14, 12)
            header = QHBoxLayout()
            self.role = QLabel()
            self.role.setTextFormat(Qt.TextFormat.PlainText)
            self.role.setStyleSheet("font-weight: 600;")
            header.addWidget(self.role, 1)
            self.copy = QPushButton("Copy")
            self.copy.setAccessibleName("Copy response, original Markdown or code")
            self.copy.clicked.connect(self.copy_menu)
            header.addWidget(self.copy)
            self.resume = QPushButton("Resume display")
            self.resume.setAutoDefault(False)
            self.resume.setToolTip("Retry local rendering only. Original text and Copy remain available. This never sends a provider request.")
            self.resume.clicked.connect(self.display_action)
            header.addWidget(self.resume)
            box.addLayout(header)
            self.render_notice = QLabel()
            self.render_notice.setWordWrap(True)
            self.render_notice.setTextFormat(Qt.TextFormat.PlainText)
            box.addWidget(self.render_notice)
            self.browser = create_answer_browser(RenderedAnswer(""), self)
            self.browser.setMinimumHeight(1)
            self.browser.setMaximumHeight(16777215)
            self.browser.setFrameShape(self.browser.Shape.NoFrame)
            self.browser.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            horizontal = self.browser.horizontalScrollBar()
            horizontal.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            horizontal.setInvertedControls(False)
            horizontal.setAccessibleName("Scroll wide content in this message")
            self.browser.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.browser.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse |
                Qt.TextInteractionFlag.TextSelectableByKeyboard | Qt.TextInteractionFlag.LinksAccessibleByMouse)
            self.browser.installEventFilter(view)
            self.browser.viewport().installEventFilter(view)
            self.browser.selectionChanged.connect(view.schedule)
            reading = QHBoxLayout()
            reading.setContentsMargins(0, 0, 0, 0)
            reading.addWidget(self.browser, 1)
            self.reading_bar = QScrollBar(Qt.Orientation.Vertical)
            self.reading_bar.setAccessibleName("Position in complete original message")
            self.reading_bar.valueChanged.connect(self.seek)
            reading.addWidget(self.reading_bar)
            box.addLayout(reading)
            self.reading = reading
            self.position = QLabel()
            self.position.setTextFormat(Qt.TextFormat.PlainText)
            box.addWidget(self.position)
            self.more = QPushButton()
            self.more.setAutoDefault(False)
            self.more.clicked.connect(self.toggle_expanded)
            box.addWidget(self.more)
            self.research_attribution = None

        def show_research_attribution(self, text):
            if text and self.research_attribution is None:
                card = QPlainTextEdit()
                card.setReadOnly(True)
                card.setFixedHeight(115)
                card.setAccessibleName("Research attribution for this answer")
                self.layout().addWidget(card)
                self.research_attribution = card
            card = self.research_attribution
            if card is not None:
                if card.toPlainText() != text:
                    card.setPlainText(text)
                card.setVisible(bool(text))

        def copy_menu(self):
            # Freeze originals before the menu's nested event loop: resize,
            # clear or row eviction must never retarget an already-open action.
            original = self.view.model.turns[self.index].markdown
            blocks = code_blocks(original)
            menu = QMenu(self)
            menu.addAction("Copy response", lambda: QApplication.clipboard().setText(response_text(original)))
            menu.addAction("Copy original Markdown", lambda: QApplication.clipboard().setText(original))
            for i, block in enumerate(blocks[:32]):
                menu.addAction(f"Copy code block {i + 1}", lambda checked=False, block=block: QApplication.clipboard().setText(block))
            if len(blocks) > 32:
                def choose_block():
                    index, ok = QInputDialog.getInt(self, "Copy code block", f"Block number (1–{len(blocks)})", 33, 1, len(blocks))
                    if ok:
                        QApplication.clipboard().setText(blocks[index - 1])
                menu.addAction("Choose another code block…", choose_block)
            menu.exec(self.copy.mapToGlobal(self.copy.rect().bottomLeft()))
            menu.deleteLater()

        def display_action(self):
            if self.view._paused_style is not None:
                self.view.retry_render()
                return
            if self.stamp is None:
                return
            stamp, revision = self.stamp, self.view.revision
            diagnostics, math_fallback = self._details
            if not diagnostics:
                return
            dialog = QMessageBox(self)
            dialog.setWindowTitle("Display details")
            dialog.setTextFormat(Qt.TextFormat.PlainText)
            explanations = []
            if math_fallback:
                reason, excerpt = math_fallback
                explanation = _MATH_EXPLANATIONS.get(reason, "The renderer could not interpret this formula.")
                explanations.extend((explanation, excerpt))
            if DISPLAY_DEFERRED in diagnostics:
                explanations.append("Additional formulas will be rendered as you scroll through the message.")
            if "math_image_decode_failed" in diagnostics:
                explanations.append("The display could not load a formula image. Its original notation is shown.")
            if not explanations:
                explanations.append("Part of this answer is displayed as plain text.")
            explanations.append("Copy original Markdown preserves the complete answer.")
            dialog.setText("\n\n".join(explanations))
            dialog.setDetailedText("\n".join(diagnostics))
            retry = None
            if _RETRYABLE.intersection(diagnostics):
                retry = dialog.addButton("Retry display", QMessageBox.ButtonRole.ActionRole)
            dialog.addButton(QMessageBox.StandardButton.Close)
            dialog.exec()
            if retry and dialog.clickedButton() is retry and self.stamp == stamp and self.view.revision == revision:
                self.view.retry_render()
            dialog.deleteLater()

        def release(self):
            if self.index in self.view.expanded and self.stamp and self.stamp[0] == self.request_key:
                local = self.browser.verticalScrollBar()
                self.view.reader_scroll[self.index] = (
                    local.value() / max(1, local.maximum()), self.browser.horizontalScrollBar().value(),
                )
            clear_answer_browser(self.browser)
            self.show_research_attribution("")
            self.index, self.stamp = -1, None
            self.request_key = None
            self._details = (), None
            self._scroll_edge = 0
            self.hide()

        def toggle_expanded(self):
            if self.index in self.view.expanded:
                self.view.expanded.remove(self.index)
                self.view.pages[self.index] = 0
                self.view.page_ends.pop(self.index, None)
                self.view.reader_scroll.pop(self.index, None)
            else:
                self.view.expanded.add(self.index)
                self.view.pages.setdefault(self.index, 0)
            self._measurement = None
            self.view.schedule()
            self.browser.setFocus()

        def seek(self, position):
            if self.index not in self.view.expanded or not 0 <= self.index < len(self.view.model.turns):
                return
            text = self.view.model.turns[self.index].markdown
            self.set_read_window(max(0, min(position, len(text) - 1)))

        def set_read_window(self, start, *, end=None, edge=0):
            if (start == self.view.pages.get(self.index, 0)
                    and end == self.view.page_ends.get(self.index)):
                return
            self.view.pages[self.index] = start
            if end is None:
                self.view.page_ends.pop(self.index, None)
            else:
                self.view.page_ends[self.index] = end
            self.view.reader_scroll.pop(self.index, None)
            self._scroll_edge = edge
            self._measurement = None
            self.view.schedule()

        def read_step(self, direction, *, page=False):
            """Scroll the current bounded document, then slide with overlap."""
            if self.browser.textCursor().hasSelection():
                return  # Never destroy a selection merely to load another window.
            local = self.browser.verticalScrollBar()
            step = local.pageStep() if page else max(1, self.browser.fontMetrics().height() * 3)
            if (direction > 0 and local.value() < local.maximum()) or (direction < 0 and local.value() > 0):
                local.setValue(local.value() + direction * step)
                return
            if self.request_key is None:
                return
            # The literal placeholder may reach past the admitted math page.
            # Wait for its actual boundary, except while reading in display pause.
            if not self.stamp[1] and self.view._paused_style is None:
                return
            length = len(self.view.model.turns[self.index].markdown)
            start, end = self._reading_range
            # Overlap only through text outside the edge images. Re-admitting
            # a heavy overlap could fill a fresh page before advancing at all.
            first_image, last_image = self._image_edges
            cut = (start, end) != (self.request_key[1], self.request_key[3])
            if direction > 0 and end < length:
                target = end if cut else max(start + 1, end - READER_OVERLAP, last_image)
                self.set_read_window(target)
            elif direction < 0 and start > 0:
                target = start if cut else min(end - 1, start + READER_OVERLAP, first_image)
                self.set_read_window(max(0, target - PAGE_CHARS), end=target, edge=1)

        def bind(self, index, width):
            self.index = index
            turn = self.view.model.turns[index]
            start = self.view.pages.get(index, 0)
            expanded = index in self.view.expanded
            before = self.view.page_ends.get(index) if expanded else None
            if expanded:
                end = before if before is not None else min(len(turn.markdown), start + PAGE_CHARS)
                text = turn.markdown[start:end]
            else:
                text, end = text_page(turn.markdown, start)
            key = (turn.identity, start, self.view.sync_style(), end, before is not None)
            self.request_key = key
            rendered = self.view.cache.get(key)
            paused = self.view._paused_style == key[2]
            current = self.stamp is not None and self.stamp[0] == key
            # The native document owns its images. Encoded LRU eviction does
            # not make an already-projected row pending again.
            stamp = (key, rendered is not None or (current and self.stamp[1]))
            selecting = current and self.browser.textCursor().hasSelection()
            if self.stamp != stamp and not selecting:
                local = self.browser.verticalScrollBar()
                old = self.stamp[0] if self.stamp else None
                same_window = old is not None and (old[:2], old[3:]) == (key[:2], key[3:])
                horizontal = self.browser.horizontalScrollBar()
                if same_window:
                    self._restore_scroll = local.value() / max(1, local.maximum()), horizontal.value()
                else:
                    self._restore_scroll = self.view.reader_scroll.pop(index, (getattr(self, "_scroll_edge", 0), 0))
                self._scroll_edge = 0
                self._measurement = None
                self.role.setText("You" if turn.role == "user" else "Assistant")
                foreground, background = key[2][:2]
                self.role.setStyleSheet(f"font-weight: 600; color: {foreground};")
                colors = foreground, background
                if getattr(self, "_scroll_colors", None) != colors:
                    horizontal.setStyleSheet(
                        f"QScrollBar:horizontal {{ background: {background}; }}"
                        f"QScrollBar::handle:horizontal {{ background: {foreground}; min-width: 24px; }}"
                        "QScrollBar::handle:horizontal:hover, QScrollBar::handle:horizontal:pressed "
                        "{ background: palette(highlight); }"
                        "QScrollBar:horizontal:focus { border: 1px solid palette(highlight); }"
                    )
                    self._scroll_colors = colors
                self.browser.setAccessibleName(f"{self.role.text()} message {index + 1}")
                self.show_research_attribution(turn.research_attribution)
                self._reading_range = start, end
                self._image_edges = end, start
                self._details = (), None
                if rendered is None:
                    clear_answer_browser(self.browser)
                    self.browser.setPlainText(text)
                else:
                    missing_images = populate_answer_browser(self.browser, rendered)
                    self.view.cache.move_to_end(key)
                    self._reading_range = rendered.reading_range or (start, end)
                    diagnostics = rendered.diagnostics
                    if missing_images:
                        diagnostics += ("math_image_decode_failed",)
                    self._details = diagnostics, rendered.math_fallback
                    if rendered.image_spans:
                        self._image_edges = rendered.image_spans[0][0], rendered.image_spans[-1][1]
                self.stamp = stamp
            shown_start, shown_end = self._reading_range
            # Pressure can produce extra pages even in a message shorter than
            # PAGE_CHARS. Keep their positions reachable from the reader.
            overflow_end = shown_end if DISPLAY_DEFERRED in self._details[0] else 0
            from PySide6.QtCore import QSignalBlocker
            with QSignalBlocker(self.reading_bar):
                self.reading_bar.setRange(0, max(shown_start, overflow_end, len(turn.markdown) - PAGE_CHARS))
                self.reading_bar.setPageStep(max(1, shown_end - shown_start - READER_OVERLAP))
                self.reading_bar.setSingleStep(max(1, min(200, shown_end - shown_start)))
                self.reading_bar.setValue(shown_start)
            self.reading_bar.setVisible(expanded)
            self.position.setVisible(expanded)
            self.position.setText(f"Characters {shown_start + 1:,}–{shown_end:,} of {len(turn.markdown):,} · original available in Copy")
            fallback = bool(self._details[0])
            literal_math = self._details[1] is not None or "math_image_decode_failed" in self._details[0]
            self.resume.setVisible(paused or fallback)
            self.resume.setText("Resume display" if paused else "Display details…")
            self.more.setText("Show less" if expanded else "Show more")
            self.more.setAccessibleName(f"{self.more.text()} · message {index + 1}")
            self.browser.setAccessibleDescription(f"Characters {shown_start + 1}–{shown_end} of {len(turn.markdown)}. "
                + ("Scrollable window; use Page Up/Down, wheel or the message position scrollbar. "
                   "Notation crossing a window boundary remains available in original Markdown." if expanded else "Compact preview. Show more to read continuously."))
            measurement = (self.stamp, width, paused, fallback, expanded, self.view.viewport().height())
            if getattr(self, "_measurement", None) != measurement:
                margins = self.layout().contentsMargins()
                available = width - margins.left() - margins.right()
                if expanded:
                    available -= self.reading_bar.sizeHint().width() + self.reading.spacing()
                frame = 2 * self.browser.frameWidth()
                available -= frame
                document = self.browser.document()
                document.setTextWidth(max(1, available))
                size = document.size()
                wide = size.width() > available
                scrollbar = self.browser.horizontalScrollBar().sizeHint().height()
                height = int(size.height() + .999) + 6 + frame + (scrollbar if wide else 0)
                natural_height = height
                if expanded:
                    height = max(self.browser.fontMetrics().height() * 6,
                        min(height, self.browser.fontMetrics().height() * 20, max(120, self.view.viewport().height() * 2 // 3)))
                else:
                    # A formula is one indivisible object. Leave room for a
                    # short system before falling back to the bounded reader.
                    lines = 12 if self.browser._answer_resources else 8
                    height = min(height, max(96, self.browser.fontMetrics().height() * lines))
                self.more.setVisible(expanded or shown_end < len(turn.markdown) or natural_height > height)
                if self.browser.height() != height:
                    self.browser.setFixedHeight(height)
                if hasattr(self, "_restore_scroll"):
                    local = self.browser.verticalScrollBar()
                    ratio, left = self._restore_scroll
                    local.setValue(round(ratio * local.maximum()))
                    self.browser.horizontalScrollBar().setValue(left)
                    del self._restore_scroll
                notices = []
                if paused:
                    notices.append("Display paused. Original text and Copy remain available.")
                elif literal_math:
                    notices.append("Some formulas are shown in their original notation. See Display details for the reason.")
                if wide:
                    notices.append("Scroll horizontally to read the full message.")
                self.render_notice.setText("\n".join(notices))
                self.render_notice.setVisible(bool(notices))
                self._content_height = height + 64 + (32 if not self.more.isHidden() else 0) + (
                    self.render_notice.heightForWidth(max(1, available)) + 8 if notices else 0) + (
                    self.position.sizeHint().height() if expanded else 0)
                if turn.research_attribution:
                    self._content_height += self.research_attribution.height() + self.layout().spacing()
                self._measurement = measurement
            return max(self.view.minimum_row(), self._content_height)

    class Transcript(QAbstractScrollArea):
        activityChanged = Signal(bool)

        def __init__(self):
            super().__init__(parent)
            self.setObjectName("assistant_transcript")
            self.setAccessibleName("Conversation. Page Up and Page Down scroll; Tab selects message controls.")
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.setFrameShape(self.Shape.NoFrame)
            self.model = TurnModel(self)
            self.identities = {}
            self.rows, self.pool, self.pages = {}, [], {}
            self.page_ends, self.reader_scroll = {}, {}
            self.expanded = set()
            self.heights, self.offsets = [], [0]
            self.cache = OrderedDict()
            self.revision = 0
            self.job = None
            self._job_key = None
            self._paused_style = None
            self._active_style = None
            self._lifetime = {"token": None}
            lifetime = self._lifetime
            self.destroyed.connect(lambda *_: lifetime["token"].cancel() if lifetime["token"] else None)
            self.timer = QTimer(self)
            self.timer.setInterval(20)
            self.timer.timeout.connect(self.collect_render)
            self.layout_timer = QTimer(self)
            self.layout_timer.setSingleShot(True)
            self.layout_timer.timeout.connect(self.relayout)
            self.verticalScrollBar().valueChanged.connect(self.scroll_changed)
            self.empty = QLabel("What would you like to explore?\n\nAsk a question, or attach a text file to discuss.", self.viewport())
            self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.empty.setWordWrap(True)
            self.new_message = QPushButton("New response ↓", self.viewport())
            self.new_message.clicked.connect(self.scroll_to_end)
            self.new_message.hide()
            self._follow = True
            self._layout = False
            self._width = 0

        def minimum_row(self):
            return max(100, (self.viewport().height() + MAX_ROWS - 5) // (MAX_ROWS - 4))

        def style_key(self):
            # Workbench QSS styles QTextEdit, not QAbstractScrollArea. Use the
            # actual polished text surface, including while the dock is floating.
            surface = self.pool[0].browser if self.pool else self
            surface.ensurePolished()
            palette, font = surface.palette(), surface.font()
            dpi = surface.logicalDpiY()
            points = font.pointSizeF()
            if points <= 0:
                points = font.pixelSize() * 72 / dpi
            return (palette.color(QPalette.ColorRole.Text).name(),
                    palette.color(QPalette.ColorRole.Base).name(),
                    dpi, font.key(),
                    min(36, max(6, points)), surface.devicePixelRatioF())

        def sync_style(self):
            style = self.style_key()
            if self._active_style is not None and style != self._active_style:
                self.cancel_render(pause=False)
                self._paused_style = None
                self.cache.clear()
            self._active_style = style
            return style

        def append_turn(self, identity, role, markdown, *, research_attribution=""):
            turn = TranscriptTurn(identity, role, markdown, research_attribution)
            if identity in self.identities:
                existing = self.model.turns[self.identities[identity]]
                if existing != turn:
                    raise ValueError("transcript_identity_conflict")
                return
            self._paused_style = None  # New content is a legitimate render trigger.
            at = len(self.model.turns)
            self.model.beginInsertRows(QModelIndex(), at, at)
            self.model.turns.append(turn)
            self.identities[identity] = at
            self.model.endInsertRows()
            self.heights.append(180)
            self.new_message.setVisible(not self._follow)
            self.schedule()

        def clear(self):
            self.cancel_render()
            self._paused_style = None
            self._follow = True
            self.model.beginResetModel()
            self.model.turns.clear()
            self.identities.clear()
            self.model.endResetModel()
            self.pages.clear()
            self.page_ends.clear()
            self.reader_scroll.clear()
            self.expanded.clear()
            self.cache.clear()
            self.heights.clear()
            self.offsets = [0]
            for row in self.rows.values():
                row.release()
            self.rows.clear()
            self.new_message.hide()
            self.schedule()

        def copy_turn(self, index, kind="markdown"):
            original = self.model.turns[index].markdown
            value = (code_blocks(original)[kind] if isinstance(kind, int) else
                     response_text(original) if kind == "response" else original)
            QApplication.clipboard().setText(value)
            return value

        def request_render(self, key, text, original):
            if self.job is not None or not self.isVisible() or self._paused_style == key[2]:
                return
            self._paused_style = None  # Changed DPI/style also ends a pause.
            token, queue = CancellationToken(), Queue(maxsize=1)
            self._lifetime["token"] = token
            revision = self.revision
            style = key[2]
            def work():
                try:
                    value = render_answer(text, token, foreground=style[0],
                        dpi=min(384, max(48, style[2] * style[5])), font_size=style[4], device_scale=style[5],
                        source=original, offset=key[1], direction=-1 if key[4] else 1)
                except Exception:
                    import html
                    value = RenderedAnswer(html.escape(text), diagnostics=("render_failed",))
                queue.put((revision, key, value))
            self.job = token, queue
            self._job_key = key
            Thread(target=work, name="assistant-render", daemon=True).start()
            self.timer.start()
            self.activityChanged.emit(True)

        def collect_render(self):
            if self.job is None or self.job[1].empty():
                return
            token, queue = self.job
            revision, key, value = queue.get_nowait()
            self.job = None
            self._job_key = None
            self._lifetime["token"] = None
            self.timer.stop()
            if not token.cancelled:
                self.activityChanged.emit(False)
            if (not token.cancelled and revision == self.revision and key[2] == self.style_key()
                    and any(row.request_key == key for row in self.rows.values())):
                self.cache[key] = value
                while len(self.cache) > MAX_CACHE or self.cache_image_bytes() > MAX_CACHED_IMAGE_BYTES:
                    self.cache.popitem(last=False)
            self.schedule()

        def cache_image_bytes(self):
            return sum(len(encoded) for page in self.cache.values() for _, encoded, _, _ in page.images)

        def cancel_render(self, *, pause=True):
            # A pause is one bounded presentation-identity value, not a growing
            # set of cancelled rows. Layout, scrolling and eviction cannot undo
            # it. Keep the worker slot until acknowledgement: no overlap.
            if pause:
                self._paused_style = self.style_key()
            self.revision += 1
            if self.job and not self.job[0].cancelled:
                self.job[0].cancel()
                self.activityChanged.emit(False)
            self.schedule()

        def retry_render(self):
            """Explicit presentation retry; never executes a provider request."""
            self._paused_style = None
            # A completed safe fallback can be retried only on explicit action.
            for key in tuple(self.cache):
                if _RETRYABLE.intersection(self.cache[key].diagnostics):
                    del self.cache[key]
            for row in self.rows.values():
                if row.stamp and _RETRYABLE.intersection(row._details[0]):
                    # Keep the existing document available until the retry
                    # completes. The pending stamp requests a fresh result.
                    self.cache.pop(row.stamp[0], None)
                    row.stamp = row.stamp[0], False
            self.schedule()

        def scroll_changed(self, value):
            # Range/height/anchor corrections are programmatic and guarded by
            # _layout. User scrollbar, wheel and keyboard navigation is not.
            if not self._layout:
                self._follow = value >= self.verticalScrollBar().maximum() - 4
                if self._follow:
                    self.new_message.hide()
            self.schedule()

        def schedule(self, *_):
            if not self._layout:
                self.layout_timer.start(0)

        def rebuild_offsets(self):
            self.offsets = [0]
            for height in self.heights:
                self.offsets.append(self.offsets[-1] + max(self.minimum_row(), height))

        def visible_indices(self, top, height):
            """Viewport intersections plus one neighbour, independent of row height."""
            first = max(0, bisect.bisect_right(self.offsets, top) - 1)
            last = bisect.bisect_left(self.offsets, top + height)
            start = max(0, first - 1)
            return range(start, min(len(self.heights), last + 1, start + MAX_ROWS))

        def relayout(self):
            if not self.isVisible():
                return
            self._layout = True
            try:
                width, height = self.viewport().width(), self.viewport().height()
                previous_top = self.verticalScrollBar().value()
                previous_anchor = max(0, min(len(self.heights) - 1, bisect.bisect_right(self.offsets, previous_top) - 1))
                previous_delta = previous_top - self.offsets[previous_anchor] if self.heights else 0
                self.empty.setGeometry(24, 24, max(100, width - 48), max(100, height - 48))
                self.empty.setVisible(not self.model.turns)
                self.new_message.move(max(0, width - self.new_message.sizeHint().width() - 16), max(0, height - 40))
                resized = width != self._width
                if resized:
                    old_width = self._width
                    self._width = width
                    # Keep measured estimates near their previous size. Resetting
                    # every row to 180 displaced the visible range on each pixel,
                    # recycling documents only to restore the same scroll anchor.
                    # Visible rows are still measured exactly below; no documents
                    # or rendering are created for offscreen turns.
                    if old_width:
                        ratio = old_width / max(1, width)
                        self.heights = [max(self.minimum_row(), round(h * ratio)) for h in self.heights]
                self.rebuild_offsets()
                bar = self.verticalScrollBar()
                top = bar.value()
                anchor = max(0, min(len(self.heights) - 1, bisect.bisect_right(self.offsets, top) - 1))
                delta = top - self.offsets[anchor] if self.heights else 0
                if resized:
                    anchor, delta = previous_anchor, previous_delta
                top = (max(0, self.offsets[-1] - height) if self._follow else
                       min(max(0, self.offsets[-1] - height),
                           self.offsets[anchor] + delta if self.heights else 0))
                indices = self.visible_indices(top, height)
                for index in tuple(self.rows):
                    if index not in indices:
                        self.rows.pop(index).release()
                for index in indices:
                    if index not in self.rows:
                        free = next((row for row in self.pool if row not in self.rows.values()), None)
                        if free is None:
                            free = Row(self)
                            self.pool.append(free)
                        self.rows[index] = free
                    self.heights[index] = self.rows[index].bind(index, width)
                self.rebuild_offsets()
                bar.setPageStep(height)
                bar.setRange(0, max(0, self.offsets[-1] - height))
                bar.setValue(bar.maximum() if self._follow else (self.offsets[anchor] + delta if self.heights else 0))
                for index, row in self.rows.items():
                    row.setGeometry(0, self.offsets[index] - bar.value(), width, self.heights[index])
                    row.show()
                if self.job is not None and not any(row.request_key == self._job_key for row in self.rows.values()):
                    self.cancel_render(pause=False)
                if self.job is None and self._paused_style is None:
                    # Prefer actual intersections to the neighbours kept by
                    # virtualization. There is no queue of offscreen work.
                    for row in sorted(self.rows.values(), key=lambda r: not r.geometry().intersects(self.viewport().rect())):
                        if not row.stamp[1] and not row.browser.textCursor().hasSelection():
                            key = row.request_key
                            original = self.model.turns[row.index].markdown
                            self.request_render(key, original[key[1]:key[3]], original)
                            break
                # Measuring estimated rows can move another row into view. Settle
                # that changed range; a stable layout schedules no idle polling.
                if self.visible_indices(bar.value(), height) != indices:
                    self.layout_timer.start(0)
                self.new_message.raise_()
            finally:
                self._layout = False

        def scroll_to_end(self):
            self._follow = True
            self.new_message.hide()
            self.schedule()

        def scrollContentsBy(self, dx, dy):  # noqa: N802
            self.schedule()

        def resizeEvent(self, event):  # noqa: N802
            super().resizeEvent(event)
            self.schedule()

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            self.schedule()

        def hideEvent(self, event):  # noqa: N802
            self.cancel_render(pause=False)
            super().hideEvent(event)

        def event(self, event):
            if event.type() in style_events and hasattr(self, "layout_timer"):
                self.schedule()
            return super().event(event)

        def keyPressEvent(self, event):  # noqa: N802
            bar = self.verticalScrollBar()
            if event.key() in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp, Qt.Key.Key_Home, Qt.Key.Key_End):
                values = {Qt.Key.Key_PageDown: bar.value() + bar.pageStep(),
                          Qt.Key.Key_PageUp: bar.value() - bar.pageStep(),
                          Qt.Key.Key_Home: 0, Qt.Key.Key_End: bar.maximum()}
                bar.setValue(values[event.key()])
                if event.key() == Qt.Key.Key_End:
                    self.scroll_to_end()
                event.accept()
            else:
                super().keyPressEvent(event)

        def eventFilter(self, watched, event):  # noqa: N802
            if event.type() == QEvent.Type.FocusOut or event.type() in style_events:
                self.schedule()
            if event.type() == QEvent.Type.Wheel:
                row = next((row for row in self.rows.values()
                    if watched in (row.browser, row.browser.viewport())), None)
                if row is not None and (event.angleDelta().x() or event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                    horizontal = row.browser.horizontalScrollBar()
                    if horizontal.maximum():
                        horizontal.setValue(horizontal.value() - (event.angleDelta().x() or event.angleDelta().y()))
                        return True
                if row is not None and row.index in self.expanded:
                    row.read_step(-1 if event.angleDelta().y() > 0 else 1)
                    return True
                bar = self.verticalScrollBar()
                bar.setValue(bar.value() - event.angleDelta().y())
                return True
            if event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
                row = next((row for row in self.rows.values()
                    if watched is row.browser and row.index in self.expanded), None)
                if row is not None:
                    if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                        return False  # Native keyboard selection inside the window.
                    row.read_step(1 if event.key() == Qt.Key.Key_PageDown else -1, page=True)
                    return True
                self.keyPressEvent(event)
                return True
            return super().eventFilter(watched, event)

    return Transcript()
