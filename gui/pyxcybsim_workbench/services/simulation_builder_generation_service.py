"""Safe non-Qt services for internal simulation-builder script generation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
)
from ..viewmodels.simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
    SimulationBuilderGenerationActionStatus,
    SimulationBuilderGenerationFailureKind,
    SimulationBuilderGenerationPlan,
    SimulationBuilderGenerationRequest,
    SimulationBuilderGenerationResult,
)
from .script_generation_service import plan_script_generation
from .simulation_builder_schema import (
    BuilderKind,
    SimulationBuilderSpec,
    builder_spec_to_mapping,
    is_internal_builder_kind,
    is_simulation_builder_path,
)
from .simulation_builder_service import analyze_simulation_builder_file


SIMULATION_BUILDER_GENERATION_SERVICE_NAME = (
    "gui.pyxcybsim_workbench.services.simulation_builder_generation_service"
)


def plan_internal_simulation_builder_generation(
    request: SimulationBuilderGenerationRequest,
) -> SimulationBuilderGenerationResult:
    """Plan internal builder script generation without writing a file."""

    source_path = Path(request.path)
    preflight = _preflight_builder_source(source_path)
    if preflight is not None:
        return preflight

    analysis = analyze_simulation_builder_file(source_path)
    if not analysis.ok or analysis.spec is None:
        return _analysis_failure(source_path, analysis.diagnostics)

    spec = analysis.spec
    if not is_internal_builder_kind(spec.kind):
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Internal script generation does not support external OM/FMU builders.",
            stage=DiagnosticStage.CODEGEN,
            source_name=str(source_path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=source_path,
            status=SimulationBuilderGenerationActionStatus.BLOCKED,
            failure_kind=SimulationBuilderGenerationFailureKind.INCOMPATIBLE_SOURCE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )

    generated_path = _planned_script_path(request, spec=spec, source_path=source_path)
    if generated_path.suffix.lower() != ".py":
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Generated simulation-builder script must be a .py file: {generated_path}.",
            stage=DiagnosticStage.CODEGEN,
            source_name=str(generated_path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=source_path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.CODEGEN,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )

    output_status = classify_generated_simulation_builder_status(source_path, generated_path)
    overwrite_required = generated_path.exists() and not request.overwrite
    plan_status = (
        GeneratedSimulationBuilderArtifactStatus.OVERWRITE_REQUIRED
        if overwrite_required
        else output_status
    )
    message = (
        "Generated simulation-builder script exists; explicit overwrite is required to write."
        if overwrite_required
        else "Internal simulation-builder script generation planned; no file was written."
    )
    try:
        script_text = render_internal_simulation_builder_script(
            spec,
            source_path=source_path,
            generated_path=generated_path,
        )
    except Exception as exc:  # pragma: no cover - defensive template boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.CODEGEN,
            source_name=str(source_path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=source_path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.CODEGEN,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    plan = SimulationBuilderGenerationPlan(
        source_path=source_path,
        generated_path=generated_path,
        builder_name=spec.name,
        builder_kind=spec.kind.value,
        output_status=plan_status,
        overwrite_required=overwrite_required,
        message=message,
        provenance=_provenance(
            source_path=source_path,
            generated_path=generated_path,
            spec=spec,
            dry_run=True,
        ),
        script_preview=script_text,
    )
    return SimulationBuilderGenerationResult(
        requested_path=source_path,
        status=SimulationBuilderGenerationActionStatus.PLANNED,
        plan=plan,
        message=message,
    )


def generate_internal_simulation_builder_script(
    request: SimulationBuilderGenerationRequest,
) -> SimulationBuilderGenerationResult:
    """Write a generated internal builder script only on explicit request."""

    planned = plan_internal_simulation_builder_generation(request)
    if not planned.ok or planned.plan is None:
        return planned

    plan = planned.plan
    if plan.generated_path is None:
        return planned
    if plan.generated_path.exists() and not request.overwrite:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Generated simulation-builder script exists; pass overwrite=True to replace it.",
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        blocked_plan = _replace_plan_failure(
            plan,
            status=GeneratedSimulationBuilderArtifactStatus.OVERWRITE_REQUIRED,
            diagnostic=diagnostic,
        )
        return SimulationBuilderGenerationResult(
            requested_path=Path(request.path),
            status=SimulationBuilderGenerationActionStatus.BLOCKED,
            failure_kind=SimulationBuilderGenerationFailureKind.PROTECTED_OUTPUT,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
            plan=blocked_plan,
        )

    try:
        plan.generated_path.parent.mkdir(parents=True, exist_ok=True)
        plan.generated_path.write_text(plan.script_preview, encoding="utf-8")
    except Exception as exc:  # pragma: no cover - defensive filesystem boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=Path(request.path),
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.WRITE,
            message=str(exc),
            diagnostics=(diagnostic,),
            plan=plan,
        )

    written_plan = SimulationBuilderGenerationPlan(
        source_path=plan.source_path,
        generated_path=plan.generated_path,
        builder_name=plan.builder_name,
        builder_kind=plan.builder_kind,
        output_status=classify_generated_simulation_builder_status(
            plan.source_path,
            plan.generated_path,
        ),
        overwrite_required=False,
        message="Generated internal simulation-builder script written.",
        provenance=_replace_provenance_dry_run(plan.provenance, dry_run=False),
        script_preview=plan.script_preview,
    )
    return SimulationBuilderGenerationResult(
        requested_path=Path(request.path),
        status=SimulationBuilderGenerationActionStatus.WRITTEN,
        plan=written_plan,
        message="Generated internal simulation-builder script written.",
    )


def classify_generated_simulation_builder_status(
    source_path: Path,
    output_path: Path | None = None,
) -> GeneratedSimulationBuilderArtifactStatus:
    """Classify a generated builder script using only filesystem metadata."""

    if output_path is None:
        return GeneratedSimulationBuilderArtifactStatus.UNKNOWN
    source = Path(source_path)
    output = Path(output_path)
    if not output.exists():
        return GeneratedSimulationBuilderArtifactStatus.MISSING
    if not source.exists():
        return GeneratedSimulationBuilderArtifactStatus.UNKNOWN
    if source.stat().st_mtime > output.stat().st_mtime:
        return GeneratedSimulationBuilderArtifactStatus.STALE
    return GeneratedSimulationBuilderArtifactStatus.CURRENT


def summarize_simulation_builder_generation_result(
    result: SimulationBuilderGenerationResult,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    items = [
        ("status", result.status.value),
        ("failure_kind", result.failure_kind.value),
    ]
    plan = result.plan
    if plan is not None:
        items.extend(
            [
                ("source_path", str(plan.source_path)),
                (
                    "generated_path",
                    "" if plan.generated_path is None else str(plan.generated_path),
                ),
                ("builder_name", "" if plan.builder_name is None else plan.builder_name),
                ("builder_kind", "" if plan.builder_kind is None else plan.builder_kind),
                ("output_status", plan.output_status.value),
                ("overwrite_required", str(plan.overwrite_required).lower()),
            ]
        )
    return tuple(items)


def render_internal_simulation_builder_script(
    spec: SimulationBuilderSpec,
    *,
    source_path: Path,
    generated_path: Path,
) -> str:
    """Render a deterministic internal-builder Python script."""

    mapping = builder_spec_to_mapping(spec)
    spec_json = json.dumps(mapping, indent=4, ensure_ascii=True, sort_keys=True)
    category_block = _category_block(spec.kind)
    source_text = str(source_path)
    generated_text = str(generated_path)
    return f'''# Generated by PyxCybSim Workbench.
# Source of truth: {source_text}
# Generated artifact: {generated_text}
# Edit the *.simulationbuilder.json source and regenerate this script.

from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np


BUILDER_SOURCE = Path({source_text!r})
GENERATED_ARTIFACT = Path({generated_text!r})
BUILDER_SPEC: dict[str, Any] = {spec_json}


def load_model() -> Any:
    """Load the model declared by BUILDER_SPEC without hiding import choices."""

    model = BUILDER_SPEC["model"]
    module_name = model.get("module")
    factory_name = model.get("factory", "make_model")
    if module_name:
        module = import_module(str(module_name))
        factory = getattr(module, str(factory_name))
        return factory()
    raise NotImplementedError(
        "This generated script currently supports model.module + model.factory. "
        "Extend it explicitly for model_spec_path or model_id workflows."
    )


def build_time_grid() -> np.ndarray:
    """Build an output time grid from the builder time section."""

    time = BUILDER_SPEC["time"]
    if "times" in time:
        return np.asarray([_number(value) for value in time["times"]], dtype=float)
    if "output_times" in time:
        return np.asarray([_number(value) for value in time["output_times"]], dtype=float)
    start = _number(time.get("start", time.get("start_time", 0.0)))
    stop = _number(time.get("end", time.get("stop", time.get("stop_time"))))
    if "number_of_intervals" in time:
        return np.linspace(start, stop, int(time["number_of_intervals"]) + 1)
    step = _number(time.get("dt", time.get("step", time.get("output_interval"))))
    return np.arange(start, stop + step * 0.5, step, dtype=float)


def build_initial_state() -> np.ndarray:
    """Build an initial-state vector in the declared insertion order."""

    initial = BUILDER_SPEC["initial"]
    return np.asarray([_number(value) for value in initial.values()], dtype=float)


def build_parameter_overrides() -> dict[str, Any]:
    """Return declared parameter overrides without changing their semantics."""

    return dict(BUILDER_SPEC.get("parameters", {{}}))


def _number(value: Any) -> float:
    if value is None:
        raise ValueError("A numeric value is required.")
    if isinstance(value, str):
        return float(value.strip().split()[0])
    return float(value)


{category_block}


if __name__ == "__main__":
    main()
'''


def _preflight_builder_source(
    path: Path,
) -> SimulationBuilderGenerationResult | None:
    if not is_simulation_builder_path(path):
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Expected a *.simulationbuilder.json source, got {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.WRONG_SUFFIX,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    if not path.exists():
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Simulation-builder source does not exist: {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return SimulationBuilderGenerationResult(
            requested_path=path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.MISSING_SOURCE,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )
    return None


def _analysis_failure(
    path: Path,
    diagnostics: tuple[WorkbenchDiagnostic, ...],
) -> SimulationBuilderGenerationResult:
    return SimulationBuilderGenerationResult(
        requested_path=path,
        status=SimulationBuilderGenerationActionStatus.FAILED,
        failure_kind=SimulationBuilderGenerationFailureKind.ANALYSIS,
        message="Simulation-builder analysis failed before generation.",
        diagnostics=diagnostics,
        plan=SimulationBuilderGenerationPlan(
            source_path=path,
            generated_path=None,
            output_status=GeneratedSimulationBuilderArtifactStatus.UNKNOWN,
            diagnostics=diagnostics,
            message="Simulation-builder analysis failed before generation.",
        ),
    )


def _planned_script_path(
    request: SimulationBuilderGenerationRequest,
    *,
    spec: SimulationBuilderSpec,
    source_path: Path,
) -> Path:
    if request.output_path is not None:
        return _resolve_override_path(
            request.output_path,
            project_root=request.project_root,
            source_path=source_path,
        )
    plan = plan_script_generation(
        spec,
        source_path=source_path,
        project_root=request.project_root,
    )
    return plan.python_artifact.path


def _resolve_override_path(
    output_path: Path,
    *,
    project_root: Path | None,
    source_path: Path,
) -> Path:
    path = Path(output_path)
    if path.is_absolute():
        return path
    if project_root is not None:
        return Path(project_root) / path
    return source_path.parent / path


def _category_block(kind: BuilderKind) -> str:
    blocks: Mapping[BuilderKind, str] = {
        BuilderKind.BASIC_SIMULATION: _basic_simulation_block(),
        BuilderKind.SIMULATION_ENGINE: _simulation_engine_block(),
        BuilderKind.SWEEP_RUNNER: _sweep_runner_block(),
        BuilderKind.DOSING_DATASET: _dosing_dataset_block(),
        BuilderKind.STANDARD_STUDY: _standard_study_block(),
    }
    return blocks[kind]


def _basic_simulation_block() -> str:
    return '''def run_basic_simulation() -> Any:
    """Run a single basic simulation through SimulationManager."""

    from core.scenarios.engines.simulation_manager import SimJob, SimSpec, SimulationManager

    model = load_model()
    spec = SimSpec(
        t=build_time_grid(),
        A0=build_initial_state(),
        u=BUILDER_SPEC.get("inputs", {}).get("u", 0.0),
        method=BUILDER_SPEC.get("execution", {}).get("method", "odeint"),
    )
    job = SimJob(overrides=build_parameter_overrides(), tag=BUILDER_SPEC["name"])
    with SimulationManager(model, backend=BUILDER_SPEC.get("execution", {}).get("backend", "serial")) as manager:
        return manager.run([job], spec)


def main() -> Any:
    return run_basic_simulation()'''


def _simulation_engine_block() -> str:
    return '''def run_with_declared_engine() -> Any:
    """Run a single simulation through the declared engine manager."""

    from core.scenarios.engines.simulation_manager import SimJob, SimSpec, SimulationManager
    from core.scenarios.engines.simulation_manager_nl import SimJobNL, SimSpecNL, SimulationManagerNL

    execution = BUILDER_SPEC.get("execution", {})
    model = load_model()
    engine = execution.get("engine", "lin")
    if engine == "nl":
        spec = SimSpecNL(t=build_time_grid(), A0=build_initial_state(), u=BUILDER_SPEC.get("inputs", {}).get("u", 0.0))
        job = SimJobNL(overrides=build_parameter_overrides(), tag=BUILDER_SPEC["name"])
        with SimulationManagerNL(model, backend=execution.get("backend", "serial")) as manager:
            return manager.run([job], spec)

    spec = SimSpec(
        t=build_time_grid(),
        A0=build_initial_state(),
        u=BUILDER_SPEC.get("inputs", {}).get("u", 0.0),
        method=execution.get("method", "odeint"),
    )
    job = SimJob(overrides=build_parameter_overrides(), tag=BUILDER_SPEC["name"])
    with SimulationManager(model, backend=execution.get("backend", "serial")) as manager:
        return manager.run([job], spec)


def main() -> Any:
    return run_with_declared_engine()'''


def _sweep_runner_block() -> str:
    return '''def build_sweep_plan() -> Any:
    """Build a conservative grid/sequence sweep plan from BUILDER_SPEC."""

    from core.scenarios.sweeps import GridNode, SequenceNode, nest

    sweep = BUILDER_SPEC.get("sweep", {})
    if sweep.get("kind") == "grid":
        return nest(GridNode(str(sweep.get("name", "grid")), dict(sweep.get("values", {}))))
    values = sweep.get("values", [])
    return nest(SequenceNode(str(sweep.get("name", "sequence")), list(values), key=sweep.get("key")))


def run_sweep() -> Any:
    """Run generated cases through the existing runner facade."""

    from core.scenarios.engines.simulation_manager import SimSpec
    from core.scenarios.runners import RunnerSpec, run_plan

    execution = BUILDER_SPEC.get("execution", {})
    model = load_model()
    sim_spec = SimSpec(
        t=build_time_grid(),
        A0=build_initial_state(),
        u=BUILDER_SPEC.get("inputs", {}).get("u", 0.0),
        method=execution.get("method", "odeint"),
    )
    runner_spec = RunnerSpec(
        backend=execution.get("backend", "serial"),
        n_workers=int(execution.get("n_workers", 1)),
    )
    return run_plan(model, build_sweep_plan(), sim_spec, runner_spec, base_overrides=build_parameter_overrides())


def main() -> Any:
    return run_sweep()'''


def _dosing_dataset_block() -> str:
    return '''def build_dose_events() -> list[Any]:
    """Build DoseEvent objects from the optional inputs.events section."""

    from core.scenarios.dose_events import DoseEvent

    events = []
    for item in BUILDER_SPEC.get("inputs", {}).get("events", []):
        events.append(DoseEvent(**dict(item)))
    return events


def build_dataset(outcomes: Any) -> Any:
    """Create long-form datasets using existing dataset helpers."""

    from core.scenarios.datasets import VarSpec, outcomes_to_long_dataframe

    vars_ = [
        VarSpec(name=name, extractor=lambda _t, result, output=name: getattr(result, output))
        for name in BUILDER_SPEC.get("outputs", [])
    ]
    return outcomes_to_long_dataframe(outcomes, vars=vars_)


def main() -> Any:
    raise NotImplementedError(
        "Attach build_dose_events() to a runner or Study API workflow, then call build_dataset(outcomes)."
    )'''


def _standard_study_block() -> str:
    return '''def build_study_plan() -> Any:
    """Build a StudyPlan placeholder from the study section."""

    from core.scenarios.study_api import ExecutionPolicy, StudyPlan, cohort

    study = BUILDER_SPEC.get("study", {})
    execution = BUILDER_SPEC.get("execution", {})
    root = cohort(
        str(study.get("name", BUILDER_SPEC["name"])),
        overrides=build_parameter_overrides(),
        meta=dict(study.get("meta", {})),
    )
    return StudyPlan(
        levels=(root,),
        execution=ExecutionPolicy(group_by=execution.get("group_by", "auto")),
    )


def run_standard_study() -> Any:
    """Compile and run the generated Study API plan."""

    from core.scenarios.engines.simulation_manager import SimSpec
    from core.scenarios.runners import RunnerSpec
    from core.scenarios.study_api import run_study

    execution = BUILDER_SPEC.get("execution", {})
    model = load_model()
    sim_spec = SimSpec(
        t=build_time_grid(),
        A0=build_initial_state(),
        u=BUILDER_SPEC.get("inputs", {}).get("u", 0.0),
        method=execution.get("method", "odeint"),
    )
    runner_spec = RunnerSpec(
        backend=execution.get("backend", "serial"),
        n_workers=int(execution.get("n_workers", 1)),
    )
    return run_study(model, build_study_plan(), sim_spec, runner_spec)


def main() -> Any:
    return run_standard_study()'''


def _replace_plan_failure(
    plan: SimulationBuilderGenerationPlan,
    *,
    status: GeneratedSimulationBuilderArtifactStatus,
    diagnostic: WorkbenchDiagnostic,
) -> SimulationBuilderGenerationPlan:
    return SimulationBuilderGenerationPlan(
        source_path=plan.source_path,
        generated_path=plan.generated_path,
        builder_name=plan.builder_name,
        builder_kind=plan.builder_kind,
        output_status=status,
        overwrite_required=True,
        diagnostics=(diagnostic,),
        message=diagnostic.message,
        provenance=plan.provenance,
        script_preview=plan.script_preview,
    )


def _replace_provenance_dry_run(
    provenance: tuple[tuple[str, str], ...],
    *,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    values = dict(provenance)
    values["dry_run"] = str(dry_run).lower()
    return tuple((key, values[key]) for key, _value in provenance)


def _provenance(
    *,
    source_path: Path,
    generated_path: Path,
    spec: SimulationBuilderSpec,
    dry_run: bool,
) -> tuple[tuple[str, str], ...]:
    return (
        ("source_path", str(source_path)),
        ("generated_path", str(generated_path)),
        ("builder_name", spec.name),
        ("builder_kind", spec.kind.value),
        ("schema_version", spec.schema_version),
        ("tool", SIMULATION_BUILDER_GENERATION_SERVICE_NAME),
        ("dry_run", str(dry_run).lower()),
    )
