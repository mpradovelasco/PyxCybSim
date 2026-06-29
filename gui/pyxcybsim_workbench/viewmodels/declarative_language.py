"""Qt-independent DTOs for declarative DSL authoring assistance."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from .diagnostics import WorkbenchDiagnostic


class DeclarativeLanguageKind(StrEnum):
    """Declarative source kinds supported by the Workbench language service."""

    MODEL_SPEC = "model_spec"
    EXPERIMENT_SPEC = "experiment_spec"


class DeclarativeCompletionItemKind(StrEnum):
    """Low-risk completion item categories."""

    SECTION = "section"
    BLOCK = "block"
    SNIPPET = "snippet"


@dataclass(frozen=True)
class DeclarativeSnippet:
    """Static source snippet for a declarative DSL."""

    key: str
    label: str
    kind: DeclarativeLanguageKind
    insert_text: str
    description: str = ""


@dataclass(frozen=True)
class DeclarativeCompletionItem:
    """One conservative completion candidate."""

    label: str
    insert_text: str
    kind: DeclarativeCompletionItemKind
    source_kind: DeclarativeLanguageKind
    detail: str = ""
    sort_text: str = ""


@dataclass(frozen=True)
class DeclarativeCompletionRequest:
    """Completion request with optional one-based cursor location."""

    text: str = ""
    path_or_name: str | Path | None = None
    explicit_kind: DeclarativeLanguageKind | str | None = None
    line: int | None = None
    column: int | None = None
    include_snippets: bool = True


@dataclass(frozen=True)
class DeclarativeCompletionResponse:
    """Completion response from the non-Qt language service."""

    kind: DeclarativeLanguageKind | None
    items: tuple[DeclarativeCompletionItem, ...]
    line_prefix: str = ""


@dataclass(frozen=True)
class DeclarativeLanguageDiagnostics:
    """Parser/validator diagnostics for one declarative source buffer."""

    kind: DeclarativeLanguageKind
    diagnostics: tuple[WorkbenchDiagnostic, ...]
    source_name: str | None = None
    analysis: Any | None = None

    @property
    def ok(self) -> bool:
        """Whether analysis reported no error diagnostics."""

        return not any(item.severity == "error" for item in self.diagnostics)
