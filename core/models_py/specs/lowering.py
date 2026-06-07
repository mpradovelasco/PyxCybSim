"""In-memory lowering for validated declarative model specifications v0.1.

Lowering is the step after parsing and dimensional validation: it evaluates
parameter-only K/B expressions into numeric arrays whose magnitudes are in the
canonical units declared by the model specification. The result is a lightweight
in-memory representation suitable for future compiler or code-generation work.

This module intentionally does not write Python files, generate model modules,
create LinMatrices, create LinModel objects, or connect to simulation,
scenario, dataset, notebook, or metric layers. Keeping this intermediate layer
small makes later code generation easier to audit and keeps unit conversion
separate from numerical model integration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping

import numpy as np

from core.ownSetting.units import ureg

from .expressions import BinaryExpr, ExprNode, NumberExpr, SymbolExpr, UnaryExpr
from .ir import (
    LinearModelSpec,
    LinearVariantSpec,
    MatrixEntrySpec,
    NonlinearModelSpec,
    UnitSpec,
)
from .validator import (
    NonlinearValidationReport,
    ValidationReport,
    infer_expr_unit,
    validate_linear_model_spec,
    validate_nonlinear_model_spec,
)


@dataclass(frozen=True)
class LoweredLinearVariant:
    """Numeric in-memory realization of one LINEAR variant.

    ``K`` and ``B`` are numeric arrays of magnitudes in the model's canonical
    units. For K this means ``1 / time``. For B this means
    ``amount / (input * time)``, so B is dimensionless when the input unit is
    ``amount / time``. ``state_names`` and ``input_names`` preserve declaration
    order and therefore define the row/column lookup convention:
    ``K[row, col] = K[destination, origin]``.

    Observables are not lowered to C matrices in this step. Their source
    expressions remain in the parsed IR, while this object carries inferred
    observable unit strings from validation for downstream metadata.
    """

    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    K: Any
    B: Any
    observable_values: Mapping[str, Any] = field(default_factory=dict)
    observable_units: Mapping[str, str | None] = field(default_factory=dict)


@dataclass(frozen=True)
class LoweredLinearModelSpec:
    """Compiled in-memory numeric representation of a LINEAR spec.

    Lowering evaluates the validated declarative IR into numeric K/B arrays but
    stops before code generation or integration with model runtime classes.
    ``parameter_values`` are the declared numeric magnitudes, and
    ``parameter_units`` preserve project-neutral unit strings (or ``None`` for
    dimensionless parameters). ``validation_report`` is attached when lowering
    was run with validation enabled so future stages can reuse unit metadata
    without revalidating or re-parsing source strings.

    This object is not a LinMatrices or LinModel instance. It is an intermediate
    artifact for keeping later code-generation and integration steps small,
    explicit, and testable.
    """

    model_name: str
    version: Literal["0.1"]
    parameter_values: Mapping[str, float]
    parameter_units: Mapping[str, str | None]
    core: LoweredLinearVariant
    extended: LoweredLinearVariant
    units: UnitSpec
    validation_report: ValidationReport | None = None


class ModelSpecLoweringError(ValueError):
    """Raised when numeric in-memory lowering cannot complete.

    Lowering errors represent failures after parsing, such as a missing
    parameter symbol during expression evaluation, incompatible unit conversion
    when validation is disabled, or an unsupported expression node. They do not
    represent code-generation, LinModel construction, or simulation failures,
    because those stages are outside this layer.
    """


def lower_model_spec(
    spec: LinearModelSpec,
    *,
    validate: bool = True,
) -> LoweredLinearModelSpec:
    """Lower a parsed model specification using the currently supported backend.

    This dispatcher exists so future nonlinear or hybrid lowering paths can be
    added without replacing the public entry point. Today it accepts only
    ``LinearModelSpec`` and delegates to ``lower_linear_model_spec``.
    """

    if isinstance(spec, LinearModelSpec):
        return lower_linear_model_spec(spec, validate=validate)
    raise ModelSpecLoweringError(
        f"lower_model_spec currently supports LinearModelSpec only, got {type(spec)!r}"
    )


def lower_linear_model_spec(
    spec: LinearModelSpec,
    *,
    validate: bool = True,
) -> LoweredLinearModelSpec:
    """Lower a LINEAR v0.1 spec to numeric in-memory K/B arrays.

    Lowering means evaluating the already parsed expression AST into numerical
    magnitudes under the canonical units declared by the specification. If
    ``validate`` is true, dimensional validation runs first and its
    ``ValidationReport`` is attached to the lowered object. K entries are
    converted to ``1 / time`` magnitudes, B entries to
    ``amount / (input * time)`` magnitudes, and undeclared K/B entries are
    filled with zero.

    This function does not generate Python model files, instantiate LinMatrices
    or LinModel, create SimulationManager inputs, or classify observables. It is
    an in-memory numeric lowering stage that exists to keep later codegen small
    and safe: after this step, codegen can consume explicit arrays and metadata
    instead of re-evaluating DSL expressions.
    """

    if not isinstance(spec, LinearModelSpec):
        raise ModelSpecLoweringError(f"expected LinearModelSpec, got {type(spec)!r}")

    validation_report = validate_linear_model_spec(spec) if validate else None
    canonical = _canonical_units(spec)
    parameter_quantities = _parameter_quantities(spec)
    expected_k_unit = 1 / canonical["time"]
    expected_b_unit = canonical["amount"] / (canonical["input"] * canonical["time"])

    core = _lower_variant(
        spec.core,
        expected_k_unit=expected_k_unit,
        expected_b_unit=expected_b_unit,
        parameter_quantities=parameter_quantities,
        observable_units=(
            dict(validation_report.core_observable_units)
            if validation_report is not None
            else _infer_observable_units(spec.core, canonical["amount"], parameter_quantities)
        ),
    )
    extended = _lower_variant(
        spec.extended,
        expected_k_unit=expected_k_unit,
        expected_b_unit=expected_b_unit,
        parameter_quantities=parameter_quantities,
        observable_units=(
            dict(validation_report.extended_observable_units)
            if validation_report is not None
            else _infer_observable_units(spec.extended, canonical["amount"], parameter_quantities)
        ),
    )

    return LoweredLinearModelSpec(
        model_name=spec.model_name,
        version=spec.version,
        parameter_values={parameter.name: float(parameter.value) for parameter in spec.parameters},
        parameter_units={parameter.name: parameter.unit for parameter in spec.parameters},
        core=core,
        extended=extended,
        units=spec.units,
        validation_report=validation_report,
    )


def _lower_variant(
    variant: LinearVariantSpec,
    *,
    expected_k_unit: Any,
    expected_b_unit: Any,
    parameter_quantities: Mapping[str, Any],
    observable_units: Mapping[str, str | None],
) -> LoweredLinearVariant:
    n_states = len(variant.state_names)
    n_inputs = len(variant.input_names)
    state_index = {name: idx for idx, name in enumerate(variant.state_names)}
    input_index = {name: idx for idx, name in enumerate(variant.input_names)}
    K = np.zeros((n_states, n_states), dtype=float)
    B = np.zeros((n_states, n_inputs), dtype=float)

    for entry in variant.K_entries:
        row = _lookup_index(state_index, entry.row, entry)
        col = _lookup_index(state_index, entry.col, entry)
        K[row, col] = _entry_magnitude(entry, expected_k_unit, parameter_quantities)

    for entry in variant.B_entries:
        row = _lookup_index(state_index, entry.row, entry)
        col = _lookup_index(input_index, entry.col, entry)
        B[row, col] = _entry_magnitude(entry, expected_b_unit, parameter_quantities)

    return LoweredLinearVariant(
        state_names=variant.state_names,
        input_names=variant.input_names,
        K=K,
        B=B,
        observable_values={},
        observable_units=dict(observable_units),
    )


def _entry_magnitude(
    entry: MatrixEntrySpec,
    target_unit: Any,
    parameter_quantities: Mapping[str, Any],
) -> float:
    quantity = _eval_expr(entry.expr, parameter_quantities, source=entry.source)
    try:
        return float(quantity.to(target_unit).magnitude)
    except Exception as exc:
        raise ModelSpecLoweringError(
            f"could not convert {entry.matrix}[{entry.row},{entry.col}] = {entry.source!r} "
            f"to canonical unit {_unit_to_string(target_unit)!r}: {exc}"
        ) from exc


def _eval_expr(expr: ExprNode, symbols: Mapping[str, Any], *, source: str) -> Any:
    if isinstance(expr, NumberExpr):
        return float(expr.value) * ureg.dimensionless
    if isinstance(expr, SymbolExpr):
        try:
            return symbols[expr.name]
        except KeyError as exc:
            raise ModelSpecLoweringError(
                f"undefined symbol {expr.name!r} while lowering expression {source!r}"
            ) from exc
    if isinstance(expr, UnaryExpr):
        operand = _eval_expr(expr.operand, symbols, source=source)
        return operand if expr.op == "+" else -operand
    if isinstance(expr, BinaryExpr):
        left = _eval_expr(expr.left, symbols, source=source)
        right = _eval_expr(expr.right, symbols, source=source)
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
            raise ModelSpecLoweringError(
                f"could not evaluate expression {source!r}: {exc}"
            ) from exc
    raise ModelSpecLoweringError(f"unsupported expression node {type(expr)!r}")


def _canonical_units(spec: LinearModelSpec) -> dict[str, Any]:
    try:
        return {
            "time": ureg.parse_units(spec.units.time),
            "amount": ureg.parse_units(spec.units.amount),
            "input": ureg.parse_units(spec.units.input),
        }
    except Exception as exc:
        raise ModelSpecLoweringError(f"could not parse canonical units during lowering: {exc}") from exc


def _parameter_quantities(spec: LinearModelSpec) -> dict[str, Any]:
    quantities: dict[str, Any] = {}
    for parameter in spec.parameters:
        try:
            unit = ureg.dimensionless if parameter.unit is None else ureg.parse_units(parameter.unit)
        except Exception as exc:
            raise ModelSpecLoweringError(
                f"could not parse unit for parameter {parameter.name!r}: {exc}"
            ) from exc
        quantities[parameter.name] = float(parameter.value) * unit
    return quantities


def _infer_observable_units(
    variant: LinearVariantSpec,
    amount_unit: Any,
    parameter_quantities: Mapping[str, Any],
) -> dict[str, str | None]:
    symbol_units = {name: quantity.units for name, quantity in parameter_quantities.items()}
    symbol_units.update({name: amount_unit for name in variant.state_names})
    units: dict[str, str | None] = {}
    for observable in variant.observables:
        try:
            units[observable.name] = _unit_to_string(infer_expr_unit(observable.expr, symbol_units))
        except Exception:
            units[observable.name] = None
    return units


def _lookup_index(index: Mapping[str, int], name: str, entry: MatrixEntrySpec) -> int:
    try:
        return index[name]
    except KeyError as exc:
        raise ModelSpecLoweringError(
            f"{entry.matrix}[{entry.row},{entry.col}] references undeclared name {name!r}"
        ) from exc


def _unit_to_string(unit: Any) -> str:
    return "dimensionless" if (1 * unit).dimensionless else str(unit)


# NONLINEAR/HYBRID v0.1 pre-codegen lowering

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
    canonical = _nl_canonical_units(spec)
    parameter_quantities = _nl_parameter_quantities(spec)

    aux = _nl_lower_expressions(
        spec.aux,
        validation_report.aux_results if validation_report is not None else {},
        name_attr="name",
    )
    rhs = _nl_lower_expressions(
        spec.rhs,
        validation_report.rhs_results if validation_report is not None else {},
        name_attr="state",
    )
    observables = _nl_lower_expressions(
        spec.observables,
        validation_report.observable_results if validation_report is not None else {},
        name_attr="name",
    )

    hybrid = None
    if spec.hybrid is not None:
        hybrid = _nl_lower_hybrid(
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


def _nl_lower_hybrid(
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
        row = _nl_lookup_index(state_index, entry.row, entry)
        col = _nl_lookup_index(state_index, entry.col, entry)
        K[row, col] = _nl_entry_magnitude(entry, expected_k_unit, parameter_quantities)

    for entry in hybrid.B_entries:
        row = _nl_lookup_index(state_index, entry.row, entry)
        col = _nl_lookup_index(input_index, entry.col, entry)
        B[row, col] = _nl_entry_magnitude(entry, expected_b_unit, parameter_quantities)

    g = _nl_lower_expressions(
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


def _nl_lower_expressions(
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


def _nl_entry_magnitude(
    entry: MatrixEntrySpec,
    target_unit: Any,
    parameter_quantities: Mapping[str, Any],
) -> float:
    quantity = _nl_eval_parameter_expr(entry.expr, parameter_quantities, source=entry.source)
    try:
        return float(quantity.to(target_unit).magnitude)
    except Exception as exc:
        raise NonlinearModelSpecLoweringError(
            f"could not convert {entry.matrix}[{entry.row},{entry.col}] = "
            f"{entry.source!r} to canonical unit {_nl_unit_to_string(target_unit)!r}: {exc}"
        ) from exc


def _nl_eval_parameter_expr(expr: ExprNode, symbols: Mapping[str, Any], *, source: str) -> Any:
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
        operand = _nl_eval_parameter_expr(expr.operand, symbols, source=source)
        return operand if expr.op == "+" else -operand
    if isinstance(expr, BinaryExpr):
        left = _nl_eval_parameter_expr(expr.left, symbols, source=source)
        right = _nl_eval_parameter_expr(expr.right, symbols, source=source)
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


def _nl_canonical_units(spec: NonlinearModelSpec) -> dict[str, Any]:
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


def _nl_parameter_quantities(spec: NonlinearModelSpec) -> dict[str, Any]:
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


def _nl_lookup_index(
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


def _nl_unit_to_string(unit: Any) -> str:
    return "dimensionless" if (1 * unit).dimensionless else str(unit)
