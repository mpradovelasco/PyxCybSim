# PyxCybSim declarative experiment specification layer

## Current implementation status

The closed v0.1 baseline executes fixed-dose deterministic LTI studies and
constructs declared dataset/export tables after execution. v0.1.1 additionally
executes absolute dose grids through `set dose tag <tag> to <symbol>`.
Multiplicative `scale tag <tag> by <symbol>` remains distinct and
non-executable. `state_total` is intentionally unsupported; users must declare
explicit state sums. PKNCA- and NONMEM-compatible artifacts are table
construction only: they do not execute PKNCA, R, or NONMEM and do not write
files.

## 1. Purpose

PyxCybSim will introduce a declarative experiment specification layer for simulation studies. The goal is to allow a scientific modeller to define simulation experiments without writing Python code, while preserving the existing PyxCybSim execution architecture.

The new source artifact will use the extension:

```text
.experimentspec
```

An `.experimentspec` file describes a simulation experiment: model reference, units, simulation time grid, initial conditions, dose regimens, cohorts, arms, parameter grids, population structure, outputs, datasets, exports, and eventually metrics.

The layer must compile to existing PyxCybSim APIs. It must not duplicate the simulation backend.

The intended pipeline is:

```text
.experimentspec
    -> parser / diagnostics
    -> typed IR
    -> validation
    -> lowering
    -> StudyPlan / RegimenSpec / SimSpec / RunnerSpec / DatasetSpec / MetricSpec
    -> run_study / run_plan
    -> datasets / metrics / exports
```

The key architectural rule is:

```text
.experimentspec compiles to existing PyxCybSim execution objects.
It does not create an alternative execution engine.
```

## 2. Relationship with `.modelspec`

The `.modelspec` and `.experimentspec` layers have distinct responsibilities.

A `.modelspec` declares a model:

```text
states
inputs
parameters
K/B matrices or RHS declarations
observables
units
model metadata
```

An `.experimentspec` references an existing model and declares how it is used in a study:

```text
model selection
simulation time grid
initial conditions
dose regimens
cohorts
arms
parameter grids
population variability
covariates
outputs
datasets
metrics
exports
execution policy
```

The `.experimentspec` layer must not modify, regenerate, or reinterpret `.modelspec` sources. If a model was generated from `.modelspec`, the `.modelspec` remains the source of truth for model structure.

The boundary is:

```text
.modelspec
    defines the dynamical system

.experimentspec
    defines the simulation experiment using an existing dynamical system
```

## 3. Architectural principles

### 3.1 Lower to existing APIs

The declarative experiment layer must lower to the existing PyxCybSim scenario and execution layer:

```text
StudyPlan
RegimenSpec
ArmSpec
ExecutionPolicy
SimSpec / SimSpecNL / SplitSpec
RunnerSpec
DoseEvent
InputOptions
VarSpec
DoseSpec
RunOutcome
```

The lowering layer must reuse `run_study`, `run_plan`, input compilation, grouping, datasets, and metrics. It must not implement a second runner, a second input compiler, or a second dataset system.

### 3.2 Strong rejection of ambiguity

Scientific ambiguity is more dangerous than verbosity. The validator must reject ambiguous specifications strongly, with clear and actionable diagnostics.

Examples of ambiguity that must be rejected:

```text
- dose amount without unit when a unit context is required
- unknown state, input, observable, covariate, or parameter name
- bolus target that could refer both to a state and an input channel
- metric requested on a model type for which it is not valid
- apparent versus systemic quantity not explicitly defined
- central versus non-central observable not specified when required
- output unit incompatible with observable dimension
- correlated distribution with non-symmetric covariance matrix
- multivariate normal distribution with dimension mismatch
- use of free u(t) functions in declarative mode
```

Diagnostics should be strict but understandable. They should identify:

```text
file
line/column or block
invalid declaration
reason
suggested correction when safe
```

The validator may suggest a correction, but it must not silently change scientific semantics.

### 3.3 No free `u(t)` in declarative experiment specifications

Free input functions are excluded from `.experimentspec`.

Allowed regimen forms must be expressible as explicit event records or finite declarative forms that lower to `DoseEvent` and input compilation.

Allowed in early versions:

```text
bolus
finite infusion
ii/addl repeated dosing
tagged dose events
dose scaling by declared variables
```

Not allowed:

```text
arbitrary Python callables
inline lambda functions
unregistered symbolic u(t)
unbounded custom input code
```

Future support for richer inputs must use a registry of finite, auditable, segmentable input templates, not arbitrary functions.

### 3.4 Model-agnostic scenario layer

The experiment specification layer belongs under the scenario layer, not under the model-definition layer.

Recommended package:

```text
core/scenarios/experiment_specs/
```

Recommended source locations for user-authored specifications:

```text
experiments/experiment_specs/
```

or, for canonical examples:

```text
core/scenarios/example_experiment_specs/
```

The exact example path can be decided later, but implementation code should live under `core/scenarios`.

### 3.5 Deterministic provenance

The lowering result must preserve provenance:

```text
source file
experiment name
version
model reference
resolved units
resolved model metadata
resolved regimens
resolved execution policy
declared outputs
declared datasets
```

Every generated `RunOutcome`, dataset, and metric result should be traceable to the originating experiment specification.

## 4. Core concepts

### 4.1 Experiment

The top-level unit is:

```text
EXPERIMENT: <name>
VERSION: <version>
```

An experiment defines one executable simulation study.

### 4.2 Model reference

The model block identifies an existing model factory.

Example:

```text
MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended
```

The model reference must resolve to a PyxCybSim model object compatible with the selected engine.

For generated models, the `.experimentspec` should reference the generated Python module, while the generated module remains derived from `.modelspec`.

### 4.3 Units

The units block defines the default unit context for quantities declared in the experiment.

Example:

```text
UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L
```

All quantities must either carry explicit units or be dimensionless by construction. Numeric values without units should only be allowed in contexts declared dimensionless.

### 4.4 Time grid

The time block defines simulation times.

Allowed v0.1 forms:

```text
TIME:
start = 0 h
end = 72 h
dt = 0.25 h
```

or:

```text
TIME:
values = [0, 1, 2, 4, 8, 12, 24, 48, 72] h
```

The validator must reject mixed incompatible time units, non-monotone grids, duplicate times unless explicitly allowed, negative time unless supported by the engine, and `dt <= 0`.

### 4.5 Initial conditions

Initial conditions are declared by state name.

Example:

```text
INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg
```

The validator must check that all declared state names exist in the selected model variant. Missing states may default to zero only if the experiment declares that policy explicitly.

Recommended policy:

```text
missing_states = zero
```

No implicit nonzero initial condition should be allowed.

### 4.6 Regimens

Regimens define dose events.

Example:

```text
REGIMENS:
REGIMEN iv_100:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

REGIMEN depot_100:
  bolus(time=0 h, cmt=Adep, amt=100 mg, tag=ev)

REGIMEN infusion_6h:
  infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)
```

In v0.1, regimens lower to `DoseEvent` plus `InputOptions`.

The `cmt` field should allow named states/input targets in `.experimentspec`, but lowering must convert to the existing 1-indexed `DoseEvent.cmt` convention.

The validator must reject unresolved names and ambiguous mappings.

### 4.7 Input options

Input conversion policy must be explicit when needed.

Example:

```text
INPUT_OPTIONS:
bolus_mode = state_jump
```

or:

```text
INPUT_OPTIONS:
bolus_mode = short_infusion
default_bolus_dt = 1e-3 h
```

The selected policy lowers to `InputOptions`.

### 4.8 Study hierarchy

The study block defines cohorts, arms, grids, sequences, and later population sampling.

Example v0.1:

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
      scale tag iv by D

    arm EV:
      regimen = depot
      scale tag ev by D
```

The lowering target is `StudyPlan`, `LevelSpec`, `RegimenSpec`, `ArmSpec`, `grid`, `cohort`, `arms`, and `ExecutionPolicy`.

### 4.9 Execution

The execution block selects the execution policy.

Example:

```text
EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
```

Allowed `engine` values should initially be:

```text
lin
```

Later versions may add:

```text
nl
split
modelica
```

The execution layer must lower to `RunnerSpec`, `ExecutionPolicy`, and the appropriate simulation specification type.

### 4.10 Outputs

The outputs block declares which simulation outputs should be collected.

Example:

```text
OUTPUTS:
sample = simulation_grid

variables:
  Cp:
    source = observable
    unit = mg/L

  A_total:
    source = observable
    unit = mg
```

For v0.1, variables should be restricted to model observables and named states. Arbitrary extractor functions are not allowed in `.experimentspec`.

### 4.11 Datasets

Datasets declare transformations from outcomes to tabular outputs.

Example:

```text
DATASETS:
long:
  variables = [Cp, A_total]
  include_failed = false
  include_dose_events = true
```

The lowering target is existing dataset helpers, primarily long-form outputs and dose-event exports.

### 4.12 Metrics

Metrics should be versioned later, but the grammar can reserve a block.

Example reserved form:

```text
METRICS:
  - auc(Cp)
  - aumc(Cp)
  - Vss_moments(Cp)
```

In v0.1 this block may be rejected or parsed but marked unsupported, depending on implementation preference. Full metric execution belongs in v0.3.

## 5. Version roadmap

### v0.1 — deterministic LTI experiment specifications

Scope:

```text
- existing Python model reference
- LTI engine only
- explicit time grid
- explicit initial conditions
- deterministic parameter overrides
- deterministic grids
- dose regimens through DoseEvent-compatible declarations
- InputOptions
- StudyPlan lowering
- run_study / run_plan execution
- long-form datasets
- basic dose-event export
```

Excluded:

```text
- arbitrary u(t)
- population sampling
- covariate models
- scalar distributions
- correlated distributions
- metric execution
- nonlinear/hybrid execution
- Modelica/CybSim integration
```

### v0.2 — population, covariates, and distributions

v0.2 introduces population declarations and stochastic subjects.

Required features:

```text
- covariate declarations
- subject-level covariate values
- deterministic covariate grids
- scalar distributions
- scalar random effects
- algebraic population parameter functions
- correlated multivariate normal distributions
```

Allowed scalar distributions should include at least:

```text
Normal(mean, sd)
LogNormal(meanlog, sdlog)
Uniform(low, high)
Categorical(values, probabilities)
```

For the Normal case, v0.2 must also allow vector-valued correlated distributions:

```text
MVNormal(mean = [...], covariance = [[...], [...], ...])
```

Here, covariance means a non-identity covariance matrix. The validator must enforce:

```text
square covariance matrix
symmetric covariance matrix
positive semidefinite or positive definite according to declared policy
dimension equal to mean vector
dimension equal to named random-effect vector
finite numeric entries
declared seed for reproducibility
```

Population parameter functions must be declarative and auditable. They should not be arbitrary Python functions.

Recommended expression grammar:

```text
parameter = expression(parameter_pop, covariates, eta)
```

Allowed operations:

```text
+ - * / **
exp
log
sqrt
min
max
clip
```

Only if each operation has clear dimensional semantics. Otherwise, dimensionless-only restrictions should apply.

Example v0.2 concept:

```text
COVARIATES:
WT:
  unit: kg
  required: true

POPULATION:
theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

random_effects:
  eta_CL, eta_Vc ~ MVNormal(
    mean = [0, 0],
    covariance = [[0.04, 0.01],
                  [0.01, 0.09]]
  )

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
  Vc = Vc_pop * (WT / 70 kg)^1.0 * exp(eta_Vc)
```

The lowering target should be a deterministic sampler compatible with the existing `subjects(...)` / Monte Carlo machinery, but the declarative layer must construct the sampler from a validated IR rather than accepting arbitrary user callables.

### v0.3 — declarative metrics

v0.3 introduces metric execution.

Scope:

```text
- AUC/AUMC from profiles
- moments-based CL, Vss, Vz where valid
- LTI matrix-derived metrics where valid
- explicit observable selection
- route-aware apparent/systemic declarations
- IV/EV comparisons
- optional PKNCA comparison
```

The validator must enforce metric applicability:

```text
LTI-only metrics require LTI model
central-observable formulas require central observable
general-observable formulas require explicit C/observable semantics
EV apparent quantities require explicit F or apparent-dose convention
flip-flop diagnostics require declared absorption/depot semantics
```

### v0.4 — nonlinear and hybrid/split experiments

v0.4 extends execution to:

```text
SimSpecNL
SplitSpec
SimulationManagerNL
SimulationManagerSplit
hybrid linear + nonlinear systems
```

Required declarations:

```text
solver
tolerances
internal step policy
splitting method
ZOH policy
state jump handling
input compilation policy
```

LTI-only metrics must be rejected unless an explicitly declared linearization or compatible linear subsystem is selected.

### v0.5 — Modelica/CybSim experiment control

v0.5 introduces a Modelica/CybSim layer.

Scope:

```text
- reference CybSim/Modelica models
- configure model parameters
- select FMU or OpenModelica execution path
- define experiment setup
- control simulation horizon and solver settings
- extract named Modelica variables
- map Modelica outputs to PyxCybSim datasets
- optionally compare Python and Modelica model outputs
```

The Modelica layer must be introduced as an execution target, not as a replacement for the Python model layer.

Potential lowering targets:

```text
core.models_mo.export_fmu
core.models_mo.fmu_tools
FMU execution helpers
future Modelica simulation manager
```

The `.experimentspec` grammar should reserve an engine value:

```text
engine = modelica
```

but v0.1–v0.4 should reject it as unsupported.

## 6. Recommended grammar shape

A complete `.experimentspec` should use explicit sections:

```text
EXPERIMENT
MODEL
UNITS
TIME
INITIAL
INPUT_OPTIONS
REGIMENS
STUDY
EXECUTION
OUTPUTS
DATASETS
METRICS
META
```

The v0.1 parser does not need to support every section, but it should either parse-and-reject unsupported sections with a clear diagnostic or reject them at parse time with a version-aware message.

## 7. v0.1 example

```text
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

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=1 mg, tag=iv)

REGIMEN depot:
  bolus(time=0 h, cmt=Adep, amt=1 mg, tag=ev)

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L
    Q = 2.5 L/h
    Vp = 20 L
    ka = 0.8 1/h

  grid dose:
    D = [30, 100, 300] mg

  arms:
    arm IV:
      regimen = iv
      scale tag iv by D

    arm EV:
      regimen = depot
      scale tag ev by D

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

  A_total:
    source = observable
    unit = mg

DATASETS:
long:
  variables = [Cp, A_total]
  include_failed = false
  include_dose_events = true

META:
purpose = deterministic_lti_smoke_experiment
```

## 8. Scientific risk policy

The experiment specification layer must treat the following as first-class scientific decisions:

```text
dose target
state/input mapping
bolus representation
depot semantics
bioavailability convention
observable definition
core versus extended model variant
systemic versus apparent metric
time and amount units
route-level scaling
subject-level scaling
population variability
covariate transformation
random-effect covariance
```

The implementation must prefer failure over silent interpretation. A rejected specification is acceptable if the diagnostic is scientifically precise and actionable.

## 9. Summary

The `.experimentspec` layer should make PyxCybSim accessible to non-Python scientific modellers while preserving the current architecture.

Its role is:

```text
human-readable experiment source
strict validation
lowering to existing PyxCybSim scenario APIs
traceable execution
reproducible datasets and metrics
```

Its role is not:

```text
new simulation engine
new model-definition system
notebook generator
silent unit converter
arbitrary scripting interface
```
