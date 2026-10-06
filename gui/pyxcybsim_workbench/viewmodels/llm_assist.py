"""Qt-independent DTOs for PyxCybSim-specific LLM assistance."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from core.llm.context import ModelBudget
from core.llm.contracts import ArtifactOwnership, Intent, Mode
from core.llm.rag import EmbeddingRecipe


class LlmAssistMode(StrEnum):
    """Supported assistance intents."""

    CREATE = "create"
    MODIFY = "modify"
    REVIEW = "review"
    EXPLAIN = "explain"
    ANALYZE = "analyze"


@dataclass(frozen=True)
class LlmQuestionInput:
    """Explicit UI selections only; never an execution authorization."""

    question: str
    mode: Mode = Mode.STANDARD
    profile_id: str | None = None
    persona_id: str | None = None
    custom_system: str = ""
    target_path: Path | None = None
    family: str | None = None
    context_text: str = ""
    max_output_tokens: int = 800
    evidence_paths: tuple[Path, ...] = ()
    rag_requested: bool = False
    recipe: EmbeddingRecipe | None = None
    model_budget: ModelBudget | None = None
    intent: Intent = Intent.QUESTION
    user_owned: bool = False
    model_windows: tuple[tuple[str, int], ...] = ()


class LlmProviderPlanStatus(StrEnum):
    """Provider execution status exposed to the Workbench."""

    DISABLED = "disabled"
    PREFLIGHT_PLANNED = "preflight_planned"
    REAL_PROVIDER_REQUIRED = "real_provider_required"


class LlmDraftStatus(StrEnum):
    """High-level status for deterministic LLM draft planning."""

    PLANNED = "planned"
    DRAFTED = "drafted"
    BLOCKED = "blocked"
    FAILED = "failed"


class LlmDraftFailureKind(StrEnum):
    """Stable failure classes for UI messages and tests."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    READ = "read"
    PROMPT_FILE = "prompt_file"
    UNSUPPORTED_TARGET = "unsupported_target"
    PROVIDER_DISABLED = "provider_disabled"
    INTERNAL = "internal"


@dataclass(frozen=True)
class LlmContextSnippet:
    """Bounded text excerpt included in a prompt bundle."""

    label: str
    text: str
    path: Path | None = None
    role: str = "source"
    source_status: str | None = None
    truncated: bool = False

    def __post_init__(self) -> None:
        if self.path is not None:
            object.__setattr__(self, "path", Path(self.path))


@dataclass(frozen=True)
class LlmPromptLayer:
    """One project prompt or instruction layer selected for the request."""

    path: Path
    role: str
    label: str
    snippet: str = ""
    included: bool = True
    truncated: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))


@dataclass(frozen=True)
class LlmPromptBundle:
    """Deterministic prompt bundle; no provider execution is implied."""

    mode: LlmAssistMode
    system_prompt: str
    user_prompt: str
    target_path: Path | None = None
    source_status: str | None = None
    prompt_layers: tuple[LlmPromptLayer, ...] = ()
    context_snippets: tuple[LlmContextSnippet, ...] = ()
    provider_status: LlmProviderPlanStatus = LlmProviderPlanStatus.DISABLED
    preflight_command: tuple[str, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "mode", LlmAssistMode(str(self.mode)))
        if self.target_path is not None:
            object.__setattr__(self, "target_path", Path(self.target_path))
        object.__setattr__(self, "prompt_layers", tuple(self.prompt_layers))
        object.__setattr__(self, "context_snippets", tuple(self.context_snippets))
        object.__setattr__(self, "provider_status", LlmProviderPlanStatus(str(self.provider_status)))
        object.__setattr__(self, "preflight_command", tuple(self.preflight_command))
        object.__setattr__(self, "provenance", tuple(self.provenance))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))

    @property
    def prompt_text(self) -> str:
        """Return the assembled system and user prompt as a single preview."""

        return f"SYSTEM:\n{self.system_prompt}\n\nUSER:\n{self.user_prompt}"

    @property
    def provenance_mapping(self) -> MappingProxyType[str, str]:
        """Return provenance as a read-only mapping."""

        return MappingProxyType(dict(self.provenance))


@dataclass(frozen=True)
class LlmAssistRequest:
    """Request to assemble or plan a project-specific LLM assistance draft."""

    mode: LlmAssistMode = LlmAssistMode.REVIEW
    target_path: Path | None = None
    instruction: str = ""
    project_root: Path | None = None
    max_source_chars: int = 6_000
    max_prompt_chars: int = 2_000
    prompt_family: str | None = None
    assistance_mode: Mode = Mode.STANDARD
    target_ownership: ArtifactOwnership = ArtifactOwnership.UNKNOWN

    def __post_init__(self) -> None:
        object.__setattr__(self, "mode", LlmAssistMode(str(self.mode)))
        object.__setattr__(self, "assistance_mode", Mode(self.assistance_mode))
        object.__setattr__(self, "target_ownership", ArtifactOwnership(self.target_ownership))
        if self.target_path is not None:
            object.__setattr__(self, "target_path", Path(self.target_path))
        if self.project_root is not None:
            object.__setattr__(self, "project_root", Path(self.project_root))
        object.__setattr__(self, "max_source_chars", max(200, int(self.max_source_chars)))
        object.__setattr__(self, "max_prompt_chars", max(200, int(self.max_prompt_chars)))


@dataclass(frozen=True)
class LlmDraftPlan:
    """Reviewable draft envelope produced without calling an LLM provider."""

    prompt_bundle: LlmPromptBundle
    draft_text: str
    status: LlmDraftStatus = LlmDraftStatus.PLANNED
    diagnostics: tuple[str, ...] = ()
    message: str = "Prompt bundle planned; provider execution is disabled."

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", LlmDraftStatus(str(self.status)))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))


@dataclass(frozen=True)
class LlmDraftResult:
    """Result returned by deterministic draft planning."""

    status: LlmDraftStatus
    failure_kind: LlmDraftFailureKind = LlmDraftFailureKind.NONE
    plan: LlmDraftPlan | None = None
    diagnostics: tuple[str, ...] = ()
    message: str = ""
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", LlmDraftStatus(str(self.status)))
        object.__setattr__(self, "failure_kind", LlmDraftFailureKind(str(self.failure_kind)))
        object.__setattr__(self, "diagnostics", tuple(str(item) for item in self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def ok(self) -> bool:
        """Whether the request produced a reviewable deterministic plan."""

        return self.status in {LlmDraftStatus.PLANNED, LlmDraftStatus.DRAFTED}


@dataclass(frozen=True)
class LlmPreflightRequest:
    """A planned LLM preflight command; this DTO never executes it."""

    command: tuple[str, ...]
    provider_status: LlmProviderPlanStatus = LlmProviderPlanStatus.PREFLIGHT_PLANNED
    message: str = "LLM provider preflight command planned; no provider was called."

    def __post_init__(self) -> None:
        object.__setattr__(self, "command", tuple(self.command))
        object.__setattr__(self, "provider_status", LlmProviderPlanStatus(str(self.provider_status)))
