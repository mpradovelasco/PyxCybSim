"""Parser for human-readable LINEAR model specification text v0.1.

The parser accepts the declarative text format headed by MODEL, TYPE: linear,
and VERSION: 0.1, then converts supported sections into the typed IR from
``core.models_py.specs.ir``. It performs only structural validation that belongs
at the model-definition boundary: required headers/sections, identifier syntax,
duplicate declarations, matrix-entry shape, and context-specific symbol use.

This module explicitly rejects nonlinear specifications because that syntax and
IR are reserved for a later step. It does not perform dimensional validation,
unit conversion, numeric K/B construction, matrix analysis, code generation, or
integration with LinModel, scenarios, engines, datasets, notebooks, or metrics.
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

_HEADER_KEYS = {"MODEL", "TYPE", "VERSION"}
_SUPPORTED_SECTIONS = {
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
_REQUIRED_SECTIONS = {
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


@dataclass(frozen=True)
class _Line:
    number: int
    text: str


def parse_model_spec(text: str) -> LinearModelSpec:
    """Parse a declarative LINEAR v0.1 model specification."""

    header, sections = _collect_header_and_sections(text)
    model_name = _require_header(header, "MODEL")
    model_type = _require_header(header, "TYPE")
    version = _require_header(header, "VERSION")

    if not _is_identifier(model_name):
        raise ModelSpecParseError(f"invalid MODEL identifier {model_name!r}")
    if model_type == "nonlinear":
        raise ModelSpecParseError("TYPE: nonlinear is reserved for a future specification step")
    if model_type != "linear":
        raise ModelSpecParseError(f"unknown TYPE {model_type!r}")
    if version != "0.1":
        raise ModelSpecParseError(f"unsupported VERSION {version!r}; expected '0.1'")

    missing = sorted(_REQUIRED_SECTIONS - set(sections))
    if missing:
        raise ModelSpecParseError(f"missing required section(s): {', '.join(missing)}")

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


def parse_model_spec_file(path: str | Path) -> LinearModelSpec:
    """Read and parse a LINEAR v0.1 model specification file."""

    spec_path = Path(path)
    return parse_model_spec(spec_path.read_text(encoding="utf-8"))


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
