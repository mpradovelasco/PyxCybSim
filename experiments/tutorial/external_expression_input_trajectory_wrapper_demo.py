"""Fake-first tutorial for external expression-input table wrapper binding.

The script demonstrates the Phase X5/X6 path:

``VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES -> validated/lowered external spec
-> deterministic modelica_text table -> explicit Direct OM wrapper request``.

It uses a fake Direct OM runner for the Phase W6 ``run_external_experiment_spec``
integration gate. It does not execute OpenModelica or generate Modelica source.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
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
DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "sim_output"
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated tutorial table artifacts.",
    )
    args = parser.parse_args(argv)

    summary = prepare_demo(output_dir=args.output_dir)
    _print_summary(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
