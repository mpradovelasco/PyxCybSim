"""Guarded direct OpenModelica CombiTimeTable wrapper smoke.

This tutorial/demo proves the Phase 2B direct OM input-trajectory table path
against a tiny explicit Modelica wrapper:

``OMInputTrajectory -> modelica_text table -> wrapper String parameters ->
Modelica.Blocks.Sources.CombiTimeTable(tableOnFile=true) -> output y``.

It is optional and skip-friendly. Missing OpenModelica or OMPython resources are
reported as command-line skips so ordinary development and CI do not require a
real Modelica runtime.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
from math import isfinite
from pathlib import Path
from typing import Sequence

from core.models_mo.config import project_root
from core.models_mo.om_external_runner import (
    OMExternalCaseSpec,
    OMExternalExecutionPolicy,
    run_om_external_batch,
)
from core.models_mo.om_input_trajectories import OMInputTrajectory
from core.models_mo.om_runtime import OMDirectRuntimeBackend, OMVariableRequest
from core.models_mo.om_session import OMSessionConfig, OMSessionController
from core.models_mo.om_wrapper_registry import COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID


WRAPPER_PACKAGE_DIR = project_root() / "core" / "models_mo" / "wrappers" / "CombiTimeTableSmoke"
WRAPPER_PACKAGE_MO = WRAPPER_PACKAGE_DIR / "package.mo"
WRAPPER_MODEL_CLASS = "CombiTimeTableSmoke.TableSignal"
TRAJECTORY_ID = "u"
TABLE_NAME = "u_in"
FILE_PARAMETER_NAME = "inputFileName"
TABLE_PARAMETER_NAME = "inputTableName"
OUTPUT_ALIAS = "y"
START_TIME = 0.0
STOP_TIME = 4.0
NUMBER_OF_INTERVALS = 8
TIME_VALUES = (0.0, 1.0, 2.0, 3.0, 4.0)
CASE_VALUES: tuple[tuple[str, tuple[float, ...]], ...] = (
    ("table_low", (0.0, 1.0, 1.0, 0.5, 0.5)),
    ("table_high", (0.0, 2.0, 2.0, 1.0, 1.0)),
)
DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "generated_outputs"
    / "direct_om"
    / "direct_om_combitimetable_wrapper_demo"
)
DEMO_CLASSIFICATION = "real direct OM CombiTimeTable input trajectory smoke"
TUTORIAL_PATH = "explicit wrapper/table dynamic input"
ORIGINAL_MODELICA_CLASS = "none_standalone_wrapper_smoke"
REPORT_PATH_LABEL = "not_applicable_runtime_plot_only"


class DemoSkip(RuntimeError):
    """Raised when the optional real-runtime demo cannot run in this environment."""


@dataclass(frozen=True)
class CombiTimeTableCaseSummary:
    """Compact per-case trajectory and output summary."""

    case_id: str
    table_file: Path
    table_name: str
    n_points: int
    minimum: float
    maximum: float
    final: float


@dataclass(frozen=True)
class CombiTimeTableDemoSummary:
    """Result returned by a successful real direct OpenModelica wrapper smoke."""

    output_dir: Path
    plot_path: Path
    wrapper_package: Path
    wrapper_model: str
    table_name: str
    output_changed: bool
    case_summaries: tuple[CombiTimeTableCaseSummary, ...]
    number_of_intervals: int
    stop_time: float
    output_variable: str = OUTPUT_ALIAS
    classification: str = DEMO_CLASSIFICATION
    input_trajectory_consumption: bool = True


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _require_external_resources(wrapper_package: Path = WRAPPER_PACKAGE_MO) -> Path:
    if not _module_available("OMPython"):
        raise DemoSkip("OMPython is not importable in this environment.")

    package_mo = Path(wrapper_package).expanduser().resolve()
    if not package_mo.is_file():
        raise DemoSkip(f"CombiTimeTable wrapper package.mo was not found: {package_mo}")
    return package_mo


def _create_checked_controller(wrapper_package: Path) -> OMSessionController:
    try:
        controller = OMSessionController.create_real(config=OMSessionConfig(load_msl=True))
    except Exception as exc:
        raise DemoSkip(f"Could not start a real OpenModelica/OMPython session: {exc}") from exc

    try:
        msl_result = controller.load_modelica_standard_library()
        if not msl_result.ok:
            raise DemoSkip(
                "OpenModelica could not load the Modelica Standard Library: "
                + _command_result_brief(msl_result)
            )

        load_result = controller.load_file(wrapper_package)
        if not load_result.ok:
            raise DemoSkip(
                "OpenModelica could not load the CombiTimeTable wrapper package: "
                + _command_result_brief(load_result)
            )

        class_result = controller.class_exists(WRAPPER_MODEL_CLASS)
        if class_result.parsed_value is not True:
            raise DemoSkip(
                f"OpenModelica wrapper model class is not available: {WRAPPER_MODEL_CLASS}; "
                + _command_result_brief(class_result)
            )
        return controller
    except Exception:
        controller.close()
        raise


def _command_result_brief(result: object) -> str:
    diagnostics = getattr(result, "diagnostics", ())
    messages = [
        str(getattr(diagnostic, "message", diagnostic))
        for diagnostic in diagnostics
        if getattr(diagnostic, "severity", "error") == "error"
    ]
    raw = getattr(result, "raw_response", None)
    expression = getattr(result, "expression", None)
    pieces = []
    if expression:
        pieces.append(f"expression={expression!r}")
    if raw is not None:
        pieces.append(f"raw_response={raw!r}")
    if messages:
        pieces.append("diagnostics=" + "; ".join(messages))
    return ", ".join(pieces) or "no diagnostic details"


def build_cases(
    *,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build two explicit wrapper cases with different generated tables."""

    cases: list[OMExternalCaseSpec] = []
    variable = OMVariableRequest(
        name=OUTPUT_ALIAS,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "wrapper_model": WRAPPER_MODEL_CLASS,
            "source": "CombiTimeTable.y[1]",
        },
    )
    for case_id, values in CASE_VALUES:
        trajectory = OMInputTrajectory(
            trajectory_id=TRAJECTORY_ID,
            modelica_binding=FILE_PARAMETER_NAME,
            time_values=TIME_VALUES,
            values=values,
            table_name=TABLE_NAME,
            file_parameter_name=FILE_PARAMETER_NAME,
            table_name_parameter_name=TABLE_PARAMETER_NAME,
            time_unit="s",
            value_unit="1",
            unit_source="request",
            interpolation="piecewise_constant",
            extrapolation="hold",
            provenance={
                "demo": "direct_om_combitimetable_wrapper_demo",
                "wrapper_model": WRAPPER_MODEL_CLASS,
            },
        )
        cases.append(
            OMExternalCaseSpec(
                case_id=case_id,
                modelica_class=WRAPPER_MODEL_CLASS,
                variables=(variable,),
                start_time=START_TIME,
                stop_time=stop_time,
                number_of_intervals=number_of_intervals,
                time_unit="s",
                load_cybsim=False,
                require_class_exists=True,
                query_variable_metadata=False,
                use_modelica_default_units=False,
                label=case_id,
                input_trajectories=(trajectory,),
                input_trajectory_table_format="modelica_text",
                wrapper_spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
                metadata={
                    "demo": "direct_om_combitimetable_wrapper_demo",
                    "classification": DEMO_CLASSIFICATION,
                    "wrapper_model": WRAPPER_MODEL_CLASS,
                    "wrapper_spec_id": COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
                    "table_name": TABLE_NAME,
                },
                provenance={
                    "phase": "External Layer vNext Phase 2C",
                    "classification": DEMO_CLASSIFICATION,
                    "input_trajectory_consumption": True,
                    "table_file_consumption": True,
                    "binding_mode": "table_file_parameter",
                    "wrapper_spec_id": COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
                    "modelica_source_modified": False,
                },
            )
        )
    return tuple(cases)


def run_demo(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    wrapper_package: str | Path = WRAPPER_PACKAGE_MO,
) -> CombiTimeTableDemoSummary:
    """Run the optional real direct OM CombiTimeTable wrapper smoke."""

    package_mo = _require_external_resources(Path(wrapper_package).expanduser().resolve())
    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    working_root = output_root / "om_work"

    controller = _create_checked_controller(package_mo)
    backend = OMDirectRuntimeBackend(
        controller=controller,
        config=OMSessionConfig(load_msl=True),
    )
    try:
        batch_result = run_om_external_batch(
            build_cases(stop_time=stop_time, number_of_intervals=number_of_intervals),
            backend=backend,
            batch_id="direct_om_combitimetable_wrapper_demo",
            label="Direct OM CombiTimeTable wrapper demo",
            working_directory_root=working_root,
            execution_policy=OMExternalExecutionPolicy(fail_fast=False),
            metadata={
                "demo": "direct_om_combitimetable_wrapper_demo",
                "classification": DEMO_CLASSIFICATION,
            },
            provenance={
                "phase": "External Layer vNext Phase 2C",
                "classification": DEMO_CLASSIFICATION,
                "wrapper_package": str(package_mo),
                "wrapper_model": WRAPPER_MODEL_CLASS,
                "input_trajectory_consumption": True,
            },
        )
    finally:
        backend.close()

    if not batch_result.ok:
        raise RuntimeError(_batch_failure_summary(batch_result))

    trajectories = {
        outcome.provenance.get("case_id", outcome.model.name): outcome
        for outcome in batch_result.outcomes
    }
    if set(trajectories) != {case_id for case_id, _ in CASE_VALUES}:
        raise RuntimeError(f"Unexpected CombiTimeTable demo case ids: {sorted(trajectories)}")

    low_values = tuple(float(value) for value in trajectories["table_low"].values[OUTPUT_ALIAS])
    high_values = tuple(float(value) for value in trajectories["table_high"].values[OUTPUT_ALIAS])
    output_changed = _output_changed(low_values, high_values)
    if not output_changed:
        raise RuntimeError("CombiTimeTable wrapper output did not change between table cases.")

    plot_path = _plot_trajectories(output_root, trajectories)
    case_summaries = tuple(
        _case_summary(outcome)
        for _, outcome in sorted(trajectories.items())
    )
    return CombiTimeTableDemoSummary(
        output_dir=output_root,
        plot_path=plot_path,
        wrapper_package=package_mo,
        wrapper_model=WRAPPER_MODEL_CLASS,
        table_name=TABLE_NAME,
        output_changed=output_changed,
        case_summaries=case_summaries,
        number_of_intervals=number_of_intervals,
        stop_time=stop_time,
    )


def _output_changed(left: Sequence[float], right: Sequence[float]) -> bool:
    if len(left) != len(right) or not left:
        return False
    return any(abs(a - b) > 1e-12 for a, b in zip(left, right))


def _batch_failure_summary(batch_result: object) -> str:
    failures = getattr(batch_result, "failed_cases", ())
    pieces = ["Direct OM CombiTimeTable wrapper demo failed."]
    for failure in failures:
        details = []
        for diagnostic in getattr(failure, "diagnostics", ()):
            message = getattr(diagnostic, "message", diagnostic)
            details.append(str(message))
        pieces.append(
            f"case={getattr(failure, 'case_id', '<unknown>')}: "
            + ("; ".join(details) if details else "no diagnostic details")
        )
    diagnostics = getattr(batch_result, "diagnostics", ())
    for diagnostic in diagnostics:
        if getattr(diagnostic, "severity", "error") == "error":
            pieces.append(str(getattr(diagnostic, "message", diagnostic)))
    return "\n".join(pieces)


def _case_summary(outcome: object) -> CombiTimeTableCaseSummary:
    case_id = str(outcome.provenance.get("case_id", outcome.model.name))
    values = tuple(float(value) for value in outcome.values[OUTPUT_ALIAS])
    finite_values = [value for value in values if isfinite(value)]
    if not finite_values:
        raise RuntimeError(f"Case {case_id} produced no finite {OUTPUT_ALIAS} values.")
    table_files = (
        outcome.provenance.get("request_provenance", {})
        .get("input_trajectory_files", ())
    )
    table_file = Path(table_files[0]["path"]) if table_files else Path()
    table_name = str(table_files[0].get("table_name", TABLE_NAME)) if table_files else TABLE_NAME
    return CombiTimeTableCaseSummary(
        case_id=case_id,
        table_file=table_file,
        table_name=table_name,
        n_points=len(values),
        minimum=min(finite_values),
        maximum=max(finite_values),
        final=values[-1],
    )


def _plot_trajectories(output_root: Path, trajectories: dict[str, object]) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plot_path = output_root / "combitimetable_wrapper_y.png"
    fig, ax = plt.subplots(figsize=(7, 4))
    for case_id, outcome in sorted(trajectories.items()):
        ax.step(
            outcome.t,
            outcome.values[OUTPUT_ALIAS],
            where="post",
            label=case_id,
        )
    ax.set_xlabel("time [s]")
    ax.set_ylabel("y")
    ax.set_title("Direct OM CombiTimeTable wrapper smoke")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(plot_path, dpi=140)
    plt.close(fig)
    return plot_path


def _print_success(summary: CombiTimeTableDemoSummary) -> None:
    print("RESULT=PASSED")
    print(f"CLASSIFICATION={summary.classification}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={summary.wrapper_model}")
    print(f"WRAPPER_CLASS={summary.wrapper_model}")
    print(f"WRAPPER_SOURCE_PATH={summary.wrapper_package}")
    print(f"REPORT_PATH={REPORT_PATH_LABEL}")
    print("RUNTIME_EVIDENCE_STATUS=passed")
    print("INPUT_TRAJECTORY_CONSUMPTION=true")
    print(f"WRAPPER_PACKAGE={summary.wrapper_package}")
    print(f"WRAPPER_MODEL={summary.wrapper_model}")
    print("TABLE_FORMAT=modelica_text")
    print(f"TABLE_NAME={summary.table_name}")
    print(f"OUTPUT_VARIABLE={summary.output_variable}")
    print(f"OUTPUT_CHANGED={str(summary.output_changed).lower()}")
    print(f"START_TIME={START_TIME:g}")
    print(f"STOP_TIME={summary.stop_time:g}")
    print(f"NUMBER_OF_INTERVALS={summary.number_of_intervals}")
    print(f"PLOT_PATH={summary.plot_path}")
    for item in summary.case_summaries:
        print(
            "CASE "
            f"{item.case_id} "
            f"table_file={item.table_file} "
            f"table_name={item.table_name} "
            f"points={item.n_points} "
            f"min={item.minimum:.12g} "
            f"max={item.maximum:.12g} "
            f"final={item.final:.12g}"
        )


def _print_skip(reason: str) -> None:
    print("RESULT=SKIPPED")
    print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={WRAPPER_MODEL_CLASS}")
    print(f"WRAPPER_CLASS={WRAPPER_MODEL_CLASS}")
    print(f"WRAPPER_SOURCE_PATH={WRAPPER_PACKAGE_MO}")
    print(f"REPORT_PATH={REPORT_PATH_LABEL}")
    print("RUNTIME_EVIDENCE_STATUS=skipped")
    print("INPUT_TRAJECTORY_CONSUMPTION=not_proven")
    print(f"REASON={reason}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for runtime-owned OM files and the output plot.",
    )
    parser.add_argument(
        "--wrapper-package",
        default=str(WRAPPER_PACKAGE_MO),
        help="Path to CombiTimeTableSmoke/package.mo.",
    )
    parser.add_argument(
        "--number-of-intervals",
        type=int,
        default=NUMBER_OF_INTERVALS,
        help="Deterministic OM output grid interval count.",
    )
    args = parser.parse_args(argv)

    try:
        summary = run_demo(
            output_dir=args.output_dir,
            number_of_intervals=args.number_of_intervals,
            wrapper_package=args.wrapper_package,
        )
    except DemoSkip as exc:
        _print_skip(str(exc))
        return 0
    except Exception as exc:
        print("RESULT=FAILED")
        print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
        print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
        print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
        print(f"SIMULATED_MODELICA_CLASS={WRAPPER_MODEL_CLASS}")
        print(f"WRAPPER_CLASS={WRAPPER_MODEL_CLASS}")
        print(f"WRAPPER_SOURCE_PATH={WRAPPER_PACKAGE_MO}")
        print(f"REPORT_PATH={REPORT_PATH_LABEL}")
        print("RUNTIME_EVIDENCE_STATUS=failed")
        print("INPUT_TRAJECTORY_CONSUMPTION=failed")
        print(f"ERROR={exc}")
        return 1

    _print_success(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
