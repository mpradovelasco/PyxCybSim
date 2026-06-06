"""Parameterized Python source generation for NONLINEAR/HYBRID specs v0.1.

This transitional module emits nonlinear runtime model modules after validation
and lowering. Explicit HYBRID declarations add a parameterized hybrid API to
the same generated module. Runtime model classes are not imported here.
"""

from __future__ import annotations

import keyword
import re
from collections.abc import Mapping
from pathlib import Path

from .expressions import (
    BinaryExpr,
    ExprNode,
    NumberExpr,
    SymbolExpr,
    UnaryExpr,
    iter_symbols,
)
from .ir import MatrixEntrySpec
from .nonlinear_ir import NonlinearModelSpec
from .nonlinear_lowering import lower_nonlinear_model_spec
from .parser import parse_model_spec

_GENERATED_LINE_LENGTH = 88
_INDENT = "    "


class NonlinearModelSpecCodegenError(ValueError):
    """Raised when nonlinear or optional hybrid source generation cannot proceed."""


def generate_nonlinear_model_source(
    spec: NonlinearModelSpec,
    *,
    module_name: str | None = None,
    validate: bool = True,
) -> str:
    """Generate deterministic parameterized source for a nonlinear spec.

    The emitted module constructs a quantity-aware RHS and a ``NonLinModel``
    factory. Explicit HYBRID declarations additionally produce parameterized
    K/B construction, a quantity-aware g term, and a hybrid model factory.
    Nominal lowered K/B arrays are never embedded.
    """

    if not isinstance(spec, NonlinearModelSpec):
        raise NonlinearModelSpecCodegenError(
            f"expected NonlinearModelSpec, got {type(spec)!r}"
        )
    _resolve_module_name(spec, module_name)
    class_name = _params_class_name(spec.model_name)
    _validate_generated_names(spec)
    _validate_hybrid_aux_context(spec)
    lowered = lower_nonlinear_model_spec(spec, validate=validate)

    lines = [
        '"""Generated NONLINEAR model module from PyxCybSim model spec v0.1.',
        "",
        "This file was generated from a declarative NonlinearModelSpec.",
        "Edit the source .modelspec if possible, then regenerate.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "from typing import Any, Optional, Tuple",
        "",
        "import numpy as np",
        "",
        "from core.models_py.nolinmodels import NonLinModel",
    ]
    if spec.hybrid is not None:
        lines.extend(
            [
                "from core.models_py.hybridmodels import HybridLinNLModel",
                "from core.models_py.linmodels import LinMatrices, as_float_matrix",
            ]
        )
    lines.extend(
        [
            "from core.ownSetting.units import ureg",
            "",
            "",
            "@dataclass(frozen=True)",
            f"class {class_name}:",
        ]
    )
    lines.extend(_indent_lines(_render_params_fields(spec)))
    lines.extend(
        [
            "",
            "",
            f"def nominal_params() -> {class_name}:",
            '    """Return a fresh nominal parameter object."""',
            f"    return {class_name}()",
            "",
            "",
            "def _is_quantity(value: Any) -> bool:",
            '    return hasattr(value, "to") and hasattr(value, "magnitude")',
            "",
            "",
            "def _to_magnitude(value: Any, unit: Any, name: str) -> float:",
            "    if _is_quantity(value):",
            "        return float(value.to(unit).magnitude)",
            "    if float(value) == 0.0:",
            "        return 0.0",
            "    if bool((1 * unit).dimensionless):",
            "        return float(value)",
            '    raise ValueError(f"{name} must carry units convertible to {unit}")',
            "",
            "",
            f"def build_rhs(p: {class_name}):",
            '    """Bind parameters and return rhs_user plus metadata."""',
            "    derivative_unit = p.A_unit / p.t_unit",
            "",
            "    def rhs_user(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:",
            "        A_vec = np.asarray(A, dtype=float).reshape(-1)",
            f"        if A_vec.size != {len(spec.state_names)}:",
            "            raise ValueError(",
            f'                f"A has length {{A_vec.size}}, expected {len(spec.state_names)}"',
            "            )",
            "        _ = float(t)",
            "        if u_t is None:",
            f"            u_vec = np.zeros({len(spec.input_names)}, dtype=float)",
            "        else:",
            "            u_vec = np.asarray(u_t, dtype=float).reshape(-1)",
            f"        if u_vec.size != {len(spec.input_names)}:",
            "            raise ValueError(",
            f'                f"u_t has length {{u_vec.size}}, expected {len(spec.input_names)}"',
            "            )",
        ]
    )
    lines.extend(_indent_lines(_render_state_input_bindings(spec), levels=2))
    lines.extend(
        _indent_lines(
            _render_aux_assignments(spec, _symbol_context(spec)),
            levels=2,
        )
    )
    lines.extend(_indent_lines(_render_rhs_array(spec), levels=2))
    lines.extend(
        [
            "",
            "    meta = {",
        ]
    )
    lines.extend(
        _indent_lines(
            _render_meta_items(spec, lowered.observable_units),
            levels=2,
        )
    )
    lines.extend(
        [
            "    }",
            "    return rhs_user, meta",
            "",
            "",
            f"def make_model(params: Optional[{class_name}] = None) -> NonLinModel:",
            '    """Factory returning the PyxCybSim NonLinModel wrapper."""',
            "    p = nominal_params() if params is None else params",
            "    return NonLinModel(",
            f"        name={spec.model_name!r},",
            "        params=p,",
            "        builder=build_rhs,",
            "        state_names=p.state_names,",
            "        input_names=p.input_names,",
            "        u_dim=len(p.input_names),",
            "    )",
            "",
        ]
    )
    if spec.hybrid is not None:
        lines.extend(_render_hybrid_api(spec, class_name, lowered.observable_units))
    source = "\n".join(lines)
    _ensure_line_lengths(source)
    return source


def write_nonlinear_model_module(
    spec: NonlinearModelSpec,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
    validate: bool = True,
) -> Path:
    """Generate and write a nonlinear-only model module."""

    module_name_eff = _resolve_module_name(spec, module_name)
    output_dir_eff = _default_output_dir() if output_dir is None else Path(output_dir)
    target = output_dir_eff / f"{module_name_eff}.py"
    if target.exists() and not overwrite:
        raise NonlinearModelSpecCodegenError(
            f"refusing to overwrite existing module: {target}"
        )
    source = generate_nonlinear_model_source(
        spec,
        module_name=module_name_eff,
        validate=validate,
    )
    output_dir_eff.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return target


def generate_nonlinear_model_module_from_text(
    text: str,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
) -> Path:
    """Parse nonlinear spec text and write its generated runtime module."""

    spec = parse_model_spec(text)
    if not isinstance(spec, NonlinearModelSpec):
        raise NonlinearModelSpecCodegenError(
            f"expected TYPE: nonlinear, got {type(spec)!r}"
        )
    return write_nonlinear_model_module(
        spec,
        output_dir=output_dir,
        module_name=module_name,
        overwrite=overwrite,
        validate=True,
    )


def _render_params_fields(spec: NonlinearModelSpec) -> list[str]:
    lines: list[str] = []
    for parameter in spec.parameters:
        value = repr(float(parameter.value))
        if parameter.unit is not None:
            value = _render_binary(value, "*", _render_unit_expr(parameter.unit))
        lines.extend(_render_annotated_assignment(parameter.name, "Any", value))
    lines.append("")
    lines.extend(_render_annotated_assignment("t_unit", "Any", _render_unit_expr(spec.units.time)))
    lines.extend(_render_annotated_assignment("A_unit", "Any", _render_unit_expr(spec.units.amount)))
    lines.extend(_render_annotated_assignment("u_unit", "Any", _render_unit_expr(spec.units.input)))
    if spec.units.volume is not None:
        lines.extend(
            _render_annotated_assignment("V_unit", "Any", _render_unit_expr(spec.units.volume))
        )
    if spec.units.concentration is not None:
        lines.extend(
            _render_annotated_assignment(
                "C_unit",
                "Any",
                _render_unit_expr(spec.units.concentration),
            )
        )
    lines.append("")
    lines.extend(
        _render_annotated_assignment(
            "state_names",
            "Tuple[str, ...]",
            _render_tuple(spec.state_names),
        )
    )
    lines.extend(
        _render_annotated_assignment(
            "input_names",
            "Tuple[str, ...]",
            _render_tuple(spec.input_names),
        )
    )
    if spec.hybrid is not None:
        lines.extend(
            _render_annotated_assignment(
                "hybrid_input_names",
                "Tuple[str, ...]",
                _render_tuple(spec.hybrid.input_names),
            )
        )
    lines.extend(
        _render_annotated_assignment(
            "output_names",
            "Tuple[str, ...]",
            _render_tuple(tuple(item.name for item in spec.observables)),
        )
    )
    return lines


def _render_state_input_bindings(spec: NonlinearModelSpec) -> list[str]:
    lines = [
        f"{_state_local(name)} = float(A_vec[{index}]) * p.A_unit"
        for index, name in enumerate(spec.state_names)
    ]
    lines.extend(
        f"{_input_local(name)} = float(u_vec[{index}]) * p.u_unit"
        for index, name in enumerate(spec.input_names)
    )
    return lines


def _render_aux_assignments(
    spec: NonlinearModelSpec,
    context: Mapping[str, str],
    *,
    names: set[str] | None = None,
) -> list[str]:
    lines: list[str] = []
    for aux in spec.aux:
        if names is not None and aux.name not in names:
            continue
        lines.extend(_render_assignment(_aux_local(aux.name), _render_expr(aux.expr, context)))
    return lines


def _render_rhs_array(spec: NonlinearModelSpec) -> list[str]:
    context = _symbol_context(spec)
    lines = ["return np.array(", "    ["]
    for rhs in spec.rhs:
        call = _render_call(
            "_to_magnitude",
            (_render_expr(rhs.expr, context), "derivative_unit", repr(f"RHS {rhs.state}")),
        )
        lines.extend(_indent_lines(_with_trailing_comma(call).splitlines(), levels=2))
    lines.extend(["    ],", "    dtype=float,", ")"])
    return lines


def _render_hybrid_api(
    spec: NonlinearModelSpec,
    class_name: str,
    observable_units: Mapping[str, str | None],
) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = [
        "",
        "",
        f"def build_hybrid(p: {class_name}):",
        '    """Build parameterized hybrid matrices and additive g term."""',
        f"    K = np.zeros(({len(spec.state_names)}, {len(spec.state_names)}), dtype=float)",
        (
            f"    B = np.zeros(({len(spec.state_names)}, "
            f"{len(hybrid.input_names)}), dtype=float)"
        ),
        "    K_unit = 1 / p.t_unit",
        "    B_unit = p.A_unit / (p.u_unit * p.t_unit)",
    ]
    lines.extend(_indent_lines(_render_hybrid_matrix_assignments(spec)))
    lines.extend(
        [
            '    K = as_float_matrix(K, name="K")',
            '    B = as_float_matrix(B, name="B")',
            "    derivative_unit = p.A_unit / p.t_unit",
            "",
            "    def g(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:",
            "        A_vec = np.asarray(A, dtype=float).reshape(-1)",
            f"        if A_vec.size != {len(spec.state_names)}:",
            "            raise ValueError(",
            f'                f"A has length {{A_vec.size}}, expected {len(spec.state_names)}"',
            "            )",
            "        _ = float(t)",
            "        if u_t is None:",
            f"            u_vec = np.zeros({len(hybrid.input_names)}, dtype=float)",
            "        else:",
            "            u_vec = np.asarray(u_t, dtype=float).reshape(-1)",
            f"        if u_vec.size != {len(hybrid.input_names)}:",
            "            raise ValueError(",
            (
                f'                f"u_t has length {{u_vec.size}}, '
                f'expected {len(hybrid.input_names)}"'
            ),
            "            )",
        ]
    )
    context = _hybrid_symbol_context(spec)
    lines.extend(_indent_lines(_render_hybrid_bindings(spec), levels=2))
    lines.extend(
        _indent_lines(
            _render_aux_assignments(
                spec,
                context,
                names=_hybrid_required_aux_names(spec),
            ),
            levels=2,
        )
    )
    lines.extend(_indent_lines(_render_g_array(spec, context), levels=2))
    lines.extend(["", "    meta = {"])
    lines.extend(
        _indent_lines(
            _render_meta_items(spec, observable_units, model_kind="hybrid"),
            levels=2,
        )
    )
    lines.extend(
        [
            "        'nonlinear_input_names': p.input_names,",
            "    }",
            "    return LinMatrices(K=K, B=B, meta=meta), g",
            "",
            "",
            "def make_model_hybrid(",
            f"    params: Optional[{class_name}] = None,",
            ") -> HybridLinNLModel:",
            '    """Factory returning the PyxCybSim HybridLinNLModel wrapper."""',
            "    p = nominal_params() if params is None else params",
            "    return HybridLinNLModel(",
            f"        name={spec.model_name!r},",
            "        params=p,",
            "        builder=build_hybrid,",
            "        state_names=p.state_names,",
            "        input_names=p.hybrid_input_names,",
            "        output_names=p.output_names,",
            "    )",
            "",
        ]
    )
    return lines


def _render_hybrid_matrix_assignments(spec: NonlinearModelSpec) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    state_index = {name: index for index, name in enumerate(spec.state_names)}
    input_index = {name: index for index, name in enumerate(hybrid.input_names)}
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    lines: list[str] = []
    for entry in (*hybrid.K_entries, *hybrid.B_entries):
        row = state_index[entry.row]
        col = state_index[entry.col] if entry.matrix == "K" else input_index[entry.col]
        call = _render_call(
            "_to_magnitude",
            (
                _render_parameter_expr(entry, context),
                "K_unit" if entry.matrix == "K" else "B_unit",
                repr(f"{entry.matrix}[{entry.row},{entry.col}]"),
            ),
        )
        lines.extend(_render_assignment(f"{entry.matrix}[{row}, {col}]", call))
    return lines


def _render_parameter_expr(
    entry: MatrixEntrySpec,
    context: Mapping[str, str],
) -> str:
    try:
        return _render_expr(entry.expr, context)
    except NonlinearModelSpecCodegenError as exc:
        raise NonlinearModelSpecCodegenError(
            f"{entry.matrix}[{entry.row},{entry.col}] must use parameters only: {exc}"
        ) from exc


def _render_hybrid_bindings(spec: NonlinearModelSpec) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = [
        f"{_state_local(name)} = float(A_vec[{index}]) * p.A_unit"
        for index, name in enumerate(spec.state_names)
    ]
    lines.extend(
        f"{_input_local(name)} = float(u_vec[{index}]) * p.u_unit"
        for index, name in enumerate(hybrid.input_names)
    )
    return lines


def _render_g_array(
    spec: NonlinearModelSpec,
    context: Mapping[str, str],
) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = ["return np.array(", "    ["]
    for entry in hybrid.g_entries:
        call = _render_call(
            "_to_magnitude",
            (
                _render_expr(entry.expr, context),
                "derivative_unit",
                repr(f"HYBRID G {entry.state}"),
            ),
        )
        lines.extend(_indent_lines(_with_trailing_comma(call).splitlines(), levels=2))
    lines.extend(["    ],", "    dtype=float,", ")"])
    return lines


def _render_meta_items(
    spec: NonlinearModelSpec,
    observable_units: Mapping[str, str | None],
    *,
    model_kind: str = "nonlinear",
) -> list[str]:
    items: list[tuple[str, str]] = [
        ("model", repr(spec.model_name)),
        ("model_kind", repr(model_kind)),
        ("state_names", "p.state_names"),
        (
            "input_names",
            "p.hybrid_input_names" if model_kind == "hybrid" else "p.input_names",
        ),
        ("output_names", "p.output_names"),
        ("t_unit", "p.t_unit"),
        ("A_unit", "p.A_unit"),
        ("u_unit", "p.u_unit"),
        ("observable_units", _render_literal_dict(dict(observable_units))),
        (
            "observable_sources",
            _render_literal_dict({item.name: item.source for item in spec.observables}),
        ),
        (
            "state_constraints",
            _render_literal_dict(
                {item.state: item.constraint for item in spec.state_constraints}
            ),
        ),
        ("declared_meta", _render_literal_dict(dict(spec.meta))),
    ]
    if spec.hybrid is not None:
        items.append(("hybrid_input_names", "p.hybrid_input_names"))
    if spec.units.volume is not None:
        items.append(("V_unit", "p.V_unit"))
    if spec.units.concentration is not None:
        items.append(("C_unit", "p.C_unit"))
    lines: list[str] = []
    for name, value in items:
        lines.extend(_render_dict_item(repr(name), value))
    return lines


def _symbol_context(spec: NonlinearModelSpec) -> dict[str, str]:
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    context.update({name: _state_local(name) for name in spec.state_names})
    context.update({name: _input_local(name) for name in spec.input_names})
    context.update({aux.name: _aux_local(aux.name) for aux in spec.aux})
    return context


def _hybrid_symbol_context(spec: NonlinearModelSpec) -> dict[str, str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return {}
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    context.update({name: _state_local(name) for name in spec.state_names})
    context.update({name: _input_local(name) for name in hybrid.input_names})
    context.update({aux.name: _aux_local(aux.name) for aux in spec.aux})
    return context


def _validate_hybrid_aux_context(spec: NonlinearModelSpec) -> None:
    hybrid = spec.hybrid
    if hybrid is None:
        return
    aux_by_name = {aux.name: aux for aux in spec.aux}
    required_aux = _hybrid_required_aux_names(spec)
    unavailable_inputs = set(spec.input_names) - set(hybrid.input_names)
    for name in sorted(required_aux):
        bad = sorted(iter_symbols(aux_by_name[name].expr) & unavailable_inputs)
        if bad:
            raise NonlinearModelSpecCodegenError(
                f"HYBRID G auxiliary {name!r} references unavailable nonlinear "
                f"input(s): {', '.join(bad)}"
            )


def _hybrid_required_aux_names(spec: NonlinearModelSpec) -> set[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return set()
    aux_by_name = {aux.name: aux for aux in spec.aux}
    required: set[str] = set()
    pending = [
        symbol
        for entry in hybrid.g_entries
        for symbol in iter_symbols(entry.expr)
        if symbol in aux_by_name
    ]
    while pending:
        name = pending.pop()
        if name in required:
            continue
        required.add(name)
        pending.extend(
            symbol
            for symbol in iter_symbols(aux_by_name[name].expr)
            if symbol in aux_by_name
        )
    return required


def _render_expr(expr: ExprNode, context: Mapping[str, str]) -> str:
    if isinstance(expr, NumberExpr):
        return repr(float(expr.value))
    if isinstance(expr, SymbolExpr):
        try:
            return context[expr.name]
        except KeyError as exc:
            raise NonlinearModelSpecCodegenError(
                f"unresolved expression symbol {expr.name!r}"
            ) from exc
    if isinstance(expr, UnaryExpr):
        return _render_unary(expr.op, _render_expr(expr.operand, context))
    if isinstance(expr, BinaryExpr):
        return _render_binary(
            _render_expr(expr.left, context),
            expr.op,
            _render_expr(expr.right, context),
        )
    raise NonlinearModelSpecCodegenError(f"unsupported expression node {type(expr)!r}")


def _render_assignment(name: str, value: str) -> list[str]:
    compact = f"{name} = {value}"
    if "\n" not in value and len(compact) <= 72:
        return [compact]
    return [f"{name} = (", *_indent_lines(value.splitlines()), ")"]


def _render_annotated_assignment(name: str, annotation: str, value: str) -> list[str]:
    compact = f"{name}: {annotation} = {value}"
    if "\n" not in value and len(compact) <= 72:
        return [compact]
    return [f"{name}: {annotation} = (", *_indent_lines(value.splitlines()), ")"]


def _render_call(function: str, args: tuple[str, ...]) -> str:
    lines = [f"{function}("]
    for arg in args:
        lines.extend(_indent_lines(_with_trailing_comma(arg).splitlines()))
    lines.append(")")
    return "\n".join(lines)


def _render_binary(left: str, op: str, right: str) -> str:
    compact = f"({left} {op} {right})"
    if "\n" not in left and "\n" not in right and len(compact) <= 60:
        return compact
    return "\n".join(
        ["(", *_indent_lines(left.splitlines()), *_indent_lines([f"{op} {right}"]), ")"]
    )


def _render_unary(op: str, operand: str) -> str:
    compact = f"({op}{operand})"
    if "\n" not in operand and len(compact) <= 60:
        return compact
    return "\n".join(["(", *_indent_lines([op, *operand.splitlines()]), ")"])


def _render_dict_item(key: str, value: str) -> list[str]:
    compact = f"{key}: {value},"
    if "\n" not in value and len(compact) <= 68:
        return [compact]
    return [f"{key}: (", *_indent_lines(value.splitlines()), "),"]


def _render_literal_dict(values: Mapping[str, object]) -> str:
    if not values:
        return "{}"
    compact = repr(dict(values))
    if len(compact) <= 52:
        return compact
    lines = ["{"]
    for key, value in values.items():
        lines.extend(_indent_lines(_render_dict_item(repr(key), _render_literal(value))))
    lines.append("}")
    return "\n".join(lines)


def _render_literal(value: object) -> str:
    rendered = repr(value)
    if not isinstance(value, str) or len(rendered) <= 52:
        return rendered
    chunks: list[str] = []
    remaining = value
    while remaining:
        chunk_length = 1
        for candidate_length in range(1, len(remaining) + 1):
            if len(repr(remaining[:candidate_length])) > 52:
                break
            chunk_length = candidate_length
        chunks.append(repr(remaining[:chunk_length]))
        remaining = remaining[chunk_length:]
    return "\n".join(["(", *_indent_lines(chunks), ")"])


def _render_tuple(values: tuple[str, ...]) -> str:
    compact = repr(values)
    if len(compact) <= 52:
        return compact
    return "\n".join(["(", *(f"    {value!r}," for value in values), ")"])


def _with_trailing_comma(value: str) -> str:
    lines = value.splitlines()
    lines[-1] = f"{lines[-1]},"
    return "\n".join(lines)


def _indent_lines(lines: list[str], *, levels: int = 1) -> list[str]:
    prefix = _INDENT * levels
    return [f"{prefix}{line}" if line else "" for line in lines]


def _render_unit_expr(unit: str) -> str:
    return _UnitExprParser(_tokenize_unit(unit), unit).parse()


def _tokenize_unit(unit: str) -> tuple[str, ...]:
    compact = unit.replace(" ", "")
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\*\*|[+-]?\d+|[*/()]", compact)
    if "".join(tokens) != compact:
        raise NonlinearModelSpecCodegenError(
            f"unit string cannot be safely rendered: {unit!r}"
        )
    return tuple(tokens)


class _UnitExprParser:
    def __init__(self, tokens: tuple[str, ...], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._pos = 0

    def parse(self) -> str:
        if not self._tokens:
            raise NonlinearModelSpecCodegenError("empty unit string")
        expr = self._parse_product()
        if self._peek() is not None:
            raise NonlinearModelSpecCodegenError(
                f"could not render full unit string {self._source!r}"
            )
        return expr

    def _parse_product(self) -> str:
        expr = self._parse_atom()
        while self._peek() in {"*", "/"}:
            op = self._advance()
            expr = _render_binary(expr, op, self._parse_atom())
        return expr

    def _parse_atom(self) -> str:
        token = self._peek()
        if token is None:
            raise NonlinearModelSpecCodegenError(
                f"unexpected end of unit string {self._source!r}"
            )
        if token == "1":
            self._advance()
            return "1"
        if token == "(":
            self._advance()
            expr = self._parse_product()
            if self._peek() != ")":
                raise NonlinearModelSpecCodegenError(
                    f"missing ')' in unit string {self._source!r}"
                )
            self._advance()
            return expr
        if _is_identifier(token):
            self._advance()
            return f"ureg.{token}"
        raise NonlinearModelSpecCodegenError(
            f"unsafe unit token {token!r} in {self._source!r}"
        )

    def _peek(self) -> str | None:
        return None if self._pos >= len(self._tokens) else self._tokens[self._pos]

    def _advance(self) -> str:
        token = self._tokens[self._pos]
        self._pos += 1
        return token


def _resolve_module_name(spec: NonlinearModelSpec, module_name: str | None) -> str:
    candidate = _to_snake_case(spec.model_name) if module_name is None else module_name
    if not _is_identifier(candidate) or keyword.iskeyword(candidate):
        raise NonlinearModelSpecCodegenError(f"invalid module name {candidate!r}")
    return candidate


def _params_class_name(model_name: str) -> str:
    if not _is_identifier(model_name) or keyword.iskeyword(model_name):
        raise NonlinearModelSpecCodegenError(f"invalid model name {model_name!r}")
    return f"{model_name}Params"


def _validate_generated_names(spec: NonlinearModelSpec) -> None:
    reserved = {
        "t_unit",
        "A_unit",
        "u_unit",
        "V_unit",
        "C_unit",
        "state_names",
        "input_names",
        "hybrid_input_names",
        "output_names",
    }
    collisions = sorted(reserved & {parameter.name for parameter in spec.parameters})
    if collisions:
        raise NonlinearModelSpecCodegenError(
            f"parameter name(s) collide with generated fields: {', '.join(collisions)}"
        )


def _state_local(name: str) -> str:
    return f"_state_{name}"


def _input_local(name: str) -> str:
    return f"_input_{name}"


def _aux_local(name: str) -> str:
    return f"_aux_{name}"


def _to_snake_case(name: str) -> str:
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    second = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first)
    candidate = re.sub(r"_+", "_", second).strip("_").lower()
    if not candidate:
        raise NonlinearModelSpecCodegenError(f"cannot derive module name from {name!r}")
    return candidate


def _is_identifier(value: str) -> bool:
    return re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", value) is not None


def _ensure_line_lengths(source: str) -> None:
    long_lines = [(number, len(line)) for number, line in enumerate(source.splitlines(), 1)
                  if len(line) > _GENERATED_LINE_LENGTH]
    if long_lines:
        raise NonlinearModelSpecCodegenError(
            f"generated source contains lines longer than {_GENERATED_LINE_LENGTH}: "
            f"{long_lines}"
        )


def _default_output_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "models"
