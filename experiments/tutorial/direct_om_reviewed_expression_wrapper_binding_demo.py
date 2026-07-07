"""Guarded Direct OM runtime smoke for reviewed analytic wrapper bindings.

This optional demo proves one X11-prepared reviewed binding against the real
Direct OM runtime when OpenModelica/OMPython are available. It keeps generated
Modelica source under a caller-controlled output root and records pass/fail/skip
evidence without registering wrappers or changing `.experimentspec` execution.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
from typing import Any, Mapping, Sequence

from core.models_mo.config import project_root
from core.models_mo.expression_wrapper_binding import (
    OMReviewedAnalyticExpressionWrapperBinding,
    OMReviewedAnalyticExpressionWrapperBindingSpec,
    prepare_reviewed_analytic_expression_wrapper_binding,
)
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
    OMSimulationResult,
)
from core.models_mo.om_session import OMSessionConfig, OMSessionController
from core.models_mo.wrapper_generation import GeneratedOMWrapperPackageArtifact
from core.scenarios.experiment_specs.expressions import parse_expr


DEMO_CLASSIFICATION = "real direct OM reviewed analytic wrapper binding smoke"
TUTORIAL_PATH = (
    "generated analytic wrapper artifact -> X9 review -> X11 reviewed binding "
    "-> optional X12 runtime evidence"
)
ORIGINAL_MODELICA_CLASS = "none_generated_standalone_wrapper"
EXPRESSION_SOURCE = "10 mg/h * (1 + 0.5 * sin(time / 1 h))"
WRAPPER_SPEC_ID = "generated.analytic_signal.reviewed_binding_runtime_smoke"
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
    / "direct_om_reviewed_expression_wrapper_binding_demo"
)
X9_REPORT_FILENAME = "x9_equivalence_report.json"
X12_REPORT_FILENAME = "x12_reviewed_binding_runtime_smoke_report.json"


class DemoSkip(RuntimeError):
    """Raised when the optional real-runtime smoke cannot run here."""

    def __init__(self, reason: str, *, report_path: Path | None = None):
        super().__init__(reason)
        self.report_path = report_path


class DemoFailure(RuntimeError):
    """Raised after a deterministic X12 failed report has been written."""

    def __init__(self, reason: str, *, report_path: Path | None = None):
        super().__init__(reason)
        self.report_path = report_path


@dataclass(frozen=True)
class ReviewedBindingRuntimeSmokeSummary:
    """Compact result returned by a successful X12 real-runtime smoke."""

    output_dir: Path
    wrapper_package: Path
    wrapper_model: str
    manifest_path: Path
    checksum_sha256: str
    x9_report_path: Path
    x12_report_path: Path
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
    x11_binding_prepared: bool = True
    runtime_output_matched_x9: bool = True


@dataclass(frozen=True)
class _PreparedReviewedBinding:
    spec: OMAnalyticExpressionWrapperGenerationSpec
    artifact: GeneratedOMWrapperPackageArtifact
    review_report: OMExpressionWrapperEquivalenceReport
    x9_report_path: Path
    binding: OMReviewedAnalyticExpressionWrapperBinding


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
            "demo": "direct_om_reviewed_expression_wrapper_binding_demo",
            "phase": "External Layer vNext Phase X12",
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
        sample_id="reviewed-binding-runtime-smoke-grid",
        provenance={
            "demo": "direct_om_reviewed_expression_wrapper_binding_demo",
            "phase": "External Layer vNext Phase X12",
        },
    )


def prepare_reviewed_binding(output_dir: str | Path) -> _PreparedReviewedBinding:
    """Generate X8, review with X9, and prepare the X11 binding."""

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
            "X9 review did not pass before reviewed-binding runtime smoke: "
            + "; ".join(review_report.non_equivalence_reasons)
        )

    binding = prepare_reviewed_analytic_expression_wrapper_binding(
        OMReviewedAnalyticExpressionWrapperBindingSpec(
            artifact_metadata=artifact.to_metadata(),
            x9_review_metadata=review_report.to_metadata(),
            case_id="reviewed-analytic-binding-smoke",
            output_alias=OUTPUT_VARIABLE,
            working_directory=output_root / "om_work",
            result_file_stem="reviewed_binding_runtime_smoke",
            metadata={
                "demo": "direct_om_reviewed_expression_wrapper_binding_demo",
                "classification": DEMO_CLASSIFICATION,
            },
            provenance={
                "phase": "External Layer vNext Phase X12",
                "classification": DEMO_CLASSIFICATION,
                "x11_prepared_binding_runtime_smoke": True,
                "generated_wrapper_registered": False,
                "experimentspec_runtime_changed": False,
                "modelica_source_modified": False,
            },
        )
    )
    return _PreparedReviewedBinding(
        spec=spec,
        artifact=artifact,
        review_report=review_report,
        x9_report_path=x9_report_path,
        binding=binding,
    )


def run_demo(
    *,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> ReviewedBindingRuntimeSmokeSummary:
    """Run the optional X12 real-runtime smoke."""

    output_root = Path(output_dir).expanduser().resolve()
    prepared = prepare_reviewed_binding(output_root)

    try:
        result = _run_runtime_smoke(prepared)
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
            backend_runtime_invoked=False,
            runtime_diagnostics=(),
        )
        raise DemoSkip(str(exc), report_path=report_path) from exc
    except Exception as exc:
        report_path = _write_runtime_report(
            prepared,
            output_root=output_root,
            status="failed",
            reason=str(exc),
            runtime_result=None,
            runtime_values=(),
            absolute_differences=(),
            relative_differences=(),
            runtime_matched=False,
            backend_runtime_invoked=True,
            runtime_diagnostics=_diagnostics_from_exception(exc),
        )
        raise DemoFailure(str(exc), report_path=report_path) from exc

    try:
        runtime_values = _runtime_values(result, prepared=prepared)
        absolute_differences, relative_differences, matched = _compare_runtime_values(
            runtime_values,
            prepared.review_report.table_values,
        )
    except Exception as exc:
        report_path = _write_runtime_report(
            prepared,
            output_root=output_root,
            status="failed",
            reason=str(exc),
            runtime_result=result,
            runtime_values=(),
            absolute_differences=(),
            relative_differences=(),
            runtime_matched=False,
            backend_runtime_invoked=True,
            runtime_diagnostics=_diagnostics_from_exception(exc),
        )
        raise DemoFailure(str(exc), report_path=report_path) from exc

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
        backend_runtime_invoked=True,
        runtime_diagnostics=(),
    )
    if not matched:
        raise DemoFailure(
            "Direct OM reviewed-binding output differed from the X9 samples; "
            f"max_abs={max(absolute_differences, default=0.0):.12g}, "
            f"max_rel={max(relative_differences, default=0.0):.12g}",
            report_path=report_path,
        )

    return ReviewedBindingRuntimeSmokeSummary(
        output_dir=output_root,
        wrapper_package=prepared.artifact.wrapper_source_path,
        wrapper_model=prepared.spec.wrapper_class,
        manifest_path=prepared.artifact.manifest_path,
        checksum_sha256=prepared.artifact.checksum_sha256,
        x9_report_path=prepared.x9_report_path,
        x12_report_path=report_path,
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


def _run_runtime_smoke(prepared: _PreparedReviewedBinding) -> OMSimulationResult:
    _require_generated_package(prepared.artifact.wrapper_source_path)
    backend = _create_checked_backend()
    try:
        return backend.simulate(prepared.binding.request)
    finally:
        backend.close()


def _require_generated_package(package_mo: Path) -> Path:
    package_path = Path(package_mo).expanduser().resolve()
    if not package_path.is_file():
        raise DemoSkip(
            f"Generated analytic wrapper package.mo was not found: {package_path}"
        )
    return package_path


def _create_checked_backend() -> OMDirectRuntimeBackend:
    try:
        controller = OMSessionController.create_real(
            config=OMSessionConfig(load_msl=True)
        )
    except Exception as exc:
        raise DemoSkip(
            f"Could not start a real OpenModelica/OMPython session: {exc}"
        ) from exc
    return OMDirectRuntimeBackend(
        controller=controller,
        config=OMSessionConfig(load_msl=True),
    )


def _runtime_values(
    result: OMSimulationResult,
    *,
    prepared: _PreparedReviewedBinding,
) -> tuple[float, ...]:
    output_name = prepared.binding.request.variables[0].output_name
    values = result.outputs.get(output_name)
    if values is None:
        raise RuntimeError(f"Direct OM result did not contain {output_name!r}.")
    numbers: list[float] = []
    for value in values:
        number = float(value)
        if not isfinite(number):
            raise RuntimeError(
                "Direct OM reviewed analytic wrapper returned a non-finite value."
            )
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
    prepared: _PreparedReviewedBinding,
    *,
    output_root: Path,
    status: str,
    reason: str | None,
    runtime_result: OMSimulationResult | None,
    runtime_values: Sequence[float],
    absolute_differences: Sequence[float],
    relative_differences: Sequence[float],
    runtime_matched: bool,
    backend_runtime_invoked: bool,
    runtime_diagnostics: Sequence[Mapping[str, Any]],
) -> Path:
    payload: dict[str, Any] = {
        "phase": "External Layer vNext Phase X12",
        "classification": DEMO_CLASSIFICATION,
        "status": status,
        "reason": reason,
        "runtime_smoke_optional": True,
        "x9_review_passed": prepared.review_report.passed,
        "x11_binding_prepared": True,
        "runtime_output_matched_x9": runtime_matched,
        "generated_wrapper_registered": False,
        "direct_om_request_prepared": True,
        "backend_runtime_invoked": backend_runtime_invoked,
        "experimentspec_runtime_changed": False,
        "modelica_source_modified": False,
        "wrapper_model": prepared.spec.wrapper_class,
        "output_variable": OUTPUT_VARIABLE,
        "output_unit": OUTPUT_UNIT,
        "artifact": prepared.artifact.to_metadata(),
        "x9_report_path": prepared.x9_report_path.as_posix(),
        "x9_review": prepared.review_report.to_metadata(),
        "x11_binding": prepared.binding.to_metadata(),
        "x11_request": _request_metadata(prepared.binding.request),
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
                if runtime_result is not None
                and runtime_result.working_directory is not None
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
                else list(runtime_diagnostics)
            ),
        },
    }
    report_path = output_root / X12_REPORT_FILENAME
    _write_json(report_path, payload)
    return report_path


def _request_metadata(request: Any) -> dict[str, Any]:
    return {
        "model_class": request.model_class,
        "variables": [
            {
                "name": variable.name,
                "alias": variable.alias,
                "output_name": variable.output_name,
                "unit": variable.unit,
                "role": variable.role,
                "required": variable.required,
            }
            for variable in request.variables
        ],
        "start_time": request.start_time,
        "stop_time": request.stop_time,
        "output_times": list(request.output_times or ()),
        "time_unit": request.time_unit,
        "working_directory": (
            request.working_directory.as_posix()
            if request.working_directory is not None
            else None
        ),
        "result_prefix": request.result_prefix,
        "cybsim_package": (
            request.cybsim_package.as_posix()
            if request.cybsim_package is not None
            else None
        ),
        "load_cybsim": request.load_cybsim,
        "require_class_exists": request.require_class_exists,
        "query_variable_metadata": request.query_variable_metadata,
        "use_modelica_default_units": request.use_modelica_default_units,
        "parameter_overrides": dict(request.parameter_overrides),
        "start_value_overrides": dict(request.start_value_overrides),
        "metadata": _json_safe(request.metadata),
        "provenance": _json_safe(request.provenance),
    }


def _diagnostics_from_exception(exc: Exception) -> tuple[dict[str, Any], ...]:
    diagnostics = tuple(getattr(exc, "diagnostics", ()) or ())
    return tuple(
        {
            "severity": getattr(diagnostic, "severity", "error"),
            "source": getattr(diagnostic, "source", None),
            "message": str(getattr(diagnostic, "message", diagnostic)),
            "command": getattr(diagnostic, "command", None),
            "exception_type": getattr(diagnostic, "exception_type", None),
            "exception_message": getattr(diagnostic, "exception_message", None),
        }
        for diagnostic in diagnostics
    )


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


def _print_success(summary: ReviewedBindingRuntimeSmokeSummary) -> None:
    print("RESULT=PASSED")
    print(f"CLASSIFICATION={summary.classification}")
    print(f"TUTORIAL_PATH={TUTORIAL_PATH}")
    print(f"ORIGINAL_MODELICA_CLASS={ORIGINAL_MODELICA_CLASS}")
    print(f"SIMULATED_MODELICA_CLASS={summary.wrapper_model}")
    print(f"GENERATED_PACKAGE_PATH={summary.wrapper_package}")
    print(f"REPORT_PATH={summary.x12_report_path}")
    print("RUNTIME_EVIDENCE_STATUS=passed")
    print("X9_REVIEW_PASSED=true")
    print("X11_BINDING_PREPARED=true")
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
    print(f"X12_REPORT={summary.x12_report_path}")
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
    print("X11_BINDING_PREPARED=true")
    print("RUNTIME_OUTPUT_MATCHED_X9=not_proven")
    print("GENERATED_WRAPPER_REGISTERED=false")
    print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
    if report_path is not None:
        print(f"X12_REPORT={report_path}")
    print(f"REASON={reason}")


def _print_failure(reason: str, *, report_path: Path | None) -> None:
    print("RESULT=FAILED")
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
    print("RUNTIME_EVIDENCE_STATUS=failed")
    print("X9_REVIEW_PASSED=true")
    print("X11_BINDING_PREPARED=true")
    print("RUNTIME_OUTPUT_MATCHED_X9=failed")
    print("GENERATED_WRAPPER_REGISTERED=false")
    print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
    if report_path is not None:
        print(f"X12_REPORT={report_path}")
    print(f"ERROR={reason}")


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
    except DemoFailure as exc:
        _print_failure(str(exc), report_path=exc.report_path)
        return 1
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
        print("X11_BINDING_PREPARED=unknown")
        print("RUNTIME_OUTPUT_MATCHED_X9=failed")
        print("GENERATED_WRAPPER_REGISTERED=false")
        print("EXPERIMENTSPEC_RUNTIME_CHANGED=false")
        print(f"ERROR={exc}")
        return 1

    _print_success(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
