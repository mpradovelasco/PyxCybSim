from __future__ import annotations

import inspect
from dataclasses import FrozenInstanceError

import pytest

import core.scenarios.experiment_specs.expressions as expressions_module
from core.ownSetting.units import ureg
from core.scenarios.experiment_specs import (
    BinaryExpr,
    CallExpr,
    ExperimentSpecExpressionError,
    NumberExpr,
    QuantityExpr,
    SymbolExpr,
    UnaryExpr,
    evaluate_scalar_expr,
    expr_to_source,
    iter_symbols,
    parse_expr,
)

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize(
    ("source", "node_type", "rendered"),
    [
        ("1", NumberExpr, "1"),
        ("1.25", NumberExpr, "1.25"),
        ("x", SymbolExpr, "x"),
        ("-x", UnaryExpr, "-x"),
        ("x + y * z", BinaryExpr, "x + y * z"),
        ("(x + y) * z", BinaryExpr, "(x + y) * z"),
        ("x ** 2", BinaryExpr, "x ** 2"),
        ("exp(x)", CallExpr, "exp(x)"),
        ("log(x)", CallExpr, "log(x)"),
        ("sqrt(x)", CallExpr, "sqrt(x)"),
        ("min(x, y)", CallExpr, "min(x, y)"),
        ("max(x, y, z)", CallExpr, "max(x, y, z)"),
        ("clip(x, 0, 1)", CallExpr, "clip(x, 0, 1)"),
        ("70 kg", QuantityExpr, "70 kg"),
        ("1.2 L/h", QuantityExpr, "1.2 L/h"),
        ("0.5 mg/L", QuantityExpr, "0.5 mg/L"),
    ],
)
def test_experiment_expression_parser_accepts_inert_subset(
    source: str,
    node_type: type[object],
    rendered: str,
) -> None:
    expr = parse_expr(source)

    assert isinstance(expr, node_type)
    assert expr_to_source(expr) == rendered


def test_experiment_expression_ast_nodes_are_immutable() -> None:
    expr = parse_expr("x + y")

    with pytest.raises(FrozenInstanceError):
        expr.left = SymbolExpr("z")  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("source", "rendered"),
    [
        ("x + (y * z)", "x + y * z"),
        ("(x + y) * z", "(x + y) * z"),
        ("x - (y - z)", "x - (y - z)"),
        ("x / (y * z)", "x / (y * z)"),
        ("x ** y ** z", "x ** y ** z"),
        ("(x ** y) ** z", "(x ** y) ** z"),
        ("-x ** 2", "-x ** 2"),
        ("(-x) ** 2", "(-x) ** 2"),
        ("clip(x + y, 0, max(z, 1))", "clip(x + y, 0, max(z, 1))"),
    ],
)
def test_experiment_expression_renderer_preserves_precedence(
    source: str,
    rendered: str,
) -> None:
    assert expr_to_source(parse_expr(source)) == rendered


def test_experiment_expression_symbol_discovery_is_deterministic() -> None:
    expr = parse_expr("clip(x + y, exp(x), max(z, y))")

    assert iter_symbols(expr) == ("x", "y", "z")


@pytest.mark.parametrize(
    ("source", "namespace", "expected"),
    [
        ("1", {}, 1.0),
        ("x", {"x": 2.5}, 2.5),
        ("-x", {"x": 2.5}, -2.5),
        ("x + y * z", {"x": 2, "y": 3, "z": 4}, 14.0),
        ("(x + y) * z", {"x": 2, "y": 3, "z": 4}, 20.0),
        ("x ** 2", {"x": 3}, 9.0),
        ("exp(x)", {"x": 0}, 1.0),
        ("log(x)", {"x": 1}, 0.0),
        ("sqrt(x)", {"x": 4}, 2.0),
        ("min(x, y)", {"x": 2, "y": 3}, 2.0),
        ("max(x, y, z)", {"x": 2, "y": 3, "z": 4}, 4.0),
        ("clip(x, 0, 1)", {"x": 2}, 1.0),
    ],
)
def test_experiment_expression_interpreter_evaluates_scalar_subset(
    source: str,
    namespace: dict[str, float],
    expected: float,
) -> None:
    assert evaluate_scalar_expr(parse_expr(source), namespace) == pytest.approx(expected)


def test_experiment_expression_interpreter_evaluates_explicit_quantity_units() -> None:
    expr = parse_expr("70 kg")

    assert evaluate_scalar_expr(expr, {}, unit_namespace={"kg": 2}) == pytest.approx(140)


def test_experiment_expression_interpreter_rejects_quantity_without_unit_namespace() -> None:
    with pytest.raises(ExperimentSpecExpressionError, match="quantity unit"):
        evaluate_scalar_expr(parse_expr("70 kg"), {})


def test_experiment_expression_interpreter_allows_compatible_unit_extrema() -> None:
    value = evaluate_scalar_expr(
        parse_expr("min(1 kg, 500 g)"),
        {},
        unit_namespace={"kg": ureg.kg, "g": ureg.g},
    )

    assert value.to("kg").magnitude == pytest.approx(0.5)


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("missing", "unknown symbol"),
        ("1 / 0", "division by zero"),
        ("log(-1)", "invalid|domain"),
        ("sqrt(-1)", "invalid|domain"),
        ("exp(1000)", "invalid|finite|range"),
        ("exp(1 kg)", "dimensionless"),
        ("log(1 kg)", "dimensionless"),
        ("sqrt(1 kg)", "dimensionless"),
        ("min(1 kg, 2 L)", "incompatible"),
        ("clip(1 kg, 0 L, 2 L)", "incompatible"),
    ],
)
def test_experiment_expression_interpreter_reports_invalid_scalar_results(
    source: str,
    message: str,
) -> None:
    with pytest.raises(ExperimentSpecExpressionError, match=message):
        evaluate_scalar_expr(
            parse_expr(source),
            {},
            unit_namespace={"kg": ureg.kg, "g": ureg.g, "L": ureg.L},
        )


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("exp()", "expects 1"),
        ("exp(x, y)", "expects 1"),
        ("min(x)", "expects at least 2"),
        ("max(x)", "expects at least 2"),
        ("clip(x, 0)", "expects 3"),
        ("clip(x, 0, 1, 2)", "expects 3"),
        ("clip(x, 0, 1,)", "trailing comma"),
    ],
)
def test_experiment_expression_function_arity_is_validated(
    source: str,
    message: str,
) -> None:
    with pytest.raises(ExperimentSpecExpressionError, match=message):
        parse_expr(source)


@pytest.mark.parametrize(
    "source",
    [
        "",
        "x < y",
        "x and y",
        "x if cond else y",
        "a[0]",
        "obj.attr",
        "lambda x: x",
        '__import__("os")',
        'open("x")',
        "sum(x)",
        "f(x)",
        "[x]",
        "{x: y}",
        "x = 1",
        "x; y",
        '"string"',
        "x // y",
        "x % y",
    ],
)
def test_experiment_expression_parser_rejects_unsafe_syntax(source: str) -> None:
    with pytest.raises(ExperimentSpecExpressionError):
        parse_expr(source)


def test_experiment_expression_parser_does_not_use_python_eval_or_ast_frontend() -> None:
    source = inspect.getsource(expressions_module)

    assert "eval(" not in source
    assert "exec(" not in source
    assert "ast.parse" not in source
    assert "__import__" not in source
