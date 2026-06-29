from pathlib import Path

import pytest

from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    BuilderKind,
    builder_spec_from_json_text,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder_widgets import (
    build_internal_simulation_builder_widget_plan,
    draft_internal_simulation_builder_source,
)
from gui.pyxcybsim_workbench.widgets.simulation_builder_widgets import (
    create_internal_simulation_builder_placeholder,
)

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize(
    "kind",
    [
        BuilderKind.BASIC_SIMULATION,
        BuilderKind.SIMULATION_ENGINE,
        BuilderKind.SWEEP_RUNNER,
        BuilderKind.DOSING_DATASET,
        BuilderKind.STANDARD_STUDY,
    ],
)
def test_internal_builder_widget_drafts_valid_sources(kind: BuilderKind) -> None:
    text = draft_internal_simulation_builder_source(kind, name=f"{kind.value}_demo")

    spec, diagnostics = builder_spec_from_json_text(text)

    assert diagnostics == ()
    assert spec is not None
    assert spec.kind is kind
    assert spec.name == f"{kind.value}_demo"
    assert spec.generation.python_path.endswith(f"{kind.value}_demo.py")


def test_internal_builder_widget_plan_for_new_draft_is_non_qt() -> None:
    plan = build_internal_simulation_builder_widget_plan(
        kind=BuilderKind.SWEEP_RUNNER,
        name="sweep_demo",
    )

    assert plan.ok
    assert plan.builder_kind is BuilderKind.SWEEP_RUNNER
    assert plan.builder_name == "sweep_demo"
    assert plan.source_path is None
    assert plan.generated_path is None
    assert not plan.generation_available
    assert plan.status_label == "draft"
    assert '"kind": "sweep_runner"' in plan.json_text


def test_internal_builder_widget_plan_from_source_exposes_generation_status(tmp_path: Path) -> None:
    source = tmp_path / "experiments" / "builders" / "demo.simulationbuilder.json"
    source.parent.mkdir(parents=True)
    source.write_text(
        draft_internal_simulation_builder_source(
            BuilderKind.BASIC_SIMULATION,
            name="demo_builder",
        ),
        encoding="utf-8",
    )

    plan = build_internal_simulation_builder_widget_plan(
        kind=BuilderKind.BASIC_SIMULATION,
        source_path=source,
        project_root=tmp_path,
    )

    assert plan.ok
    assert plan.generation_available
    assert plan.generation_result is not None
    assert plan.generation_result.plan is not None
    assert plan.generated_path == tmp_path / "experiments" / "builders" / "demo_builder.py"
    assert plan.generation_result.plan.output_status is GeneratedSimulationBuilderArtifactStatus.MISSING


def test_internal_builder_widget_plan_reports_invalid_json() -> None:
    plan = build_internal_simulation_builder_widget_plan(
        kind=BuilderKind.BASIC_SIMULATION,
        json_text="{",
    )

    assert not plan.ok
    assert plan.diagnostics
    assert plan.status_label == "invalid"
    assert not plan.generation_available


def test_internal_builder_widget_rejects_external_kind() -> None:
    with pytest.raises(ValueError, match="internal builder kind"):
        draft_internal_simulation_builder_source(BuilderKind.EXTERNAL_OM)


def test_internal_builder_placeholder_requires_qt_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.importlib.util, "find_spec", lambda _name: None)

    with pytest.raises(app.MissingGuiRuntimeError, match="PySide6 is required"):
        create_internal_simulation_builder_placeholder()
