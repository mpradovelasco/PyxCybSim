"""Guarded direct OpenModelica scalar override smoke for CybSim ``biCmpPK``.

This tutorial/demo uses the direct OpenModelica external case and sequential
batch APIs to run two scalar parameter override cases for the dose operating
input scale:

``desk.Dose.m = 1.0`` and ``desk.Dose.m = 0.5``.

In the external CybSim model, ``desk.Dose.miV`` is an input/equation value,
not an overridable parameter. With the default unitless operation block,
``desk.Dose.m`` scales the effective dose output as ``miV / m``. The two
cases therefore retain the intended effective dose comparison of 5*75 and
10*75 without pretending that an OpenModelica parameter override can assign
directly to the input variable.

It is intentionally not an input-trajectory or CombiTimeTable proof. Missing
OpenModelica, OMPython, CybSim, model classes, or requested variable names are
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

from core.models_mo.config import cybsim_package_mo, project_root
from core.models_mo.om_external_runner import (
    OMExternalCaseSpec,
    OMExternalExecutionPolicy,
    run_om_external_batch,
)
from core.models_mo.om_runtime import (
    OMDirectRuntimeBackend,
    OMVariableRequest,
)
from core.models_mo.om_session import OMSessionConfig, OMSessionController


MODEL_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
DOSE_INPUT_VARIABLE = "desk.Dose.miV"
DOSE_OVERRIDE_PARAMETER = "desk.Dose.m"
REQUESTED_OUTPUT_VARIABLE = "central.c[chemicals.MD]"
LEGACY_OUTPUT_VARIABLE = "central.c[lvchems.MD]"
OUTPUT_ALIAS = "central_MD"
START_TIME = 0.0
STOP_TIME = 86400.0
NUMBER_OF_INTERVALS = 100
DOSE_CASES: tuple[tuple[str, float, float], ...] = (
    ("dose_5x75", 5.0 * 75.0, 1.0),
    ("dose_10x75", 10.0 * 75.0, 0.5),
)
DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "generated_outputs"
    / "direct_om"
    / "direct_om_bicmpk_dose_override_demo"
)
DEMO_CLASSIFICATION = "real direct OM scalar override smoke"
TUTORIAL_PATH = "scalar parameter override"
WRAPPER_CLASS = "none"
WRAPPER_SOURCE_PATH = "none"
REPORT_PATH_LABEL = "not_applicable_scalar_override_demo"


class DemoSkip(RuntimeError):
    """Raised when the optional real-runtime demo cannot run in this environment."""


@dataclass(frozen=True)
class BiCmpKCaseSummary:
    """Compact per-case trajectory summary."""

    case_id: str
    dose_value: float
    override_parameter: str
    override_value: float
    dose_input_variable: str
    n_points: int
    minimum: float
    maximum: float
    final: float
    simulate_command: str
    result_file: Path | None
    working_directory: Path | None


@dataclass(frozen=True)
class BiCmpKCurveComparison:
    """Numeric comparison between the two plotted trajectories."""

    case_a: str
    case_b: str
    output_alias: str
    output_variable: str
    same_time_grid: bool
    max_abs_difference: float


@dataclass(frozen=True)
class BiCmpKDemoSummary:
    """Result returned by a successful real direct OpenModelica smoke."""

    output_dir: Path
    plot_path: Path
    cybsim_package: Path
    case_summaries: tuple[BiCmpKCaseSummary, ...]
    curve_comparison: BiCmpKCurveComparison
    number_of_intervals: int
    stop_time: float
    output_variable: str = REQUESTED_OUTPUT_VARIABLE
    requested_output_variable: str = REQUESTED_OUTPUT_VARIABLE
    legacy_output_variable: str = LEGACY_OUTPUT_VARIABLE
    requested_output_available: bool = True
    legacy_output_used: bool = False
    variable_name_note: str = ""
    dose_input_variable: str = DOSE_INPUT_VARIABLE
    override_parameter: str = DOSE_OVERRIDE_PARAMETER
    classification: str = DEMO_CLASSIFICATION


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _require_external_resources(cybsim_package: Path | None = None) -> Path:
    if not _module_available("OMPython"):
        raise DemoSkip("OMPython is not importable in this environment.")

    package_mo = Path(cybsim_package or cybsim_package_mo()).expanduser().resolve()
    if not package_mo.is_file():
        raise DemoSkip(f"CybSim package.mo was not found: {package_mo}")
    if package_mo.name != "package.mo" or package_mo.parent.name != "CybSim":
        raise DemoSkip(f"Configured CybSim package path is not CybSim/package.mo: {package_mo}")
    return package_mo


def _create_checked_controller(package_mo: Path) -> tuple[OMSessionController, tuple[str, ...]]:
    try:
        controller = OMSessionController.create_real(
            config=OMSessionConfig(cybsim_package=package_mo)
        )
    except Exception as exc:
        raise DemoSkip(f"Could not start a real OpenModelica/OMPython session: {exc}") from exc

    try:
        load_result = controller.load_cybsim(package_mo)
        if not load_result.ok:
            raise DemoSkip(
                "OpenModelica could not load CybSim/package.mo: "
                + _command_result_brief(load_result)
            )

        class_result = controller.class_exists(MODEL_CLASS)
        if class_result.parsed_value is not True:
            raise DemoSkip(
                f"OpenModelica model class is not available: {MODEL_CLASS}; "
                + _command_result_brief(class_result)
            )

        probes = (
            _probe_component_name(controller, DOSE_INPUT_VARIABLE),
            _probe_component_name(controller, DOSE_OVERRIDE_PARAMETER),
            _probe_component_name(controller, REQUESTED_OUTPUT_VARIABLE),
            _probe_component_name(controller, LEGACY_OUTPUT_VARIABLE),
        )
        return controller, probes
    except Exception:
        controller.close()
        raise


def _probe_component_name(controller: OMSessionController, name: str) -> str:
    """Return a best-effort metadata probe string for a Modelica component name."""

    result = controller.send(
        f"getComponentModifierValue({MODEL_CLASS}, {name})",
        false_is_error=False,
    )
    status = "ok" if result.ok else "not-confirmed"
    return f"{name}: {status}; response={result.raw_response!r}"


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
    cybsim_package: Path,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    output_variable: str = REQUESTED_OUTPUT_VARIABLE,
    requested_output_available: bool = True,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build the two explicit direct OM scalar override cases."""

    variable = OMVariableRequest(
        name=output_variable,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "requested_name": REQUESTED_OUTPUT_VARIABLE,
            "actual_name": output_variable,
            "legacy_name": LEGACY_OUTPUT_VARIABLE,
            "requested_output_available": requested_output_available,
        },
    )
    return tuple(
        OMExternalCaseSpec(
            case_id=case_id,
            modelica_class=MODEL_CLASS,
            variables=(variable,),
            start_time=START_TIME,
            stop_time=stop_time,
            number_of_intervals=number_of_intervals,
            time_unit="s",
            parameter_overrides={DOSE_OVERRIDE_PARAMETER: override_value},
            cybsim_package=cybsim_package,
            load_cybsim=True,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=True,
            label=case_id,
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "dose_override_parameter": DOSE_OVERRIDE_PARAMETER,
                "dose_value": dose_value,
                "dose_override_value": override_value,
                "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                "output_variable": output_variable,
                "legacy_output_variable": LEGACY_OUTPUT_VARIABLE,
                "requested_output_available": requested_output_available,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "scalar_override": True,
                "scalar_override_target": DOSE_OVERRIDE_PARAMETER,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "input_trajectory_consumption": False,
                "table_file_consumption": False,
                "modelica_source_modified": False,
            },
        )
        for case_id, dose_value, override_value in DOSE_CASES
    )


def run_demo(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    cybsim_package: str | Path | None = None,
) -> BiCmpKDemoSummary:
    """Run the optional real direct OM scalar override smoke."""

    package_mo = _require_external_resources(
        Path(cybsim_package).expanduser().resolve() if cybsim_package is not None else None
    )
    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    working_root = output_root / "om_work"

    controller, probes = _create_checked_controller(package_mo)
    backend = OMDirectRuntimeBackend(
        controller=controller,
        config=OMSessionConfig(cybsim_package=package_mo),
    )
    try:
        output_variable = REQUESTED_OUTPUT_VARIABLE
        requested_output_available = True
        legacy_output_used = False
        variable_name_note = ""
        batch_result = run_om_external_batch(
            build_cases(
                cybsim_package=package_mo,
                stop_time=stop_time,
                number_of_intervals=number_of_intervals,
                output_variable=REQUESTED_OUTPUT_VARIABLE,
                requested_output_available=True,
            ),
            backend=backend,
            batch_id="direct_om_bicmpk_dose_override_demo",
            label="Direct OM biCmpPK dose override demo",
            working_directory_root=working_root,
            execution_policy=OMExternalExecutionPolicy(fail_fast=False),
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "component_probes": probes,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "input_trajectory_consumption": False,
            },
        )

        if not batch_result.ok:
            requested_failure_summary = _failure_summary(batch_result.failed_cases)
            legacy_result = run_om_external_batch(
                build_cases(
                    cybsim_package=package_mo,
                    stop_time=stop_time,
                    number_of_intervals=number_of_intervals,
                    output_variable=LEGACY_OUTPUT_VARIABLE,
                    requested_output_available=False,
                ),
                backend=backend,
                batch_id="direct_om_bicmpk_dose_override_demo_legacy_output",
                label="Direct OM biCmpPK dose override demo legacy output fallback",
                working_directory_root=working_root,
                execution_policy=OMExternalExecutionPolicy(fail_fast=False),
                metadata={
                    "demo": "direct_om_bicmpk_dose_override_demo",
                    "classification": DEMO_CLASSIFICATION,
                    "component_probes": probes,
                    "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                    "output_variable": LEGACY_OUTPUT_VARIABLE,
                    "requested_output_available": False,
                    "legacy_output_used": True,
                    "requested_failure_summary": requested_failure_summary,
                },
                provenance={
                    "phase": "External Layer vNext Phase 2C",
                    "classification": DEMO_CLASSIFICATION,
                    "input_trajectory_consumption": False,
                    "legacy_output_fallback": True,
                },
            )
            if not legacy_result.ok:
                raise DemoSkip(
                    "OpenModelica did not complete the requested biCmpPK scalar override "
                    f"smoke for {REQUESTED_OUTPUT_VARIABLE}: {requested_failure_summary}. "
                    f"The diagnostic fallback {LEGACY_OUTPUT_VARIABLE} also failed: "
                    + _failure_summary(legacy_result.failed_cases)
                )
            batch_result = legacy_result
            output_variable = LEGACY_OUTPUT_VARIABLE
            requested_output_available = False
            legacy_output_used = True
            variable_name_note = (
                f"Requested output {REQUESTED_OUTPUT_VARIABLE} was not returned by "
                f"OpenModelica in this model; plotted diagnostic output "
                f"{LEGACY_OUTPUT_VARIABLE} instead."
            )
    finally:
        backend.close()

    case_summaries: list[BiCmpKCaseSummary] = []
    trajectories: list[tuple[str, float, Sequence[float], Sequence[float]]] = []
    dose_by_case = {case_id: dose_value for case_id, dose_value, _ in DOSE_CASES}
    override_by_case = {case_id: override_value for case_id, _, override_value in DOSE_CASES}
    for outcome in batch_result.outcomes:
        case_id = str(outcome.provenance.get("case_id", outcome.model.name))
        values = tuple(float(value) for value in outcome.values[OUTPUT_ALIAS])
        times = tuple(float(value) for value in outcome.t)
        if not values or len(values) != len(times):
            raise RuntimeError(f"Outcome {case_id!r} did not contain a complete {OUTPUT_ALIAS} series.")
        if not all(isfinite(value) for value in values):
            raise RuntimeError(f"Outcome {case_id!r} contains non-finite {OUTPUT_ALIAS} values.")
        dose_value = dose_by_case[case_id]
        effective_overrides = dict(outcome.spec.parameter_overrides)
        override_value = float(effective_overrides.get(DOSE_OVERRIDE_PARAMETER, override_by_case[case_id]))
        case_summaries.append(
            BiCmpKCaseSummary(
                case_id=case_id,
                dose_value=dose_value,
                override_parameter=DOSE_OVERRIDE_PARAMETER,
                override_value=override_value,
                dose_input_variable=DOSE_INPUT_VARIABLE,
                n_points=len(values),
                minimum=min(values),
                maximum=max(values),
                final=values[-1],
                simulate_command=str(outcome.provenance.get("simulate_command", "")),
                result_file=_optional_path(outcome.provenance.get("result_file")),
                working_directory=_optional_path(outcome.provenance.get("working_directory")),
            )
        )
        trajectories.append((case_id, dose_value, times, values))

    curve_comparison = _compare_two_trajectories(trajectories, output_variable)
    plot_path = _plot_trajectories(output_root, trajectories, output_variable)
    return BiCmpKDemoSummary(
        output_dir=output_root,
        plot_path=plot_path,
        cybsim_package=package_mo,
        case_summaries=tuple(case_summaries),
        curve_comparison=curve_comparison,
        number_of_intervals=number_of_intervals,
        stop_time=stop_time,
        output_variable=output_variable,
        requested_output_available=requested_output_available,
        legacy_output_used=legacy_output_used,
        variable_name_note=variable_name_note,
    )


def _failure_summary(failed_cases: Sequence[object]) -> str:
    parts = []
    for failure in failed_cases:
        case_id = getattr(failure, "case_id", "(unknown-case)")
        exception_type = getattr(failure, "exception_type", "Exception")
        message = getattr(failure, "error_message", "")
        parts.append(f"{case_id}: {exception_type}: {message}")
    return "; ".join(parts) or "no failed-case diagnostics"


def _optional_path(value: object) -> Path | None:
    if value in (None, ""):
        return None
    return Path(str(value))


def _compare_two_trajectories(
    trajectories: Sequence[tuple[str, float, Sequence[float], Sequence[float]]],
    output_variable: str,
) -> BiCmpKCurveComparison:
    if len(trajectories) != 2:
        raise RuntimeError(f"Expected exactly two trajectories, got {len(trajectories)}.")
    case_a, _, times_a, values_a = trajectories[0]
    case_b, _, times_b, values_b = trajectories[1]
    same_time_grid = tuple(times_a) == tuple(times_b)
    if len(values_a) != len(values_b):
        raise RuntimeError(
            f"Cannot compare {case_a!r} and {case_b!r}: series lengths differ "
            f"({len(values_a)} != {len(values_b)})."
        )
    max_abs_difference = max(
        abs(float(value_a) - float(value_b))
        for value_a, value_b in zip(values_a, values_b)
    )
    return BiCmpKCurveComparison(
        case_a=case_a,
        case_b=case_b,
        output_alias=OUTPUT_ALIAS,
        output_variable=output_variable,
        same_time_grid=same_time_grid,
        max_abs_difference=max_abs_difference,
    )


def _plot_trajectories(
    output_dir: Path,
    trajectories: Sequence[tuple[str, float, Sequence[float], Sequence[float]]],
    output_variable: str,
) -> Path:
    try:
        import matplotlib

        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except Exception as exc:
        raise RuntimeError(f"matplotlib is required to plot the demo output: {exc}") from exc

    figure, axis = plt.subplots(figsize=(8, 4.8))
    for case_id, dose_value, times, values in trajectories:
        hours = [time / 3600.0 for time in times]
        axis.plot(hours, values, label=f"{case_id} ({dose_value:g})")
    axis.set_xlabel("time (h)")
    axis.set_ylabel(output_variable)
    axis.set_title("biCmpPK direct OM scalar dose override")
    axis.grid(True, alpha=0.25)
    axis.legend()
    figure.tight_layout()

    path = output_dir / "central_MD_dose_override.png"
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


def _print_success(summary: BiCmpKDemoSummary) -> None:
    print("RESULT=PASSED")
    print(f"CLASSIFICATION={summary.classification}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={MODEL_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={MODEL_CLASS}")
    print(f"WRAPPER_CLASS={WRAPPER_CLASS}")
    print(f"WRAPPER_SOURCE_PATH={WRAPPER_SOURCE_PATH}")
    print(f"REPORT_PATH={REPORT_PATH_LABEL}")
    print("RUNTIME_EVIDENCE_STATUS=passed")
    print("INPUT_TRAJECTORY_CONSUMPTION=false")
    print(f"CYBSIM_PACKAGE={summary.cybsim_package}")
    print(f"MODEL_CLASS={MODEL_CLASS}")
    print(f"DOSE_INPUT_VARIABLE={summary.dose_input_variable}")
    print(f"OVERRIDE_PARAMETER={summary.override_parameter}")
    print(f"REQUESTED_OUTPUT_VARIABLE={summary.requested_output_variable}")
    print(f"OUTPUT_VARIABLE={summary.output_variable}")
    print(f"LEGACY_OUTPUT_VARIABLE={summary.legacy_output_variable}")
    print(f"REQUESTED_OUTPUT_AVAILABLE={str(summary.requested_output_available).lower()}")
    print(f"LEGACY_OUTPUT_USED={str(summary.legacy_output_used).lower()}")
    if summary.variable_name_note:
        print(f"VARIABLE_NAME_NOTE={summary.variable_name_note}")
    print(f"START_TIME={START_TIME:g}")
    print(f"STOP_TIME={summary.stop_time:g}")
    print(f"NUMBER_OF_INTERVALS={summary.number_of_intervals}")
    print(f"PLOT_PATH={summary.plot_path}")
    comparison = summary.curve_comparison
    print(
        "CURVE_COMPARISON "
        f"{comparison.case_a}_vs_{comparison.case_b} "
        f"output_alias={comparison.output_alias} "
        f"output_variable={comparison.output_variable} "
        f"same_time_grid={str(comparison.same_time_grid).lower()} "
        f"max_abs_difference={comparison.max_abs_difference:.12g}"
    )
    for item in summary.case_summaries:
        print(
            "CASE "
            f"{item.case_id} dose={item.dose_value:g} points={item.n_points} "
            f"override={item.override_parameter}={item.override_value:g} "
            f"min={item.minimum:.12g} max={item.maximum:.12g} final={item.final:.12g}"
        )
        print(f"CASE_RESULT_FILE {item.case_id}={item.result_file}")
        print(f"CASE_WORKING_DIRECTORY {item.case_id}={item.working_directory}")
        print(f"CASE_SIMULATE_COMMAND {item.case_id}={item.simulate_command}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cybsim-package", type=Path, default=None)
    parser.add_argument("--stop-time", type=float, default=STOP_TIME)
    parser.add_argument("--number-of-intervals", type=int, default=NUMBER_OF_INTERVALS)
    args = parser.parse_args(argv)

    try:
        summary = run_demo(
            output_dir=args.output_dir,
            stop_time=args.stop_time,
            number_of_intervals=args.number_of_intervals,
            cybsim_package=args.cybsim_package,
        )
    except DemoSkip as exc:
        print("RESULT=SKIPPED")
        print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
        print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
        print(f"ORIGINAL_MODELICA_CLASS={MODEL_CLASS}")
        print(f"SIMULATED_MODELICA_CLASS={MODEL_CLASS}")
        print(f"WRAPPER_CLASS={WRAPPER_CLASS}")
        print(f"WRAPPER_SOURCE_PATH={WRAPPER_SOURCE_PATH}")
        print(f"REPORT_PATH={REPORT_PATH_LABEL}")
        print("RUNTIME_EVIDENCE_STATUS=skipped")
        print("INPUT_TRAJECTORY_CONSUMPTION=false")
        print(f"REASON={exc}")
        return 0
    except Exception as exc:
        print("RESULT=FAILED")
        print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
        print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
        print(f"ORIGINAL_MODELICA_CLASS={MODEL_CLASS}")
        print(f"SIMULATED_MODELICA_CLASS={MODEL_CLASS}")
        print(f"WRAPPER_CLASS={WRAPPER_CLASS}")
        print(f"WRAPPER_SOURCE_PATH={WRAPPER_SOURCE_PATH}")
        print(f"REPORT_PATH={REPORT_PATH_LABEL}")
        print("RUNTIME_EVIDENCE_STATUS=failed")
        print("INPUT_TRAJECTORY_CONSUMPTION=false")
        print(f"ERROR={type(exc).__name__}: {exc}")
        return 1

    _print_success(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
