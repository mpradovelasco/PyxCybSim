"""Guarded direct OpenModelica analytic expression wrapper smoke.

This optional demo proves one reviewed X8/X9 analytic wrapper artifact against
the real Direct OM runtime when OpenModelica/OMPython are available. It keeps
the generated Modelica source under a caller-controlled output root and reports
missing runtime resources as skips so ordinary sandbox validation remains
runtime-free.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
from typing import Any, Mapping, Sequence

from core.models_mo.config import project_root
from core.models_mo.expression_wrapper_equivalence import (
    OMExpressionWrapperEquivalenceReport,
    OMExpressionWrapperEquivalenceSamplingSpec,
    review_analytic_expression_wrapper_equivalence,
)
from core.models_mo.expression_wrapper_generation import (
    OMAnalyticExpressionWrapperGenerationSpec,
    generate_analytic_expression_wrapper_package,
)
from core.models_mo.om_runtime import (
    OMDirectRuntimeBackend,
    OMSimulationRequest,
    OMSimulationResult,
    OMVariableRequest,
)
from core.models_mo.om_session import OMCommandResult, OMSessionConfig, OMSessionController
from core.models_mo.wrapper_generation import GeneratedOMWrapperPackageArtifact
from core.scenarios.experiment_specs.expressions import parse_expr


DEMO_CLASSIFICATION = "real direct OM analytic expression wrapper smoke"
TUTORIAL_PATH = (
    "generated analytic wrapper artifact -> X9 review -> optional X10 runtime evidence"
)
ORIGINAL_MODELICA_CLASS = "none_generated_standalone_wrapper"
EXPRESSION_SOURCE = "10 mg/h * (1 + 0.5 * sin(time / 1 h))"
WRAPPER_SPEC_ID = "generated.analytic_signal.runtime_smoke"
WRAPPER_MODEL_CLASS = "GeneratedExpressionWrappers.AnalyticSignal"
OUTPUT_VARIABLE = "y"
OUTPUT_UNIT = "mg/h"
SOURCE_TIME_UNIT = "h"
MODELICA_TIME_UNIT = "s"
SOURCE_TIME_VALUES = (0.0, 6.0, 12.0, 18.0, 24.0)
X9_ABSOLUTE_TOLERANCE = 1e-12
X9_RELATIVE_TOLERANCE = 1e-12
RUNTIME_ABSOLUTE_TOLERANCE = 1e-8
RUNTIME_RELATIVE_TOLERANCE = 1e-8
DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "generated_outputs"
    / "direct_om"
    / "direct_om_analytic_expression_wrapper_demo"
)
X9_REPORT_FILENAME = "x9_equivalence_report.json"
X10_REPORT_FILENAME = "x10_runtime_smoke_report.json"


class DemoSkip(RuntimeError):
    """Raised when the optional real-runtime smoke cannot run here."""

    def __init__(self, reason: str, *, report_path: Path | None = None):
        super().__init__(reason)
        self.report_path = report_path


@dataclass(frozen=True)
class AnalyticExpressionRuntimeSmokeSummary:
    """Compact result returned by a successful X10 real-runtime smoke."""

    output_dir: Path
    wrapper_package: Path
    wrapper_model: str
    manifest_path: Path
    checksum_sha256: str
    x9_report_path: Path
    x10_report_path: Path
    runtime_result_file: Path | None
    runtime_working_directory: Path | None
    runtime_values: tuple[float, ...]
    expected_values: tuple[float, ...]
    modelica_time_values: tuple[float, ...]
    max_absolute_runtime_difference: float
    max_relative_runtime_difference: float
    openmodelica_version: str | None
    output_variable: str = OUTPUT_VARIABLE
    classification: str = DEMO_CLASSIFICATION
    x9_review_passed: bool = True
    runtime_output_matched_x9: bool = True


@dataclass(frozen=True)
class _PreparedAnalyticWrapper:
    spec: OMAnalyticExpressionWrapperGenerationSpec
    artifact: GeneratedOMWrapperPackageArtifact
    review_report: OMExpressionWrapperEquivalenceReport
    x9_report_path: Path


def build_generation_spec() -> OMAnalyticExpressionWrapperGenerationSpec:
    """Build the single smooth analytic wrapper spec used by the smoke."""

    return OMAnalyticExpressionWrapperGenerationSpec(
        spec_id=WRAPPER_SPEC_ID,
        wrapper_class=WRAPPER_MODEL_CLASS,
        expression=parse_expr(EXPRESSION_SOURCE),
        quantity_unit_factors={"h": 1.0, "mg/h": 1.0},
        source_time_unit=SOURCE_TIME_UNIT,
        modelica_time_unit=MODELICA_TIME_UNIT,
        time_scale_to_source=1.0 / 3600.0,
        output_variable=OUTPUT_VARIABLE,
        provenance={
            "demo": "direct_om_analytic_expression_wrapper_demo",
            "phase": "External Layer vNext Phase X10",
            "source": "trusted inert expression AST",
        },
    )


def build_sampling_spec() -> OMExpressionWrapperEquivalenceSamplingSpec:
    """Build the deterministic X9 review grid used by the smoke."""

    return OMExpressionWrapperEquivalenceSamplingSpec(
        source_time_values=SOURCE_TIME_VALUES,
        source_time_unit=SOURCE_TIME_UNIT,
        modelica_time_unit=MODELICA_TIME_UNIT,
        output_unit=OUTPUT_UNIT,
        absolute_tolerance=X9_ABSOLUTE_TOLERANCE,
        relative_tolerance=X9_RELATIVE_TOLERANCE,
        sample_id="smooth-runtime-smoke-grid",
        provenance={
            "demo": "direct_om_analytic_expression_wrapper_demo",
            "phase": "External Layer vNext Phase X10",
        },
    )


def prepare_reviewed_wrapper(
    output_dir: str | Path,
) -> _PreparedAnalyticWrapper:
    """Generate the X8 artifact and write the X9 review report."""

    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    spec = build_generation_spec()
    artifact = generate_analytic_expression_wrapper_package(
        spec,
        output_root=output_root / "generated_wrappers",
    )
    review_report = review_analytic_expression_wrapper_equivalence(
        spec,
        build_sampling_spec(),
    )
    x9_report_path = output_root / X9_REPORT_FILENAME
    _write_json(x9_report_path, review_report.to_metadata())

    if not review_report.passed:
        raise RuntimeError(
            "X9 review did not pass before runtime smoke: "
            + "; ".join(review_report.non_equivalence_reasons)
        )
    return _PreparedAnalyticWrapper(
        spec=spec,
        artifact=artifact,
        review_report=review_report,
        x9_report_path=x9_report_path,
    )


def run_demo(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> AnalyticExpressionRuntimeSmokeSummary:
    """Run the optional X10 real-runtime smoke."""

    output_root = Path(output_dir).expanduser().resolve()
    prepared = prepare_reviewed_wrapper(output_root)
    try:
        result = _run_runtime_smoke(prepared, output_root=output_root)
    except DemoSkip as exc:
        report_path = _write_runtime_report(
            prepared,
            output_root=output_root,
            status="skipped",
            reason=str(exc),
            runtime_result=None,
            runtime_values=(),
            absolute_differences=(),
            relative_differences=(),
            runtime_matched=False,
        )
        raise DemoSkip(str(exc), report_path=report_path) from exc

    runtime_values = _runtime_values(result)
    absolute_differences, relative_differences, matched = _compare_runtime_values(
        runtime_values,
        prepared.review_report.table_values,
    )
    report_path = _write_runtime_report(
        prepared,
        output_root=output_root,
        status="passed" if matched else "failed",
        reason=None if matched else "runtime output differs from X9 deterministic samples",
        runtime_result=result,
        runtime_values=runtime_values,
        absolute_differences=absolute_differences,
        relative_differences=relative_differences,
        runtime_matched=matched,
    )
    if not matched:
        raise RuntimeError(
            "Direct OM analytic wrapper output differed from the X9 samples; "
            f"max_abs={max(absolute_differences, default=0.0):.12g}, "
            f"max_rel={max(relative_differences, default=0.0):.12g}"
        )

    return AnalyticExpressionRuntimeSmokeSummary(
        output_dir=output_root,
        wrapper_package=prepared.artifact.wrapper_source_path,
        wrapper_model=prepared.spec.wrapper_class,
        manifest_path=prepared.artifact.manifest_path,
        checksum_sha256=prepared.artifact.checksum_sha256,
        x9_report_path=prepared.x9_report_path,
        x10_report_path=report_path,
        runtime_result_file=result.result_file,
        runtime_working_directory=result.working_directory,
        runtime_values=runtime_values,
        expected_values=tuple(prepared.review_report.table_values),
        modelica_time_values=tuple(prepared.review_report.modelica_time_values),
        max_absolute_runtime_difference=max(absolute_differences, default=0.0),
        max_relative_runtime_difference=max(relative_differences, default=0.0),
        openmodelica_version=_optional_text(
            result.provenance.get("openmodelica_version")
        ),
    )


def _run_runtime_smoke(
    prepared: _PreparedAnalyticWrapper,
    *,
    output_root: Path,
) -> OMSimulationResult:
    package_mo = _require_generated_package(prepared.artifact.wrapper_source_path)
    controller = _create_checked_controller(
        package_mo,
        wrapper_model=prepared.spec.wrapper_class,
    )
    backend = OMDirectRuntimeBackend(
        controller=controller,
        config=OMSessionConfig(load_msl=True),
    )
    try:
        request = OMSimulationRequest(
            model_class=prepared.spec.wrapper_class,
            variables=(
                OMVariableRequest(
                    name=OUTPUT_VARIABLE,
                    alias=OUTPUT_VARIABLE,
                    role="output",
                    required=True,
                    unit=OUTPUT_UNIT,
                    unit_source="request",
                    provenance={
                        "demo": "direct_om_analytic_expression_wrapper_demo",
                        "x10_expected_source": "X9 table_values",
                    },
                ),
            ),
            start_time=prepared.review_report.modelica_time_values[0],
            stop_time=prepared.review_report.modelica_time_values[-1],
            output_times=prepared.review_report.modelica_time_values,
            time_unit=prepared.review_report.modelica_time_unit,
            working_directory=output_root / "om_work",
            result_prefix="analytic_expression_wrapper_smoke",
            load_cybsim=False,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=False,
            metadata={
                "demo": "direct_om_analytic_expression_wrapper_demo",
                "classification": DEMO_CLASSIFICATION,
                "x9_review_passed": prepared.review_report.passed,
            },
            provenance={
                "phase": "External Layer vNext Phase X10",
                "classification": DEMO_CLASSIFICATION,
                "wrapper_source_path": prepared.artifact.wrapper_source_path.as_posix(),
                "manifest_path": prepared.artifact.manifest_path.as_posix(),
                "checksum_sha256": prepared.artifact.checksum_sha256,
                "x9_report_path": prepared.x9_report_path.as_posix(),
                "generated_wrapper_registered": False,
                "experimentspec_runtime_changed": False,
                "modelica_source_modified": False,
            },
        )
        return backend.simulate(request)
    finally:
        backend.close()


def _require_generated_package(package_mo: Path) -> Path:
    package_path = Path(package_mo).expanduser().resolve()
    if not package_path.is_file():
        raise DemoSkip(f"Generated analytic wrapper package.mo was not found: {package_path}")
    return package_path


def _create_checked_controller(
    wrapper_package: Path,
    *,
    wrapper_model: str,
) -> OMSessionController:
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
                "OpenModelica could not load the generated analytic wrapper package: "
                + _command_result_brief(load_result)
            )

        class_result = controller.class_exists(wrapper_model)
        if class_result.parsed_value is not True:
            raise DemoSkip(
                f"OpenModelica wrapper model class is not available: {wrapper_model}; "
                + _command_result_brief(class_result)
            )
        return controller
    except Exception:
        controller.close()
        raise


def _command_result_brief(result: OMCommandResult) -> str:
    diagnostics = [
        str(getattr(diagnostic, "message", diagnostic))
        for diagnostic in result.diagnostics
        if getattr(diagnostic, "severity", "error") == "error"
    ]
    pieces: list[str] = []
    if result.expression:
        pieces.append(f"expression={result.expression!r}")
    if result.raw_response is not None:
        pieces.append(f"raw_response={result.raw_response!r}")
    if diagnostics:
        pieces.append("diagnostics=" + "; ".join(diagnostics))
    return ", ".join(pieces) or "no diagnostic details"


def _runtime_values(result: OMSimulationResult) -> tuple[float, ...]:
    values = result.outputs.get(OUTPUT_VARIABLE)
    if values is None:
        raise RuntimeError(f"Direct OM result did not contain {OUTPUT_VARIABLE!r}.")
    numbers: list[float] = []
    for value in values:
        number = float(value)
        if not isfinite(number):
            raise RuntimeError("Direct OM analytic wrapper returned a non-finite value.")
        numbers.append(number)
    return tuple(numbers)


def _compare_runtime_values(
    runtime_values: Sequence[float],
    expected_values: Sequence[float],
) -> tuple[tuple[float, ...], tuple[float, ...], bool]:
    if len(runtime_values) != len(expected_values):
        raise RuntimeError(
            "Runtime output sample count does not match X9 review samples: "
            f"{len(runtime_values)} != {len(expected_values)}"
        )
    absolute_differences = tuple(
        abs(float(runtime) - float(expected))
        for runtime, expected in zip(runtime_values, expected_values, strict=True)
    )
    relative_differences = tuple(
        _relative_difference(float(runtime), float(expected), absolute)
        for runtime, expected, absolute in zip(
            runtime_values,
            expected_values,
            absolute_differences,
            strict=True,
        )
    )
    matched = all(
        absolute <= RUNTIME_ABSOLUTE_TOLERANCE
        + RUNTIME_RELATIVE_TOLERANCE * max(abs(float(runtime)), abs(float(expected)))
        for runtime, expected, absolute in zip(
            runtime_values,
            expected_values,
            absolute_differences,
            strict=True,
        )
    )
    return absolute_differences, relative_differences, matched


def _relative_difference(runtime: float, expected: float, absolute: float) -> float:
    scale = max(abs(runtime), abs(expected))
    if scale == 0.0:
        return 0.0
    return absolute / scale


def _write_runtime_report(
    prepared: _PreparedAnalyticWrapper,
    *,
    output_root: Path,
    status: str,
    reason: str | None,
    runtime_result: OMSimulationResult | None,
    runtime_values: Sequence[float],
    absolute_differences: Sequence[float],
    relative_differences: Sequence[float],
    runtime_matched: bool,
) -> Path:
    payload: dict[str, Any] = {
        "phase": "External Layer vNext Phase X10",
        "classification": DEMO_CLASSIFICATION,
        "status": status,
        "reason": reason,
        "runtime_smoke_optional": True,
        "x9_review_passed": prepared.review_report.passed,
        "runtime_output_matched_x9": runtime_matched,
        "generated_wrapper_registered": False,
        "direct_om_request_prepared": runtime_result is not None,
        "backend_runtime_invoked": runtime_result is not None,
        "experimentspec_runtime_changed": False,
        "modelica_source_modified": False,
        "wrapper_model": prepared.spec.wrapper_class,
        "output_variable": OUTPUT_VARIABLE,
        "output_unit": OUTPUT_UNIT,
        "artifact": prepared.artifact.to_metadata(),
        "x9_report_path": prepared.x9_report_path.as_posix(),
        "x9_review": prepared.review_report.to_metadata(),
        "runtime": {
            "modelica_time_values": list(prepared.review_report.modelica_time_values),
            "expected_values": list(prepared.review_report.table_values),
            "runtime_values": list(runtime_values),
            "absolute_differences": list(absolute_differences),
            "relative_differences": list(relative_differences),
            "absolute_tolerance": RUNTIME_ABSOLUTE_TOLERANCE,
            "relative_tolerance": RUNTIME_RELATIVE_TOLERANCE,
            "max_absolute_difference": max(absolute_differences, default=0.0),
            "max_relative_difference": max(relative_differences, default=0.0),
            "result_file": (
                runtime_result.result_file.as_posix()
                if runtime_result is not None and runtime_result.result_file is not None
                else None
            ),
            "working_directory": (
                runtime_result.working_directory.as_posix()
                if runtime_result is not None and runtime_result.working_directory is not None
                else None
            ),
            "openmodelica_version": (
                _optional_text(runtime_result.provenance.get("openmodelica_version"))
                if runtime_result is not None
                else None
            ),
            "provenance": (
                _json_safe(runtime_result.provenance)
                if runtime_result is not None
                else {}
            ),
            "diagnostics": (
                [
                    {
                        "severity": diagnostic.severity,
                        "source": diagnostic.source,
                        "message": diagnostic.message,
                    }
                    for diagnostic in runtime_result.diagnostics
                ]
                if runtime_result is not None
                else []
            ),
        },
    }
    report_path = output_root / X10_REPORT_FILENAME
    _write_json(report_path, payload)
    return report_path


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_json_safe(payload), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _json_safe(value: Any) -> Any:
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, tuple | list):
        return [_json_safe(item) for item in value]
    return value


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _print_success(summary: AnalyticExpressionRuntimeSmokeSummary) -> None:
    print("RESULT=PASSED")
    print(f"CLASSIFICATION={summary.classification}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={summary.wrapper_model}")
    print(f"GENERATED_PACKAGE_PATH={summary.wrapper_package}")
    print(f"REPORT_PATH={summary.x10_report_path}")
    print("RUNTIME_EVIDENCE_STATUS=passed")
    print("X9_REVIEW_PASSED=true")
    print("RUNTIME_OUTPUT_MATCHED_X9=true")
    print("GENERATED_WRAPPER_REGISTERED=false")
    print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
    print(f"WRAPPER_PACKAGE={summary.wrapper_package}")
    print(f"WRAPPER_MANIFEST={summary.manifest_path}")
    print(f"WRAPPER_CHECKSUM_SHA256={summary.checksum_sha256}")
    print(f"WRAPPER_MODEL={summary.wrapper_model}")
    print(f"OUTPUT_VARIABLE={summary.output_variable}")
    print(f"OUTPUT_UNIT={OUTPUT_UNIT}")
    print(f"X9_REPORT={summary.x9_report_path}")
    print(f"X10_REPORT={summary.x10_report_path}")
    print(f"RUNTIME_RESULT_FILE={summary.runtime_result_file}")
    print(f"RUNTIME_WORKING_DIRECTORY={summary.runtime_working_directory}")
    print(f"OPENMODELICA_VERSION={summary.openmodelica_version}")
    print(
        "MAX_ABSOLUTE_RUNTIME_DIFFERENCE="
        f"{summary.max_absolute_runtime_difference:.12g}"
    )
    print(
        "MAX_RELATIVE_RUNTIME_DIFFERENCE="
        f"{summary.max_relative_runtime_difference:.12g}"
    )
    print(f"RUNTIME_ABSOLUTE_TOLERANCE={RUNTIME_ABSOLUTE_TOLERANCE:.12g}")
    print(f"RUNTIME_RELATIVE_TOLERANCE={RUNTIME_RELATIVE_TOLERANCE:.12g}")
    for time_value, expected, runtime in zip(
        summary.modelica_time_values,
        summary.expected_values,
        summary.runtime_values,
        strict=True,
    ):
        print(
            "SAMPLE "
            f"time={time_value:.12g} "
            f"expected={expected:.12g} "
            f"runtime={runtime:.12g}"
        )


def _print_skip(reason: str, *, report_path: Path | None) -> None:
    print("RESULT=SKIPPED")
    print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={WRAPPER_MODEL_CLASS}")
    if report_path is not None:
        print(
            "GENERATED_PACKAGE_PATH="
            f"{report_path.parent / 'generated_wrappers' / 'GeneratedExpressionWrappers' / 'package.mo'}"
        )
        print(f"REPORT_PATH={report_path}")
    else:
        print("GENERATED_PACKAGE_PATH=unknown")
        print("REPORT_PATH=unknown")
    print("RUNTIME_EVIDENCE_STATUS=skipped")
    print("X9_REVIEW_PASSED=true")
    print("RUNTIME_OUTPUT_MATCHED_X9=not_proven")
    print("GENERATED_WRAPPER_REGISTERED=false")
    print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
    if report_path is not None:
        print(f"X10_REPORT={report_path}")
    print(f"REASON={reason}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for generated wrapper, review report, and runtime files.",
    )
    args = parser.parse_args(argv)

    try:
        summary = run_demo(output_dir=args.output_dir)
    except DemoSkip as exc:
        _print_skip(str(exc), report_path=exc.report_path)
        return 0
    except Exception as exc:
        print("RESULT=FAILED")
        print(f"CLASSIFICATION={DEMO_CLASSIFICATION}")
        print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
        print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
        print(f"SIMULATED_MODELICA_CLASS={WRAPPER_MODEL_CLASS}")
        print("GENERATED_PACKAGE_PATH=unknown")
        print("REPORT_PATH=unknown")
        print("RUNTIME_EVIDENCE_STATUS=failed")
        print("X9_REVIEW_PASSED=unknown")
        print("RUNTIME_OUTPUT_MATCHED_X9=failed")
        print("GENERATED_WRAPPER_REGISTERED=false")
        print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
        print(f"ERROR={exc}")
        return 1

    _print_success(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
