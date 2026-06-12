# PyxCybSim `.experimentspec` v0.1–v0.4 Development Report

**Purpose.** This report summarizes the implemented contracts, current technical debt, scientific/architectural boundaries, and recommended continuation plan for the PyxCybSim `.experimentspec` layer after completing the current development sequence through **v0.4 phase 5**.

**Scope.** The report is intended to be self-contained so that work can continue in a new thread without relying on previous chat context.

---

## 1. Architectural baseline

The `.experimentspec` layer sits in the **scenario / experiment specification layer**. It must not duplicate the scientific model layer, the simulation engines, dataset exporters, or metrics implementations. The intended layering is:

```text
.experimentspec
→ parser / IR
→ static validation
→ model-bound validation
→ lowering
→ case materialization
→ execution, if supported
→ datasets, if supported
→ metrics, if supported
```

The current implementation keeps the following boundaries:

```text
Parser / IR:
  declarative structure only;
  no simulation;
  no model execution;
  no metrics execution.

Static validator:
  syntax, versions, declarations, required options, reserved names;
  no heavy model imports;
  no runtime execution.

Model-bound validator:
  lazy model import/factory resolution;
  validation against model contract metadata;
  no simulation.

Lowering:
  deterministic, immutable lowered descriptors;
  no solver calls;
  no dataset or metric computation.

Execution:
  dispatches according to model kind and execution mode;
  uses existing runtime APIs;
  does not mutate source IR.

Datasets:
  are built after execution from outcome objects;
  linear and dynamic outcome paths are separated.

Metrics:
  are declarative;
  are executed only where explicitly supported;
  keep linear/LTI, dataset/profile, matrix-only, and moment semantics separate.
```

---

## 2. Current version status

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
- advanced dataset/artifact table support:
  - `long`;
  - `dose_events`;
  - `nonmem_events`;
  - `pknca_tables`.

Core contract:

```text
.experimentspec v0.1
→ parse / validate / model-bind / lower
→ StudyPlan / SimSpec / RunnerSpec / InputOptions / RegimenSpec
→ run_study(...)
→ outcomes
→ datasets/artifacts
```

Key scientific boundary:

- v0.1 is LTI-focused.
- It does not include covariates/populations.
- It does not include declarative metrics.
- It does not include nonlinear/hybrid execution.

Technical debt / known limitations:

- Advanced dataset artifacts are table construction only; no external PKNCA/R/NONMEM execution.
- `state_total` remains intentionally unsupported where ambiguous.
- `scale tag ... by ...` remains non-executable unless explicitly implemented elsewhere.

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

Contract:

- `set dose tag <tag> to <symbol>` is an **absolute assignment**, not a multiplicative scaling.
- It is bolus-only.
- It materializes concrete native arms/regimens before execution.
- The base dose is replaced, not multiplied.

Preserved behavior:

- v0.1 fixed-dose specs still execute unchanged.
- Multiplicative scaling remains distinct and guarded.

Technical debt / limitations:

- Only bolus absolute-dose assignment is supported.
- Infusion dose assignment is not included.
- Multiplicative `scale tag ... by ...` remains outside the executable subset.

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
- safe expression evaluation;
- reproducible population materialization;
- end-to-end population execution through the existing `run_study(...)` backend;
- population metadata in datasets.

Implemented contracts:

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

Execution contract:

- materialized subjects are converted to existing study subject/MonteCarlo structures;
- subject-level overrides reach `SimJob.overrides`;
- subject metadata reaches `case.meta`;
- reproducibility is seed-based and tested.

Metadata convention:

```text
subject_id
population_seed
covariate.<name>
eta.<name>
```

Technical debt / limitations:

- External covariate tables are not implemented.
- Residual error models are not implemented.
- Inter-occasion variability is not implemented.
- Population summary metrics are not implemented.
- Population execution for nonlinear/hybrid models is deferred.

---

## 3. v0.3 — declarative metrics

v0.3 introduced the `METRICS:` block and metric execution, with strong scientific boundaries.

### 3.1 v0.3 phase 1 — metrics IR/parser/static validation

Implemented:

```text
METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [subject_id, arm, regimen]
  unit = h*mg/L
```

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

Supported metric families at declaration level:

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

Contract:

- metrics are declared and statically validated;
- no metric computation in phase 1;
- metric-bearing specs were initially guarded from execution.

Technical debt:

- phase 1 did not validate all metric references against datasets/model contracts; this was addressed in phase 2.

---

### 3.2 v0.3 phase 2 — model-/dataset-bound metric validation

Implemented:

- dataset/artifact validation for metric sources;
- model-bound validation for matrix metrics;
- moment/profile metric declaration checks;
- validation of model observables/inputs/states where metadata exists.

Contract:

```text
validate_experiment_spec_model_bound(...)
  validates metric declarations against:
    - declared datasets;
    - declared dataset variables;
    - dataset artifacts;
    - model contract metadata;
    - observable/input/state names;
    - variant compatibility where supported.
```

Important limitation:

- `ResolvedModelContract` currently represents the selected model variant, not a full multi-variant contract.
- Cross-variant validation is therefore limited.

Technical debt:

- true multi-variant contract metadata may be useful later.
- Some checks remain deferred if metadata is not available.

---

### 3.3 v0.3 phase 3A — dataset/profile metric execution

Implemented executable metrics:

```text
auc
aumc
cmax
tmax
clast
```

Execution contract:

```text
run_study(...)
→ build long datasets
→ compute dataset/profile metrics from built datasets
→ ExperimentRunResult.metrics
→ ExperimentRunResult.metric_artifacts
```

Metric definitions:

- `auc`: linear trapezoid over observed grid; no extrapolation;
- `aumc`: linear trapezoid of `t * y(t)`; no extrapolation;
- `cmax`: maximum finite observed value;
- `tmax`: earliest time at maximum value;
- `clast`: last finite observed value by time.

Dataset schema expected:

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

Technical debt / limitations:

- no log-trapezoid;
- no terminal extrapolation;
- no PKNCA/R execution;
- duplicate finite times are rejected;
- no external output files.

---

### 3.4 v0.3 phase 3B — matrix/LTI metrics after simulation

Implemented executable metrics:

```text
vss_matrix
cl_matrix
clz_matrix
vz_terminal_matrix
mrt_matrix
```

Contract:

```text
simulation mode:
  run_study(...)
  materialized cases
  case-specific model reconstruction
  source=model matrix metric execution
```

Case-specific reconstruction:

```text
lowered.model.build(**case.overrides)
```

with parameter filtering and optional `B_override` handling where supported.

Scientific boundary:

- only `engine = lin`;
- only `LinModel`;
- only accessible K/B matrices;
- only central concentration observable `Cp` where central formulas are supported;
- no matrix metrics on nonlinear/hybrid models;
- no dataset-based approximation.

Lazy import:

```text
core.metrics.ltimetrics
```

is imported only during matrix metric execution.

Technical debt:

- matrix metrics are reconstructed post hoc, not read from matrices stored by `run_study`.
- This is acceptable if `case.overrides` fully describes the model used for simulation.
- If future backends apply additional transformations not represented in overrides, this contract must be revisited.
- General-observable matrix metrics remain deferred.

---

### 3.5 v0.3 phase 3B.5 — `metrics_only` matrix experiments and reusable case materialization

Implemented:

```text
EXECUTION:
mode = metrics_only
engine = lin
```

Implemented architectural boundary:

```text
case materialization
≠
simulation execution
```

Added:

```text
ExecutionMode
MaterializedExperimentCase
ExperimentSpecCaseMaterializationError
materialize_experiment_cases(...)
ExperimentRunResult.materialized_cases
```

Contract:

```text
simulation mode:
  materialize cases
  run_study
  datasets
  metrics

metrics_only mode:
  materialize cases
  no run_study
  no datasets
  no outcomes
  source=model matrix metrics only
```

Supported only for:

```text
source = model
kind in {
  vss_matrix,
  cl_matrix,
  clz_matrix,
  vz_terminal_matrix,
  mrt_matrix
}
```

Technical debt / limitations:

- `metrics_only` is LTI-only.
- It rejects dataset/profile and moment metrics.
- It rejects nonlinear/hybrid models.
- It does not build datasets or simulate profiles.

---

### 3.6 v0.3 phase 3C.1 — `cl_moments` and `vss_moments`

Implemented executable moment/profile metrics:

```text
cl_moments
vss_moments
```

Contract:

```text
simulation mode only
→ built long dataset profiles
→ declared dose_events artifact
→ exactly one dose row per profile
→ core.metrics.moments imported lazily
```

Dose policy:

- `dose_artifact` is required;
- exactly one matching dose row per profile;
- multiple-dose profiles are rejected;
- dose is not inferred from regimen names;
- no bioavailability correction is inferred.

`vss_moments` policy:

- requires IV/systemic declaration;
- ambiguous EV/non-systemic profiles are rejected.

Technical debt:

- `core.metrics.moments` has its own observed-profile moment integration convention.
- This is tested, but may differ from phase-3A AUMC convention.
- If methodological identity is desired, it should be harmonized explicitly.

---

### 3.7 v0.3 phase 3C.2 — restricted `vclz_moments`

Implemented executable metric:

```text
vclz_moments
```

Restricted contract:

- simulation mode only;
- explicit IV and EV datasets/variables;
- explicit profile filters/pairing;
- explicit `CLz_source`;
- optional `Vss_ref_source` for `diagnostic` / `classify`;
- no CLz estimation from profiles;
- no silent bioavailability correction;
- no depot/effective-dose inference.

Dependency policy:

```text
declaration-order dependencies
```

Example requirement:

```text
metric clz_terminal:
  kind = clz_matrix
  ...

metric vss_iv:
  kind = vss_matrix
  ...

metric vclz_ev:
  kind = vclz_moments
  CLz_source = metric clz_terminal
  Vss_ref_source = metric vss_iv
```

Forward references are rejected.

Technical debt:

1. `depot_effective_dose_source = dose_artifact ...` is not implemented.
   - Only explicit numeric pass-through is supported.
   - This avoids silently confusing administered dose with systemic/effective dose.

2. Declaration-order dependencies should be documented for users.
   - No graph scheduler or topological sort exists.
   - This is deliberate and keeps the DSL deterministic and auditable.

3. Safe algebraic expressions for selected metric options, such as:

```text
depot_effective_dose = F_route * dose_mg
```

are desirable later, but should be a metrics refinement phase, not part of nonlinear/hybrid v0.4.

Recommended future refinement:

```text
v0.3.1 or v0.4.1 metrics refinement:
  safe algebraic expressions for metric options
  first target: depot_effective_dose in vclz_moments
```

Allowed expression scope should be:

```text
numbers
quantities if already supported
+ - * / parentheses
declared symbols / case metadata
```

Forbidden expression scope should be:

```text
dataset/artifact columns
arbitrary functions
eval/import/attribute/subscript
```

---

### 3.8 v0.3 closure

v0.3 was closed with:

```text
V0.3 CLOSURE ACCEPTED
```

Validated:

- parser/IR/static validation;
- model-bound validation;
- metric execution families;
- `metrics_only`;
- `vclz_moments` dependencies;
- lazy imports;
- examples;
- regression against v0.1–v0.2.

---

## 4. v0.4 — nonlinear and hybrid/split experiments

### 4.1 v0.4 phase 1 — declarations and validation

Implemented:

```text
VERSION: 0.4
MODEL.kind = linear | nonlinear | hybrid
```

Added:

```text
ModelKind
ModelRefDecl.kind
ResolvedModelContract.model_kind
```

Contract:

- `linear` can continue through existing LTI paths;
- `nonlinear` and `hybrid` can be declared and validated;
- nonlinear/hybrid execution was initially guarded;
- matrix/LTI metrics and `metrics_only` reject nonlinear/hybrid models.

Model kinds:

```text
linear:
  LinModel / LTI model

nonlinear:
  NonLinModel

hybrid:
  HybridLinNLModel split model
```

Important terminology correction:

In PyxCybSim, `hybrid` means:

```text
HybridLinNLModel:
  linear core
  + additive/small nonlinear component
  dA/dt = K A + B u(t) + g(A,t,u)
```

It does **not** mean:

```text
event-driven hybrid automaton
discrete mode switching
general state-jump system
Modelica-style hybrid events
```

Technical debt:

- Model kind inference relies on factory return type.
- Model metadata may be incomplete, especially for observables.

---

### 4.2 v0.4 phase 2 — dynamic runtime lowering contract

Implemented:

```text
LoweredDynamicRuntimeSpec
LoweredExperiment.dynamic_runtime
```

Contract:

`LoweredDynamicRuntimeSpec` stores:

```text
model kind/ref/contract
ordered states
ordered inputs
ordered observables where available
ordered parameters
time contract
initial state mapping
input policy
execution policy
metadata
```

It stores no:

```text
solver object
forcing callable
SimulationManager
datasets
metrics
```

Time contract:

- nonlinear/hybrid specs require `TIME`;
- time grid is validated and preserved;
- deterministic grid magnitudes and unit metadata are kept.

Initial-state contract:

- required dynamic states must be declared unless model defaults are explicitly available;
- missing states reject under the error missing-state policy.

Input/event contract:

- dose/regimen declarations are preserved inertly;
- no nonlinear/hybrid input/event execution at this phase.

Case materialization:

- `materialize_experiment_cases(...)` can represent nonlinear/hybrid cases without execution.
- It preserves overrides and metadata.
- It does not run `run_study`.

Technical debt:

- Dynamic observables may be absent. For Straube nonlinear, `observable_names=()` was preserved rather than inferred.
- If future datasets require observables, explicit observable metadata/evaluator support is needed.

---

### 4.3 v0.4 phase 3 — restricted nonlinear execution

Implemented:

```text
MODEL.kind = nonlinear
EXECUTION.mode = simulation
```

with a narrow subset:

```text
deterministic TIME
complete INITIAL
deterministic case overrides
zero input vector
no population execution
no dose/input events
no DATASETS
no METRICS
```

Added:

```text
dynamic.py
DynamicRunOutcome
ExperimentSpecDynamicExecutionError
execute_dynamic_experiment(...)
```

Runtime:

```text
NonLinModel
SimulationManagerNL
```

Result contract:

```text
ExperimentRunResult.outcomes = tuple[DynamicRunOutcome, ...]
datasets = {}
dataset_artifacts = {}
metrics = {}
metric_artifacts = {}
materialized_cases = populated
```

`DynamicRunOutcome` contains:

```text
case_idx
metadata
overrides
time grid
state trajectory
state names
raw runtime result
```

Cleanup clarified:

- phase 3 supports nonlinear execution only;
- hybrid is not executed by the nonlinear adapter;
- zero input is allowed only when no explicit input/event/dose semantics are declared;
- `INPUT_OPTIONS`, bolus, infusion, dose events reject before runtime.

Technical debt:

- no nonlinear dose/event execution;
- no external input execution;
- no population nonlinear execution;
- no datasets initially until phase 5;
- no metrics.

---

### 4.4 v0.4 phase 4 — HybridLinNLModel split execution

Implemented controlled execution for:

```text
MODEL.kind = hybrid
```

where `hybrid` means `HybridLinNLModel` split dynamics:

```text
dA/dt = K A + B u(t) + g(A,t,u)
```

Runtime audit established:

```text
HybridLinNLModel.build(**overrides)
→ HybridSystem
→ case-specific params
→ LinMatrices
→ additive nonlinear term g
```

Runtime:

```text
SimulationManagerSplit
SplitSpec
SimJobSplit
SimResultSplit
```

Execution dispatch:

```text
ModelKind.NONLINEAR → SimulationManagerNL
ModelKind.HYBRID    → SimulationManagerSplit
```

Supported subset mirrors nonlinear:

```text
VERSION: 0.4
MODEL.kind = hybrid
EXECUTION.mode = simulation
deterministic TIME
complete INITIAL
deterministic case overrides
zero input
no population execution
no dose/input events
no DATASETS
no METRICS
```

Result:

- reuses `DynamicRunOutcome`;
- provenance reports `dynamic_hybrid_split`.

Technical debt:

- no hybrid dose/event execution;
- no external input execution;
- no population hybrid execution;
- no dynamic datasets until phase 5;
- no metrics.

---

### 4.5 v0.4 phase 5 — basic datasets from `DynamicRunOutcome`

Implemented:

```text
DATASETS:
dataset observations:
  kind = long
  variables:
    A_c = state:Ac unit=mg label="Central amount"
```

Dynamic dataset path:

```text
DynamicRunOutcome
→ long dataset builder branch
→ ExperimentRunResult.datasets
→ ExperimentRunResult.dataset_artifacts
```

Supported for dynamic outcomes:

```text
kind = long
state:<state_name>
```

Rejected for dynamic outcomes:

```text
output:<observable> unless explicitly available
state_sum
state_total
dose_events
nonmem_events
pknca_tables
advanced artifacts
```

Dataset schema:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
+ requested metadata columns
```

Time/sample policy:

```text
sample_times omitted:
  use executed dynamic time grid exactly

sample_times provided:
  must be subset/equal to executed grid

interpolation:
  deferred

extrapolation:
  rejected
```

Metadata:

- `id_from_meta` honored;
- requested `meta_cols` copied from case metadata;
- synthetic root identifiers remain hidden.

Technical debt:

- dynamic observable extraction is not implemented;
- no dynamic interpolation;
- no dynamic dataset artifacts beyond `long`;
- no dynamic metrics.

---

## 5. Current end-state contracts

### 5.1 Linear/LTI experiments

Supported:

```text
simulation mode:
  run_study backend
  datasets
  metrics
  population
  dose grids

metrics_only mode:
  matrix/LTI metrics only
```

### 5.2 Nonlinear experiments

Supported:

```text
VERSION: 0.4
MODEL.kind = nonlinear
EXECUTION.mode = simulation
zero-input deterministic execution
long datasets from states
```

Not supported:

```text
dose/events
external inputs
population execution
observables unless explicit
metrics
advanced artifacts
```

### 5.3 Hybrid/split experiments

Supported:

```text
VERSION: 0.4
MODEL.kind = hybrid
EXECUTION.mode = simulation
HybridLinNLModel split execution
zero-input deterministic execution
long datasets from states
```

Not supported:

```text
event-driven hybrid semantics
dose/events
external inputs
population execution
observables unless explicit
metrics
advanced artifacts
```

### 5.4 Metrics

Supported for linear/LTI simulation:

```text
dataset/profile:
  auc, aumc, cmax, tmax, clast

matrix/LTI:
  vss_matrix, cl_matrix, clz_matrix, vz_terminal_matrix, mrt_matrix

moment/profile:
  cl_moments, vss_moments, restricted vclz_moments
```

Supported for linear/LTI `metrics_only`:

```text
matrix/LTI metrics only
```

Not supported for nonlinear/hybrid:

```text
all metrics currently rejected
```

---

## 6. Main technical debt register

### 6.1 Dynamic inputs and dose events

Current status:

- nonlinear/hybrid execution is zero-input only;
- dose events, bolus, infusion, input options, and external forcing reject.

Needed later:

```text
v0.4 phase 6 candidate:
  dynamic dose/event/input execution contract
```

Key design questions:

- How are bolus events applied to nonlinear states?
- Is state-jump semantics valid for all dynamic models?
- How are infusion inputs represented?
- How is `u(t)` passed to `SimulationManagerNL` and `SimulationManagerSplit`?
- Can existing `dose_events` and `input_options` be reused without changing scientific semantics?

---

### 6.2 Dynamic observables

Current status:

- dynamic datasets support `state:<name>`;
- `output:<observable>` is rejected unless trajectory/evaluator support becomes explicit.

Needed later:

```text
dynamic observable contract:
  model-provided observable evaluator
  or runtime-produced observable trajectories
```

Must avoid:

```text
Cp = Ac / Vc
```

unless the model contract explicitly declares it.

---

### 6.3 Dynamic interpolation

Current status:

- dynamic dataset sample times must match executed grid;
- no interpolation/extrapolation.

Needed later:

```text
safe deterministic linear interpolation for DynamicRunOutcome
```

Questions:

- Should interpolation use state trajectories only?
- Should observable interpolation be allowed if observables exist?
- How to handle discontinuities from future dose/state-jump events?

---

### 6.4 Dynamic metrics

Current status:

- all nonlinear/hybrid metrics are rejected;
- no dataset/profile metrics from dynamic profiles yet, even though long datasets now exist.

Potential later phases:

```text
v0.4 dynamic profile metrics:
  auc, aumc, cmax, tmax, clast
```

Then later, only with great care:

```text
dynamic cl_moments / vss_moments
dynamic vclz_moments
```

Required before enabling:

- reliable dose/source semantics;
- route interpretation;
- profile grouping;
- dynamic dose/event support or explicit dose artifacts.

---

### 6.5 Population dynamic execution

Current status:

- population can be validated/materialized for dynamic specs in some contexts;
- nonlinear/hybrid population execution is deferred.

Needed later:

```text
dynamic population execution:
  case-specific dynamic model builds
  per-subject outcomes
  metadata preservation
  reproducibility tests
```

Risks:

- runtime cost;
- solver robustness;
- parameter invalidity;
- nonfinite trajectories;
- error isolation per subject.

---

### 6.6 Hybrid/split scope clarity

Current status:

- PyxCybSim `hybrid` means `HybridLinNLModel` split dynamics;
- not event-driven hybrid automata.

Documentation need:

- this terminology must be clearly stated in project docs/prompts to avoid future confusion.

---

### 6.7 `depot_effective_dose` expression refinement

Current status:

- `vclz_moments` supports explicit numeric depot inputs;
- `depot_effective_dose_source = dose_artifact ...` is not implemented;
- safe algebraic metric option expressions are not implemented.

Recommended future refinement:

```text
v0.3.1 or v0.4.1:
  safe algebraic expressions for metric options
```

First target:

```text
depot_effective_dose = F_route * dose_mg
```

Constraints:

- use existing safe expression evaluator;
- allow only declared symbols/case metadata;
- reject dataset/artifact columns;
- no arbitrary functions;
- no eval/import/attribute/subscript.

---

### 6.8 Metric dependency documentation

Current status:

- `vclz_moments` metric dependencies are declaration-order based.

Need documentation:

```text
A metric can reference only metrics declared earlier in the METRICS block.
Forward references are invalid.
```

No scheduler or topological sort is implemented.

---

### 6.9 Multi-variant model contract

Current status:

- `ResolvedModelContract` represents the resolved experiment variant;
- cross-variant validation is limited.

Potential improvement:

```text
ResolvedModelContract:
  available_variants
  states_by_variant
  inputs_by_variant
  observables_by_variant
```

Useful for:

- matrix metrics;
- dynamic model variants;
- clearer diagnostics.

---

### 6.10 Environment / Codex operational debt

Repeated observations:

- `conda run` sometimes requires managed escalation in Codex App sandbox;
- explicit Python path can be more robust:

```powershell
C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe
```

- Git warning seen once:

```text
C:\Users\SILEX PRO/.config/git/attributes
```

but commands exited successfully.

Operational recommendation:

- Continue using `conda run --no-capture-output -n om_env python ...` where it works.
- Use explicit `om_env\python.exe` in Codex sandbox when Conda permissions fail.
- Keep reporting the exact command form.

---

## 7. Recommended continuation plan

### Immediate next phase: v0.4 closure audit

Before adding new functionality, run a closure/regression audit for v0.4.

Purpose:

```text
verify nonlinear/hybrid declaration, lowering, execution, and dynamic datasets
against v0.1-v0.3 regression
```

Audit focus:

- version gating;
- `ModelKind`;
- `LoweredDynamicRuntimeSpec`;
- `DynamicRunOutcome`;
- nonlinear execution;
- hybrid split execution;
- zero-input guards;
- dynamic datasets;
- dataset/metric guards;
- lazy imports;
- examples.

Expected result:

```text
V0.4 CLOSURE ACCEPTED
```

or issue-specific fixes.

---

### Next functionality after closure: dynamic inputs / dose events

Recommended v0.4 continuation:

```text
v0.4 phase 6:
  nonlinear/hybrid input and dose-event execution contract
```

Do not jump directly to dynamic metrics before dose semantics are sound.

Suggested subphases:

```text
phase 6A:
  audit existing NonLinModel / HybridLinNLModel input API

phase 6B:
  support deterministic constant/zero/nonzero input vector if API supports it

phase 6C:
  support simple infusion input if semantically compatible

phase 6D:
  support bolus/state-jump only if scientifically valid and model contract allows it
```

---

### Later: dynamic observables and interpolation

After inputs/dose semantics:

```text
v0.4 phase 7:
  dynamic observable extraction

v0.4 phase 8:
  deterministic dynamic interpolation
```

---

### Later: dynamic metrics

Only after dynamic datasets/observables/dose semantics are robust:

```text
v0.4 phase 9:
  dataset/profile metrics for dynamic outcomes
    auc, aumc, cmax, tmax, clast

v0.4 phase 10:
  dynamic cl_moments / vss_moments if dose semantics are explicit

v0.4 phase 11:
  dynamic vclz_moments only with explicit CLz/Vss/depot policy
```

---

### Separate refinement: metric option expressions

At any time after v0.4 closure, but preferably not mixed with dynamic execution:

```text
v0.3.1 or v0.4.1:
  safe algebraic expressions for metric options
```

First target:

```text
depot_effective_dose = F_route * dose_mg
```

---

## 8. Suggested opening message for a new thread

Use this as a compact handoff:

```text
We have implemented PyxCybSim .experimentspec through v0.4 phase 5.

Current state:
- v0.1 LTI deterministic experiments, datasets/artifacts.
- v0.1.1 absolute-dose grids.
- v0.2 covariates/populations with reproducible execution.
- v0.3 declarative metrics:
  dataset/profile, matrix/LTI, metrics_only matrix mode, cl/vss moments, restricted vclz_moments.
- v0.4:
  MODEL.kind = linear|nonlinear|hybrid;
  LoweredDynamicRuntimeSpec;
  deterministic zero-input NonLinModel execution;
  deterministic zero-input HybridLinNLModel split execution;
  basic long datasets from DynamicRunOutcome using state:<name>.

Important boundaries:
- PyxCybSim hybrid means HybridLinNLModel split dynamics K A + B u + g(A,t,u), not event-driven hybrid automata.
- Dynamic execution currently rejects dose/events, external inputs, population execution, metrics, and advanced datasets.
- Dynamic datasets currently support kind=long and state:<name> only.
- Dynamic observables and interpolation are deferred.
- Nonlinear/hybrid metrics are not implemented.

Recommended next step:
Run a v0.4 closure/regression audit, then design dynamic input/dose-event execution before enabling dynamic metrics.
```

---

## 9. Acceptance state

Current accepted milestones:

```text
V0.1 ACCEPTED
V0.1.1 ACCEPTED
V0.2 CLOSURE ACCEPTED
V0.3 CLOSURE ACCEPTED
V0.4 PHASE 1 ACCEPTED
V0.4 PHASE 2 ACCEPTED
V0.4 PHASE 3 CLEANUP ACCEPTED
V0.4 PHASE 4 ACCEPTED
V0.4 PHASE 5 ACCEPTED
```

Recommended next formal milestone:

```text
V0.4 CLOSURE AUDIT
```
