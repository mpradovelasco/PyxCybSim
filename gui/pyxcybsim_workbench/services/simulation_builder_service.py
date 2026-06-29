"""Non-Qt service wrappers for simulation-builder source analysis."""

from __future__ import annotations

from pathlib import Path

from .simulation_builder_schema import (
    SimulationBuilderSpec,
    builder_spec_from_json_text,
)
from ..viewmodels.simulation_builder import (
    SimulationBuilderAnalysis,
    SimulationBuilderSummary,
)
from ..viewmodels.diagnostics import DiagnosticStage, diagnostic_from_exception


def analyze_simulation_builder_file(path: str | Path) -> SimulationBuilderAnalysis:
    """Analyze a `*.simulationbuilder.json` source file without writing artifacts."""

    builder_path = Path(path)
    try:
        text = builder_path.read_text(encoding="utf-8")
    except Exception as exc:  # pragma: no cover - defensive filesystem boundary
        return SimulationBuilderAnalysis(
            source_name=str(builder_path),
            spec=None,
            summary=None,
            diagnostics=(diagnostic_from_exception(exc, stage=DiagnosticStage.INTERNAL),),
        )
    return analyze_simulation_builder_text(text, source_name=str(builder_path))


def analyze_simulation_builder_text(
    text: str,
    *,
    source_name: str | None = None,
) -> SimulationBuilderAnalysis:
    """Analyze builder JSON text without importing models or executing simulations."""

    spec, diagnostics = builder_spec_from_json_text(text, source_name=source_name)
    summary = summarize_simulation_builder_spec(spec) if spec is not None else None
    return SimulationBuilderAnalysis(
        source_name=source_name,
        spec=spec,
        summary=summary,
        diagnostics=diagnostics,
    )


def summarize_simulation_builder_spec(spec: SimulationBuilderSpec) -> SimulationBuilderSummary:
    """Return a compact source-level summary for future builder widgets."""

    return SimulationBuilderSummary(
        name=spec.name,
        builder_kind=spec.kind.value,
        schema_version=spec.schema_version,
        model_label=_model_label(spec),
        python_path=spec.generation.python_path,
        notebook_path=spec.generation.notebook_path,
        output_names=spec.outputs,
        dataset_count=len(spec.datasets),
    )


def _model_label(spec: SimulationBuilderSpec) -> str | None:
    model = spec.model
    module = model.get("module")
    factory = model.get("factory")
    if module and factory:
        return f"{module}:{factory}"
    for key in ("model_spec_path", "model_id", "model_class", "fmu_path"):
        value = model.get(key)
        if value:
            return str(value)
    return None
