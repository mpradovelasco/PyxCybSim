"""Pre-codegen lowering for declarative NONLINEAR/HYBRID specs v0.1.

This transitional module normalizes validated nonlinear parser IR into an
immutable in-memory representation. Nonlinear RHS, auxiliary, observable, and
hybrid residual expressions remain AST data. Only explicit hybrid K/B entries
are evaluated into nominal numeric arrays for dimensional and orientation
preflight.

Lowering does not generate Python source, create runtime callables, instantiate
model or matrix classes, enforce state constraints, or check algebraic
equivalence between the nonlinear RHS and a user-declared hybrid split.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

from core.ownSetting.units import ureg

from .expressions import BinaryExpr, ExprNode, NumberExpr, SymbolExpr, UnaryExpr
from .ir import MatrixEntrySpec, UnitSpec
from .nonlinear_ir import NonlinearModelSpec
from .nonlinear_validator import (
    NonlinearValidationReport,
    validate_nonlinear_model_spec,
)


@dataclass(frozen=True)
class LoweredExpressionSpec:
    """One preserved expression with project-neutral inferred-unit metadata.

    The expression AST is retained for later codegen. It is not evaluated over
    states, inputs, time, or trajectories, and no callable is created.
    """

    name: str
    source: str
    inferred_unit: str | None
    expr: ExprNode


@dataclass(frozen=True)
class LoweredHybridSpec:
    """Pre-codegen representation of an explicit user-declared hybrid split.

    ``K`` and ``B`` are nominal arrays used only for numeric and orientation
    preflight. They do not imply that later codegen may use fixed snapshots.
    Residual ``g`` expressions are preserved and never converted to callables.
    No LinMatrices or runtime hybrid model is created, and equivalence against
    the nonlinear RHS is intentionally not checked.
    """

    input_names: tuple[str, ...]
    K: Any
    B: Any
    g: Mapping[str, LoweredExpressionSpec]
    K_units: Mapping[str, str | None]
    B_units: Mapping[str, str | None]
    g_units: Mapping[str, str | None]


@dataclass(frozen=True)
class LoweredNonlinearModelSpec:
    """Immutable normalized NONLINEAR/HYBRID representation for later codegen.

    Lowering preserves declaration order, expression ASTs, canonical unit
    declarations, neutral unit strings, metadata, and optional nominal hybrid
    K/B arrays. It does not generate modules, create RHS/g callables, construct
    runtime model or matrix objects, or evaluate trajectories. State
    constraints remain metadata and never imply clipping or projection.
    """

    model_name: str
    version: Literal["0.1"]
    units: UnitSpec
    parameter_values: Mapping[str, float]
    parameter_units: Mapping[str, str | None]
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    aux: Mapping[str, LoweredExpressionSpec]
    rhs: Mapping[str, LoweredExpressionSpec]
    observables: Mapping[str, LoweredExpressionSpec]
    observable_units: Mapping[str, str | None]
    state_constraints: Mapping[str, str]
    hybrid: LoweredHybridSpec | None = None
    meta: Mapping[str, str] = field(default_factory=dict)
    validation_report: NonlinearValidationReport | None = None


class NonlinearModelSpecLoweringError(ValueError):
    """Raised when nonlinear pre-codegen normalization cannot complete.

    This error covers malformed canonical units, unresolved parameter-only
    hybrid expressions, and failed K/B canonical conversion. It never denotes
    code generation, runtime model construction, or simulation failure.
    """


def lower_nonlinear_model_spec(
    spec: NonlinearModelSpec,
    *,
    validate: bool = True,
) -> LoweredNonlinearModelSpec:
    """Lower a NONLINEAR v0.1 spec into a validated pre-codegen representation.

    Validation runs first by default. AUX, RHS, observable, and hybrid G
    expressions remain ordered AST records and are not evaluated. If an
    explicit hybrid split exists, its parameter-only K/B expressions are
    evaluated into nominal magnitudes in canonical ``1/time`` and
    ``amount/(input*time)`` units.

    The nominal arrays are preflight artifacts only; future codegen must remain
    parameterized. This function does not generate source, construct RHS/g
    callables, create NonLinModel, HybridLinNLModel, LinMatrices, or
    SimulationManager objects, enforce clipping, or check hybrid equivalence.
    """

    if not isinstance(spec, NonlinearModelSpec):
        raise NonlinearModelSpecLoweringError(
            f"expected NonlinearModelSpec, got {type(spec)!r}"
        )

    validation_report = validate_nonlinear_model_spec(spec) if validate else None
    canonical = _canonical_units(spec)
    parameter_quantities = _parameter_quantities(spec)

    aux = _lower_expressions(
        spec.aux,
        validation_report.aux_results if validation_report is not None else {},
        name_attr="name",
    )
    rhs = _lower_expressions(
        spec.rhs,
        validation_report.rhs_results if validation_report is not None else {},
        name_attr="state",
    )
    observables = _lower_expressions(
        spec.observables,
        validation_report.observable_results if validation_report is not None else {},
        name_attr="name",
    )

    hybrid = None
    if spec.hybrid is not None:
        hybrid = _lower_hybrid(
            spec,
            expected_k_unit=1 / canonical["time"],
            expected_b_unit=canonical["amount"]
            / (canonical["input"] * canonical["time"]),
            parameter_quantities=parameter_quantities,
            validation_report=validation_report,
        )

    return LoweredNonlinearModelSpec(
        model_name=spec.model_name,
        version=spec.version,
        units=spec.units,
        parameter_values={
            parameter.name: float(parameter.value) for parameter in spec.parameters
        },
        parameter_units={parameter.name: parameter.unit for parameter in spec.parameters},
        state_names=spec.state_names,
        input_names=spec.input_names,
        aux=aux,
        rhs=rhs,
        observables=observables,
        observable_units={
            name: expression.inferred_unit for name, expression in observables.items()
        },
        state_constraints={
            constraint.state: constraint.constraint for constraint in spec.state_constraints
        },
        hybrid=hybrid,
        meta=dict(spec.meta),
        validation_report=validation_report,
    )


def lower_model_spec_nonlinear(
    spec: NonlinearModelSpec,
    *,
    validate: bool = True,
) -> LoweredNonlinearModelSpec:
    """Compatibility alias for explicit nonlinear pre-codegen lowering."""

    return lower_nonlinear_model_spec(spec, validate=validate)


def _lower_hybrid(
    spec: NonlinearModelSpec,
    *,
    expected_k_unit: Any,
    expected_b_unit: Any,
    parameter_quantities: Mapping[str, Any],
    validation_report: NonlinearValidationReport | None,
) -> LoweredHybridSpec:
    hybrid = spec.hybrid
    if hybrid is None:
        raise NonlinearModelSpecLoweringError("expected an explicit hybrid specification")

    state_index = {name: index for index, name in enumerate(spec.state_names)}
    input_index = {name: index for index, name in enumerate(hybrid.input_names)}
    K = np.zeros((len(spec.state_names), len(spec.state_names)), dtype=float)
    B = np.zeros((len(spec.state_names), len(hybrid.input_names)), dtype=float)

    for entry in hybrid.K_entries:
        row = _lookup_index(state_index, entry.row, entry)
        col = _lookup_index(state_index, entry.col, entry)
        K[row, col] = _entry_magnitude(entry, expected_k_unit, parameter_quantities)

    for entry in hybrid.B_entries:
        row = _lookup_index(state_index, entry.row, entry)
        col = _lookup_index(input_index, entry.col, entry)
        B[row, col] = _entry_magnitude(entry, expected_b_unit, parameter_quantities)

    g = _lower_expressions(
        hybrid.g_entries,
        validation_report.hybrid_g_results if validation_report is not None else {},
        name_attr="state",
    )
    return LoweredHybridSpec(
        input_names=hybrid.input_names,
        K=K,
        B=B,
        g=g,
        K_units=(
            dict(validation_report.hybrid_k_units)
            if validation_report is not None
            else {f"K[{entry.row},{entry.col}]": None for entry in hybrid.K_entries}
        ),
        B_units=(
            dict(validation_report.hybrid_b_units)
            if validation_report is not None
            else {f"B[{entry.row},{entry.col}]": None for entry in hybrid.B_entries}
        ),
        g_units={name: expression.inferred_unit for name, expression in g.items()},
    )


def _lower_expressions(
    entries: tuple[Any, ...],
    validation_results: Mapping[str, Any],
    *,
    name_attr: str,
) -> dict[str, LoweredExpressionSpec]:
    lowered: dict[str, LoweredExpressionSpec] = {}
    for entry in entries:
        name = getattr(entry, name_attr)
        result = validation_results.get(name)
        lowered[name] = LoweredExpressionSpec(
            name=name,
            source=entry.source,
            inferred_unit=None if result is None else result.inferred_unit,
            expr=entry.expr,
        )
    return lowered


def _entry_magnitude(
    entry: MatrixEntrySpec,
    target_unit: Any,
    parameter_quantities: Mapping[str, Any],
) -> float:
    quantity = _eval_parameter_expr(entry.expr, parameter_quantities, source=entry.source)
    try:
        return float(quantity.to(target_unit).magnitude)
    except Exception as exc:
        raise NonlinearModelSpecLoweringError(
            f"could not convert {entry.matrix}[{entry.row},{entry.col}] = "
            f"{entry.source!r} to canonical unit {_unit_to_string(target_unit)!r}: {exc}"
        ) from exc


def _eval_parameter_expr(expr: ExprNode, symbols: Mapping[str, Any], *, source: str) -> Any:
    if isinstance(expr, NumberExpr):
        return float(expr.value) * ureg.dimensionless
    if isinstance(expr, SymbolExpr):
        try:
            return symbols[expr.name]
        except KeyError as exc:
            raise NonlinearModelSpecLoweringError(
                f"undefined parameter symbol {expr.name!r} while lowering {source!r}"
            ) from exc
    if isinstance(expr, UnaryExpr):
        operand = _eval_parameter_expr(expr.operand, symbols, source=source)
        return operand if expr.op == "+" else -operand
    if isinstance(expr, BinaryExpr):
        left = _eval_parameter_expr(expr.left, symbols, source=source)
        right = _eval_parameter_expr(expr.right, symbols, source=source)
        try:
            if expr.op == "+":
                return left + right
            if expr.op == "-":
                return left - right
            if expr.op == "*":
                return left * right
            if expr.op == "/":
                return left / right
        except Exception as exc:
            raise NonlinearModelSpecLoweringError(
                f"could not evaluate parameter-only expression {source!r}: {exc}"
            ) from exc
    raise NonlinearModelSpecLoweringError(f"unsupported expression node {type(expr)!r}")


def _canonical_units(spec: NonlinearModelSpec) -> dict[str, Any]:
    try:
        return {
            "time": ureg.parse_units(spec.units.time),
            "amount": ureg.parse_units(spec.units.amount),
            "input": ureg.parse_units(spec.units.input),
        }
    except Exception as exc:
        raise NonlinearModelSpecLoweringError(
            f"could not parse canonical units during nonlinear lowering: {exc}"
        ) from exc


def _parameter_quantities(spec: NonlinearModelSpec) -> dict[str, Any]:
    quantities: dict[str, Any] = {}
    for parameter in spec.parameters:
        try:
            unit = (
                ureg.dimensionless
                if parameter.unit is None
                else ureg.parse_units(parameter.unit)
            )
        except Exception as exc:
            raise NonlinearModelSpecLoweringError(
                f"could not parse unit for parameter {parameter.name!r}: {exc}"
            ) from exc
        quantities[parameter.name] = float(parameter.value) * unit
    return quantities


def _lookup_index(
    index: Mapping[str, int],
    name: str,
    entry: MatrixEntrySpec,
) -> int:
    try:
        return index[name]
    except KeyError as exc:
        raise NonlinearModelSpecLoweringError(
            f"{entry.matrix}[{entry.row},{entry.col}] references undeclared name {name!r}"
        ) from exc


def _unit_to_string(unit: Any) -> str:
    return "dimensionless" if (1 * unit).dimensionless else str(unit)
