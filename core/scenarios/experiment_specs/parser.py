"""Lightweight parser for the controlled ``.experimentspec`` DSL."""

from __future__ import annotations

import ast
import re
import shlex
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from .diagnostics import (
    DiagnosticSeverity,
    ExperimentSpecDiagnostic,
    ExperimentSpecParseError,
    SourceLocation,
    SourceSpan,
)
from .expressions import ExperimentSpecExpressionError, iter_symbols, parse_expr
from .ir import (
    ArmDecl,
    CohortDecl,
    CovariateDecl,
    DatasetDecl,
    DatasetSourceKind,
    DatasetVariableDecl,
    DistributionDecl,
    DistributionKind,
    DoseAssignmentDecl,
    DoseEventDecl,
    DoseEventKind,
    DynamicInfusionDecl,
    DynamicInputDecl,
    DynamicInputKind,
    DynamicStateJumpDecl,
    ExecutionDecl,
    ExecutionMode,
    ExperimentEngine,
    ExperimentSpec,
    ExpressionDecl,
    ExternalBackendKind,
    ExternalDoseSourceDecl,
    ExternalExperimentDecl,
    ExternalInputTrajectoryDecl,
    ExternalModelRefDecl,
    ExternalPKExportDecl,
    ExternalRuntimeDecl,
    ExternalVariableDecl,
    GridDecl,
    InitialStateDecl,
    InputOptionsDecl,
    IOVDistributionDecl,
    IOVDistributionKind,
    IOVEffectDecl,
    IOVTransformKind,
    MetricDecl,
    MetricKind,
    MetricSourceDecl,
    MetricSourceKind,
    ModelKind,
    ModelRefDecl,
    OccasionDecl,
    OccasionIntervalDecl,
    OutputDecl,
    OutputSourceKind,
    ParameterOverrideDecl,
    PopulationCovariateDecl,
    PopulationDecl,
    PopulationParameterDecl,
    PopulationSamplingDecl,
    RandomEffectDecl,
    RegimenDecl,
    ResidualErrorDecl,
    ResidualErrorKind,
    ResidualErrorTargetDecl,
    StudyDecl,
    SummaryDecl,
    SummarySourceKind,
    SummaryStatisticKind,
    ThetaDecl,
    TimeGridDecl,
    TimeGridKind,
    UnitContextDecl,
    VariableOutputDecl,
)

_SUPPORTED_SECTIONS = {
    "MODEL",
    "UNITS",
    "TIME",
    "INITIAL",
    "INPUT_OPTIONS",
    "DYNAMIC_INPUT",
    "DYNAMIC_STATE_JUMPS",
    "REGIMENS",
    "STUDY",
    "EXECUTION",
    "OUTPUTS",
    "DATASETS",
    "COVARIATES",
    "POPULATION",
    "METRICS",
    "SUMMARIES",
    "RESIDUAL_ERROR",
    "OCCASIONS",
    "IOV",
    "META",
    "EXTERNAL_MODEL",
    "EXTERNAL_RUNTIME",
    "EXTERNAL_VARIABLES",
    "EXTERNAL_DOSE_SOURCES",
    "EXTERNAL_EXPORTS",
    "EXTERNAL_INPUT_TRAJECTORIES",
    "EXTERNAL_INPUTS",
}
_SIMULATION_REQUIRED_SECTIONS = {
    "MODEL",
    "UNITS",
    "TIME",
    "INITIAL",
    "REGIMENS",
    "STUDY",
    "EXECUTION",
}
_METRICS_ONLY_REQUIRED_SECTIONS = {"MODEL", "UNITS", "STUDY", "EXECUTION", "METRICS"}
_RESERVED_SECTIONS = {"DISTRIBUTIONS", "MODELICA"}
_FORBIDDEN_INPUT = re.compile(
    r"\bu\s*\(|\bufun\b|\blambda\b|\bcallable\b|\bfunction\b|"
    r"\beval\s*\(|\bexec\s*\(|\bimport\b",
    re.I,
)
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*\Z")
_POPULATION_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_EXPRESSION_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_EXPRESSION_CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_EXPRESSION_CHARS = re.compile(r"[A-Za-z0-9_+\-*/^().,\s]*\Z")
_ALLOWED_EXPRESSION_FUNCTIONS = {"exp", "log", "sqrt", "min", "max", "clip"}
_EXTERNAL_INPUT_FORBIDDEN_MARKERS = re.compile(
    r"\b(lambda|ufun|callable|import|eval|exec)\b|"
    r"\bModelica\s*\.|\braw_modelica\b|\bmodelica_expr(?:ession)?\b|\bmodelica\s*:",
    re.I,
)
_DISTRIBUTION_POSITIONAL_ARGS = {
    DistributionKind.NORMAL: ("mean", "sd"),
    DistributionKind.LOGNORMAL: ("meanlog", "sdlog"),
    DistributionKind.UNIFORM: ("low", "high"),
    DistributionKind.CATEGORICAL: ("values", "probabilities"),
    DistributionKind.MVNORMAL: ("mean", "covariance"),
}
_SUPPORTED_VERSIONS = {"1.0", "1.1", "1.2"}
_INTERNAL_VERSIONS = {"1.0"}
_EXTERNAL_VERSIONS = {"1.1", "1.2"}
_EXTERNAL_LEGACY_VERSION = "1.1"
_EXTERNAL_INPUT_TRAJECTORY_VERSION = "1.2"
_EXTERNAL_BASE_SECTIONS = {
    "EXTERNAL_MODEL",
    "EXTERNAL_RUNTIME",
    "EXTERNAL_VARIABLES",
    "EXTERNAL_DOSE_SOURCES",
    "EXTERNAL_EXPORTS",
}
_EXTERNAL_INPUT_TRAJECTORY_SECTIONS = {"EXTERNAL_INPUT_TRAJECTORIES"}
_EXTERNAL_RESERVED_SECTIONS = {"EXTERNAL_INPUTS"}
_EXTERNAL_SECTION_NAMES = (
    _EXTERNAL_BASE_SECTIONS
    | _EXTERNAL_INPUT_TRAJECTORY_SECTIONS
    | _EXTERNAL_RESERVED_SECTIONS
)
_POPULATION_VERSIONS = {"1.0"}
_METRICS_VERSIONS = {"1.0"}
_FULL_CONTRACT_VERSIONS = {"1.0"}


@dataclass(frozen=True)
class _Line:
    number: int
    indent: int
    text: str


@dataclass(frozen=True)
class _Context:
    source_name: str | None

    def error(self, message: str, line: _Line | None = None, *, section: str | None = None) -> None:
        location = SourceLocation(
            line=1 if line is None else line.number,
            column=1 if line is None else line.indent + 1,
            source_name=self.source_name,
        )
        diagnostic = ExperimentSpecDiagnostic(
            severity=DiagnosticSeverity.ERROR,
            message=message,
            span=SourceSpan(start=location),
            section=section,
        )
        raise ExperimentSpecParseError(message, diagnostic=diagnostic)


def parse_experiment_spec(text: str, *, source_name: str | None = None) -> ExperimentSpec:
    """Parse controlled experiment specification text into immutable IR."""

    context = _Context(source_name)
    lines = _prepare_lines(text, context)
    experiment_name, version, sections = _split_top_level(lines, context)
    if version not in _SUPPORTED_VERSIONS:
        context.error(
            f"Experiment version {version!r} is not supported; expected 1.0, 1.1, or 1.2.",
            section="VERSION",
        )

    external_sections = _EXTERNAL_SECTION_NAMES.intersection(sections)
    if external_sections:
        reserved_sections = sorted(_EXTERNAL_RESERVED_SECTIONS.intersection(sections))
        if reserved_sections:
            first_section = reserved_sections[0]
            context.error(
                "EXTERNAL_INPUTS is reserved for a future external input namespace; "
                "use EXTERNAL_INPUT_TRAJECTORIES in VERSION: 1.2.",
                _first(sections[first_section]),
                section=first_section,
            )
        if version not in _EXTERNAL_VERSIONS:
            first_section = sorted(external_sections)[0]
            context.error(
                "External .experimentspec sections require VERSION: 1.1 or VERSION: 1.2.",
                _first(sections[first_section]),
                section=first_section,
            )
        if (
            version == _EXTERNAL_LEGACY_VERSION
            and "EXTERNAL_INPUT_TRAJECTORIES" in sections
        ):
            context.error(
                "EXTERNAL_INPUT_TRAJECTORIES requires VERSION: 1.2.",
                _first(sections["EXTERNAL_INPUT_TRAJECTORIES"]),
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        allowed_external_sections = set(_EXTERNAL_BASE_SECTIONS)
        if version == _EXTERNAL_INPUT_TRAJECTORY_VERSION:
            allowed_external_sections |= _EXTERNAL_INPUT_TRAJECTORY_SECTIONS
        internal_sections = sorted(set(sections) - allowed_external_sections - {"META"})
        if internal_sections:
            context.error(
                f"External VERSION: {version} specs cannot mix internal section(s): "
                f"{', '.join(internal_sections)}.",
                _first(sections[internal_sections[0]]),
                section=internal_sections[0],
            )
        missing_external = {"EXTERNAL_MODEL", "EXTERNAL_RUNTIME", "EXTERNAL_VARIABLES"} - set(
            sections
        )
        if missing_external:
            context.error(
                f"Missing required external section(s): {', '.join(sorted(missing_external))}.",
                section="EXTERNAL",
            )
        return ExperimentSpec(
            name=experiment_name,
            version=version,
            external=_parse_external_experiment(sections, context),
            meta=_parse_assignments(sections.get("META", ()), context, section="META"),
            source_name=source_name,
        )

    if version != "1.0":
        context.error(
            f"VERSION: {version} is reserved for explicit external .experimentspec declarations.",
            section="VERSION",
        )

    execution_mode = _section_execution_mode(sections.get("EXECUTION"), context)
    required_sections = (
        _METRICS_ONLY_REQUIRED_SECTIONS
        if execution_mode == ExecutionMode.METRICS_ONLY
        else _SIMULATION_REQUIRED_SECTIONS
    )
    missing = sorted(required_sections - sections.keys())
    if missing:
        context.error(f"Missing required section(s): {', '.join(missing)}.")
    for section in ("COVARIATES", "POPULATION"):
        if section in sections and version not in _POPULATION_VERSIONS:
            context.error(
                f"Section {section} is part of the .experimentspec VERSION: 1.0 contract, "
                f"not VERSION: {version}.",
                _first(sections[section]),
                section=section,
            )
    if "METRICS" in sections and version not in _METRICS_VERSIONS:
        context.error(
            f"METRICS is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {version}.",
            _first(sections["METRICS"]),
            section="METRICS",
        )
    if "SUMMARIES" in sections and version not in _FULL_CONTRACT_VERSIONS:
        context.error(
            "SUMMARIES is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {version}.",
            _first(sections["SUMMARIES"]),
            section="SUMMARIES",
        )
    if "DYNAMIC_INPUT" in sections and version not in _FULL_CONTRACT_VERSIONS:
        context.error(
            "DYNAMIC_INPUT is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {version}.",
            _first(sections["DYNAMIC_INPUT"]),
            section="DYNAMIC_INPUT",
        )
    if "DYNAMIC_STATE_JUMPS" in sections and version not in _FULL_CONTRACT_VERSIONS:
        context.error(
            "DYNAMIC_STATE_JUMPS is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {version}.",
            _first(sections["DYNAMIC_STATE_JUMPS"]),
            section="DYNAMIC_STATE_JUMPS",
        )
    if "RESIDUAL_ERROR" in sections and version not in _FULL_CONTRACT_VERSIONS:
        context.error(
            "RESIDUAL_ERROR is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {version}.",
            _first(sections["RESIDUAL_ERROR"]),
            section="RESIDUAL_ERROR",
        )
    for section in ("OCCASIONS", "IOV"):
        if section in sections and version not in _FULL_CONTRACT_VERSIONS:
            context.error(
                f"{section} is part of the .experimentspec VERSION: 1.0 contract, "
                f"not VERSION: {version}.",
                _first(sections[section]),
                section=section,
            )

    return ExperimentSpec(
        name=experiment_name,
        version=version,
        model=_parse_model(sections["MODEL"], context),
        units=_parse_units(sections["UNITS"], context),
        time=_parse_time(sections["TIME"], context) if "TIME" in sections else None,
        initial=_parse_initial(sections["INITIAL"], context) if "INITIAL" in sections else None,
        input_options=_parse_input_options(sections.get("INPUT_OPTIONS"), context),
        regimens=_parse_regimens(sections["REGIMENS"], context) if "REGIMENS" in sections else (),
        study=_parse_study(sections["STUDY"], context),
        execution=_parse_execution(sections["EXECUTION"], context),
        outputs=_parse_outputs(sections.get("OUTPUTS"), context),
        dynamic_input=_parse_dynamic_input(sections.get("DYNAMIC_INPUT"), context),
        dynamic_state_jumps=_parse_dynamic_state_jumps(
            sections.get("DYNAMIC_STATE_JUMPS"), context
        ),
        datasets=_parse_datasets(sections.get("DATASETS"), context),
        metrics=_parse_metrics(sections.get("METRICS"), context),
        summaries=_parse_summaries(sections.get("SUMMARIES"), context),
        residual_errors=_parse_residual_errors(sections.get("RESIDUAL_ERROR"), context),
        occasions=_parse_occasions(sections.get("OCCASIONS"), context),
        iov_effects=_parse_iov_effects(sections.get("IOV"), context),
        covariates=_parse_covariates(sections.get("COVARIATES"), context),
        population=_parse_population(sections.get("POPULATION"), context),
        meta=_parse_assignments(sections.get("META", ()), context, section="META"),
        source_name=source_name,
    )


def parse_experiment_spec_file(path: str | Path) -> ExperimentSpec:
    """Read a UTF-8 ``.experimentspec`` file and parse it into immutable IR."""

    source_path = Path(path)
    try:
        text = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        message = f"Could not read experiment specification: {exc}"
        raise ExperimentSpecParseError(message) from exc
    spec = parse_experiment_spec(text, source_name=str(source_path))
    return replace(spec, source_path=str(source_path.resolve()))


def is_internal_experiment_draft(path: Path) -> bool:
    """Recognize the internal draft envelope used by runner generation."""

    try:
        context = _Context(str(path))
        lines = _prepare_lines(path.read_text(encoding="utf-8"), context)
        _, version, sections = _split_top_level(lines, context)
    except (ExperimentSpecParseError, OSError, UnicodeError):
        return False
    return version == "1.0" and not _EXTERNAL_SECTION_NAMES.intersection(sections)


def _prepare_lines(text: str, context: _Context) -> tuple[_Line, ...]:
    lines: list[_Line] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if "\t" in raw:
            context.error(
                "Tabs are not allowed; use spaces for indentation.", _Line(number, 0, raw)
            )
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = _Line(number, indent, stripped)
        if _FORBIDDEN_INPUT.search(stripped):
            context.error(
                "Free u(t) and callable-like input declarations are not supported in "
                "declarative .experimentspec sources.",
                line,
            )
        lines.append(line)
    return tuple(lines)


def _split_top_level(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[str, str, dict[str, tuple[_Line, ...]]]:
    experiment_name: str | None = None
    version: str | None = None
    sections: dict[str, list[_Line]] = {}
    current_section: str | None = None

    for line in lines:
        if line.indent == 0 and line.text.upper().startswith("EXPERIMENT:"):
            if experiment_name is not None:
                context.error("Duplicate EXPERIMENT declaration.", line, section="EXPERIMENT")
            experiment_name = _after_colon(line, context, section="EXPERIMENT")
            current_section = None
            continue
        if line.indent == 0 and line.text.upper().startswith("VERSION:"):
            if version is not None:
                context.error("Duplicate VERSION declaration.", line, section="VERSION")
            version = _after_colon(line, context, section="VERSION")
            current_section = None
            continue
        if line.indent == 0 and re.fullmatch(r"[A-Z_]+:", line.text):
            section = line.text[:-1]
            if section not in _SUPPORTED_SECTIONS and section not in _RESERVED_SECTIONS:
                if current_section in {"COVARIATES", "POPULATION"}:
                    sections[current_section].append(line)
                    continue
                context.error(f"Unknown top-level section {section}.", line, section=section)
            if section in _RESERVED_SECTIONS:
                context.error(
                    f"Section {section} is reserved for future .experimentspec extensions "
                    "and is not supported by this parser.",
                    line,
                    section=section,
                )
            if section in sections:
                context.error(f"Duplicate top-level section {section}.", line, section=section)
            sections[section] = []
            current_section = section
            continue
        if current_section is None:
            context.error("Declaration must appear inside a supported top-level section.", line)
        sections[current_section].append(line)

    if not experiment_name:
        context.error("Missing experiment name declared as EXPERIMENT: <name>.")
    if not version:
        context.error("Missing version declared as VERSION: <version>.")
    return experiment_name, version, {name: tuple(value) for name, value in sections.items()}


def _parse_external_experiment(
    sections: Mapping[str, tuple[_Line, ...]],
    context: _Context,
) -> ExternalExperimentDecl:
    return ExternalExperimentDecl(
        model=_parse_external_model(sections["EXTERNAL_MODEL"], context),
        runtime=_parse_external_runtime(sections["EXTERNAL_RUNTIME"], context),
        variables=_parse_external_variables(sections["EXTERNAL_VARIABLES"], context),
        dose_sources=_parse_external_dose_sources(
            sections.get("EXTERNAL_DOSE_SOURCES"), context
        ),
        exports=_parse_external_exports(sections.get("EXTERNAL_EXPORTS"), context),
        input_trajectories=_parse_external_input_trajectories(
            sections.get("EXTERNAL_INPUT_TRAJECTORIES"), context
        ),
    )


def _parse_external_model(
    lines: tuple[_Line, ...], context: _Context
) -> ExternalModelRefDecl:
    values = _parse_assignments(lines, context, section="EXTERNAL_MODEL")
    _require_keys(values, ("backend",), lines, context, section="EXTERNAL_MODEL")
    _reject_unknown_keys(
        values,
        {
            "backend",
            "model_id",
            "model_knowledge_id",
            "fmu_path",
            "model_class",
            "package_path",
            "library_paths",
        },
        lines,
        context,
        section="EXTERNAL_MODEL",
    )
    backend = _parse_external_backend(str(values["backend"]), _first(lines), context)
    library_paths: tuple[str, ...] = ()
    if "library_paths" in values:
        parsed, unit = _parse_list_value(
            str(values["library_paths"]), _first(lines), context, "EXTERNAL_MODEL"
        )
        if unit:
            context.error(
                "EXTERNAL_MODEL library_paths cannot have a trailing unit.",
                _first(lines),
                section="EXTERNAL_MODEL",
            )
        library_paths = tuple(str(item) for item in parsed)
    return ExternalModelRefDecl(
        backend=backend,
        model_id=str(values["model_id"]) if "model_id" in values else None,
        model_knowledge_id=(
            str(values["model_knowledge_id"]) if "model_knowledge_id" in values else None
        ),
        fmu_path=str(values["fmu_path"]) if "fmu_path" in values else None,
        model_class=str(values["model_class"]) if "model_class" in values else None,
        package_path=str(values["package_path"]) if "package_path" in values else None,
        library_paths=library_paths,
    )


def _parse_external_backend(
    value: str, line: _Line | None, context: _Context
) -> ExternalBackendKind:
    normalized = value.lower()
    if normalized == "direct_om":
        normalized = ExternalBackendKind.OPENMODELICA.value
    try:
        return ExternalBackendKind(normalized)
    except ValueError:
        context.error(
            "Unsupported EXTERNAL_MODEL backend; expected fmu, openmodelica, or direct_om.",
            line,
            section="EXTERNAL_MODEL",
        )


def _parse_external_runtime(
    lines: tuple[_Line, ...], context: _Context
) -> ExternalRuntimeDecl:
    values: dict[str, object] = {}
    parameter_overrides: Mapping[str, object] = {}
    start_value_overrides: Mapping[str, object] = {}
    backend_options: Mapping[str, object] = {}
    metadata: Mapping[str, object] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        lower = line.text.lower()
        if lower in {"parameters:", "parameter_overrides:"}:
            block, index = _indented_block(lines, index)
            parameter_overrides = _parse_assignments(
                block, context, section="EXTERNAL_RUNTIME"
            )
            continue
        if lower in {"start_values:", "start_value_overrides:"}:
            block, index = _indented_block(lines, index)
            start_value_overrides = _parse_assignments(
                block, context, section="EXTERNAL_RUNTIME"
            )
            continue
        if lower == "backend_options:":
            block, index = _indented_block(lines, index)
            backend_options = _parse_assignments(block, context, section="EXTERNAL_RUNTIME")
            continue
        if lower == "metadata:":
            block, index = _indented_block(lines, index)
            metadata = _parse_assignments(block, context, section="EXTERNAL_RUNTIME")
            continue
        assignment = _assignment(line)
        if assignment is None:
            context.error(
                "Expected key = value declaration in EXTERNAL_RUNTIME.",
                line,
                section="EXTERNAL_RUNTIME",
            )
        _store_unique(values, assignment[0], assignment[1], line, context, "EXTERNAL_RUNTIME")
        index += 1
    _reject_unknown_keys(
        values,
        {
            "start_time",
            "stop_time",
            "number_of_intervals",
            "output_interval",
            "time_unit",
            "tolerance",
            "solver",
            "result_file",
            "result_format",
            "variable_filter",
            "working_directory",
            "timeout_seconds",
            "cleanup_policy",
            "cleanup",
            "query_variable_metadata",
            "input_trajectory",
            "batch",
        },
        lines,
        context,
        section="EXTERNAL_RUNTIME",
    )
    return ExternalRuntimeDecl(
        start_time=values.get("start_time"),
        stop_time=values.get("stop_time"),
        number_of_intervals=values.get("number_of_intervals"),
        output_interval=values.get("output_interval"),
        time_unit=str(values["time_unit"]) if "time_unit" in values else None,
        tolerance=values.get("tolerance"),
        solver=str(values["solver"]) if "solver" in values else None,
        result_file=str(values["result_file"]) if "result_file" in values else None,
        result_format=str(values["result_format"]) if "result_format" in values else None,
        variable_filter=str(values["variable_filter"]) if "variable_filter" in values else None,
        working_directory=str(values["working_directory"])
        if "working_directory" in values
        else None,
        timeout_seconds=values.get("timeout_seconds"),
        cleanup_policy=str(values.get("cleanup_policy", values.get("cleanup")))
        if "cleanup_policy" in values or "cleanup" in values
        else None,
        query_variable_metadata=_parse_bool(
            values.get("query_variable_metadata", "false"),
            _first(lines),
            context,
            "EXTERNAL_RUNTIME",
        ),
        parameter_overrides=parameter_overrides,
        start_value_overrides=start_value_overrides,
        backend_options=backend_options,
        metadata=metadata,
    )


def _parse_external_variables(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[ExternalVariableDecl, ...]:
    variables: list[ExternalVariableDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"(?:variable\s+)?([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error(
                "Expected variable <name>: declaration.",
                header,
                section="EXTERNAL_VARIABLES",
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "external variable", "EXTERNAL_VARIABLES")
        block, index = _indented_block(lines, index)
        values: dict[str, object] = {}
        metadata: Mapping[str, object] = {}
        block_index = 0
        while block_index < len(block):
            line = block[block_index]
            if line.text.lower() == "metadata:":
                metadata_block, block_index = _indented_block(block, block_index)
                metadata = _parse_assignments(
                    metadata_block, context, section="EXTERNAL_VARIABLES"
                )
                continue
            assignment = _assignment(line)
            if assignment is None:
                context.error(
                    "Expected key = value declaration in EXTERNAL_VARIABLES.",
                    line,
                    section="EXTERNAL_VARIABLES",
                )
            _store_unique(values, assignment[0], assignment[1], line, context, "EXTERNAL_VARIABLES")
            block_index += 1
        _require_keys(values, ("source",), block, context, section="EXTERNAL_VARIABLES")
        _reject_unknown_keys(
            values,
            {"source", "alias", "role", "required", "unit", "unit_source", "description"},
            block,
            context,
            section="EXTERNAL_VARIABLES",
        )
        unit = values.get("unit")
        if isinstance(unit, str) and unit.lower() in {"null", "none"}:
            unit = None
        unit_source = values.get("unit_source")
        if isinstance(unit_source, str) and unit_source.lower() in {"null", "none"}:
            unit_source = None
        variables.append(
            ExternalVariableDecl(
                name=name,
                source=str(values["source"]),
                alias=str(values["alias"]) if "alias" in values else None,
                role=str(values.get("role", "observable")),
                required=_parse_bool(
                    values.get("required", "true"),
                    _first(block),
                    context,
                    "EXTERNAL_VARIABLES",
                ),
                unit=str(unit) if unit is not None else None,
                unit_source=str(unit_source) if unit_source is not None else None,
                description=str(values["description"]) if "description" in values else None,
                metadata=metadata,
            )
        )
    return tuple(variables)


def _parse_external_dose_sources(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[ExternalDoseSourceDecl, ...]:
    if lines is None:
        return ()
    sources: list[ExternalDoseSourceDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"(?:dose_source\s+)?([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error(
                "Expected dose_source <name>: declaration.",
                header,
                section="EXTERNAL_DOSE_SOURCES",
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "external dose source", "EXTERNAL_DOSE_SOURCES")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="EXTERNAL_DOSE_SOURCES")
        _reject_unknown_keys(
            values,
            {
                "source",
                "table",
                "file",
                "id_column",
                "time_column",
                "amount_column",
                "cmt_column",
                "unit",
            },
            block,
            context,
            section="EXTERNAL_DOSE_SOURCES",
        )
        sources.append(
            ExternalDoseSourceDecl(
                name=name,
                source=str(values.get("source", "table")),
                table=str(values["table"]) if "table" in values else None,
                file=str(values["file"]) if "file" in values else None,
                id_column=str(values.get("id_column", "ID")),
                time_column=str(values.get("time_column", "TIME")),
                amount_column=str(values.get("amount_column", "AMT")),
                cmt_column=str(values["cmt_column"]) if "cmt_column" in values else None,
                unit=str(values["unit"]) if "unit" in values else None,
            )
        )
    return tuple(sources)


def _parse_external_exports(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[ExternalPKExportDecl, ...]:
    if lines is None:
        return ()
    exports: list[ExternalPKExportDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"(?:export\s+)?([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error(
                "Expected export <name>: declaration.",
                header,
                section="EXTERNAL_EXPORTS",
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "external export", "EXTERNAL_EXPORTS")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="EXTERNAL_EXPORTS")
        _require_keys(values, ("kind",), block, context, section="EXTERNAL_EXPORTS")
        _reject_unknown_keys(
            values,
            {
                "kind",
                "observation_variable",
                "dose_source",
                "concentration_column",
                "dv_column",
                "cmt",
                "require_cmt",
            },
            block,
            context,
            section="EXTERNAL_EXPORTS",
        )
        exports.append(
            ExternalPKExportDecl(
                name=name,
                kind=str(values["kind"]).lower(),
                observation_variable=str(values["observation_variable"])
                if "observation_variable" in values
                else None,
                dose_source=str(values["dose_source"]) if "dose_source" in values else None,
                concentration_column=str(values.get("concentration_column", "CONC")),
                dv_column=str(values.get("dv_column", "DV")),
                cmt=values.get("cmt"),
                require_cmt=_parse_bool(
                    values.get("require_cmt", "false"),
                    _first(block),
                    context,
                    "EXTERNAL_EXPORTS",
                ),
            )
        )
    return tuple(exports)


def _parse_external_input_trajectories(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[ExternalInputTrajectoryDecl, ...]:
    if lines is None:
        return ()
    values: dict[str, object] = {}
    input_values: dict[str, object] = {}
    metadata: Mapping[str, object] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        lower = line.text.lower()
        if lower == "values:":
            if input_values:
                context.error(
                    "Duplicate EXTERNAL_INPUT_TRAJECTORIES values block.",
                    line,
                    section="EXTERNAL_INPUT_TRAJECTORIES",
                )
            block, index = _indented_block(lines, index)
            if not block:
                context.error(
                    "EXTERNAL_INPUT_TRAJECTORIES values block requires assignments.",
                    line,
                    section="EXTERNAL_INPUT_TRAJECTORIES",
                )
            input_values = _parse_assignments(
                block, context, section="EXTERNAL_INPUT_TRAJECTORIES"
            )
            continue
        if lower == "metadata:":
            if metadata:
                context.error(
                    "Duplicate EXTERNAL_INPUT_TRAJECTORIES metadata block.",
                    line,
                    section="EXTERNAL_INPUT_TRAJECTORIES",
                )
            block, index = _indented_block(lines, index)
            metadata = _parse_assignments(block, context, section="EXTERNAL_INPUT_TRAJECTORIES")
            continue
        assignment = _assignment(line)
        if assignment is None:
            context.error(
                "Expected key = value declaration in EXTERNAL_INPUT_TRAJECTORIES.",
                line,
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        _store_unique(
            values, assignment[0], assignment[1], line, context, "EXTERNAL_INPUT_TRAJECTORIES"
        )
        index += 1

    _require_keys(
        values,
        ("kind", "sample", "interpolation", "extrapolation"),
        lines,
        context,
        section="EXTERNAL_INPUT_TRAJECTORIES",
    )
    _reject_unknown_keys(
        values,
        {
            "kind",
            "sample",
            "interpolation",
            "extrapolation",
            "wrapper_spec_id",
            "unit",
        },
        lines,
        context,
        section="EXTERNAL_INPUT_TRAJECTORIES",
    )
    if not input_values:
        context.error(
            "EXTERNAL_INPUT_TRAJECTORIES requires a values block.",
            _first(lines),
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )

    kind = str(values["kind"])
    if kind != "expression":
        context.error(
            "Unsupported EXTERNAL_INPUT_TRAJECTORIES kind; expected expression.",
            _first(lines),
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
    sample = str(values["sample"])
    if sample != "simulation_grid":
        context.error(
            "Unsupported EXTERNAL_INPUT_TRAJECTORIES sample policy; expected simulation_grid.",
            _first(lines),
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
    interpolation = str(values["interpolation"])
    if interpolation != "piecewise_constant":
        context.error(
            "Unsupported EXTERNAL_INPUT_TRAJECTORIES interpolation; "
            "expected piecewise_constant.",
            _first(lines),
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
    extrapolation = str(values["extrapolation"])
    if extrapolation != "hold":
        context.error(
            "Unsupported EXTERNAL_INPUT_TRAJECTORIES extrapolation; expected hold.",
            _first(lines),
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )

    declarations: list[ExternalInputTrajectoryDecl] = []
    for target, source in input_values.items():
        source_text = str(source)
        if _EXTERNAL_INPUT_FORBIDDEN_MARKERS.search(source_text):
            context.error(
                "EXTERNAL_INPUT_TRAJECTORIES expressions cannot contain Python "
                "callable/import/eval markers or raw Modelica expression markers.",
                _first(lines),
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        declarations.append(
            ExternalInputTrajectoryDecl(
                target=target,
                expression=ExpressionDecl(
                    source=source_text,
                    referenced_names=_external_expression_referenced_names(source_text),
                ),
                kind=kind,
                sample=sample,
                interpolation=interpolation,
                extrapolation=extrapolation,
                wrapper_spec_id=str(values["wrapper_spec_id"])
                if "wrapper_spec_id" in values
                else None,
                source_unit=str(values["unit"]) if "unit" in values else None,
                metadata=metadata,
            )
        )
    return tuple(declarations)


def _external_expression_referenced_names(source: str) -> tuple[str, ...]:
    """Return a lexical, non-validating snapshot of referenced expression names."""

    calls = set(_EXPRESSION_CALL.findall(source))
    names = []
    for name in _EXPRESSION_NAME.findall(source):
        if name in calls or name in names:
            continue
        names.append(name)
    return tuple(names)


def _parse_model(lines: tuple[_Line, ...], context: _Context) -> ModelRefDecl:
    values = _parse_colon_values(lines, context, section="MODEL")
    _require_keys(values, ("module", "factory"), lines, context, section="MODEL")
    _reject_unknown_keys(
        values,
        {"module", "factory", "variant", "kind"},
        lines,
        context,
        section="MODEL",
    )
    kind: ModelKind | None = None
    if "kind" in values:
        try:
            kind = ModelKind(values["kind"].lower())
        except ValueError:
            context.error(
                "Unsupported MODEL kind; expected linear, nonlinear, or hybrid.",
                _first(lines),
                section="MODEL",
            )
    return ModelRefDecl(values["module"], values["factory"], values.get("variant"), kind)


def _parse_units(lines: tuple[_Line, ...], context: _Context) -> UnitContextDecl:
    values = _parse_colon_values(lines, context, section="UNITS")
    _require_keys(values, ("time", "amount", "input"), lines, context, section="UNITS")
    _reject_unknown_keys(
        values,
        {"time", "amount", "input", "volume", "concentration"},
        lines,
        context,
        section="UNITS",
    )
    return UnitContextDecl(
        time=values["time"],
        amount=values["amount"],
        input=values["input"],
        volume=values.get("volume"),
        concentration=values.get("concentration"),
    )


def _parse_time(lines: tuple[_Line, ...], context: _Context) -> TimeGridDecl:
    values = _parse_assignments(lines, context, section="TIME")
    _reject_unknown_keys(
        values,
        {"start", "end", "dt", "values", "unit", "include_end"},
        lines,
        context,
        section="TIME",
    )
    if "values" in values:
        if any(key in values for key in ("start", "end", "dt")):
            context.error(
                "TIME cannot mix explicit values with range fields.", _first(lines), section="TIME"
            )
        parsed_values, trailing_unit = _parse_list_value(
            str(values["values"]), _first(lines), context, "TIME"
        )
        return TimeGridDecl(
            kind=TimeGridKind.VALUES,
            values=parsed_values,
            unit=str(values.get("unit", trailing_unit))
            if values.get("unit", trailing_unit)
            else None,
            include_end=_parse_bool(
                values.get("include_end", "true"), _first(lines), context, "TIME"
            ),
        )
    _require_keys(values, ("start", "end", "dt"), lines, context, section="TIME")
    return TimeGridDecl(
        kind=TimeGridKind.RANGE,
        start=values["start"],
        end=values["end"],
        dt=values["dt"],
        unit=str(values["unit"]) if "unit" in values else None,
        include_end=_parse_bool(values.get("include_end", "true"), _first(lines), context, "TIME"),
    )


def _parse_initial(lines: tuple[_Line, ...], context: _Context) -> InitialStateDecl:
    values = _parse_assignments(lines, context, section="INITIAL")
    policy = str(values.pop("missing_states", "error"))
    return InitialStateDecl(values=values, missing_state_policy=policy)


def _parse_input_options(
    lines: tuple[_Line, ...] | None, context: _Context
) -> InputOptionsDecl | None:
    if lines is None:
        return None
    values = _parse_assignments(lines, context, section="INPUT_OPTIONS")
    _require_keys(values, ("bolus_mode",), lines, context, section="INPUT_OPTIONS")
    _reject_unknown_keys(
        values,
        {"bolus_mode", "default_bolus_dt"},
        lines,
        context,
        section="INPUT_OPTIONS",
    )
    return InputOptionsDecl(
        bolus_mode=str(values["bolus_mode"]),
        default_bolus_duration=values.get("default_bolus_dt"),
    )


def _parse_dynamic_input(
    lines: tuple[_Line, ...] | None, context: _Context
) -> DynamicInputDecl | None:
    if lines is None:
        return None
    values: dict[str, object] = {}
    input_values: dict[str, object] | None = None
    input_units: dict[str, str | None] = {}
    infusions: tuple[DynamicInfusionDecl, ...] = ()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.indent != 0:
            context.error(
                "Expected DYNAMIC_INPUT declaration at zero indentation.",
                line,
                section="DYNAMIC_INPUT",
            )
        if line.text.lower() == "values:":
            if input_values is not None:
                context.error(
                    "Duplicate DYNAMIC_INPUT values block.", line, section="DYNAMIC_INPUT"
                )
            block, index = _indented_block(lines, index)
            input_values = {}
            for value_line in block:
                assignment = _assignment(value_line)
                if assignment is None:
                    context.error(
                        "DYNAMIC_INPUT values must use input_name = value syntax.",
                        value_line,
                        section="DYNAMIC_INPUT",
                    )
                name, raw_value = assignment
                _store_unique(input_values, name, raw_value, value_line, context, "DYNAMIC_INPUT")
                if str(raw_value).startswith("["):
                    parsed_values, unit = _parse_list_value(
                        str(raw_value), value_line, context, "DYNAMIC_INPUT"
                    )
                    input_values[name] = parsed_values
                    input_units[name] = unit
                else:
                    input_units[name] = None
            continue
        if line.text.lower() == "events:":
            if infusions:
                context.error(
                    "Duplicate DYNAMIC_INPUT events block.", line, section="DYNAMIC_INPUT"
                )
            block, index = _indented_block(lines, index)
            infusions = _parse_dynamic_input_events(block, context)
            continue
        assignment = _assignment(line)
        if assignment is None:
            context.error(
                "Expected key = value declaration in DYNAMIC_INPUT.",
                line,
                section="DYNAMIC_INPUT",
            )
        _store_unique(values, assignment[0], assignment[1], line, context, "DYNAMIC_INPUT")
        index += 1
    _require_keys(values, ("kind",), lines, context, section="DYNAMIC_INPUT")
    _reject_unknown_keys(values, {"kind", "times"}, lines, context, section="DYNAMIC_INPUT")
    try:
        kind = DynamicInputKind(str(values["kind"]).lower())
    except ValueError:
        context.error(
            "Unsupported DYNAMIC_INPUT kind; expected constant, piecewise_constant, or infusion.",
            _first(lines),
            section="DYNAMIC_INPUT",
        )
    if kind is DynamicInputKind.ZERO:
        context.error(
            "DYNAMIC_INPUT kind zero is reserved for implicit lowering; omit the block instead.",
            _first(lines),
            section="DYNAMIC_INPUT",
        )
    if kind is DynamicInputKind.INFUSION:
        if input_values is not None:
            context.error(
                "DYNAMIC_INPUT kind infusion does not accept a values block.",
                _first(lines),
                section="DYNAMIC_INPUT",
            )
        if "times" in values:
            context.error(
                "DYNAMIC_INPUT kind infusion does not accept times.",
                _first(lines),
                section="DYNAMIC_INPUT",
            )
        if not infusions:
            context.error(
                "DYNAMIC_INPUT kind infusion requires an events block.",
                _first(lines),
                section="DYNAMIC_INPUT",
            )
        return DynamicInputDecl(kind=kind, infusions=infusions)
    if input_values is None:
        context.error(
            "DYNAMIC_INPUT requires a values block.", _first(lines), section="DYNAMIC_INPUT"
        )
    if infusions:
        context.error(
            "DYNAMIC_INPUT events are supported only with kind = infusion.",
            _first(lines),
            section="DYNAMIC_INPUT",
        )
    times: tuple[str, ...] = ()
    time_unit: str | None = None
    if "times" in values:
        times, time_unit = _parse_list_value(
            str(values["times"]), _first(lines), context, "DYNAMIC_INPUT"
        )
    elif kind is DynamicInputKind.PIECEWISE_CONSTANT:
        context.error(
            "DYNAMIC_INPUT kind piecewise_constant requires times.",
            _first(lines),
            section="DYNAMIC_INPUT",
        )
    if kind is DynamicInputKind.CONSTANT and "times" in values:
        context.error(
            "DYNAMIC_INPUT kind constant does not accept times.",
            _first(lines),
            section="DYNAMIC_INPUT",
        )
    return DynamicInputDecl(
        kind=kind,
        values=input_values,
        value_units=input_units,
        times=times,
        time_unit=time_unit,
    )


def _parse_dynamic_input_events(
    lines: tuple[_Line, ...],
    context: _Context,
) -> tuple[DynamicInfusionDecl, ...]:
    infusions: list[DynamicInfusionDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"infusion\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if match is None:
            context.error(
                "Expected infusion <name>: declaration in DYNAMIC_INPUT events.",
                header,
                section="DYNAMIC_INPUT",
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "dynamic infusion", "DYNAMIC_INPUT")
        index += 1
        body: list[_Line] = []
        while index < len(lines) and lines[index].indent > header.indent:
            body.append(lines[index])
            index += 1
        if not body:
            context.error(
                f"DYNAMIC_INPUT infusion {name!r} requires assignments.",
                header,
                section="DYNAMIC_INPUT",
            )
        body_lines = tuple(body)
        assignments = _parse_assignments(body_lines, context, section="DYNAMIC_INPUT")
        _require_keys(
            assignments,
            ("input", "start", "duration"),
            body_lines,
            context,
            section="DYNAMIC_INPUT",
        )
        _reject_unknown_keys(
            assignments,
            {"input", "start", "duration", "amount", "rate"},
            body_lines,
            context,
            section="DYNAMIC_INPUT",
        )
        if "amount" not in assignments and "rate" not in assignments:
            context.error(
                f"DYNAMIC_INPUT infusion {name!r} requires amount or rate.",
                header,
                section="DYNAMIC_INPUT",
            )
        infusions.append(
            DynamicInfusionDecl(
                name=name,
                input=str(assignments["input"]),
                start=assignments["start"],
                duration=assignments["duration"],
                amount=assignments.get("amount"),
                rate=assignments.get("rate"),
            )
        )
    return tuple(infusions)


def _parse_dynamic_state_jumps(
    lines: tuple[_Line, ...] | None,
    context: _Context,
) -> tuple[DynamicStateJumpDecl, ...]:
    if lines is None:
        return ()
    jumps: list[DynamicStateJumpDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"jump\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error(
                "Expected jump <name>: declaration.",
                header,
                section="DYNAMIC_STATE_JUMPS",
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "dynamic state jump", "DYNAMIC_STATE_JUMPS")
        index += 1
        body: list[_Line] = []
        while index < len(lines) and lines[index].indent > header.indent:
            body.append(lines[index])
            index += 1
        if not body:
            context.error(
                f"DYNAMIC_STATE_JUMPS jump {name!r} requires assignments.",
                header,
                section="DYNAMIC_STATE_JUMPS",
            )
        body_lines = tuple(body)
        assignments = _parse_assignments(body_lines, context, section="DYNAMIC_STATE_JUMPS")
        _require_keys(
            assignments,
            ("target_state", "time", "amount"),
            body_lines,
            context,
            section="DYNAMIC_STATE_JUMPS",
        )
        _reject_unknown_keys(
            assignments,
            {"target_state", "time", "amount"},
            body_lines,
            context,
            section="DYNAMIC_STATE_JUMPS",
        )
        jumps.append(
            DynamicStateJumpDecl(
                name=name,
                target_state=str(assignments["target_state"]),
                time=assignments["time"],
                amount=assignments["amount"],
            )
        )
    return tuple(jumps)


def _parse_regimens(lines: tuple[_Line, ...], context: _Context) -> tuple[RegimenDecl, ...]:
    regimens: list[RegimenDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"REGIMEN\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected REGIMEN <name>: declaration.", header, section="REGIMENS")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "regimen", "REGIMENS")
        index += 1
        events: list[DoseEventDecl] = []
        while index < len(lines) and lines[index].indent > header.indent:
            event_line = lines[index]
            block_event = re.fullmatch(
                r"(bolus|infusion)\s+([A-Za-z_][A-Za-z0-9_.-]*):",
                event_line.text,
                re.I,
            )
            if block_event is not None:
                body: list[_Line] = []
                index += 1
                while index < len(lines) and lines[index].indent > event_line.indent:
                    body.append(lines[index])
                    index += 1
                events.append(_parse_event_block(event_line, tuple(body), context))
            else:
                events.append(_parse_event(event_line, context))
                index += 1
        regimens.append(RegimenDecl(name=name, events=tuple(events)))
    return tuple(regimens)


def _parse_event_block(
    header: _Line,
    body: tuple[_Line, ...],
    context: _Context,
) -> DoseEventDecl:
    match = re.fullmatch(r"(bolus|infusion)\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
    if match is None:
        context.error(
            "Malformed dose event; expected bolus(...) or infusion(...), or "
            "bolus <name>: / infusion <name>: block syntax.",
            header,
            section="REGIMENS",
        )
    if not body:
        context.error(
            f"Dose event {match.group(2)!r} requires assignments.",
            header,
            section="REGIMENS",
        )
    kind = DoseEventKind(match.group(1).lower())
    assignments = _parse_assignments(body, context, section="REGIMENS")
    allowed = {
        "target_state",
        "input",
        "time",
        "target",
        "cmt",
        "amt",
        "amount",
        "rate",
        "tinf",
        "duration",
        "ii",
        "addl",
        "ss",
        "tag",
    }
    unknown = assignments.keys() - allowed
    if unknown:
        context.error(
            f"Unknown dose event field(s): {', '.join(sorted(unknown))}.",
            header,
            section="REGIMENS",
        )
    _require_keys(assignments, ("time",), body, context, section="REGIMENS")
    return DoseEventDecl(
        kind=kind,
        name=match.group(2),
        time=assignments["time"],
        target_state=str(assignments["target_state"]) if "target_state" in assignments else None,
        input=str(assignments["input"]) if "input" in assignments else None,
        target=assignments.get("target"),
        cmt=assignments.get("cmt"),
        amount=assignments.get("amount", assignments.get("amt")),
        rate=assignments.get("rate"),
        duration=assignments.get("tinf", assignments.get("duration")),
        ii=assignments.get("ii"),
        addl=_parse_int(assignments["addl"], header, context, "REGIMENS")
        if "addl" in assignments
        else None,
        ss=_parse_bool_or_int(assignments["ss"], header, context, "REGIMENS")
        if "ss" in assignments
        else None,
        tag=str(assignments["tag"]) if "tag" in assignments else None,
    )


def _parse_event(line: _Line, context: _Context) -> DoseEventDecl:
    match = re.fullmatch(r"(bolus|infusion)\s*\((.*)\)", line.text, re.I)
    if match is None:
        context.error(
            "Malformed dose event; expected bolus(...) or infusion(...), or "
            "bolus <name>: / infusion <name>: block syntax.",
            line,
            section="REGIMENS",
        )
    kind = DoseEventKind(match.group(1).lower())
    args = _parse_event_args(match.group(2), line, context)
    allowed = {
        "time",
        "target_state",
        "input",
        "target",
        "cmt",
        "amt",
        "amount",
        "rate",
        "tinf",
        "duration",
        "ii",
        "addl",
        "ss",
        "tag",
    }
    unknown = args.keys() - allowed
    if unknown:
        context.error(
            f"Unknown dose event field(s): {', '.join(sorted(unknown))}.", line, section="REGIMENS"
        )
    if "time" not in args:
        context.error("Dose event requires a time field.", line, section="REGIMENS")
    return DoseEventDecl(
        kind=kind,
        time=args["time"],
        target_state=str(args["target_state"]) if "target_state" in args else None,
        input=str(args["input"]) if "input" in args else None,
        target=args.get("target"),
        cmt=args.get("cmt"),
        amount=args.get("amount", args.get("amt")),
        rate=args.get("rate"),
        duration=args.get("tinf", args.get("duration")),
        ii=args.get("ii"),
        addl=_parse_int(args["addl"], line, context, "REGIMENS") if "addl" in args else None,
        ss=_parse_bool_or_int(args["ss"], line, context, "REGIMENS") if "ss" in args else None,
        tag=str(args["tag"]) if "tag" in args else None,
    )


def _parse_study(lines: tuple[_Line, ...], context: _Context) -> StudyDecl:
    cohorts: list[CohortDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"cohort\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected cohort <name>: declaration.", header, section="STUDY")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "cohort", "STUDY")
        index += 1
        body_start = index
        while index < len(lines) and lines[index].indent > header.indent:
            index += 1
        cohorts.append(_parse_cohort(name, lines[body_start:index], context))
    return StudyDecl(cohorts=tuple(cohorts))


def _parse_cohort(name: str, lines: tuple[_Line, ...], context: _Context) -> CohortDecl:
    overrides: list[ParameterOverrideDecl] = []
    grids: list[GridDecl] = []
    arms: list[ArmDecl] = []
    grid_names: set[str] = set()
    arm_names: set[str] = set()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.indent != 2:
            context.error(
                "Expected a cohort subsection at two-space indentation.", line, section="STUDY"
            )
        if line.text.lower() == "overrides:":
            block, index = _indented_block(lines, index)
            values = _parse_assignments(block, context, section="STUDY")
            overrides.extend(
                ParameterOverrideDecl(parameter=key, value=value) for key, value in values.items()
            )
            continue
        grid_match = re.fullmatch(r"grid\s+([A-Za-z_][A-Za-z0-9_.-]*):", line.text, re.I)
        if grid_match:
            grid_name = grid_match.group(1)
            _reject_duplicate(grid_name, grid_names, line, context, "grid", "STUDY")
            block, index = _indented_block(lines, index)
            values = _parse_assignments(block, context, section="STUDY")
            if len(values) != 1:
                context.error(
                    "Each grid must declare exactly one parameter or symbol.", line, section="STUDY"
                )
            parameter, raw_values = next(iter(values.items()))
            parsed_values, unit = _parse_list_value(
                str(raw_values), _first(block), context, "STUDY"
            )
            if unit:
                parsed_values = tuple(f"{value} {unit}" for value in parsed_values)
            grids.append(GridDecl(name=grid_name, parameter=parameter, values=parsed_values))
            continue
        if line.text.lower() == "arms:":
            block, index = _indented_block(lines, index)
            parsed_arms = _parse_arms(block, context, arm_names)
            arms.extend(parsed_arms)
            continue
        context.error("Unknown cohort subsection.", line, section="STUDY")
    return CohortDecl(name=name, overrides=tuple(overrides), grids=tuple(grids), arms=tuple(arms))


def _parse_arms(
    lines: tuple[_Line, ...], context: _Context, names: set[str]
) -> tuple[ArmDecl, ...]:
    arms: list[ArmDecl] = []
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"arm\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 4 or match is None:
            context.error("Expected arm <name>: declaration.", header, section="STUDY")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "arm", "STUDY")
        block, index = _indented_block(lines, index)
        regimen: str | None = None
        scales: dict[str, object] = {}
        dose_assignments: list[DoseAssignmentDecl] = []
        assigned_tags: set[str] = set()
        for line in block:
            assignment = _assignment(line)
            if assignment and assignment[0] == "regimen":
                if regimen is not None:
                    context.error(
                        f"Duplicate regimen declaration in arm {name}.", line, section="STUDY"
                    )
                regimen = assignment[1]
                continue
            scale = re.fullmatch(r"scale\s+tag\s+(\S+)\s+by\s+(.+)", line.text, re.I)
            if scale:
                tag, value = scale.groups()
                if tag in scales:
                    context.error(
                        f"Duplicate scale declaration for tag {tag}.", line, section="STUDY"
                    )
                scales[tag] = value.strip()
                continue
            dose_assignment = re.fullmatch(
                r"set\s+dose\s+tag\s+([A-Za-z_][A-Za-z0-9_.-]*)\s+to\s+"
                r"([A-Za-z_][A-Za-z0-9_.-]*)",
                line.text,
                re.I,
            )
            if dose_assignment:
                tag, symbol = dose_assignment.groups()
                if tag in assigned_tags:
                    context.error(
                        f"Duplicate absolute dose assignment for tag {tag}.",
                        line,
                        section="STUDY",
                    )
                assigned_tags.add(tag)
                dose_assignments.append(DoseAssignmentDecl(tag=tag, symbol=symbol))
                continue
            context.error("Unknown arm declaration.", line, section="STUDY")
        if regimen is None:
            context.error(f"Arm {name} requires a regimen declaration.", header, section="STUDY")
        arms.append(
            ArmDecl(
                name=name,
                regimen=regimen,
                scales=scales,
                dose_assignments=tuple(dose_assignments),
            )
        )
    return tuple(arms)


def _parse_execution(lines: tuple[_Line, ...], context: _Context) -> ExecutionDecl:
    values = _parse_assignments(lines, context, section="EXECUTION")
    _require_keys(values, ("engine",), lines, context, section="EXECUTION")
    _reject_unknown_keys(
        values,
        {"engine", "mode", "backend", "group_by", "compile_inputs_from", "return_params"},
        lines,
        context,
        section="EXECUTION",
    )
    try:
        engine = ExperimentEngine(str(values["engine"]).lower())
    except ValueError:
        context.error(
            f"Unsupported execution engine {values['engine']!r}.",
            _first(lines),
            section="EXECUTION",
        )
    try:
        mode = ExecutionMode(str(values.get("mode", ExecutionMode.SIMULATION.value)).lower())
    except ValueError:
        context.error(
            f"Unsupported execution mode {values.get('mode')!r}; expected simulation or metrics_only.",
            _first(lines),
            section="EXECUTION",
        )
    return ExecutionDecl(
        engine=engine,
        mode=mode,
        backend=str(values.get("backend", "serial")),
        group_by=str(values["group_by"]) if "group_by" in values else None,
        compile_inputs_from=str(values.get("compile_inputs_from", "dose_events")),
        return_params=_parse_bool(
            values.get("return_params", "false"), _first(lines), context, "EXECUTION"
        ),
    )


def _section_execution_mode(
    lines: tuple[_Line, ...] | None,
    context: _Context,
) -> ExecutionMode:
    if lines is None:
        return ExecutionMode.SIMULATION
    values = _parse_assignments(lines, context, section="EXECUTION")
    raw_mode = values.get("mode", ExecutionMode.SIMULATION.value)
    try:
        return ExecutionMode(str(raw_mode).lower())
    except ValueError:
        context.error(
            f"Unsupported execution mode {raw_mode!r}; expected simulation or metrics_only.",
            _first(lines),
            section="EXECUTION",
        )


def _parse_covariates(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[CovariateDecl, ...]:
    if lines is None:
        return ()
    covariates: list[CovariateDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*):", header.text)
        if header.indent != 0 or match is None:
            context.error("Expected covariate <name>: declaration.", header, section="COVARIATES")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "covariate", "COVARIATES")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="COVARIATES")
        _reject_unknown_keys(
            values,
            {"unit", "required", "default", "description"},
            block,
            context,
            section="COVARIATES",
        )
        covariates.append(
            CovariateDecl(
                name=name,
                unit=str(values["unit"]) if "unit" in values else None,
                required=_parse_bool(
                    values.get("required", "false"), _first(block), context, "COVARIATES"
                ),
                default=values.get("default"),
                description=_unquote(str(values["description"]))
                if "description" in values
                else None,
            )
        )
    return tuple(covariates)


def _parse_population(lines: tuple[_Line, ...] | None, context: _Context) -> PopulationDecl | None:
    if lines is None:
        return None
    sampling: PopulationSamplingDecl | None = None
    theta: tuple[ThetaDecl, ...] = ()
    covariates: tuple[PopulationCovariateDecl, ...] = ()
    random_effects: tuple[RandomEffectDecl, ...] = ()
    parameters: tuple[PopulationParameterDecl, ...] = ()
    seen: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        subsection = header.text[:-1].lower() if header.text.endswith(":") else ""
        if header.indent != 0 or subsection not in {
            "sampling",
            "theta",
            "covariates",
            "random_effects",
            "parameters",
        }:
            context.error(
                "Expected POPULATION subsection sampling:, theta:, covariates:, "
                "random_effects:, or parameters:.",
                header,
                section="POPULATION",
            )
        _reject_duplicate(subsection, seen, header, context, "population subsection", "POPULATION")
        block, index = _indented_block(lines, index)
        if subsection == "sampling":
            values = _parse_assignments(block, context, section="POPULATION")
            _require_keys(values, ("n", "seed"), block, context, section="POPULATION")
            _reject_unknown_keys(values, {"n", "seed"}, block, context, section="POPULATION")
            sampling = PopulationSamplingDecl(
                n=_parse_int(str(values["n"]), _first(block), context, "POPULATION"),
                seed=_parse_int(str(values["seed"]), _first(block), context, "POPULATION"),
            )
        elif subsection == "theta":
            values = _parse_assignments(block, context, section="POPULATION")
            theta = tuple(ThetaDecl(name, value) for name, value in values.items())
        elif subsection == "covariates":
            covariates = _parse_population_covariates(block, context)
        elif subsection == "random_effects":
            random_effects = _parse_random_effects(block, context)
        else:
            values = _parse_assignments(block, context, section="POPULATION")
            parameters = tuple(
                PopulationParameterDecl(
                    name, _parse_expression(str(source), _first(block), context)
                )
                for name, source in values.items()
            )
    return PopulationDecl(
        sampling=sampling,
        theta=theta,
        covariates=covariates,
        random_effects=random_effects,
        parameters=parameters,
    )


def _parse_population_covariates(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[PopulationCovariateDecl, ...]:
    declarations: list[PopulationCovariateDecl] = []
    names: set[str] = set()
    for text, line in _logical_distribution_lines(lines, context):
        if "~" in text:
            match = re.fullmatch(
                r"([A-Za-z_][A-Za-z0-9_]*)\s*~\s*([A-Za-z]+)\s*\((.*)\)",
                text,
            )
            if match is None:
                context.error(
                    "Expected population covariate as <name> = <value> or "
                    "<name> ~ Distribution(...).",
                    line,
                    section="POPULATION",
                )
            name = match.group(1)
            _reject_duplicate(name, names, line, context, "population covariate", "POPULATION")
            declarations.append(
                PopulationCovariateDecl(
                    name=name,
                    distribution=_parse_distribution(match.group(2), match.group(3), line, context),
                )
            )
            continue
        assignment = _assignment(line)
        if assignment is None:
            context.error(
                "Expected population covariate as <name> = <value> or <name> ~ Distribution(...).",
                line,
                section="POPULATION",
            )
        name, value = assignment
        _reject_duplicate(name, names, line, context, "population covariate", "POPULATION")
        declarations.append(PopulationCovariateDecl(name=name, value=value))
    return tuple(declarations)


def _parse_random_effects(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[RandomEffectDecl, ...]:
    declarations: list[RandomEffectDecl] = []
    names: set[str] = set()
    for text, line in _logical_distribution_lines(lines, context):
        match = re.fullmatch(
            r"([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)"
            r"\s*~\s*([A-Za-z]+)\s*\((.*)\)",
            text,
        )
        if match is None:
            context.error(
                "Expected random effects as <name>[, <name>] ~ Distribution(...).",
                line,
                section="POPULATION",
            )
        declared_names = tuple(item.strip() for item in match.group(1).split(","))
        for name in declared_names:
            _reject_duplicate(name, names, line, context, "random-effect", "POPULATION")
        distribution = _parse_distribution(match.group(2), match.group(3), line, context)
        declarations.append(RandomEffectDecl(declared_names, distribution))
    return tuple(declarations)


def _logical_distribution_lines(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[tuple[str, _Line], ...]:
    statements: list[tuple[str, _Line]] = []
    pieces: list[str] = []
    first: _Line | None = None
    depth = 0
    for line in lines:
        if first is None:
            first = line
        pieces.append(line.text)
        depth += sum(line.text.count(char) for char in "([")
        depth -= sum(line.text.count(char) for char in ")]")
        if depth < 0:
            context.error("Unbalanced distribution delimiters.", line, section="POPULATION")
        if depth == 0:
            statements.append((" ".join(pieces), first))
            pieces = []
            first = None
    if pieces:
        context.error("Unbalanced distribution delimiters.", first, section="POPULATION")
    return tuple(statements)


def _parse_distribution(
    kind_text: str, args_text: str, line: _Line, context: _Context
) -> DistributionDecl:
    kind_by_lower = {kind.value.lower(): kind for kind in DistributionKind}
    kind = kind_by_lower.get(kind_text.lower())
    if kind is None:
        context.error(f"Unsupported distribution {kind_text!r}.", line, section="POPULATION")
    raw_args = _split_commas(args_text, line, context)
    args: dict[str, object] = {}
    named = tuple("=" in item for item in raw_args)
    if any(named) and not all(named):
        context.error(
            "Distribution arguments cannot mix positional and named forms.",
            line,
            section="POPULATION",
        )
    if all(named):
        for raw in raw_args:
            key, value = (part.strip() for part in raw.split("=", 1))
            if not _POPULATION_IDENTIFIER.fullmatch(key) or not value:
                context.error("Malformed distribution argument.", line, section="POPULATION")
            _store_unique(
                args,
                key,
                _parse_distribution_value(value, line, context),
                line,
                context,
                "POPULATION",
            )
    else:
        keys = _DISTRIBUTION_POSITIONAL_ARGS[kind]
        if len(raw_args) != len(keys):
            context.error(
                f"Distribution {kind.value} requires {len(keys)} arguments.",
                line,
                section="POPULATION",
            )
        args.update(
            (key, _parse_distribution_value(value, line, context))
            for key, value in zip(keys, raw_args, strict=True)
        )
    return DistributionDecl(kind, args)


def _parse_distribution_value(value: str, line: _Line, context: _Context) -> object:
    value = value.strip()
    if value.startswith("["):
        if not value.endswith("]"):
            context.error("Malformed distribution list value.", line, section="POPULATION")
        return tuple(
            _parse_distribution_value(item, line, context)
            for item in _split_commas(value[1:-1], line, context)
        )
    try:
        literal = ast.literal_eval(value)
    except (SyntaxError, ValueError):
        if _POPULATION_IDENTIFIER.fullmatch(value):
            return value
        if re.fullmatch(
            r"[+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[eE][+-]?\d+)?"
            r"\s+[A-Za-z_][A-Za-z0-9_/*^.\-\s]*",
            value,
        ):
            return value
        context.error(
            f"Distribution value {value!r} must be a literal, quantity, or identifier.",
            line,
            section="POPULATION",
        )
    if isinstance(literal, str | int | float | bool):
        return literal
    context.error(
        f"Distribution value {value!r} must be a scalar or bracketed list.",
        line,
        section="POPULATION",
    )


def _parse_expression(source: str, line: _Line | None, context: _Context) -> ExpressionDecl:
    if (
        not source.strip()
        or not _EXPRESSION_CHARS.fullmatch(source)
        or re.search(r"[A-Za-z_][A-Za-z0-9_]*\s*\.", source)
    ):
        context.error(
            "Population parameter expressions may contain identifiers, numeric literals, "
            "parentheses, commas, and + - * / ^ ** operators only.",
            line,
            section="POPULATION",
        )
    if source.count("(") != source.count(")"):
        context.error("Population parameter expression has unbalanced parentheses.", line)
    calls = set(_EXPRESSION_CALL.findall(source))
    unsupported = sorted(calls - _ALLOWED_EXPRESSION_FUNCTIONS)
    if unsupported:
        context.error(
            f"Population parameter expression uses unsupported function(s): "
            f"{', '.join(unsupported)}.",
            line,
            section="POPULATION",
        )
    try:
        names = iter_symbols(parse_expr(source.replace("^", "**")))
    except ExperimentSpecExpressionError as exc:
        context.error(str(exc), line, section="POPULATION")
        names = tuple(dict.fromkeys(_EXPRESSION_NAME.findall(source)))
    return ExpressionDecl(source=source, referenced_names=names)


def _unquote(value: str) -> str:
    try:
        literal = ast.literal_eval(value)
    except (SyntaxError, ValueError):
        return value
    return literal if isinstance(literal, str) else value


def _parse_outputs(lines: tuple[_Line, ...] | None, context: _Context) -> OutputDecl | None:
    if lines is None:
        return None
    sample_policy = "simulation_grid"
    variables: list[VariableOutputDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        line = lines[index]
        assignment = _assignment(line)
        if line.indent == 0 and assignment and assignment[0] == "sample":
            sample_policy = assignment[1]
            index += 1
            continue
        if line.indent == 0 and line.text.lower() == "variables:":
            block, index = _indented_block(lines, index)
            variables.extend(_parse_output_variables(block, context, names))
            continue
        context.error("Unknown OUTPUTS declaration.", line, section="OUTPUTS")
    return OutputDecl(sample_policy=sample_policy, variables=tuple(variables))


def _parse_output_variables(
    lines: tuple[_Line, ...], context: _Context, names: set[str]
) -> tuple[VariableOutputDecl, ...]:
    variables: list[VariableOutputDecl] = []
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.-]*):", header.text)
        if header.indent != 2 or match is None:
            context.error(
                "Expected output variable <name>: declaration.", header, section="OUTPUTS"
            )
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "output variable", "OUTPUTS")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="OUTPUTS")
        _require_keys(values, ("source",), block, context, section="OUTPUTS")
        _reject_unknown_keys(
            values, {"source", "source_name", "unit"}, block, context, section="OUTPUTS"
        )
        try:
            source_kind = OutputSourceKind(str(values["source"]).lower())
        except ValueError:
            context.error(
                f"Unknown output source {values['source']!r}.", _first(block), section="OUTPUTS"
            )
        variables.append(
            VariableOutputDecl(
                name=name,
                source_kind=source_kind,
                source_name=str(values.get("source_name", name)),
                unit=str(values["unit"]) if "unit" in values else None,
            )
        )
    return tuple(variables)


def _parse_datasets(lines: tuple[_Line, ...] | None, context: _Context) -> tuple[DatasetDecl, ...]:
    if lines is None:
        return ()
    datasets: list[DatasetDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"(?:dataset\s+)?([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected dataset <name>: declaration.", header, section="DATASETS")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "dataset", "DATASETS")
        block, index = _indented_block(lines, index)
        values: dict[str, object] = {}
        variables: tuple[DatasetVariableDecl, ...] | None = None
        block_index = 0
        while block_index < len(block):
            line = block[block_index]
            if line.text.lower() == "variables:":
                if variables is not None:
                    context.error("Duplicate dataset variables block.", line, section="DATASETS")
                variable_block, block_index = _indented_block(block, block_index)
                variables = _parse_dataset_variables(variable_block, context)
                continue
            assignment = _assignment(line)
            if assignment is None:
                context.error("Unknown dataset declaration.", line, section="DATASETS")
            _store_unique(values, assignment[0], assignment[1], line, context, "DATASETS")
            block_index += 1
        kind = str(values.get("kind", "long")).lower()
        if kind == "long" and variables is None and "variables" not in values:
            context.error(
                "Long dataset requires a variables declaration.", header, section="DATASETS"
            )
        _reject_unknown_keys(
            values,
            {
                "kind",
                "variables",
                "id_from_meta",
                "meta_cols",
                "sample_times",
                "tol",
                "interp",
                "include_failed",
                "include_dose_events",
                "observations",
                "events",
                "obs_var",
                "conc_var",
                "value_column",
                "id_col",
                "time_col",
                "target_cmt",
                "include_tag",
                "expand_addl",
                "require_exportable_regimen",
                "dose_time_unit",
                "dose_amount_unit",
                "dose_rate_unit",
                "include_unit_cols",
            },
            block,
            context,
            section="DATASETS",
        )
        parsed_variables: tuple[DatasetVariableDecl | str, ...]
        if variables is not None:
            parsed_variables = variables
        elif "variables" in values:
            legacy_variables, unit = _parse_list_value(
                str(values["variables"]), _first(block), context, "DATASETS"
            )
            if unit:
                context.error(
                    "Dataset variable lists cannot have a trailing unit.",
                    _first(block),
                    section="DATASETS",
                )
            parsed_variables = tuple(str(value) for value in legacy_variables)
        else:
            parsed_variables = ()
        meta_cols = _parse_optional_string_list(values.get("meta_cols"), block, context)
        sample_times = _parse_optional_float_list(values.get("sample_times"), block, context)
        datasets.append(
            DatasetDecl(
                name=name,
                kind=kind,
                variables=parsed_variables,
                id_from_meta=str(values.get("id_from_meta", "subject_id")),
                meta_cols=meta_cols,
                sample_times=sample_times,
                tol=_parse_float(values.get("tol", "0"), _first(block), context, "DATASETS"),
                interp=str(values.get("interp", "linear")).lower(),
                interp_explicit="interp" in values,
                include_failed=_parse_bool(
                    values.get("include_failed", "false"), _first(block), context, "DATASETS"
                ),
                include_dose_events=_parse_bool(
                    values.get("include_dose_events", "false"), _first(block), context, "DATASETS"
                ),
                observations=str(values["observations"]) if "observations" in values else None,
                events=str(values["events"]) if "events" in values else None,
                obs_var=str(values["obs_var"]) if "obs_var" in values else None,
                conc_var=str(values["conc_var"]) if "conc_var" in values else None,
                value_column=str(values.get("value_column", "VALUE")),
                id_col=str(values.get("id_col", "ID")),
                time_col=str(values.get("time_col", "TIME")),
                target_cmt=_parse_target_cmt(values.get("target_cmt"), _first(block), context),
                include_tag=_parse_bool(
                    values.get("include_tag", "true"), _first(block), context, "DATASETS"
                ),
                expand_addl=_parse_bool(
                    values.get("expand_addl", "false"), _first(block), context, "DATASETS"
                ),
                require_exportable_regimen=_parse_bool(
                    values.get("require_exportable_regimen", "true"),
                    _first(block),
                    context,
                    "DATASETS",
                ),
                dose_time_unit=str(values["dose_time_unit"])
                if "dose_time_unit" in values
                else None,
                dose_amount_unit=(
                    str(values["dose_amount_unit"]) if "dose_amount_unit" in values else None
                ),
                dose_rate_unit=str(values["dose_rate_unit"])
                if "dose_rate_unit" in values
                else None,
                include_unit_cols=_parse_bool(
                    values.get("include_unit_cols", "true"), _first(block), context, "DATASETS"
                ),
            )
        )
    return tuple(datasets)


def _parse_metrics(lines: tuple[_Line, ...] | None, context: _Context) -> tuple[MetricDecl, ...]:
    if lines is None:
        return ()
    metrics: list[MetricDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"metric\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected metric <name>: declaration.", header, section="METRICS")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "metric", "METRICS")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="METRICS")
        _require_keys(values, ("kind", "source"), block, context, section="METRICS")
        group_by = _parse_metric_string_list(values.pop("group_by", None), block, context)
        source = _parse_metric_source(str(values.pop("source")), _first(block), context)
        unit = _optional_metric_string(values.pop("unit", None))
        label = _optional_metric_string(values.pop("label", None))
        description = _optional_metric_string(values.pop("description", None))
        try:
            kind = MetricKind(str(values.pop("kind")).lower())
        except ValueError:
            context.error("Unknown metric kind.", _first(block), section="METRICS")
        options = {
            key: _parse_metric_option(value, _first(block), context)
            for key, value in values.items()
        }
        metrics.append(
            MetricDecl(
                name=name,
                kind=kind,
                source=source,
                options=options,
                group_by=group_by,
                unit=unit,
                label=label,
                description=description,
            )
        )
    return tuple(metrics)


def _parse_summaries(
    lines: tuple[_Line, ...] | None,
    context: _Context,
) -> tuple[SummaryDecl, ...]:
    if lines is None:
        return ()
    summaries: list[SummaryDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"summary\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected summary <name>: declaration.", header, section="SUMMARIES")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "summary", "SUMMARIES")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="SUMMARIES")
        _require_keys(
            values, ("source", "group_by", "statistics"), block, context, section="SUMMARIES"
        )
        _reject_unknown_keys(
            values,
            {"source", "variable", "value_column", "group_by", "statistics"},
            block,
            context,
            section="SUMMARIES",
        )
        source_kind, source_name = _parse_summary_source(
            str(values["source"]),
            _first(block),
            context,
        )
        group_by = _parse_summary_string_list(values["group_by"], block, context, "group_by")
        statistics = _parse_summary_statistics(values["statistics"], block, context)
        variable = values.get("variable")
        value_column = values.get("value_column")
        summaries.append(
            SummaryDecl(
                name=name,
                source_kind=source_kind,
                source_name=source_name,
                variable=str(variable) if variable is not None else None,
                value_column=str(value_column) if value_column is not None else None,
                group_by=group_by,
                statistics=statistics,
            )
        )
    return tuple(summaries)


def _parse_summary_source(
    value: str,
    line: _Line | None,
    context: _Context,
) -> tuple[SummarySourceKind, str]:
    try:
        tokens = shlex.split(value)
    except ValueError as exc:
        context.error(f"Malformed summary source: {exc}", line, section="SUMMARIES")
    if len(tokens) != 2:
        context.error(
            "Summary source must be 'dataset <name>' or 'metric <name>'.",
            line,
            section="SUMMARIES",
        )
    try:
        source_kind = SummarySourceKind(tokens[0].lower())
    except ValueError:
        context.error(f"Unsupported summary source kind {tokens[0]!r}.", line, section="SUMMARIES")
    source_name = tokens[1]
    if not _IDENTIFIER.fullmatch(source_name):
        context.error("Summary source name must be an identifier.", line, section="SUMMARIES")
    return source_kind, source_name


def _parse_summary_string_list(
    value: object,
    lines: tuple[_Line, ...],
    context: _Context,
    label: str,
) -> tuple[str, ...]:
    items, unit = _parse_list_value(str(value), _first(lines), context, "SUMMARIES")
    if unit:
        context.error(
            f"Summary {label} lists cannot have a trailing unit.",
            _first(lines),
            section="SUMMARIES",
        )
    return tuple(str(item) for item in items)


def _parse_summary_statistics(
    value: object,
    lines: tuple[_Line, ...],
    context: _Context,
) -> tuple[SummaryStatisticKind, ...]:
    items = _parse_summary_string_list(value, lines, context, "statistics")
    statistics: list[SummaryStatisticKind] = []
    for item in items:
        try:
            statistics.append(SummaryStatisticKind(item.lower()))
        except ValueError:
            context.error(
                f"Unsupported summary statistic {item!r}.",
                _first(lines),
                section="SUMMARIES",
            )
    return tuple(statistics)


def _parse_residual_errors(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[ResidualErrorDecl, ...]:
    if lines is None:
        return ()
    errors: list[ResidualErrorDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"error\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected error <name>: declaration.", header, section="RESIDUAL_ERROR")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "residual error", "RESIDUAL_ERROR")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="RESIDUAL_ERROR")
        _require_keys(values, ("applies_to", "kind"), block, context, section="RESIDUAL_ERROR")
        _reject_unknown_keys(
            values,
            {
                "applies_to",
                "kind",
                "sigma_add",
                "sigma_prop",
                "sigma_log",
                "seed",
            },
            block,
            context,
            section="RESIDUAL_ERROR",
        )
        target = _parse_residual_error_target(str(values["applies_to"]), _first(block), context)
        try:
            kind = ResidualErrorKind(str(values["kind"]).lower())
        except ValueError:
            context.error(
                f"Unknown residual-error kind {values['kind']!r}.",
                _first(block),
                section="RESIDUAL_ERROR",
            )
        errors.append(
            ResidualErrorDecl(
                name=name,
                target=target,
                kind=kind,
                sigma_add=values.get("sigma_add"),
                sigma_prop=values.get("sigma_prop"),
                sigma_log=values.get("sigma_log"),
                seed=values.get("seed"),
            )
        )
    return tuple(errors)


def _parse_residual_error_target(
    value: str, line: _Line | None, context: _Context
) -> ResidualErrorTargetDecl:
    try:
        tokens = shlex.split(value)
    except ValueError as exc:
        context.error(f"Malformed residual-error applies_to: {exc}", line, section="RESIDUAL_ERROR")
    if len(tokens) != 4 or tokens[0].lower() != "dataset" or tokens[2].lower() != "variable":
        context.error(
            "Residual-error applies_to must be 'dataset <name> variable <name>'.",
            line,
            section="RESIDUAL_ERROR",
        )
    dataset, variable = tokens[1], tokens[3]
    if not _IDENTIFIER.fullmatch(dataset) or not _IDENTIFIER.fullmatch(variable):
        context.error(
            "Residual-error applies_to dataset and variable names must be identifiers.",
            line,
            section="RESIDUAL_ERROR",
        )
    return ResidualErrorTargetDecl(dataset=dataset, variable=variable)


def _parse_occasions(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[OccasionDecl, ...]:
    if lines is None:
        return ()
    occasions: list[OccasionDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"occasion\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected occasion <name>: declaration.", header, section="OCCASIONS")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "occasion", "OCCASIONS")
        block, index = _indented_block(lines, index)
        intervals = _parse_occasion_block(block, context)
        occasions.append(OccasionDecl(name=name, intervals=intervals))
    return tuple(occasions)


def _parse_occasion_block(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[OccasionIntervalDecl, ...]:
    if not lines:
        context.error("Occasion declaration requires intervals:.", None, section="OCCASIONS")
    seen: set[str] = set()
    intervals: tuple[OccasionIntervalDecl, ...] | None = None
    index = 0
    while index < len(lines):
        header = lines[index]
        subsection = header.text[:-1].lower() if header.text.endswith(":") else ""
        if subsection != "intervals":
            context.error(
                "Occasion declarations support only an intervals: subsection.",
                header,
                section="OCCASIONS",
            )
        _reject_duplicate(subsection, seen, header, context, "occasion subsection", "OCCASIONS")
        block, index = _indented_block(lines, index)
        intervals = _parse_occasion_intervals(block, context)
    if intervals is None:
        context.error(
            "Occasion declaration requires intervals:.", _first(lines), section="OCCASIONS"
        )
    return intervals


def _parse_occasion_intervals(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[OccasionIntervalDecl, ...]:
    intervals: list[OccasionIntervalDecl] = []
    labels: set[str] = set()
    for line in lines:
        assignment = _assignment(line)
        if assignment is None:
            context.error("Expected interval_label = [start, end) unit.", line, section="OCCASIONS")
        label, value = assignment
        _reject_duplicate(label, labels, line, context, "occasion interval", "OCCASIONS")
        intervals.append(_parse_occasion_interval(label, value, line, context))
    if not intervals:
        context.error("Occasion intervals cannot be empty.", _first(lines), section="OCCASIONS")
    return tuple(intervals)


def _parse_occasion_interval(
    label: str,
    value: str,
    line: _Line,
    context: _Context,
) -> OccasionIntervalDecl:
    match = re.fullmatch(r"\[\s*([^,]+?)\s*,\s*([^)]+?)\s*\)\s*(.*)", value)
    if match is None:
        context.error(
            "Occasion interval must use '[start, end) unit' syntax.",
            line,
            section="OCCASIONS",
        )
    start, end, unit = (part.strip() for part in match.groups())
    if not start or not end:
        context.error(
            "Occasion interval start and end must be non-empty.", line, section="OCCASIONS"
        )
    unit = unit or None
    return OccasionIntervalDecl(
        label=label,
        start=f"{start} {unit}" if unit else start,
        end=f"{end} {unit}" if unit else end,
        unit=unit,
    )


def _parse_iov_effects(
    lines: tuple[_Line, ...] | None, context: _Context
) -> tuple[IOVEffectDecl, ...]:
    if lines is None:
        return ()
    effects: list[IOVEffectDecl] = []
    names: set[str] = set()
    index = 0
    while index < len(lines):
        header = lines[index]
        match = re.fullmatch(r"effect\s+([A-Za-z_][A-Za-z0-9_.-]*):", header.text, re.I)
        if header.indent != 0 or match is None:
            context.error("Expected effect <name>: declaration.", header, section="IOV")
        name = match.group(1)
        _reject_duplicate(name, names, header, context, "IOV effect", "IOV")
        block, index = _indented_block(lines, index)
        values = _parse_assignments(block, context, section="IOV")
        _require_keys(
            values,
            ("target", "occasion", "distribution", "transform"),
            block,
            context,
            section="IOV",
        )
        _reject_unknown_keys(
            values,
            {"target", "occasion", "distribution", "transform", "seed"},
            block,
            context,
            section="IOV",
        )
        target_kind, target_name = _parse_iov_target(str(values["target"]), _first(block), context)
        distribution = _parse_iov_distribution(str(values["distribution"]), _first(block), context)
        try:
            transform = IOVTransformKind(str(values["transform"]).lower())
        except ValueError:
            context.error(
                f"Unsupported IOV transform {values['transform']!r}.",
                _first(block),
                section="IOV",
            )
        effects.append(
            IOVEffectDecl(
                name=name,
                target_kind=target_kind,
                target_name=target_name,
                occasion=str(values["occasion"]),
                distribution=distribution,
                transform=transform,
                seed=values.get("seed"),
            )
        )
    return tuple(effects)


def _parse_iov_target(
    value: str,
    line: _Line | None,
    context: _Context,
) -> tuple[str, str]:
    try:
        tokens = shlex.split(value)
    except ValueError as exc:
        context.error(f"Malformed IOV target: {exc}", line, section="IOV")
    if len(tokens) != 2:
        context.error("IOV target must be '<kind> <name>'.", line, section="IOV")
    kind, name = tokens[0].lower(), tokens[1]
    if not _IDENTIFIER.fullmatch(name):
        context.error("IOV target name must be an identifier.", line, section="IOV")
    return kind, name


def _parse_iov_distribution(
    value: str,
    line: _Line | None,
    context: _Context,
) -> IOVDistributionDecl:
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\((.*)\)", value.strip())
    if match is None:
        context.error("IOV distribution must use Normal(mean, sigma) syntax.", line, section="IOV")
    kind_text, args_text = match.groups()
    try:
        kind = IOVDistributionKind(kind_text)
    except ValueError:
        context.error(f"Unsupported IOV distribution {kind_text!r}.", line, section="IOV")
    args = _split_commas(args_text, line or _Line(0, 0, value), context)
    if len(args) != 2:
        context.error("IOV Normal distribution requires mean and sigma.", line, section="IOV")
    return IOVDistributionDecl(kind=kind, mean=args[0], sigma=args[1])


def _parse_metric_source(value: str, line: _Line | None, context: _Context) -> MetricSourceDecl:
    try:
        tokens = shlex.split(value)
    except ValueError as exc:
        context.error(f"Malformed metric source: {exc}", line, section="METRICS")
    if not tokens:
        context.error("Metric source declaration cannot be empty.", line, section="METRICS")
    if len(tokens) > 2:
        context.error(
            "Metric source must be 'dataset <name>', 'artifact <name>', or 'model'.",
            line,
            section="METRICS",
        )
    try:
        source_type = MetricSourceKind(tokens[0].lower())
    except ValueError:
        context.error(f"Unsupported metric source kind {tokens[0]!r}.", line, section="METRICS")
    if source_type is MetricSourceKind.MODEL:
        if len(tokens) != 1:
            context.error(
                "Metric source 'model' does not accept a source name.", line, section="METRICS"
            )
        return MetricSourceDecl(source_type=source_type)
    if len(tokens) != 2 or not tokens[1].strip():
        context.error(
            f"Metric source {source_type.value!r} requires a source name.",
            line,
            section="METRICS",
        )
    return MetricSourceDecl(source_type=source_type, name=tokens[1])


def _parse_metric_string_list(
    value: object | None,
    lines: tuple[_Line, ...],
    context: _Context,
) -> tuple[str, ...]:
    if value is None:
        return ()
    items, unit = _parse_list_value(str(value), _first(lines), context, "METRICS")
    if unit:
        context.error(
            "Metric group_by lists cannot have a trailing unit.", _first(lines), section="METRICS"
        )
    return tuple(str(item) for item in items)


def _parse_metric_option(value: object, line: _Line | None, context: _Context) -> object:
    text = str(value)
    if text.startswith("["):
        items, unit = _parse_list_value(text, line, context, "METRICS")
        if unit:
            context.error(
                "Metric option lists cannot have a trailing unit.", line, section="METRICS"
            )
        return items
    return _optional_metric_string(text)


def _optional_metric_string(value: object | None) -> str | None:
    if value is None:
        return None
    return str(_unquote(str(value)))


def _parse_dataset_variables(
    lines: tuple[_Line, ...], context: _Context
) -> tuple[DatasetVariableDecl, ...]:
    variables: list[DatasetVariableDecl] = []
    names: set[str] = set()
    for line in lines:
        assignment = _assignment(line)
        if assignment is None:
            context.error(
                "Dataset variables must use name = extractor syntax.", line, section="DATASETS"
            )
        name, declaration = assignment
        _reject_duplicate(name, names, line, context, "dataset variable", "DATASETS")
        try:
            tokens = shlex.split(declaration)
        except ValueError as exc:
            context.error(
                f"Malformed dataset variable declaration: {exc}", line, section="DATASETS"
            )
        if not tokens:
            context.error("Dataset variable extractor is required.", line, section="DATASETS")
        source_token = tokens[0]
        options: dict[str, str] = {}
        for token in tokens[1:]:
            if "=" not in token:
                context.error(
                    f"Unsupported dataset variable option {token!r}.", line, section="DATASETS"
                )
            key, value = token.split("=", 1)
            if key not in {"unit", "label"} or not value or key in options:
                context.error(
                    f"Unsupported or duplicate dataset variable option {key!r}.",
                    line,
                    section="DATASETS",
                )
            options[key] = value
        source_kind, refs = _parse_dataset_extractor(source_token, line, context)
        variables.append(
            DatasetVariableDecl(
                name=name,
                source_kind=source_kind,
                refs=refs,
                target_unit=options.get("unit"),
                label=options.get("label"),
            )
        )
    return tuple(variables)


def _parse_dataset_extractor(
    token: str, line: _Line, context: _Context
) -> tuple[DatasetSourceKind, tuple[str, ...]]:
    if token == "state_total":
        context.error(
            "Dataset extractor state_total is not supported because the model contract "
            "does not define an unambiguous total-state set; use explicit "
            "state_sum:<state>,<state>,....",
            line,
            section="DATASETS",
        )
    match = re.fullmatch(r"(output|state|state_sum):(.+)", token)
    if match is None:
        context.error(
            f"Unsupported dataset extractor syntax {token!r}; expected output:<name>, "
            "state:<name> or state_sum:<name>,<name>,....",
            line,
            section="DATASETS",
        )
    kind_text, refs_text = match.groups()
    refs = tuple(ref.strip() for ref in refs_text.split(",") if ref.strip())
    if not refs or any(not _IDENTIFIER.fullmatch(ref) for ref in refs):
        context.error("Dataset extractor references must be identifiers.", line, section="DATASETS")
    kind = DatasetSourceKind(kind_text)
    if kind in {DatasetSourceKind.OUTPUT, DatasetSourceKind.STATE} and len(refs) != 1:
        context.error(
            f"Dataset extractor {kind.value} requires exactly one reference.",
            line,
            section="DATASETS",
        )
    if kind is DatasetSourceKind.STATE_SUM and len(refs) < 2:
        context.error(
            "Dataset extractor state_sum requires at least two state references.",
            line,
            section="DATASETS",
        )
    return kind, refs


def _parse_optional_string_list(
    value: object | None,
    lines: tuple[_Line, ...],
    context: _Context,
) -> tuple[str, ...]:
    if value is None:
        return ()
    items, unit = _parse_list_value(str(value), _first(lines), context, "DATASETS")
    if unit:
        context.error(
            "Metadata columns cannot have a trailing unit.", _first(lines), section="DATASETS"
        )
    return tuple(items)


def _parse_optional_float_list(
    value: object | None,
    lines: tuple[_Line, ...],
    context: _Context,
) -> tuple[float, ...] | None:
    if value is None:
        return None
    items, unit = _parse_list_value(str(value), _first(lines), context, "DATASETS")
    if unit:
        context.error(
            "Dataset sample_times cannot have a trailing unit.", _first(lines), section="DATASETS"
        )
    return tuple(_parse_float(item, _first(lines), context, "DATASETS") for item in items)


def _parse_target_cmt(
    value: object | None,
    line: _Line,
    context: _Context,
) -> Mapping[str, int]:
    if value is None:
        return {}
    text = str(value).strip()
    if not (text.startswith("{") and text.endswith("}")):
        context.error(
            "target_cmt must use explicit map syntax like {u_c: 1, Ac: 2}.",
            line,
            section="DATASETS",
        )
    body = text[1:-1].strip()
    if not body:
        context.error("target_cmt map must not be empty.", line, section="DATASETS")
    mapping: dict[str, int] = {}
    for item in body.split(","):
        entry = item.strip()
        if not entry:
            context.error("target_cmt map contains an empty entry.", line, section="DATASETS")
        if ":" not in entry:
            context.error(
                f"target_cmt entry {entry!r} must be written as target: cmt.",
                line,
                section="DATASETS",
            )
        target, cmt_text = (part.strip() for part in entry.split(":", maxsplit=1))
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", target):
            context.error(
                f"target_cmt target {target!r} must be a non-empty target name.",
                line,
                section="DATASETS",
            )
        if target in mapping:
            context.error(
                f"Duplicate target_cmt mapping for target {target!r}.",
                line,
                section="DATASETS",
            )
        try:
            cmt = int(cmt_text)
        except ValueError:
            context.error(
                f"target_cmt value for {target!r} must be a positive integer.",
                line,
                section="DATASETS",
            )
        if str(cmt) != cmt_text or cmt <= 0:
            context.error(
                f"target_cmt value for {target!r} must be a positive integer.",
                line,
                section="DATASETS",
            )
        mapping[target] = cmt
    return mapping


def _parse_colon_values(
    lines: Iterable[_Line], context: _Context, *, section: str
) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in lines:
        if line.indent != 0 or ":" not in line.text:
            context.error("Expected key: value declaration.", line, section=section)
        key, value = (part.strip() for part in line.text.split(":", 1))
        _store_unique(values, key, value, line, context, section)
    return values


def _parse_assignments(
    lines: Iterable[_Line], context: _Context, *, section: str
) -> dict[str, object]:
    values: dict[str, object] = {}
    for line in lines:
        assignment = _assignment(line)
        if assignment is None:
            context.error("Expected key = value declaration.", line, section=section)
        key, value = assignment
        _store_unique(values, key, value, line, context, section)
    return values


def _assignment(line: _Line) -> tuple[str, str] | None:
    if "=" not in line.text:
        return None
    key, value = (part.strip() for part in line.text.split("=", 1))
    if not key or not value or not _IDENTIFIER.fullmatch(key):
        return None
    return key, value


def _parse_event_args(text: str, line: _Line, context: _Context) -> dict[str, str]:
    args: dict[str, str] = {}
    for raw_arg in _split_commas(text, line, context):
        if "=" not in raw_arg:
            context.error(
                "Dose event arguments must use key=value syntax.", line, section="REGIMENS"
            )
        key, value = (part.strip() for part in raw_arg.split("=", 1))
        if not key or not value or not _IDENTIFIER.fullmatch(key):
            context.error("Malformed dose event argument.", line, section="REGIMENS")
        _store_unique(args, key, value, line, context, "REGIMENS")
    return args


def _split_commas(text: str, line: _Line, context: _Context) -> tuple[str, ...]:
    parts: list[str] = []
    start = 0
    depth = 0
    for index, char in enumerate(text):
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
            if depth < 0:
                context.error("Unbalanced delimiters.", line)
        elif char == "," and depth == 0:
            parts.append(text[start:index].strip())
            start = index + 1
    if depth != 0:
        context.error("Unbalanced delimiters.", line)
    final = text[start:].strip()
    if final:
        parts.append(final)
    return tuple(parts)


def _parse_list_value(
    value: str, line: _Line, context: _Context, section: str
) -> tuple[tuple[str, ...], str | None]:
    match = re.fullmatch(r"\[(.*)]\s*(.*)", value)
    if match is None:
        context.error("Expected a bracketed list.", line, section=section)
    body, unit = match.groups()
    items = tuple(item.strip() for item in body.split(",") if item.strip())
    if not items:
        context.error("List declaration cannot be empty.", line, section=section)
    return items, unit.strip() or None


def _parse_bool(value: object, line: _Line, context: _Context, section: str) -> bool:
    normalized = str(value).lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    context.error(f"Expected true or false, got {value!r}.", line, section=section)


def _parse_bool_or_int(value: str, line: _Line, context: _Context, section: str) -> bool | int:
    if value.lower() in {"true", "false"}:
        return _parse_bool(value, line, context, section)
    return _parse_int(value, line, context, section)


def _parse_int(value: str, line: _Line, context: _Context, section: str) -> int:
    try:
        return int(value)
    except ValueError:
        context.error(f"Expected an integer, got {value!r}.", line, section=section)


def _parse_float(value: object, line: _Line, context: _Context, section: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        context.error(f"Expected a number, got {value!r}.", line, section=section)


def _indented_block(lines: tuple[_Line, ...], index: int) -> tuple[tuple[_Line, ...], int]:
    header = lines[index]
    index += 1
    start = index
    while index < len(lines) and lines[index].indent > header.indent:
        index += 1
    return lines[start:index], index


def _after_colon(line: _Line, context: _Context, *, section: str) -> str:
    value = line.text.split(":", 1)[1].strip()
    if not value:
        context.error(f"{section} declaration requires a value.", line, section=section)
    return value


def _store_unique(
    values: dict[str, object],
    key: str,
    value: object,
    line: _Line,
    context: _Context,
    section: str,
) -> None:
    if key in values:
        context.error(f"Duplicate declaration for {key}.", line, section=section)
    values[key] = value


def _reject_duplicate(
    name: str,
    names: set[str],
    line: _Line,
    context: _Context,
    kind: str,
    section: str,
) -> None:
    if name in names:
        context.error(f"Duplicate {kind} name {name}.", line, section=section)
    names.add(name)


def _require_keys(
    values: dict[str, object],
    keys: tuple[str, ...],
    lines: Iterable[_Line],
    context: _Context,
    *,
    section: str,
) -> None:
    missing = [key for key in keys if key not in values]
    if missing:
        context.error(
            f"Missing required declaration(s): {', '.join(missing)}.",
            _first(lines),
            section=section,
        )


def _reject_unknown_keys(
    values: dict[str, object],
    allowed: set[str],
    lines: Iterable[_Line],
    context: _Context,
    *,
    section: str,
) -> None:
    unknown = sorted(values.keys() - allowed)
    if unknown:
        context.error(
            f"Unknown declaration(s): {', '.join(unknown)}.", _first(lines), section=section
        )


def _first(lines: Iterable[_Line]) -> _Line | None:
    return next(iter(lines), None)


__all__ = ["parse_experiment_spec", "parse_experiment_spec_file"]
