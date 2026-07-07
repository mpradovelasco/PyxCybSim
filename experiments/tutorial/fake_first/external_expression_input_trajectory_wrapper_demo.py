"""Fake-first tutorial for external expression-input table wrapper binding.

The script demonstrates the Phase X5/X6 path:

``VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES -> validated/lowered external spec
-> deterministic modelica_text table -> explicit Direct OM wrapper request``.

It uses a fake Direct OM runner for the Phase W6 ``run_external_experiment_spec``
integration gate. It does not execute OpenModelica or generate Modelica source.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any, Sequence

from core.models_mo.config import project_root
from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_external_runner import (
    om_external_case_to_request,
)
from core.models_mo.om_runtime import OMSimulationRequest
from core.scenarios.experiment_specs import (
    BoundExternalInputTrajectoryOMCase,
    ExperimentSpecExternalExecutionError,
    MaterializedExternalInputTrajectory,
    bind_materialized_external_input_trajectory_tables_to_om_case,
    materialize_external_input_trajectory_tables,
    prepare_external_experiment,
    run_external_experiment_spec,
    validate_experiment_spec,
)
from core.scenarios.experiment_specs.parser import parse_experiment_spec


DEMO_NAME = "ExternalExpressionInputWrapperDemo"
CASE_ID = "external_expression_input_wrapper_demo"
DEMO_CLASSIFICATION = (
    "fake-first external expression input .experimentspec integration gate"
)
TUTORIAL_PATH = (
    ".experimentspec expression input -> table materialization -> "
    "explicit wrapper/table binding"
)
OUTPUT_VARIABLE = "y"
REPORT_PATH_LABEL = "not_applicable_no_runtime_report"
RUNTIME_SMOKE_NAME = "ExternalExpressionInputRuntimeSmoke"
RUNTIME_SMOKE_CASE_ID = "external_expression_input_runtime_smoke"
RUNTIME_SMOKE_CLASSIFICATION = (
    "optional real OM .experimentspec table-first runtime smoke"
)
RUNTIME_SMOKE_REPORT_FILENAME = (
    "w7_experimentspec_table_first_runtime_smoke_report.json"
)
RUNTIME_SMOKE_ABS_TOL = 1e-6
RUNTIME_SMOKE_REL_TOL = 1e-6
DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "generated_outputs"
    / "direct_om"
    / "external_expression_input_trajectory_wrapper_demo"
)

EXTERNAL_EXPRESSION_INPUT_SPEC = """\
EXPERIMENT: ExternalExpressionInputWrapperDemo
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 h
  stop_time = 24 h
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
unit = mg/h
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(time / 1 h))
"""

EXTERNAL_EXPRESSION_INPUT_RUNTIME_SMOKE_SPEC = """\
EXPERIMENT: ExternalExpressionInputRuntimeSmoke
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 s
  stop_time = 24 s
  number_of_intervals = 24
  time_unit = s

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
unit = mg/h
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(time / 1 s))
"""


@dataclass(frozen=True)
class MaterializedTrajectorySummary:
    """Compact, display-safe view of one materialized input trajectory."""

    target: str
    expression_source: str
    table_file: Path
    table_name: str
    source_time_unit: str
    table_time_unit: str
    value_unit: str
    sample_count: int
    first_sample: float
    last_sample: float


@dataclass(frozen=True)
class WrapperBindingSummary:
    """Compact view of the wrapper-bound Direct OM request."""

    wrapper_spec_id: str
    declared_modelica_class: str
    original_modelica_class: str | None
    simulated_modelica_class: str
    wrapper_class: str | None
    wrapper_source_path: str | None
    parameter_overrides: dict[str, Any]
    request_model_class: str
    request_backend: str


@dataclass(frozen=True)
class ExpressionInputWrapperDemoSummary:
    """Result returned by the fake-first tutorial path."""

    output_dir: Path
    validated: bool
    lowered_input_count: int
    materialized: tuple[MaterializedTrajectorySummary, ...]
    binding: WrapperBindingSummary
    automatic_runtime_blocked: bool
    automatic_runtime_error: str
    runner_integration_executed: bool
    fake_runner_seen_overrides: dict[str, Any]
    fake_runner_backend: str
    table_preview: tuple[str, ...]


def build_demo_spec_text() -> str:
    """Return the minimal external VERSION: 1.2 tutorial spec."""

    return EXTERNAL_EXPRESSION_INPUT_SPEC


def build_runtime_smoke_spec_text() -> str:
    """Return the VERSION: 1.2 W7 real-runtime smoke spec."""

    return EXTERNAL_EXPRESSION_INPUT_RUNTIME_SMOKE_SPEC


def prepare_demo(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    case_id: str = CASE_ID,
) -> ExpressionInputWrapperDemoSummary:
    """Materialize the tutorial input table and bind it to a wrapper request."""

    output_root = Path(output_dir).expanduser().resolve()
    table_dir = output_root / "tables"
    table_dir.mkdir(parents=True, exist_ok=True)

    spec_text = build_demo_spec_text()
    parsed = parse_experiment_spec(spec_text, source_name="external_expression_input_wrapper_demo")
    validation_report = validate_experiment_spec(parsed)
    if not validation_report.ok:
        messages = "; ".join(issue.message for issue in validation_report.errors)
        raise RuntimeError(f"Tutorial spec validation failed: {messages}")

    lowered = prepare_external_experiment(parsed)
    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=table_dir,
        case_id=case_id,
    )
    bound = bind_materialized_external_input_trajectory_tables_to_om_case(
        lowered,
        materialized,
        case_id=case_id,
    )
    request = om_external_case_to_request(bound.case)
    automatic_runtime_blocked = False
    automatic_runtime_error = ""
    runner_integration_executed = False
    try:
        runner_result = run_external_experiment_spec(
            spec_text,
            om_runner=_fake_om_runner,
            external_input_output_dir=output_root / "runner",
        )
        if runner_result.outcome is None:
            raise RuntimeError("W6 fake runner did not produce an outcome.")
        fake_outcome = runner_result.outcome
        runner_integration_executed = True
    except ExperimentSpecExternalExecutionError as exc:  # pragma: no cover - defensive
        automatic_runtime_blocked = True
        automatic_runtime_error = str(exc)

    return ExpressionInputWrapperDemoSummary(
        output_dir=output_root,
        validated=validation_report.ok,
        lowered_input_count=len(lowered.input_trajectories),
        materialized=tuple(_trajectory_summary(item) for item in materialized),
        binding=_binding_summary(bound, request),
        automatic_runtime_blocked=automatic_runtime_blocked,
        automatic_runtime_error=automatic_runtime_error,
        runner_integration_executed=runner_integration_executed,
        fake_runner_seen_overrides=dict(fake_outcome.provenance["seen_parameter_overrides"]),
        fake_runner_backend=fake_outcome.backend_name,
        table_preview=_table_preview(materialized),
    )


def run(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> ExpressionInputWrapperDemoSummary:
    """Stable notebook/tooling entry point for the fake-first tutorial."""

    return prepare_demo(output_dir=output_dir)


def run_runtime_smoke(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Any]:
    """Run the optional W7 real OpenModelica table-first smoke and write JSON."""

    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    report_path = output_root / RUNTIME_SMOKE_REPORT_FILENAME
    runtime_root = output_root / "w7_runtime"

    if not _module_available("OMPython"):
        report = _runtime_smoke_skip_report(
            output_root=output_root,
            runtime_root=runtime_root,
            report_path=report_path,
            reason="OMPython is not importable in this environment.",
        )
        return _write_runtime_smoke_report(report_path, report)

    package_mo = project_root() / "core" / "models_mo" / "wrappers" / "CombiTimeTableSmoke" / "package.mo"
    if not package_mo.is_file():
        report = _runtime_smoke_skip_report(
            output_root=output_root,
            runtime_root=runtime_root,
            report_path=report_path,
            reason=f"CombiTimeTableSmoke package.mo was not found: {package_mo}",
        )
        return _write_runtime_smoke_report(report_path, report)

    try:
        result = run_external_experiment_spec(
            build_runtime_smoke_spec_text(),
            source_name="external_expression_input_runtime_smoke",
            external_input_output_dir=runtime_root,
        )
        report = _runtime_smoke_report_from_result(
            result,
            output_root=output_root,
            runtime_root=runtime_root,
            report_path=report_path,
        )
    except Exception as exc:
        report = _runtime_smoke_failure_report(
            output_root=output_root,
            runtime_root=runtime_root,
            report_path=report_path,
            error=exc,
        )
    return _write_runtime_smoke_report(report_path, report)


def _fake_om_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
    variable = request.variables[0]
    output_name = variable.output_name
    return ExternalSimulationOutcome(
        t=request.output_times,
        values={output_name: tuple(float(index) for index, _ in enumerate(request.output_times))},
        variables=(
            ExternalVariableRef(
                external_name=variable.name,
                name=output_name,
                role=variable.role,
                unit=variable.unit,
                required=variable.required,
            ),
        ),
        model=ExternalModelRef(
            name=request.model_class,
            backend_family="openmodelica",
            source_model_name=request.model_class,
        ),
        backend_name="fake-om",
        provenance={
            "fake_first": True,
            "seen_model_class": request.model_class,
            "seen_parameter_overrides": dict(request.parameter_overrides),
            "seen_input_trajectories": list(request.metadata.get("input_trajectories", ())),
        },
    )


def _trajectory_summary(
    materialized: MaterializedExternalInputTrajectory,
) -> MaterializedTrajectorySummary:
    return MaterializedTrajectorySummary(
        target=materialized.target,
        expression_source=materialized.expression_source,
        table_file=materialized.table_file.path,
        table_name=materialized.table_file.table_name,
        source_time_unit=materialized.source_time_unit,
        table_time_unit=materialized.table_time_unit,
        value_unit=materialized.value_unit,
        sample_count=len(materialized.values),
        first_sample=materialized.values[0],
        last_sample=materialized.values[-1],
    )


def _binding_summary(
    bound: BoundExternalInputTrajectoryOMCase,
    request: OMSimulationRequest,
) -> WrapperBindingSummary:
    return WrapperBindingSummary(
        wrapper_spec_id=str(bound.metadata["wrapper_spec_id"]),
        declared_modelica_class=str(bound.metadata["declared_modelica_class"]),
        original_modelica_class=bound.metadata.get("original_modelica_class"),
        simulated_modelica_class=str(bound.metadata["simulated_modelica_class"]),
        wrapper_class=bound.metadata.get("wrapper_class"),
        wrapper_source_path=bound.metadata.get("wrapper_source_path"),
        parameter_overrides=dict(request.parameter_overrides),
        request_model_class=request.model_class,
        request_backend="direct_om_fake_request_inspection",
    )


def _table_preview(
    materialized: Sequence[MaterializedExternalInputTrajectory],
    *,
    max_lines: int = 6,
) -> tuple[str, ...]:
    if not materialized:
        return ()
    return tuple(
        materialized[0].table_file.path.read_text(encoding="utf-8").splitlines()[
            :max_lines
        ]
    )


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _runtime_smoke_report_base(
    *,
    status: str,
    output_root: Path,
    runtime_root: Path,
    report_path: Path,
) -> dict[str, Any]:
    return {
        "phase": "External Layer vNext Phase W7",
        "status": status,
        "classification": RUNTIME_SMOKE_CLASSIFICATION,
        "entry_point": "run_external_experiment_spec",
        "spec_name": RUNTIME_SMOKE_NAME,
        "case_id": RUNTIME_SMOKE_CASE_ID,
        "artifact_root": str(output_root),
        "runtime_artifact_root": str(runtime_root),
        "report_path": str(report_path),
        "declared_modelica_class": "CombiTimeTableSmoke.TableSignal",
        "simulated_modelica_class": "CombiTimeTableSmoke.TableSignal",
        "wrapper_spec_id": "combitimetable_smoke.table_signal",
        "wrapper_class": "CombiTimeTableSmoke.TableSignal",
        "output_variable": OUTPUT_VARIABLE,
        "abs_tolerance": RUNTIME_SMOKE_ABS_TOL,
        "rel_tolerance": RUNTIME_SMOKE_REL_TOL,
        "w6_x5_x6_path": {
            "integration_phase": "External Layer vNext Phase W6",
            "materialization_phase": "External Layer vNext Phase X5",
            "binding_phase": "External Layer vNext Phase X6",
            "execution_policy": "table_first_explicit_wrapper",
        },
        "generated_wrapper_auto_binding": False,
        "generated_modelica_source": False,
    }


def _runtime_smoke_skip_report(
    *,
    output_root: Path,
    runtime_root: Path,
    report_path: Path,
    reason: str,
) -> dict[str, Any]:
    report = _runtime_smoke_report_base(
        status="skipped",
        output_root=output_root,
        runtime_root=runtime_root,
        report_path=report_path,
    )
    report["skip_reason"] = reason
    return report


def _runtime_smoke_failure_report(
    *,
    output_root: Path,
    runtime_root: Path,
    report_path: Path,
    error: Exception,
) -> dict[str, Any]:
    report = _runtime_smoke_report_base(
        status="failed",
        output_root=output_root,
        runtime_root=runtime_root,
        report_path=report_path,
    )
    report["error"] = {
        "type": type(error).__name__,
        "message": str(error),
    }
    return report


def _runtime_smoke_report_from_result(
    result: Any,
    *,
    output_root: Path,
    runtime_root: Path,
    report_path: Path,
) -> dict[str, Any]:
    outcome = result.outcome
    if outcome is None:
        raise RuntimeError("W7 runtime smoke did not produce an outcome.")

    tables = tuple(result.provenance.get("external_input_trajectory_tables", ()))
    if len(tables) != 1:
        raise RuntimeError(f"W7 runtime smoke expected one materialized table, got {len(tables)}.")
    table_metadata = dict(tables[0])
    table_path = Path(str(table_metadata["path"]))
    table_samples = _read_modelica_text_table(table_path)

    runtime_times = tuple(float(value) for value in outcome.t)
    runtime_values = tuple(float(value) for value in outcome.values[OUTPUT_VARIABLE])
    expected_times = tuple(sample["time"] for sample in table_samples)
    expected_values = tuple(sample["value"] for sample in table_samples)
    expected_runtime_values = _piecewise_constant_expected_values(
        sample_times=expected_times,
        sample_values=expected_values,
        runtime_times=runtime_times,
    )
    comparison = _compare_runtime_values(
        expected_times=runtime_times,
        expected_values=expected_runtime_values,
        runtime_times=runtime_times,
        runtime_values=runtime_values,
    )
    status = "passed" if comparison["passed"] else "failed"
    request_provenance = dict(outcome.provenance.get("request_provenance", {}))
    modelica_wrapper = dict(request_provenance.get("modelica_wrapper", {}))
    report = _runtime_smoke_report_base(
        status=status,
        output_root=output_root,
        runtime_root=runtime_root,
        report_path=report_path,
    )
    report.update(
        {
            "artifact_paths": {
                "table_file": str(table_path),
                "runtime_directory": str(runtime_root / "runtime"),
                "result_file": outcome.provenance.get("result_file"),
            },
            "wrapper_metadata": {
                "declared_modelica_class": request_provenance.get(
                    "declared_modelica_class"
                ),
                "simulated_modelica_class": request_provenance.get(
                    "simulated_modelica_class"
                ),
                "wrapper_spec_id": request_provenance.get("wrapper_spec_id"),
                "wrapper_class": request_provenance.get("wrapper_class"),
                "wrapper_source_path": request_provenance.get(
                    "wrapper_source_path",
                    modelica_wrapper.get("wrapper_source_path"),
                ),
                "modelica_source_modified": request_provenance.get(
                    "modelica_source_modified"
                ),
            },
            "table_provenance": table_metadata,
            "parameter_overrides": dict(
                result.provenance.get(
                    "external_input_trajectory_parameter_overrides", {}
                )
            ),
            "openmodelica_version": outcome.provenance.get("openmodelica_version"),
            "runtime_diagnostics": _diagnostics_payload(outcome.diagnostics),
            "result_file_provenance": {
                "result_file": outcome.provenance.get("result_file"),
                "result_file_source": outcome.provenance.get("result_file_source"),
                "result_file_status": outcome.provenance.get("result_file_status"),
                "result_file_extraction_policy": outcome.provenance.get(
                    "result_file_extraction_policy"
                ),
            },
            "sampled_expected": {
                "times": list(expected_times),
                "values": list(expected_values),
                "source": "materialized X5 modelica_text table",
            },
            "runtime_expected": {
                "times": list(runtime_times),
                "values": list(expected_runtime_values),
                "source": (
                    "piecewise_constant hold projection of the X5 samples for "
                    "CombiTimeTable ConstantSegments"
                ),
            },
            "runtime_observed": {
                "times": list(runtime_times),
                "values": list(runtime_values),
                "source": "real Direct OM ExternalSimulationOutcome",
            },
            "comparison": comparison,
        }
    )
    return report


def _read_modelica_text_table(path: Path) -> tuple[dict[str, float], ...]:
    lines = path.read_text(encoding="utf-8").splitlines()
    samples: list[dict[str, float]] = []
    for line in lines[2:]:
        stripped = line.strip()
        if not stripped:
            continue
        pieces = stripped.split()
        if len(pieces) != 2:
            raise RuntimeError(f"Unexpected Modelica text table row in {path}: {line!r}")
        samples.append({"time": float(pieces[0]), "value": float(pieces[1])})
    if not samples:
        raise RuntimeError(f"Modelica text table has no samples: {path}")
    return tuple(samples)


def _piecewise_constant_expected_values(
    *,
    sample_times: Sequence[float],
    sample_values: Sequence[float],
    runtime_times: Sequence[float],
) -> tuple[float, ...]:
    if len(sample_times) != len(sample_values):
        raise RuntimeError("sample_times and sample_values must have the same length.")
    if not sample_values:
        raise RuntimeError("piecewise-constant expected values require samples.")

    values: list[float] = []
    sample_index = 0
    final_time = float(sample_times[-1])
    for runtime_time in runtime_times:
        if runtime_time >= final_time:
            values.append(float(sample_values[-1]))
            continue
        while (
            sample_index + 1 < len(sample_times)
            and sample_times[sample_index + 1] < runtime_time
        ):
            sample_index += 1
        values.append(float(sample_values[sample_index]))
    return tuple(values)


def _compare_runtime_values(
    *,
    expected_times: Sequence[float],
    expected_values: Sequence[float],
    runtime_times: Sequence[float],
    runtime_values: Sequence[float],
) -> dict[str, Any]:
    issues: list[str] = []
    if len(expected_values) != len(runtime_values):
        issues.append(
            "sample_count_mismatch: "
            f"expected {len(expected_values)}, got {len(runtime_values)}"
        )
    if len(expected_times) != len(runtime_times):
        issues.append(
            "time_count_mismatch: "
            f"expected {len(expected_times)}, got {len(runtime_times)}"
        )

    paired_values = tuple(zip(expected_values, runtime_values))
    paired_times = tuple(zip(expected_times, runtime_times))
    abs_errors = tuple(abs(actual - expected) for expected, actual in paired_values)
    rel_errors = tuple(
        abs_error / max(1.0, abs(expected))
        for abs_error, (expected, _actual) in zip(abs_errors, paired_values)
    )
    time_abs_errors = tuple(abs(actual - expected) for expected, actual in paired_times)

    for index, (expected, actual) in enumerate(paired_values):
        tolerance = RUNTIME_SMOKE_ABS_TOL + RUNTIME_SMOKE_REL_TOL * abs(expected)
        if not (isfinite(expected) and isfinite(actual)):
            issues.append(f"non_finite_value_at_index_{index}")
        elif abs(actual - expected) > tolerance:
            issues.append(
                f"value_mismatch_at_index_{index}: "
                f"expected {expected:.17g}, got {actual:.17g}, tol {tolerance:.17g}"
            )

    for index, (expected, actual) in enumerate(paired_times):
        if abs(actual - expected) > RUNTIME_SMOKE_ABS_TOL:
            issues.append(
                f"time_mismatch_at_index_{index}: "
                f"expected {expected:.17g}, got {actual:.17g}"
            )

    return {
        "passed": not issues,
        "issues": issues,
        "sample_count": len(runtime_values),
        "expected_sample_count": len(expected_values),
        "max_abs_error": max(abs_errors) if abs_errors else None,
        "max_rel_error": max(rel_errors) if rel_errors else None,
        "max_time_abs_error": max(time_abs_errors) if time_abs_errors else None,
    }


def _diagnostics_payload(diagnostics: Sequence[Any]) -> list[dict[str, Any]]:
    payload: list[dict[str, Any]] = []
    for diagnostic in diagnostics:
        payload.append(
            {
                "message": getattr(diagnostic, "message", str(diagnostic)),
                "severity": getattr(diagnostic, "severity", None),
                "backend": getattr(diagnostic, "backend", None),
                "source": getattr(diagnostic, "source", None),
                "exception_type": getattr(diagnostic, "exception_type", None),
                "exception_message": getattr(diagnostic, "exception_message", None),
            }
        )
    return payload


def _write_runtime_smoke_report(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def _print_summary(summary: ExpressionInputWrapperDemoSummary) -> None:
    print("External expression-input trajectory wrapper tutorial")
    print("RESULT=PASSED")
    print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"OUTPUT_VARIABLE={OUTPUT_VARIABLE}")
    print(f"REPORT_PATH={REPORT_PATH_LABEL}")
    print("RUNTIME_EVIDENCE_STATUS=not_applicable_fake_first")
    print(f"OUTPUT_DIR={summary.output_dir}")
    print(f"VALIDATED={str(summary.validated).lower()}")
    print(f"LOWERED_INPUTS={summary.lowered_input_count}")
    print(f"FAKE_RUNNER_BACKEND={summary.fake_runner_backend}")
    print(f"AUTOMATIC_RUNTIME_BLOCKED={str(summary.automatic_runtime_blocked).lower()}")
    print(f"AUTOMATIC_RUNTIME_ERROR={summary.automatic_runtime_error}")
    print(
        "RUN_EXTERNAL_EXPERIMENT_SPEC_W6_EXECUTED="
        f"{str(summary.runner_integration_executed).lower()}"
    )
    binding = summary.binding
    print(f"WRAPPER_SPEC_ID={binding.wrapper_spec_id}")
    print(f"DECLARED_MODELICA_CLASS={binding.declared_modelica_class}")
    print(f"ORIGINAL_MODELICA_CLASS={binding.original_modelica_class}")
    print(f"SIMULATED_MODELICA_CLASS={binding.simulated_modelica_class}")
    print(f"WRAPPER_CLASS={binding.wrapper_class}")
    print(f"WRAPPER_SOURCE_PATH={binding.wrapper_source_path}")
    print(f"REQUEST_MODEL_CLASS={binding.request_model_class}")
    for key, value in sorted(binding.parameter_overrides.items()):
        print(f"PARAMETER_OVERRIDE {key}={value}")
    for item in summary.materialized:
        print(
            "MATERIALIZED "
            f"target={item.target} "
            f"table_file={item.table_file} "
            f"table_name={item.table_name} "
            f"samples={item.sample_count} "
            f"source_time_unit={item.source_time_unit} "
            f"table_time_unit={item.table_time_unit} "
            f"value_unit={item.value_unit} "
            f"first={item.first_sample:.12g} "
            f"last={item.last_sample:.12g}"
        )
    print("TABLE_PREVIEW_START")
    for line in summary.table_preview:
        print(line)
    print("TABLE_PREVIEW_END")


def _print_runtime_smoke_report(report: dict[str, Any]) -> None:
    status = str(report["status"])
    print("External expression-input trajectory wrapper W7 runtime smoke")
    print(f"RESULT={status.upper()}")
    print(f"CLASSIFICATION={RUNTIME_SMOKE_CLASSIFICATION}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"OUTPUT_VARIABLE={OUTPUT_VARIABLE}")
    print(f"REPORT_PATH={report['report_path']}")
    print(f"RUNTIME_EVIDENCE_STATUS={status}")
    print("RUN_EXTERNAL_EXPERIMENT_SPEC_W6_EXECUTED=true" if status != "skipped" else "RUN_EXTERNAL_EXPERIMENT_SPEC_W6_EXECUTED=false")
    print("MATERIALIZATION_PHASE=External Layer vNext Phase X5")
    print("BINDING_PHASE=External Layer vNext Phase X6")
    print("INTEGRATION_PHASE=External Layer vNext Phase W6")
    print(f"WRAPPER_SPEC_ID={report['wrapper_spec_id']}")
    print(f"SIMULATED_MODELICA_CLASS={report['simulated_modelica_class']}")
    print(f"WRAPPER_CLASS={report['wrapper_class']}")
    if status == "skipped":
        print(f"REASON={report.get('skip_reason', '')}")
    elif status == "failed":
        comparison = report.get("comparison", {})
        print(f"ERROR={report.get('error', {}).get('message', comparison.get('issues', ''))}")
    else:
        comparison = report["comparison"]
        print(f"OPENMODELICA_VERSION={report.get('openmodelica_version')}")
        print(f"MAX_ABS_ERROR={comparison['max_abs_error']:.12g}")
        print(f"MAX_REL_ERROR={comparison['max_rel_error']:.12g}")
        print(f"SAMPLE_COUNT={comparison['sample_count']}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated tutorial table artifacts.",
    )
    parser.add_argument(
        "--runtime-smoke",
        action="store_true",
        help="Run the optional W7 real OpenModelica table-first runtime smoke.",
    )
    args = parser.parse_args(argv)

    if args.runtime_smoke:
        report = run_runtime_smoke(output_dir=args.output_dir)
        _print_runtime_smoke_report(report)
        return 0 if report["status"] in {"passed", "skipped"} else 1

    summary = prepare_demo(output_dir=args.output_dir)
    _print_summary(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
