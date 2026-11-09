"""Explicit document strategy chooser over existing attachment/RAG execution.

Planning never sends anything. Every staged excerpt uses ordinary immutable
preparation and its own transmission authorization; no automatic stage executor.
"""
from __future__ import annotations


def show_document_strategies(ui):
    from pathlib import Path

    from PySide6.QtWidgets import (
        QDialog,
        QFileDialog,
        QLabel,
        QPushButton,
        QVBoxLayout,
    )

    from ..viewmodels.llm_assist import replace_attachment_snapshots
    from .safe_wheel import form_control_classes

    if ui._job is not None:
        return
    FormComboBox, _ = form_control_classes()
    dialog = QDialog(ui)
    dialog.setWindowTitle("Document context options")
    dialog.setModal(False)
    layout = QVBoxLayout(dialog)
    text = QLabel("Full documents remain mandatory. Excerpts include exactly your chosen range. "
        "Retrieval includes relevant fragments only, with separate embedding and question permissions. "
        "Staged reading covers one explicit range per question; partial results are not an exhaustive analysis.")
    text.setWordWrap(True)
    layout.addWidget(text)
    path = FormComboBox()
    path.setAccessibleName("Explicit document")
    paths = list(dict.fromkeys([s.selected_path for s in ui._attachments] +
        [r.selection.selected_path for r in ui._attachment_rejections.values()]))
    path.addItems(paths)
    layout.addWidget(path)
    choose = QPushButton("Choose document…")
    def selected_file():
        name, _ = QFileDialog.getOpenFileName(dialog, "Explicit inert UTF-8 document",
            filter="Text (*.md *.tex *.py *.modelspec *.experimentspec *.txt *.json *.csv *.tsv)")
        if name:
            path.addItem(name)
            path.setCurrentIndex(path.count() - 1)
    choose.clicked.connect(selected_file)
    layout.addWidget(choose)
    owner = ui._continuity_consent.session_id
    def live():
        return owner == ui._continuity_consent.session_id and ui._job is None
    excerpt = QPushButton("Select an excerpt…")
    excerpt.clicked.connect(lambda: (dialog.close(), ui.choose_attachment(advanced=True)) if live() else None)
    layout.addWidget(excerpt)
    retrieval = QPushButton("Use this document for partial retrieval")
    retrieval.setToolTip("Replaces this file's mandatory attachments with RAG selection. Review each stage before sending. Existing RAG acquisition/chunk limits still apply.")
    def use_retrieval():
        if not live() or not path.currentText():
            return
        selected = str(Path(path.currentText()).absolute())
        ui.invalidate()
        ui._attachments = tuple(s for s in ui._attachments if s.selected_path != selected)
        ui._attachment_rejections = {k: r for k, r in ui._attachment_rejections.items() if r.selection.selected_path != selected}
        values = list(dict.fromkeys([*ui.sources.toPlainText().splitlines(), selected]))
        ui.sources.setPlainText("\n".join(v for v in values if v.strip()))
        ui.rag.setChecked(True)
        ui.update_context_status()
        ui.refresh_attachment_rejections()
        ui.status.setText("Partial retrieval selected. Configure the embedding recipe in request details, then review each stage. Nothing sent.")
        dialog.close()
        ui.show_request_details()
    retrieval.clicked.connect(use_retrieval)
    layout.addWidget(retrieval)
    size = FormComboBox()
    for number in (32_000, 64_000, 131_072, 256_000):
        size.addItem(f"{number:,} characters per stage", number)
    size.setCurrentIndex(2)
    size.setAccessibleName("Document stage size")
    layout.addWidget(size)
    stages = FormComboBox()
    stages.setAccessibleName("Explicit document stage")
    layout.addWidget(stages)
    status = QLabel("Plan locally, then select one range. Each Send is independently prepared and authorized. "
        "Keep your question; accepted answers remain in Conversation. No automatic synthesis or claim of exhaustive coverage.")
    status.setWordWrap(True)
    layout.addWidget(status)
    plan_button = QPushButton("Plan staged reading locally")
    use_stage = QPushButton("Use selected stage as mandatory excerpt")
    use_stage.setEnabled(False)
    layout.addWidget(plan_button)
    layout.addWidget(use_stage)
    plans = []
    def plan_reading():
        if not live() or not path.currentText():
            return
        selected, count, policy = path.currentText(), size.currentData(), ui.budget_policy()
        adapter = ui.backend()
        def deliver(plan):
            if owner != ui._continuity_consent.session_id:
                return
            plans[:] = [(selected, plan, policy)]
            stages.clear()
            for index, (start, end) in enumerate(plan.ranges):
                stages.addItem(f"Stage {index + 1}/{len(plan.ranges)} · characters {start:,}–{end:,}", index)
            use_stage.setEnabled(True)
            status.setText(f"{len(plan.ranges)} ranges cover {plan.total_characters:,} original characters. "
                "Only your selected stage will be included; no provider calls have occurred.")
        ui.run_local(lambda token: adapter.document_stages(selected, characters=count,
            budget_policy=policy, cancellation=token), deliver)
    def use_selected():
        if not live() or not plans:
            return
        selected, plan, policy = plans[0]
        if path.currentText() != selected or policy != ui.budget_policy():
            use_stage.setEnabled(False)
            status.setText("Document or budget changed. Plan again.")
            return
        index, adapter = stages.currentData(), ui.backend()
        def deliver(snapshot):
            if owner != ui._continuity_consent.session_id:
                return
            ui._attachments = replace_attachment_snapshots(
                tuple(s for s in ui._attachments if s.selected_path != snapshot.selected_path), (snapshot,))
            ui._attachment_rejections = {k: r for k, r in ui._attachment_rejections.items()
                if r.selection.selected_path != snapshot.selected_path}
            ui.update_context_status()
            ui.refresh_attachment_rejections()
            ui.status.setText(f"Document stage {index + 1}/{len(plan.ranges)} selected. Partial analysis; review and Send when ready.")
        ui.run_local(lambda token: adapter.document_stage(selected, plan, index,
            budget_policy=policy, cancellation=token), deliver)
    plan_button.clicked.connect(plan_reading)
    use_stage.clicked.connect(use_selected)
    close = QPushButton("Keep question and close")
    close.clicked.connect(dialog.reject)
    layout.addWidget(close)
    ui.document_strategy_dialog = dialog
    dialog.resize(540, 480)
    dialog.show()
    return dialog
