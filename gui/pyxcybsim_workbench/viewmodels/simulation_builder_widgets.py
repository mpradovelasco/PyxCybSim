"""Qt-independent plans for internal simulation-builder widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..services.simulation_builder_generation_service import (
    plan_internal_simulation_builder_generation,
)
from ..services.simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
    BuilderKind,
    builder_spec_from_json_text,
    builder_spec_to_json,
    is_internal_builder_kind,
)
from .diagnostics import WorkbenchDiagnostic
from .simulation_builder_generation import (
    SimulationBuilderGenerationRequest,
    SimulationBuilderGenerationResult,
)


DEFAULT_BUILDER_NAME = "demo_builder"
DEFAULT_BUILDER_DIR = Path("experiments") / "builders"


@dataclass(frozen=True)
class InternalSimulationBuilderWidgetPlan:
    """Qt-independent plan for one internal builder widget surface."""

    builder_kind: BuilderKind
    builder_name: str
    source_path: Path | None
    generated_path: Path | None
    json_text: str
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    generation_result: SimulationBuilderGenerationResult | None = None
    generation_available: bool = False
    overwrite: bool = False
    status_label: str = "draft"

    def __post_init__(self) -> None:
        if self.source_path is not None:
            object.__setattr__(self, "source_path", Path(self.source_path))
        if self.generated_path is not None:
            object.__setattr__(self, "generated_path", Path(self.generated_path))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

    @property
    def ok(self) -> bool:
        """Whether the widget plan is structurally valid."""

        return not any(item.severity == "error" for item in self.diagnostics)


def draft_internal_simulation_builder_source(
    kind: BuilderKind | str,
    *,
    name: str = DEFAULT_BUILDER_NAME,
    source_dir: str | Path = DEFAULT_BUILDER_DIR,
) -> str:
    """Return deterministic JSON text for a minimal internal builder source."""

    builder_kind = BuilderKind(str(kind))
    if not is_internal_builder_kind(builder_kind):
        raise ValueError(f"Expected an internal builder kind, got {builder_kind.value!r}.")
    source_directory = Path(source_dir)
    source_path = source_directory / f"{name}.simulationbuilder.json"
    python_path = source_directory / f"{name}.py"
    data: dict[str, object] = {
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "kind": builder_kind.value,
        "name": name,
        "source": {
            "artifact_role": "simulation_builder",
            "description": "Workbench internal builder draft.",
        },
        "model": {
            "module": "core.models_py.models.two_comp_depot",
            "factory": "make_model",
        },
        "time": {"start": 0.0, "end": 24.0, "dt": 1.0},
        "parameters": {},
        "initial": {"Ac": 0.0},
        "inputs": {"events": []},
        "outputs": ["Cp"],
        "execution": {"engine": "lin", "backend": "serial"},
        "datasets": [],
        "generation": {
            "python_path": str(python_path).replace("\\", "/"),
            "metadata": {"generator": "workbench"},
        },
        "metadata": {"source_path_hint": str(source_path).replace("\\", "/")},
    }
    if builder_kind is BuilderKind.SIMULATION_ENGINE:
        data["execution"] = {"engine": "lin", "backend": "serial", "method": "odeint"}
    elif builder_kind is BuilderKind.SWEEP_RUNNER:
        data["sweep"] = {
            "kind": "grid",
            "name": "dose_grid",
            "values": {"dose": [10.0, 30.0]},
        }
    elif builder_kind is BuilderKind.DOSING_DATASET:
        data["datasets"] = [{"name": "long", "kind": "long"}]
    elif builder_kind is BuilderKind.STANDARD_STUDY:
        data["study"] = {"name": name, "meta": {}}

    spec, diagnostics = builder_spec_from_json_text(
        _json_text_from_mapping(data),
        source_name=str(source_path),
    )
    if diagnostics or spec is None:
        # Return the raw text; callers can surface diagnostics through the plan.
        return _json_text_from_mapping(data)
    return builder_spec_to_json(spec)


def build_internal_simulation_builder_widget_plan(
    *,
    kind: BuilderKind | str = BuilderKind.BASIC_SIMULATION,
    name: str = DEFAULT_BUILDER_NAME,
    source_path: str | Path | None = None,
    project_root: str | Path | None = None,
    json_text: str | None = None,
    overwrite: bool = False,
) -> InternalSimulationBuilderWidgetPlan:
    """Build a widget plan without constructing Qt widgets or writing files."""

    builder_kind = BuilderKind(str(kind))
    if not is_internal_builder_kind(builder_kind):
        raise ValueError(f"Expected an internal builder kind, got {builder_kind.value!r}.")

    active_source_path = None if source_path is None else Path(source_path)
    text = json_text
    if text is None and active_source_path is not None and active_source_path.exists():
        text = active_source_path.read_text(encoding="utf-8")
    if text is None:
        text = draft_internal_simulation_builder_source(builder_kind, name=name)

    spec, diagnostics = builder_spec_from_json_text(
        text,
        source_name=None if active_source_path is None else str(active_source_path),
    )
    builder_name = name if spec is None else spec.name
    generated_path = None
    generation_result = None
    status_label = "invalid" if diagnostics or spec is None else "draft"
    generation_available = False

    if spec is not None and active_source_path is not None and active_source_path.exists():
        request = SimulationBuilderGenerationRequest(
            path=active_source_path,
            project_root=None if project_root is None else Path(project_root),
            overwrite=overwrite,
        )
        generation_result = plan_internal_simulation_builder_generation(request)
        if generation_result.plan is not None:
            generated_path = generation_result.plan.generated_path
            status_label = generation_result.plan.output_status.value
        generation_available = generation_result.ok

    return InternalSimulationBuilderWidgetPlan(
        builder_kind=builder_kind,
        builder_name=builder_name,
        source_path=active_source_path,
        generated_path=generated_path,
        json_text=text,
        diagnostics=diagnostics,
        generation_result=generation_result,
        generation_available=generation_available,
        overwrite=overwrite,
        status_label=status_label,
    )


def _json_text_from_mapping(data: dict[str, object]) -> str:
    import json

    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"
