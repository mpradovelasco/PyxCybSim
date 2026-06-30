"""Simple source preview/editor adapters for Workbench artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.artifact_registry import ArtifactKind, classify_artifact
from ..services.declarative_language_service import detect_declarative_source_kind
from ..services.simulation_builder_schema import builder_spec_from_json_text, is_external_builder_kind
from ..services.source_status import SourceStatus, SourceStatusInfo, classify_source_status
from .syntax_highlighters import apply_syntax_highlighting


MAX_SOURCE_PREVIEW_BYTES = 1_000_000
TEXT_LIKE_SUFFIXES = frozenset(
    {
        ".experimentspec",
        ".csv",
        ".ipynb",
        ".json",
        ".md",
        ".modelspec",
        ".py",
        ".toml",
        ".tsv",
        ".txt",
        ".yaml",
        ".yml",
    }
)


@dataclass(frozen=True)
class SourceEditorPlan:
    """Qt-independent plan for previewing or editing one artifact."""

    path: Path
    source_status: SourceStatusInfo
    text: str
    editable: bool
    read_only_reason: str
    declarative_language_kind: str | None = None
    language_assistance_available: bool = False
    llm_assistance_available: bool = False
    generated_from_path: Path | None = None
    generation_available: bool = False
    experiment_runner_generation_available: bool = False
    notebook_generation_available: bool = False
    simulation_builder_generation_available: bool = False
    external_simulation_builder_generation_available: bool = False
    truncated: bool = False

    @property
    def status_label(self) -> str:
        """Stable source-status label for display."""

        return self.source_status.status.value


class SourceOpenTarget(StrEnum):
    """Default target for opening an artifact from the Workbench tree."""

    EMBEDDED_PREVIEW = "embedded_preview"
    EXTERNAL_RECOMMENDED = "external_recommended"
    INSPECT_ONLY = "inspect_only"


@dataclass(frozen=True)
class SourceOpeningPlan:
    """Role-aware, Qt-independent source-opening decision for one artifact."""

    path: Path
    artifact_kind: ArtifactKind
    editor_plan: SourceEditorPlan
    default_target: SourceOpenTarget
    external_open_available: bool
    external_edit_recommended: bool
    read_only_recommended: bool
    authoritative_source_path: Path | None
    message: str

    @property
    def embedded_preview_available(self) -> bool:
        """Whether the embedded Source dock can show a safe preview."""

        return is_text_like_artifact(self.path) or bool(self.editor_plan.text)


def is_text_like_artifact(path: str | Path) -> bool:
    """Return whether the artifact can be shown by the simple text preview."""

    path = Path(path)
    return (
        path.suffix.lower() in TEXT_LIKE_SUFFIXES
        or path.name.lower().endswith(".simulationbuilder.json")
    )


def plan_source_opening(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    max_bytes: int = MAX_SOURCE_PREVIEW_BYTES,
) -> SourceOpeningPlan:
    """Build the central role-aware source-opening plan for one artifact."""

    artifact_path = Path(path)
    root = None if project_root is None else Path(project_root)
    editor_plan = plan_source_editor(
        artifact_path,
        project_root=root,
        max_bytes=max_bytes,
    )
    artifact_kind = classify_artifact(artifact_path, project_root=root)
    default_target = _default_open_target(
        artifact_path,
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    external_edit_recommended = _external_edit_recommended(
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    read_only_recommended = _read_only_recommended_for_opening(
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    authoritative_source_path = editor_plan.generated_from_path
    return SourceOpeningPlan(
        path=artifact_path,
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
        default_target=default_target,
        external_open_available=True,
        external_edit_recommended=external_edit_recommended,
        read_only_recommended=read_only_recommended,
        authoritative_source_path=authoritative_source_path,
        message=_source_open_message(
            artifact_kind=artifact_kind,
            editor_plan=editor_plan,
            default_target=default_target,
            authoritative_source_path=authoritative_source_path,
        ),
    )


def plan_source_editor(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    max_bytes: int = MAX_SOURCE_PREVIEW_BYTES,
) -> SourceEditorPlan:
    """Build a source editor plan without constructing Qt widgets."""

    artifact_path = Path(path)
    status = classify_source_status(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    text, truncated, read_error = _read_text_preview(artifact_path, max_bytes=max_bytes)
    text_like = is_text_like_artifact(artifact_path)
    notebook_preview = artifact_path.suffix.lower() == ".ipynb"
    editable = (
        text_like
        and not notebook_preview
        and read_error is None
        and status.is_editable_source
    )
    declarative_kind = detect_declarative_source_kind(artifact_path)
    generation_available = suffix_is_modelspec(artifact_path) and status.is_editable_source
    experiment_runner_generation_available = (
        artifact_path.suffix.lower() == ".experimentspec" and status.is_editable_source
    )
    simulation_builder_generation_available = (
        artifact_path.name.lower().endswith(".simulationbuilder.json")
        and status.is_editable_source
    )
    external_simulation_builder_generation_available = False
    if simulation_builder_generation_available and not truncated and read_error is None:
        spec, diagnostics = builder_spec_from_json_text(text, source_name=str(artifact_path))
        if spec is not None and not diagnostics:
            external_simulation_builder_generation_available = is_external_builder_kind(spec.kind)
    notebook_generation_available = (
        artifact_path.suffix.lower() == ".py"
        and status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
        and status.source_path is not None
        and status.source_path.suffix.lower() == ".experimentspec"
    )
    llm_assistance_available = (
        text_like
        and read_error is None
        and status.status in {
            SourceStatus.SOURCE,
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.DETACHED,
            SourceStatus.OUTPUT,
            SourceStatus.UNKNOWN,
        }
    )
    reason = (
        ""
        if editable
        else _read_only_reason(
            artifact_path,
            status,
            text_like=text_like,
            read_error=read_error,
        )
    )
    return SourceEditorPlan(
        path=artifact_path,
        source_status=status,
        text=text,
        editable=editable,
        read_only_reason=reason,
        declarative_language_kind=None if declarative_kind is None else declarative_kind.value,
        language_assistance_available=editable and declarative_kind is not None,
        llm_assistance_available=llm_assistance_available,
        generated_from_path=status.source_path,
        generation_available=generation_available,
        experiment_runner_generation_available=experiment_runner_generation_available,
        notebook_generation_available=notebook_generation_available,
        simulation_builder_generation_available=simulation_builder_generation_available,
        external_simulation_builder_generation_available=(
            external_simulation_builder_generation_available
        ),
        truncated=truncated,
    )


def create_source_editor_for_path(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
) -> Any:
    """Create a simple source editor widget for one path."""

    return create_source_editor_widget(plan_source_editor(path, project_root=project_root))


def create_source_editor_placeholder() -> Any:
    """Create an empty source viewer placeholder for the shell."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("source_editor_placeholder")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    label = QLabel("Source")
    label.setObjectName("source_editor_placeholder_label")
    layout.addWidget(label)
    layout.addStretch(1)
    return widget


def create_source_editor_widget(plan: SourceEditorPlan) -> Any:
    """Create a simple text editor/preview widget from a plan."""

    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("source_editor")
    widget.setProperty("source_path", str(plan.path))
    widget.setProperty("source_status", plan.source_status.status.value)
    widget.setProperty("editable_source", plan.editable)
    widget.setProperty("declarative_language_kind", plan.declarative_language_kind)
    widget.setProperty("language_assistance_available", plan.language_assistance_available)
    widget.setProperty("llm_assistance_available", plan.llm_assistance_available)
    widget.setProperty(
        "generated_from_path",
        "" if plan.generated_from_path is None else str(plan.generated_from_path),
    )
    widget.setProperty("generation_available", plan.generation_available)
    widget.setProperty(
        "simulation_builder_generation_available",
        plan.simulation_builder_generation_available,
    )
    widget.setProperty(
        "external_simulation_builder_generation_available",
        plan.external_simulation_builder_generation_available,
    )
    widget.setProperty(
        "experiment_runner_generation_available",
        plan.experiment_runner_generation_available,
    )
    widget.setProperty("notebook_generation_available", plan.notebook_generation_available)
    widget.setProperty("read_only_reason", plan.read_only_reason)

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)

    title = QLabel(plan.path.name)
    title.setObjectName("source_editor_title")
    title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(title)

    path_label = QLabel(str(plan.path))
    path_label.setObjectName("source_editor_path")
    path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    path_label.setWordWrap(True)
    layout.addWidget(path_label)

    mode = "Editable source" if plan.editable else "Read-only preview"
    suffix = plan.path.suffix.lower() or "file"
    meta = QLabel(
        f"Type: {suffix} | Status: {plan.source_status.status.value} | Mode: {mode}"
    )
    meta.setObjectName("source_editor_meta")
    meta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    meta.setWordWrap(True)
    layout.addWidget(meta)

    notice_text = _source_editor_notice(plan)
    if notice_text:
        notice = QLabel(notice_text)
        notice.setObjectName("source_editor_notice")
        notice.setWordWrap(True)
        notice.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        notice.setStyleSheet(
            "QLabel#source_editor_notice {"
            "border: 1px solid #d4b106; padding: 6px; background: #fffbe6;"
            "}"
        )
        layout.addWidget(notice)

    editor = QPlainTextEdit()
    editor.setObjectName("source_editor_text")
    editor.setPlainText(plan.text)
    editor.setReadOnly(not plan.editable)
    editor.setProperty("source_path", str(plan.path))
    editor.setProperty("source_status", plan.source_status.status.value)
    editor.setProperty("editable_source", plan.editable)
    editor.setProperty("declarative_language_kind", plan.declarative_language_kind)
    editor.setProperty("language_assistance_available", plan.language_assistance_available)
    editor.setProperty("llm_assistance_available", plan.llm_assistance_available)
    editor.setProperty(
        "generated_from_path",
        "" if plan.generated_from_path is None else str(plan.generated_from_path),
    )
    editor.setProperty("generation_available", plan.generation_available)
    editor.setProperty(
        "simulation_builder_generation_available",
        plan.simulation_builder_generation_available,
    )
    editor.setProperty(
        "external_simulation_builder_generation_available",
        plan.external_simulation_builder_generation_available,
    )
    editor.setProperty(
        "experiment_runner_generation_available",
        plan.experiment_runner_generation_available,
    )
    editor.setProperty("notebook_generation_available", plan.notebook_generation_available)
    editor.setProperty("read_only_reason", plan.read_only_reason)
    syntax_kind = apply_syntax_highlighting(editor, plan.path)
    editor.setProperty("syntax_kind", syntax_kind)
    if not plan.editable:
        editor.setStyleSheet(
            "QPlainTextEdit#source_editor_text { background: #f6f8fa; color: #24292f; }"
        )
    layout.addWidget(editor, 1)
    return widget


def suffix_is_modelspec(path: Path) -> bool:
    """Return whether the path is an authoritative model specification."""

    return path.suffix.lower() == ".modelspec"


def _default_open_target(
    path: Path,
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> SourceOpenTarget:
    status = editor_plan.source_status.status
    suffix = path.suffix.lower()
    if status is SourceStatus.EXTERNAL_ARTIFACT:
        return SourceOpenTarget.INSPECT_ONLY
    if status is SourceStatus.OUTPUT:
        return SourceOpenTarget.INSPECT_ONLY
    if suffix == ".ipynb":
        return SourceOpenTarget.EXTERNAL_RECOMMENDED
    if artifact_kind in {
        ArtifactKind.EXTERNAL_FMU,
        ArtifactKind.EXTERNAL_MODELICA,
    }:
        return SourceOpenTarget.INSPECT_ONLY
    return SourceOpenTarget.EMBEDDED_PREVIEW


def _external_edit_recommended(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> bool:
    if artifact_kind is ArtifactKind.DETACHED_NOTEBOOK:
        return True
    if artifact_kind is ArtifactKind.NOTEBOOK:
        return True
    return editor_plan.source_status.status is SourceStatus.DETACHED and (
        artifact_kind is ArtifactKind.DETACHED_PYTHON
    )


def _read_only_recommended_for_opening(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> bool:
    if artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
        return False
    return not editor_plan.editable


def _source_open_message(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
    default_target: SourceOpenTarget,
    authoritative_source_path: Path | None,
) -> str:
    status = editor_plan.source_status.status
    if editor_plan.editable:
        return "Editable source preview."
    if status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
        if authoritative_source_path is None:
            return "Generated artifact; open read-only or locate its authoritative source."
        return f"Generated artifact; authoritative source: {authoritative_source_path}."
    if status is SourceStatus.OUTPUT:
        return "Output artifact; inspect only."
    if status is SourceStatus.EXTERNAL_ARTIFACT:
        return "External runtime artifact; inspect/open externally only."
    if artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
        return "Notebook artifact; external notebook-aware editing is recommended."
    if default_target is SourceOpenTarget.EXTERNAL_RECOMMENDED:
        return "External opening is recommended for this artifact."
    return editor_plan.read_only_reason or "Read-only source preview."


def _read_text_preview(path: Path, *, max_bytes: int) -> tuple[str, bool, str | None]:
    if not is_text_like_artifact(path):
        return "", False, None
    if path.suffix.lower() == ".ipynb":
        return _read_notebook_preview(path, max_bytes=max_bytes)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return f"Unable to read source preview: {exc}", False, str(exc)
    truncated = len(raw) > max_bytes
    if truncated:
        raw = raw[:max_bytes]
    text = raw.decode("utf-8", errors="replace")
    if truncated:
        text += "\n[preview truncated]\n"
    return text, truncated, None


def _read_only_reason(
    path: Path,
    status: SourceStatusInfo,
    *,
    text_like: bool,
    read_error: str | None,
) -> str:
    if read_error is not None:
        return "source preview could not be read"
    if not text_like:
        return "artifact is not text-like"
    if path.suffix.lower() == ".ipynb":
        if status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
            return "generated notebook artifact"
        return "notebook artifact; use a notebook-aware external editor"
    if status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
        return "generated artifact"
    if status.status is SourceStatus.OUTPUT:
        return "output artifact"
    if status.status is SourceStatus.EXTERNAL_ARTIFACT:
        return "external runtime artifact"
    if not path.exists():
        return "artifact does not exist"
    return "not an editable source"


def _source_editor_notice(plan: SourceEditorPlan) -> str:
    if plan.editable:
        return "Editable buffer. Changes are in-memory only; explicit Save is deferred."
    parts = [f"Editing disabled: {plan.read_only_reason or 'read-only preview'}."]
    if plan.generated_from_path is not None:
        parts.append(f"Authoritative source: {plan.generated_from_path}.")
    if plan.path.suffix.lower() == ".ipynb" and plan.generated_from_path is not None:
        parts.append("Create a detached copy before notebook editing.")
    return " ".join(parts)


def _read_notebook_preview(path: Path, *, max_bytes: int) -> tuple[str, bool, str | None]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return f"Unable to read notebook preview: {exc}", False, str(exc)
    truncated = len(raw) > max_bytes
    if truncated:
        return _large_notebook_preview(path, byte_count=len(raw)), True, None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return (
            "Notebook preview (read-only)\n"
            f"Path: {path}\n"
            f"Unable to parse notebook metadata safely: {exc}\n"
            "Use a notebook-aware external editor for inspection.",
            False,
            None,
        )
    if not isinstance(data, dict):
        return (
            "Notebook preview (read-only)\n"
            f"Path: {path}\n"
            "Unexpected notebook structure; use a notebook-aware external editor.",
            False,
            None,
        )
    cells = data.get("cells")
    cells = cells if isinstance(cells, list) else []
    metadata = data.get("metadata")
    metadata = metadata if isinstance(metadata, dict) else {}
    kernelspec = metadata.get("kernelspec")
    kernelspec = kernelspec if isinstance(kernelspec, dict) else {}
    language_info = metadata.get("language_info")
    language_info = language_info if isinstance(language_info, dict) else {}
    cell_counts: dict[str, int] = {}
    for cell in cells:
        cell_type = cell.get("cell_type") if isinstance(cell, dict) else None
        key = str(cell_type or "unknown")
        cell_counts[key] = cell_counts.get(key, 0) + 1
    lines = [
        "Notebook preview (read-only)",
        f"Path: {path}",
        f"Format: nbformat {data.get('nbformat', 'unknown')}",
        f"Kernel: {kernelspec.get('display_name') or kernelspec.get('name') or 'unknown'}",
        f"Language: {language_info.get('name') or 'unknown'}",
        f"Cells: {len(cells)} ({_format_cell_counts(cell_counts)})",
        "Editing is disabled here; use a notebook-aware external editor.",
    ]
    for index, cell in enumerate(cells[:3], start=1):
        lines.append(f"Cell {index}: {_summarize_notebook_cell(cell)}")
    if len(cells) > 3:
        lines.append(f"... {len(cells) - 3} more cells not shown.")
    return "\n".join(lines), False, None


def _large_notebook_preview(path: Path, *, byte_count: int) -> str:
    return (
        "Notebook preview (read-only)\n"
        f"Path: {path}\n"
        f"Size: {byte_count} bytes; preview metadata skipped because the file is large.\n"
        "Use a notebook-aware external editor for inspection."
    )


def _format_cell_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "no cells"
    return ", ".join(f"{key} {value}" for key, value in sorted(counts.items()))


def _summarize_notebook_cell(cell: object) -> str:
    if not isinstance(cell, dict):
        return "unknown cell"
    cell_type = str(cell.get("cell_type") or "unknown")
    source = cell.get("source")
    if isinstance(source, list):
        source_text = "".join(str(part) for part in source)
    elif isinstance(source, str):
        source_text = source
    else:
        source_text = ""
    first_line = next((line.strip() for line in source_text.splitlines() if line.strip()), "")
    if len(first_line) > 100:
        first_line = first_line[:97] + "..."
    return f"{cell_type}; {first_line or 'empty'}"
