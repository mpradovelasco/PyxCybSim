from __future__ import annotations

import ast
from pathlib import Path

import pytest

from core.scenarios.experiment_specs import (
    DoseEventKind,
    ExperimentSpec,
    ExperimentSpecParseError,
    OutputSourceKind,
    TimeGridKind,
    parse_experiment_spec,
    parse_experiment_spec_file,
)

pytestmark = pytest.mark.sandbox


CANONICAL_SPEC = """\
EXPERIMENT: TwoCompDepotDoseGrid
VERSION: 0.1

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 72 h
dt = 0.25 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump
default_bolus_dt = 1e-3 h

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=1 mg, ii=12 h, addl=3, ss=false, tag=iv)

REGIMEN infusion:
  infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

  grid dose:
    D = [30, 100, 300] mg

  arms:
    arm IV:
      regimen = iv
      scale tag iv by D

    arm INF:
      regimen = infusion

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

OUTPUTS:
sample = simulation_grid

variables:
  Cp:
    source = observable
    unit = mg/L

  Ac:
    source = state
    source_name = Ac
    unit = mg

DATASETS:
long:
  variables = [Cp, Ac]
  include_failed = false
  include_dose_events = true

META:
purpose = deterministic_lti_smoke_experiment
"""


def test_parse_canonical_full_v0_1_example() -> None:
    spec = parse_experiment_spec(CANONICAL_SPEC, source_name="canonical.experimentspec")

    assert isinstance(spec, ExperimentSpec)
    assert (spec.name, spec.version, spec.source_name) == (
        "TwoCompDepotDoseGrid",
        "0.1",
        "canonical.experimentspec",
    )
    assert (spec.model.module, spec.model.factory, spec.model.variant) == (
        "core.models_py.models.two_comp_depot",
        "make_model",
        "extended",
    )
    assert (spec.units.time, spec.units.amount, spec.units.input) == ("h", "mg", "mg/h")
    assert (spec.units.volume, spec.units.concentration) == ("L", "mg/L")
    assert spec.time.kind is TimeGridKind.RANGE
    assert (spec.time.start, spec.time.end, spec.time.dt) == ("0 h", "72 h", "0.25 h")
    assert tuple(spec.initial.values) == ("Ac", "Ap", "Adep")
    assert tuple(regimen.name for regimen in spec.regimens) == ("iv", "infusion")

    bolus, infusion = (regimen.events[0] for regimen in spec.regimens)
    assert bolus.kind is DoseEventKind.BOLUS
    assert (bolus.time, bolus.cmt, bolus.amount, bolus.tag) == ("0 h", "Ac", "1 mg", "iv")
    assert (bolus.ii, bolus.addl, bolus.ss) == ("12 h", 3, False)
    assert infusion.kind is DoseEventKind.INFUSION
    assert (infusion.rate, infusion.duration, infusion.tag) == ("10 mg/h", "6 h", "inf")

    cohort = spec.study.cohorts[0]
    assert cohort.name == "nominal"
    assert tuple(item.parameter for item in cohort.overrides) == ("CL", "Vc")
    assert tuple(grid.name for grid in cohort.grids) == ("dose",)
    assert cohort.grids[0].values == ("30 mg", "100 mg", "300 mg")
    assert tuple(arm.name for arm in cohort.arms) == ("IV", "INF")
    assert cohort.arms[0].scales == {"iv": "D"}

    assert spec.execution.engine.value == "lin"
    assert spec.execution.backend == "serial"
    assert spec.execution.group_by == "regimen"
    assert spec.execution.compile_inputs_from == "dose_events"
    assert spec.execution.return_params is True

    assert spec.outputs is not None
    assert tuple(variable.name for variable in spec.outputs.variables) == ("Cp", "Ac")
    assert tuple(variable.source_kind for variable in spec.outputs.variables) == (
        OutputSourceKind.OBSERVABLE,
        OutputSourceKind.STATE,
    )
    assert spec.datasets[0].name == "long"
    assert spec.datasets[0].variables == ("Cp", "Ac")
    assert spec.datasets[0].include_dose_events is True
    assert spec.meta["purpose"] == "deterministic_lti_smoke_experiment"


def test_parse_explicit_time_values() -> None:
    text = CANONICAL_SPEC.replace(
        "start = 0 h\nend = 72 h\ndt = 0.25 h",
        "values = [0, 1, 2, 4, 8] h",
    )

    spec = parse_experiment_spec(text)

    assert spec.time.kind is TimeGridKind.VALUES
    assert spec.time.values == ("0", "1", "2", "4", "8")
    assert spec.time.unit == "h"


def test_parse_experiment_spec_file_reads_utf8(tmp_path: Path) -> None:
    path = tmp_path / "study.experimentspec"
    path.write_text(CANONICAL_SPEC, encoding="utf-8")

    spec = parse_experiment_spec_file(path)

    assert spec.name == "TwoCompDepotDoseGrid"
    assert spec.source_name == str(path)


@pytest.mark.parametrize(
    ("replacement", "message"),
    [
        ("\nMODEL:\nmodule: duplicate\nfactory: make_model\n", "Duplicate top-level section MODEL"),
        ("\nREGIMEN iv:\n  bolus(time=1 h, cmt=Ac, amt=1 mg)\n", "Duplicate regimen name iv"),
    ],
)
def test_duplicate_declarations_are_rejected(replacement: str, message: str) -> None:
    marker = "UNITS:" if "MODEL:" in replacement else "STUDY:"
    text = CANONICAL_SPEC.replace(marker, replacement + marker, 1)

    with pytest.raises(ExperimentSpecParseError, match=message) as exc_info:
        parse_experiment_spec(text, source_name="duplicate.experimentspec")

    assert exc_info.value.diagnostic is not None
    assert exc_info.value.diagnostic.span is not None
    assert exc_info.value.diagnostic.span.start.source_name == "duplicate.experimentspec"


def test_malformed_event_syntax_is_rejected() -> None:
    text = CANONICAL_SPEC.replace(
        "bolus(time=0 h, cmt=Ac, amt=1 mg, ii=12 h, addl=3, ss=false, tag=iv)",
        "bolus time=0 h",
    )

    with pytest.raises(ExperimentSpecParseError, match="Malformed dose event"):
        parse_experiment_spec(text)


def test_reserved_section_is_rejected_with_version_message() -> None:
    text = CANONICAL_SPEC + "\nPOPULATION:\nWT = 70 kg\n"

    with pytest.raises(ExperimentSpecParseError, match=r"POPULATION.*v0\.2.*not supported"):
        parse_experiment_spec(text)


@pytest.mark.parametrize(
    "declaration",
    [
        "u(t) = custom_input",
        "input = lambda t: 0",
        "callable = custom_input",
        "ufun = custom_input",
    ],
)
def test_free_or_callable_input_declarations_are_rejected(declaration: str) -> None:
    text = CANONICAL_SPEC.replace("bolus_mode = state_jump", declaration)

    with pytest.raises(ExperimentSpecParseError, match=r"Free u\(t\).*not supported"):
        parse_experiment_spec(text)


def test_parser_imports_remain_lightweight() -> None:
    package_dir = Path(__file__).parents[1] / "core" / "scenarios" / "experiment_specs"
    imported_modules: set[str] = set()
    forbidden_prefixes = (
        "core.models_py",
        "core.metrics",
        "core.scenarios.datasets",
        "core.scenarios.engines",
        "core.scenarios.runners",
        "core.scenarios.study_api",
    )

    for path in package_dir.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                imported_modules.add(node.module)

    assert not any(
        module.startswith(prefix) for module in imported_modules for prefix in forbidden_prefixes
    )
