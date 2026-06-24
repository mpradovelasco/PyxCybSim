from __future__ import annotations

from pathlib import Path

import pytest

from core.models_mo.expression_wrapper_binding import (
    EXPRESSION_WRAPPER_BINDING_VERSION,
    OMExpressionWrapperBindingError,
    OMReviewedAnalyticExpressionWrapperBindingSpec,
    prepare_reviewed_analytic_expression_wrapper_binding,
)
from core.models_mo.expression_wrapper_equivalence import (
    OMExpressionWrapperEquivalenceSamplingSpec,
    review_analytic_expression_wrapper_equivalence,
)
from core.models_mo.expression_wrapper_generation import (
    OMAnalyticExpressionWrapperGenerationSpec,
    generate_analytic_expression_wrapper_package,
)
from core.scenarios.experiment_specs.expressions import parse_expr


pytestmark = pytest.mark.sandbox


def _generation_spec(**kwargs) -> OMAnalyticExpressionWrapperGenerationSpec:
    params = {
        "spec_id": "generated.analytic_signal.binding",
        "wrapper_class": "GeneratedExpressionWrappers.AnalyticSignal",
        "expression": parse_expr("10 mg/h * (1 + 0.5 * sin(time / 1 h))"),
        "quantity_unit_factors": {"h": 1.0, "mg/h": 1.0},
        "source_time_unit": "h",
        "modelica_time_unit": "s",
        "time_scale_to_source": 1.0 / 3600.0,
        "output_variable": "y",
        "provenance": {"source": "binding-test"},
    }
    params.update(kwargs)
    return OMAnalyticExpressionWrapperGenerationSpec(**params)


def _sampling(**kwargs) -> OMExpressionWrapperEquivalenceSamplingSpec:
    params = {
        "source_time_values": (0.0, 6.0, 12.0, 24.0),
        "source_time_unit": "h",
        "modelica_time_unit": "s",
        "output_unit": "mg/h",
        "absolute_tolerance": 1e-12,
        "relative_tolerance": 1e-12,
        "sample_id": "binding-grid",
        "provenance": {"source": "binding-test"},
    }
    params.update(kwargs)
    return OMExpressionWrapperEquivalenceSamplingSpec(**params)


def _reviewed_metadata(tmp_path: Path):
    spec = _generation_spec()
    artifact = generate_analytic_expression_wrapper_package(
        spec,
        output_root=tmp_path / "generated",
    )
    report = review_analytic_expression_wrapper_equivalence(spec, _sampling())
    assert report.passed is True
    return artifact.to_metadata(), report.to_metadata()


def _x10_metadata(
    artifact_metadata: dict,
    x9_metadata: dict,
    *,
    status: str = "passed",
    runtime_values: list[float] | None = None,
    output_variable: str = "y",
    output_unit: str = "mg/h",
) -> dict:
    values = list(x9_metadata["table_values"]) if runtime_values is None else runtime_values
    return {
        "phase": "External Layer vNext Phase X10",
        "classification": "real direct OM analytic expression wrapper smoke",
        "status": status,
        "reason": None if status == "passed" else "forced test status",
        "runtime_smoke_optional": True,
        "x9_review_passed": True,
        "runtime_output_matched_x9": status == "passed",
        "generated_wrapper_registered": False,
        "direct_om_request_prepared": status == "passed",
        "backend_runtime_invoked": status == "passed",
        "experimentspec_runtime_changed": False,
        "modelica_source_modified": False,
        "wrapper_model": x9_metadata["wrapper_class"],
        "output_variable": output_variable,
        "output_unit": output_unit,
        "artifact": artifact_metadata,
        "x9_review": x9_metadata,
        "runtime": {
            "modelica_time_values": list(x9_metadata["modelica_time_values"]),
            "expected_values": list(x9_metadata["table_values"]),
            "runtime_values": values if status == "passed" else [],
            "absolute_tolerance": 1e-8,
            "relative_tolerance": 1e-8,
            "max_absolute_difference": 0.0,
            "max_relative_difference": 0.0,
        },
    }


def test_binding_prepares_direct_om_case_and_request_from_reviewed_bundle(
    tmp_path: Path,
) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)
    x10_metadata = _x10_metadata(artifact_metadata, x9_metadata)

    binding = prepare_reviewed_analytic_expression_wrapper_binding(
        OMReviewedAnalyticExpressionWrapperBindingSpec(
            artifact_metadata=artifact_metadata,
            x9_review_metadata=x9_metadata,
            x10_runtime_smoke_metadata=x10_metadata,
            case_id="analytic-case",
            output_alias="rate",
            working_directory=tmp_path / "om_work",
            result_file_stem="analytic_result",
            provenance={"source": "unit-test"},
        )
    )

    assert binding.case.modelica_class == "GeneratedExpressionWrappers.AnalyticSignal"
    assert binding.case.cybsim_package == Path(artifact_metadata["wrapper_source_path"])
    assert binding.case.load_cybsim is True
    assert binding.case.wrapper_spec is None
    assert binding.case.wrapper_spec_id is None

    request = binding.request
    assert request.model_class == "GeneratedExpressionWrappers.AnalyticSignal"
    assert request.cybsim_package == Path(artifact_metadata["wrapper_source_path"])
    assert request.load_cybsim is True
    assert request.require_class_exists is True
    assert request.result_prefix == "analytic_result"
    assert request.working_directory == tmp_path / "om_work"
    assert request.time_unit == "s"
    assert request.output_times == tuple(x9_metadata["modelica_time_values"])
    assert request.variables[0].name == "y"
    assert request.variables[0].alias == "rate"
    assert request.variables[0].unit == "mg/h"

    metadata = binding.to_metadata()
    assert metadata["binding_version"] == EXPRESSION_WRAPPER_BINDING_VERSION
    assert metadata["phase"] == "External Layer vNext Phase X11"
    assert metadata["runtime_smoke_status"] == "passed"
    assert metadata["direct_om_request_prepared"] is True
    assert metadata["backend_runtime_invoked"] is False
    assert metadata["generated_wrapper_registered"] is False
    assert metadata["experimentspec_runtime_changed"] is False
    assert metadata["artifact"]["checksum_sha256"] == artifact_metadata["checksum_sha256"]
    assert metadata["x9_review"]["passed"] is True
    assert metadata["x10_runtime_smoke"]["status"] == "passed"
    assert request.metadata["reviewed_analytic_wrapper_binding"] == metadata
    assert request.provenance["reviewed_analytic_wrapper_binding"] == metadata


def test_binding_accepts_missing_or_skipped_optional_x10_smoke(tmp_path: Path) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)

    without_x10 = prepare_reviewed_analytic_expression_wrapper_binding(
        OMReviewedAnalyticExpressionWrapperBindingSpec(
            artifact_metadata=artifact_metadata,
            x9_review_metadata=x9_metadata,
        )
    )
    assert without_x10.binding_metadata["runtime_smoke_status"] == "not_provided"

    skipped = prepare_reviewed_analytic_expression_wrapper_binding(
        OMReviewedAnalyticExpressionWrapperBindingSpec(
            artifact_metadata=artifact_metadata,
            x9_review_metadata=x9_metadata,
            x10_runtime_smoke_metadata=_x10_metadata(
                artifact_metadata,
                x9_metadata,
                status="skipped",
            ),
        )
    )
    assert skipped.binding_metadata["runtime_smoke_status"] == "skipped"


def test_binding_rejects_missing_required_x10_smoke(tmp_path: Path) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)

    with pytest.raises(OMExpressionWrapperBindingError, match="runtime_smoke_required"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=x9_metadata,
                runtime_smoke_required=True,
            )
        )


def test_binding_rejects_failed_or_stale_x9_review(tmp_path: Path) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)

    failing = dict(x9_metadata)
    failing["passed"] = False
    with pytest.raises(OMExpressionWrapperBindingError, match="passed"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=failing,
            )
        )

    stale = dict(x9_metadata)
    stale["wrapper_class"] = "Other.Package"
    with pytest.raises(OMExpressionWrapperBindingError, match="wrapper_class mismatch"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=stale,
            )
        )


def test_binding_rejects_checksum_and_output_metadata_mismatch(tmp_path: Path) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)

    bad_checksum = dict(artifact_metadata)
    bad_checksum["checksum_sha256"] = "0" * 64
    with pytest.raises(OMExpressionWrapperBindingError, match="checksum"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=bad_checksum,
                x9_review_metadata=x9_metadata,
            )
        )

    bad_output = _x10_metadata(
        artifact_metadata,
        x9_metadata,
        output_variable="bad_y",
    )
    with pytest.raises(OMExpressionWrapperBindingError, match="output_variable"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=x9_metadata,
                x10_runtime_smoke_metadata=bad_output,
            )
        )


def test_binding_rejects_failed_or_inconsistent_x10_runtime_smoke(
    tmp_path: Path,
) -> None:
    artifact_metadata, x9_metadata = _reviewed_metadata(tmp_path)

    failed = _x10_metadata(artifact_metadata, x9_metadata, status="failed")
    with pytest.raises(OMExpressionWrapperBindingError, match="passed' or 'skipped"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=x9_metadata,
                x10_runtime_smoke_metadata=failed,
            )
        )

    stale_artifact = _x10_metadata(artifact_metadata, x9_metadata)
    stale_artifact["artifact"] = {
        **dict(stale_artifact["artifact"]),
        "checksum_sha256": "1" * 64,
    }
    with pytest.raises(OMExpressionWrapperBindingError, match="checksum"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=x9_metadata,
                x10_runtime_smoke_metadata=stale_artifact,
            )
        )

    bad_runtime_values = _x10_metadata(
        artifact_metadata,
        x9_metadata,
        runtime_values=[value + 1.0 for value in x9_metadata["table_values"]],
    )
    with pytest.raises(OMExpressionWrapperBindingError, match="exceeds tolerance"):
        prepare_reviewed_analytic_expression_wrapper_binding(
            OMReviewedAnalyticExpressionWrapperBindingSpec(
                artifact_metadata=artifact_metadata,
                x9_review_metadata=x9_metadata,
                x10_runtime_smoke_metadata=bad_runtime_values,
            )
        )
