from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.llm_assist_service import (
    build_llm_preflight_request,
    build_llm_prompt_bundle,
    plan_llm_draft,
    select_llm_prompt_paths_for_artifact,
    summarize_llm_prompt_bundle,
)
from gui.pyxcybsim_workbench.viewmodels.llm_assist import (
    LlmAssistMode,
    LlmAssistRequest,
    LlmDraftFailureKind,
    LlmDraftStatus,
    LlmProviderPlanStatus,
)

pytestmark = pytest.mark.sandbox


ROOT = Path(__file__).resolve().parents[2]


def test_llm_preflight_is_planned_without_provider_execution() -> None:
    request = build_llm_preflight_request()

    assert request.provider_status is LlmProviderPlanStatus.PREFLIGHT_PLANNED
    assert request.command == (
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "om_env",
        "python",
        "tools/agent/preflight_runtime.py",
        "llm",
    )


def test_modelspec_prompt_bundle_selects_model_layers_and_bounded_source(
    tmp_path: Path,
) -> None:
    model_spec = tmp_path / "demo.modelspec"
    model_spec.write_text("MODEL demo\n" + ("x = 1\n" * 80), encoding="utf-8")

    bundle = build_llm_prompt_bundle(
        LlmAssistRequest(
            mode=LlmAssistMode.CREATE,
            target_path=model_spec,
            project_root=ROOT,
            instruction="Create a PyxCybSim model draft.",
            max_source_chars=80,
            max_prompt_chars=500,
        )
    )

    layer_names = {layer.path.name for layer in bundle.prompt_layers}

    assert bundle.provider_status is LlmProviderPlanStatus.DISABLED
    assert bundle.source_status == "source"
    assert "create-model-linear-spec.prompt.md" in layer_names
    assert "create-model-nonlinear-hybrid-spec.prompt.md" in layer_names
    assert bundle.context_snippets[0].truncated
    assert "Provider execution: disabled" in bundle.user_prompt
    assert "Create a PyxCybSim model draft." in bundle.user_prompt


def test_experimentspec_prompt_bundle_selects_study_layers(tmp_path: Path) -> None:
    experiment_spec = tmp_path / "case.experimentspec"
    experiment_spec.write_text("EXPERIMENT case\n", encoding="utf-8")

    bundle = build_llm_prompt_bundle(
        LlmAssistRequest(
            mode=LlmAssistMode.REVIEW,
            target_path=experiment_spec,
            project_root=ROOT,
            instruction="Review the experiment.",
        )
    )

    summary = dict(summarize_llm_prompt_bundle(bundle))

    assert "create_experiment" in summary["prompt_layers"]
    assert "flow_study" in summary["prompt_layers"]
    assert summary["provider_status"] == "disabled"
    assert "Review the experiment." in bundle.user_prompt


def test_generated_python_bundle_warns_about_source_ownership(tmp_path: Path) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")

    result = plan_llm_draft(
        LlmAssistRequest(
            mode=LlmAssistMode.MODIFY,
            target_path=runner,
            project_root=ROOT,
            instruction="Modify this runner safely.",
        )
    )

    assert result.ok
    assert result.status is LlmDraftStatus.PLANNED
    assert result.failure_kind is LlmDraftFailureKind.NONE
    assert result.plan is not None
    assert "Source ownership warning" in result.plan.prompt_bundle.user_prompt
    assert "Provider execution: disabled" in result.plan.draft_text


def test_missing_review_target_is_reported_without_prompt_side_effects(tmp_path: Path) -> None:
    missing = tmp_path / "missing.py"

    result = plan_llm_draft(
        LlmAssistRequest(
            mode=LlmAssistMode.REVIEW,
            target_path=missing,
            project_root=ROOT,
            instruction="Review missing file.",
        )
    )

    assert not result.ok
    assert result.status is LlmDraftStatus.FAILED
    assert result.failure_kind is LlmDraftFailureKind.MISSING_SOURCE
    assert result.plan is None


def test_prompt_path_selection_covers_simulation_builder_and_results() -> None:
    builder_layers = select_llm_prompt_paths_for_artifact(
        Path("demo.simulationbuilder.json"),
        mode=LlmAssistMode.ANALYZE,
    )
    csv_layers = select_llm_prompt_paths_for_artifact(Path("outputs/dataset_long.csv"))

    builder_names = {path.name for _, path in builder_layers}
    csv_names = {path.name for _, path in csv_layers}

    assert "flow-sweeps.prompt.md" in builder_names
    assert "overlay-results.prompt.md" in builder_names
    assert "flow-datasets.prompt.md" in csv_names
