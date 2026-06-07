"""Dimensional validation for parsed declarative model specifications v0.1.

This module extends the declarative model-specification layer after parsing:
it consumes a typed ``LinearModelSpec`` and checks whether the units carried by
parameters, sparse K/B entries, and observable expressions are dimensionally
consistent. It is intentionally a validation layer only. It does not evaluate
numeric parameter values, construct dense or sparse numeric matrices, generate
Python model modules, or integrate with LinModel, simulation managers,
datasets, notebooks, or metrics.

The implementation uses the project unit registry from ``core.ownSetting.units``
as an internal detail. Public validation reports expose normalized strings and
plain dataclasses so future compiler/code-generation stages can consume unit
metadata without depending on pint objects or re-parsing the original text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping

from core.ownSetting.units import ureg

from .expressions import BinaryExpr, ExprNode, NumberExpr, SymbolExpr, UnaryExpr
from .ir import (
    GEntrySpec,
    LinearModelSpec,
    LinearVariantSpec,
    MatrixEntrySpec,
    NonlinearModelSpec,
    ObservableSpec,
    RhsSpec,
)


@dataclass(frozen=True)
class ValidationIssue:
    """A single dimensional-validation finding.

    Issues are deliberately small, stable records that can be asserted in tests
    and consumed by future tooling. ``severity`` separates blocking errors from
    future warning/info categories, while ``code`` provides a machine-readable
    reason such as ``E_K_DIMENSION`` or ``E_EXPR_UNIT_ADD``. ``section`` and
    ``source`` point back to the declarative specification section and source
    expression when that context is available.

    The validator currently emits errors only. The shape leaves room for later
    non-breaking additions such as observable classification warnings, but this
    step performs dimensional checks only.
    """

    severity: Literal["error", "warning", "info"]
    code: str
    message: str
    section: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class ObservableValidationResult:
    """Dimensional-validation metadata for one observable.

    ``inferred_unit`` is the normalized unit string inferred from the observable
    expression, or ``None`` when dimensional inference failed. ``issues`` holds
    only dimensional-validation issues for this observable in the current step.

    This dataclass is an extension point for future observable work, such as
    concentration/amount categorization, linearity checks, or generated-output
    contracts. None of those analyses are implemented here.
    """

    name: str
    inferred_unit: str | None
    issues: tuple[ValidationIssue, ...] = ()


@dataclass(frozen=True)
class ValidationReport:
    """Project-neutral report returned by LINEAR spec dimensional validation.

    The report summarizes parse-independent dimensional checks on canonical
    units, parameter units, K/B entries, and observable expressions. It stores
    normalized unit strings for parameters and observables so later stages do
    not need to re-parse unit text, while avoiding public exposure of pint
    quantities or numeric matrices.

    ``core_observable_units`` and ``extended_observable_units`` are convenience
    dictionaries for current callers. ``observable_results_core`` and
    ``observable_results_extended`` preserve per-observable issue metadata and
    are the preferred extension point for future observable validation. The
    report never contains numeric K or B arrays; this validator only verifies
    dimensional compatibility before any code-generation or matrix-construction
    phase.
    """

    issues: tuple[ValidationIssue, ...] = ()
    parameter_units: Mapping[str, str] = field(default_factory=dict)
    canonical_units: Mapping[str, str] = field(default_factory=dict)
    core_observable_units: Mapping[str, str] = field(default_factory=dict)
    extended_observable_units: Mapping[str, str] = field(default_factory=dict)
    observable_results_core: Mapping[str, ObservableValidationResult] = field(default_factory=dict)
    observable_results_extended: Mapping[str, ObservableValidationResult] = field(default_factory=dict)

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "warning")

    @property
    def ok(self) -> bool:
        return not self.errors


class ModelSpecValidationError(ValueError):
    """Raised when dimensional validation finds blocking errors.

    ``validate_linear_model_spec(..., raise_on_error=True)`` raises this
    exception when the returned report would contain error issues. The message
    summarizes all validation errors with issue codes and, when available,
    section/source context. The attached ``report`` attribute contains the full
    project-neutral ``ValidationReport`` for callers that need structured data.
    """

    def __init__(self, report: ValidationReport) -> None:
        self.report = report
        super().__init__(_format_validation_error_message(report.errors))


def validate_model_spec(
    spec: LinearModelSpec,
    *,
    raise_on_error: bool = True,
) -> ValidationReport:
    """Validate a parsed model specification using the appropriate validator.

    This dispatcher exists so nonlinear or hybrid validators can be added later
    without changing the public entry point. In this step it accepts only
    ``LinearModelSpec`` and delegates to ``validate_linear_model_spec``.

    The function performs dimensional validation only. It does not perform
    parser structural checks beyond defensive type validation, does not build
    numeric K/B matrices, and does not generate or instantiate model code.
    """

    if isinstance(spec, LinearModelSpec):
        return validate_linear_model_spec(spec, raise_on_error=raise_on_error)
    issue = ValidationIssue(
        severity="error",
        code="E_INTERNAL_SPEC",
        message=f"validate_model_spec currently supports LinearModelSpec only, got {type(spec)!r}",
    )
    report = ValidationReport(issues=(issue,))
    if raise_on_error:
        raise ModelSpecValidationError(report)
    return report


def validate_linear_model_spec(
    spec: LinearModelSpec,
    *,
    raise_on_error: bool = True,
) -> ValidationReport:
    """Validate dimensional consistency of a parsed LINEAR v0.1 specification.

    The validator checks the unit semantics that belong at the declarative
    model-definition boundary:

    * canonical units declared in ``UNITS`` parse successfully;
    * ``input`` is dimensionally compatible with ``amount / time``;
    * parameter unit strings parse, with unitless parameters treated as
      dimensionless;
    * every K entry has dimension ``1 / time``;
    * every B entry satisfies ``[B_ij] * [input] = [amount / time]``, so with an
      input unit of ``amount / time`` B entries are dimensionless;
    * observable expressions have inferable units, using state symbols as
      ``amount`` and parameter symbols as their declared units.

    Expression handling is symbolic unit inference only. Numeric expression
    values are never evaluated, K/B matrices are never constructed, and no
    stability, Metzler, mass-balance, positivity, observable-linearity, or
    concentration-classification checks are performed. This separation keeps
    dimensional validation independent from later compiler/code-generation
    stages that may consume the same typed IR and report metadata.
    """

    if not isinstance(spec, LinearModelSpec):
        issue = ValidationIssue(
            severity="error",
            code="E_INTERNAL_SPEC",
            message=f"expected LinearModelSpec, got {type(spec)!r}",
        )
        report = ValidationReport(issues=(issue,))
        if raise_on_error:
            raise ModelSpecValidationError(report)
        return report

    issues: list[ValidationIssue] = []
    canonical_units = _parse_canonical_units(spec, issues)
    parameter_units = _parse_parameter_units(spec, issues)

    time_unit = canonical_units.get("time")
    amount_unit = canonical_units.get("amount")
    input_unit = canonical_units.get("input")

    if time_unit is not None and amount_unit is not None and input_unit is not None:
        expected_input_unit = amount_unit / time_unit
        if not _compatible(input_unit, expected_input_unit):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_INPUT_UNIT",
                    message=(
                        f"input unit {_unit_to_string(input_unit)!r} must be compatible with "
                        f"amount/time {_unit_to_string(expected_input_unit)!r}"
                    ),
                    section="UNITS",
                    source=spec.units.input,
                )
            )

    if time_unit is not None and amount_unit is not None and input_unit is not None:
        expected_k_unit = 1 / time_unit
        expected_b_unit = amount_unit / (input_unit * time_unit)
        parameter_symbol_units = {
            name: unit
            for name, unit in parameter_units.items()
            if unit is not None
        }
        _validate_variant_matrices(
            spec.core,
            "CORE",
            issues,
            parameter_symbol_units=parameter_symbol_units,
            expected_k_unit=expected_k_unit,
            expected_b_unit=expected_b_unit,
        )
        _validate_variant_matrices(
            spec.extended,
            "EXTENDED",
            issues,
            parameter_symbol_units=parameter_symbol_units,
            expected_k_unit=expected_k_unit,
            expected_b_unit=expected_b_unit,
        )
        core_observables = _validate_observables(
            spec.core.observables,
            "OBSERVABLES CORE",
            issues,
            state_names=spec.core.state_names,
            input_names=spec.core.input_names,
            amount_unit=amount_unit,
            parameter_symbol_units=parameter_symbol_units,
        )
        extended_observables = _validate_observables(
            spec.extended.observables,
            "OBSERVABLES EXTENDED",
            issues,
            state_names=spec.extended.state_names,
            input_names=spec.extended.input_names,
            amount_unit=amount_unit,
            parameter_symbol_units=parameter_symbol_units,
        )
    else:
        core_observables = {}
        extended_observables = {}

    report = ValidationReport(
        issues=tuple(issues),
        parameter_units={
            name: _unit_to_string(unit)
            for name, unit in parameter_units.items()
            if unit is not None
        },
        canonical_units={
            name: _unit_to_string(unit)
            for name, unit in canonical_units.items()
            if unit is not None
        },
        core_observable_units={
            name: result.inferred_unit
            for name, result in core_observables.items()
            if result.inferred_unit is not None
        },
        extended_observable_units={
            name: result.inferred_unit
            for name, result in extended_observables.items()
            if result.inferred_unit is not None
        },
        observable_results_core=core_observables,
        observable_results_extended=extended_observables,
    )
    if raise_on_error and report.errors:
        raise ModelSpecValidationError(report)
    return report


def infer_expr_unit(
    expr: ExprNode,
    symbol_units: Mapping[str, Any],
) -> Any:
    """Infer the unit of an expression AST without evaluating its value.

    ``NumberExpr`` is dimensionless, ``SymbolExpr`` receives its unit from
    ``symbol_units``, unary operators preserve units, and binary arithmetic
    combines units using dimensional rules. Addition and subtraction require
    compatible units; multiplication and division compose units. The return
    value is an internal unit object from the project registry, not a numeric
    value or pint ``Quantity``.

    This helper is intended for validator internals and advanced tests. Public
    validation reports convert inferred units to strings so callers do not need
    to depend on pint or re-parse source unit declarations.
    """

    unit, issues = _infer_expr_unit(expr, symbol_units, section=None, source=None)
    if issues:
        messages = "; ".join(f"{issue.code}: {issue.message}" for issue in issues)
        raise ValueError(messages)
    return unit


def _parse_canonical_units(
    spec: LinearModelSpec,
    issues: list[ValidationIssue],
) -> dict[str, Any | None]:
    raw_units = {
        "time": spec.units.time,
        "amount": spec.units.amount,
        "input": spec.units.input,
        "volume": spec.units.volume,
        "concentration": spec.units.concentration,
        **dict(spec.units.extra),
    }
    parsed: dict[str, Any | None] = {}
    for name, raw in raw_units.items():
        if raw is None:
            parsed[name] = None
            continue
        unit = _parse_unit(raw, issues, code="E_UNIT_PARSE", section="UNITS", source=f"{name}: {raw}")
        parsed[name] = unit
    return parsed


def _parse_parameter_units(
    spec: LinearModelSpec,
    issues: list[ValidationIssue],
) -> dict[str, Any | None]:
    parsed: dict[str, Any | None] = {}
    for parameter in spec.parameters:
        if parameter.unit is None:
            parsed[parameter.name] = ureg.dimensionless
            continue
        unit = _parse_unit(
            parameter.unit,
            issues,
            code="E_PARAM_UNIT",
            section="PARAMETERS",
            source=f"{parameter.name} = {parameter.value:g} {parameter.unit}",
        )
        parsed[parameter.name] = unit
    return parsed


def _validate_variant_matrices(
    variant: LinearVariantSpec,
    label: str,
    issues: list[ValidationIssue],
    *,
    parameter_symbol_units: Mapping[str, Any],
    expected_k_unit: Any,
    expected_b_unit: Any,
) -> None:
    state_set = set(variant.state_names)
    input_set = set(variant.input_names)
    for entry in variant.K_entries:
        section = f"K{label} NONZERO"
        if entry.matrix != "K":
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_INTERNAL_SPEC",
                    message=f"expected K entry, got {entry.matrix!r}",
                    section=section,
                    source=entry.source,
                )
            )
            continue
        if entry.row not in state_set or entry.col not in state_set:
            issues.append(_matrix_structure_issue(entry, section, "state"))
            continue
        unit = _infer_entry_unit(entry, section, issues, parameter_symbol_units)
        if unit is not None and not _compatible(unit, expected_k_unit):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_K_DIMENSION",
                    message=(
                        f"K[{entry.row},{entry.col}] has unit {_unit_to_string(unit)!r}; "
                        f"expected {_unit_to_string(expected_k_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )

    for entry in variant.B_entries:
        section = f"B{label} NONZERO"
        if entry.matrix != "B":
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_INTERNAL_SPEC",
                    message=f"expected B entry, got {entry.matrix!r}",
                    section=section,
                    source=entry.source,
                )
            )
            continue
        if entry.row not in state_set or entry.col not in input_set:
            issues.append(_matrix_structure_issue(entry, section, "state/input"))
            continue
        unit = _infer_entry_unit(entry, section, issues, parameter_symbol_units)
        if unit is not None and not _compatible(unit, expected_b_unit):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_B_DIMENSION",
                    message=(
                        f"B[{entry.row},{entry.col}] has unit {_unit_to_string(unit)!r}; "
                        f"expected {_unit_to_string(expected_b_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )


def _validate_observables(
    observables: tuple[ObservableSpec, ...],
    section: str,
    issues: list[ValidationIssue],
    *,
    state_names: tuple[str, ...],
    input_names: tuple[str, ...],
    amount_unit: Any,
    parameter_symbol_units: Mapping[str, Any],
) -> dict[str, ObservableValidationResult]:
    symbol_units = dict(parameter_symbol_units)
    symbol_units.update({name: amount_unit for name in state_names})
    input_set = set(input_names)
    results: dict[str, ObservableValidationResult] = {}

    for observable in observables:
        unit, expr_issues = _infer_expr_unit(
            observable.expr,
            symbol_units,
            section=section,
            source=observable.source,
        )
        observable_issues = list(expr_issues)
        input_refs = sorted(_symbols_in_expr(observable.expr) & input_set)
        if input_refs:
            observable_issues.append(
                ValidationIssue(
                    severity="error",
                    code="E_OBSERVABLE_UNIT",
                    message=f"observable {observable.name!r} references input symbol(s): {', '.join(input_refs)}",
                    section=section,
                    source=observable.source,
                )
            )
        issues.extend(observable_issues)
        results[observable.name] = ObservableValidationResult(
            name=observable.name,
            inferred_unit=None if unit is None else _unit_to_string(unit),
            issues=tuple(observable_issues),
        )
    return results


def _infer_entry_unit(
    entry: MatrixEntrySpec,
    section: str,
    issues: list[ValidationIssue],
    symbol_units: Mapping[str, Any],
) -> Any | None:
    unit, expr_issues = _infer_expr_unit(
        entry.expr,
        symbol_units,
        section=section,
        source=entry.source,
    )
    issues.extend(expr_issues)
    return unit


def _infer_expr_unit(
    expr: ExprNode,
    symbol_units: Mapping[str, Any],
    *,
    section: str | None,
    source: str | None,
) -> tuple[Any | None, tuple[ValidationIssue, ...]]:
    if isinstance(expr, NumberExpr):
        return ureg.dimensionless, ()
    if isinstance(expr, SymbolExpr):
        unit = symbol_units.get(expr.name)
        if unit is None:
            return None, (
                ValidationIssue(
                    severity="error",
                    code="E_EXPR_SYMBOL",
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
                    ValidationIssue(
                        severity="error",
                        code="E_EXPR_UNIT_ADD",
                        message=(
                            f"cannot apply {expr.op!r} to incompatible units "
                            f"{_unit_to_string(left_unit)!r} and {_unit_to_string(right_unit)!r}"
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
        ValidationIssue(
            severity="error",
            code="E_INTERNAL_SPEC",
            message=f"unsupported expression node {type(expr)!r}",
            section=section,
            source=source,
        ),
    )


def _parse_unit(
    raw: str,
    issues: list[ValidationIssue],
    *,
    code: str,
    section: str,
    source: str,
) -> Any | None:
    try:
        return ureg.parse_units(raw)
    except Exception as exc:
        issues.append(
            ValidationIssue(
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


def _matrix_structure_issue(
    entry: MatrixEntrySpec,
    section: str,
    expected: str,
) -> ValidationIssue:
    return ValidationIssue(
        severity="error",
        code="E_INTERNAL_SPEC",
        message=f"{entry.matrix}[{entry.row},{entry.col}] does not match declared {expected} names",
        section=section,
        source=entry.source,
    )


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


def _format_validation_error_message(errors: tuple[ValidationIssue, ...]) -> str:
    if not errors:
        return "model specification validation failed"
    lines = ["model specification validation failed:"]
    for issue in errors:
        context = []
        if issue.section:
            context.append(f"section {issue.section}")
        if issue.source:
            context.append(f"source {issue.source!r}")
        suffix = f" ({', '.join(context)})" if context else ""
        lines.append(f"- {issue.code}: {issue.message}{suffix}")
    return "\n".join(lines)


# NONLINEAR/HYBRID v0.1 dimensional validation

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
        super().__init__(_nl_format_validation_error_message(report.errors))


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
    canonical_units = _nl_parse_canonical_units(spec, issues)
    parameter_units = _nl_parse_parameter_units(spec, issues)
    time_unit = canonical_units.get("time")
    amount_unit = canonical_units.get("amount")
    input_unit = canonical_units.get("input")

    if time_unit is not None and amount_unit is not None and input_unit is not None:
        expected_input_unit = amount_unit / time_unit
        if not _nl_compatible(input_unit, expected_input_unit):
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code="E_NL_INPUT_UNIT",
                    message=(
                        f"input unit {_nl_unit_to_string(input_unit)!r} must be compatible with "
                        f"amount/time {_nl_unit_to_string(expected_input_unit)!r}"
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
        aux_results, aux_units = _nl_validate_aux(spec, issues, nonlinear_symbols)
        nonlinear_symbols.update(aux_units)

        if time_unit is not None:
            expected_derivative_unit = amount_unit / time_unit
            rhs_results = _nl_validate_required_expression_units(
                spec.rhs,
                section="RHS",
                issues=issues,
                symbol_units=nonlinear_symbols,
                expected_unit=expected_derivative_unit,
                dimension_code="E_NL_RHS_DIMENSION",
            )
        observable_symbols = dict(base_symbols)
        observable_symbols.update(aux_units)
        observable_results = _nl_validate_observables(spec, issues, observable_symbols)
        _nl_validate_state_constraints(spec, issues)

        if spec.hybrid is not None and time_unit is not None:
            expected_k_unit = 1 / time_unit
            expected_b_unit = amount_unit / (input_unit * time_unit)
            hybrid_k_units = _nl_validate_matrix_entries(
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
            hybrid_b_units = _nl_validate_matrix_entries(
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
            hybrid_g_results = _nl_validate_required_expression_units(
                spec.hybrid.g_entries,
                section="HYBRID G",
                issues=issues,
                symbol_units=hybrid_symbols,
                expected_unit=expected_derivative_unit,
                dimension_code="E_NL_HYBRID_G_DIMENSION",
            )
    else:
        _nl_validate_state_constraints(spec, issues)

    report = NonlinearValidationReport(
        issues=tuple(issues),
        parameter_units={
            name: None if unit is None else _nl_unit_to_string(unit)
            for name, unit in parameter_units.items()
        },
        canonical_units={
            name: None if unit is None else _nl_unit_to_string(unit)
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


def _nl_parse_canonical_units(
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
            else _nl_parse_unit(
                raw,
                issues,
                code="E_NL_UNIT_PARSE",
                section="UNITS",
                source=f"{name}: {raw}",
            )
        )
        for name, raw in raw_units.items()
    }


def _nl_parse_parameter_units(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
) -> dict[str, Any | None]:
    parsed: dict[str, Any | None] = {}
    for parameter in spec.parameters:
        if parameter.unit is None:
            parsed[parameter.name] = ureg.dimensionless
        else:
            parsed[parameter.name] = _nl_parse_unit(
                parameter.unit,
                issues,
                code="E_NL_PARAM_UNIT",
                section="PARAMETERS",
                source=f"{parameter.name} = {parameter.value:g} {parameter.unit}",
            )
    return parsed


def _nl_validate_aux(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
) -> tuple[dict[str, NonlinearExpressionValidationResult], dict[str, Any]]:
    available = dict(symbol_units)
    inferred: dict[str, Any] = {}
    results: dict[str, NonlinearExpressionValidationResult] = {}
    for aux in spec.aux:
        unit, expr_issues = _nl_infer_expr_unit(
            aux.expr,
            available,
            section="AUX",
            source=aux.source,
        )
        issues.extend(expr_issues)
        results[aux.name] = _nl_expression_result(aux.name, unit, expr_issues)
        if unit is not None:
            available[aux.name] = unit
            inferred[aux.name] = unit
    return results, inferred


def _nl_validate_required_expression_units(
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
        unit, expr_issues = _nl_infer_expr_unit(
            entry.expr,
            symbol_units,
            section=section,
            source=entry.source,
        )
        if _nl_is_numeric_zero(entry.expr):
            unit = expected_unit
        entry_issues = list(expr_issues)
        if unit is not None and not _nl_compatible(unit, expected_unit):
            entry_issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code=dimension_code,
                    message=(
                        f"{entry.state!r} expression has unit {_nl_unit_to_string(unit)!r}; "
                        f"expected {_nl_unit_to_string(expected_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )
        issues.extend(entry_issues)
        results[entry.state] = _nl_expression_result(entry.state, unit, tuple(entry_issues))
    return results


def _nl_validate_observables(
    spec: NonlinearModelSpec,
    issues: list[NonlinearValidationIssue],
    symbol_units: Mapping[str, Any],
) -> dict[str, NonlinearExpressionValidationResult]:
    results: dict[str, NonlinearExpressionValidationResult] = {}
    input_set = set(spec.input_names)
    for observable in spec.observables:
        unit, expr_issues = _nl_infer_expr_unit(
            observable.expr,
            symbol_units,
            section="OBSERVABLES",
            source=observable.source,
        )
        observable_issues = list(expr_issues)
        input_refs = sorted(_nl_symbols_in_expr(observable.expr) & input_set)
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
        results[observable.name] = _nl_expression_result(
            observable.name,
            unit,
            tuple(observable_issues),
        )
    return results


def _nl_validate_state_constraints(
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


def _nl_validate_matrix_entries(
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
        unit, expr_issues = _nl_infer_expr_unit(
            entry.expr,
            symbol_units,
            section=section,
            source=entry.source,
        )
        issues.extend(expr_issues)
        if unit is not None and not _nl_compatible(unit, expected_unit):
            issues.append(
                NonlinearValidationIssue(
                    severity="error",
                    code=dimension_code,
                    message=(
                        f"{key} has unit {_nl_unit_to_string(unit)!r}; "
                        f"expected {_nl_unit_to_string(expected_unit)!r}"
                    ),
                    section=section,
                    source=entry.source,
                )
            )
        results[key] = None if unit is None else _nl_unit_to_string(unit)
    return results


def _nl_expression_result(
    name: str,
    unit: Any | None,
    issues: tuple[NonlinearValidationIssue, ...],
) -> NonlinearExpressionValidationResult:
    return NonlinearExpressionValidationResult(
        name=name,
        inferred_unit=None if unit is None else _nl_unit_to_string(unit),
        issues=issues,
    )


# Temporary local expression-unit inference for NONLINEAR v0.1.
# May be consolidated with the LINEAR validator after nonlinear/hybrid validation stabilizes.
def _nl_infer_expr_unit(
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
        return _nl_infer_expr_unit(expr.operand, symbol_units, section=section, source=source)
    if isinstance(expr, BinaryExpr):
        left_unit, left_issues = _nl_infer_expr_unit(
            expr.left,
            symbol_units,
            section=section,
            source=source,
        )
        right_unit, right_issues = _nl_infer_expr_unit(
            expr.right,
            symbol_units,
            section=section,
            source=source,
        )
        issues = [*left_issues, *right_issues]
        if left_unit is None or right_unit is None:
            return None, tuple(issues)
        if expr.op in {"+", "-"}:
            if not _nl_compatible(left_unit, right_unit):
                issues.append(
                    NonlinearValidationIssue(
                        severity="error",
                        code="E_NL_EXPR_UNIT_ADD",
                        message=(
                            f"cannot apply {expr.op!r} to incompatible units "
                            f"{_nl_unit_to_string(left_unit)!r} and "
                            f"{_nl_unit_to_string(right_unit)!r}"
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


def _nl_parse_unit(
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


def _nl_compatible(unit: Any, expected: Any) -> bool:
    try:
        (1 * unit).to(expected)
        return True
    except Exception:
        return False


def _nl_unit_to_string(unit: Any) -> str:
    return "dimensionless" if (1 * unit).dimensionless else str(unit)


def _nl_symbols_in_expr(expr: ExprNode) -> set[str]:
    if isinstance(expr, SymbolExpr):
        return {expr.name}
    if isinstance(expr, NumberExpr):
        return set()
    if isinstance(expr, UnaryExpr):
        return _nl_symbols_in_expr(expr.operand)
    if isinstance(expr, BinaryExpr):
        return _nl_symbols_in_expr(expr.left) | _nl_symbols_in_expr(expr.right)
    return set()


def _nl_is_numeric_zero(expr: ExprNode) -> bool:
    if isinstance(expr, NumberExpr):
        return expr.value == 0
    if isinstance(expr, UnaryExpr):
        return _nl_is_numeric_zero(expr.operand)
    return False


def _nl_format_validation_error_message(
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
