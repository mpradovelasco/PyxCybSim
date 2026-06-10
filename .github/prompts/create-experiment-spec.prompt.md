---
mode: agent
tools: ['codebase']
description: Create or revise a declarative PyxCybSim .experimentspec in-silico experiment specification.
---

<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-experiment-spec.prompt.md`.
- Short reference alias: `/create-experiment-spec`.
- When referenced by short name, resolve exactly to `.github/prompts/create-experiment-spec.prompt.md`.
- Read `.github/copilot-instructions.md` before applying this prompt.

## Base authority

`.github/copilot-instructions.md` remains the authority for architecture, units, validation, Windows tooling, and scientific constraints. This prompt only narrows the task to declarative experiment specifications. Do not duplicate or override global instructions.

## Purpose

Create or revise a human-readable `.experimentspec` file that defines an in-silico experiment over existing PyxCybSim model modules. The `.experimentspec` is the source of truth for the experiment declaration. It must not be replaced by notebook code, ad-hoc Python scripts, hidden callables, or manual scenario construction unless the user explicitly requests a non-declarative workflow.

Intended pipeline:

```text
user scientific study requirements
  -> .experimentspec declaration
  -> parser / typed IR
  -> validation and model binding
  -> lowering
  -> run_experiment_spec[_file]
  -> outcomes, datasets, metrics
```

## Target layer

Use the declarative experiment layer under:

```text
core/scenarios/experiment_specs/
```

Expected components include parser, IR, diagnostics, validator, lowering, model binding, population, cases, execution, datasets, metrics, and dynamic runtime support. Do not put `.experimentspec` logic into model modules, engines, datasets, metrics, notebooks, or generated model code.

Default experiment-spec location, unless the user states otherwise:

```text
experiments/experiment_specs/
```

Recommended filename pattern:

```text
<safe_snake_case_experiment_name>.experimentspec
```

## Scope boundaries

A `.experimentspec` may bind an existing model, define units, time grid, initial state, regimens, cohorts, arms, execution policy, outputs, datasets, metrics, population declarations, and dynamic inputs/state jumps when supported by the current version.

It must not define structural model equations. Use `.modelspec` prompts for model declarations. Use `tools/agent/generate_model_from_spec.py` only for `.modelspec` -> Python model generation; there is currently no equivalent generation tool for `.experimentspec`.

Do not use arbitrary Python callables, `lambda`, `eval`, `exec`, imports, notebook variables, or external runtime state inside `.experimentspec` files.

## Required process

1. Inspect user requirements and current codebase support.
2. Determine the required `.experimentspec` version:
   - v0.1: deterministic simulation with model, units, time, initial state, regimens, study, execution, outputs/datasets.
   - v0.1.1: absolute dose assignment with `set dose tag <tag> to <symbol>` when supported.
   - v0.2: covariates/population when supported.
   - v0.3: metrics and `metrics_only` mode when supported.
   - v0.4: dynamic input and dynamic state jumps when supported.
3. State the design before editing: model binding, units, time grid, initial states, regimens or dynamic inputs, cohorts/arms/grids, execution, outputs, datasets, metrics, and assumptions.
4. Create or update the `.experimentspec` file.
5. Validate with the implemented parser/validator/model-binding/lowering and focused tests where appropriate.
6. Do not claim successful validation if tooling is absent or not executed.
7. Report changed files, assumptions, validation commands, exit status, and deferred items.

## Core syntax

Required header:

```text
EXPERIMENT: <ExperimentName>
VERSION: <version>
```

Common sections:

```text
MODEL:
UNITS:
TIME:
INITIAL:
INPUT_OPTIONS:
REGIMENS:
STUDY:
EXECUTION:
OUTPUTS:
DATASETS:
METRICS:
COVARIATES:
POPULATION:
DYNAMIC_INPUT:
DYNAMIC_STATE_JUMPS:
META:
```

For normal simulation, require at least:

```text
MODEL, UNITS, TIME, INITIAL, REGIMENS, STUDY, EXECUTION
```

For `mode = metrics_only`, require at least:

```text
MODEL, UNITS, STUDY, EXECUTION, METRICS
```

Use only sections supported by the selected version and current codebase.

## MODEL

Bind an existing Python model module and factory:

```text
MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended
kind: linear
```

Rules:

- `module` and `factory` are required.
- `variant` is optional and must match model metadata/runtime support.
- `kind` may be `linear`, `nonlinear`, or `hybrid` when required by dynamic execution/model binding.
- Do not invent model factories or observables. Inspect the model module or generated metadata.

## UNITS, TIME, INITIAL, INPUT_OPTIONS

Example:

```text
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
```

Rules:

- `time`, `amount`, and `input` units are required.
- `input` must be compatible with amount/time.
- Initial states must match the selected model variant unless an explicit supported missing-state policy is used.
- Time can be a range or explicit values, according to parser support.

## REGIMENS

Compact event form:

```text
REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

REGIMEN infusion:
  infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)
```

Named block form:

```text
REGIMENS:
regimen compact:
  bolus loading:
    target_state = Ac
    time = 0 day
    amount = 10 mg
    tag = load
  infusion maintain:
    input = u_c
    time = 0 day
    duration = 1 day
    rate = 2 mg/day
    tag = inf
```

Rules:

- Use dose events and declarative dynamic blocks, not arbitrary `u(t)` callables.
- Use `tag` for scaling or absolute dose assignment in arms.
- Preserve state/input names exactly as declared by the model.
- Regimen construction belongs here, not in model builders.

## STUDY

Example:

```text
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
      set dose tag iv to D

    arm INF:
      regimen = infusion
```

Rules:

- Preserve cohort, grid, and arm declaration order.
- Parameter overrides must refer to model parameters.
- `scale tag <tag> by <symbol>` is multiplicative and may be non-executable depending on support.
- `set dose tag <tag> to <symbol>` is absolute dose assignment and requires the supported version.
- Do not encode population or covariate logic as model parameters unless explicitly part of the structural model.

## EXECUTION

Example:

```text
EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
```

Rules:

- Keep execution policy declarative.
- Do not manually compile inputs inside the spec.
- Ensure engine is consistent with model kind and selected runtime.
- Use `mode = metrics_only` only for model-derived metrics that do not require simulation outputs.

## OUTPUTS and DATASETS

Output declaration example:

```text
OUTPUTS:
variables:
  Cp:
    source = observable
    unit = mg/L
  Ac:
    source = state
    source_name = Ac
    unit = mg
```

Dataset declaration example:

```text
DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 4]
  interp = linear
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg

dataset doses:
  kind = dose_events
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
```

Supported extractor families include current implementation support such as `output:<name>`, `state:<name>`, and `state_sum:<state1>,<state2>`. Do not use callable-like extractors.

For NONMEM/PKNCA artifacts, declare derived datasets only from an earlier long dataset and preserve canonical ID/time/units semantics.

## METRICS

Use `METRICS` only in versions that support it.

Example:

```text
METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h*mg/L

metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L
```

Rules:

- Metric source is `dataset <name>`, `artifact <name>`, or `model`.
- Dataset metrics must refer to declared dataset variables and grouping columns.
- Matrix metrics must use valid model inputs, observables, and variants.
- Preserve apparent/systemic, core/extended, route, dose, and observable semantics.

## POPULATION and COVARIATES

Use only when the selected version and current implementation support them.

Keep population declarations declarative: sampling, theta, covariates, random effects, and parameter expressions. Do not generate arbitrary Python sampling code inside the spec.

## DYNAMIC_INPUT and DYNAMIC_STATE_JUMPS

Use only in supported dynamic versions.

Examples:

```text
DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
```

```text
DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 h
  amount = 10.0 mg
```

Rules:

- Dynamic input kinds are limited to implemented declarative forms such as `constant`, `piecewise_constant`, or `infusion`.
- Dynamic state jumps require target state, time, and amount.
- Do not use Python callables or notebook functions.

## Validation

Prefer canonical wrappers under `tools/agent/` and focused tests.

For a `.experimentspec` file, first inspect available public APIs, then use the narrowest working validation. Typical direct check:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec, validate_experiment_spec_model_bound, lower_experiment_spec; p=Path(r'<SPEC_PATH>'); spec=parse_experiment_spec_file(p); r=validate_experiment_spec(spec); rb=validate_experiment_spec_model_bound(spec); lowered=lower_experiment_spec(spec); print(spec.name, r.ok, rb.ok, len(lowered.dataset_specs), len(lowered.metric_specs))"
```

If quoting is fragile or the check becomes multi-step, create or reuse a small helper under `tools/agent/` rather than using multiline `python -c`.

Focused tests, depending on touched features:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py tests/test_experiment_spec_lowering.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_execution.py tests/test_experiment_spec_datasets.py tests/test_experiment_spec_metrics.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_model_binding.py tests/test_experiment_spec_population.py tests/test_experiment_spec_dose_grid.py
```

If execution is requested, prefer `run_experiment_spec_file` through implemented APIs. There is no current `generate_experiment_from_spec.py` equivalent.

## Reporting

At completion, report:

1. Created or modified `.experimentspec` files.
2. Design summary: model binding, units, time grid, regimens/dynamic input, cohorts/arms, outputs, datasets, metrics.
3. Assumptions and unsupported/deferred language features.
4. Validation commands attempted, exit status, and log paths when available.
5. Whether the result is declaration-only or was also executed.

Do not claim validation success if validation was blocked, absent, or not executed.
