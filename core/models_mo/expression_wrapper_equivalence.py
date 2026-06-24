"""Fake-first equivalence review for analytic expression wrapper specs.

This module compares trusted X8 analytic wrapper generation specs against the
same inert expression evaluator used by table materialization. It does not
parse Modelica source, write wrapper artifacts, register wrappers, bind Direct
OM requests, or execute OpenModelica.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import math
from types import MappingProxyType
from typing import Any

from core.ownSetting.units import Q_, is_quantity, ureg
from core.scenarios.experiment_specs.expressions import (
    BinaryExpr,
    CallExpr,
    ExperimentSpecExpressionError,
    ExprNode,
    NumberExpr,
    QuantityExpr,
    SymbolExpr,
    UnaryExpr,
    evaluate_scalar_expr,
    expr_to_source,
)

from .expression_wrapper_generation import (
    EXPRESSION_WRAPPER_GENERATOR_VERSION,
    OMAnalyticExpressionWrapperGenerationSpec,
)


EXPRESSION_WRAPPER_EQUIVALENCE_REVIEW_VERSION = (
    "pyxcybsim-om-expression-wrapper-equivalence-v1"
)


class OMExpressionWrapperEquivalenceError(ValueError):
    """Raised when an analytic wrapper equivalence review is invalid."""


@dataclass(frozen=True)
class OMExpressionWrapperEquivalenceSamplingSpec:
    """Explicit deterministic sampling metadata for one review report."""

    source_time_values: Sequence[float]
    source_time_unit: str
    modelica_time_unit: str
    output_unit: str
    absolute_tolerance: float = 1e-12
    relative_tolerance: float = 1e-9
    sample_id: str = "deterministic_review_grid"
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        source_time_values = _coerce_time_values(self.source_time_values)
        source_time_unit = _require_non_empty_text(
            self.source_time_unit,
            "source_time_unit",
        )
        modelica_time_unit = _require_non_empty_text(
            self.modelica_time_unit,
            "modelica_time_unit",
        )
        output_unit = _require_non_empty_text(self.output_unit, "output_unit")
        absolute_tolerance = _require_nonnegative_finite_number(
            self.absolute_tolerance,
            "absolute_tolerance",
        )
        relative_tolerance = _require_nonnegative_finite_number(
            self.relative_tolerance,
            "relative_tolerance",
        )
        sample_id = _require_non_empty_text(self.sample_id, "sample_id")

        object.__setattr__(self, "source_time_values", source_time_values)
        object.__setattr__(self, "source_time_unit", source_time_unit)
        object.__setattr__(self, "modelica_time_unit", modelica_time_unit)
        object.__setattr__(self, "output_unit", output_unit)
        object.__setattr__(self, "absolute_tolerance", absolute_tolerance)
        object.__setattr__(self, "relative_tolerance", relative_tolerance)
        object.__setattr__(self, "sample_id", sample_id)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def sample_count(self) -> int:
        """Return the number of deterministic sample points."""

        return len(self.source_time_values)

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like sampling metadata."""

        return {
            "sample_id": self.sample_id,
            "source_time_unit": self.source_time_unit,
            "modelica_time_unit": self.modelica_time_unit,
            "output_unit": self.output_unit,
            "source_time_values": list(self.source_time_values),
            "sample_count": self.sample_count,
            "absolute_tolerance": self.absolute_tolerance,
            "relative_tolerance": self.relative_tolerance,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class OMExpressionWrapperEquivalenceReport:
    """Deterministic review report for one analytic wrapper expression."""

    spec_id: str
    wrapper_class: str
    expression_source: str
    rendered_modelica_expression: str
    source_time_unit: str
    modelica_time_unit: str
    output_unit: str
    time_scale_to_source: float
    quantity_unit_factors: Mapping[str, float]
    quantity_units: Sequence[str]
    referenced_symbols: Sequence[str]
    source_time_values: Sequence[float]
    modelica_time_values: Sequence[float]
    table_values: Sequence[float]
    analytic_values: Sequence[float]
    absolute_differences: Sequence[float]
    relative_differences: Sequence[float]
    absolute_tolerance: float
    relative_tolerance: float
    passed: bool
    non_equivalence_reasons: Sequence[str]
    sample_id: str
    generator_version: str
    review_version: str = EXPRESSION_WRAPPER_EQUIVALENCE_REVIEW_VERSION
    phase: str = "External Layer vNext Phase X9"
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "quantity_unit_factors",
            MappingProxyType(dict(self.quantity_unit_factors)),
        )
        for name in (
            "quantity_units",
            "referenced_symbols",
            "source_time_values",
            "modelica_time_values",
            "table_values",
            "analytic_values",
            "absolute_differences",
            "relative_differences",
            "non_equivalence_reasons",
        ):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def sample_count(self) -> int:
        """Return the number of compared sample points."""

        return len(self.source_time_values)

    @property
    def max_absolute_difference(self) -> float:
        """Return the largest absolute difference in the report."""

        return max(self.absolute_differences, default=0.0)

    @property
    def max_relative_difference(self) -> float:
        """Return the largest relative difference in the report."""

        return max(self.relative_differences, default=0.0)

    def to_metadata(self) -> dict[str, Any]:
        """Return deterministic, JSON-like report metadata."""

        return {
            "review_version": self.review_version,
            "phase": self.phase,
            "spec_id": self.spec_id,
            "wrapper_class": self.wrapper_class,
            "expression_source": self.expression_source,
            "rendered_modelica_expression": self.rendered_modelica_expression,
            "generator_version": self.generator_version,
            "source_time_unit": self.source_time_unit,
            "modelica_time_unit": self.modelica_time_unit,
            "output_unit": self.output_unit,
            "time_scale_to_source": self.time_scale_to_source,
            "quantity_unit_factors": dict(self.quantity_unit_factors),
            "quantity_units": list(self.quantity_units),
            "referenced_symbols": list(self.referenced_symbols),
            "sample_id": self.sample_id,
            "sample_count": self.sample_count,
            "source_time_bounds": [
                self.source_time_values[0],
                self.source_time_values[-1],
            ],
            "source_time_values": list(self.source_time_values),
            "modelica_time_values": list(self.modelica_time_values),
            "table_values": list(self.table_values),
            "analytic_values": list(self.analytic_values),
            "absolute_differences": list(self.absolute_differences),
            "relative_differences": list(self.relative_differences),
            "absolute_tolerance": self.absolute_tolerance,
            "relative_tolerance": self.relative_tolerance,
            "max_absolute_difference": self.max_absolute_difference,
            "max_relative_difference": self.max_relative_difference,
            "passed": self.passed,
            "non_equivalence_reasons": list(self.non_equivalence_reasons),
            "validation_artifact_only": True,
            "generated_wrapper_registered": False,
            "direct_om_request_prepared": False,
            "backend_runtime_invoked": False,
            "modelica_source_modified": False,
            "provenance": dict(self.provenance),
        }


def review_analytic_expression_wrapper_equivalence(
    spec: OMAnalyticExpressionWrapperGenerationSpec,
    sampling: OMExpressionWrapperEquivalenceSamplingSpec,
) -> OMExpressionWrapperEquivalenceReport:
    """Compare X8 analytic semantics with trusted table-evaluation semantics."""

    if not isinstance(spec, OMAnalyticExpressionWrapperGenerationSpec):
        raise OMExpressionWrapperEquivalenceError(
            "equivalence review requires a trusted X8 "
            "OMAnalyticExpressionWrapperGenerationSpec"
        )
    if not isinstance(sampling, OMExpressionWrapperEquivalenceSamplingSpec):
        raise OMExpressionWrapperEquivalenceError(
            "sampling must be an OMExpressionWrapperEquivalenceSamplingSpec"
        )

    _validate_time_metadata(spec, sampling)
    output_unit = _parse_unit(sampling.output_unit, "output_unit")
    unit_namespace = _quantity_unit_namespace(spec.expression)

    modelica_times: list[float] = []
    table_values: list[float] = []
    analytic_values: list[float] = []
    for source_time in sampling.source_time_values:
        modelica_time = _convert_time_value(
            source_time,
            source_unit=sampling.source_time_unit,
            target_unit=sampling.modelica_time_unit,
        )
        modelica_times.append(modelica_time)
        table_values.append(
            _sample_table_materialization_value(
                spec.expression,
                source_time=source_time,
                source_time_unit=sampling.source_time_unit,
                output_unit=output_unit,
                output_unit_text=sampling.output_unit,
                unit_namespace=unit_namespace,
            )
        )
        analytic_values.append(
            _sample_analytic_rendered_value(
                spec.expression,
                modelica_time=modelica_time,
                spec=spec,
            )
        )

    absolute_differences = tuple(
        _finite_float(abs(table - analytic), "absolute difference")
        for table, analytic in zip(table_values, analytic_values, strict=True)
    )
    relative_differences = tuple(
        _relative_difference(table, analytic, absolute)
        for table, analytic, absolute in zip(
            table_values,
            analytic_values,
            absolute_differences,
            strict=True,
        )
    )
    passed = all(
        absolute <= sampling.absolute_tolerance
        + sampling.relative_tolerance * max(abs(table), abs(analytic))
        for table, analytic, absolute in zip(
            table_values,
            analytic_values,
            absolute_differences,
            strict=True,
        )
    )
    reasons: tuple[str, ...] = ()
    if not passed:
        reasons = (
            "analytic wrapper values differ from trusted table-materialization "
            "values beyond the configured tolerances",
        )

    return OMExpressionWrapperEquivalenceReport(
        spec_id=spec.spec_id,
        wrapper_class=spec.wrapper_class,
        expression_source=expr_to_source(spec.expression),
        rendered_modelica_expression=spec.rendered_modelica_expression,
        source_time_unit=spec.source_time_unit,
        modelica_time_unit=spec.modelica_time_unit,
        output_unit=sampling.output_unit,
        time_scale_to_source=spec.time_scale_to_source,
        quantity_unit_factors=dict(spec.quantity_unit_factors),
        quantity_units=spec.quantity_units,
        referenced_symbols=spec.referenced_symbols,
        source_time_values=sampling.source_time_values,
        modelica_time_values=tuple(modelica_times),
        table_values=tuple(table_values),
        analytic_values=tuple(analytic_values),
        absolute_differences=absolute_differences,
        relative_differences=relative_differences,
        absolute_tolerance=sampling.absolute_tolerance,
        relative_tolerance=sampling.relative_tolerance,
        passed=passed,
        non_equivalence_reasons=reasons,
        sample_id=sampling.sample_id,
        generator_version=EXPRESSION_WRAPPER_GENERATOR_VERSION,
        provenance={
            "phase": "External Layer vNext Phase X9",
            "validation_artifact_only": True,
            "x8_generation_phase": "External Layer vNext Phase X8",
            "x5_table_materialization_semantics": "trusted expression interpreter",
            "runtime_binding_prepared": False,
            "direct_om_request_prepared": False,
            "backend_runtime_invoked": False,
            "generated_wrapper_registered": False,
            "modelica_source_modified": False,
            "sampling": sampling.to_metadata(),
            "spec_provenance": dict(spec.provenance),
        },
    )


def _validate_time_metadata(
    spec: OMAnalyticExpressionWrapperGenerationSpec,
    sampling: OMExpressionWrapperEquivalenceSamplingSpec,
) -> None:
    if spec.source_time_unit != sampling.source_time_unit:
        raise OMExpressionWrapperEquivalenceError(
            "ambiguous time metadata: sampling source_time_unit does not match "
            "the X8 generation spec"
        )
    if spec.modelica_time_unit != sampling.modelica_time_unit:
        raise OMExpressionWrapperEquivalenceError(
            "ambiguous time metadata: sampling modelica_time_unit does not "
            "match the X8 generation spec"
        )
    expected_scale = _convert_time_value(
        1.0,
        source_unit=spec.modelica_time_unit,
        target_unit=spec.source_time_unit,
    )
    if not math.isclose(
        expected_scale,
        spec.time_scale_to_source,
        rel_tol=1e-12,
        abs_tol=1e-15,
    ):
        raise OMExpressionWrapperEquivalenceError(
            "ambiguous time metadata: time_scale_to_source does not match "
            "source_time_unit/modelica_time_unit conversion"
        )


def _sample_table_materialization_value(
    expr: ExprNode,
    *,
    source_time: float,
    source_time_unit: str,
    output_unit: Any,
    output_unit_text: str,
    unit_namespace: Mapping[str, Any],
) -> float:
    namespace: dict[str, Any] = {
        "pi": math.pi,
        "time": Q_(source_time, source_time_unit),
    }
    try:
        evaluated = evaluate_scalar_expr(
            expr,
            namespace,
            unit_namespace=unit_namespace,
        )
    except ExperimentSpecExpressionError as exc:
        raise OMExpressionWrapperEquivalenceError(
            "table-materialization interpreter rejected the expression: "
            f"{exc}"
        ) from exc
    return _value_magnitude(
        evaluated,
        output_unit=output_unit,
        output_unit_text=output_unit_text,
    )


def _sample_analytic_rendered_value(
    expr: ExprNode,
    *,
    modelica_time: float,
    spec: OMAnalyticExpressionWrapperGenerationSpec,
) -> float:
    def visit_node(node: ExprNode) -> float:
        if isinstance(node, NumberExpr):
            return _finite_float(node.value, "analytic numeric literal")
        if isinstance(node, QuantityExpr):
            if node.unit not in spec.quantity_unit_factors:
                raise OMExpressionWrapperEquivalenceError(
                    "analytic wrapper equivalence requires explicit unit "
                    f"normalization for quantity unit {node.unit!r}"
                )
            return _finite_float(
                node.value * spec.quantity_unit_factors[node.unit],
                f"analytic quantity literal {node.unit}",
            )
        if isinstance(node, SymbolExpr):
            if node.name == spec.time_symbol:
                return _finite_float(
                    spec.time_scale_to_source * modelica_time,
                    "analytic time symbol",
                )
            if node.name == "pi":
                return math.pi
            raise OMExpressionWrapperEquivalenceError(
                "analytic wrapper equivalence supports only the configured "
                f"time symbol and pi; unsupported symbol {node.name!r}"
            )
        if isinstance(node, UnaryExpr):
            value = visit_node(node.operand)
            if node.op == "+":
                return value
            if node.op == "-":
                return _finite_float(-value, "analytic unary expression")
            raise OMExpressionWrapperEquivalenceError(
                f"unsupported analytic unary operator {node.op!r}"
            )
        if isinstance(node, BinaryExpr):
            left = visit_node(node.left)
            right = visit_node(node.right)
            try:
                if node.op == "+":
                    value = left + right
                elif node.op == "-":
                    value = left - right
                elif node.op == "*":
                    value = left * right
                elif node.op == "/":
                    value = left / right
                elif node.op == "**":
                    value = left**right
                else:
                    raise OMExpressionWrapperEquivalenceError(
                        f"unsupported analytic binary operator {node.op!r}"
                    )
                return _finite_float(value, "analytic binary expression")
            except ZeroDivisionError as exc:
                raise OMExpressionWrapperEquivalenceError(
                    "analytic rendered expression divides by zero on the review grid"
                ) from exc
        if isinstance(node, CallExpr):
            if node.name in {"min", "max", "clip"}:
                raise OMExpressionWrapperEquivalenceError(
                    "analytic wrapper equivalence rejects discontinuity or "
                    f"branch helpers such as {node.name!r}"
                )
            if len(node.args) != 1:
                raise OMExpressionWrapperEquivalenceError(
                    f"analytic function {node.name!r} expects exactly one argument"
                )
            arg = visit_node(node.args[0])
            functions = {
                "exp": math.exp,
                "log": math.log,
                "sqrt": math.sqrt,
                "sin": math.sin,
                "cos": math.cos,
                "tan": math.tan,
            }
            function = functions.get(node.name)
            if function is None:
                raise OMExpressionWrapperEquivalenceError(
                    f"unsupported analytic expression function {node.name!r}"
                )
            try:
                return _finite_float(
                    function(arg),
                    f"analytic function {node.name!r}",
                )
            except (OverflowError, ValueError) as exc:
                raise OMExpressionWrapperEquivalenceError(
                    "analytic rendered expression produced a non-finite value "
                    "on the review grid"
                ) from exc
        raise OMExpressionWrapperEquivalenceError(
            f"unsupported trusted expression AST node: {type(node)!r}"
        )

    return visit_node(expr)


def _quantity_unit_namespace(expr: ExprNode) -> dict[str, Any]:
    units: dict[str, Any] = {}

    def visit(node: ExprNode) -> None:
        if isinstance(node, QuantityExpr):
            units.setdefault(node.unit, _parse_unit(node.unit, "quantity unit"))
            return
        for child in _children(node):
            visit(child)

    visit(expr)
    return units


def _children(node: ExprNode) -> tuple[ExprNode, ...]:
    return tuple(
        child
        for child in (
            getattr(node, "operand", None),
            getattr(node, "left", None),
            getattr(node, "right", None),
        )
        if isinstance(child, ExprNode)
    ) + tuple(getattr(node, "args", ()))


def _value_magnitude(
    value: Any,
    *,
    output_unit: Any,
    output_unit_text: str,
) -> float:
    try:
        if is_quantity(value):
            return _finite_float(
                value.to(output_unit).magnitude,
                "table-materialization value",
            )
        if bool((1.0 * output_unit).dimensionless):
            return _finite_float(value, "table-materialization value")
    except Exception as exc:
        raise OMExpressionWrapperEquivalenceError(
            "could not convert trusted table-materialization value to explicit "
            f"output_unit {output_unit_text!r}: {exc}"
        ) from exc
    raise OMExpressionWrapperEquivalenceError(
        "trusted table-materialization value is unitless but output_unit "
        f"{output_unit_text!r} is dimensional"
    )


def _parse_unit(value: str, field_name: str) -> Any:
    try:
        return ureg.parse_units(value)
    except Exception as exc:
        raise OMExpressionWrapperEquivalenceError(
            f"{field_name} must be a valid unit expression: {value!r}"
        ) from exc


def _convert_time_value(value: float, *, source_unit: str, target_unit: str) -> float:
    try:
        return _finite_float(
            Q_(value, source_unit).to(target_unit).magnitude,
            "converted time value",
        )
    except Exception as exc:
        raise OMExpressionWrapperEquivalenceError(
            f"could not convert time from {source_unit!r} to {target_unit!r}: {exc}"
        ) from exc


def _coerce_time_values(values: Sequence[float]) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)):
        raise OMExpressionWrapperEquivalenceError(
            "source_time_values must be a sequence of finite numbers"
        )
    try:
        sequence = tuple(
            _finite_float(value, "source_time_values") for value in values
        )
    except TypeError as exc:
        raise OMExpressionWrapperEquivalenceError(
            "source_time_values must be a sequence of finite numbers"
        ) from exc
    if not sequence:
        raise OMExpressionWrapperEquivalenceError(
            "source_time_values must contain at least one sample"
        )
    for previous, current in zip(sequence, sequence[1:], strict=False):
        if current < previous:
            raise OMExpressionWrapperEquivalenceError(
                "source_time_values must be monotonic increasing"
            )
    return sequence


def _relative_difference(table: float, analytic: float, absolute: float) -> float:
    scale = max(abs(table), abs(analytic))
    if scale == 0.0:
        return 0.0
    return _finite_float(absolute / scale, "relative difference")


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMExpressionWrapperEquivalenceError(
            f"{field_name} must be a non-empty string"
        )
    return value.strip()


def _require_nonnegative_finite_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise OMExpressionWrapperEquivalenceError(
            f"{field_name} must be a non-negative finite number"
        )
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        raise OMExpressionWrapperEquivalenceError(
            f"{field_name} must be a non-negative finite number"
        )
    return number


def _finite_float(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise OMExpressionWrapperEquivalenceError(
            f"{label} must be a finite number"
        ) from exc
    if not math.isfinite(result):
        raise OMExpressionWrapperEquivalenceError(f"{label} must be finite")
    return result


__all__ = [
    "EXPRESSION_WRAPPER_EQUIVALENCE_REVIEW_VERSION",
    "OMExpressionWrapperEquivalenceError",
    "OMExpressionWrapperEquivalenceReport",
    "OMExpressionWrapperEquivalenceSamplingSpec",
    "review_analytic_expression_wrapper_equivalence",
]
