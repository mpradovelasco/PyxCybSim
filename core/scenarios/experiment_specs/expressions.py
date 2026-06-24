"""Inert algebraic expression AST for experiment specifications.

This module parses a small declarative expression language into immutable AST
nodes. It does not evaluate expressions, validate units, inspect models, build
datasets, or execute runtime objects.
"""

from __future__ import annotations

import math
import operator
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .diagnostics import ExperimentSpecParseError


class ExperimentSpecExpressionError(ExperimentSpecParseError):
    """Raised when an experiment expression is malformed or unsupported."""


class ExprNode:
    """Base class for inert experiment expression AST nodes."""


@dataclass(frozen=True)
class NumberExpr(ExprNode):
    """Floating-point numeric literal."""

    value: float


@dataclass(frozen=True)
class QuantityExpr(ExprNode):
    """Numeric literal with raw unit text preserved."""

    value: float
    unit: str


@dataclass(frozen=True)
class SymbolExpr(ExprNode):
    """Named scalar symbol reference."""

    name: str


@dataclass(frozen=True)
class UnaryExpr(ExprNode):
    """Unary plus or minus expression."""

    op: Literal["+", "-"]
    operand: ExprNode


@dataclass(frozen=True)
class BinaryExpr(ExprNode):
    """Binary arithmetic expression."""

    op: Literal["+", "-", "*", "/", "**"]
    left: ExprNode
    right: ExprNode


@dataclass(frozen=True)
class CallExpr(ExprNode):
    """Allowed function call retained as inert AST."""

    name: str
    args: tuple[ExprNode, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "args", tuple(self.args))


@dataclass(frozen=True)
class _Token:
    kind: str
    value: str
    column: int


_ALLOWED_FUNCTION_ARITY: dict[str, tuple[int | None, int | None]] = {
    "exp": (1, 1),
    "log": (1, 1),
    "sqrt": (1, 1),
    "sin": (1, 1),
    "cos": (1, 1),
    "tan": (1, 1),
    "min": (2, None),
    "max": (2, None),
    "clip": (3, 3),
}
_NUMBER_RE = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_UNIT_RE = r"[A-Za-z_][A-Za-z0-9_.]*(?:(?:\*\*|[/*^])[A-Za-z0-9_.+-]+)*"
_TOKEN_RE = re.compile(
    rf"""
    (?P<space>\s+)
  | (?P<quantity>{_NUMBER_RE}\s+{_UNIT_RE})
  | (?P<number>{_NUMBER_RE})
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>\*\*|[+\-*/(),])
  | (?P<bad>.)
    """,
    re.VERBOSE,
)


def parse_expr(text: str) -> ExprNode:
    """Parse an experiment expression into an immutable AST."""

    parser = _ExpressionParser(_tokenize(text), text)
    return parser.parse()


def iter_symbols(expr: ExprNode) -> tuple[str, ...]:
    """Return symbol names in first-seen order; function names are excluded."""

    symbols: list[str] = []

    def visit(node: ExprNode) -> None:
        if isinstance(node, SymbolExpr):
            if node.name not in symbols:
                symbols.append(node.name)
            return
        if isinstance(node, NumberExpr | QuantityExpr):
            return
        if isinstance(node, UnaryExpr):
            visit(node.operand)
            return
        if isinstance(node, BinaryExpr):
            visit(node.left)
            visit(node.right)
            return
        if isinstance(node, CallExpr):
            for arg in node.args:
                visit(arg)
            return
        raise TypeError(f"unsupported expression node: {type(node)!r}")

    visit(expr)
    return tuple(symbols)


def expr_to_source(expr: ExprNode) -> str:
    """Render an expression AST to deterministic source text."""

    return _expr_to_source(expr, parent_precedence=0)


def evaluate_scalar_expr(
    expr: ExprNode,
    namespace: Mapping[str, Any],
    *,
    unit_namespace: Mapping[str, Any] | None = None,
) -> Any:
    """Evaluate an expression AST with a trusted scalar interpreter.

    This helper is intentionally small: it evaluates only the custom immutable
    AST nodes accepted by :func:`parse_expr`, never Python source or Python AST
    objects. ``unit_namespace`` is an explicit internal namespace for inert
    quantity literal units such as ``70 kg``.
    """

    try:
        result = _evaluate_node(expr, namespace, unit_namespace or {})
    except ExperimentSpecExpressionError:
        raise
    except ZeroDivisionError as exc:
        raise ExperimentSpecExpressionError("division by zero in experiment expression") from exc
    except (OverflowError, ValueError) as exc:
        raise ExperimentSpecExpressionError(f"invalid experiment expression result: {exc}") from exc
    except Exception as exc:
        raise ExperimentSpecExpressionError(
            f"could not evaluate experiment expression: {exc}"
        ) from exc
    return _ensure_finite_result(result)


def _tokenize(text: str) -> tuple[_Token, ...]:
    if not text.strip():
        raise ExperimentSpecExpressionError("empty experiment expression")
    tokens: list[_Token] = []
    for match in _TOKEN_RE.finditer(text):
        kind = match.lastgroup or ""
        value = match.group()
        column = match.start() + 1
        if kind == "space":
            continue
        if kind == "bad":
            raise ExperimentSpecExpressionError(
                f"unsupported experiment expression syntax {value!r} at column {column}"
            )
        if kind == "op":
            tokens.append(_Token(value, value, column))
        else:
            tokens.append(_Token(kind, value, column))
    return tuple(tokens)


class _ExpressionParser:
    def __init__(self, tokens: tuple[_Token, ...], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._pos = 0

    def parse(self) -> ExprNode:
        if not self._tokens:
            raise ExperimentSpecExpressionError("empty experiment expression")
        expr = self._parse_sum()
        token = self._peek()
        if token is not None:
            raise ExperimentSpecExpressionError(
                f"unexpected token {token.value!r} in experiment expression"
            )
        return expr

    def _parse_sum(self) -> ExprNode:
        expr = self._parse_product()
        while self._accept("+") or self._accept("-"):
            op = self._tokens[self._pos - 1].value
            right = self._parse_product()
            expr = BinaryExpr(op=op, left=expr, right=right)
        return expr

    def _parse_product(self) -> ExprNode:
        expr = self._parse_unary()
        while self._accept("*") or self._accept("/"):
            op = self._tokens[self._pos - 1].value
            right = self._parse_unary()
            expr = BinaryExpr(op=op, left=expr, right=right)
        return expr

    def _parse_unary(self) -> ExprNode:
        if self._accept("+") or self._accept("-"):
            op = self._tokens[self._pos - 1].value
            return UnaryExpr(op=op, operand=self._parse_unary())
        return self._parse_power()

    def _parse_power(self) -> ExprNode:
        expr = self._parse_call_or_atom()
        if self._accept("**"):
            expr = BinaryExpr(op="**", left=expr, right=self._parse_unary())
        return expr

    def _parse_call_or_atom(self) -> ExprNode:
        token = self._peek()
        if token is not None and token.kind == "ident" and self._peek_next_value() == "(":
            name = token.value
            if name not in _ALLOWED_FUNCTION_ARITY:
                raise ExperimentSpecExpressionError(
                    f"unsupported experiment expression function {name!r}"
                )
            self._pos += 1
            self._expect("(")
            args = self._parse_arguments()
            self._validate_arity(name, args)
            return CallExpr(name=name, args=args)
        return self._parse_atom()

    def _parse_arguments(self) -> tuple[ExprNode, ...]:
        if self._accept(")"):
            return ()
        args = [self._parse_sum()]
        while self._accept(","):
            if self._peek_value() == ")":
                raise ExperimentSpecExpressionError(
                    "function argument list must not have a trailing comma"
                )
            args.append(self._parse_sum())
        self._expect(")")
        return tuple(args)

    def _parse_atom(self) -> ExprNode:
        token = self._peek()
        if token is None:
            raise ExperimentSpecExpressionError("unexpected end of experiment expression")
        if token.kind == "number":
            self._pos += 1
            return NumberExpr(float(token.value))
        if token.kind == "quantity":
            self._pos += 1
            return _parse_quantity_token(token)
        if token.kind == "ident":
            self._pos += 1
            return SymbolExpr(token.value)
        if self._accept("("):
            expr = self._parse_sum()
            self._expect(")")
            return expr
        raise ExperimentSpecExpressionError(
            f"unexpected token {token.value!r} in experiment expression"
        )

    def _validate_arity(self, name: str, args: tuple[ExprNode, ...]) -> None:
        minimum, maximum = _ALLOWED_FUNCTION_ARITY[name]
        count = len(args)
        if count < (minimum or 0) or (maximum is not None and count > maximum):
            if minimum == maximum:
                expected = str(minimum)
            elif maximum is None:
                expected = f"at least {minimum}"
            else:
                expected = f"{minimum} to {maximum}"
            raise ExperimentSpecExpressionError(
                f"function {name!r} expects {expected} argument(s); got {count}"
            )

    def _expect(self, value: str) -> None:
        if not self._accept(value):
            raise ExperimentSpecExpressionError(f"expected {value!r} in experiment expression")

    def _peek(self) -> _Token | None:
        if self._pos >= len(self._tokens):
            return None
        return self._tokens[self._pos]

    def _peek_value(self) -> str | None:
        token = self._peek()
        return None if token is None else token.value

    def _peek_next_value(self) -> str | None:
        index = self._pos + 1
        if index >= len(self._tokens):
            return None
        return self._tokens[index].value

    def _accept(self, kind: str) -> bool:
        token = self._peek()
        if token is not None and token.kind == kind:
            self._pos += 1
            return True
        return False


def _parse_quantity_token(token: _Token) -> QuantityExpr:
    match = re.fullmatch(rf"(?P<value>{_NUMBER_RE})\s+(?P<unit>{_UNIT_RE})", token.value)
    if match is None:
        raise ExperimentSpecExpressionError(
            f"malformed quantity literal {token.value!r} at column {token.column}"
        )
    return QuantityExpr(value=float(match.group("value")), unit=match.group("unit"))


def _evaluate_node(
    expr: ExprNode,
    namespace: Mapping[str, Any],
    unit_namespace: Mapping[str, Any],
) -> Any:
    if isinstance(expr, NumberExpr):
        return expr.value
    if isinstance(expr, QuantityExpr):
        if expr.unit not in unit_namespace:
            raise ExperimentSpecExpressionError(
                f"quantity unit {expr.unit!r} is not available in this expression context"
            )
        return _ensure_finite_result(expr.value * unit_namespace[expr.unit])
    if isinstance(expr, SymbolExpr):
        if expr.name not in namespace:
            raise ExperimentSpecExpressionError(
                f"experiment expression references unknown symbol {expr.name!r}"
            )
        return namespace[expr.name]
    if isinstance(expr, UnaryExpr):
        operand = _evaluate_node(expr.operand, namespace, unit_namespace)
        op = operator.pos if expr.op == "+" else operator.neg
        return _ensure_finite_result(op(operand))
    if isinstance(expr, BinaryExpr):
        left = _evaluate_node(expr.left, namespace, unit_namespace)
        right = _evaluate_node(expr.right, namespace, unit_namespace)
        if expr.op == "**" and hasattr(right, "dimensionless") and not bool(right.dimensionless):
            raise ExperimentSpecExpressionError(
                "exponent in experiment expression must be dimensionless"
            )
        operations = {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "/": operator.truediv,
            "**": operator.pow,
        }
        return _ensure_finite_result(operations[expr.op](left, right))
    if isinstance(expr, CallExpr):
        args = tuple(_evaluate_node(arg, namespace, unit_namespace) for arg in expr.args)
        return _ensure_finite_result(_evaluate_call(expr.name, args))
    raise ExperimentSpecExpressionError(f"unsupported expression node {type(expr).__name__!r}")


def _evaluate_call(name: str, args: tuple[Any, ...]) -> Any:
    if name == "exp":
        return math.exp(_dimensionless_float_arg(args[0], name))
    if name == "log":
        return math.log(_dimensionless_float_arg(args[0], name))
    if name == "sqrt":
        return math.sqrt(_dimensionless_float_arg(args[0], name))
    if name == "sin":
        return math.sin(_dimensionless_float_arg(args[0], name))
    if name == "cos":
        return math.cos(_dimensionless_float_arg(args[0], name))
    if name == "tan":
        return math.tan(_dimensionless_float_arg(args[0], name))
    if name == "min":
        return _evaluate_extrema_call(name, args)
    if name == "max":
        return _evaluate_extrema_call(name, args)
    if name == "clip":
        value, lower, upper = args
        try:
            _validate_mutually_compatible_units(args)
            return min(max(value, lower), upper)
        except ExperimentSpecExpressionError:
            raise
        except Exception as exc:
            raise ExperimentSpecExpressionError(
                "function 'clip' requires mutually compatible arguments"
            ) from exc
    raise ExperimentSpecExpressionError(f"unsupported experiment expression function {name!r}")


def _evaluate_extrema_call(name: str, args: tuple[Any, ...]) -> Any:
    try:
        _validate_mutually_compatible_units(args)
        return min(args) if name == "min" else max(args)
    except ExperimentSpecExpressionError:
        raise
    except Exception as exc:
        raise ExperimentSpecExpressionError(
            f"function {name!r} requires mutually compatible arguments"
        ) from exc


def _validate_mutually_compatible_units(args: tuple[Any, ...]) -> None:
    quantities = tuple(arg for arg in args if hasattr(arg, "to"))
    if not quantities:
        return
    reference_unit = quantities[0].units
    for arg in args:
        try:
            if hasattr(arg, "to"):
                arg.to(reference_unit)
            elif not bool((arg * reference_unit).dimensionless):
                # Plain numeric bounds are accepted as magnitudes in the unit
                # carried by the quantity arguments.
                continue
        except Exception as exc:
            raise ExperimentSpecExpressionError(
                "expression function arguments have incompatible units"
            ) from exc


def _dimensionless_float_arg(value: Any, function_name: str) -> float:
    if hasattr(value, "dimensionless") and not bool(value.dimensionless):
        raise ExperimentSpecExpressionError(
            f"function {function_name!r} requires a dimensionless argument"
        )
    return float(getattr(value, "magnitude", value))


def _ensure_finite_result(value: Any) -> Any:
    magnitude = getattr(value, "magnitude", value)
    try:
        if not math.isfinite(float(magnitude)):
            raise ValueError("result is not finite")
    except TypeError:
        return value
    except ValueError as exc:
        raise ExperimentSpecExpressionError("experiment expression result must be finite") from exc
    return value


def _expr_to_source(expr: ExprNode, *, parent_precedence: int) -> str:
    precedence = _precedence(expr)
    if isinstance(expr, NumberExpr):
        text = f"{expr.value:g}"
    elif isinstance(expr, QuantityExpr):
        text = f"{expr.value:g} {expr.unit}"
    elif isinstance(expr, SymbolExpr):
        text = expr.name
    elif isinstance(expr, CallExpr):
        text = f"{expr.name}({', '.join(_expr_to_source(arg, parent_precedence=0) for arg in expr.args)})"
    elif isinstance(expr, UnaryExpr):
        operand = _expr_to_source(expr.operand, parent_precedence=precedence)
        text = f"{expr.op}{operand}"
    elif isinstance(expr, BinaryExpr):
        left_parent = precedence + 1 if expr.op == "**" else precedence
        right_parent = (
            3 if expr.op == "**" else precedence + 1 if expr.op in {"-", "/"} else precedence
        )
        left = _expr_to_source(expr.left, parent_precedence=left_parent)
        right = _expr_to_source(expr.right, parent_precedence=right_parent)
        text = f"{left} {expr.op} {right}"
    else:
        raise TypeError(f"unsupported expression node: {type(expr)!r}")
    if precedence < parent_precedence:
        return f"({text})"
    return text


def _precedence(expr: ExprNode) -> int:
    if isinstance(expr, NumberExpr | QuantityExpr | SymbolExpr | CallExpr):
        return 5
    if isinstance(expr, BinaryExpr):
        if expr.op in {"+", "-"}:
            return 1
        if expr.op in {"*", "/"}:
            return 2
        return 4
    if isinstance(expr, UnaryExpr):
        return 3
    raise TypeError(f"unsupported expression node: {type(expr)!r}")


__all__ = [
    "BinaryExpr",
    "CallExpr",
    "ExperimentSpecExpressionError",
    "ExprNode",
    "NumberExpr",
    "QuantityExpr",
    "SymbolExpr",
    "UnaryExpr",
    "evaluate_scalar_expr",
    "expr_to_source",
    "iter_symbols",
    "parse_expr",
]
