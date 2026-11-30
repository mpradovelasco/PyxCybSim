"""Compact account usage disclosure for the managed Codex connection."""

from datetime import datetime, timezone

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPlainTextEdit, QPushButton, QToolButton, QVBoxLayout

from core.llm.codex_usage import AccountUsage


def _window_label(role, window):
    if window.minutes == 7 * 24 * 60:
        return "Primary (weekly)" if role == "Primary" else "Weekly"
    return role


def _local_time(timestamp):
    try:
        local = datetime.fromtimestamp(timestamp, timezone.utc).astimezone()
        offset = local.strftime("%z")
        return f"{local:%Y-%m-%d %H:%M} UTC{offset[:3]}:{offset[3:]}"
    except (OverflowError, OSError, ValueError):
        return None


def usage_details(observation):
    account = observation.account
    sections = []
    if account is not None:
        identity = f"Account · {account.alias}"
        if account.plan is not None:
            identity += f"\nPlan · {account.plan}"
        sections.append(identity)
    if observation.updated_at is None:
        return "\n\n".join([*sections, "Usage data unavailable."])
    stamp = _local_time(observation.updated_at)
    freshness = "Previous observation" if observation.stale else "Latest observation"
    sections.append(f"{freshness} · {stamp}" if stamp else freshness)
    for bucket in observation.buckets:
        title = bucket.name or bucket.limit_id or "Provider limit"
        if bucket.limit_id and bucket.limit_id != title:
            title += f" ({bucket.limit_id})"
        lines = [title + (f" · {bucket.model}" if bucket.model else "")]
        for label, window in (("Primary", bucket.primary), ("Secondary", bucket.secondary)):
            if window is None:
                continue
            minutes = window.minutes
            duration = ""
            if minutes:
                if minutes == 10080:
                    duration = " over 7 days"
                else:
                    duration = f" over {minutes // 60} h" if minutes % 60 == 0 else f" over {minutes} min"
            reset = _local_time(window.resets_at) if window.resets_at is not None else None
            lines.append(f"{_window_label(label, window)} · {window.remaining}% remaining{duration}"
                         + (f" · resets {reset}" if reset else ""))
        if bucket.primary is None and bucket.secondary is None:
            lines.append("Window percentages unavailable")
        if bucket.credits is not None:
            credits = bucket.credits
            state = ("unlimited" if credits.unlimited else
                     "available" if credits.available else "none available")
            lines.append(f"Additional credits · {state}" + (f" · balance {credits.balance}" if credits.balance else ""))
        if bucket.spend is not None:
            spend = bucket.spend
            details = [f"{spend.remaining}% remaining"] if spend.remaining is not None else []
            if spend.used is not None and spend.limit is not None:
                details.append(f"{spend.used} used of {spend.limit}")
            reset = _local_time(spend.resets_at) if spend.resets_at is not None else None
            if reset:
                details.append(f"resets {reset}")
            if details:
                lines.append("Spend control · " + " · ".join(details))
        if bucket.spend_reached is not None:
            lines.append("Spend control reached" if bucket.spend_reached else "Spend control not reached")
        bucket_stamp = _local_time(bucket.updated_at)
        if bucket_stamp and bucket.updated_at != observation.updated_at:
            lines.append(f"Limit observed · {bucket_stamp}")
        sections.append("\n".join(lines))
    if observation.reset_credits is not None:
        sections.append(f"Reset credits available · {observation.reset_credits}")
    if (observation.reset_credit_details and observation.reset_credit_details_at is not None
            and observation.reset_credit_details_at != observation.updated_at):
        stamp = _local_time(observation.reset_credit_details_at)
        if stamp:
            sections.append(f"Reset credit details observed · {stamp}")
    for title, expiry in observation.reset_credit_details:
        stamp = _local_time(expiry) if expiry is not None else None
        sections.append(f"{title} · expires {stamp}" if stamp else title)
    if observation.ordinary_allowed is not None:
        sections.append("Included usage allowed by provider" if observation.ordinary_allowed
                        else "Included usage unavailable according to provider")
    return "\n\n".join(sections)


class CodexUsageButton(QToolButton):
    def __init__(self, parent, refresh):
        super().__init__(parent)
        self._refresh = refresh
        self.setObjectName("codex_account_usage")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleDescription("Open usage by limit and time window. Includes available credits and reset information.")
        self.dialog = QDialog(parent)
        self.dialog.setObjectName("codex_account_usage_details")
        self.dialog.setWindowTitle("Codex account usage")
        self.dialog.resize(465, 330)
        layout = QVBoxLayout(self.dialog)
        self.details = QPlainTextEdit(readOnly=True)
        self.details.setAccessibleName("Codex account usage details")
        layout.addWidget(self.details)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        refresh_button = QPushButton("Refresh usage", self.dialog)
        refresh_button.clicked.connect(self._refresh)
        actions.addWidget(refresh_button)
        actions.addStretch()
        close = QPushButton("Close", self.dialog)
        close.clicked.connect(self.dialog.reject)
        actions.addWidget(close)
        self.dialog.finished.connect(self._restore_focus)
        self.clicked.connect(self._open_details)
        self.show_usage(AccountUsage())

    def _open_details(self):
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        self.details.setFocus()
        self._refresh()

    def _restore_focus(self):
        if self.isVisible() and self.isEnabled():
            self.window().activateWindow()
            self.setFocus(Qt.FocusReason.OtherFocusReason)

    def show_usage(self, observation):
        self.observation = observation
        self.remaining = None
        if observation.updated_at is None:
            label = "Usage · Unavailable"
        elif len(observation.buckets) > 1:
            label = f"Usage · {len(observation.buckets)} limits"
        elif not observation.buckets:
            label = "Usage · Unavailable"
        else:
            bucket, = observation.buckets
            role, window = ("Primary", bucket.primary) if bucket.primary else ("Secondary", bucket.secondary)
            label = "Usage · Unavailable"
            if window is not None:
                self.remaining = window.remaining
                label = f"{_window_label(role, window)} · {self.remaining}% remaining"
        self._update_ring()
        if observation.stale:
            label += "\nPrevious data"
        self.setText(label)
        accessible_label = label.replace("\n", ". ")
        if not observation.stale and observation.updated_at is not None:
            accessible_label += ". Latest observation"
        self.setAccessibleName(f"Codex account usage. {accessible_label}")
        self.setToolTip(f"{accessible_label}\nOpen account usage details and refresh")
        details = usage_details(observation)
        if details != self.details.toPlainText():
            scroll = self.details.verticalScrollBar().value()
            self.details.setPlainText(details)
            self.details.verticalScrollBar().setValue(scroll)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "remaining"):
            self._update_ring()

    def _update_ring(self):
        if self.remaining is None:
            self.setIcon(QIcon())
            return
        size = self.iconSize()
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(size * ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(2, 2, size.width() - 4, size.height() - 4)
        foreground = self.palette().color(QPalette.ColorRole.ButtonText)
        track = self.palette().color(QPalette.ColorRole.Mid)
        painter.setPen(QPen(track, 1))
        painter.drawEllipse(rect)
        painter.setPen(QPen(foreground, 2))
        painter.drawArc(rect, 90 * 16, -round(360 * 16 * self.remaining / 100))
        painter.end()
        self.setIcon(QIcon(pixmap))

    def mark_previous(self):
        self.show_usage(self.observation.old() if self.observation.updated_at is not None else AccountUsage())

    def clear_usage(self):
        self.show_usage(AccountUsage())
        self.dialog.hide()
