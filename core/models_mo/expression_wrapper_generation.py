"""Analytic Direct OM wrapper artifact generation from trusted expression ASTs.

This module renders a deliberately small subset of the experiment expression
AST to generated Modelica source. It does not parse user expression strings,
execute Python callables, mutate model source, register wrappers, bind specs,
or run OpenModelica.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from core.scenarios.experiment_specs.expressions import (
    BinaryExpr,
    CallExpr,
    ExprNode,
    NumberExpr,
    QuantityExpr,
    SymbolExpr,
    UnaryExpr,
)

from .om_wrapper_registry import OMWrapperResultMapping
from .wrapper_generation import (
    GeneratedOMWrapperPackageArtifact,
    OMWrapperGenerationError,
    write_generated_wrapper_package_artifact,
)


EXPRESSION_WRAPPER_GENERATOR_VERSION = (
    "pyxcybsim-om-expression-wrapper-generation-v1"
)

_MODELICA_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MODELICA_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$"
)
_APPROVED_SMOOTH_FUNCTIONS: Mapping[str, str] = {
    "exp": "Modelica.Math.exp",
    "log": "Modelica.Math.log",
    "sqrt": "Modelica.Math.sqrt",
    "sin": "Modelica.Math.sin",
    "cos": "Modelica.Math.cos",
    "tan": "Modelica.Math.tan",
}
_DISCONTINUITY_HELPERS = frozenset({"min", "max", "clip"})


class OMExpressionWrapperGenerationError(OMWrapperGenerationError):
    """Raised when analytic expression wrapper generation is invalid."""


@dataclass(frozen=True)
class OMAnalyticExpressionWrapperGenerationSpec:
    """Structured source data for one generated analytic expression wrapper."""

    spec_id: str
    wrapper_class: str
    expression: ExprNode
    quantity_unit_factors: Mapping[str, float] = field(default_factory=dict)
    time_symbol: str = "time"
    source_time_unit: str = "s"
    modelica_time_unit: str = "s"
    time_scale_to_source: float = 1.0
    output_variable: str = "y"
    result_mappings: Sequence[OMWrapperResultMapping] = ()
    relative_package_dir: str | Path | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)
    rendered_modelica_expression: str = field(init=False)
    referenced_symbols: tuple[str, ...] = field(init=False)
    quantity_units: tuple[str, ...] = field(init=False)

    def __post_init__(self) -> None:
        spec_id = _require_safe_id(self.spec_id, "spec_id")
        package_name, model_name = _split_generated_wrapper_class(
            self.wrapper_class
        )
        if not isinstance(self.expression, ExprNode):
            raise OMExpressionWrapperGenerationError(
                "expression must be a trusted ExprNode, not source text or a callable"
            )
        if callable(self.expression):
            raise OMExpressionWrapperGenerationError(
                "expression must be a trusted ExprNode, not a Python callable"
            )
        output_variable = _require_modelica_identifier(
            self.output_variable,
            "output_variable",
        )
        time_symbol = _require_modelica_identifier(self.time_symbol, "time_symbol")
        source_time_unit = _require_non_empty_text(
            self.source_time_unit,
            "source_time_unit",
        )
        modelica_time_unit = _require_non_empty_text(
            self.modelica_time_unit,
            "modelica_time_unit",
        )
        time_scale_to_source = _require_positive_finite_number(
            self.time_scale_to_source,
            "time_scale_to_source",
        )
        quantity_unit_factors = _coerce_quantity_unit_factors(
            self.quantity_unit_factors
        )
        rendered, referenced_symbols, quantity_units = _render_modelica_expr(
            self.expression,
            time_symbol=time_symbol,
            time_scale_to_source=time_scale_to_source,
            quantity_unit_factors=quantity_unit_factors,
        )
        result_mappings = _coerce_result_mappings(
            self.result_mappings,
            output_variable=output_variable,
        )

        object.__setattr__(self, "spec_id", spec_id)
        object.__setattr__(self, "wrapper_class", f"{package_name}.{model_name}")
        object.__setattr__(
            self,
            "quantity_unit_factors",
            MappingProxyType(quantity_unit_factors),
        )
        object.__setattr__(self, "time_symbol", time_symbol)
        object.__setattr__(self, "source_time_unit", source_time_unit)
        object.__setattr__(self, "modelica_time_unit", modelica_time_unit)
        object.__setattr__(self, "time_scale_to_source", time_scale_to_source)
        object.__setattr__(self, "output_variable", output_variable)
        object.__setattr__(self, "result_mappings", result_mappings)
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "rendered_modelica_expression", rendered)
        object.__setattr__(self, "referenced_symbols", referenced_symbols)
        object.__setattr__(self, "quantity_units", quantity_units)

    @property
    def package_name(self) -> str:
        """Return the generated top-level Modelica package name."""

        return self.wrapper_class.split(".", maxsplit=1)[0]

    @property
    def model_name(self) -> str:
        """Return the generated Modelica model name inside the package."""

        return self.wrapper_class.split(".", maxsplit=1)[1]

    def to_metadata(self) -> dict[str, Any]:
        """Return JSON-like metadata for the analytic wrapper source spec."""

        return {
            "spec_id": self.spec_id,
            "wrapper_class": self.wrapper_class,
            "package_name": self.package_name,
            "model_name": self.model_name,
            "expression_backend": "analytic_modelica",
            "approved_ast_subset": "numeric_quantity_time_arithmetic_smooth_math",
            "rendered_modelica_expression": self.rendered_modelica_expression,
            "time_symbol": self.time_symbol,
            "source_time_unit": self.source_time_unit,
            "modelica_time_unit": self.modelica_time_unit,
            "time_scale_to_source": self.time_scale_to_source,
            "quantity_unit_factors": dict(self.quantity_unit_factors),
            "quantity_units": list(self.quantity_units),
            "referenced_symbols": list(self.referenced_symbols),
            "output_variable": self.output_variable,
            "result_mappings": [
                mapping.to_metadata() for mapping in self.result_mappings
            ],
            "relative_package_dir": (
                Path(self.relative_package_dir).as_posix()
                if self.relative_package_dir is not None
                else self.package_name
            ),
            "provenance": dict(self.provenance),
        }


def render_analytic_expression_wrapper_package(
    spec: OMAnalyticExpressionWrapperGenerationSpec,
) -> str:
    """Render deterministic Modelica source for an approved analytic AST."""

    if not isinstance(spec, OMAnalyticExpressionWrapperGenerationSpec):
        raise OMExpressionWrapperGenerationError(
            "spec must be an OMAnalyticExpressionWrapperGenerationSpec"
        )
    lines = [
        "within;",
        "",
        f"package {spec.package_name}",
        "  \"Generated PyxCybSim Direct OM analytic expression wrapper "
        f"({EXPRESSION_WRAPPER_GENERATOR_VERSION}).\"",
        "",
        f"  model {spec.model_name}",
        f"    \"Expose approved analytic expression as {spec.output_variable}.\"",
        f"    output Real {spec.output_variable};",
        "  equation",
        f"    {spec.output_variable} = {spec.rendered_modelica_expression};",
        f"  end {spec.model_name};",
        f"end {spec.package_name};",
        "",
    ]
    return "\n".join(lines)


def generate_analytic_expression_wrapper_package(
    spec: OMAnalyticExpressionWrapperGenerationSpec,
    *,
    output_root: str | Path,
    overwrite: bool = False,
) -> GeneratedOMWrapperPackageArtifact:
    """Write a deterministic analytic wrapper package under ``output_root``."""

    if not isinstance(spec, OMAnalyticExpressionWrapperGenerationSpec):
        raise OMExpressionWrapperGenerationError(
            "spec must be an OMAnalyticExpressionWrapperGenerationSpec"
        )
    source_text = render_analytic_expression_wrapper_package(spec)
    try:
        return write_generated_wrapper_package_artifact(
            source_text=source_text,
            output_root=output_root,
            relative_package_dir=spec.relative_package_dir,
            default_package_name=spec.package_name,
            source_spec_metadata=spec.to_metadata(),
            generator_version=EXPRESSION_WRAPPER_GENERATOR_VERSION,
            phase="External Layer vNext Phase X8",
            overwrite=overwrite,
            provenance={
                "phase": "External Layer vNext Phase X8",
                "artifact_policy": "caller_supplied_controlled_output_root",
                "runtime_binding": "not automatic; review and bind explicitly",
                "table_equivalence": "not asserted by generation",
                "existing_modelica_source_modified": False,
            },
        )
    except OMWrapperGenerationError as exc:
        raise OMExpressionWrapperGenerationError(str(exc)) from exc


def _render_modelica_expr(
    expr: ExprNode,
    *,
    time_symbol: str,
    time_scale_to_source: float,
    quantity_unit_factors: Mapping[str, float],
) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    referenced_symbols: list[str] = []
    quantity_units: list[str] = []

    def add_symbol(name: str) -> None:
        if name not in referenced_symbols:
            referenced_symbols.append(name)

    def add_unit(unit: str) -> None:
        if unit not in quantity_units:
            quantity_units.append(unit)

    def render(node: ExprNode) -> str:
        if isinstance(node, NumberExpr):
            return _format_modelica_number(node.value, "numeric literal")
        if isinstance(node, QuantityExpr):
            unit = _require_non_empty_text(node.unit, "quantity unit")
            if unit not in quantity_unit_factors:
                raise OMExpressionWrapperGenerationError(
                    "quantity literal requires an explicit unit normalization "
                    f"factor before analytic Modelica rendering: {unit!r}"
                )
            add_unit(unit)
            return _format_modelica_number(
                node.value * quantity_unit_factors[unit],
                f"quantity literal {unit}",
            )
        if isinstance(node, SymbolExpr):
            name = _require_modelica_identifier(node.name, "symbol")
            add_symbol(name)
            if name == time_symbol:
                if time_scale_to_source == 1.0:
                    return "time"
                scale = _format_modelica_number(
                    time_scale_to_source,
                    "time_scale_to_source",
                )
                return f"({scale} * time)"
            if name == "pi":
                return "Modelica.Constants.pi"
            raise OMExpressionWrapperGenerationError(
                "analytic wrappers support only the configured time symbol "
                f"and pi; unsupported symbol {name!r}"
            )
        if isinstance(node, UnaryExpr):
            if node.op not in {"+", "-"}:
                raise OMExpressionWrapperGenerationError(
                    f"unsupported unary expression operator {node.op!r}"
                )
            return f"({node.op}{render(node.operand)})"
        if isinstance(node, BinaryExpr):
            if node.op not in {"+", "-", "*", "/", "**"}:
                raise OMExpressionWrapperGenerationError(
                    f"unsupported binary expression operator {node.op!r}"
                )
            op = "^" if node.op == "**" else node.op
            return f"({render(node.left)} {op} {render(node.right)})"
        if isinstance(node, CallExpr):
            name = _require_modelica_identifier(node.name, "function name")
            if name in _DISCONTINUITY_HELPERS:
                raise OMExpressionWrapperGenerationError(
                    "analytic wrappers reject discontinuity or branch helpers "
                    f"such as {name!r}; use table lowering or an explicit "
                    "reviewed wrapper instead"
                )
            modelica_function = _APPROVED_SMOOTH_FUNCTIONS.get(name)
            if modelica_function is None:
                raise OMExpressionWrapperGenerationError(
                    f"unsupported analytic expression function {name!r}"
                )
            if len(node.args) != 1:
                raise OMExpressionWrapperGenerationError(
                    f"analytic function {name!r} expects exactly one argument"
                )
            return f"{modelica_function}({render(node.args[0])})"
        raise OMExpressionWrapperGenerationError(
            f"unsupported trusted expression AST node: {type(node)!r}"
        )

    rendered = render(expr)
    return rendered, tuple(referenced_symbols), tuple(quantity_units)


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a non-empty string"
        )
    return value.strip()


def _require_safe_id(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if "/" in text or "\\" in text or ".." in text:
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must not contain path separators or '..'"
        )
    return text


def _require_modelica_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_REFERENCE.fullmatch(text):
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a Modelica reference"
        )
    return text


def _require_modelica_identifier(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_IDENTIFIER.fullmatch(text):
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a Modelica identifier"
        )
    return text


def _split_generated_wrapper_class(value: object) -> tuple[str, str]:
    wrapper_class = _require_modelica_reference(value, "wrapper_class")
    parts = wrapper_class.split(".")
    if len(parts) != 2:
        raise OMExpressionWrapperGenerationError(
            "wrapper_class must be a two-part generated package reference "
            "like 'GeneratedExpressionWrappers.AnalyticSignal'"
        )
    return parts[0], parts[1]


def _require_positive_finite_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a positive finite number"
        )
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a positive finite number"
        )
    return number


def _format_modelica_number(value: object, field_name: str) -> str:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a finite numeric value"
        )
    number = float(value)
    if not math.isfinite(number):
        raise OMExpressionWrapperGenerationError(
            f"{field_name} must be a finite numeric value"
        )
    return format(number, ".17g")


def _coerce_quantity_unit_factors(values: Mapping[str, float]) -> dict[str, float]:
    if not isinstance(values, Mapping):
        raise OMExpressionWrapperGenerationError(
            "quantity_unit_factors must be an explicit mapping"
        )
    factors: dict[str, float] = {}
    for unit, factor in values.items():
        unit_text = _require_non_empty_text(unit, "quantity unit")
        factors[unit_text] = _require_positive_finite_number(
            factor,
            f"normalization factor for {unit_text!r}",
        )
    return factors


def _coerce_result_mappings(
    values: Sequence[OMWrapperResultMapping],
    *,
    output_variable: str,
) -> tuple[OMWrapperResultMapping, ...]:
    if not values:
        return (OMWrapperResultMapping(output_variable, output_alias=output_variable),)
    if isinstance(values, (str, bytes)):
        raise OMExpressionWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMExpressionWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        ) from exc
    if len(sequence) != 1:
        raise OMExpressionWrapperGenerationError(
            "analytic expression wrapper generation supports one result mapping"
        )
    mapping = sequence[0]
    if not isinstance(mapping, OMWrapperResultMapping):
        raise OMExpressionWrapperGenerationError(
            "result_mappings must be OMWrapperResultMapping instances"
        )
    if mapping.modelica_variable != output_variable:
        raise OMExpressionWrapperGenerationError(
            "result_mappings must target the generated output_variable"
        )
    return sequence


__all__ = [
    "EXPRESSION_WRAPPER_GENERATOR_VERSION",
    "OMAnalyticExpressionWrapperGenerationSpec",
    "OMExpressionWrapperGenerationError",
    "generate_analytic_expression_wrapper_package",
    "render_analytic_expression_wrapper_package",
]
