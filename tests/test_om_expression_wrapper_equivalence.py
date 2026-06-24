from __future__ import annotations

import math
from pathlib import Path

import pytest

from core.models_mo.expression_wrapper_equivalence import (
    EXPRESSION_WRAPPER_EQUIVALENCE_REVIEW_VERSION,
    OMExpressionWrapperEquivalenceError,
    OMExpressionWrapperEquivalenceSamplingSpec,
    review_analytic_expression_wrapper_equivalence,
)
from core.models_mo.expression_wrapper_generation import (
    EXPRESSION_WRAPPER_GENERATOR_VERSION,
    OMAnalyticExpressionWrapperGenerationSpec,
    OMExpressionWrapperGenerationError,
    generate_analytic_expression_wrapper_package,
)
from core.scenarios.experiment_specs.expressions import parse_expr


pytestmark = pytest.mark.sandbox


def _spec(**kwargs) -> OMAnalyticExpressionWrapperGenerationSpec:
    params = {
        "spec_id": "generated.analytic_signal",
        "wrapper_class": "GeneratedExpressionWrappers.AnalyticSignal",
        "expression": parse_expr("10 mg/h * (1 + 0.5 * sin(time / 1 h))"),
        "quantity_unit_factors": {"mg/h": 1.0, "h": 1.0},
        "source_time_unit": "h",
        "modelica_time_unit": "s",
        "time_scale_to_source": 1.0 / 3600.0,
        "provenance": {"source": "unit-test"},
    }
    params.update(kwargs)
    return OMAnalyticExpressionWrapperGenerationSpec(**params)


def _sampling(**kwargs) -> OMExpressionWrapperEquivalenceSamplingSpec:
    params = {
        "source_time_values": (0.0, 1.0, 6.0, 12.0, 24.0),
        "source_time_unit": "h",
        "modelica_time_unit": "s",
        "output_unit": "mg/h",
        "absolute_tolerance": 1e-12,
        "relative_tolerance": 1e-12,
        "sample_id": "smooth-hour-grid",
        "provenance": {"source": "unit-test"},
    }
    params.update(kwargs)
    return OMExpressionWrapperEquivalenceSamplingSpec(**params)


def test_equivalence_report_is_deterministic_for_smooth_expression() -> None:
    spec = _spec()
    sampling = _sampling()

    first = review_analytic_expression_wrapper_equivalence(spec, sampling)
    second = review_analytic_expression_wrapper_equivalence(spec, sampling)

    assert first.to_metadata() == second.to_metadata()
    assert first.review_version == EXPRESSION_WRAPPER_EQUIVALENCE_REVIEW_VERSION
    assert first.generator_version == EXPRESSION_WRAPPER_GENERATOR_VERSION
    assert first.passed is True
    assert first.non_equivalence_reasons == ()
    assert first.sample_count == 5
    assert first.source_time_values == sampling.source_time_values
    assert first.modelica_time_values == (0.0, 3600.0, 21600.0, 43200.0, 86400.0)
    assert first.table_values[0] == pytest.approx(10.0)
    assert first.table_values[1] == pytest.approx(
        10.0 * (1.0 + 0.5 * math.sin(1.0))
    )
    assert first.analytic_values == pytest.approx(first.table_values)
    assert first.max_absolute_difference <= 1e-12
    assert first.max_relative_difference <= 1e-12

    metadata = first.to_metadata()

    assert metadata["validation_artifact_only"] is True
    assert metadata["generated_wrapper_registered"] is False
    assert metadata["direct_om_request_prepared"] is False
    assert metadata["backend_runtime_invoked"] is False
    assert metadata["modelica_source_modified"] is False
    assert metadata["quantity_unit_factors"] == {"h": 1.0, "mg/h": 1.0}
    assert metadata["source_time_bounds"] == [0.0, 24.0]


def test_equivalence_report_records_failure_diagnostics() -> None:
    spec = _spec(quantity_unit_factors={"mg/h": 2.0, "h": 1.0})

    report = review_analytic_expression_wrapper_equivalence(spec, _sampling())

    assert report.passed is False
    assert report.max_absolute_difference > 9.0
    assert report.max_relative_difference > 0.4
    assert report.non_equivalence_reasons == (
        "analytic wrapper values differ from trusted table-materialization "
        "values beyond the configured tolerances",
    )


def test_equivalence_rejects_raw_inputs_before_review() -> None:
    with pytest.raises(OMExpressionWrapperEquivalenceError, match="trusted X8"):
        review_analytic_expression_wrapper_equivalence("sin(time)", _sampling())  # type: ignore[arg-type]


def test_equivalence_rejects_ambiguous_time_metadata() -> None:
    spec = _spec(time_scale_to_source=1.0)

    with pytest.raises(OMExpressionWrapperEquivalenceError, match="time_scale"):
        review_analytic_expression_wrapper_equivalence(spec, _sampling())

    with pytest.raises(OMExpressionWrapperEquivalenceError, match="modelica_time_unit"):
        review_analytic_expression_wrapper_equivalence(
            _spec(),
            _sampling(modelica_time_unit="min"),
        )


def test_equivalence_rejects_unit_ambiguous_dimensional_output() -> None:
    spec = _spec(expression=parse_expr("1 mg"), quantity_unit_factors={"mg": 1.0})

    with pytest.raises(OMExpressionWrapperEquivalenceError, match="output_unit"):
        review_analytic_expression_wrapper_equivalence(
            spec,
            _sampling(output_unit="dimensionless"),
        )


def test_equivalence_rejects_discontinuity_before_report() -> None:
    with pytest.raises(OMExpressionWrapperGenerationError, match="reject discontinuity"):
        _spec(
            expression=parse_expr("min(time, 1 h)"),
            quantity_unit_factors={"h": 1.0},
        )


def test_equivalence_rejects_nonfinite_sampled_values() -> None:
    spec = _spec(
        expression=parse_expr("1 / (time - 0 h)"),
        quantity_unit_factors={"h": 1.0},
    )

    with pytest.raises(
        OMExpressionWrapperEquivalenceError,
        match="table-materialization interpreter rejected",
    ):
        review_analytic_expression_wrapper_equivalence(
            spec,
            _sampling(
                source_time_values=(0.0, 1.0),
                output_unit="1/h",
            ),
        )


def test_equivalence_review_preserves_x8_generated_artifact_policy(
    tmp_path: Path,
) -> None:
    spec = _spec()
    artifact = generate_analytic_expression_wrapper_package(
        spec,
        output_root=tmp_path / "wrappers",
    )
    source_before = artifact.wrapper_source_path.read_text(encoding="utf-8")
    manifest_before = artifact.manifest_path.read_text(encoding="utf-8")

    report = review_analytic_expression_wrapper_equivalence(spec, _sampling())

    assert report.passed is True
    assert artifact.wrapper_source_path.read_text(encoding="utf-8") == source_before
    assert artifact.manifest_path.read_text(encoding="utf-8") == manifest_before
    assert sorted(path.name for path in (tmp_path / "wrappers").rglob("*")) == [
        "GeneratedExpressionWrappers",
        "package.manifest.json",
        "package.mo",
    ]
