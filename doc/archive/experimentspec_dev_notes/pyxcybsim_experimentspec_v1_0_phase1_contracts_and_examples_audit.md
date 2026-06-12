# V1.0 Phase 1 Audit - `.experimentspec` Contracts and Examples

## 1. Sources inspected

Primary documentation inspected:

- `doc/pyxcybsim_experimentspec_v0_1_to_v0_4_report.md`
- `doc/pyxcybsim_experimentspec_v0_1_to_v0_8_current_report.md`
- `doc/pyxcybsim_experimentspec_v0_8_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_8_phase9_iov_occasion_as_case_design_audit.md`
- `doc/pyxcybsim_experimentspec_v0_8_phase11_lti_iov_bridge_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_phase1_dynamic_pknca_nonmem_export_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_1_phase1_safe_algebraic_expressions_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_1_closure_audit.md`

Tests inspected as implicit contracts:

- `tests/test_experiment_spec_datasets.py`
- `tests/test_experiment_spec_dose_grid.py`
- `tests/test_experiment_spec_dynamic_exports.py`
- `tests/test_experiment_spec_execution.py`
- `tests/test_experiment_spec_expressions.py`
- `tests/test_experiment_spec_iov_execution.py`
- `tests/test_experiment_spec_iov_lti_execution.py`
- `tests/test_experiment_spec_ir.py`
- `tests/test_experiment_spec_lowering.py`
- `tests/test_experiment_spec_metrics.py`
- `tests/test_experiment_spec_model_binding.py`
- `tests/test_experiment_spec_nonlinear_hybrid.py`
- `tests/test_experiment_spec_parser.py`
- `tests/test_experiment_spec_population.py`
- `tests/test_experiment_spec_population_execution.py`
- `tests/test_experiment_spec_population_materialization.py`
- `tests/test_experiment_spec_v0_1_smoke.py`
- `tests/test_experiment_spec_validator.py`

Checked-in example specs inspected:

- all `experiments/experiment_specs/tests/*.experimentspec`

Implementation inspected where contracts were not fully explicit in reports/tests:

- `core/scenarios/experiment_specs/__init__.py`
- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/validator.py`
- `core/scenarios/experiment_specs/model_binding.py`
- `core/scenarios/experiment_specs/lowering.py`
- `core/scenarios/experiment_specs/execution.py`
- `core/scenarios/experiment_specs/cases.py`
- `core/scenarios/experiment_specs/dynamic.py`
- `core/scenarios/experiment_specs/population.py`
- `core/scenarios/experiment_specs/datasets.py`
- `core/scenarios/experiment_specs/metrics.py`
- `core/scenarios/experiment_specs/summaries.py`
- `core/scenarios/experiment_specs/iov.py`
- `core/scenarios/experiment_specs/lti_cases.py`
- `core/scenarios/experiment_specs/expressions.py`

Related tooling and book structure inspected:

- `scripts/modelspec_generate.py`
- `tools/agent/generate_model_from_spec.py`
- `Docsources/main.tex`
- `Docsources/chapters/`

## 2. Final DSL contract overview

The final accepted contract is a declarative experiment layer over existing models and scenario infrastructure:

```text
.experimentspec
  -> parser / typed IR
  -> static validation
  -> model-bound validation
  -> lowering
  -> case materialization
  -> execution
  -> datasets/artifacts
  -> residual error
  -> metrics
  -> summaries
```

By layer:

| Layer | Accepted contract |
|---|---|
| parser / IR | Preserve source declarations as immutable typed declarations. Do not import models, execute simulation, build datasets, sample residuals, sample IOV, or compute metrics. |
| static validation | Check supported source versions, required sections, section syntax, duplicate names, finite numeric declarations, supported enum values, reserved fields, and obvious cross-reference shape. No heavy model import or execution. |
| model-bound validation | Resolve model module/factory lazily and validate declared states, inputs, observables, parameters, dataset variables, metric options, residual targets, IOV parameter targets, and summary sources against the resolved contract. |
| lowering | Emit deterministic lowered descriptors and study/runtime plans. No solver calls, dataset construction, residual RNG draws, IOV RNG draws, summary computation, or external export. |
| case materialization | Materialize base cases from cohorts, arms, grids, population subjects, absolute bolus dose assignments, and metadata. Source IR remains immutable. |
| execution | Dispatch to dynamic nonlinear/hybrid execution, LTI `run_study`, LTI IOV `run_cases` bridge, or `metrics_only` as appropriate. |
| datasets/artifacts | Build long datasets and table artifacts after execution. LTI and dynamic artifacts preserve their separate event semantics. |
| residual error | Post-sampling observation layer on long datasets only. Clean `VALUE` remains unchanged; observed columns are explicit. |
| metrics | Compute declared metrics from built datasets/artifacts or resolved LTI model matrices. Metrics use clean `VALUE`; noisy metric `value_column` remains unsupported. |
| summaries | Summarize already built dataset or metric artifacts only. Do not recompute metrics, rerun models, or call solvers. |
| IOV | Executable occasion-as-case model-parameter IOV only. No segmented execution or state carry-over. |
| dynamic execution | Nonlinear/hybrid execution uses deterministic dynamic runtime objects, named inputs, explicit state jumps, compact regimens only when explicitly mappable, dynamic events as provenance. |
| LTI execution | Non-IOV LTI uses existing study path. LTI IOV uses materialized-case bridge into `run_cases`. |
| population | Reproducible subject materialization using sampling, theta, covariates, random effects, and population parameter expressions. |
| dynamic PKNCA/NONMEM table artifacts | Table-only construction from built dynamic long datasets plus explicit `dynamic_events`. No R/PKNCA execution, NONMEM execution, or file export during `run_experiment_spec`. |
| safe population algebraic expressions | Custom expression AST/parser/interpreter only for existing population parameter expressions, with unit compatibility against target parameters. |

Important source-version finding: the parser/validator currently accept source `VERSION` values `0.1`, `0.1.1`, `0.2`, `0.3`, and `0.4`. Roadmap stages V0.5 through V0.9.1 are accepted feature milestones layered on the `0.4` grammar and runtime, not additional accepted source-version literals.

## 3. Feature/version map

| Roadmap stage | Accepted capabilities | Major guards | Deferred features |
|---|---|---|---|
| V0.1 | Deterministic fixed-dose LTI specs; model/units/time/initial/input options/regimens/study/execution/outputs/datasets; long, dose event, NONMEM, and PKNCA table artifacts for LTI. | LTI-focused; table construction only; multiplicative tag scaling guarded. | Population, metrics, residual error, IOV, summaries, nonlinear/hybrid execution. |
| V0.1.1 | Absolute bolus dose grids via `set dose tag <tag> to <symbol>`. | Bolus-only; replacement not scaling; requires `VERSION: 0.1.1` or later accepted source version. | Infusion dose assignment; multiplicative scaling execution. |
| V0.2 | Covariates, population sampling, theta, random effects, parameter expressions, reproducible LTI population execution, subject metadata. | No external covariate tables; target parameters must resolve. | Residual error, IOV, summaries, nonlinear/hybrid population execution. |
| V0.3 | Declarative metrics: profile metrics, LTI matrix metrics, LTI moment metrics, `metrics_only`. | Matrix metrics LTI-only; moment metrics require explicit artifacts/options; no hidden dose/F/route inference. | Dynamic dose-dependent metrics; safe metric expressions; noisy metrics. |
| V0.4 | Source grammar for `MODEL.kind`; nonlinear/hybrid dynamic runtime; dynamic datasets; dynamic input/state-jump/regimen primitives; dynamic observables/interpolation/profile metrics. | `kind` only with source `VERSION: 0.4`; dynamic inputs and jumps only in `0.4`; no callable user functions; no public `cmt` inference. | Later V0.5-V0.9.1 features are implemented under this source version. |
| V0.5 | Nonlinear/hybrid dynamic population execution using existing population materialization. | Deterministic subject/case expansion; no parallel population materializer. | Residual error, summaries, IOV, dynamic exports at that stage. |
| V0.6 | Compact dynamic bolus/infusion regimens lowered to explicit state jumps/input infusions; `dynamic_events` artifact. | Bolus requires `target_state`; infusion requires `input`; no `cmt`, `ss`, route/F/systemic/depot inference. | Dynamic PKNCA/NONMEM export; dose-dependent dynamic metrics. |
| V0.7 | Dynamic dose-dependent PK metrics: `cl_moments`, `mrt_moments`, `vss_moments`, `vclz_moments`. | Explicit positive dose, reference dose, CLz, reference pairing; no event-dose selection or terminal extrapolation. | Safe algebraic metric options; noisy metrics. |
| V0.8 | Residual error; summaries; executable IOV for nonlinear/hybrid and LTI via occasion-as-case; LTI materialized-case bridge. | Residuals post-sampling only; metrics clean by default; IOV parameter target only; one occasion set per run; no state carry-over. | Replicates, BLQ/censoring, noisy metrics, broader IOV targets, segmented IOV execution. |
| V0.9 | Dynamic PKNCA/NONMEM table artifacts from dynamic long dataset plus explicit dynamic events. | `events = <dynamic_events>` required; dynamic NONMEM requires explicit `target_cmt`; table-only; no file writing or external execution. | `obs_cmt`, executable NONMEM/PKNCA, BLQ/censoring, route/CMT inference. |
| V0.9.1 | Safe algebraic expression parser/AST/interpreter integrated only into population parameter expressions with target-unit validation. | No Python eval/exec/AST frontend; no expressions outside population parameters. | Dataset/metric/summary/residual/IOV/dose/export expressions; full symbolic dimensional algebra. |

## 4. Syntax inventory

Top-level section syntax:

```text
EXPERIMENT: <ExperimentName>
VERSION: 0.1 | 0.1.1 | 0.2 | 0.3 | 0.4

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
RESIDUAL_ERROR:
OCCASIONS:
IOV:
SUMMARIES:
META:
```

Required simulation sections are `MODEL`, `UNITS`, `TIME`, `INITIAL`, `REGIMENS`, `STUDY`, and `EXECUTION`. `EXECUTION mode = metrics_only` requires at least `MODEL`, `UNITS`, `STUDY`, `EXECUTION`, and `METRICS`.

Core syntax:

```text
MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended
kind: linear | nonlinear | hybrid
```

`module` and `factory` are required. `variant` is optional. `kind` is accepted only for source `VERSION: 0.4` and is required for nonlinear/hybrid dispatch.

```text
UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 24 h
dt = 1 h

TIME:
values = [0, 1, 2, 4, 8] h

INITIAL:
Ac = 0 mg
Ap = 0 mg
missing_state_policy = error | zero

INPUT_OPTIONS:
bolus_mode = state_jump | short_infusion
default_bolus_dt = 1e-3 h
```

Regimen syntax supports compact event calls and named event blocks:

```text
REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

REGIMEN inf:
  infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)

REGIMEN dynamic:
  bolus loading:
    target_state = Ac
    time = 0 day
    amount = 10 mg
    tag = load
    ii = 1 day
    addl = 2
  infusion maintain:
    input = u_c
    time = 0 day
    duration = 0.25 day
    amount = 10 mg
    tag = inf
```

For dynamic compact regimens, `bolus` maps to state jumps through explicit `target_state`, and `infusion` maps to named input-channel forcing through explicit `input`. Public `cmt` remains an LTI/dose-event convenience and is not accepted as dynamic semantic inference.

Study syntax:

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

Absolute dose assignments replace the tagged bolus amount. Multiplicative `scale tag <tag> by <symbol>` is distinct and remains non-executable in the accepted subset.

Dynamic input and state-jump syntax:

```text
DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg/day

DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day

DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0.0 day
    duration = 0.25 day
    amount = 10.0 mg

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 10.0 mg
```

Outputs and datasets:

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

DATASETS:
dataset observations:
  kind = long
  id_from_meta = subject_id
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4, 8]
  interp = none | linear
  tol = 1e-9
  include_failed = false
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg
    A_systemic = state_sum:Ac,Ap unit=mg
```

Supported dataset variable extractors are `output:<name>`, `state:<name>`, and `state_sum:<state1>,<state2>`. Dynamic `output:<observable>` requires explicit model observable support; no arbitrary observable expression is inferred.

Dataset artifact syntax:

```text
dataset doses:
  kind = dose_events
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  include_tag = true
  expand_addl = false
  require_exportable_regimen = true
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true

dataset dyn_events:
  kind = dynamic_events
  id_from_meta = subject_id
  meta_cols = [subject_id, cohort, arm, regimen]

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  value_column = VALUE | OBS_VALUE
  target_cmt = {u_c: 1}

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = VALUE | OBS_VALUE
```

For LTI table artifacts, `events`, dynamic `target_cmt`, and `value_column != VALUE` are rejected. For dynamic PKNCA/NONMEM, `events = <dynamic_events>` is explicit and mandatory. Dynamic NONMEM dose rows require complete positive-integer `target_cmt` mapping.

Metrics syntax:

```text
METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h*mg/L

metric cl_matrix:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L/h

metric cl_dyn:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose = 10 mg
  group_by = [CASE_IDX, ID]
  unit = L/day
```

Supported metric kinds are `auc`, `aumc`, `cmax`, `tmax`, `clast`, `vss_matrix`, `vz_terminal_matrix`, `cl_matrix`, `clz_matrix`, `mrt_matrix`, `cl_moments`, `vss_moments`, `mrt_moments`, and `vclz_moments`.

Residual error, occasions, IOV, summaries:

```text
RESIDUAL_ERROR:
error cp_err:
  applies_to = dataset observations variable Cp
  kind = none | additive | proportional | combined | lognormal
  sigma_add = 0.05 mg/L
  sigma_prop = 0.10
  sigma_log = 0.15
  seed = 12345

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 7) day
    occ2 = [7, 14) day

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222

SUMMARIES:
summary cp_by_time:
  source = dataset observations
  variable = Cp
  value_column = VALUE
  group_by = [TIME, arm]
  statistics = [n, mean, sd, median, p05, p95]

summary auc_summary:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n, mean]
```

Population syntax and safe population expressions:

```text
COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
sampling:
  n = 5
  seed = 12345

theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

covariates:
  WT ~ Normal(mean = 70 kg, sd = 5 kg)
  AGE = 50 year

random_effects:
  eta_CL, eta_Vc ~ MVNormal(
    mean = [0, 0],
    covariance = [[0.04, 0.01], [0.01, 0.09]]
  )

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
  Vc = Vc_pop * (WT / 70 kg)^1.0 * exp(eta_Vc)
```

Population distributions accepted by the IR include `Normal`, `LogNormal`, `Uniform`, `Categorical`, and `MVNormal`. Safe expression syntax includes numbers, compact quantities, symbols, parentheses, unary `+/-`, binary `+`, `-`, `*`, `/`, `**`, legacy population `^`, and calls to `exp`, `log`, `sqrt`, `min`, `max`, and `clip`.

## 5. Existing documentation status

Documentation coverage is good as a development trail but not ready as user-facing V1.0 documentation.

Current strengths:

- V0.8, V0.9, and V0.9.1 closure audits clearly state final non-goals and execution ordering.
- The V0.1-to-V0.8 report captures early syntax and design rationale.
- The reports consistently preserve important scientific boundaries: no hidden dose/F/route/CMT inference, clean `VALUE`, table-only exports, and layer separation.

Stale or potentially confusing areas:

- `pyxcybsim_experimentspec_v0_1_to_v0_8_current_report.md` says executable IOV and summaries were pending; later closure audits supersede that.
- Later feature milestones are called V0.5 through V0.9.1, but source `VERSION` literals still stop at `0.4`.
- Some reports discuss deferred safe metric expressions, but the implemented V0.9.1 expression scope is population parameters only.
- Documentation reports are audit/handoff artifacts, not a compact grammar reference.

Recommended V1.0 documentation stance:

- Treat closure audits plus tests as source-of-truth for final contracts.
- In the book, document source `VERSION` literals separately from roadmap milestones.
- Avoid copying API-level dataclass or implementation detail into the book; link the conceptual pipeline to runnable tutorial examples.

## 6. Existing example inventory

| File | Model kind | Execution mode | Features covered | Tutorial suitability | Recommended action | Test-only/deprecated notes |
|---|---|---|---|---|---|---|
| `two_comp_depot_v0_1_smoke.experimentspec` | LTI | simulation via `run_study` | Fixed bolus regimens, outputs, long dataset, state/output/state_sum extractors | High | Migrate/trim into `01_lti_fixed_dose.experimentspec` | Uses four arms; can be simplified for tutorial. |
| `two_comp_depot_v0_1_1_absolute_dose_grid.experimentspec` | LTI | simulation via `run_study` | Absolute bolus dose grid, dose-event artifact | High | Merge into LTI fixed-dose or population/IOV example if compact | Good canonical dose-grid syntax. |
| `two_comp_depot_v0_2_population.experimentspec` | LTI | population simulation | Covariates, population sampling, MVNormal random effects, parameter expressions | Medium-high | Rewrite as simpler population tutorial section | Good coverage but should add summaries/IOV in final golden set rather than stand alone. |
| `two_comp_depot_v0_3_dataset_metrics.experimentspec` | LTI | simulation | Long dataset plus profile metrics | High | Migrate into LTI baseline or dynamic baseline depending chapter flow | Compact and readable. |
| `two_comp_depot_v0_3_matrix_metrics.experimentspec` | LTI | simulation | Matrix metrics with model source | Medium | Merge into LTI fixed-dose example as optional metrics block | Matrix metrics are important but too many metrics for first tutorial. |
| `two_comp_depot_v0_3_matrix_only_metrics.experimentspec` | LTI | `metrics_only` | Matrix-only metrics, no TIME/INITIAL/REGIMENS | Medium | Keep as a focused golden or appendix snippet only | Useful to explain `metrics_only`, but not first tutorial. |
| `two_comp_depot_v0_3_moment_metrics.experimentspec` | LTI | simulation | Dose event artifact, CL/Vss moments | Medium | Fold into metrics/export tutorial if size allows | Needs careful route/dose interpretation explanation. |
| `two_comp_depot_v0_3_vclz_moments.experimentspec` | LTI | simulation | IV/EV pairing, matrix metric dependencies, `vclz_moments` | Low-medium | Rewrite or discard for tutorial | Too specialized and option-heavy for golden examples. |
| `simple_tmdd_nonlinear_v0_4_execution.experimentspec` | nonlinear | dynamic simulation | Zero-input nonlinear execution | Medium | Rewrite as dynamic nonlinear baseline | Minimal but scientifically sparse; needs outputs/datasets. |
| `simple_tmdd_nonlinear_v0_4_dataset.experimentspec` | nonlinear | dynamic simulation | Dynamic long state dataset | High | Migrate into dynamic nonlinear baseline | Good small nonlinear example. |
| `straube_hybrid_v0_4_declaration.experimentspec` | hybrid | dynamic declaration/lowering | Hybrid kind, explicit dynamic bolus block | Medium | Use only if a hybrid-specific tutorial is needed | More model-specific and units are less approachable. |
| `straube_hybrid_v0_4_execution.experimentspec` | hybrid | dynamic simulation | Hybrid execution without regimen events | Low-medium | Discard or keep test-only | Primarily a smoke test. |
| `straube_hybrid_v0_4_dataset.experimentspec` | hybrid | dynamic simulation | Hybrid dynamic long dataset | Medium | Rewrite only if final set needs hybrid representation | Useful but less compact than SimpleTMDD. |

No checked-in example currently covers V0.8 residual/summaries/executable IOV, V0.9 dynamic exports, or V0.9.1 safe expression closure as a standalone `.experimentspec` file.

## 7. Test-derived example candidates

| Test source | Candidate | Contract covered | Suitability | Simplification needed |
|---|---|---|---|---|
| `tests/test_experiment_spec_iov_execution.py::_simple_tmdd_iov_spec` | `SimpleTMDDIOV` | Dynamic nonlinear IOV, residual coexistence, summaries, population option | High | Split into one readable dynamic population/residual/summary example; avoid too many toggles. |
| `tests/test_experiment_spec_iov_lti_execution.py::_lti_iov_spec` | `LTIIOV` | LTI IOV bridge, residual, summaries, metrics, dose grid/population variants | High | Produce one stable LTI population/IOV/summary example, not all parametric variants. |
| `tests/test_experiment_spec_dynamic_exports.py::_dynamic_export_base` plus export tests | Dynamic PKNCA/NONMEM export | Dynamic infusion, `dynamic_events`, PKNCA/NONMEM artifacts, `target_cmt`, `OBS_VALUE` policy | High | Collapse to one clean table-only export tutorial with one PKNCA and one NONMEM artifact. |
| `tests/test_experiment_spec_population_materialization.py::MATERIALIZATION_SPEC` | Population materialization | Safe population expressions, units, covariates, MVNormal, target conversion | High | Reduce to two parameters and a small `n`; keep expression with quantity literals. |
| `tests/test_experiment_spec_expressions.py` | Expression snippets | AST parser/interpreter safe subset | Medium | Use as documentation snippets, not full experiment. |
| `tests/test_experiment_spec_nonlinear_hybrid.py::_simple_tmdd_population_dataset_spec` | Dynamic population dataset | Nonlinear dynamic population plus dataset metadata | High | Combine with residual/summary or expression example. |
| `tests/test_experiment_spec_nonlinear_hybrid.py` dynamic input/state-jump tests | Dynamic input/jump snippets | Constant, piecewise, infusion, state jumps, interpolation barriers | Medium-high | Use one representative dynamic input plus one state jump; avoid exhaustive edge cases. |
| `tests/test_experiment_spec_datasets.py::AdvancedDatasetArtifacts` | LTI table artifacts | `dose_events`, `nonmem_events`, `pknca_tables` from LTI dose events | Medium | Useful if final docs distinguish LTI export tables from dynamic export tables. |
| `tests/test_experiment_spec_execution.py` residual and summary tests | Residual and summary blocks | Clean/observed policy and summary artifacts | High | Promote into dynamic population residual summary example. |

## 8. Proposed golden examples for `experiments/tutorial`

Recommended compact final set:

| File | Purpose | Features demonstrated | Model | Expected outputs/artifacts | `.py` generation | `.ipynb` generation | Book section |
|---|---|---|---|---|---|---|---|
| `01_lti_fixed_dose.experimentspec` | First runnable LTI experiment | `MODEL`, `UNITS`, `TIME`, `INITIAL`, fixed regimens, `STUDY`, `OUTPUTS`, long dataset, profile metrics | `core.models_py.models.two_comp_depot`, extended | outcomes, `observations`, `auc/cmax/tmax` metrics | Required | Required | Getting started; LTI baseline |
| `02_lti_population_iov_summary.experimentspec` | Rich LTI accepted semantics in one compact case | Population, covariates, safe parameter expressions, optional dose grid, executable IOV, residual error, summaries | `two_comp_depot`, extended | expanded outcomes, clean/observed dataset, metric artifacts, summary artifacts | Required | Required | Population, IOV, summaries |
| `03_dynamic_nonlinear_baseline.experimentspec` | Minimal nonlinear dynamic run | `kind: nonlinear`, dynamic runtime, explicit state dataset, optional observable, interpolation | `simple_tmdd_hybrid`, nonlinear | dynamic outcomes, long dataset | Required | Required | Nonlinear/hybrid dynamic execution |
| `04_dynamic_regimen_population_residual_summary.experimentspec` | Dynamic population and observation layer | Explicit dynamic bolus/infusion or compact dynamic regimen, population, residual error, summary | `simple_tmdd_hybrid`, nonlinear | dynamic outcomes, long dataset with `OBS_VALUE`, summaries | Required | Required | Dynamic population and observation model |
| `05_dynamic_exports_pknca_nonmem.experimentspec` | Table-only dynamic export semantics | dynamic infusion, `dynamic_events`, PKNCA table, NONMEM event table, `target_cmt`, `value_column` | `simple_tmdd_hybrid`, nonlinear | `dynamic_events`, `pknca` tables, `nonmem` events table; no files written | Required | Required | Export-ready table artifacts |
| `06_safe_population_expressions.experimentspec` | Focused expression grammar and units | population theta/covariates/random effects/parameters using compact quantities, `^`, allowed functions, target unit conversion | `two_comp_depot`, extended | materialized cases, outcomes, datasets showing subject metadata | Required | Optional but useful | Safe expressions and unit validation |

Adjustment from the candidate structure: keep both an LTI population/IOV example and a dynamic population/residual/summary example, because LTI and dynamic execution use different bridges. Keep safe expressions as a short standalone example if `02` would otherwise become too dense.

All generated `.py` files should call `run_experiment_spec_file(...)`; all notebooks should remain tutorial scaffolds, not new sources of truth.

## 9. `.experimentspec -> .py` generator requirements

Do not implement in V1.0 phase 1. Proposed contract:

- Input: one `.experimentspec` path.
- Output: colocated `.py` by default, e.g. `experiments/tutorial/example.experimentspec -> experiments/tutorial/example.py`.
- Generated Python is a reproducible runner/wrapper, not a lowered reimplementation.
- It should resolve the repository root and spec path robustly from `__file__`.
- It should ensure the repo root is on `sys.path` only when needed for direct script execution.
- It should call `run_experiment_spec_file(spec_path)`.
- It should expose the returned `ExperimentRunResult`, preferably through a `run()` function and a module-level `result` only under `__main__` or an explicit pattern agreed later.
- It should print a concise summary of available result sections: `outcomes`, `datasets`, `dataset_artifacts`, `metrics`, `metric_artifacts`, and `summary_artifacts`.
- It should not write datasets, tables, notebooks, CSV files, or figures unless a future explicit CLI option is added.
- It should not duplicate parser, lowering, execution, dataset, metric, or summary logic.
- It may later accept CLI flags such as `--validate true|false`, `--summary`, `--write-artifacts`, or `--output-dir`, but the first version should stay execution-only.

Recommended public script name:

```text
scripts/experimentspec_generate.py
```

Justification: the existing public model-spec CLI is `scripts/modelspec_generate.py`. A parallel `experimentspec_generate.py` is discoverable and consistent. The alternative `scripts/generate_experiment_from_spec.py` resembles the agent wrapper `tools/agent/generate_model_from_spec.py`, but the generated artifact is a runner script, not an experiment implementation, so the shorter public CLI name is clearer. If an agent-only helper is later useful, it can live under `tools/agent/generate_experiment_from_spec.py`.

## 10. `.py -> .ipynb` postprocess requirements

Do not implement in V1.0 phase 1. The preferred pipeline is feasible:

```text
.experimentspec -> .py -> .ipynb
```

The notebook should be an editable tutorial scaffold, not source of truth. Proposed notebook structure:

1. Title and purpose markdown.
2. Display the source `.experimentspec`.
3. Run the generated `.py` or import/call its `run()` function.
4. Inspect the `ExperimentRunResult`.
5. Display datasets and dataset artifacts.
6. Display metrics and summary artifacts when present.
7. Include small extension cells for user exploration.

Recommended implementation shape:

```text
A) a separate script
```

A separate script should be preferred over an optional flag on the `.experimentspec -> .py` generator. Reasons:

- script generation and notebook scaffolding have different dependencies and validation workflows;
- notebooks require `nbformat` and render/execute QA, while `.py` generation can remain lightweight;
- separation prevents notebooks from becoming the hidden source of truth;
- future notebook templates can evolve without changing the runner generation contract.

Potential name:

```text
scripts/experimentspec_notebook_from_py.py
```

or, if colocated with broader tutorial tooling later:

```text
scripts/tutorial_notebook_from_experiment.py
```

## 11. Book chapter integration plan

Current book chapters in `Docsources/chapters/` end at:

```text
09_r_integration.tex
10_modelica_integration.tex
```

Recommended new chapter:

```text
Docsources/chapters/11_experimentspec_dsl.tex
```

Recommended title:

```text
Declarative Experiment Specifications
```

Recommended placement: after `10_modelica_integration` in `Docsources/main.tex`, because the chapter ties together models, simulation engines, studies, dosing/datasets, metrics, and exports.

Major sections:

1. Purpose and pipeline of `.experimentspec`
2. Source version literals vs roadmap milestones
3. Minimal LTI example
4. Study design: cohorts, arms, grids, and absolute dose assignment
5. Datasets and table artifacts
6. Metrics
7. Dynamic nonlinear/hybrid execution
8. Population, residual error, summaries, and IOV
9. Dynamic PKNCA/NONMEM table artifacts
10. Safe population expressions
11. Generated Python runners and notebook scaffolds
12. Unsupported semantics and guardrails

Golden examples should be referenced inline, one per major concept, with code excerpts kept short. The chapter should avoid duplicating API-level dataclass documentation and should not reproduce large implementation-specific tables from `core/scenarios/experiment_specs/`. API specifics should remain in docstrings/tests or a future reference appendix.

## 12. Gaps and risks

Gaps:

- No standalone golden `.experimentspec` examples exist for V0.8, V0.9, or V0.9.1.
- Existing docs do not yet provide a single final grammar/syntax inventory.
- Test embedded specs are stronger than documentation for IOV, dynamic exports, residual/summary interaction, and safe expressions.
- The distinction between source `VERSION: 0.4` and later roadmap stage names is undocumented and likely to confuse users.
- Safe expressions are implemented for population parameter expressions only; older reports mention possible metric expression uses that remain unsupported.
- Dynamic export tutorial coverage is absent outside tests.

Risks:

- Documenting V0.5-V0.9.1 as source `VERSION` literals would be wrong.
- Golden examples can become too large if population, IOV, residual error, summaries, exports, and metrics are forced into one file.
- Notebook generation could accidentally become the maintained source of truth unless the `.experimentspec` and generated `.py` remain canonical.
- Deleting `experiments/experiment_specs/tests/` too early would remove useful regression examples before tutorial replacements exist.
- Dynamic NONMEM `CMT = 0` for observations is table-only and must not be presented as an executable NONMEM model contract.
- Public route/F/bioavailability/systemic-dose/CMT inference remains unsupported; tutorials must not imply it.
- Metrics still consume clean `VALUE`; examples using `OBS_VALUE` must limit it to summaries or dynamic export tables where accepted.

No severe implementation inconsistency requiring code changes was found during this audit. The main inconsistency is documentation staleness in older reports relative to closure audits and tests.

## 13. Recommended V1.0 phase 2

Recommended next phase:

1. Freeze the final golden example list.
2. Create `experiments/tutorial/` examples only, with no `experiments/tutorial/experiment_specs/` subfolder.
3. Promote or rewrite test-derived specs into compact tutorial specs.
4. Implement `scripts/experimentspec_generate.py` as a runner generator only.
5. Generate colocated `.py` wrappers for each tutorial spec.
6. Implement a separate notebook postprocess only after the `.py` contract is stable.
7. Add the book chapter after examples and generated runners exist, so the documentation references real artifacts.
8. Keep old `experiments/experiment_specs/tests/` examples until the new tutorial examples and tests cover their contracts.

