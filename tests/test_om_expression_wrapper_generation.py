from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.models_mo.expression_wrapper_generation import (
    EXPRESSION_WRAPPER_GENERATOR_VERSION,
    OMAnalyticExpressionWrapperGenerationSpec,
    OMExpressionWrapperGenerationError,
    generate_analytic_expression_wrapper_package,
    render_analytic_expression_wrapper_package,
)
from core.scenarios.experiment_specs.expressions import (
    CallExpr,
    ExprNode,
    NumberExpr,
    parse_expr,
)


pytestmark = pytest.mark.sandbox


def _spec(**kwargs) -> OMAnalyticExpressionWrapperGenerationSpec:
    params = {
        "spec_id": "generated.analytic_signal",
        "wrapper_class": "GeneratedExpressionWrappers.AnalyticSignal",
        "expression": parse_expr("10 mg/h * (1 + 0.5 * sin(time / 1 h))"),
        "quantity_unit_factors": {"mg/h": 1.0, "h": 3600.0},
        "provenance": {"source": "unit-test"},
    }
    params.update(kwargs)
    return OMAnalyticExpressionWrapperGenerationSpec(**params)


def test_rendered_analytic_expression_wrapper_package_is_deterministic() -> None:
    spec = _spec()

    first = render_analytic_expression_wrapper_package(spec)
    second = render_analytic_expression_wrapper_package(spec)

    assert first == second
    assert first.startswith("within;\n\npackage GeneratedExpressionWrappers\n")
    assert "model AnalyticSignal" in first
    assert "output Real y;" in first
    assert "Modelica.Math.sin((time / 3600))" in first
    assert "CombiTimeTable" not in first
    assert "lambda" not in first
    assert "raw_modelica" not in first


def test_generate_analytic_expression_wrapper_records_manifest_and_checksum(
    tmp_path: Path,
) -> None:
    spec = _spec(
        expression=parse_expr("sin(time)"),
        quantity_unit_factors={},
        source_time_unit="h",
        modelica_time_unit="s",
        time_scale_to_source=1.0 / 3600.0,
    )

    artifact = generate_analytic_expression_wrapper_package(
        spec,
        output_root=tmp_path,
    )

    assert artifact.generator_version == EXPRESSION_WRAPPER_GENERATOR_VERSION
    assert artifact.generated_wrapper is True
    assert artifact.generated_modelica_source is True
    assert artifact.modelica_source_modified is False
    assert artifact.wrapper_source_path == (
        tmp_path / "GeneratedExpressionWrappers" / "package.mo"
    )
    assert artifact.manifest_path == (
        tmp_path / "GeneratedExpressionWrappers" / "package.manifest.json"
    )
    assert artifact.wrapper_source_path.is_file()
    assert artifact.manifest_path.is_file()
    assert artifact.checksum_sha256

    metadata = json.loads(artifact.manifest_path.read_text(encoding="utf-8"))

    assert metadata["phase"] == "External Layer vNext Phase X8"
    assert metadata["generated_wrapper"] is True
    assert metadata["generated_modelica_source"] is True
    assert metadata["modelica_source_modified"] is False
    assert metadata["source_spec"]["expression_backend"] == "analytic_modelica"
    assert metadata["source_spec"]["source_time_unit"] == "h"
    assert metadata["source_spec"]["modelica_time_unit"] == "s"
    assert metadata["source_spec"]["time_scale_to_source"] == pytest.approx(
        1.0 / 3600.0
    )
    assert metadata["source_spec"]["rendered_modelica_expression"] == (
        "Modelica.Math.sin((0.00027777777777777778 * time))"
    )
    assert metadata["provenance"]["runtime_binding"] == (
        "not automatic; review and bind explicitly"
    )
    assert artifact.manifest_path.read_text(encoding="utf-8").endswith("\n")


def test_generation_is_idempotent_for_same_analytic_content(tmp_path: Path) -> None:
    spec = _spec()

    first = generate_analytic_expression_wrapper_package(spec, output_root=tmp_path)
    source_before = first.wrapper_source_path.read_text(encoding="utf-8")
    manifest_before = first.manifest_path.read_text(encoding="utf-8")
    second = generate_analytic_expression_wrapper_package(spec, output_root=tmp_path)

    assert second.checksum_sha256 == first.checksum_sha256
    assert second.wrapper_source_path.read_text(encoding="utf-8") == source_before
    assert second.manifest_path.read_text(encoding="utf-8") == manifest_before


def test_generation_refuses_to_rewrite_different_existing_artifact(
    tmp_path: Path,
) -> None:
    spec = _spec()
    package_dir = tmp_path / "GeneratedExpressionWrappers"
    package_dir.mkdir()
    package_path = package_dir / "package.mo"
    package_path.write_text("existing source\n", encoding="utf-8")

    with pytest.raises(OMExpressionWrapperGenerationError, match="different content"):
        generate_analytic_expression_wrapper_package(spec, output_root=tmp_path)

    assert package_path.read_text(encoding="utf-8") == "existing source\n"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"wrapper_class": "Bad"}, "two-part"),
        ({"wrapper_class": "Bad.Package.Model"}, "two-part"),
        ({"wrapper_class": "Bad-Package.Model"}, "Modelica reference"),
        ({"output_variable": "y[1]"}, "Modelica identifier"),
        ({"time_symbol": "bad time"}, "Modelica identifier"),
        ({"time_scale_to_source": 0.0}, "positive finite"),
    ],
)
def test_generation_spec_rejects_invalid_structured_inputs(kwargs, message) -> None:
    with pytest.raises(OMExpressionWrapperGenerationError, match=message):
        _spec(**kwargs)


def test_generation_rejects_source_text_and_callables() -> None:
    with pytest.raises(OMExpressionWrapperGenerationError, match="trusted ExprNode"):
        _spec(expression="sin(time)")

    class CallableExpr(ExprNode):
        def __call__(self) -> None:
            return None

    with pytest.raises(OMExpressionWrapperGenerationError, match="callable"):
        _spec(expression=CallableExpr())


def test_generation_rejects_eval_import_style_function_names() -> None:
    with pytest.raises(
        OMExpressionWrapperGenerationError,
        match="unsupported analytic expression function",
    ):
        _spec(expression=CallExpr("eval", (NumberExpr(1.0),)))


def test_generation_rejects_unknown_symbols() -> None:
    with pytest.raises(OMExpressionWrapperGenerationError, match="unsupported symbol"):
        _spec(expression=parse_expr("dose + time"))


def test_generation_rejects_discontinuity_helpers() -> None:
    with pytest.raises(
        OMExpressionWrapperGenerationError,
        match="reject discontinuity",
    ):
        _spec(expression=parse_expr("min(time, 1)"))


def test_generation_rejects_dimensional_ambiguity_before_writing(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        OMExpressionWrapperGenerationError,
        match="unit normalization factor",
    ):
        _spec(expression=parse_expr("1 mg"), quantity_unit_factors={})

    assert not any(tmp_path.iterdir())


def test_generation_rejects_path_escape_before_writing(tmp_path: Path) -> None:
    spec = _spec(relative_package_dir=Path("..") / "escape")

    with pytest.raises(OMExpressionWrapperGenerationError, match="must not contain"):
        generate_analytic_expression_wrapper_package(spec, output_root=tmp_path)

    assert not any(tmp_path.iterdir())


def test_generation_allows_controlled_relative_package_dir(tmp_path: Path) -> None:
    spec = _spec(relative_package_dir=Path("reviewed") / "Wrappers")

    artifact = generate_analytic_expression_wrapper_package(
        spec,
        output_root=tmp_path,
    )

    assert artifact.wrapper_source_path == (
        tmp_path / "reviewed" / "Wrappers" / "package.mo"
    )
    assert artifact.wrapper_source_path.is_file()
