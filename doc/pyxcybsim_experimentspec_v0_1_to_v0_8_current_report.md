# PyxCybSim `.experimentspec` Development Report — v0.1 to v0.8 Current State

**Purpose.** This report updates the earlier self-contained PyxCybSim `.experimentspec`
development report, originally closed at v0.4 phase 5. It summarizes the accepted
contracts, scientific boundaries, technical debt, and continuation roadmap after the
subsequent development sequence through **v0.8 phase 6 design audit**.

**Intended use.** This document is meant as a handoff artifact for continuing work in a
new thread or with an implementation agent. It should be treated as a status report,
not as executable source. The repository files and tests remain the authoritative source
for implementation details.

**Status basis.** The status below is based on the accepted phase reports and validation
summaries from the development session. Where work is described as accepted, it means the
agent reported focused tests, broader experiment-spec regressions, Ruff checks where
applicable, and `git diff --check` as passing for the corresponding phase.

---

## 1. Architectural baseline

The `.experimentspec` layer remains the scenario / experiment specification layer. It must
not duplicate the scientific model layer, simulation engines, dataset exporters, metrics
implementations, or generated model modules.

The intended pipeline is still:

```text
.experimentspec
→ parser / IR
→ static validation
→ model-bound validation
→ lowering
→ case materialization
→ execution, if supported
→ datasets/artifacts, if supported
→ metrics, if supported
→ summaries, if supported
```

The accepted boundaries are:

```text
Parser / IR:
  declarative structure only;
  no simulation;
  no model execution;
  no dataset construction;
  no metric computation;
  no residual-error sampling;
  no IOV sampling.

Static validator:
  syntax, versions, declarations, required options, reserved names;
  no heavy model imports;
  no runtime execution;
  no dataset construction.

Model-bound validator:
  lazy model import/factory resolution;
  validation against resolved model contract metadata;
  validation of dataset, variable, metric, residual-error, IOV, and summary references where supported;
  no simulation.

Lowering:
  deterministic immutable descriptors;
  no solver calls;
  no dataset/metric/summary construction;
  no residual-error RNG objects or sampled epsilons;
  no IOV RNG objects or sampled eta values.

Execution:
  dispatches according to model kind and execution mode;
  uses existing runtime APIs;
  does not mutate source IR;
  nonlinear/hybrid dynamic runtime conversion remains isolated in the dynamic execution layer.

Datasets/artifacts:
  built after execution from outcome objects;
  linear/LTI and dynamic outcome paths remain separated where semantics differ.

Metrics:
  declarative;
  executed only where explicitly supported;
  linear/LTI, dynamic profile, dynamic PK moments, matrix-only, and moment semantics remain separated.

Residual error:
  post-sampling observation layer over long datasets;
  never mutates clean simulation trajectories or clean VALUE.

IOV:
  currently declarative/inert only;
  executable IOV is deferred until segmented execution or occasion-as-case semantics are accepted.

Summaries:
  design accepted; implementation still pending.
```

---

## 2. Stable pre-v0.4 foundation

### 2.1 v0.1 — deterministic LTI experiments

Implemented support:

```text
VERSION: 0.1
```

Core capabilities:

- deterministic fixed-dose LTI experiments;
- `MODEL`, `UNITS`, `TIME`, `INITIAL`, `INPUT_OPTIONS`, `REGIMENS`, `STUDY`, `EXECUTION`, `DATASETS`;
- execution through the existing `run_study(...)` backend;
- synthetic-root support for multi-root study lowering;
- long-form dataset construction;
- advanced LTI dataset/artifact table support:
  - `long`;
  - `dose_events`;
  - `nonmem_events`;
  - `pknca_tables`.

Key boundary:

- v0.1 is LTI-focused.
- It does not define nonlinear/hybrid execution.
- It does not define population, declarative metrics, residual error, IOV, or summaries.

Technical debt / limitations:

- Advanced dataset artifacts are table construction only; no external PKNCA/R/NONMEM execution.
- `state_total` remains intentionally unsupported where ambiguous.
- Multiplicative `scale tag ... by ...` remains guarded unless explicitly executable in a later path.

---

### 2.2 v0.1.1 — absolute-dose grids

Implemented support:

```text
VERSION: 0.1.1
```

Core capability:

```text
grid dose:
  D = [30, 100] mg

arm IV:
  regimen = iv
  set dose tag iv to D
```

Accepted contract:

- `set dose tag <tag> to <symbol>` is an **absolute assignment**, not multiplicative scaling.
- It is bolus-only.
- It materializes concrete native arms/regimens before execution.
- The base dose is replaced, not multiplied.
- v0.1 fixed-dose specs remain unchanged.

Remaining limitations:

- Only bolus absolute-dose assignment is supported.
- Infusion dose assignment is not included.
- Multiplicative `scale tag ... by ...` remains distinct and guarded in the executable subset.

---

### 2.3 v0.2 — covariates, populations, and reproducible population execution

Implemented support:

```text
VERSION: 0.2
```

Core capabilities:

- `COVARIATES`;
- `POPULATION`;
- scalar distributions;
- `MVNormal`;
- safe expression evaluation for population materialization;
- reproducible population materialization;
- end-to-end LTI population execution through the existing `run_study(...)` backend;
- subject metadata in datasets.

Accepted contract:

```text
COVARIATES / POPULATION
→ static validation
→ model-bound population target validation
→ materialize_population(...)
→ subject-level overrides and metadata
→ subjects(...) / MonteCarlo path
→ run_study(...)
```

Population materialization contract:

```text
PopulationMaterialization:
  subjects:
    subject_id
    covariates
    random_effects
    parameter_overrides
    metadata
```

Metadata convention:

```text
subject_id
population_seed
covariate.<name>
eta.<name>
```

Technical debt / limitations after v0.2:

- External covariate tables are not implemented.
- Residual error was not implemented until v0.8.
- IOV remained unimplemented until inert declarations in v0.8.
- Population summary metrics were not implemented.
- Nonlinear/hybrid population execution was deferred until v0.5.

---

## 3. v0.3 — declarative metrics for LTI and profile datasets

v0.3 introduced the `METRICS:` block and executable metric families under strict scientific boundaries.

### 3.1 Metrics IR/parser/static validation

Added public/declarative concepts:

```text
MetricKind
MetricSourceKind
MetricSourceDecl
MetricDecl
LoweredMetricSpec
ExperimentSpec.metrics
LoweredExperiment.metric_specs
```

Supported metric declarations at the v0.3 design level:

```text
dataset/profile:
  auc
  aumc
  cmax
  tmax
  clast

matrix/LTI:
  vss_matrix
  vz_terminal_matrix
  cl_matrix
  clz_matrix
  mrt_matrix

moment/profile:
  cl_moments
  vss_moments
  vclz_moments
```

### 3.2 Model-/dataset-bound metric validation

Added validation against:

- declared datasets;
- declared dataset variables;
- dataset artifacts;
- resolved model contract metadata;
- observable, input, and state names where available.

Important limitation retained:

- `ResolvedModelContract` represents the selected experiment variant, not a full multi-variant contract.
- True multi-variant validation remains a future improvement.

### 3.3 Dataset/profile metrics

Executable metrics:

```text
auc
aumc
cmax
tmax
clast
```

Definitions:

- `auc`: linear trapezoid over observed/sampled grid; no extrapolation.
- `aumc`: linear trapezoid of `t * y(t)`; no extrapolation.
- `cmax`: maximum finite observed value.
- `tmax`: earliest time at maximum value.
- `clast`: last finite observed value by time.

Required long-dataset schema:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
...
```

### 3.4 Matrix/LTI metrics and `metrics_only`

Executable matrix metrics:

```text
vss_matrix
cl_matrix
clz_matrix
vz_terminal_matrix
mrt_matrix
```

Accepted boundary:

- only `engine = lin`;
- only `LinModel`;
- only accessible K/B matrices;
- no matrix metrics on nonlinear/hybrid models;
- `metrics_only` remains LTI-only and matrix-only.

### 3.5 LTI moment metrics

Implemented:

```text
cl_moments
vss_moments
restricted vclz_moments
```

Important policies:

- `cl_moments` and `vss_moments` use built profiles plus explicit dose-event artifacts.
- `vss_moments` requires IV/systemic declaration.
- `vclz_moments` requires explicit IV/EV profiles, explicit pairing, and explicit CLz source.
- No silent bioavailability correction.
- No depot/effective-dose inference.

Technical debt carried forward:

- Declaration-order metric dependencies are used; no graph scheduler/topological sort.
- Safe algebraic expressions for metric options are deferred to v0.9.1.
- Dynamic equivalents were implemented later in v0.7 under stricter explicit-dose policies.

---

## 4. v0.4 — nonlinear and hybrid/split dynamic experiments

### 4.1 Phase 1 — model kind declarations and validation

Implemented:

```text
VERSION: 0.4
MODEL.kind = linear | nonlinear | hybrid
```

Accepted terminology:

```text
hybrid = HybridLinNLModel split dynamics
dA/dt = K A + B u(t) + g(A,t,u)
```

It does **not** mean:

```text
event-driven hybrid automata
discrete mode switching
Modelica-style hybrid events
```

### 4.2 Phase 2 — dynamic runtime lowering contract

Implemented:

```text
LoweredDynamicRuntimeSpec
LoweredExperiment.dynamic_runtime
```

Contract:

- stores ordered states, inputs, observables where available, parameters, time contract, initial states, input policy, and execution metadata;
- stores no solver object, forcing callable, manager, datasets, metrics, runtime result, or generated outputs.

### 4.3 Phase 3 — restricted nonlinear execution

Implemented deterministic zero-input nonlinear execution:

```text
MODEL.kind = nonlinear
EXECUTION.mode = simulation
```

Initial subset:

```text
deterministic TIME
complete INITIAL
deterministic case overrides
zero input vector
no population execution
no dose/input events
no datasets initially
no metrics
```

Added:

```text
DynamicRunOutcome
execute_dynamic_experiment(...)
```

### 4.4 Phase 4 — HybridLinNLModel split execution

Implemented controlled execution for:

```text
MODEL.kind = hybrid
```

Runtime dispatch:

```text
ModelKind.NONLINEAR → SimulationManagerNL
ModelKind.HYBRID    → SimulationManagerSplit
```

### 4.5 Phase 5 — basic dynamic long datasets

Implemented:

```text
DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg
```

Supported at this stage:

```text
kind = long
state:<state_name>
```

Rejected at this stage:

```text
output:<observable>
state_sum
state_total
dose_events
nonmem_events
pknca_tables
dynamic metrics
```

---

## 5. v0.4 continuation — dynamic inputs, observables, interpolation, and metrics

After v0.4 closure, dynamic functionality was extended through phases 6–9.

### 5.1 Phase 6A/6B — deterministic dynamic inputs

Implemented `DYNAMIC_INPUT`:

```text
DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg/day
```

and:

```text
DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
```

Contract:

- missing `DYNAMIC_INPUT` lowers to explicit zero-input descriptor;
- `constant` requires complete named model input coverage;
- `piecewise_constant` uses left-hold semantics;
- callables are created only in `dynamic.py`, not in IR/lowering;
- dynamic inputs are mathematical model inputs, not automatic PK doses.

### 5.2 Phase 6C — finite infusion to named input

Implemented:

```text
DYNAMIC_INPUT:
kind = infusion
events:
  infusion inf1:
    input = u_c
    start = 0.0 day
    duration = 0.25 day
    amount = 10.0 mg
```

or rate-based:

```text
DYNAMIC_INPUT:
kind = infusion
events:
  infusion inf1:
    input = u_c
    start = 0.0 day
    duration = 0.25 day
    rate = 40.0 mg/day
```

Contract:

- explicit named input mapping only;
- no `cmt`, route, central-state, or PK inference;
- active interval `[start, end)`;
- overlaps sum per input channel;
- start/end boundaries on declared `TIME` grid in the accepted phase.

### 5.3 Phase 6D — explicit dynamic state jumps

Implemented:

```text
DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 10.0 mg
```

Contract:

- explicit `target_state`;
- non-negative amount;
- jump at `t = 0` affects reported initial state;
- grid-knot jumps affect that knot and later;
- no `cmt`, route, or central default.

### 5.4 Phase 6 closure

Accepted contract:

```text
zero input
constant input
piecewise-constant input
infusion to named input
state jump to named state
```

All remained deterministic, explicit, and non-inferential.

### 5.5 Phase 7 — dynamic observable extraction

Implemented dynamic datasets with:

```text
output:<observable>
```

only when the resolved nonlinear/hybrid model explicitly exposes the observable and a safe evaluator or precomputed trajectory.

Strict boundaries:

- no `Cp = Ac / Vc` inference;
- no fallback from output names to state names;
- no arbitrary observable expressions;
- dataset layer consumes `DynamicRunOutcome.outputs` and does not import/build models.

### 5.6 Phase 8 — dynamic interpolation policy

Implemented dynamic dataset sampling with:

```text
sample_times = [...]
interp = linear
```

Accepted policy:

- no interpolation by default;
- `interp = none` means exact/subset only;
- `interp = linear` permits off-grid in-range sampling;
- no extrapolation;
- `interp = zoh` rejected;
- observables are not re-evaluated off-grid;
- state-jump discontinuities are true barriers;
- input/infusion boundaries are not state discontinuity barriers.

### 5.7 Phase 9 — dynamic dataset/profile metrics

Implemented dynamic profile metrics for nonlinear/hybrid experiments:

```text
auc
aumc
cmax
tmax
clast
```

Contract:

- computed from already built long datasets;
- no hidden resampling;
- no hidden interpolation;
- no direct `DynamicRunOutcome` access;
- no dose-dependent PK metrics at this stage.

---

## 6. v0.5 — nonlinear/hybrid dynamic population execution

### 6.1 Phase 1 — dynamic population execution

Implemented nonlinear/hybrid dynamic population execution by reusing the v0.2 population materialization boundary.

Contract:

```text
COVARIATES / POPULATION
→ existing materialize_population(...)
→ study_api.subjects(...)
→ materialize_experiment_cases(...)
→ dynamic execution per subject/case
```

Accepted behavior:

- no parallel population materializer;
- each subject becomes deterministic dynamic execution case;
- stable `CASE_IDX`;
- subject-level overrides reach nonlinear/hybrid build/execution path;
- metadata propagates to outcomes, datasets, and metrics;
- same seed reproduces subjects/datasets/metrics;
- different seed changes stochastic draws when distributions are present.

Dynamic features per subject:

```text
zero input
constant / piecewise input
infusion
state jumps
explicit observables
interpolation
profile metrics
```

Preserved guards:

```text
residual error (until v0.8)
IOV
population summaries
compact dose/regimen execution (until v0.6)
public cmt
route/F inference
dose-dependent metrics (until v0.7)
PKNCA/NONMEM
```

### 6.2 V0.5 closure

Accepted with no blocking issues.

---

## 7. v0.6 — compact nonlinear/hybrid regimen semantics and dynamic event artifacts

### 7.1 Phase 1 — regimen design audit

Defined mapping from compact dynamic `REGIMENS` to accepted dynamic primitives:

```text
bolus    → DYNAMIC_STATE_JUMPS / named state jump
infusion → DYNAMIC_INPUT.infusion / named input-channel forcing
```

Conservative policies:

- public `cmt` rejected;
- `ss` rejected;
- no route/bioavailability/systemic-dose/depot inference;
- repeated `ii/addl` allowed only as finite deterministic expansion.

### 7.2 Phase 2 — regimen to named primitive lowering

Implemented compact nonlinear/hybrid `REGIMENS` execution only when explicitly mappable.

Accepted syntax:

```text
REGIMENS:
REGIMEN bolus_reg:
  bolus dose1:
    target_state = Ac
    time = 0.0 day
    amount = 10.0 mg
    tag = loading

REGIMEN inf_reg:
  infusion inf1:
    input = u_c
    time = 0.0 day
    duration = 0.25 day
    amount = 10.0 mg
    tag = infusion

REGIMEN repeat_reg:
  bolus dose1:
    target_state = Ac
    time = 0.0 day
    amount = 10.0 mg
    ii = 1.0 day
    addl = 2
```

Contract:

- bolus requires `target_state`;
- infusion requires `input`;
- amount+duration derives rate;
- rate+duration preserves rate and derives amount for provenance;
- `ii/addl` expands deterministically during lowering;
- provenance preserves source regimen, event name, tag, source order, repeat index;
- population schedules are shared across subjects.

### 7.3 Phase 3 — dynamic event artifacts

Implemented:

```text
DATASETS:
dataset events:
  kind = dynamic_events
  id_from_meta = subject_id
  meta_cols = [subject_id, population_seed, covariate.WT]
```

Artifact output:

```text
result.dataset_artifacts[name].tables["dynamic_events"]
```

It is not included in `result.datasets`.

Required columns include:

```text
CASE_IDX
ID
EVENT_IDX
EVENT_KIND
TIME
TIME_UNIT
TARGET_KIND
TARGET
AMOUNT
AMOUNT_UNIT
RATE
RATE_UNIT
DURATION
DURATION_UNIT
END_TIME
TAG
SOURCE
SOURCE_REGIMEN
SOURCE_EVENT
SOURCE_ORDER
REPEAT_INDEX
+ requested meta_cols
```

Contract:

- one row per expanded event per materialized case;
- explicit dynamic primitives report `SOURCE = dynamic_state_jump` or `dynamic_input_infusion`;
- compact regimen events report `SOURCE = regimen`;
- repeated events produce one row per expanded occurrence;
- population execution replicates shared events per subject/case;
- `dynamic_events` is traceability/provenance, not automatic dose reference.

### 7.4 V0.6 closure

Accepted final contract:

- compact nonlinear/hybrid `REGIMENS` are accepted only with explicit mappings;
- `dynamic_events` provides deterministic expanded event traceability;
- no `cmt`, `ss`, route/F/systemic/depot inference;
- no NONMEM/PKNCA dynamic export;
- no dose-dependent metrics in v0.6.

---

## 8. v0.6.1 — PK semantics audit

Accepted PK semantics before dose-dependent dynamic metrics.

Key conclusions:

- V0.6 event amounts are explicit state-jump amounts or input-channel infusion amounts/rates.
- V0.6 does **not** represent systemic dose, apparent dose, bioavailable dose, depot-effective dose, or route-transformed dose.
- Public `cmt` remains rejected.
- Route may be metadata/provenance only.
- Parameter names such as `F`, `F_route`, or `bioavailability` must not be interpreted automatically.
- `dynamic_events` is not an automatic dose reference.
- Metrics requiring dose must require explicit dose options.
- `ss` remains rejected.

---

## 9. v0.7 — dynamic dose-dependent PK metrics

### 9.1 Phase 1 — dynamic CL/Vss/MRT moments with explicit dose

Implemented for nonlinear/hybrid dynamic execution:

```text
cl_moments
mrt_moments
vss_moments
```

Accepted syntax:

```text
METRICS:
metric cl_cp:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose = 10.0 mg
  group_by = [CASE_IDX, ID]
  unit = L/day
```

Formulas:

```text
AUC  = linear trapezoid of VALUE over TIME
AUMC = linear trapezoid of TIME * VALUE over TIME
CL   = dose / AUC
MRT  = AUMC / AUC
Vss  = CL * MRT
```

Strict contract:

- explicit positive unit-bearing `dose`;
- built long dataset rows only;
- no automatic dose from `dynamic_events`;
- no route/F/systemic/depot inference;
- no terminal extrapolation.

### 9.2 Phase 2 — dynamic `vclz_moments`

Implemented:

```text
vclz_moments
```

Accepted syntax shape:

```text
METRICS:
metric vz_ac:
  kind = vclz_moments
  source = dataset ev_profiles
  variable = Ac
  reference_source = dataset iv_profiles
  reference_variable = Ac
  dose = 10 mg
  reference_dose = 10 mg
  clz = 0.25 L/day
  vss_ref = 4 L
  depot_shape = bolus
  depot_effective_dose = 10 mg
  vss_anchor_mode = diagnostic
  group_by = [CASE_IDX, ID]
  reference_group_by = [CASE_IDX, ID]
  unit = L
```

Contract:

- source and reference are built long datasets;
- `variable`, `reference_variable`, `dose`, `reference_dose`, and `clz` are required;
- optional depot/Vss options are explicit only;
- one-to-one source/reference profile pairing;
- no terminal slope/extrapolation;
- no automatic CLz/Vz;
- no automatic event-dose selection;
- no route/F/systemic/depot inference.

### 9.3 V0.7 closure

Accepted with one diagnostic-only fix in legacy executable-metric error text.

Final V0.7 contract:

```text
cl_moments
mrt_moments
vss_moments
vclz_moments
```

all compute from built long datasets under explicit-dose/explicit-CLz policies.

---

## 10. v0.8 — residual error, IOV declarations, and summaries

### 10.1 Phase 1 — residual-error design audit

Accepted design:

- residual error is a post-sampling observation layer;
- simulation remains clean;
- dataset construction samples/interpolates clean trajectories;
- residual error must not mutate solver state, `DynamicRunOutcome.A`, model outputs, inputs, events, or metrics.

Supported future forms:

```text
additive
proportional
combined
lognormal
none
```

### 10.2 Phase 2 — residual-error IR/parser/validation/lowering

Implemented:

```text
RESIDUAL_ERROR:
error cp_err:
  applies_to = dataset observations variable Cp
  kind = combined
  sigma_add = 0.05 mg/L
  sigma_prop = 0.10
  seed = 12345
```

Added:

```text
ResidualErrorKind
ResidualErrorTargetDecl
ResidualErrorDecl
LoweredResidualErrorSpec
ExperimentSpec.residual_errors
```

Contract:

- declarations parse/validate/lower;
- additive sigma unit-compatible with target variable;
- proportional/lognormal sigmas dimensionless;
- seed finite integer;
- lowering inert;
- execution initially rejected until phase 3.

### 10.3 Phase 3 — residual-error dataset application

Implemented residual application after clean long dataset construction.

Accepted output columns:

```text
OBS_VALUE
OBS_UNIT
RESIDUAL_MODEL
RESIDUAL_SEED
EPS_ADD
EPS_PROP
EPS_LOG
```

Contract:

- `VALUE` always remains clean;
- targeted rows receive residual draws;
- non-targeted rows in the same dataset use `OBS_VALUE = VALUE` and null residual metadata/epsilons;
- residual RNG is deterministic and row-local;
- residual RNG does not perturb simulation or population RNG;
- existing metrics continue using clean `VALUE`.

### 10.4 Residual-error closure

Accepted. Verified reproducibility, schema, metrics independence, and population non-perturbation.

### 10.5 Phase 4 — IOV design audit

Accepted design:

- IOV is not residual error.
- First IOV scope: model-parameter IOV only.
- Occasions are explicit declared intervals.
- No hidden occasion inference from dose tags, regimens, arms, routes, or time windows.
- First mathematical form: lognormal parameter effects.

Recommended syntax:

```text
OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 7) day
    occ2 = [7, 14) day

IOV:
effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
```

Executable IOV deferred pending segmented dynamic execution or occasion-as-case semantics.

### 10.6 Phase 5 — IOV IR/parser/validation/lowering

Implemented inert IOV declarations.

Accepted contract:

- `OCCASIONS` explicit labeled time intervals;
- `IOV` effects target model parameters only;
- supported distribution: `Normal(mu, sigma)`;
- supported transform: `lognormal`;
- model-bound validation checks parameter targets;
- lowering emits inert immutable descriptors;
- execution rejects with deferred diagnostic.

No executable IOV was implemented.

### 10.7 Phase 6 — population summary design audit

Accepted design:

- first implementation should summarize already built long datasets and/or already computed metric artifacts;
- no new simulation;
- no metric recomputation;
- no runtime/model access;
- no summaries over `dynamic_events` in first implementation.

Recommended syntax:

```text
SUMMARIES:
summary cp_profile_summary:
  source = dataset observations
  variable = Cp
  value_column = VALUE
  group_by = [TIME, arm]
  statistics = [n, mean, sd, median, p05, p95]

summary auc_summary:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n, mean, sd, median, p05, p95]
```

Accepted design policies:

- default `value_column = VALUE`;
- `OBS_VALUE` requires explicit `value_column = OBS_VALUE`;
- initial statistics: `n`, `mean`, `sd`, `median`, `p05`, `p95`;
- explicit `group_by` required initially;
- output should eventually use either `ExperimentSummaryArtifact` / `result.summary_artifacts` or a conservative summary dataset artifact fallback.

### 10.8 Pending V0.8 phases

Pending:

```text
V0.8 phase 7:
  population summary IR/parser/validation/lowering

V0.8 phase 8:
  summary construction

V0.8 closure:
  final regression audit
```

Explicitly left out of V0.8:

```text
executable IOV
replicates
BLQ/censoring
noisy metrics / value_column for metrics
PKNCA/NONMEM
```

---

## 11. Current roadmap after V0.8

The agreed roadmap is:

```text
V0.8
  residual error
  IOV declarations
  summaries

V0.9
  dynamic PKNCA/NONMEM export

V0.9.1
  safe algebraic expressions

V0.9.5
  executable IOV
  replicates
  BLQ/censoring
  noisy metrics

V1.0
  documentation
  golden examples
  handoff report
```

Rationale:

- V0.8 closes uncertainty/observation/summarization infrastructure without implementing more complex population execution semantics.
- V0.9 focuses on dynamic PKNCA/NONMEM export after the internal DSL semantics are stable.
- V0.9.1 adds safe algebraic expressions for selected metric options, first target likely `depot_effective_dose`.
- V0.9.5 is reserved for complex observational/population refinements requiring deeper design.
- V1.0 is documentation, examples, grammar freeze, and final product closure.

---

## 12. Remaining technical debt register

### 12.1 Executable IOV

Current state:

- `OCCASIONS` and `IOV` are declarative/inert.
- Execution rejects IOV specs with a deferred diagnostic.

Open design decision:

```text
segmented dynamic execution
vs
occasion-as-case semantics
```

No executable IOV should be attempted until this is resolved.

### 12.2 Replicates

Not implemented.

Needs:

- replicate declaration syntax;
- replicate index;
- replicate RNG policy;
- residual-error interaction;
- dataset schema and metrics policy.

### 12.3 BLQ/censoring

Not implemented.

Needs:

- censoring model;
- LOQ/LLOQ declarations;
- flags;
- observed value handling;
- metrics/export interaction.

### 12.4 Noisy metrics

Not implemented.

Current metrics use clean `VALUE`.

Future possible policy:

```text
value_column = OBS_VALUE
```

but this is deliberately deferred.

### 12.5 PKNCA/NONMEM dynamic export

Not implemented.

Prerequisites:

- dynamic observation/dose pairing;
- event-to-dose mapping policy;
- route/cmt export policy;
- units;
- observed/clean value choice;
- repeat/infusion expansion semantics.

### 12.6 Safe algebraic expressions

Deferred to v0.9.1.

First target:

```text
depot_effective_dose = 0.62 * dose_mg
```

Allowed future grammar:

```text
numbers
quantities with unit if already supported
+ - * /
parentheses
explicitly declared symbols
```

Forbidden:

```text
dataset/artifact columns
functions
eval/import
attribute access
subscript access
arbitrary Python
```

### 12.7 Public `cmt`

Still rejected for nonlinear/hybrid dynamic semantics.

Future support would require an explicit mapping block; never implicit state/input order.

### 12.8 Steady-state dosing

`ss` remains rejected.

Requires separate semantics audit.

### 12.9 Terminal metrics and terminal slope policy

Not implemented for nonlinear/hybrid dynamic metrics.

Requires separate design before any terminal extrapolation or slope selection.

### 12.10 Multi-variant model contract

Still a possible future improvement:

```text
ResolvedModelContract:
  available_variants
  states_by_variant
  inputs_by_variant
  observables_by_variant
```

---

## 13. Operational notes

Repeated operational observations from agent runs:

- Preferred command style:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths ...
```

- In restricted Windows sandbox contexts, managed escalation or explicit Python path may be needed:

```powershell
C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe
```

- Ruff should generally be run only on changed surfaces and changed tests unless broad lint debt is intentionally being addressed.
- Known unrelated file often present:

```text
doc/pyxcybsim_experimentspec_v0_1_to_v0_4_report.md
```

- Do not stage or modify unrelated observed files unless explicitly instructed.

---

## 14. Suggested next immediate task

The next implementation task is:

```text
V0.8 phase 7 — population summary IR/parser/validation/lowering
```

It should remain declarative/inert:

- parse `SUMMARIES`;
- validate references;
- lower immutable descriptors;
- execution rejects with deferred diagnostic until phase 8;
- no summary table construction yet.

After phase 7:

```text
V0.8 phase 8 — summary construction
```

Then:

```text
V0.8 closure audit
```

Only after V0.8 closure should the project proceed to V0.9 dynamic PKNCA/NONMEM export design.

---

## 15. Acceptance state summary

Accepted milestones:

```text
V0.1 ACCEPTED
V0.1.1 ACCEPTED
V0.2 CLOSURE ACCEPTED
V0.3 CLOSURE ACCEPTED
V0.4 DYNAMIC CLOSURE ACCEPTED
V0.5 CLOSURE ACCEPTED
V0.6 CLOSURE ACCEPTED
V0.6.1 PK SEMANTICS AUDIT ACCEPTED
V0.7 CLOSURE ACCEPTED
V0.8 RESIDUAL-ERROR CLOSURE ACCEPTED
V0.8 PHASE 4 IOV DESIGN AUDIT ACCEPTED
V0.8 PHASE 5 IOV IR/PARSER/VALIDATION/LOWERING ACCEPTED
V0.8 PHASE 6 POPULATION SUMMARY DESIGN AUDIT ACCEPTED
```

Current next formal milestone:

```text
V0.8 PHASE 7 — POPULATION SUMMARY IR/PARSER/VALIDATION/LOWERING
```
