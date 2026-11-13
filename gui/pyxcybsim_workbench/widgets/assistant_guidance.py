"""Assistant presentation guidance; no state, provider or authorization owner."""

from functools import lru_cache
from pathlib import Path


def follow_text_palette(control, reference):
    """Follow a polished editor's theme for a local native checkbox only."""
    from PySide6.QtCore import QEvent, QObject, QTimer
    from PySide6.QtGui import QPalette

    class TextPalette(QObject):
        def __init__(self):
            super().__init__(control)
            self.timer = QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.sync)
            reference.installEventFilter(self)
            self.sync()

        def sync(self):
            reference.ensurePolished()
            control.ensurePolished()
            palette = control.palette()
            for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
                color = reference.palette().color(group, QPalette.ColorRole.Text)
                palette.setColor(group, QPalette.ColorRole.WindowText, color)
            control.setPalette(palette)

        def eventFilter(self, watched, event):  # noqa: N802
            if event.type() in (QEvent.Type.StyleChange, QEvent.Type.PaletteChange):
                self.timer.start(0)
            return False

    control._text_palette = TextPalette()


def follow_checkbox_palette(control, reference):
    """Match checkbox text and its unchecked border to a themed input."""
    control.setStyleSheet("QCheckBox::indicator:unchecked { border: 1px solid palette(window-text); "
                          "border-radius: 3px; background: transparent; }")
    follow_text_palette(control, reference)


def compact_tooltip(text, widget):
    """Escape inert text and wrap in native Qt rich text, in logical DPI units."""
    from html import escape

    from PySide6.QtGui import QFont, QFontInfo, QFontMetrics, QTextLayout, QTextOption
    font = QFont(widget.font())
    font.setPointSizeF(max(8.0, QFontInfo(font).pointSizeF() * .9))
    metrics = QFontMetrics(widget.font())
    width = max(120, min(360, widget.screen().availableGeometry().width() - 40,
        48 * metrics.horizontalAdvance("n")))
    lines = []
    for paragraph in (line.strip() for line in text.splitlines() if line.strip()):
        layout = QTextLayout(paragraph, font)
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        layout.setTextOption(option)
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width)
            lines.append(escape(paragraph[line.textStart():line.textStart() + line.textLength()].rstrip()))
        layout.endLayout()
    max_lines = max(4, int(min(320, widget.screen().availableGeometry().height() * .5)
        / QFontMetrics(font).height()) - 2)
    if len(lines) > max_lines:
        lines = [*lines[:max_lines - 2], "… More detail: focus this control and press F1."]
    return (f'<qt><table width="{width}" cellspacing="0" cellpadding="0"><tr><td>'
        f'<span style="font-size:{font.pointSizeF()}pt">' + '<br/>'.join(lines) + '</span></td></tr></table></qt>')


def install_assistant_tooltips(root):
    """Filter only this Assistant's descendants, including its owned dialogs."""
    from PySide6.QtCore import QEvent, QObject, Qt
    from PySide6.QtWidgets import QAbstractItemView, QApplication, QToolTip, QWidget

    class AssistantTooltips(QObject):
        def eventFilter(self, watched, event):  # noqa: N802
            if event.type() == QEvent.Type.ChildAdded:
                child = event.child()
                child.installEventFilter(self)
                for descendant in child.findChildren(QObject):
                    descendant.installEventFilter(self)
            if (event.type() == QEvent.Type.ToolTip and isinstance(watched, QWidget)
                    and (watched is root or root.isAncestorOf(watched))):
                text = watched.toolTip()
                view = watched if isinstance(watched, QAbstractItemView) else watched.parent()
                if not text and isinstance(view, QAbstractItemView):
                    text = view.indexAt(event.pos()).data(Qt.ItemDataRole.ToolTipRole)
                if not isinstance(text, str) or not text:
                    return False
                QToolTip.showText(event.globalPos(), compact_tooltip(text, watched), watched)
                for popup in QApplication.topLevelWidgets():
                    if popup.windowType() == Qt.WindowType.ToolTip and popup.isVisible():
                        area, rect = popup.screen().availableGeometry(), popup.frameGeometry()
                        popup.move(max(area.left(), min(rect.left(), area.right() - rect.width() + 1)),
                            max(area.top(), min(rect.top(), area.bottom() - rect.height() + 1)))
                event.accept()
                return True
            return False

    root._assistant_tooltips = AssistantTooltips(root)
    root.installEventFilter(root._assistant_tooltips)
    for child in root.findChildren(QObject):
        if child is not root._assistant_tooltips:
            child.installEventFilter(root._assistant_tooltips)


@lru_cache(maxsize=1)
def workflow_pages():
    """Read the bundled help once on deliberate F1; no project or provider I/O."""
    text = (Path(__file__).parents[1] / "resources" / "help" / "assistant-workflows.md").read_text(encoding="utf-8")
    return dict(section.split("\n", 1) for section in text.split("\n## ")[1:])


def show_workflow_help(parent, page, availability):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QDialog,
        QDialogButtonBox,
        QPlainTextEdit,
        QVBoxLayout,
    )
    focused = QApplication.focusWidget()
    control_help = ""
    if focused is not None and (focused is parent or parent.isAncestorOf(focused)):
        control_help = focused.toolTip()
        if isinstance(focused, QAbstractItemView):
            control_help = focused.currentIndex().data(Qt.ItemDataRole.ToolTipRole) or control_help
    dialog = QDialog(parent)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.setWindowTitle("Assistant workflow help · " + page)
    dialog.resize(560, 550)
    box = QVBoxLayout(dialog)
    text = QPlainTextEdit()
    text.setReadOnly(True)
    text.setAccessibleName("Workflow help for " + page)
    text.setPlainText(page + "\n\nAvailable now: " + availability + "\n\n" + workflow_pages()[page].strip())
    if page != "Action hierarchy":
        text.appendPlainText("\n" + workflow_pages()["Action hierarchy"].strip())
    if control_help:
        text.appendPlainText("\nFocused control — full help:\n" + control_help)
    box.addWidget(text)
    dialog.help_text = text
    close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    close.rejected.connect(dialog.reject)
    box.addWidget(close)
    dialog.show()
    text.setFocus()
    return dialog


def bind_dialog_help(dialog, page):
    from PySide6.QtGui import QShortcut
    dialog.workflow_shortcut = QShortcut("F1", dialog)
    def show():
        dialog.workflow_help = show_workflow_help(dialog, page,
            "Local review controls shown in this dialog. Inspection grants no Send consent.")
    dialog.workflow_shortcut.activated.connect(show)


def button_guidance(button, role, description):
    """Static local QSS resolves the effective Qt palette; no hover/resize handler."""
    button.setProperty("assistant_action_role", role)
    button.setProperty("assistant_tooltip", description)
    button.setToolTip(description)
    button.setAccessibleDescription(description)
    if role == "primary":
        button.setStyleSheet("QPushButton {font-weight:600; border:2px solid palette(highlight); "
            "border-radius:3px; padding:3px 6px; background:palette(highlight); color:palette(highlighted-text);} "
            "QPushButton:hover {text-decoration:underline; border-color:palette(window-text);} "
            "QPushButton:focus {border:2px dashed palette(window-text);} "
            "QPushButton:disabled {background:palette(button); color:palette(mid); border-color:palette(mid);}")
    elif role in ("cancel", "destructive"):
        button.setStyleSheet("QPushButton {border:2px dashed palette(mid); border-radius:3px; padding:3px 6px;} "
            "QPushButton:focus, QPushButton:hover {border-color:palette(window-text);} "
            "QPushButton:disabled {color:palette(mid);}")


def context_overview(ui, view):
    """Project existing selections only; no eligibility assessment or inclusion changes."""
    from core.llm.state import eligible_completed_pairs

    from ..services.scientific_file_context import ATTACHMENT_ROLES
    selected, read, _, _ = ui.sources_page.counts() if hasattr(ui, "sources_page") else (0, 0, 0, 0)
    if getattr(ui, "_overview_conversation", None) is not ui.conversation:
        ui._overview_conversation = ui.conversation
        ui._overview_eligible = 2 * len(eligible_completed_pairs(ui.conversation.turns))
    recent = ui._overview_eligible if ui.include_previous_action.isChecked() else 0
    accumulated = getattr(ui, "_continuity_summary", None) if ui.include_previous_action.isChecked() else None
    if accumulated is not None:
        recent = max(0, recent - len(accumulated.coverage))
    requested = [row for row in view.items if row.requested != "Excluded"]
    approved = sum(row.approval == "approved_for_context" for row in requested)
    files = selected + len(ui._attachments) + bool(ui.target.text().strip())
    results = len(ui._scientific_results)
    research = ui.research_page.staged_source_count() if hasattr(ui, "research_page") else 0
    if ui.prepared:
        files = len({item.handle for item in ui.prepared.preview.context.items
            if item.role in ATTACHMENT_ROLES or item.role == "selected_source"
            or item.handle in {"selected_artifact", "workflow_source"}})
        results = sum(item.role == "scientific_result" for item in ui.prepared.preview.context.items)
        selection = ui.prepared.inputs.research
        research = len({source.canonical_url for source in selection.sources}) if selection is not None else 0
    state = ("Authorized operation active; dispatch outcome pending" if ui._job and ui._job_kind == "execute" else
        "Preparing" if ui._job and ui._job_kind == "prepare" else
        ui.activity.text().rstrip("…") if ui._job and ui._job_kind.startswith("continuity_") else
        "Local/listing operation active" if ui._job else
        "Waiting for compaction approval" if getattr(ui, "continuity_consent_dialog", None) is not None else
        "Preview ready; not sent" if ui.prepared else "No Preview prepared")
    source_count = files + research + results
    short = f"Context ({source_count})" if source_count else "Context"
    scope = "prepared" if ui.prepared else "selected"
    details = [state + ". Previous results remain separate in Review / Audit.",
        f"Context has {source_count} {scope} sources, including {research} from research.",
        f"Sources: {selected} selected; {read} selected files read locally. Attachments: {len(ui._attachments)}; "
        f"{sum(len(item.text) for item in ui._attachments):,} selected characters. Pasted text: {len(ui.context.toPlainText()):,} characters.",
        f"Recent conversation: {recent} eligible completed messages; "
        + ("preparation chooses complete exchanges within existing limits." if ui.include_previous_action.isChecked() else "excluded for this request."),
        f"History: {len(ui._history_selection)} explicit selections; never included just by opening History.",
        (f"Accumulated summary: {len(accumulated.coverage)//2} old exchanges represented; automatically included, unverified." if accumulated else
         "Accumulated summary: none included for this request."),
        f"Compactions: {len(ui._compaction_selection)} selected / {len(ui._compactions)} available. "
        "Reviewed derivations are RAM-only; lost when the session closes, even if History is saved.",
        f"Scientific Memory: {len(requested)} requested, {approved} approved for reuse. Preparation checks freshness and fit; approval is not Send consent."]
    if ui.prepared:
        from .assistant_context import ordinary_context_summary
        details.append(ordinary_context_summary(view))
        details.append(ui.backend().budget_summary(ui.prepared))
        assessment = ui.prepared.preview.budget_assessment
        if assessment and not assessment.capacity_complete:
            details.append("Model capacity unknown; occupancy and available tokens cannot be calculated.")
        omissions = ui.prepared.preview.context.omissions
        visible_omissions = [item for item in omissions if not item.startswith("memory_selection:")]
        details.append(f"Omissions: {len(visible_omissions)} records (excluding selection identity).")
        reasons = {
            "conversation_budget": "Older complete conversation exchanges omitted by the effective input budget",
            "conversation_excluded_for_request": "Recent conversation excluded for this request",
            "conversation_constraint": "Dialogue selection limited by the recorded request constraint",
            "memory_does_not_fit_residual": "Optional Scientific Memory omitted by the remaining input budget",
            "aggregate_evidence_budget": "Retrieved evidence omitted by the aggregate input budget",
        }
        for index, omission in enumerate(visible_omissions[:16], 1):
            reason = next((text for code, text in reasons.items() if code in omission),
                "Explicit extent, source eligibility or selection limit; inspect its exact record in Audit")
            details.append(f"Omission {index}: {reason}.")
        from .assistant_context import memory_reason_text
        details.extend(f"Memory omitted: {row.statement} — {memory_reason_text(row.reasons) or 'not eligible for this prepared request'}"
            for row in view.items if row.outcome.startswith(("Omitted", "Blocked")))
    else:
        details.append("The current draft has no budget assessment. Prepare a question to estimate context use "
            "and see which older exchanges fit. Settings shows model and route evidence.")
    details.append("Review large selections or omitted exchanges before sending. Manual and supervised LLM compaction are available from History; "
        "local detection grants no generation consent. Preparation/inspection sends nothing; each remote stage requires new consent.")
    return short, "\n\n".join(details)


def model_listing_feedback(code):
    """Allowlisted diagnostics only; never display transport exception text."""
    cause = code.removeprefix("model_listing_")
    reasons = {
        "unsupported": "Listing unavailable: this adapter has no model-list operation.",
        "unsupported_capability": "Listing unavailable: the provider does not implement model listing.",
        "listing_endpoint_unavailable": "Listing unavailable at this endpoint (HTTP 404/405/501). Check adapter and endpoint in Manage LLM profiles, or enter a model identifier manually.",
        "authentication_or_permission": "Listing denied: check this profile's account, credential reference and permissions.",
        "credential_missing": "Listing unavailable: this profile's credential reference cannot be resolved.",
        "provider_sdk_unavailable": "Listing unavailable: this provider integration is not installed in om_env.",
        "connection_unavailable": "Listing transport error: the configured server is unreachable. Check its address and availability.",
        "timeout": "Listing timed out. Check server availability before trying Refresh again.",
        "total_deadline_exceeded": "Listing timed out. Check server availability before trying Refresh again.",
        "provider_configuration_invalid": "Listing rejected: review the endpoint and adapter in Manage LLM profiles.",
        "provider_invalid_response": "Listing failed: the endpoint returned an incompatible model list. Review its adapter and endpoint.",
        "invalid_request_or_response": "Listing failed: the endpoint or response is incompatible with this adapter.",
        "rate_limit": "Listing rate limited: wait before requesting another refresh.",
        "quota_exhausted": "Listing denied by account quota. Check the account before retrying.",
        "transient_http": "Listing server error: retry later or check server status.",
        "remote_egress_not_permitted": "Listing blocked by effective remote permissions. Review the profile and project policy.",
        "generation_route_required": "Listing unavailable: this profile has no generation route. Edit it in Manage LLM profiles.",
        "stale_preparation": "Listing cancelled because configuration changed. Review the current profile before refreshing.",
    }
    return (reasons.get(cause, "Listing failed; the cause is unclassified. Inspect the safe diagnostic in Audit and review this profile.")
        + " Current model preserved. No conversation or files were sent. Manage LLM profiles to review configuration.")
