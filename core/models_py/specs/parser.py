"""Parser for human-readable LINEAR and NONLINEAR model specs v0.1.

The parser dispatches from the shared MODEL/TYPE/VERSION header into the
existing linear IR or the transitional nonlinear IR. It performs structural
validation only: required sections, identifiers, duplicates, matrix-entry
shape, symbol existence, complete nonlinear RHS coverage, and complete optional
hybrid blocks.

It does not perform dimensional validation, unit conversion, lowering, code
generation, runtime model construction, or integration with scenarios,
datasets, notebooks, or metrics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .diagnostics import ModelSpecParseError
from .expressions import iter_symbols, parse_expr
from .ir import (
    LinearModelSpec,
    LinearVariantSpec,
    MatrixEntrySpec,
    ObservableSpec,
    ParameterSpec,
    UnitSpec,
)
from .nonlinear_ir import (
    AuxSpec,
    GEntrySpec,
    HybridSpec,
    NonlinearModelSpec,
    RhsSpec,
    StateConstraintSpec,
)


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_NUMBER_RE = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_PARAM_RE = re.compile(
    rf"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>[+-]?{_NUMBER_RE})(?:\s+(?P<unit>.*\S))?\s*$"
)
_MATRIX_RE = re.compile(
    r"^(?P<matrix>[KB])\s*\[\s*(?P<row>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<col>[A-Za-z_][A-Za-z0-9_]*)\s*\]\s*=\s*(?P<expr>.+?)\s*$"
)
_ASSIGN_RE = re.compile(r"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<expr>.+?)\s*$")
_RHS_RE = re.compile(
    r"^d\s*/\s*dt\s+(?P<state>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<expr>.+?)\s*$"
)
_G_RE = re.compile(
    r"^g\s*\[\s*(?P<state>[A-Za-z_][A-Za-z0-9_]*)\s*\]\s*=\s*(?P<expr>.+?)\s*$"
)
_CONSTRAINT_RE = re.compile(
    r"^(?P<state>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<constraint>\S.*?)\s*$"
)

_HEADER_KEYS = {"MODEL", "TYPE", "VERSION"}
_LINEAR_SECTIONS = {
    "UNITS",
    "PARAMETERS",
    "META",
    "STATES CORE",
    "STATES EXTENDED",
    "INPUTS CORE",
    "INPUTS EXTENDED",
    "KCORE NONZERO",
    "KEXT NONZERO",
    "BCORE NONZERO",
    "BEXT NONZERO",
    "OBSERVABLES CORE",
    "OBSERVABLES EXTENDED",
}
_LINEAR_REQUIRED_SECTIONS = {
    "UNITS",
    "PARAMETERS",
    "STATES CORE",
    "STATES EXTENDED",
    "INPUTS CORE",
    "INPUTS EXTENDED",
    "KCORE NONZERO",
    "KEXT NONZERO",
    "BCORE NONZERO",
    "BEXT NONZERO",
}
_NONLINEAR_SECTIONS = {
    "UNITS",
    "PARAMETERS",
    "STATES",
    "INPUTS",
    "AUX",
    "RHS",
    "OBSERVABLES",
    "STATE CONSTRAINTS",
    "HYBRID INPUTS",
    "HYBRID K NONZERO",
    "HYBRID B NONZERO",
    "HYBRID G",
    "META",
}
_NONLINEAR_REQUIRED_SECTIONS = {"UNITS", "PARAMETERS", "STATES", "INPUTS", "RHS"}
_HYBRID_SECTIONS = {
    "HYBRID INPUTS",
    "HYBRID K NONZERO",
    "HYBRID B NONZERO",
    "HYBRID G",
}
_SUPPORTED_SECTIONS = _LINEAR_SECTIONS | _NONLINEAR_SECTIONS


@dataclass(frozen=True)
class _Line:
    number: int
    text: str


def parse_model_spec(text: str) -> LinearModelSpec | NonlinearModelSpec:
    """Parse a declarative v0.1 model specification and dispatch by ``TYPE``.

    ``TYPE: linear`` preserves the established ``LinearModelSpec`` path.
    ``TYPE: nonlinear`` returns the transitional immutable
    ``NonlinearModelSpec`` parser IR. Unknown types and versions other than
    ``0.1`` raise ``ModelSpecParseError``.

    Parsing performs structural checks only. It does not validate dimensions,
    infer units, lower expressions, generate source, or create runtime models.
    """

    header, sections = _collect_header_and_sections(text)
    model_name = _require_header(header, "MODEL")
    model_type = _require_header(header, "TYPE")
    version = _require_header(header, "VERSION")

    if not _is_identifier(model_name):
        raise ModelSpecParseError(f"invalid MODEL identifier {model_name!r}")
    if version != "0.1":
        raise ModelSpecParseError(f"unsupported VERSION {version!r}; expected '0.1'")
    if model_type == "linear":
        return _parse_linear_model_spec(model_name, sections)
    if model_type == "nonlinear":
        return _parse_nonlinear_model_spec(model_name, sections)
    raise ModelSpecParseError(f"unknown TYPE {model_type!r}")


def _parse_linear_model_spec(
    model_name: str,
    sections: dict[str, tuple[_Line, ...]],
) -> LinearModelSpec:
    _require_sections_for_type(
        sections,
        supported=_LINEAR_SECTIONS,
        required=_LINEAR_REQUIRED_SECTIONS,
        model_type="linear",
    )

    units = _parse_units(sections["UNITS"])
    parameters = _parse_parameters(sections["PARAMETERS"])
    parameter_names = {parameter.name for parameter in parameters}

    core_states = _parse_identifier_list(sections["STATES CORE"], "STATES CORE")
    extended_states = _parse_identifier_list(sections["STATES EXTENDED"], "STATES EXTENDED")
    core_inputs = _parse_identifier_list(sections["INPUTS CORE"], "INPUTS CORE")
    extended_inputs = _parse_identifier_list(sections["INPUTS EXTENDED"], "INPUTS EXTENDED")
    _require_ordered_subset(core_states, extended_states, "core states", "extended states")
    _require_ordered_subset(core_inputs, extended_inputs, "core inputs", "extended inputs")

    core = LinearVariantSpec(
        state_names=core_states,
        input_names=core_inputs,
        K_entries=_parse_matrix_entries(
            sections["KCORE NONZERO"],
            "KCORE NONZERO",
            "K",
            states=core_states,
            inputs=core_inputs,
            parameter_names=parameter_names,
        ),
        B_entries=_parse_matrix_entries(
            sections["BCORE NONZERO"],
            "BCORE NONZERO",
            "B",
            states=core_states,
            inputs=core_inputs,
            parameter_names=parameter_names,
        ),
        observables=_parse_observables(
            sections.get("OBSERVABLES CORE", ()),
            "OBSERVABLES CORE",
            states=core_states,
            inputs=core_inputs,
            parameter_names=parameter_names,
        ),
    )
    extended = LinearVariantSpec(
        state_names=extended_states,
        input_names=extended_inputs,
        K_entries=_parse_matrix_entries(
            sections["KEXT NONZERO"],
            "KEXT NONZERO",
            "K",
            states=extended_states,
            inputs=extended_inputs,
            parameter_names=parameter_names,
        ),
        B_entries=_parse_matrix_entries(
            sections["BEXT NONZERO"],
            "BEXT NONZERO",
            "B",
            states=extended_states,
            inputs=extended_inputs,
            parameter_names=parameter_names,
        ),
        observables=_parse_observables(
            sections.get("OBSERVABLES EXTENDED", ()),
            "OBSERVABLES EXTENDED",
            states=extended_states,
            inputs=extended_inputs,
            parameter_names=parameter_names,
        ),
    )

    return LinearModelSpec(
        model_name=model_name,
        version="0.1",
        units=units,
        parameters=parameters,
        core=core,
        extended=extended,
        meta=_parse_meta(sections.get("META", ())),
    )


def _parse_nonlinear_model_spec(
    model_name: str,
    sections: dict[str, tuple[_Line, ...]],
) -> NonlinearModelSpec:
    _require_sections_for_type(
        sections,
        supported=_NONLINEAR_SECTIONS,
        required=_NONLINEAR_REQUIRED_SECTIONS,
        model_type="nonlinear",
    )
    units = _parse_units(sections["UNITS"])
    parameters = _parse_parameters(sections["PARAMETERS"])
    parameter_names = {parameter.name for parameter in parameters}
    state_names = _parse_identifier_list(sections["STATES"], "STATES")
    input_names = _parse_identifier_list(sections["INPUTS"], "INPUTS")
    aux = _parse_aux(
        sections.get("AUX", ()),
        parameter_names=parameter_names,
        state_names=state_names,
        input_names=input_names,
    )
    aux_names = {entry.name for entry in aux}
    rhs = _parse_rhs(
        sections["RHS"],
        state_names=state_names,
        allowed_symbols=parameter_names | set(state_names) | set(input_names) | aux_names,
    )
    observables = _parse_nonlinear_observables(
        sections.get("OBSERVABLES", ()),
        parameter_names=parameter_names,
        state_names=state_names,
        input_names=input_names,
        aux_names=aux_names,
    )
    state_constraints = _parse_state_constraints(
        sections.get("STATE CONSTRAINTS", ()),
        state_names=state_names,
    )
    hybrid = _parse_hybrid(
        sections,
        state_names=state_names,
        parameter_names=parameter_names,
        aux_names=aux_names,
    )
    return NonlinearModelSpec(
        model_name=model_name,
        version="0.1",
        units=units,
        parameters=parameters,
        state_names=state_names,
        input_names=input_names,
        aux=aux,
        rhs=rhs,
        observables=observables,
        state_constraints=state_constraints,
        hybrid=hybrid,
        meta=_parse_meta(sections.get("META", ())),
    )


def parse_nonlinear_model_spec(text: str) -> NonlinearModelSpec:
    """Parse text and require an immutable NONLINEAR v0.1 parser IR.

    This convenience wrapper uses ``parse_model_spec`` and rejects the linear
    dispatch result. It performs no dimensional validation, lowering, code
    generation, or runtime model construction.
    """

    spec = parse_model_spec(text)
    if not isinstance(spec, NonlinearModelSpec):
        raise ModelSpecParseError("expected TYPE: nonlinear")
    return spec


def parse_model_spec_file(path: str | Path) -> LinearModelSpec | NonlinearModelSpec:
    """Read a model-spec file and dispatch its v0.1 parser IR by ``TYPE``.

    The returned object is declarative parser output only; no validation,
    lowering, code generation, or runtime integration occurs.
    """

    spec_path = Path(path)
    return parse_model_spec(spec_path.read_text(encoding="utf-8"))


def _require_sections_for_type(
    sections: dict[str, tuple[_Line, ...]],
    *,
    supported: set[str],
    required: set[str],
    model_type: str,
) -> None:
    unexpected = sorted(set(sections) - supported)
    if unexpected:
        raise ModelSpecParseError(
            f"section(s) not valid for TYPE: {model_type}: {', '.join(unexpected)}"
        )
    missing = sorted(required - set(sections))
    if missing:
        raise ModelSpecParseError(f"missing required section(s): {', '.join(missing)}")


def _collect_header_and_sections(text: str) -> tuple[dict[str, str], dict[str, tuple[_Line, ...]]]:
    header: dict[str, str] = {}
    section_lines: dict[str, list[_Line]] = {}
    current_section: str | None = None
    body_started = False

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        if line.endswith(":"):
            body_started = True
            section_name = line[:-1].strip().upper()
            if section_name not in _SUPPORTED_SECTIONS:
                raise ModelSpecParseError(
                    f"unknown section {section_name!r}", line=line_number
                )
            if section_name in section_lines:
                raise ModelSpecParseError(
                    f"duplicate section {section_name!r}",
                    line=line_number,
                    section=section_name,
                )
            section_lines[section_name] = []
            current_section = section_name
            continue

        header_key, header_value = _parse_header_line(line)
        if header_key is not None:
            if body_started:
                raise ModelSpecParseError(
                    f"header field {header_key} must appear before body sections",
                    line=line_number,
                    section=current_section,
                )
            if header_key in header:
                raise ModelSpecParseError(f"duplicate header field {header_key}", line=line_number)
            header[header_key] = header_value
            continue

        if current_section is None:
            raise ModelSpecParseError("expected MODEL, TYPE, VERSION, or a section header", line=line_number)
        section_lines[current_section].append(_Line(line_number, line))

    return header, {key: tuple(value) for key, value in section_lines.items()}


def _parse_header_line(line: str) -> tuple[str | None, str]:
    if ":" not in line:
        return None, ""
    key, value = line.split(":", 1)
    key = key.strip().upper()
    if key not in _HEADER_KEYS:
        return None, ""
    value = value.strip()
    if not value:
        raise ModelSpecParseError(f"missing value for header field {key}")
    return key, value


def _require_header(header: dict[str, str], key: str) -> str:
    try:
        return header[key]
    except KeyError as exc:
        raise ModelSpecParseError(f"missing required header field {key}") from exc


def _parse_units(lines: Iterable[_Line]) -> UnitSpec:
    values: dict[str, str] = {}
    for line in lines:
        if ":" not in line.text:
            raise ModelSpecParseError("expected unit key: value", line=line.number, section="UNITS")
        key, value = line.text.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not _is_identifier(key):
            raise ModelSpecParseError(f"invalid unit key {key!r}", line=line.number, section="UNITS")
        if not value:
            raise ModelSpecParseError(f"missing unit value for {key!r}", line=line.number, section="UNITS")
        if key in values:
            raise ModelSpecParseError(f"duplicate unit key {key!r}", line=line.number, section="UNITS")
        values[key] = value

    missing = [name for name in ("time", "amount", "input") if name not in values]
    if missing:
        raise ModelSpecParseError(f"missing required unit key(s): {', '.join(missing)}", section="UNITS")
    extra = {key: value for key, value in values.items() if key not in {"time", "amount", "input", "volume", "concentration"}}
    return UnitSpec(
        time=values["time"],
        amount=values["amount"],
        input=values["input"],
        volume=values.get("volume"),
        concentration=values.get("concentration"),
        extra=extra,
    )


def _parse_parameters(lines: Iterable[_Line]) -> tuple[ParameterSpec, ...]:
    parameters: list[ParameterSpec] = []
    seen: set[str] = set()
    for line in lines:
        match = _PARAM_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError("expected parameter assignment", line=line.number, section="PARAMETERS")
        name = match.group("name")
        if name in seen:
            raise ModelSpecParseError(
                f"duplicate parameter {name!r}", line=line.number, section="PARAMETERS"
            )
        seen.add(name)
        unit = match.group("unit")
        parameters.append(
            ParameterSpec(
                name=name,
                value=float(match.group("value")),
                unit=None if unit is None else unit.strip(),
            )
        )
    return tuple(parameters)


def _parse_identifier_list(lines: Iterable[_Line], section: str) -> tuple[str, ...]:
    names: list[str] = []
    seen: set[str] = set()
    for line in lines:
        name = line.text.strip()
        if not _is_identifier(name):
            raise ModelSpecParseError(f"invalid identifier {name!r}", line=line.number, section=section)
        if name in seen:
            raise ModelSpecParseError(f"duplicate identifier {name!r}", line=line.number, section=section)
        seen.add(name)
        names.append(name)
    if not names:
        raise ModelSpecParseError("section must declare at least one identifier", section=section)
    return tuple(names)


def _parse_matrix_entries(
    lines: Iterable[_Line],
    section: str,
    expected_matrix: str,
    *,
    states: tuple[str, ...],
    inputs: tuple[str, ...],
    parameter_names: set[str],
) -> tuple[MatrixEntrySpec, ...]:
    state_set = set(states)
    input_set = set(inputs)
    seen: set[tuple[str, str]] = set()
    entries: list[MatrixEntrySpec] = []
    for line in lines:
        match = _MATRIX_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError("expected matrix entry", line=line.number, section=section)
        matrix = match.group("matrix")
        row = match.group("row")
        col = match.group("col")
        expr_source = match.group("expr").strip()
        if matrix != expected_matrix:
            raise ModelSpecParseError(
                f"section expects {expected_matrix} entries, got {matrix}",
                line=line.number,
                section=section,
            )
        key = (row, col)
        if key in seen:
            raise ModelSpecParseError(
                f"duplicate matrix entry {matrix}[{row},{col}]",
                line=line.number,
                section=section,
            )
        seen.add(key)
        if row not in state_set:
            raise ModelSpecParseError(
                f"matrix row {row!r} is not a declared state",
                line=line.number,
                section=section,
            )
        if matrix == "K" and col not in state_set:
            raise ModelSpecParseError(
                f"K matrix column {col!r} is not a declared state",
                line=line.number,
                section=section,
            )
        if matrix == "B" and col not in input_set:
            raise ModelSpecParseError(
                f"B matrix column {col!r} is not a declared input",
                line=line.number,
                section=section,
            )
        expr = _parse_expr_at_line(expr_source, line.number, section)
        _require_only_parameters(expr, parameter_names, line.number, section)
        entries.append(MatrixEntrySpec(matrix=matrix, row=row, col=col, expr=expr, source=expr_source))
    return tuple(entries)


def _parse_observables(
    lines: Iterable[_Line],
    section: str,
    *,
    states: tuple[str, ...],
    inputs: tuple[str, ...],
    parameter_names: set[str],
) -> tuple[ObservableSpec, ...]:
    state_set = set(states)
    input_set = set(inputs)
    allowed_symbols = parameter_names | state_set
    seen: set[str] = set()
    observables: list[ObservableSpec] = []
    for line in lines:
        match = _ASSIGN_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError("expected observable assignment", line=line.number, section=section)
        name = match.group("name")
        if name in seen:
            raise ModelSpecParseError(
                f"duplicate observable {name!r}", line=line.number, section=section
            )
        seen.add(name)
        expr_source = match.group("expr").strip()
        expr = _parse_expr_at_line(expr_source, line.number, section)
        symbols = iter_symbols(expr)
        input_symbols = sorted(symbols & input_set)
        if input_symbols:
            raise ModelSpecParseError(
                f"observable expression cannot reference inputs: {', '.join(input_symbols)}",
                line=line.number,
                section=section,
            )
        unknown = sorted(symbols - allowed_symbols)
        if unknown:
            raise ModelSpecParseError(
                f"undefined observable symbol(s): {', '.join(unknown)}",
                line=line.number,
                section=section,
            )
        observables.append(ObservableSpec(name=name, expr=expr, source=expr_source))
    return tuple(observables)


def _parse_aux(
    lines: Iterable[_Line],
    *,
    parameter_names: set[str],
    state_names: tuple[str, ...],
    input_names: tuple[str, ...],
) -> tuple[AuxSpec, ...]:
    reserved = parameter_names | set(state_names) | set(input_names)
    available = set(reserved)
    seen: set[str] = set()
    aux: list[AuxSpec] = []
    for line in lines:
        match = _ASSIGN_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError(
                "expected auxiliary assignment",
                line=line.number,
                section="AUX",
            )
        name = match.group("name")
        if name in seen:
            raise ModelSpecParseError(
                f"duplicate auxiliary {name!r}",
                line=line.number,
                section="AUX",
            )
        if name in reserved:
            raise ModelSpecParseError(
                f"auxiliary name {name!r} collides with a parameter, state, or input",
                line=line.number,
                section="AUX",
            )
        expr_source = match.group("expr").strip()
        expr = _parse_expr_at_line(expr_source, line.number, "AUX")
        _require_known_symbols(
            expr,
            available,
            line=line.number,
            section="AUX",
            label="auxiliary expression",
        )
        seen.add(name)
        available.add(name)
        aux.append(AuxSpec(name=name, expr=expr, source=expr_source))
    return tuple(aux)


def _parse_rhs(
    lines: Iterable[_Line],
    *,
    state_names: tuple[str, ...],
    allowed_symbols: set[str],
) -> tuple[RhsSpec, ...]:
    state_set = set(state_names)
    by_state: dict[str, RhsSpec] = {}
    for line in lines:
        match = _RHS_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError(
                "expected RHS equation 'd/dt <state> = <expr>'",
                line=line.number,
                section="RHS",
            )
        state = match.group("state")
        if state not in state_set:
            raise ModelSpecParseError(
                f"RHS state {state!r} is not declared in STATES",
                line=line.number,
                section="RHS",
            )
        if state in by_state:
            raise ModelSpecParseError(
                f"duplicate RHS for state {state!r}",
                line=line.number,
                section="RHS",
            )
        expr_source = match.group("expr").strip()
        expr = _parse_expr_at_line(expr_source, line.number, "RHS")
        _require_known_symbols(
            expr,
            allowed_symbols,
            line=line.number,
            section="RHS",
            label="RHS expression",
        )
        by_state[state] = RhsSpec(state=state, expr=expr, source=expr_source)
    _require_complete_state_entries(by_state, state_names, section="RHS", entry_label="RHS")
    return tuple(by_state[state] for state in state_names)


def _parse_nonlinear_observables(
    lines: Iterable[_Line],
    *,
    parameter_names: set[str],
    state_names: tuple[str, ...],
    input_names: tuple[str, ...],
    aux_names: set[str],
) -> tuple[ObservableSpec, ...]:
    allowed_symbols = parameter_names | set(state_names) | aux_names
    input_set = set(input_names)
    seen: set[str] = set()
    observables: list[ObservableSpec] = []
    for line in lines:
        match = _ASSIGN_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError(
                "expected observable assignment",
                line=line.number,
                section="OBSERVABLES",
            )
        name = match.group("name")
        if name in seen:
            raise ModelSpecParseError(
                f"duplicate observable {name!r}",
                line=line.number,
                section="OBSERVABLES",
            )
        expr_source = match.group("expr").strip()
        expr = _parse_expr_at_line(expr_source, line.number, "OBSERVABLES")
        input_symbols = sorted(iter_symbols(expr) & input_set)
        if input_symbols:
            raise ModelSpecParseError(
                f"observable expression cannot reference inputs: {', '.join(input_symbols)}",
                line=line.number,
                section="OBSERVABLES",
            )
        _require_known_symbols(
            expr,
            allowed_symbols,
            line=line.number,
            section="OBSERVABLES",
            label="observable expression",
        )
        seen.add(name)
        observables.append(ObservableSpec(name=name, expr=expr, source=expr_source))
    return tuple(observables)


def _parse_state_constraints(
    lines: Iterable[_Line],
    *,
    state_names: tuple[str, ...],
) -> tuple[StateConstraintSpec, ...]:
    state_set = set(state_names)
    seen: set[str] = set()
    constraints: list[StateConstraintSpec] = []
    for line in lines:
        match = _CONSTRAINT_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError(
                "expected state constraint '<state>: nonnegative'",
                line=line.number,
                section="STATE CONSTRAINTS",
            )
        state = match.group("state")
        constraint = match.group("constraint")
        if state not in state_set:
            raise ModelSpecParseError(
                f"state constraint references undeclared state {state!r}",
                line=line.number,
                section="STATE CONSTRAINTS",
            )
        if state in seen:
            raise ModelSpecParseError(
                f"duplicate state constraint for {state!r}",
                line=line.number,
                section="STATE CONSTRAINTS",
            )
        if constraint != "nonnegative":
            raise ModelSpecParseError(
                f"unsupported state constraint {constraint!r}; expected 'nonnegative'",
                line=line.number,
                section="STATE CONSTRAINTS",
            )
        seen.add(state)
        constraints.append(
            StateConstraintSpec(
                state=state,
                constraint="nonnegative",
                source=line.text,
            )
        )
    return tuple(constraints)


def _parse_hybrid(
    sections: dict[str, tuple[_Line, ...]],
    *,
    state_names: tuple[str, ...],
    parameter_names: set[str],
    aux_names: set[str],
) -> HybridSpec | None:
    present = _HYBRID_SECTIONS & set(sections)
    if not present:
        return None
    missing = sorted(_HYBRID_SECTIONS - present)
    if missing:
        raise ModelSpecParseError(
            f"incomplete hybrid block; missing section(s): {', '.join(missing)}"
        )
    input_names = _parse_identifier_list(sections["HYBRID INPUTS"], "HYBRID INPUTS")
    K_entries = _parse_matrix_entries(
        sections["HYBRID K NONZERO"],
        "HYBRID K NONZERO",
        "K",
        states=state_names,
        inputs=input_names,
        parameter_names=parameter_names,
    )
    B_entries = _parse_matrix_entries(
        sections["HYBRID B NONZERO"],
        "HYBRID B NONZERO",
        "B",
        states=state_names,
        inputs=input_names,
        parameter_names=parameter_names,
    )
    g_entries = _parse_g_entries(
        sections["HYBRID G"],
        state_names=state_names,
        allowed_symbols=parameter_names | set(state_names) | set(input_names) | aux_names,
    )
    return HybridSpec(
        input_names=input_names,
        K_entries=K_entries,
        B_entries=B_entries,
        g_entries=g_entries,
    )


def _parse_g_entries(
    lines: Iterable[_Line],
    *,
    state_names: tuple[str, ...],
    allowed_symbols: set[str],
) -> tuple[GEntrySpec, ...]:
    state_set = set(state_names)
    by_state: dict[str, GEntrySpec] = {}
    for line in lines:
        match = _G_RE.match(line.text)
        if match is None:
            raise ModelSpecParseError(
                "expected hybrid residual 'g[<state>] = <expr>'",
                line=line.number,
                section="HYBRID G",
            )
        state = match.group("state")
        if state not in state_set:
            raise ModelSpecParseError(
                f"hybrid g state {state!r} is not declared in STATES",
                line=line.number,
                section="HYBRID G",
            )
        if state in by_state:
            raise ModelSpecParseError(
                f"duplicate hybrid g entry for state {state!r}",
                line=line.number,
                section="HYBRID G",
            )
        expr_source = match.group("expr").strip()
        expr = _parse_expr_at_line(expr_source, line.number, "HYBRID G")
        _require_known_symbols(
            expr,
            allowed_symbols,
            line=line.number,
            section="HYBRID G",
            label="hybrid g expression",
        )
        by_state[state] = GEntrySpec(state=state, expr=expr, source=expr_source)
    _require_complete_state_entries(
        by_state,
        state_names,
        section="HYBRID G",
        entry_label="hybrid g",
    )
    return tuple(by_state[state] for state in state_names)


def _require_known_symbols(
    expr,
    allowed_symbols: set[str],
    *,
    line: int,
    section: str,
    label: str,
) -> None:
    unknown = sorted(iter_symbols(expr) - allowed_symbols)
    if unknown:
        raise ModelSpecParseError(
            f"{label} contains undefined symbol(s): {', '.join(unknown)}",
            line=line,
            section=section,
        )


def _require_complete_state_entries(
    entries: dict[str, object],
    state_names: tuple[str, ...],
    *,
    section: str,
    entry_label: str,
) -> None:
    missing = [state for state in state_names if state not in entries]
    if missing:
        raise ModelSpecParseError(
            f"missing {entry_label} entry for state(s): {', '.join(missing)}",
            section=section,
        )


def _parse_meta(lines: Iterable[_Line]) -> dict[str, str]:
    meta: dict[str, str] = {}
    for line in lines:
        if ":" in line.text:
            key, value = line.text.split(":", 1)
        elif "=" in line.text:
            key, value = line.text.split("=", 1)
        else:
            raise ModelSpecParseError("expected meta key/value line", line=line.number, section="META")
        key = key.strip()
        value = value.strip()
        if not key:
            raise ModelSpecParseError("empty meta key", line=line.number, section="META")
        if key in meta:
            raise ModelSpecParseError(f"duplicate meta key {key!r}", line=line.number, section="META")
        meta[key] = value
    return meta


def _parse_expr_at_line(expr_source: str, line: int, section: str):
    try:
        return parse_expr(expr_source)
    except ModelSpecParseError as exc:
        raise ModelSpecParseError(exc.message, line=line, section=section) from exc


def _require_only_parameters(expr, parameter_names: set[str], line: int, section: str) -> None:
    unknown = sorted(iter_symbols(expr) - parameter_names)
    if unknown:
        raise ModelSpecParseError(
            f"matrix expression symbols must be declared parameters only: {', '.join(unknown)}",
            line=line,
            section=section,
        )


def _require_ordered_subset(
    subset: tuple[str, ...],
    containing: tuple[str, ...],
    subset_label: str,
    containing_label: str,
) -> None:
    cursor = 0
    for name in containing:
        if cursor < len(subset) and subset[cursor] == name:
            cursor += 1
    if cursor != len(subset):
        raise ModelSpecParseError(f"{subset_label} must be present in {containing_label} in order")


def _is_identifier(value: str) -> bool:
    return _IDENT_RE.match(value) is not None
