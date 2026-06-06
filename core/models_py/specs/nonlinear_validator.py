"""Dimensional validation for declarative NONLINEAR/HYBRID specs v0.1.

This transitional module validates the immutable parser IR from
``nonlinear_ir.py`` while remaining separate from lowering, code generation,
and runtime model construction. Unit-registry objects are internal details;
public reports expose normalized strings and immutable issue/result records.

Validation does not evaluate trajectories, build RHS or residual callables,
construct numeric K/B matrices, enforce state constraints, or check algebraic
equivalence between the nonlinear RHS and an explicit hybrid split.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping

from core.ownSetting.units import ureg

from .expressions import BinaryExpr, ExprNode, NumberExpr, SymbolExpr, UnaryExpr
from .ir import MatrixEntrySpec, ObservableSpec
from .nonlinear_ir import GEntrySpec, NonlinearModelSpec, RhsSpec


@dataclass(frozen=True)
class NonlinearValidationIssue:
    """One project-neutral nonlinear dimensional-validation finding.

    Issues describe dimensional or defensive structural failures only. They do
    not represent numerical trajectories, runtime behavior, clipping, lowering,
    code generation, or hybrid equivalence analysis.
    """

    severity: Literal["error", "warning", "info"]
    code: str
    message: str
    section: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class NonlinearExpressionValidationResult:
    """Normalized dimensional metadata for one declarative expression.

    ``inferred_unit`` is a project-neutral string or ``None`` when inference
    failed. No expression values are evaluated and no callable is constructed.
    """

    name: str
    inferred_unit: str | None
    issues: tuple[NonlinearValidationIssue, ...] = ()


@dataclass(frozen=True)
class NonlinearValidationReport:
    """Immutable report from NONLINEAR/HYBRID dimensional validation.

    The report contains normalized unit strings and findings for auxiliaries,
    RHS entries, observables, and explicit hybrid K/B/G declarations. It never
    contains trajectories, callables, numeric matrices, generated source, or
    runtime model objects. State constraints remain semantic metadata only and
    do not imply clipping. Hybrid algebraic equivalence is not checked.
    """

    issues: tuple[NonlinearValidationIssue, ...] = ()
    parameter_units: Mapping[str, str | None] = field(default_factory=dict)
    canonical_units: Mapping[str, str | None] = field(default_factory=dict)
    aux_results: Mapping[str, NonlinearExpressionValidationResult] = field(default_factory=dict)
    rhs_results: Mapping[str, NonlinearExpressionValidationResult] = field(default_factory=dict)
    observable_results: Mapping[str, NonlinearExpressionValidationResult] = field(
        default_factory=dict
    )
    hybrid_g_results: Mapping[str, NonlinearExpressionValidationResult] = field(
        default_factory=dict
    )
    hybrid_k_units: Mapping[str, str | None] = field(default_factory=dict)
    hybrid_b_units: Mapping[str, str | None] = field(default_factory=dict)

    @property
    def errors(self) -> tuple[NonlinearValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[NonlinearValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "warning")

    @property
    def ok(self) -> bool:
        return not self.errors


class NonlinearModelSpecValidationError(ValueError):
    """Raised when nonlinear dimensional validation finds blocking errors.

    The attached ``report`` remains project-neutral. Raising this exception does
    not evaluate trajectories, create numeric K/B matrices, generate code,
    instantiate runtime models, or apply state clipping.
    """

    def __init__(self, report: NonlinearValidationReport) -> None:
        self.report = report
        super().__init__(_format_validation_error_message(report.errors))


def validate_nonlinear_model_spec(
    spec: NonlinearModelSpec,
    *,
    raise_on_error: bool = True,
) -> NonlinearValidationReport:
    """Validate dimensions of a parsed NONLINEAR v0.1 specification.

    This validator parses canonical/parameter units, infers auxiliary and
    observable units, requires RHS and explicit hybrid G expressions to have
    ``amount/time`` dimension, and checks explicit hybrid K/B coefficients.

    It performs dimensional validation only: trajectories are not evaluated,
    RHS/residual callables and numeric K/B matrices are not constructed, and no
    code or runtime models are generated. ``STATE CONSTRAINTS`` are metadata
    only and never imply clipping. The user-declared hybrid split is validated
    dimensionally but is not compared algebraically with the nonlinear RHS.
    """

    if not isinstance(spec, NonlinearModelSpec):
        issue = NonlinearValidationIssue(
            severity="error",
            code="E_NL_INTERNAL_SPEC",
            message=f"expected NonlinearModelSpec, got {type(spec)!r}",
        )
        report = NonlinearValidationReport(issues=(issue,))
        if raise_on_error:
            raise NonlinearModelSpecValidationError(report)
        return report

    issues: list[NonlinearValidationIssue] = []
    canonical_units = _parse_canonical_units(spec, issues)
    parameter_units = _parse_parameter_units(spec, issues)
    time_unit = canonical_units.get("time")
    amount_unit = canonical_units.get("amount")
    input_unit = canonical_units.get("input")

    if time_unit is not None and amount_unit is not None and input_unit is not None:
        expected_input_unit = amount_unit / time_unit
        if not _compatible(input_unit, expected_input_unit):
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_INPUT_UNIT",
                    message=(
                        f"input unit {_unit_to_string(input_unit)!r} must be compatible with "
                        f"amount/time {_unit_to_string(expected_input_unit)!r}"
                    ),
                    section="UNITS",
                    source=spec.units.input,
                )
            )

    aux_results: dict[str, NonlinearExpressionValidationResult] = {}
    rhs_results: dict[str, NonlinearExpressionValidationResult] = {}
    observable_results: dict[str, NonlinearExpressionValidationResult] = {}
    hybrid_g_results: dict[str, NonlinearExpressionValidationResult] = {}
    hybrid_k_units: dict[str, str | None] = {}
    hybrid_b_units: dict[str, str | None] = {}

    if amount_unit is not None and input_unit is not None:
        base_symbols = {
            name: unit for name, unit in parameter_units.items() if unit is not None
        }
        base_symbols.update({name: amount_unit for name in spec.state_names})
        nonlinear_symbols = dict(base_symbols)
        nonlinear_symbols.update({name: input_unit for name in spec.input_names})
        aux_results, aux_units = _validate_aux(spec, issues, nonlinear_symbols)
        nonlinear_symbols.update(aux_units)

        if time_unit is not None:
            expected_derivative_unit = amount_unit / time_unit
            rhs_results = _validate_required_expression_units(
                spec.rhs,
                section="RHS",
                issues=issues,
                symbol_units=nonlinear_symbols,
                expected_unit=expected_derivative_unit,
                dimension_code="E_NL_RHS_DIMENSION",
            )
        observable_symbols = dict(base_symbols)
        observable_symbols.update(aux_units)
        observable_results = _validate_observables(spec, issues, observable_symbols)
        _validate_state_constraints(spec, issues)

        if spec.hybrid is not None and time_unit is not None:
            expected_k_unit = 1 / time_unit
            expected_b_unit = amount_unit / (input_unit * time_unit)
            hybrid_k_units = _validate_matrix_entries(
                spec.hybrid.K_entries,
                section="HYBRID K NONZERO",
                issues=issues,
                symbol_units={
                    name: unit for name, unit in parameter_units.items() if unit is not None
                },
                expected_unit=expected_k_unit,
                dimension_code="E_NL_HYBRID_K_DIMENSION",
                state_names=set(spec.state_names),
                input_names=set(spec.hybrid.input_names),
            )
            hybrid_b_units = _validate_matrix_entries(
                spec.hybrid.B_entries,
                section="HYBRID B NONZERO",
                issues=issues,
                symbol_units={
                    name: unit for name, unit in parameter_units.items() if unit is not None
                },
                expected_unit=expected_b_unit,
                dimension_code="E_NL_HYBRID_B_DIMENSION",
                state_names=set(spec.state_names),
                input_names=set(spec.hybrid.input_names),
            )
            hybrid_symbols = dict(base_symbols)
            hybrid_symbols.update({name: input_unit for name in spec.hybrid.input_names})
            hybrid_symbols.update(aux_units)
            hybrid_g_results = _validate_required_expression_units(
                spec.hybrid.g_entries,
                section="HYBRID G",
                issues=issues,
                symbol_units=hybrid_symbols,
                expected_unit=expected_derivative_unit,
                dimension_code="E_NL_HYBRID_G_DIMENSION",
            )
    else:
        _validate_state_constraints(spec, issues)

    report = NonlinearValidationReport(
        issues=tuple(issues),
        parameter_units={
            name: None if unit is None else _unit_to_string(unit)
            for name, unit in parameter_units.items()
        },
        canonical_units={
            name: None if unit is None else _unit_to_string(unit)
            for name, unit in canonical_units.items()
        },
        aux_results=aux_results,
        rhs_results=rhs_results,
        observable_results=observable_results,
        hybrid_g_results=hybrid_g_results,
        hybrid_k_units=hybrid_k_units,
        hybrid_b_units=hybrid_b_units,
    )
    if raise_on_error and report.errors:
        raise NonlinearModelSpecValidationError(report)
    return report


def validate_model_spec_nonlinear(
    spec: NonlinearModelSpec,
    *,
    raise_on_error: bool = True,
) -> NonlinearValidationReport:
    """Compatibility alias for explicit nonlinear dimensional validation."""

    return validate_nonlinear_model_spec(spec, raise_on_error=raise_on_error)


def _parse_canonical_units(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
) -> dict[str, Any | None]:
    raw_units = {
        "time": spec.units.time,
        "amount": spec.units.amount,
        "input": spec.units.input,
        "volume": spec.units.volume,
        "concentration": spec.units.concentration,
        **dict(spec.units.extra),
    }
    return {
        name: (
            None
            if raw is None
            else _parse_unit(
                raw,
                issues,
                code="E_NL_UNIT_PARSE",
                section="UNITS",
                source=f"{name}: {raw}",
            )
        )
        for name, raw in raw_units.items()
    }


def _parse_parameter_units(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
) -> dict[str, Any | None]:
    parsed: dict[str, Any | None] = {}
    for parameter in spec.parameters:
        if parameter.unit is None:
            parsed[parameter.name] = ureg.dimensionless
        else:
            parsed[parameter.name] = _parse_unit(
                parameter.unit,
                issues,
                code="E_NL_PARAM_UNIT",
                section="PARAMETERS",
                source=f"{parameter.name} = {parameter.value:g} {parameter.unit}",
            )
    return parsed


def _validate_aux(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
) -> tuple[dict[str, NonlinearExpressionValidationResult], dict[str, Any]]:
    available = dict(symbol_units)
    inferred: dict[str, Any] = {}
    results: dict[str, NonlinearExpressionValidationResult] = {}
    for aux in spec.aux:
        unit, expr_issues = _infer_expr_unit(
            aux.expr,
            available,
            section="AUX",
            source=aux.source,
        )
        issues.extend(expr_issues)
        results[aux.name] = _expression_result(aux.name, unit, expr_issues)
        if unit is not None:
            available[aux.name] = unit
            inferred[aux.name] = unit
    return results, inferred


def _validate_required_expression_units(
    entries: tuple[RhsSpec, ...] | tuple[GEntrySpec, ...],
    *,
    section: str,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
    expected_unit: Any,
    dimension_code: str,
) -> dict[str, NonlinearExpressionValidationResult]:
    results: dict[str, NonlinearExpressionValidationResult] = {}
    for entry in entries:
        unit, expr_issues = _infer_expr_unit(
            entry.expr,
            symbol_units,
            section=section,
            source=entry.source,
        )
        if _is_numeric_zero(entry.expr):
            unit = expected_unit
        entry_issues = list(expr_issues)
        if unit is not None and not _compatible(unit, expected_unit):
            entry_issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code=dimension_code,
                    message=(
                        f"{entry.state!r} expression has unit {_unit_to_string(unit)!r}; "
                        f"expected {_unit_to_string(expected_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )
        issues.extend(entry_issues)
        results[entry.state] = _expression_result(entry.state, unit, tuple(entry_issues))
    return results


def _validate_observables(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
) -> dict[str, NonlinearExpressionValidationResult]:
    results: dict[str, NonlinearExpressionValidationResult] = {}
    input_set = set(spec.input_names)
    for observable in spec.observables:
        unit, expr_issues = _infer_expr_unit(
            observable.expr,
            symbol_units,
            section="OBSERVABLES",
            source=observable.source,
        )
        observable_issues = list(expr_issues)
        input_refs = sorted(_symbols_in_expr(observable.expr) & input_set)
        if input_refs:
            observable_issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_OBSERVABLE_UNIT",
                    message=(
                        f"observable {observable.name!r} references input symbol(s): "
                        f"{', '.join(input_refs)}"
                    ),
                    section="OBSERVABLES",
                    source=observable.source,
                )
            )
        issues.extend(observable_issues)
        results[observable.name] = _expression_result(
            observable.name,
            unit,
            tuple(observable_issues),
        )
    return results


def _validate_state_constraints(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
) -> None:
    state_set = set(spec.state_names)
    for constraint in spec.state_constraints:
        if constraint.state not in state_set or constraint.constraint != "nonnegative":
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_STATE_CONSTRAINT",
                    message=(
                        f"invalid state constraint {constraint.state!r}: "
                        f"{constraint.constraint!r}"
                    ),
                    section="STATE CONSTRAINTS",
                    source=constraint.source,
                )
            )


def _validate_matrix_entries(
    entries: tuple[MatrixEntrySpec, ...],
    *,
    section: str,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
    expected_unit: Any,
    dimension_code: str,
    state_names: set[str],
    input_names: set[str],
) -> dict[str, str | None]:
    results: dict[str, str | None] = {}
    for entry in entries:
        key = f"{entry.matrix}[{entry.row},{entry.col}]"
        structure_ok = entry.row in state_names and (
            entry.col in state_names if entry.matrix == "K" else entry.col in input_names
        )
        if not structure_ok:
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_INTERNAL_SPEC",
                    message=f"{key} does not match declared state/input names",
                    section=section,
                    source=entry.source,
                )
            )
            results[key] = None
            continue
        unit, expr_issues = _infer_expr_unit(
            entry.expr,
            symbol_units,
            section=section,
            source=entry.source,
        )
        issues.extend(expr_issues)
        if unit is not None and not _compatible(unit, expected_unit):
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code=dimension_code,
                    message=(
                        f"{key} has unit {_unit_to_string(unit)!r}; "
                        f"expected {_unit_to_string(expected_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )
        results[key] = None if unit is None else _unit_to_string(unit)
    return results


def _expression_result(
    name: str,
    unit: Any | None,
    issues: tuple[NonlinearValidationIssue, ...],
) -> NonlinearExpressionValidationResult:
    return NonlinearExpressionValidationResult(
        name=name,
        inferred_unit=None if unit is None else _unit_to_string(unit),
        issues=issues,
    )


# Temporary local expression-unit inference for NONLINEAR v0.1.
# May be consolidated with the LINEAR validator after nonlinear/hybrid validation stabilizes.
def _infer_expr_unit(
    expr: ExprNode,
    symbol_units: Mapping[str, Any],
    *,
    section: str | None,
    source: str | None,
) -> tuple[Any | None, tuple[NonlinearValidationIssue, ...]]:
    if isinstance(expr, NumberExpr):
        return ureg.dimensionless, ()
    if isinstance(expr, SymbolExpr):
        unit = symbol_units.get(expr.name)
        if unit is None:
            return None, (
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_EXPR_SYMBOL",
                    message=f"undefined unit for expression symbol {expr.name!r}",
                    section=section,
                    source=source,
                ),
            )
        return unit, ()
    if isinstance(expr, UnaryExpr):
        return _infer_expr_unit(expr.operand, symbol_units, section=section, source=source)
    if isinstance(expr, BinaryExpr):
        left_unit, left_issues = _infer_expr_unit(
            expr.left,
            symbol_units,
            section=section,
            source=source,
        )
        right_unit, right_issues = _infer_expr_unit(
            expr.right,
            symbol_units,
            section=section,
            source=source,
        )
        issues = [*left_issues, *right_issues]
        if left_unit is None or right_unit is None:
            return None, tuple(issues)
        if expr.op in {"+", "-"}:
            if not _compatible(left_unit, right_unit):
                issues.append(
                    NonlinearValidationIssue(
                        severity="error",
                        code="E_NL_EXPR_UNIT_ADD",
                        message=(
                            f"cannot apply {expr.op!r} to incompatible units "
                            f"{_unit_to_string(left_unit)!r} and "
                            f"{_unit_to_string(right_unit)!r}"
                        ),
                        section=section,
                        source=source,
                    )
                )
                return None, tuple(issues)
            return left_unit, tuple(issues)
        if expr.op == "*":
            return left_unit * right_unit, tuple(issues)
        if expr.op == "/":
            return left_unit / right_unit, tuple(issues)
    return None, (
        NonlinearValidationIssue(
            severity="error",
            code="E_NL_INTERNAL_SPEC",
            message=f"unsupported expression node {type(expr)!r}",
            section=section,
            source=source,
        ),
    )


def _parse_unit(
    raw: str,
    issues: list[NonlinearValidationIssue],
    *,
    code: str,
    section: str,
    source: str,
) -> Any | None:
    try:
        return ureg.parse_units(raw)
    except Exception as exc:
        issues.append(
            NonlinearValidationIssue(
                severity="error",
                code=code,
                message=f"could not parse unit {raw!r}: {exc}",
                section=section,
                source=source,
            )
        )
        return None


def _compatible(unit: Any, expected: Any) -> bool:
    try:
        (1 * unit).to(expected)
        return True
    except Exception:
        return False


def _unit_to_string(unit: Any) -> str:
    return "dimensionless" if (1 * unit).dimensionless else str(unit)


def _symbols_in_expr(expr: ExprNode) -> set[str]:
    if isinstance(expr, SymbolExpr):
        return {expr.name}
    if isinstance(expr, NumberExpr):
        return set()
    if isinstance(expr, UnaryExpr):
        return _symbols_in_expr(expr.operand)
    if isinstance(expr, BinaryExpr):
        return _symbols_in_expr(expr.left) | _symbols_in_expr(expr.right)
    return set()


def _is_numeric_zero(expr: ExprNode) -> bool:
    if isinstance(expr, NumberExpr):
        return expr.value == 0
    if isinstance(expr, UnaryExpr):
        return _is_numeric_zero(expr.operand)
    return False


def _format_validation_error_message(
    errors: tuple[NonlinearValidationIssue, ...],
) -> str:
    if not errors:
        return "nonlinear model specification validation failed"
    lines = ["nonlinear model specification validation failed:"]
    for issue in errors:
        context = []
        if issue.section:
            context.append(f"section {issue.section}")
        if issue.source:
            context.append(f"source {issue.source!r}")
        suffix = f" ({', '.join(context)})" if context else ""
        lines.append(f"- {issue.code}: {issue.message}{suffix}")
    return "\n".join(lines)
