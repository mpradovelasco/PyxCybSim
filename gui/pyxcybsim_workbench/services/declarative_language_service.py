"""Non-Qt declarative DSL language assistance for the Workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from ..viewmodels.declarative_creation import (
    DeclarativeSourceKind,
    ExperimentSpecDraftFields,
    ModelSpecDraftFields,
)
from ..viewmodels.declarative_language import (
    DeclarativeCompletionItem,
    DeclarativeCompletionItemKind,
    DeclarativeCompletionRequest,
    DeclarativeCompletionResponse,
    DeclarativeLanguageDiagnostics,
    DeclarativeLanguageKind,
    DeclarativeSnippet,
)
from .declarative_creation_service import (
    render_experiment_spec_draft,
    render_model_spec_draft,
)
from .experimentspec_service import analyze_experiment_spec_text
from .modelspec_service import analyze_model_spec_text


MODEL_SPEC_SECTIONS = (
    "MODEL:",
    "TYPE:",
    "VERSION:",
    "UNITS:",
    "PARAMETERS:",
    "STATES CORE:",
    "STATES EXTENDED:",
    "INPUTS CORE:",
    "INPUTS EXTENDED:",
    "KCORE NONZERO:",
    "KEXT NONZERO:",
    "BCORE NONZERO:",
    "BEXT NONZERO:",
    "OBSERVABLES CORE:",
    "OBSERVABLES EXTENDED:",
    "STATES:",
    "INPUTS:",
    "AUX:",
    "RHS:",
    "OBSERVABLES:",
    "STATE CONSTRAINTS:",
    "HYBRID INPUTS:",
    "HYBRID K NONZERO:",
    "HYBRID B NONZERO:",
    "HYBRID G:",
    "META:",
)

EXPERIMENT_SPEC_SECTIONS = (
    "EXPERIMENT:",
    "VERSION:",
    "MODEL:",
    "UNITS:",
    "TIME:",
    "INITIAL:",
    "INPUT_OPTIONS:",
    "DYNAMIC_INPUT:",
    "DYNAMIC_STATE_JUMPS:",
    "REGIMENS:",
    "STUDY:",
    "EXECUTION:",
    "OUTPUTS:",
    "DATASETS:",
    "COVARIATES:",
    "POPULATION:",
    "METRICS:",
    "SUMMARIES:",
    "RESIDUAL_ERROR:",
    "OCCASIONS:",
    "IOV:",
    "META:",
    "EXTERNAL_MODEL:",
    "EXTERNAL_RUNTIME:",
    "EXTERNAL_VARIABLES:",
    "EXTERNAL_DOSE_SOURCES:",
    "EXTERNAL_EXPORTS:",
    "EXTERNAL_INPUT_TRAJECTORIES:",
)

EXPERIMENT_BLOCKS = (
    ("REGIMEN name:", "REGIMEN draft:\n  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=draft)"),
    ("cohort name:", "cohort nominal:\n  arms:"),
    ("arm name:", "arm Draft:\n  regimen = draft"),
    ("grid name:", "grid dose:\n  D = [30, 100] mg"),
    ("dataset name:", "dataset observations:\n  kind = long\n  variables:"),
    ("metric name:", "metric auc_cp:\n  kind = auc\n  source = dataset observations"),
    ("summary name:", "summary exposure:\n  source = metric auc_cp"),
    ("variables:", "variables:"),
    ("overrides:", "overrides:"),
    ("arms:", "arms:"),
)


def detect_declarative_source_kind(
    path_or_name: str | Path | None = None,
    *,
    explicit_kind: object | None = None,
) -> DeclarativeLanguageKind | None:
    """Detect the declarative DSL kind from an explicit kind or file suffix."""

    explicit = _coerce_language_kind(explicit_kind)
    if explicit is not None:
        return explicit
    if path_or_name is None:
        return None
    name = Path(path_or_name).name.lower()
    if name.endswith(".modelspec"):
        return DeclarativeLanguageKind.MODEL_SPEC
    if name.endswith(".experimentspec"):
        return DeclarativeLanguageKind.EXPERIMENT_SPEC
    return None


def list_declarative_snippets(
    kind: DeclarativeLanguageKind | str | None = None,
) -> tuple[DeclarativeSnippet, ...]:
    """Return static DSL snippets without parsing, writing, or executing sources."""

    active_kind = _coerce_language_kind(kind)
    snippets = (
        DeclarativeSnippet(
            key="modelspec.linear.minimal",
            label="Minimal linear model spec",
            kind=DeclarativeLanguageKind.MODEL_SPEC,
            insert_text=render_model_spec_draft(ModelSpecDraftFields()),
            description="Minimal valid `.modelspec` draft.",
        ),
        DeclarativeSnippet(
            key="experimentspec.internal.minimal",
            label="Minimal internal experiment spec",
            kind=DeclarativeLanguageKind.EXPERIMENT_SPEC,
            insert_text=render_experiment_spec_draft(ExperimentSpecDraftFields()),
            description="Minimal valid internal `.experimentspec` draft.",
        ),
    )
    if active_kind is None:
        return snippets
    return tuple(snippet for snippet in snippets if snippet.kind is active_kind)


def complete_declarative_source(
    request: DeclarativeCompletionRequest,
) -> DeclarativeCompletionResponse:
    """Return static section/block/snippet completions for a declarative buffer."""

    active_kind = detect_declarative_source_kind(
        request.path_or_name,
        explicit_kind=request.explicit_kind,
    )
    prefix = _line_prefix(request.text, line=request.line, column=request.column)
    if active_kind is None:
        return DeclarativeCompletionResponse(kind=None, items=(), line_prefix=prefix)

    items = list(_completion_items_for_kind(active_kind))
    if request.include_snippets:
        items.extend(_snippet_completion_items(active_kind))
    filtered = tuple(item for item in items if _matches_prefix(item, prefix))
    return DeclarativeCompletionResponse(
        kind=active_kind,
        items=filtered,
        line_prefix=prefix,
    )


def analyze_declarative_source_text(
    text: str,
    kind: DeclarativeLanguageKind | str | None = None,
    *,
    source_name: str | None = None,
    model_bound: bool = False,
) -> DeclarativeLanguageDiagnostics:
    """Analyze one declarative buffer through the authoritative service layer."""

    active_kind = detect_declarative_source_kind(source_name, explicit_kind=kind)
    if active_kind is None:
        raise ValueError("Declarative source kind is required for diagnostics")

    if active_kind is DeclarativeLanguageKind.MODEL_SPEC:
        analysis = analyze_model_spec_text(text, source_name=source_name, lower=False)
    else:
        analysis = analyze_experiment_spec_text(
            text,
            source_name=source_name,
            model_bound=model_bound,
            lower=False,
        )
    return DeclarativeLanguageDiagnostics(
        kind=active_kind,
        diagnostics=analysis.diagnostics,
        source_name=source_name,
        analysis=analysis,
    )


def _completion_items_for_kind(
    kind: DeclarativeLanguageKind,
) -> tuple[DeclarativeCompletionItem, ...]:
    if kind is DeclarativeLanguageKind.MODEL_SPEC:
        return tuple(
            DeclarativeCompletionItem(
                label=section,
                insert_text=section,
                kind=DeclarativeCompletionItemKind.SECTION,
                source_kind=kind,
                detail="model-spec section",
                sort_text=f"10-{index:03d}",
            )
            for index, section in enumerate(MODEL_SPEC_SECTIONS)
        )

    section_items = [
        DeclarativeCompletionItem(
            label=section,
            insert_text=section,
            kind=DeclarativeCompletionItemKind.SECTION,
            source_kind=kind,
            detail="experiment-spec section",
            sort_text=f"10-{index:03d}",
        )
        for index, section in enumerate(EXPERIMENT_SPEC_SECTIONS)
    ]
    block_items = [
        DeclarativeCompletionItem(
            label=label,
            insert_text=insert_text,
            kind=DeclarativeCompletionItemKind.BLOCK,
            source_kind=kind,
            detail="experiment-spec block",
            sort_text=f"20-{index:03d}",
        )
        for index, (label, insert_text) in enumerate(EXPERIMENT_BLOCKS)
    ]
    return tuple(section_items + block_items)


def _snippet_completion_items(
    kind: DeclarativeLanguageKind,
) -> Iterable[DeclarativeCompletionItem]:
    for index, snippet in enumerate(list_declarative_snippets(kind)):
        yield DeclarativeCompletionItem(
            label=snippet.label,
            insert_text=snippet.insert_text,
            kind=DeclarativeCompletionItemKind.SNIPPET,
            source_kind=snippet.kind,
            detail=snippet.description,
            sort_text=f"90-{index:03d}",
        )


def _coerce_language_kind(value: object | None) -> DeclarativeLanguageKind | None:
    if value is None:
        return None
    if isinstance(value, DeclarativeLanguageKind):
        return value
    if isinstance(value, DeclarativeSourceKind):
        value = value.value
    normalized = str(value).strip().lower().replace("-", "_")
    if normalized in {"model", "model_spec", "modelspec", ".modelspec"}:
        return DeclarativeLanguageKind.MODEL_SPEC
    if normalized in {
        "experiment",
        "experiment_spec",
        "experimentspec",
        ".experimentspec",
    }:
        return DeclarativeLanguageKind.EXPERIMENT_SPEC
    raise ValueError(f"Unsupported declarative source kind: {value!r}")


def _line_prefix(text: str, *, line: int | None, column: int | None) -> str:
    lines = text.split("\n")
    line_index = len(lines) - 1 if line is None else max(0, min(line - 1, len(lines) - 1))
    current = lines[line_index]
    if column is None:
        return current
    return current[: max(0, min(column - 1, len(current)))]


def _matches_prefix(item: DeclarativeCompletionItem, prefix: str) -> bool:
    normalized = prefix.strip().upper()
    if not normalized:
        return True
    return item.label.upper().startswith(normalized) or item.insert_text.upper().startswith(
        normalized
    )
