import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.external_simulation_builder_service import (
    build_external_request_preview,
    build_external_simulation_builder_widget_plan,
    draft_external_simulation_builder_source,
    generate_external_simulation_builder_script,
    plan_external_simulation_builder_generation,
    summarize_external_simulation_builder_generation_result,
)
from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    BuilderKind,
    builder_spec_from_json_text,
)
from gui.pyxcybsim_workbench.viewmodels.external_simulation_builder import (
    ExternalRuntimeEvidenceStatus,
    ExternalSimulationBuilderGenerationRequest,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
    SimulationBuilderGenerationActionStatus,
    SimulationBuilderGenerationFailureKind,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder_widgets import (
    draft_internal_simulation_builder_source,
)

pytestmark = pytest.mark.sandbox


def test_drafts_valid_external_om_and_fmu_sources() -> None:
    for kind in (BuilderKind.EXTERNAL_OM, BuilderKind.EXTERNAL_FMU):
        text = draft_external_simulation_builder_source(kind, name=f"{kind.value}_demo")
        spec, diagnostics = builder_spec_from_json_text(text, source_name=f"{kind.value}.json")

        assert diagnostics == ()
        assert spec is not None
        assert spec.kind is kind
        assert spec.generation.python_path.endswith(".py")


def test_external_om_plan_builds_request_preview_without_writing(tmp_path: Path) -> None:
    source = tmp_path / "om.simulationbuilder.json"
    source.write_text(
        draft_external_simulation_builder_source(
            BuilderKind.EXTERNAL_OM,
            name="om_builder",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    result = plan_external_simulation_builder_generation(
        ExternalSimulationBuilderGenerationRequest(path=source)
    )

    assert result.ok
    assert result.status is SimulationBuilderGenerationActionStatus.PLANNED
    assert result.plan is not None
    assert result.plan.generated_path == tmp_path / "om_builder.py"
    assert not result.plan.generated_path.exists()
    assert result.plan.request_preview is not None
    assert result.plan.request_preview.model_class == "Cybsim.Examples.TwoComp"
    assert result.plan.request_preview.evidence_status is ExternalRuntimeEvidenceStatus.FAKE_FIRST
    assert result.plan.request_preview.preflight_command[-2:] == ("modelica", "fmu")
    assert "OMSimulationRequest" in result.plan.script_preview
    assert "OMVariableRequest" in result.plan.script_preview
    assert "run_om_external" not in result.plan.script_preview
    assert dict(summarize_external_simulation_builder_generation_result(result))["builder_kind"] == (
        "external_om"
    )


def test_external_fmu_plan_builds_request_preview_without_writing(tmp_path: Path) -> None:
    source = tmp_path / "fmu.simulationbuilder.json"
    source.write_text(
        draft_external_simulation_builder_source(
            BuilderKind.EXTERNAL_FMU,
            name="fmu_builder",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    result = plan_external_simulation_builder_generation(
        ExternalSimulationBuilderGenerationRequest(path=source)
    )

    assert result.ok
    assert result.plan is not None
    assert result.plan.request_preview is not None
    assert result.plan.request_preview.fmu_path == Path("models/two_comp.fmu")
    assert "FMUSimulationRequest" in result.plan.script_preview
    assert "run_fmu_external" not in result.plan.script_preview


def test_external_generation_writes_only_on_explicit_request_and_protects_output(
    tmp_path: Path,
) -> None:
    source = tmp_path / "external.simulationbuilder.json"
    source.write_text(
        draft_external_simulation_builder_source(
            BuilderKind.EXTERNAL_OM,
            name="external_builder",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    written = generate_external_simulation_builder_script(
        ExternalSimulationBuilderGenerationRequest(path=source)
    )

    assert written.status is SimulationBuilderGenerationActionStatus.WRITTEN
    assert written.plan is not None
    assert written.plan.output_status is GeneratedSimulationBuilderArtifactStatus.CURRENT
    assert written.plan.generated_path is not None
    assert written.plan.generated_path.read_text(encoding="utf-8").startswith("# Generated")

    protected = generate_external_simulation_builder_script(
        ExternalSimulationBuilderGenerationRequest(path=source)
    )

    assert protected.status is SimulationBuilderGenerationActionStatus.BLOCKED
    assert protected.failure_kind is SimulationBuilderGenerationFailureKind.PROTECTED_OUTPUT
    assert protected.plan is not None
    assert protected.plan.overwrite_required


def test_external_generation_rejects_internal_builder_source(tmp_path: Path) -> None:
    source = tmp_path / "internal.simulationbuilder.json"
    source.write_text(
        draft_internal_simulation_builder_source(
            BuilderKind.BASIC_SIMULATION,
            name="internal_builder",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    result = plan_external_simulation_builder_generation(
        ExternalSimulationBuilderGenerationRequest(path=source)
    )

    assert result.status is SimulationBuilderGenerationActionStatus.BLOCKED
    assert result.failure_kind is SimulationBuilderGenerationFailureKind.INCOMPATIBLE_SOURCE


def test_request_preview_accepts_variable_metadata_and_real_runtime_label() -> None:
    data = json.loads(
        draft_external_simulation_builder_source(BuilderKind.EXTERNAL_OM, name="metadata_demo")
    )
    data["execution"]["evidence"] = "real_runtime_required"
    data["model"]["variables"] = [
        {"name": "plant.y", "alias": "Y", "unit": "mol", "role": "output", "required": False}
    ]
    text = json.dumps(data)
    spec, diagnostics = builder_spec_from_json_text(text, source_name="metadata_demo.json")

    assert diagnostics == ()
    assert spec is not None

    preview = build_external_request_preview(spec)

    assert preview.evidence_status is ExternalRuntimeEvidenceStatus.REAL_RUNTIME_REQUIRED
    assert preview.output_names == ("Y",)
    assert preview.variables[0].unit == "mol"
    assert not preview.variables[0].required


def test_external_widget_plan_remains_qt_independent(tmp_path: Path) -> None:
    source = tmp_path / "widget.simulationbuilder.json"
    source.write_text(
        draft_external_simulation_builder_source(
            BuilderKind.EXTERNAL_FMU,
            name="widget_builder",
            source_dir=".",
        ),
        encoding="utf-8",
    )

    plan = build_external_simulation_builder_widget_plan(source_path=source)

    assert plan.ok
    assert plan.builder_kind == "external_fmu"
    assert plan.request_preview is not None
    assert plan.request_preview.fmu_path == Path("models/two_comp.fmu")
    assert plan.generation_available
