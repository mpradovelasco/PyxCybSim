"""Optional PySide6 widgets for LLM assistance prompt previews."""

from __future__ import annotations

from typing import Any

from ..app import require_qt_runtime
from ..services.llm_assist_service import build_llm_prompt_bundle, summarize_llm_prompt_bundle
from ..viewmodels.llm_assist import LlmAssistMode, LlmAssistRequest, LlmPromptBundle


def create_llm_assist_placeholder() -> Any:
    """Create a compact placeholder for PyxCybSim LLM assistance."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("llm_assist_placeholder")
    widget.setProperty("llm_assist_available", True)
    widget.setProperty("provider_execution", False)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel("LLM Assist")
    title.setObjectName("llm_assist_placeholder_title")
    layout.addWidget(title)
    layout.addStretch(1)
    return widget


def create_llm_assist_widget(
    bundle: LlmPromptBundle | None = None,
    *,
    parent: Any | None = None,
) -> Any:
    """Create a compact prompt-bundle preview widget."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

    if bundle is None:
        bundle = build_llm_prompt_bundle(
            LlmAssistRequest(
                mode=LlmAssistMode.REVIEW,
                instruction="Review the selected PyxCybSim artifact.",
            )
        )

    widget = QWidget(parent)
    widget.setObjectName("llm_assist")
    widget.setProperty("llm_assist_available", True)
    widget.setProperty("provider_execution", False)
    widget.setProperty("provider_status", bundle.provider_status.value)
    widget.setProperty("mode", bundle.mode.value)
    widget.setProperty("target_path", "" if bundle.target_path is None else str(bundle.target_path))
    widget.setProperty("source_status", "" if bundle.source_status is None else bundle.source_status)
    widget.setProperty("prompt_layer_count", len(bundle.prompt_layers))
    widget.setProperty("context_snippet_count", len(bundle.context_snippets))

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel(f"LLM Assist [{bundle.mode.value}]")
    title.setObjectName("llm_assist_title")
    layout.addWidget(title)

    preview = QPlainTextEdit()
    preview.setObjectName("llm_assist_prompt_preview")
    preview.setReadOnly(True)
    preview.setPlainText(_prompt_preview_text(bundle))
    layout.addWidget(preview, 1)
    return widget


def _prompt_preview_text(bundle: LlmPromptBundle) -> str:
    lines = ["Summary:"]
    lines.extend(f"{key}: {value}" for key, value in summarize_llm_prompt_bundle(bundle))
    lines.append("")
    lines.append(bundle.prompt_text)
    return "\n".join(lines)
