"""Compact account usage disclosure for the managed Codex connection."""

from datetime import datetime, timezone

from PySide6.QtWidgets import QDialog, QHBoxLayout, QPlainTextEdit, QPushButton, QToolButton, QVBoxLayout

from core.llm.codex_usage import AccountUsage


def _local_time(timestamp):
    try:
        return datetime.fromtimestamp(timestamp, timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    except (OverflowError, OSError, ValueError):
        return None


def usage_details(observation):
    sections = []
    if observation.updated_at is None:
        return "Usage data unavailable."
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
            duration = f" over {window.minutes} min" if window.minutes else ""
            reset = _local_time(window.resets_at) if window.resets_at is not None else None
            lines.append(f"{label} · {window.remaining}% remaining{duration}" + (f" · resets {reset}" if reset else ""))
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
        self.setAccessibleName("Codex account usage")
        self.setToolTip("Open account usage details and refresh")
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
        close.clicked.connect(self.dialog.close)
        actions.addWidget(close)
        self.clicked.connect(self._open_details)
        self.show_usage(AccountUsage())

    def _open_details(self):
        self.dialog.show()
        self.dialog.raise_()
        self._refresh()

    def show_usage(self, observation):
        self.observation = observation
        if observation.updated_at is None:
            label = "Unavailable"
        elif len(observation.buckets) > 1:
            label = f"{len(observation.buckets)} limits"
        else:
            bucket, = observation.buckets
            if bucket.primary is not None:
                label = f"Primary {bucket.primary.remaining}%"
            elif bucket.secondary is not None:
                label = f"Secondary {bucket.secondary.remaining}%"
            else:
                label = "Unavailable"
        if observation.stale:
            label = f"{label} · Previous"
        self.setText(f"Usage · {label}")
        self.details.setPlainText(usage_details(observation))

    def mark_previous(self):
        self.show_usage(self.observation.old())

    def clear_usage(self):
        self.show_usage(AccountUsage())
        self.dialog.hide()
