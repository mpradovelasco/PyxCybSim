from __future__ import annotations

import ast
from pathlib import Path

import pytest

from core.scenarios.experiment_specs import (
    DatasetSourceKind,
    DoseEventKind,
    DynamicInputKind,
    ExperimentSpec,
    ExperimentSpecParseError,
    IOVDistributionKind,
    IOVTransformKind,
    OutputSourceKind,
    ResidualErrorKind,
    SummarySourceKind,
    SummaryStatisticKind,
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


def test_parse_named_compact_dynamic_regimen_blocks() -> None:
    spec = parse_experiment_spec(
        """\
EXPERIMENT: DynamicRegimenBlocks
VERSION: 0.4

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day

TIME:
start = 0 day
end = 2 day
dt = 1 day

INITIAL:
Ac = 0 mg
R = 1 mg
Cplx = 0 mg

REGIMENS:
regimen compact:
  bolus loading:
    target_state = Ac
    time = 0 day
    amount = 10 mg
    ii = 1 day
    addl = 2
    tag = load
  infusion maintain:
    input = u_c
    time = 0 day
    duration = 1 day
    rate = 2 mg/day
    tag = inf

STUDY:
cohort nominal:
  arms:
    arm compact:
      regimen = compact

EXECUTION:
engine = lin
backend = serial
"""
    )

    regimen = spec.regimens[0]
    bolus, infusion = regimen.events
    assert bolus.kind is DoseEventKind.BOLUS
    assert bolus.name == "loading"
    assert bolus.target_state == "Ac"
    assert bolus.amount == "10 mg"
    assert bolus.ii == "1 day"
    assert bolus.addl == 2
    assert bolus.tag == "load"
    assert infusion.kind is DoseEventKind.INFUSION
    assert infusion.name == "maintain"
    assert infusion.input == "u_c"
    assert infusion.duration == "1 day"
    assert infusion.rate == "2 mg/day"
    assert infusion.tag == "inf"


def test_parse_declarative_dataset_extractors_and_preserve_order() -> None:
    text = CANONICAL_SPEC.replace(
        """\
DATASETS:
long:
  variables = [Cp, Ac]
  include_failed = false
  include_dose_events = true
""",
        """\
DATASETS:
dataset observations:
  id_from_meta = arm
  meta_cols = [cohort, arm]
  sample_times = [0, 1, 4, 8]
  interp = linear
  tol = 1e-9
  variables:
    Cp_obs = output:Cp unit=mg/L label="Central concentration"
    Ac_state = state:Ac unit=mg label="Central amount"

dataset amounts:
  variables:
    A_systemic = state_sum:Ac,Ap unit=mg label="Systemic amount"
""",
    )

    spec = parse_experiment_spec(text)

    assert tuple(dataset.name for dataset in spec.datasets) == ("observations", "amounts")
    observations = spec.datasets[0]
    assert observations.meta_cols == ("cohort", "arm")
    assert observations.sample_times == (0.0, 1.0, 4.0, 8.0)
    assert observations.interp == "linear"
    assert observations.interp_explicit is True
    assert tuple(variable.name for variable in observations.variables) == ("Cp_obs", "Ac_state")
    assert observations.variables[0].source_kind is DatasetSourceKind.OUTPUT
    assert observations.variables[0].refs == ("Cp",)
    assert observations.variables[0].label == "Central concentration"
    assert spec.datasets[1].variables[0].source_kind is DatasetSourceKind.STATE_SUM


def test_old_dataset_grammar_remains_supported() -> None:
    dataset = parse_experiment_spec(CANONICAL_SPEC).datasets[0]

    assert dataset.name == "long"
    assert dataset.variables == ("Cp", "Ac")
    assert dataset.interp_explicit is False


@pytest.mark.parametrize("extractor", ["callable:thing", "state_total", "state_sum:Ac"])
def test_invalid_dataset_extractor_syntax_fails_clearly(extractor: str) -> None:
    text = CANONICAL_SPEC.replace(
        """\
DATASETS:
long:
  variables = [Cp, Ac]
  include_failed = false
  include_dose_events = true
""",
        f"""\
DATASETS:
dataset invalid:
  variables:
    bad = {extractor}
""",
    )

    with pytest.raises(
        ExperimentSpecParseError,
        match="dataset|Dataset|state_sum|callable-like",
    ):
        parse_experiment_spec(text)


def test_parse_explicit_time_values() -> None:
    text = CANONICAL_SPEC.replace(
        "start = 0 h\nend = 72 h\ndt = 0.25 h",
        "values = [0, 1, 2, 4, 8] h",
    )

    spec = parse_experiment_spec(text)

    assert spec.time.kind is TimeGridKind.VALUES
    assert spec.time.values == ("0", "1", "2", "4", "8")
    assert spec.time.unit == "h"


def test_parse_v0_4_constant_dynamic_input_block() -> None:
    text = """\
EXPERIMENT: DynamicInputConstant
VERSION: 0.4

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day

TIME:
start = 0 day
end = 1 day
dt = 1 day

INITIAL:
Ac = 1 mg
R = 1 mg
Cplx = 0 mg

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial

DYNAMIC_INPUT:
kind = constant
values:
  u = 1.0 mg/day
"""

    spec = parse_experiment_spec(text)

    assert spec.dynamic_input is not None
    assert spec.dynamic_input.kind is DynamicInputKind.CONSTANT
    assert spec.dynamic_input.values == {"u": "1.0 mg/day"}
    assert spec.dynamic_input.value_units == {"u": None}


def test_parse_v0_4_piecewise_dynamic_input_block() -> None:
    text = """\
EXPERIMENT: DynamicInputPiecewise
VERSION: 0.4

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day

TIME:
start = 0 day
end = 1 day
dt = 0.5 day

INITIAL:
Ac = 1 mg
R = 1 mg
Cplx = 0 mg

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial

DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u = [0.0, 1.0, 0.0] mg/day
"""

    spec = parse_experiment_spec(text)

    assert spec.dynamic_input is not None
    assert spec.dynamic_input.kind is DynamicInputKind.PIECEWISE_CONSTANT
    assert spec.dynamic_input.times == ("0", "0.5", "1.0")
    assert spec.dynamic_input.time_unit == "day"
    assert spec.dynamic_input.values["u"] == ("0.0", "1.0", "0.0")
    assert spec.dynamic_input.value_units["u"] == "mg/day"


def test_dynamic_input_unknown_kind_is_rejected_by_parser() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_INPUT:
kind = tabular
values:
  u = 1.0 mg/h
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="Unsupported DYNAMIC_INPUT kind"):
        parse_experiment_spec(text)


def test_duplicate_dynamic_input_names_are_rejected_by_parser() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_INPUT:
kind = constant
values:
  u = 1.0 mg/h
  u = 2.0 mg/h
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="Duplicate declaration for u"):
        parse_experiment_spec(text)


def test_parse_v0_4_amount_based_infusion_dynamic_input_block() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 h
    duration = 0.25 h
    amount = 10.0 mg
"""
    )

    spec = parse_experiment_spec(text)

    assert spec.dynamic_input is not None
    assert spec.dynamic_input.kind is DynamicInputKind.INFUSION
    assert len(spec.dynamic_input.infusions) == 1
    event = spec.dynamic_input.infusions[0]
    assert event.name == "dose1"
    assert event.input == "u_c"
    assert event.start == "0.0 h"
    assert event.duration == "0.25 h"
    assert event.amount == "10.0 mg"
    assert event.rate is None


def test_parse_v0_4_rate_based_and_overlapping_infusion_dynamic_input_block() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_INPUT:
kind = infusion
events:
  infusion inf1:
    input = u_c
    start = 0.0 h
    duration = 0.25 h
    rate = 40.0 mg/h
  infusion inf2:
    input = u_c
    start = 0.0 h
    duration = 0.25 h
    amount = 10.0 mg
    rate = 40.0 mg/h
"""
    )

    spec = parse_experiment_spec(text)

    assert spec.dynamic_input is not None
    assert tuple(event.name for event in spec.dynamic_input.infusions) == ("inf1", "inf2")
    assert spec.dynamic_input.infusions[0].rate == "40.0 mg/h"
    assert spec.dynamic_input.infusions[1].amount == "10.0 mg"


def test_dynamic_input_infusion_missing_required_field_is_rejected_by_parser() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    start = 0.0 h
    duration = 0.25 h
    amount = 10.0 mg
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="Missing required declaration"):
        parse_experiment_spec(text)


def test_parse_v0_4_dynamic_state_jumps_block() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + """\

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 h
  amount = 10.0 mg

jump rescue:
  target_state = Ap
  time = 1.0 h
  amount = 2.5 mg
"""
    )

    spec = parse_experiment_spec(text)

    assert tuple(jump.name for jump in spec.dynamic_state_jumps) == ("loading", "rescue")
    assert spec.dynamic_state_jumps[0].target_state == "Ac"
    assert spec.dynamic_state_jumps[0].time == "0.0 h"
    assert spec.dynamic_state_jumps[0].amount == "10.0 mg"
    assert spec.dynamic_state_jumps[1].target_state == "Ap"


@pytest.mark.parametrize("missing_field", ["target_state", "time", "amount"])
def test_dynamic_state_jump_missing_required_field_is_rejected_by_parser(
    missing_field: str,
) -> None:
    fields = {
        "target_state": "  target_state = Ac",
        "time": "  time = 0.0 h",
        "amount": "  amount = 10.0 mg",
    }
    body = "\n".join(value for key, value in fields.items() if key != missing_field)
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + f"""\

DYNAMIC_STATE_JUMPS:
jump loading:
{body}
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="Missing required declaration"):
        parse_experiment_spec(text)


@pytest.mark.parametrize(
    "field",
    ["cmt", "route", "bioavailability", "input", "rate", "duration", "tinf", "ii", "addl", "ss"],
)
def test_dynamic_state_jump_rejects_regimen_like_fields(field: str) -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4")
        + f"""\

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 h
  amount = 10.0 mg
  {field} = forbidden
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="Unknown declaration"):
        parse_experiment_spec(text)


def test_dynamic_state_jumps_before_v0_4_are_rejected_by_parser() -> None:
    text = (
        CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.3")
        + """\

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 h
  amount = 10.0 mg
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="DYNAMIC_STATE_JUMPS is supported"):
        parse_experiment_spec(text)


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


def _with_residual_error_block(block: str) -> str:
    return CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4").replace(
        "\nMETA:\n",
        f"\nRESIDUAL_ERROR:\n{block}\nMETA:\n",
    )


@pytest.mark.parametrize(
    ("kind", "fields"),
    (
        ("additive", "  sigma_add = 0.05 mg/L\n"),
        ("proportional", "  sigma_prop = 0.10\n"),
        ("combined", "  sigma_add = 0.05 mg/L\n  sigma_prop = 0.10\n"),
        ("lognormal", "  sigma_log = 0.20\n"),
        ("none", ""),
    ),
)
def test_parse_residual_error_block(kind: str, fields: str) -> None:
    spec = parse_experiment_spec(
        _with_residual_error_block(
            f"""error cp_err:
  applies_to = dataset long variable Cp
  kind = {kind}
{fields}  seed = 12345
"""
        )
    )

    residual = spec.residual_errors[0]
    assert residual.name == "cp_err"
    assert residual.kind is ResidualErrorKind(kind)
    assert residual.applies_to_dataset == "long"
    assert residual.applies_to_variable == "Cp"
    assert residual.seed == "12345"


def test_parse_residual_errors_preserves_declaration_order() -> None:
    spec = parse_experiment_spec(
        _with_residual_error_block(
            """error first:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = 0.10

error second:
  applies_to = dataset long variable Ac
  kind = additive
  sigma_add = 1 mg
"""
        )
    )

    assert tuple(error.name for error in spec.residual_errors) == ("first", "second")


def test_parse_residual_error_rejects_duplicate_names() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Duplicate residual error"):
        parse_experiment_spec(
            _with_residual_error_block(
                """error cp_err:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = 0.10

error cp_err:
  applies_to = dataset long variable Ac
  kind = additive
  sigma_add = 1 mg
"""
            )
        )


def test_parse_residual_error_rejects_malformed_applies_to() -> None:
    with pytest.raises(ExperimentSpecParseError, match="applies_to"):
        parse_experiment_spec(
            _with_residual_error_block(
                """error cp_err:
  applies_to = output Cp
  kind = proportional
  sigma_prop = 0.10
"""
            )
        )


def test_parse_residual_error_rejects_unknown_key() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unknown declaration"):
        parse_experiment_spec(
            _with_residual_error_block(
                """error cp_err:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = 0.10
  route = oral
"""
            )
        )


def _with_summaries_block(block: str) -> str:
    return CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4").replace(
        "\nMETA:\n",
        f"\nSUMMARIES:\n{block}\nMETA:\n",
    )


def test_parse_dataset_summary_defaults_to_clean_value_column() -> None:
    spec = parse_experiment_spec(
        _with_summaries_block(
            """summary cp_profile_summary:
  source = dataset observations
  variable = Cp
  group_by = [TIME, arm]
  statistics = [n, mean, sd, median, p05, p95]
"""
        )
    )

    summary = spec.summaries[0]
    assert summary.name == "cp_profile_summary"
    assert summary.source_kind is SummarySourceKind.DATASET
    assert summary.source_name == "observations"
    assert summary.variable == "Cp"
    assert summary.value_column is None
    assert summary.group_by == ("TIME", "arm")
    assert summary.statistics == (
        SummaryStatisticKind.N,
        SummaryStatisticKind.MEAN,
        SummaryStatisticKind.SD,
        SummaryStatisticKind.MEDIAN,
        SummaryStatisticKind.P05,
        SummaryStatisticKind.P95,
    )


def test_parse_dataset_summary_accepts_explicit_observed_value_column() -> None:
    spec = parse_experiment_spec(
        _with_summaries_block(
            """summary cp_observed_summary:
  source = dataset observations
  variable = Cp
  value_column = OBS_VALUE
  group_by = [TIME, arm]
  statistics = [n, mean]
"""
        )
    )

    assert spec.summaries[0].value_column == "OBS_VALUE"


def test_parse_metric_summary() -> None:
    spec = parse_experiment_spec(
        _with_summaries_block(
            """summary auc_summary:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n, mean, sd]
"""
        )
    )

    summary = spec.summaries[0]
    assert summary.source_kind is SummarySourceKind.METRIC
    assert summary.source_name == "auc_cp"
    assert summary.variable is None
    assert summary.value_column is None


def test_parse_summaries_preserves_declaration_order() -> None:
    spec = parse_experiment_spec(
        _with_summaries_block(
            """summary first:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n]

summary second:
  source = dataset observations
  variable = Cp
  group_by = [TIME, arm]
  statistics = [mean]
"""
        )
    )

    assert tuple(summary.name for summary in spec.summaries) == ("first", "second")


def test_parse_summaries_rejects_duplicate_names() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Duplicate summary"):
        parse_experiment_spec(
            _with_summaries_block(
                """summary repeated:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n]

summary repeated:
  source = metric cmax_cp
  group_by = [arm]
  statistics = [mean]
"""
            )
        )


def test_parse_summaries_rejects_malformed_source() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Summary source"):
        parse_experiment_spec(
            _with_summaries_block(
                """summary bad:
  source = dataset
  variable = Cp
  group_by = [TIME]
  statistics = [n]
"""
            )
        )


def test_parse_summaries_rejects_unknown_key() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unknown declaration"):
        parse_experiment_spec(
            _with_summaries_block(
                """summary bad:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n]
  route = oral
"""
            )
        )


def test_parse_summaries_rejects_unsupported_statistic() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unsupported summary statistic"):
        parse_experiment_spec(
            _with_summaries_block(
                """summary bad:
  source = metric auc_cp
  group_by = [arm]
  statistics = [geomean]
"""
            )
        )


@pytest.mark.parametrize("field", ("group_by", "statistics"))
def test_parse_summaries_rejects_empty_lists(field: str) -> None:
    with pytest.raises(ExperimentSpecParseError, match="List declaration cannot be empty"):
        parse_experiment_spec(
            _with_summaries_block(
                f"""summary bad:
  source = metric auc_cp
  group_by = [{"arm" if field == "statistics" else ""}]
  statistics = [{"n" if field == "group_by" else ""}]
"""
            )
        )


def _with_iov_blocks(occasion_block: str, iov_block: str) -> str:
    return CANONICAL_SPEC.replace("VERSION: 0.1", "VERSION: 0.4").replace(
        "\nMETA:\n",
        f"\nOCCASIONS:\n{occasion_block}\nIOV:\n{iov_block}\nMETA:\n",
    )


def test_parse_occasions_and_iov_effect() -> None:
    spec = parse_experiment_spec(
        _with_iov_blocks(
            """occasion period:
  intervals:
    occ1 = [0, 7) day
    occ2 = [7, 14) day
""",
            """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
""",
        )
    )

    assert tuple(occasion.name for occasion in spec.occasions) == ("period",)
    intervals = spec.occasions[0].intervals
    assert tuple(interval.label for interval in intervals) == ("occ1", "occ2")
    assert intervals[0].start == "0 day"
    assert intervals[0].end == "7 day"
    assert intervals[0].unit == "day"
    effect = spec.iov_effects[0]
    assert effect.name == "ka_iov"
    assert effect.target_kind == "parameter"
    assert effect.target_name == "ka"
    assert effect.occasion == "period"
    assert effect.distribution.kind is IOVDistributionKind.NORMAL
    assert effect.distribution.mean == "0"
    assert effect.distribution.sigma == "0.2"
    assert effect.transform is IOVTransformKind.LOGNORMAL
    assert effect.seed == "222"


def test_parse_occasions_and_iov_preserve_declaration_order() -> None:
    spec = parse_experiment_spec(
        _with_iov_blocks(
            """occasion first:
  intervals:
    occ1 = [0, 1) h

occasion second:
  intervals:
    occ1 = [1, 2) h
""",
            """effect first_iov:
  target = parameter CL
  occasion = first
  distribution = Normal(0, 0.1)
  transform = lognormal

effect second_iov:
  target = parameter Vc
  occasion = second
  distribution = Normal(0, 0.2)
  transform = lognormal
""",
        )
    )

    assert tuple(occasion.name for occasion in spec.occasions) == ("first", "second")
    assert tuple(effect.name for effect in spec.iov_effects) == ("first_iov", "second_iov")


def test_parse_occasions_rejects_duplicate_names() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Duplicate occasion"):
        parse_experiment_spec(
            _with_iov_blocks(
                """occasion period:
  intervals:
    occ1 = [0, 7) day

occasion period:
  intervals:
    occ2 = [7, 14) day
""",
                "",
            )
        )


def test_parse_occasions_rejects_duplicate_interval_labels() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Duplicate occasion interval"):
        parse_experiment_spec(
            _with_iov_blocks(
                """occasion period:
  intervals:
    occ1 = [0, 7) day
    occ1 = [7, 14) day
""",
                "",
            )
        )


def test_parse_iov_rejects_duplicate_effect_names() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Duplicate IOV effect"):
        parse_experiment_spec(
            _with_iov_blocks(
                """occasion period:
  intervals:
    occ1 = [0, 7) day
""",
                """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal

effect ka_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.3)
  transform = lognormal
""",
            )
        )


def test_parse_occasions_rejects_malformed_interval() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Occasion interval"):
        parse_experiment_spec(
            _with_iov_blocks(
                """occasion period:
  intervals:
    occ1 = 0 to 7 day
""",
                "",
            )
        )


def test_parse_iov_rejects_unknown_key() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unknown declaration"):
        parse_experiment_spec(
            _with_iov_blocks(
                """occasion period:
  intervals:
    occ1 = [0, 7) day
""",
                """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  route = oral
""",
            )
        )


def test_version_1_0_parses_full_contract_sections() -> None:
    spec = parse_experiment_spec(
        """\
EXPERIMENT: V10FullContractSyntax
VERSION: 1.0

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

TIME:
start = 0 day
end = 1 day
dt = 0.5 day

INITIAL:
Ac = 1 mg
R = 1 mg
Cplx = 0 mg

DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0 day
    duration = 0.5 day
    amount = 1 mg

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0 day
  amount = 0 mg

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial
return_params = true

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  target_cmt = {u_c: 1}

METRICS:
metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [arm]
  unit = day*mg

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = proportional
  sigma_prop = 0.10
  seed = 12345

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 1) day
    occ2 = [1, 2) day

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222

SUMMARIES:
summary ac_summary:
  source = dataset observations
  variable = Ac
  group_by = [arm]
  statistics = [n, mean]

COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
sampling:
  n = 1
  seed = 12345

theta:
  CL_pop = 0.25 L/day

covariates:
  WT = 70 kg

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75
"""
    )

    assert spec.version == "1.0"
    assert spec.dynamic_input is not None
    assert len(spec.dynamic_state_jumps) == 1
    assert tuple(dataset.kind for dataset in spec.datasets) == (
        "long",
        "dynamic_events",
        "pknca_tables",
        "nonmem_events",
    )
    assert len(spec.metrics) == 1
    assert len(spec.residual_errors) == 1
    assert len(spec.occasions) == 1
    assert len(spec.iov_effects) == 1
    assert len(spec.summaries) == 1
    assert spec.population is not None
