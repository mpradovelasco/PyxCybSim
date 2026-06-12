# V1.0 Phase 5E Audit - `.experimentspec` Grammar and Reference Extraction

## 1. Sources inspected

Authoritative implementation sources inspected:

- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/diagnostics.py`
- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/validator.py`
- `core/scenarios/experiment_specs/model_binding.py`
- `core/scenarios/experiment_specs/lowering.py`
- `core/scenarios/experiment_specs/execution.py`
- `core/scenarios/experiment_specs/cases.py`
- `core/scenarios/experiment_specs/dynamic.py`
- `core/scenarios/experiment_specs/iov.py`
- `core/scenarios/experiment_specs/lti_cases.py`
- `core/scenarios/experiment_specs/population.py`
- `core/scenarios/experiment_specs/datasets.py`
- `core/scenarios/experiment_specs/metrics.py`
- `core/scenarios/experiment_specs/summaries.py`
- `core/scenarios/experiment_specs/expressions.py`

Regression and example sources inspected:

- `tests/test_experiment_spec_*.py`
- `tests/test_experimentspec_tutorial_examples.py`
- `experiments/tutorial/*.experimentspec`

Documentation sources inspected:

- `doc/pyxcybsim_experimentspec_v1_0_phase1_contracts_and_examples_audit.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase1b_source_version_audit.md`
- `doc/pyxcybsim_experimentspec_v0_8_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_1_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase5b_chapter_plan.md`

Parser, IR, validator, model binding, and tests are treated as authoritative for accepted syntax and semantic constraints. Documentation and tutorials are treated as narrative and example sources.

## 2. Source version policy

Static validation accepts exactly these source `VERSION` literals:

```text
0.1
0.1.1
0.2
0.3
0.4
1.0
```

V1.0 tutorial and book examples should use:

```text
VERSION: 1.0
```

unless they are intentionally demonstrating backward compatibility. Development labels V0.5 through V0.9.1 were roadmap milestones, not accepted source literals. Their implemented features are represented in the source grammar by the full-contract versions `0.4` and `1.0`.

Version gates observed in parser and validator:

| Feature family | Accepted source versions |
|---|---|
| baseline simulation contract | `0.1`, `0.1.1`, `0.2`, `0.3`, `0.4`, `1.0` |
| absolute dose assignments | `0.1.1`, `0.2`, `0.3`, `0.4`, `1.0` |
| `COVARIATES` and `POPULATION` | `0.2`, `0.3`, `0.4`, `1.0` |
| `METRICS` and `EXECUTION mode = metrics_only` | `0.3`, `0.4`, `1.0` |
| `MODEL.kind`, dynamic input/state jumps, residual error, occasions, IOV, summaries, dynamic exports | `0.4`, `1.0` |

## 3. Top-level structure

The parser expects a named experiment, a source version, and then indented block sections.

```text
EXPERIMENT: <name>
VERSION: <version>

MODEL:
  ...
```

Top-level block names recognized by the parser are:

```text
MODEL
UNITS
TIME
INITIAL
INPUT_OPTIONS
DYNAMIC_INPUT
DYNAMIC_STATE_JUMPS
REGIMENS
STUDY
EXECUTION
OUTPUTS
DATASETS
COVARIATES
POPULATION
METRICS
SUMMARIES
RESIDUAL_ERROR
OCCASIONS
IOV
META
```

The user-requested Appendix B block list includes all of these plus `EXPERIMENT` and `VERSION`, which are file headers rather than ordinary section bodies.

Ordering policy:

- Parser section collection is order-tolerant for supported top-level sections.
- Duplicate top-level sections are rejected.
- Unknown top-level sections are rejected.
- Reserved sections `DISTRIBUTIONS` and `MODELICA` are recognized only to emit targeted unsupported-feature diagnostics.
- Lines indented under the current section belong to that section.
- Tabs are rejected.
- Blank lines and `#` comments are ignored.

Required sections depend on execution mode:

- For `mode = simulation`, required sections are `MODEL`, `UNITS`, `TIME`, `INITIAL`, `REGIMENS`, `STUDY`, and `EXECUTION`.
- For `mode = metrics_only`, required sections are `MODEL`, `UNITS`, `STUDY`, `EXECUTION`, and `METRICS`; `TIME` and `INITIAL` are not required.

Dependency order is semantic rather than purely syntactic. For example, derived dataset artifacts must reference compatible datasets declared earlier, and some moment metric dependencies must reference earlier metrics.

## 4. Block grammar/reference

### Shared lexical and value conventions

Common line forms:

```text
key = value
key: value
name:
```

General identifiers in many block headers accept letters, digits, underscores, dots, and hyphens after a leading letter or underscore. Population symbols are stricter: `[A-Za-z_][A-Za-z0-9_]*`.

Scalar values are kept as declared values until validation/lowering. Quantity text is generally parsed as raw source and later checked through the unit registry. List values use bracket syntax:

```text
[a, b, c]
[0, 1, 2] h
```

Boolean values use `true`/`false` where parsed as booleans. Forbidden callable or code-like input patterns such as `lambda`, `eval(`, `exec(`, `import`, and user callable forms are rejected by parser/validator safeguards.

### `EXPERIMENT`

Header:

```text
EXPERIMENT: <name>
```

The experiment name is source metadata. It must be present. The implementation stores it as `ExperimentSpec.name`.

### `VERSION`

Header:

```text
VERSION: 1.0
```

The value must be one of the accepted source versions listed in Section 2.

### `MODEL`

Accepted fields:

```text
MODEL:
module: <python.module.path>
factory: <factory_name>
variant: <optional_variant>
kind: linear | nonlinear | hybrid
```

Required fields are `module` and `factory`. `variant` is optional. `kind` is optional for backward compatibility, but V1.0 examples should declare it. Model-bound validation checks that the declared kind matches the resolved factory result, and linear variants are constrained to known supported variants such as `core` and `extended`.

### `UNITS`

Accepted fields:

```text
UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L
```

Required fields are `time`, `amount`, and `input`. `volume` and `concentration` are optional. Unit parseability and conversions are validated later.

### `TIME`

Range form:

```text
TIME:
start = 0 h
end = 24 h
dt = 1 h
include_end = true
unit = h
```

Values form:

```text
TIME:
values = [0, 1, 2, 4, 8] h
include_end = true
unit = h
```

The two forms are mutually exclusive. A range requires `start`, `end`, and `dt`. A values grid requires `values`. `include_end` and `unit` are optional. Model binding/lowering validate finite magnitudes, increasing grids, and conversion to the experiment time unit.

### `INITIAL`

Accepted form:

```text
INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg
missing_states = error | zero
```

State assignments are raw declared values. `missing_states` is the parsed source key for the IR field `missing_state_policy`. Accepted policies are `error` and `zero`.

### `INPUT_OPTIONS`

Accepted fields:

```text
INPUT_OPTIONS:
bolus_mode = state_jump | short_infusion
default_bolus_dt = 1e-3 h
```

`INPUT_OPTIONS` itself is optional. When the block is present, `bolus_mode` is required. `default_bolus_dt` is optional and relevant for short-infusion bolus conversion.

### `DYNAMIC_INPUT`

Accepted nonzero kinds:

```text
DYNAMIC_INPUT:
kind = constant | piecewise_constant | infusion
```

Explicit `kind = zero` is reserved internally and rejected as user syntax.

Constant form:

```text
DYNAMIC_INPUT:
kind = constant
values:
  u_c = 0.5 mg/day
```

Piecewise-constant form:

```text
DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 1, 2] day
values:
  u_c = [0, 0.5, 0] mg/day
```

Infusion event form:

```text
DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0 day
    duration = 0.5 day
    amount = 1 mg
```

Infusion events require `input`, `start`, `duration`, and either `amount` or `rate`. If both `amount` and `rate` are present, validation checks consistency with duration. Dynamic input requires full-contract versions `0.4` or `1.0` and nonlinear/hybrid-compatible dynamic execution.

### `DYNAMIC_STATE_JUMPS`

Accepted form:

```text
DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0 day
  amount = 0.25 mg
```

Each jump requires `target_state`, `time`, and `amount`. Extra metadata-like fields are guarded; state/time/amount semantics are validated against the model and unit policy.

### `REGIMENS`

Accepted regimen headers:

```text
REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)
```

Named block event form is also accepted:

```text
REGIMEN infusion_arm:
  infusion main:
    time = 0 h
    input = u_c
    amount = 100 mg
    duration = 1 h
    tag = dose
```

Supported dose event kinds are `bolus` and `infusion`. Common event fields include `time`, `target_state`, `input`, `target`, `cmt`, `amt`, `amount`, `rate`, `tinf`, `duration`, `ii`, `addl`, `ss`, and `tag`. `time` is required. `addl` is parsed as an integer and `ss` as a boolean or integer. For nonlinear/hybrid compact regimens, validators require explicit dynamic-compatible fields and reject LTI-only shorthand such as ambiguous `cmt`/`target`.

Empty regimens are allowed for structural dynamic examples where dosing is represented by `DYNAMIC_INPUT` or state jumps.

### `STUDY`, cohorts, grids, arms, scales, and absolute dose assignments

Accepted structure:

```text
STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

  grid dose:
    D = [30, 100] mg

  arms:
    arm IV:
      regimen = iv
      set dose tag iv to D
```

A cohort may contain `overrides`, zero or more `grid <name>:` declarations, and `arms`. Each grid declares one symbol with a list of values, optionally followed by a unit. Each arm requires `regimen = <name>` unless using the guarded `none` pattern for metrics-only cases.

Absolute dose assignment syntax:

```text
set dose tag <tag> to <grid_symbol>
```

This is the preferred V1.0 tutorial syntax for dose grids. It is version-gated to `0.1.1` and later, including `1.0`.

Scale syntax is parsed:

```text
scale tag <tag> by <grid_symbol>
```

but V1.0 user-facing examples should prefer absolute `set dose tag` assignments. Appendix B should label `scale tag` as parsed legacy/guarded syntax and avoid presenting it as the main dose-grid idiom.

### `EXECUTION`

Accepted fields:

```text
EXECUTION:
engine = lin
mode = simulation | metrics_only
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
```

`engine` is required and currently accepts `lin`. `mode` defaults to simulation. `backend` defaults to serial. `group_by` currently supports `regimen`. `compile_inputs_from` currently supports `dose_events`. `return_params` is boolean.

`metrics_only` requires model-source matrix/LTI metrics and a linear-compatible model.

### `OUTPUTS`

Accepted form:

```text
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
```

`sample` is optional and defaults to `simulation_grid`. Each output variable requires `source = observable | state`. `source_name` is optional and defaults to the output variable name. Model binding checks observables and states against the resolved model.

### `DATASETS`

Accepted dataset header forms:

```text
DATASETS:
dataset observations:
  kind = long
```

and:

```text
DATASETS:
observations:
  kind = long
```

Supported `kind` values are:

```text
long
dose_events
dynamic_events
nonmem_events
pknca_tables
```

Common accepted fields include `id_from_meta`, `meta_cols`, `sample_times`, `tol`, `interp`, `include_failed`, `include_dose_events`, `observations`, `events`, `obs_var`, `conc_var`, `value_column`, `id_col`, `time_col`, `target_cmt`, `include_tag`, `expand_addl`, `require_exportable_regimen`, dose unit fields, and `include_unit_cols`.

Long dataset variables use:

```text
variables:
  Cp = output:Cp unit=mg/L label="Central concentration"
  Ac = state:Ac unit=mg label="Central amount"
  A_systemic = state_sum:Ac,Ap unit=mg label="Systemic amount"
```

Accepted extractors are `output:<name>`, `state:<name>`, and `state_sum:<name>,<name>,...`. `state_sum` requires at least two state references. `state_total` is explicitly rejected. Legacy `variables = [...]` is parsed but the structured `variables:` block is preferred.

Dataset interpolation supports `linear` and `zoh` for LTI datasets. Dynamic long datasets are more restricted by model binding and currently use explicit state extraction and linear interpolation in accepted examples.

### `METRICS`

Accepted form:

```text
METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [arm]
  unit = h*mg/L
```

Supported metric kinds:

```text
auc
aumc
cmax
tmax
clast
vss_matrix
vz_terminal_matrix
cl_matrix
clz_matrix
mrt_matrix
cl_moments
vss_moments
mrt_moments
vclz_moments
```

Metric sources are:

```text
source = dataset <name>
source = artifact <name>
source = model
```

Common fields are `kind`, `source`, `group_by`, `unit`, `label`, and `description`. Remaining fields are parsed as metric options and interpreted by validators/execution according to metric kind. Dataset/profile metrics require `source = dataset <long_dataset>` and a `variable` option. Matrix metrics require `source = model` and a linear/LTI model. Moment metrics have additional explicit dose/profile options; nonlinear/hybrid dynamic moment metrics are supported only for restricted explicit-dose forms.

`value_column` in `METRICS` is explicitly reserved for future noisy metrics and is rejected.

### `COVARIATES`

Accepted form:

```text
COVARIATES:
WT:
  unit = kg
  required = true
  default = 70 kg
  description = Body weight
```

Fields are optional unless semantic use requires them. `required` is boolean and defaults to false. Population materialization/model binding checks collisions and availability.

### `POPULATION`

Accepted subsections:

```text
POPULATION:
sampling:
  n = 3
  seed = 12345

theta:
  CL_pop = 1.2 L/h

covariates:
  WT ~ Normal(mean = 70 kg, sd = 5 kg)

random_effects:
  eta_CL ~ Normal(mean = 0, sd = 0.05)

parameters:
  CL = CL_pop * exp(eta_CL) * sqrt(WT / 70 kg)
```

`sampling` requires integer `n` and `seed`. `theta` defines fixed source quantities. Population `covariates` can use fixed assignments or distributions. `random_effects` use one or more names on the left of `~`. `parameters` are safe population expressions.

Supported population distributions:

```text
Normal(mean, sd)
LogNormal(meanlog, sdlog)
Uniform(low, high)
Categorical(values, probabilities)
MVNormal(mean, covariance)
```

Named and positional forms are accepted, but the forms must not be mixed in one distribution call.

### `RESIDUAL_ERROR`

Accepted form:

```text
RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = additive | proportional | combined | lognormal | none
  sigma_add = 0.05 mg
  sigma_prop = 0.10
  sigma_log = 0.1
  seed = 12345
```

`applies_to` and `kind` are required. Sigma requirements depend on kind:

- `none`: no sigma fields.
- `additive`: `sigma_add`.
- `proportional`: `sigma_prop`.
- `combined`: `sigma_add` and `sigma_prop`.
- `lognormal`: `sigma_log`.

Residual error targets only long dataset variables. It adds observed-value columns to dataset artifacts and does not alter simulation or clean `VALUE`.

### `OCCASIONS`

Accepted form:

```text
OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 6) h
    occ2 = [6, 12) h
```

Each occasion requires at least one interval. Interval labels must be unique within an occasion. Validators require a unit, finite start/end, positive duration, and non-overlapping intervals.

### `IOV`

Accepted form:

```text
IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
```

Only `target = parameter <name>` is accepted. Distribution must be `Normal(mean, sigma)` with dimensionless finite values and nonnegative sigma. Transform must be `lognormal`. IOV execution uses occasion-as-case semantics, not segmented state carry-over.

### `SUMMARIES`

Accepted forms:

```text
SUMMARIES:
summary cp_by_subject:
  source = dataset observations
  variable = Cp
  value_column = VALUE
  group_by = [subject_id]
  statistics = [n, mean, sd]
```

and:

```text
summary auc_by_arm:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n, mean]
```

Supported statistics:

```text
n
mean
sd
median
p05
p95
```

Dataset summaries require a `variable`; `value_column` defaults to `VALUE` and may be `OBS_VALUE` only with matching residual error. Metric summaries must not declare `variable` or `value_column`.

### `META`

Accepted form:

```text
META:
key = value
```

`META` is parsed as simple assignments. Static validation allows scalar metadata values (`str`, `int`, `float`, `bool`) or null-like absence, and rejects nested/non-scalar metadata.

## 5. Safe population expression grammar

Expression parsing is intentionally small and inert. It builds a custom expression AST and does not evaluate Python source.

Accepted expression forms:

- numeric literals, including scientific notation;
- compact quantity literals such as `70 kg`, `1.2 L/h`, and `0.25 1/h`;
- symbols matching `[A-Za-z_][A-Za-z0-9_]*`;
- parentheses;
- unary `+` and `-`;
- binary `+`, `-`, `*`, `/`, and `**`;
- legacy `^` exponent spelling in population expressions, normalized to `**`;
- calls to `exp`, `log`, `sqrt`, `min`, `max`, and `clip`.

Function arity:

| Function | Arity |
|---|---|
| `exp` | 1 |
| `log` | 1 |
| `sqrt` | 1 |
| `min` | 2 or more |
| `max` | 2 or more |
| `clip` | 3 |

Rejected syntax includes arbitrary Python, `eval`, `exec`, imports, callables, lambdas, comparisons, booleans, conditionals, attribute access, indexing, dictionaries, strings, lists, comprehensions, assignments, semicolons, and unsupported function names.

The only current expression evaluation domain is `POPULATION parameters:`. Dataset, metric, summary, residual-error, IOV, dose/export, model RHS, and other expression domains remain unsupported.

## 6. Dataset/export grammar

### Long datasets

Long datasets materialize sampled profiles:

```text
dataset observations:
  kind = long
  id_from_meta = subject_id
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4] h
  interp = linear
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
```

`VALUE` is the clean sampled/interpolated value. Residual error may add `OBS_VALUE` and residual metadata columns.

### Dose event artifacts

Dose event artifacts use:

```text
dataset doses:
  kind = dose_events
  meta_cols = [cohort, arm, regimen]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
```

They expose execution dose events and are the accepted source for LTI dose table artifacts and some moment metrics.

### Dynamic event artifacts

Dynamic event artifacts use:

```text
dataset dyn_events:
  kind = dynamic_events
  meta_cols = [cohort, arm, regimen]
```

They require nonlinear/hybrid dynamic execution. They do not accept variables, sample times, interpolation, observation/export options, `target_cmt`, or non-default value columns.

### PKNCA table artifacts

LTI form uses an earlier long observations dataset and the existing dose-event path. Dynamic form additionally requires explicit dynamic events:

```text
dataset pknca_clean:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = VALUE | OBS_VALUE
```

Dynamic `events = <dynamic_events dataset>` is required. `OBS_VALUE` requires a matching residual-error declaration for the source long dataset and selected variable. The artifact is table-only; it does not execute R/PKNCA and does not write files during `run_experiment_spec`.

### NONMEM event artifacts

Dynamic form:

```text
dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  value_column = VALUE | OBS_VALUE
  target_cmt = {u_c: 1}
```

`target_cmt` uses a narrow inline map from dynamic event target names to positive integer CMT values. Dynamic NONMEM exports require this explicit mapping; CMT is not inferred. Missing, unused, malformed, nonpositive, or noninteger mappings are rejected. The artifact is table-only; it does not execute NONMEM and does not write files during `run_experiment_spec`.

### LTI versus dynamic export differences

For LTI `nonmem_events` and `pknca_tables`, dynamic-only options `events`, `value_column != VALUE`, and `target_cmt` are rejected. For dynamic exports, explicit `events` is required, `VALUE`/`OBS_VALUE` is local to the export artifact, and only dynamic NONMEM requires `target_cmt`.

## 7. Occasion/IOV/residual/summaries grammar

Residual error, IOV, and summaries are full-contract sections, so they require source version `0.4` or `1.0`.

Residual error is a post-clean-dataset observation layer. It targets one long dataset variable and produces observed-value columns without mutating `VALUE`.

IOV uses explicit occasions and lognormal parameter effects. The only executable semantics are:

```text
base materialized case x occasion interval -> independent execution case
```

There is no segmented execution or state carry-over.

Summaries are artifact consumers. Dataset summaries consume built long datasets. Metric summaries consume built metric artifacts. Supported statistics are exactly `n`, `mean`, `sd`, `median`, `p05`, and `p95`.

## 8. Validation-only constraints

The following important constraints are not pure grammar:

- `MODEL.module` and `MODEL.factory` must resolve.
- Declared `MODEL.kind` must match the resolved model contract.
- States, observables, inputs, and parameters must exist in the resolved model.
- Quantities must be parseable and dimensionally compatible with experiment units.
- Dynamic input values and event times must be finite and compatible with units.
- Nonlinear/hybrid dynamic datasets support explicit state extraction, declared dynamic output extraction, and dynamic export forms, not every LTI extraction shortcut.
- Dataset names, variable names, metadata columns, metric names, summaries, occasions, IOV effects, and other declarations must be unique where required.
- Derived export datasets must reference compatible earlier datasets.
- `OBS_VALUE` requires a matching residual-error declaration for the referenced dataset variable.
- Dynamic NONMEM exports require explicit `target_cmt`; no automatic CMT inference exists.
- Dataset/profile metrics must reference long datasets and declared variables.
- Matrix metrics require `source = model` and a linear/LTI model.
- `metrics_only` requires source-model matrix/LTI metrics and a linear-compatible model.
- Moment metrics have kind-specific explicit dose, dose-artifact, profile, and dependency constraints.
- `vclz_moments` dependency metrics must be declared earlier when required.
- IOV target parameters must resolve against the model/materialized parameter namespace.
- Summary `group_by` columns must be statically available from the selected dataset or metric artifact.
- Unsupported future hooks remain guarded even if the parser can collect option keys.

## 9. Unsupported/deferred syntax

The V1.0 Appendix B should explicitly list these non-supported or deferred forms:

- BLQ/censoring declarations.
- Replicate simulation semantics.
- Noisy metrics and metric `value_column`.
- Segmented IOV execution and state carry-over.
- IOV target kinds other than model parameters.
- External R/PKNCA execution.
- NONMEM execution.
- File export during `run_experiment_spec`.
- Non-population expression domains.
- Dataset/metric/summary/residual/IOV expression evaluation.
- Route, bioavailability, systemic-dose, apparent-dose, or depot-effective-dose inference in exports.
- Automatic CMT inference beyond explicit dynamic NONMEM `target_cmt`.
- Event-based dose selectors beyond currently declared dose events and dynamic events.
- Public `obs_cmt` mapping for NONMEM dynamic observation rows.
- Arbitrary Python, user callables, imports, object traversal, indexing, or attribute access.

## 10. Ambiguities or missing exact grammar details

The implementation is precise, but not organized as a standalone grammar file. Appendix B should avoid overstating a monolithic EBNF.

Observed details needing careful wording:

- Top-level block order is parser-tolerant, but semantic references may require earlier declarations for derived artifacts and metric dependencies.
- `INITIAL` source syntax uses `missing_states`, while the IR field is `missing_state_policy`.
- Unit grammar is largely delegated to raw quantity parsing and the unit registry. Appendix B should provide examples and say unit validity is validation-bound.
- Metric options are intentionally open at parse time and constrained by metric kind later. Appendix B should use a metric-kind option table rather than a single strict metric EBNF.
- `scale tag` is parsed and still appears in regression tests, but V1.0 examples use absolute `set dose tag`. Treat `scale tag` as legacy/guarded syntax.
- `META` is only a simple scalar-assignment block; no public nested metadata grammar should be documented.
- Distribution value parsing accepts quantities, scalars, identifiers, and nested bracketed lists for supported distribution arguments. Appendix B should document supported distribution signatures more prominently than low-level parser mechanics.
- Dynamic export `value_column` and summary `value_column` both accept `VALUE | OBS_VALUE`, but in different contexts and with residual-error constraints. Keep these policies separate.
- Parser support for dynamic input `constant` and `piecewise_constant` exists, but the tutorial examples emphasize dynamic `infusion`. Appendix B should document all parsed forms and add semantic notes.
- Some route/depot options appear in lower-level metric implementations but remain guarded or deferred for public V1.0 tutorial syntax. Appendix B should document the accepted public subset, not internal option names meant for future work.

## 11. Recommended Appendix B structure

Use a hybrid reference rather than one monolithic EBNF:

```text
B.1 File structure and source versions
B.2 Block reference
B.3 Dataset and export reference
B.4 Metric reference
B.5 Population and safe expression reference
B.6 Residual error, occasions, IOV, and summaries
B.7 Validation-only constraints
B.8 Unsupported and deferred forms
```

Recommended presentation:

- Use compact grammar blocks only for stable header patterns and nested declaration shapes.
- Use tables for required fields, optional fields, enums, defaults, and version gates.
- Place model-bound and unit-bound rules in "semantic constraints" notes.
- Keep the full expression grammar as a small dedicated subsection because it is genuinely parser-backed and bounded.
- Keep dynamic export, residual/observed-value, and summary `VALUE`/`OBS_VALUE` policies in separate tables to avoid accidental merging.
- Include short examples from the six tutorial specifications, but do not paste complete examples.

## 12. Recommended next phase

The next phase should write Appendix B into `DocSources/chapters/11_experimentspec_dsl.tex` using this audit as the source. No parser, validator, lowering, execution, model, test, tutorial, or notebook changes are required.

Recommended scope for that writing phase:

- Add the chapter-local Appendix B only.
- Keep Appendix A unchanged except for cross-references if necessary.
- Do not compile the full book until integration into `DocSources/main.tex`.
- If compilation is later performed, use the local LaTeX operational prompt and remember that the book uses `biblatex`/`biber` and `minted`.
