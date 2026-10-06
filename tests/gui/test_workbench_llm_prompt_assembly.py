from pathlib import Path

import pytest

from core.llm import contracts as c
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
            prompt_family="modelspec_linear",
        )
    )

    layer_names = {layer.path.name for layer in bundle.prompt_layers}

    assert bundle.provider_status is LlmProviderPlanStatus.DISABLED
    assert bundle.source_status == "source"
    assert "create-model-linear-spec.prompt.md" in layer_names
    assert "create-model-nonlinear-hybrid-spec.prompt.md" not in layer_names
    assert all(not layer.truncated for layer in bundle.prompt_layers)
    assert all(layer.snippet in bundle.system_prompt for layer in bundle.prompt_layers)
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


@pytest.mark.parametrize("mode", [LlmAssistMode.MODIFY, LlmAssistMode.REVIEW])
def test_generated_python_bundle_preserves_source_ownership(tmp_path: Path, mode) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")

    result = plan_llm_draft(
        LlmAssistRequest(
            mode=mode,
            target_path=runner,
            project_root=ROOT,
            instruction="Modify this runner safely.",
            assistance_mode=c.Mode.ADVANCED,
            target_ownership=c.ArtifactOwnership.USER,  # cannot override generated classification
        )
    )

    if mode is LlmAssistMode.MODIFY:
        assert result.status is LlmDraftStatus.BLOCKED
        assert result.diagnostics == ("generated_artifact_redirect_to_source",)
        return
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

    assert "flow-study.prompt.md" in builder_names
    assert "flow-sweeps.prompt.md" not in builder_names
    assert "flow-datasets.prompt.md" in csv_names


def test_model_family_missing_blocks_instead_of_combining_recipes(tmp_path):
    path = tmp_path / "model.modelspec"
    path.write_text("MODEL: example", encoding="utf-8")
    result = plan_llm_draft(LlmAssistRequest(target_path=path))
    assert result.status is LlmDraftStatus.BLOCKED
    assert result.diagnostics == ("explicit_model_family_required",)
    assert result.metadata["provider_execution"] is False


def test_workbench_uses_installed_shared_bodies_outside_checkout(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bundle = build_llm_prompt_bundle(LlmAssistRequest(instruction="Explain", project_root=None))
    assert not bundle.diagnostics
    assert bundle.prompt_layers[0].snippet in bundle.system_prompt
    assert bundle.provenance_mapping["preview_kind"] == "composition_only_not_authorized_transport"


@pytest.mark.parametrize("suffix,family", [
    (".modelspec", "modelspec_linear"), (".modelspec", "modelspec_nonlinear"),
    (".experimentspec", "experimentspec"), (".experimentspec", None),
    (".experimentspec", "experimentspec_baseline"),
])
def test_create_new_destination_has_no_source_or_provider_side_effects(tmp_path, monkeypatch, suffix, family):
    import socket

    from core.llm.client import LLMClient
    from core.llm.state import StateStore
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        pytest.fail("provider, credentials, state or network during GUI preparation")

    monkeypatch.setattr(LLMClient, "__init__", forbidden)
    monkeypatch.setattr(LLMClient, "_make_provider", forbidden)
    monkeypatch.setattr(StateStore, "selected_profile", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr("os.getenv", forbidden)
    path = tmp_path / ("new" + suffix)
    assert not path.exists()
    result = plan_llm_draft(LlmAssistRequest(mode="create", target_path=path, prompt_family=family))
    assert result.status is LlmDraftStatus.PLANNED
    assert result.failure_kind is LlmDraftFailureKind.NONE
    bundle = result.plan.prompt_bundle
    assert not result.diagnostics and not bundle.diagnostics
    assert bundle.source_status == bundle.provenance_mapping["source_status"] == "new_destination"
    assert bundle.context_snippets == ()
    assert '"context":[]' in bundle.user_prompt
    assert "selected_artifact" not in bundle.user_prompt
    assert bundle.provider_status is LlmProviderPlanStatus.DISABLED
    assert not path.exists() and calls == []


@pytest.mark.parametrize("mode", ["modify", "review", "explain", "analyze"])
def test_missing_required_source_still_fails(tmp_path, mode):
    path = tmp_path / "missing.experimentspec"
    assert not path.exists()
    result = plan_llm_draft(LlmAssistRequest(mode=mode, target_path=path))
    assert result.status is LlmDraftStatus.FAILED
    assert result.failure_kind is LlmDraftFailureKind.MISSING_SOURCE
    assert result.diagnostics == ("selected_artifact_unavailable",)
    assert not path.exists()


@pytest.mark.parametrize("failure", ["permission", "filesystem", "vanished", "decode", "binary", "directory", "stat"])
def test_create_does_not_mask_existing_source_read_errors(tmp_path, monkeypatch, failure):
    path = tmp_path / "existing.modelspec"
    if failure == "directory":
        path.mkdir()
    else:
        path.write_bytes(b"\xff" if failure == "decode" else b"\x00binary" if failure == "binary" else b"MODEL: test")
    original_open, original_stat = Path.open, Path.lstat

    def guarded_open(self, *args, **kwargs):
        if self == path:
            if failure == "permission":
                raise PermissionError("private details")
            if failure == "filesystem":
                raise OSError("private details")
            if failure == "vanished":
                raise FileNotFoundError("removed after stat, not a new destination")
        return original_open(self, *args, **kwargs)

    def guarded_stat(self, *args, **kwargs):
        if self == path and failure == "stat":
            raise PermissionError("private details")
        return original_stat(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(Path, "lstat", guarded_stat)
    result = plan_llm_draft(LlmAssistRequest(mode="create", target_path=path, prompt_family="modelspec_linear"))
    assert result.status is LlmDraftStatus.FAILED
    assert result.failure_kind is LlmDraftFailureKind.READ
    assert result.diagnostics == ("selected_artifact_read_failed",)
    assert "private details" not in repr(result)
    assert path.exists()


@pytest.mark.parametrize("suffix,mode", [(".modelspec", "review"), (".ipynb", "create")])
def test_explicit_python_family_cannot_bypass_shared_validation(tmp_path, suffix, mode):
    path = tmp_path / ("existing" + suffix)
    path.write_text("{}", encoding="utf-8")
    bundle = build_llm_prompt_bundle(LlmAssistRequest(mode=mode, target_path=path,
        prompt_family="python", assistance_mode=c.Mode.ADVANCED, target_ownership=c.ArtifactOwnership.USER))
    assert bundle.diagnostics == ("target_prompt_family_mismatch",)
    assert bundle.prompt_layers == ()
    assert bundle.provider_status is LlmProviderPlanStatus.DISABLED


def test_path_selector_uses_same_explicit_family_and_ownership_contract():
    from core.llm.prompts import PromptError
    with pytest.raises(PromptError, match="target_prompt_family_mismatch"):
        select_llm_prompt_paths_for_artifact("model.modelspec", prompt_family="python")
    with pytest.raises(PromptError, match="target_prompt_intent_mismatch"):
        select_llm_prompt_paths_for_artifact("new.ipynb", mode="create",
            prompt_family="question", assistance_mode=c.Mode.ADVANCED, target_ownership=c.ArtifactOwnership.USER)
    notebook = select_llm_prompt_paths_for_artifact("new.ipynb", mode="create",
        assistance_mode=c.Mode.ADVANCED, target_ownership=c.ArtifactOwnership.USER)
    assert [name for name, _ in notebook] == ["project_contract", "notebook_content"]
    selected = select_llm_prompt_paths_for_artifact("new.py", mode="create",
        assistance_mode=c.Mode.ADVANCED, target_ownership=c.ArtifactOwnership.USER)
    assert [name for name, _ in selected] == ["project_contract", "module_create_python"]


@pytest.mark.parametrize("owner,diagnostic", [
    (c.ArtifactOwnership.USER, "declarative_authority_required"),
    (c.ArtifactOwnership.GENERATED, "generated_artifact_redirect_to_source"),
])
def test_explicit_ownership_is_not_overridden_by_declarative_extension(tmp_path, owner, diagnostic):
    path = tmp_path / "new.modelspec"
    result = plan_llm_draft(LlmAssistRequest(mode="create", target_path=path,
        prompt_family="modelspec_linear", target_ownership=owner))
    assert result.status is LlmDraftStatus.BLOCKED
    assert result.diagnostics == (diagnostic,)
    assert not path.exists()
