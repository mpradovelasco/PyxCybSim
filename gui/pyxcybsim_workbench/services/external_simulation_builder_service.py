"""Safe non-Qt services for external OM/FMU simulation-builder scripts."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..viewmodels.diagnostics import (
    DiagnosticStage,
    WorkbenchDiagnostic,
    diagnostic_from_exception,
)
from ..viewmodels.external_simulation_builder import (
    ExternalRequestPreview,
    ExternalRuntimeEvidenceStatus,
    ExternalSimulationBuilderGenerationPlan,
    ExternalSimulationBuilderGenerationRequest,
    ExternalSimulationBuilderGenerationResult,
    ExternalSimulationBuilderWidgetPlan,
    ExternalVariablePreview,
)
from ..viewmodels.simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
    SimulationBuilderGenerationActionStatus,
    SimulationBuilderGenerationFailureKind,
)
from .external_runtime_service import build_external_runtime_preflight_request
from .script_generation_service import plan_script_generation
from .simulation_builder_generation_service import classify_generated_simulation_builder_status
from .simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
    BuilderKind,
    SimulationBuilderSpec,
    builder_spec_from_json_text,
    builder_spec_to_json,
    builder_spec_to_mapping,
    is_external_builder_kind,
    is_simulation_builder_path,
)
from .simulation_builder_service import analyze_simulation_builder_file


EXTERNAL_SIMULATION_BUILDER_SERVICE_NAME = (
    "gui.pyxcybsim_workbench.services.external_simulation_builder_service"
)
DEFAULT_EXTERNAL_BUILDER_NAME = "external_demo_builder"
DEFAULT_EXTERNAL_BUILDER_DIR = Path("experiments") / "builders"


def draft_external_simulation_builder_source(
    kind: BuilderKind | str,
    *,
    name: str = DEFAULT_EXTERNAL_BUILDER_NAME,
    source_dir: str | Path = DEFAULT_EXTERNAL_BUILDER_DIR,
) -> str:
    """Return deterministic JSON text for a minimal external builder source."""

    builder_kind = BuilderKind(str(kind))
    if not is_external_builder_kind(builder_kind):
        raise ValueError(f"Expected an external builder kind, got {builder_kind.value!r}.")
    source_directory = Path(source_dir)
    source_path = source_directory / f"{name}.simulationbuilder.json"
    python_path = source_directory / f"{name}.py"
    data: dict[str, Any] = {
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "kind": builder_kind.value,
        "name": name,
        "source": {
            "artifact_role": "simulation_builder",
            "description": "Workbench external builder draft.",
        },
        "model": {},
        "time": {"start_time": 0.0, "stop_time": 24.0, "output_interval": 1.0},
        "parameters": {},
        "initial": {},
        "inputs": {},
        "outputs": ["x"],
        "execution": {
            "backend": "openmodelica-direct"
            if builder_kind is BuilderKind.EXTERNAL_OM
            else "fmpy",
            "evidence": ExternalRuntimeEvidenceStatus.FAKE_FIRST.value,
        },
        "datasets": [],
        "generation": {
            "python_path": str(python_path).replace("\\", "/"),
            "metadata": {"generator": "workbench"},
        },
        "metadata": {"source_path_hint": str(source_path).replace("\\", "/")},
    }
    if builder_kind is BuilderKind.EXTERNAL_OM:
        data["model"] = {
            "model_class": "Cybsim.Examples.TwoComp",
            "variables": [
                {"name": "x", "alias": "x", "unit": None, "role": "output", "required": True}
            ],
        }
    else:
        data["model"] = {
            "fmu_path": "models/two_comp.fmu",
            "variables": [
                {"name": "x", "alias": "x", "unit": None, "role": "output", "required": True}
            ],
        }

    spec, diagnostics = builder_spec_from_json_text(
        _json_text_from_mapping(data),
        source_name=str(source_path),
    )
    if diagnostics or spec is None:
        return _json_text_from_mapping(data)
    return builder_spec_to_json(spec)


def plan_external_simulation_builder_generation(
    request: ExternalSimulationBuilderGenerationRequest,
) -> ExternalSimulationBuilderGenerationResult:
    """Plan external request-oriented script generation without writing a file."""

    source_path = Path(request.path)
    preflight = _preflight_builder_source(source_path)
    if preflight is not None:
        return preflight

    analysis = analyze_simulation_builder_file(source_path)
    if not analysis.ok or analysis.spec is None:
        return _analysis_failure(source_path, analysis.diagnostics)

    spec = analysis.spec
    if not is_external_builder_kind(spec.kind):
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="External script generation supports only external_om and external_fmu builders.",
            stage=DiagnosticStage.CODEGEN,
            source_name=str(source_path),
        )
        return ExternalSimulationBuilderGenerationResult(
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
            message=f"Generated external builder script must be a .py file: {generated_path}.",
            stage=DiagnosticStage.CODEGEN,
            source_name=str(generated_path),
        )
        return ExternalSimulationBuilderGenerationResult(
            requested_path=source_path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.CODEGEN,
            message=diagnostic.message,
            diagnostics=(diagnostic,),
        )

    request_preview = build_external_request_preview(spec)
    output_status = classify_generated_simulation_builder_status(source_path, generated_path)
    overwrite_required = generated_path.exists() and not request.overwrite
    plan_status = (
        GeneratedSimulationBuilderArtifactStatus.OVERWRITE_REQUIRED
        if overwrite_required
        else output_status
    )
    message = (
        "Generated external builder script exists; explicit overwrite is required to write."
        if overwrite_required
        else "External request-oriented script generation planned; no file was written."
    )
    try:
        script_text = render_external_simulation_builder_script(
            spec,
            source_path=source_path,
            generated_path=generated_path,
            request_preview=request_preview,
        )
    except Exception as exc:  # pragma: no cover - defensive template boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.CODEGEN,
            source_name=str(source_path),
        )
        return ExternalSimulationBuilderGenerationResult(
            requested_path=source_path,
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.CODEGEN,
            message=str(exc),
            diagnostics=(diagnostic,),
        )

    plan = ExternalSimulationBuilderGenerationPlan(
        source_path=source_path,
        generated_path=generated_path,
        builder_name=spec.name,
        builder_kind=spec.kind.value,
        request_preview=request_preview,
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
    return ExternalSimulationBuilderGenerationResult(
        requested_path=source_path,
        status=SimulationBuilderGenerationActionStatus.PLANNED,
        plan=plan,
        message=message,
    )


def generate_external_simulation_builder_script(
    request: ExternalSimulationBuilderGenerationRequest,
) -> ExternalSimulationBuilderGenerationResult:
    """Write a generated external builder script only on explicit request."""

    planned = plan_external_simulation_builder_generation(request)
    if not planned.ok or planned.plan is None:
        return planned

    plan = planned.plan
    if plan.generated_path is None:
        return planned
    if plan.generated_path.exists() and not request.overwrite:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message="Generated external builder script exists; pass overwrite=True to replace it.",
            stage=DiagnosticStage.WRITE,
            source_name=str(plan.generated_path),
        )
        blocked_plan = _replace_plan_failure(
            plan,
            status=GeneratedSimulationBuilderArtifactStatus.OVERWRITE_REQUIRED,
            diagnostic=diagnostic,
        )
        return ExternalSimulationBuilderGenerationResult(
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
        return ExternalSimulationBuilderGenerationResult(
            requested_path=Path(request.path),
            status=SimulationBuilderGenerationActionStatus.FAILED,
            failure_kind=SimulationBuilderGenerationFailureKind.WRITE,
            message=str(exc),
            diagnostics=(diagnostic,),
            plan=plan,
        )

    written_plan = ExternalSimulationBuilderGenerationPlan(
        source_path=plan.source_path,
        generated_path=plan.generated_path,
        builder_name=plan.builder_name,
        builder_kind=plan.builder_kind,
        request_preview=plan.request_preview,
        output_status=classify_generated_simulation_builder_status(
            plan.source_path,
            plan.generated_path,
        ),
        overwrite_required=False,
        message="Generated external request-oriented script written.",
        provenance=_replace_provenance_dry_run(plan.provenance, dry_run=False),
        script_preview=plan.script_preview,
    )
    return ExternalSimulationBuilderGenerationResult(
        requested_path=Path(request.path),
        status=SimulationBuilderGenerationActionStatus.WRITTEN,
        plan=written_plan,
        message="Generated external request-oriented script written.",
    )


def build_external_request_preview(spec: SimulationBuilderSpec) -> ExternalRequestPreview:
    """Build a compact request preview from an external builder spec."""

    if spec.kind not in {BuilderKind.EXTERNAL_OM, BuilderKind.EXTERNAL_FMU}:
        raise ValueError(f"Expected an external builder spec, got {spec.kind.value!r}.")
    start_time, stop_time, output_interval, number_of_intervals, output_times = _time_preview(spec)
    variables = _variable_previews(spec)
    preflight = build_external_runtime_preflight_request()
    evidence = _evidence_status(spec.execution)
    if spec.kind is BuilderKind.EXTERNAL_OM:
        return ExternalRequestPreview(
            builder_kind=spec.kind.value,
            model_class=str(spec.model["model_class"]),
            start_time=start_time,
            stop_time=stop_time,
            output_interval=output_interval,
            number_of_intervals=number_of_intervals,
            output_times=output_times,
            variables=variables,
            parameter_overrides=spec.parameters,
            start_value_overrides=spec.initial,
            backend_options=_backend_options(spec.execution),
            evidence_status=evidence,
            preflight_command=preflight.command,
        )
    return ExternalRequestPreview(
        builder_kind=spec.kind.value,
        fmu_path=Path(str(spec.model["fmu_path"])),
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        output_times=output_times,
        variables=variables,
        parameter_overrides=spec.parameters,
        start_value_overrides=spec.initial,
        backend_options=_backend_options(spec.execution),
        evidence_status=evidence,
        preflight_command=preflight.command,
    )


def build_external_simulation_builder_widget_plan(
    *,
    kind: BuilderKind | str = BuilderKind.EXTERNAL_OM,
    name: str = DEFAULT_EXTERNAL_BUILDER_NAME,
    source_path: str | Path | None = None,
    project_root: str | Path | None = None,
    json_text: str | None = None,
    overwrite: bool = False,
) -> ExternalSimulationBuilderWidgetPlan:
    """Build an external-builder widget plan without constructing Qt widgets or writing files."""

    builder_kind = BuilderKind(str(kind))
    if not is_external_builder_kind(builder_kind):
        raise ValueError(f"Expected an external builder kind, got {builder_kind.value!r}.")

    active_source_path = None if source_path is None else Path(source_path)
    text = json_text
    if text is None and active_source_path is not None and active_source_path.exists():
        text = active_source_path.read_text(encoding="utf-8")
    if text is None:
        text = draft_external_simulation_builder_source(builder_kind, name=name)

    spec, diagnostics = builder_spec_from_json_text(
        text,
        source_name=None if active_source_path is None else str(active_source_path),
    )
    builder_name = name if spec is None else spec.name
    active_builder_kind = builder_kind
    generated_path = None
    generation_result = None
    request_preview = None
    status_label = "invalid" if diagnostics or spec is None else "draft"
    generation_available = False

    if spec is not None and is_external_builder_kind(spec.kind):
        active_builder_kind = spec.kind
        request_preview = build_external_request_preview(spec)
        if active_source_path is not None and active_source_path.exists():
            generation_result = plan_external_simulation_builder_generation(
                ExternalSimulationBuilderGenerationRequest(
                    path=active_source_path,
                    project_root=None if project_root is None else Path(project_root),
                    overwrite=overwrite,
                )
            )
            if generation_result.plan is not None:
                generated_path = generation_result.plan.generated_path
                status_label = generation_result.plan.output_status.value
            generation_available = generation_result.ok

    return ExternalSimulationBuilderWidgetPlan(
        builder_kind=active_builder_kind.value,
        builder_name=builder_name,
        source_path=active_source_path,
        generated_path=generated_path,
        json_text=text,
        request_preview=request_preview,
        diagnostics=diagnostics,
        generation_result=generation_result,
        generation_available=generation_available,
        overwrite=overwrite,
        status_label=status_label,
    )


def summarize_external_simulation_builder_generation_result(
    result: ExternalSimulationBuilderGenerationResult,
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
        if plan.request_preview is not None:
            items.append(("evidence_status", plan.request_preview.evidence_status.value))
    return tuple(items)


def render_external_simulation_builder_script(
    spec: SimulationBuilderSpec,
    *,
    source_path: Path,
    generated_path: Path,
    request_preview: ExternalRequestPreview | None = None,
) -> str:
    """Render a deterministic external-builder Python script."""

    preview = request_preview or build_external_request_preview(spec)
    mapping = builder_spec_to_mapping(spec)
    spec_json = json.dumps(mapping, indent=4, ensure_ascii=True, sort_keys=True)
    source_text = str(source_path)
    generated_text = str(generated_path)
    request_block = _om_request_block(preview) if spec.kind is BuilderKind.EXTERNAL_OM else _fmu_request_block(preview)
    return f'''# Generated by PyxCybSim Workbench.
# Source of truth: {source_text}
# Generated artifact: {generated_text}
# Edit the *.simulationbuilder.json source and regenerate this script.
# This script builds an external-runtime request; it does not execute OpenModelica or FMU runtimes.

from __future__ import annotations

from pathlib import Path
from typing import Any


BUILDER_SOURCE = Path({source_text!r})
GENERATED_ARTIFACT = Path({generated_text!r})
BUILDER_SPEC: dict[str, Any] = {spec_json}
PREFLIGHT_COMMAND: tuple[str, ...] = {tuple(preview.preflight_command)!r}
EVIDENCE_STATUS = {preview.evidence_status.value!r}


{request_block}


def planned_preflight_command() -> tuple[str, ...]:
    """Return the planned external-runtime preflight command without running it."""

    return PREFLIGHT_COMMAND


def main() -> Any:
    """Build and return the request object without executing a runtime."""

    return build_request()


if __name__ == "__main__":
    main()
'''


def _preflight_builder_source(
    path: Path,
) -> ExternalSimulationBuilderGenerationResult | None:
    if not is_simulation_builder_path(path):
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Expected a *.simulationbuilder.json source, got {path}.",
            stage=DiagnosticStage.PARSE,
            source_name=str(path),
        )
        return ExternalSimulationBuilderGenerationResult(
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
        return ExternalSimulationBuilderGenerationResult(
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
) -> ExternalSimulationBuilderGenerationResult:
    return ExternalSimulationBuilderGenerationResult(
        requested_path=path,
        status=SimulationBuilderGenerationActionStatus.FAILED,
        failure_kind=SimulationBuilderGenerationFailureKind.ANALYSIS,
        message="Simulation-builder analysis failed before external generation.",
        diagnostics=diagnostics,
        plan=ExternalSimulationBuilderGenerationPlan(
            source_path=path,
            generated_path=None,
            output_status=GeneratedSimulationBuilderArtifactStatus.UNKNOWN,
            diagnostics=diagnostics,
            message="Simulation-builder analysis failed before external generation.",
        ),
    )


def _planned_script_path(
    request: ExternalSimulationBuilderGenerationRequest,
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


def _time_preview(
    spec: SimulationBuilderSpec,
) -> tuple[float, float, float | None, int | None, tuple[float, ...] | None]:
    time = spec.time
    start = _number(time.get("start", time.get("start_time", 0.0)))
    stop = _number(time.get("end", time.get("stop", time.get("stop_time"))))
    output_times = time.get("times", time.get("output_times"))
    if _is_sequence(output_times):
        return start, stop, None, None, tuple(_number(item) for item in output_times)
    if "number_of_intervals" in time:
        return start, stop, None, int(time["number_of_intervals"]), None
    interval = time.get("dt", time.get("step", time.get("output_interval")))
    return start, stop, _number(interval), None, None


def _variable_previews(spec: SimulationBuilderSpec) -> tuple[ExternalVariablePreview, ...]:
    raw_variables = spec.model.get("variables")
    variables: list[ExternalVariablePreview] = []
    if _is_sequence(raw_variables):
        for item in raw_variables:
            if isinstance(item, Mapping):
                name = str(item.get("name", "")).strip()
                if not name:
                    continue
                variables.append(
                    ExternalVariablePreview(
                        name=name,
                        alias=_optional_text(item.get("alias")),
                        unit=_optional_text(item.get("unit")),
                        role=str(item.get("role", "output")),
                        required=bool(item.get("required", True)),
                    )
                )
            elif isinstance(item, str) and item.strip():
                variables.append(ExternalVariablePreview(name=item.strip(), alias=item.strip()))
    if variables:
        return tuple(variables)
    return tuple(ExternalVariablePreview(name=name, alias=name) for name in spec.outputs)


def _backend_options(execution: Mapping[str, Any]) -> dict[str, Any]:
    options = execution.get("backend_options", {})
    return dict(options) if isinstance(options, Mapping) else {}


def _evidence_status(execution: Mapping[str, Any]) -> ExternalRuntimeEvidenceStatus:
    raw = execution.get("evidence", ExternalRuntimeEvidenceStatus.FAKE_FIRST.value)
    normalized = str(raw).replace("-", "_")
    try:
        return ExternalRuntimeEvidenceStatus(normalized)
    except ValueError:
        return ExternalRuntimeEvidenceStatus.FAKE_FIRST


def _om_request_block(preview: ExternalRequestPreview) -> str:
    grid_args = _grid_argument_lines(preview, indent="        ")
    variable_dicts = [
        {
            "name": variable.name,
            "alias": variable.alias,
            "unit": variable.unit,
            "role": variable.role,
            "required": variable.required,
        }
        for variable in preview.variables
    ]
    return f'''def build_variables() -> tuple[Any, ...]:
    """Build OMVariableRequest objects from the external builder source."""

    from core.models_mo.om_runtime import OMVariableRequest

    raw_variables = {variable_dicts!r}
    return tuple(OMVariableRequest(**item) for item in raw_variables)


def build_request() -> Any:
    """Build an OMSimulationRequest without executing OpenModelica."""

    from core.models_mo.om_runtime import OMSimulationRequest

    return OMSimulationRequest(
        model_class={preview.model_class!r},
        variables=build_variables(),
        start_time={preview.start_time!r},
        stop_time={preview.stop_time!r},
{grid_args}
        parameter_overrides={dict(preview.parameter_overrides)!r},
        start_value_overrides={dict(preview.start_value_overrides)!r},
        simulation_options={dict(preview.backend_options)!r},
        require_class_exists=False,
        query_variable_metadata=False,
        metadata={{"source": "workbench_external_simulation_builder"}},
        label=BUILDER_SPEC["name"],
    )'''


def _fmu_request_block(preview: ExternalRequestPreview) -> str:
    grid_args = _grid_argument_lines(preview, indent="        ", include_number_of_intervals=False)
    return f'''def build_request() -> Any:
    """Build an FMUSimulationRequest without executing an FMU runtime."""

    from core.models_mo.fmu_runtime import FMUSimulationRequest

    return FMUSimulationRequest(
        fmu_path=Path({str(preview.fmu_path)!r}),
        start_time={preview.start_time!r},
        stop_time={preview.stop_time!r},
{grid_args}
        start_values={_merged_fmu_start_values(preview)!r},
        output_variables={preview.output_names!r},
        backend_options={dict(preview.backend_options)!r},
        label=BUILDER_SPEC["name"],
    )'''


def _grid_argument_lines(
    preview: ExternalRequestPreview,
    *,
    indent: str,
    include_number_of_intervals: bool = True,
) -> str:
    if preview.output_times is not None:
        return f"{indent}output_times={preview.output_times!r},"
    if include_number_of_intervals and preview.number_of_intervals is not None:
        return f"{indent}number_of_intervals={preview.number_of_intervals!r},"
    if preview.output_interval is not None:
        return f"{indent}output_interval={preview.output_interval!r},"
    return f"{indent}output_interval=None,"


def _merged_fmu_start_values(preview: ExternalRequestPreview) -> dict[str, Any]:
    values = dict(preview.parameter_overrides)
    values.update(dict(preview.start_value_overrides))
    return values


def _number(value: Any) -> float:
    if value is None:
        raise ValueError("A numeric value is required.")
    if isinstance(value, str):
        return float(value.strip().split()[0])
    return float(value)


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _is_sequence(value: object) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray)


def _replace_plan_failure(
    plan: ExternalSimulationBuilderGenerationPlan,
    *,
    status: GeneratedSimulationBuilderArtifactStatus,
    diagnostic: WorkbenchDiagnostic,
) -> ExternalSimulationBuilderGenerationPlan:
    return ExternalSimulationBuilderGenerationPlan(
        source_path=plan.source_path,
        generated_path=plan.generated_path,
        builder_name=plan.builder_name,
        builder_kind=plan.builder_kind,
        request_preview=plan.request_preview,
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
        ("tool", EXTERNAL_SIMULATION_BUILDER_SERVICE_NAME),
        ("dry_run", str(dry_run).lower()),
        ("runtime_execution", "false"),
    )


def _json_text_from_mapping(data: dict[str, object]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"
