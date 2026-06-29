from __future__ import annotations

import pytest

from gui.pyxcybsim_workbench.services.declarative_creation_service import draft_experiment_spec
from gui.pyxcybsim_workbench.services.declarative_language_service import (
    analyze_declarative_source_text,
    complete_declarative_source,
    detect_declarative_source_kind,
    list_declarative_snippets,
)
from gui.pyxcybsim_workbench.viewmodels.declarative_creation import DeclarativeSourceKind
from gui.pyxcybsim_workbench.viewmodels.declarative_language import (
    DeclarativeCompletionItemKind,
    DeclarativeCompletionRequest,
    DeclarativeLanguageKind,
)
from gui.pyxcybsim_workbench.viewmodels.diagnostics import DiagnosticStage
from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_editor

pytestmark = pytest.mark.sandbox


def test_detect_declarative_source_kind_from_suffix_or_explicit_kind() -> None:
    assert (
        detect_declarative_source_kind("draft.modelspec")
        is DeclarativeLanguageKind.MODEL_SPEC
    )
    assert (
        detect_declarative_source_kind("draft.experimentspec")
        is DeclarativeLanguageKind.EXPERIMENT_SPEC
    )
    assert detect_declarative_source_kind("draft.py") is None
    assert (
        detect_declarative_source_kind(explicit_kind=DeclarativeSourceKind.EXPERIMENT_SPEC)
        is DeclarativeLanguageKind.EXPERIMENT_SPEC
    )

    with pytest.raises(ValueError, match="Unsupported declarative source kind"):
        detect_declarative_source_kind(explicit_kind="simulation_builder")


def test_static_snippets_are_analyzable_without_execution() -> None:
    model_snippet = list_declarative_snippets(DeclarativeLanguageKind.MODEL_SPEC)[0]
    experiment_snippet = list_declarative_snippets(
        DeclarativeLanguageKind.EXPERIMENT_SPEC
    )[0]

    model_diagnostics = analyze_declarative_source_text(
        model_snippet.insert_text,
        kind=model_snippet.kind,
        source_name="snippet.modelspec",
    )
    experiment_diagnostics = analyze_declarative_source_text(
        experiment_snippet.insert_text,
        kind=experiment_snippet.kind,
        source_name="snippet.experimentspec",
    )

    assert model_diagnostics.ok
    assert experiment_diagnostics.ok
    assert "MODEL:" in model_snippet.insert_text
    assert "EXPERIMENT:" in experiment_snippet.insert_text


def test_completion_filters_modelspec_sections_by_current_prefix() -> None:
    response = complete_declarative_source(
        DeclarativeCompletionRequest(text="HYB", explicit_kind="model_spec")
    )
    labels = {item.label for item in response.items}

    assert response.kind is DeclarativeLanguageKind.MODEL_SPEC
    assert "HYBRID G:" in labels
    assert "HYBRID INPUTS:" in labels
    assert all(item.source_kind is DeclarativeLanguageKind.MODEL_SPEC for item in response.items)


def test_completion_filters_experimentspec_sections_and_blocks() -> None:
    response = complete_declarative_source(
        DeclarativeCompletionRequest(
            text="  REG",
            path_or_name="draft.experimentspec",
            include_snippets=False,
        )
    )
    labels = {item.label for item in response.items}
    kinds = {item.kind for item in response.items}

    assert response.kind is DeclarativeLanguageKind.EXPERIMENT_SPEC
    assert response.line_prefix == "  REG"
    assert "REGIMENS:" in labels
    assert "REGIMEN name:" in labels
    assert DeclarativeCompletionItemKind.SECTION in kinds
    assert DeclarativeCompletionItemKind.BLOCK in kinds
    assert DeclarativeCompletionItemKind.SNIPPET not in kinds


def test_unknown_completion_kind_returns_empty_items() -> None:
    response = complete_declarative_source(
        DeclarativeCompletionRequest(text="MO", path_or_name="draft.py")
    )

    assert response.kind is None
    assert response.items == ()
    assert response.line_prefix == "MO"


def test_diagnostics_delegate_to_modelspec_parser_without_invented_column() -> None:
    result = analyze_declarative_source_text(
        "MODEL Broken\n",
        kind=DeclarativeLanguageKind.MODEL_SPEC,
        source_name="broken.modelspec",
    )

    assert not result.ok
    assert result.kind is DeclarativeLanguageKind.MODEL_SPEC
    assert result.diagnostics
    diagnostic = result.diagnostics[0]
    assert diagnostic.stage is DiagnosticStage.PARSE
    assert diagnostic.raw_type == "ModelSpecParseError"
    assert not diagnostic.has_column


def test_diagnostics_delegate_to_experimentspec_validator_with_positions() -> None:
    draft = draft_experiment_spec()
    text = draft.text.replace(
        "module: core.models_py.models.two_comp_depot",
        "module: 123.not_a_module",
    )

    result = analyze_declarative_source_text(
        text,
        kind=DeclarativeLanguageKind.EXPERIMENT_SPEC,
        source_name="bad.experimentspec",
    )

    assert not result.ok
    assert result.kind is DeclarativeLanguageKind.EXPERIMENT_SPEC
    assert any(item.stage is DiagnosticStage.VALIDATION for item in result.diagnostics)
    assert all(item.has_line for item in result.diagnostics)
    assert all(item.has_column for item in result.diagnostics)


def test_source_editor_plan_marks_declarative_language_assistance(tmp_path) -> None:
    snippet = list_declarative_snippets(DeclarativeLanguageKind.MODEL_SPEC)[0]
    path = tmp_path / "draft.modelspec"
    path.write_text(snippet.insert_text, encoding="utf-8")

    plan = plan_source_editor(path)

    assert plan.editable
    assert plan.declarative_language_kind == "model_spec"
    assert plan.language_assistance_available
