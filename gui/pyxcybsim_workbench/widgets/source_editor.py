"""Simple source preview/editor adapters for Workbench artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.declarative_language_service import detect_declarative_source_kind
from ..services.simulation_builder_schema import builder_spec_from_json_text, is_external_builder_kind
from ..services.source_status import SourceStatus, SourceStatusInfo, classify_source_status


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


def is_text_like_artifact(path: str | Path) -> bool:
    """Return whether the artifact can be shown by the simple text preview."""

    path = Path(path)
    return (
        path.suffix.lower() in TEXT_LIKE_SUFFIXES
        or path.name.lower().endswith(".simulationbuilder.json")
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
    editable = text_like and read_error is None and status.is_editable_source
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

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    title = QLabel(f"{plan.path.name} [{plan.source_status.status.value}]")
    title.setObjectName("source_editor_title")
    layout.addWidget(title)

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
    layout.addWidget(editor, 1)
    return widget


def suffix_is_modelspec(path: Path) -> bool:
    """Return whether the path is an authoritative model specification."""

    return path.suffix.lower() == ".modelspec"


def _read_text_preview(path: Path, *, max_bytes: int) -> tuple[str, bool, str | None]:
    if not is_text_like_artifact(path):
        return "", False, None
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
    if status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
        return "generated artifact"
    if status.status is SourceStatus.OUTPUT:
        return "output artifact"
    if status.status is SourceStatus.EXTERNAL_ARTIFACT:
        return "external runtime artifact"
    if not path.exists():
        return "artifact does not exist"
    return "not an editable source"
