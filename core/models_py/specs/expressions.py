"""Scalar expression AST and parser for LINEAR specification v0.1.

Expressions are parsed with a small recursive-descent parser into immutable AST
nodes. The supported grammar is intentionally narrow: real numbers, symbols,
unary plus/minus, binary arithmetic with +, -, *, /, and parentheses.

No Python expression machinery is used, and function calls, indexing, powers,
or arbitrary Python syntax are rejected. The resulting tree is symbolic input
for later validation/code-generation stages; this module does not evaluate
expressions, attach units, infer dimensions, or build numeric matrices.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .diagnostics import ModelSpecParseError


class ExprNode:
    """Base class for scalar expression AST nodes."""


@dataclass(frozen=True)
class NumberExpr(ExprNode):
    """Floating-point numeric literal."""

    value: float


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

    op: Literal["+", "-", "*", "/"]
    left: ExprNode
    right: ExprNode


@dataclass(frozen=True)
class _Token:
    kind: str
    value: str
    column: int


_TOKEN_RE = re.compile(
    r"""
    (?P<space>\s+)
  | (?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>[+\-*/()])
  | (?P<bad>.)
    """,
    re.VERBOSE,
)


def parse_expr(text: str) -> ExprNode:
    """Parse a v0.1 scalar algebraic expression into a custom AST."""

    parser = _ExpressionParser(_tokenize(text), text)
    return parser.parse()


def iter_symbols(expr: ExprNode) -> set[str]:
    """Return all symbol names referenced by an expression tree."""

    if isinstance(expr, SymbolExpr):
        return {expr.name}
    if isinstance(expr, NumberExpr):
        return set()
    if isinstance(expr, UnaryExpr):
        return iter_symbols(expr.operand)
    if isinstance(expr, BinaryExpr):
        return iter_symbols(expr.left) | iter_symbols(expr.right)
    raise TypeError(f"unsupported expression node: {type(expr)!r}")


def expr_to_source(expr: ExprNode) -> str:
    """Render an expression tree to stable v0.1 source form."""

    return _expr_to_source(expr, parent_precedence=0)


def _tokenize(text: str) -> tuple[_Token, ...]:
    tokens: list[_Token] = []
    for match in _TOKEN_RE.finditer(text):
        kind = match.lastgroup
        value = match.group()
        column = match.start() + 1
        if kind == "space":
            continue
        if kind == "bad":
            raise ModelSpecParseError(f"invalid expression token {value!r}", line=None)
        if kind == "op":
            tokens.append(_Token(value, value, column))
        else:
            tokens.append(_Token(kind or "", value, column))
    return tuple(tokens)


class _ExpressionParser:
    def __init__(self, tokens: tuple[_Token, ...], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._pos = 0

    def parse(self) -> ExprNode:
        if not self._tokens:
            raise ModelSpecParseError("empty expression")
        expr = self._parse_sum()
        token = self._peek()
        if token is not None:
            raise ModelSpecParseError(
                f"unexpected token {token.value!r} in expression", line=None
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
        return self._parse_atom()

    def _parse_atom(self) -> ExprNode:
        token = self._peek()
        if token is None:
            raise ModelSpecParseError("unexpected end of expression")
        if token.kind == "number":
            self._pos += 1
            return NumberExpr(float(token.value))
        if token.kind == "ident":
            self._pos += 1
            return SymbolExpr(token.value)
        if self._accept("("):
            expr = self._parse_sum()
            if not self._accept(")"):
                raise ModelSpecParseError("missing closing ')' in expression")
            return expr
        raise ModelSpecParseError(f"unexpected token {token.value!r} in expression")

    def _peek(self) -> _Token | None:
        if self._pos >= len(self._tokens):
            return None
        return self._tokens[self._pos]

    def _accept(self, kind: str) -> bool:
        token = self._peek()
        if token is not None and token.kind == kind:
            self._pos += 1
            return True
        return False


def _expr_to_source(expr: ExprNode, *, parent_precedence: int) -> str:
    precedence = _precedence(expr)
    if isinstance(expr, NumberExpr):
        text = f"{expr.value:g}"
    elif isinstance(expr, SymbolExpr):
        text = expr.name
    elif isinstance(expr, UnaryExpr):
        operand = _expr_to_source(expr.operand, parent_precedence=precedence)
        text = f"{expr.op}{operand}"
    elif isinstance(expr, BinaryExpr):
        left = _expr_to_source(expr.left, parent_precedence=precedence)
        right = _expr_to_source(expr.right, parent_precedence=precedence + 1)
        text = f"{left} {expr.op} {right}"
    else:
        raise TypeError(f"unsupported expression node: {type(expr)!r}")
    if precedence < parent_precedence:
        return f"({text})"
    return text


def _precedence(expr: ExprNode) -> int:
    if isinstance(expr, NumberExpr | SymbolExpr):
        return 4
    if isinstance(expr, UnaryExpr):
        return 3
    if isinstance(expr, BinaryExpr):
        return 1 if expr.op in {"+", "-"} else 2
    raise TypeError(f"unsupported expression node: {type(expr)!r}")
