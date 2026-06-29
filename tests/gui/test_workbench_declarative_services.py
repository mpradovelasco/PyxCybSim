from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.experimentspec_service import (
    analyze_experiment_spec_file,
    analyze_experiment_spec_text,
)
from gui.pyxcybsim_workbench.services.declarative_creation_service import (
    draft_experiment_spec,
    draft_model_spec,
)
from gui.pyxcybsim_workbench.services.modelspec_service import (
    analyze_model_spec_file,
    analyze_model_spec_text,
)
from gui.pyxcybsim_workbench.viewmodels.declarative_creation import DeclarativeSourceKind
from gui.pyxcybsim_workbench.viewmodels.diagnostics import DiagnosticStage

pytestmark = pytest.mark.sandbox


ROOT = Path(__file__).resolve().parents[2]


def test_modelspec_service_summarizes_valid_linear_spec() -> None:
    result = analyze_model_spec_file(ROOT / "core/models_py/model_specs/two_comp_depot.modelspec")

    assert result.ok
    assert result.spec is not None
    assert result.validation_report is not None
    assert result.lowered is not None
    assert result.summary is not None
    assert result.summary.model_name == "TwoCompDepot"
    assert result.summary.model_kind == "linear"
    assert result.summary.state_names == ("Ac", "Ap", "Adep")
    assert result.summary.input_names == ("u_c", "u_dep")
    assert result.summary.observable_names == ("Cp", "A_total")
    assert result.diagnostics == ()


def test_modelspec_service_reports_parse_diagnostic_without_invented_column() -> None:
    result = analyze_model_spec_text("MODEL Broken\n", source_name="broken.modelspec")

    assert not result.ok
    assert result.spec is None
    assert result.summary is None
    assert result.diagnostics
    diagnostic = result.diagnostics[0]
    assert diagnostic.stage is DiagnosticStage.PARSE
    assert diagnostic.severity == "error"
    assert diagnostic.raw_type == "ModelSpecParseError"
    assert not diagnostic.has_column


def test_experimentspec_service_summarizes_static_valid_spec() -> None:
    path = ROOT / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"

    result = analyze_experiment_spec_file(path)

    assert result.ok
    assert result.spec is not None
    assert result.static_report is not None
    assert result.model_binding_report is None
    assert result.lowered is None
    assert result.summary is not None
    assert result.summary.name
    assert result.summary.version == "1.0"
    assert result.summary.model_module == "core.models_py.models.two_comp_depot"
    assert result.summary.dataset_names
    assert result.diagnostics == ()


def test_experimentspec_service_can_run_model_bound_validation_when_requested() -> None:
    path = ROOT / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"

    result = analyze_experiment_spec_file(path, model_bound=True)

    assert result.ok
    assert result.model_binding_report is not None
    assert result.model_binding_report.ok
    assert result.model_binding_report.contract is not None
    assert result.lowered is None


def test_experimentspec_service_reports_static_validation_diagnostics() -> None:
    fixture = ROOT / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"
    text = fixture.read_text(encoding="utf-8").replace(
        "module: core.models_py.models.two_comp_depot",
        "module: 123.not_a_module",
    )

    result = analyze_experiment_spec_text(text, source_name="bad.experimentspec")

    assert not result.ok
    assert result.spec is not None
    assert result.static_report is not None
    assert result.summary is not None
    assert result.diagnostics
    assert all(item.stage is DiagnosticStage.VALIDATION for item in result.diagnostics)
    assert any("dotted python module" in item.message.lower() for item in result.diagnostics)
    assert all(item.has_line for item in result.diagnostics)
    assert all(item.has_column for item in result.diagnostics)


def test_declarative_creation_service_drafts_valid_modelspec() -> None:
    draft = draft_model_spec()

    assert draft.kind is DeclarativeSourceKind.MODEL_SPEC
    assert draft.suggested_filename == "draftonecompartment.modelspec"
    assert draft.ok
    assert draft.analysis is not None
    assert draft.analysis.summary is not None
    assert draft.analysis.summary.model_name == "DraftOneCompartment"
    assert draft.analysis.summary.model_kind == "linear"
    assert "KCORE NONZERO:" in draft.text


def test_declarative_creation_service_drafts_valid_experimentspec() -> None:
    draft = draft_experiment_spec(model_bound=True)

    assert draft.kind is DeclarativeSourceKind.EXPERIMENT_SPEC
    assert draft.suggested_filename == "draftexperiment.experimentspec"
    assert draft.ok
    assert draft.analysis is not None
    assert draft.analysis.summary is not None
    assert draft.analysis.summary.name == "DraftExperiment"
    assert draft.analysis.summary.model_module == "core.models_py.models.two_comp_depot"
    assert draft.analysis.model_binding_report is not None
    assert "DATASETS:" in draft.text
