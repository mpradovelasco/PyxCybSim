# Implementation plan for `.experimentspec` v0.1

## Closure status

The implemented v0.1 baseline executes fixed-dose deterministic LTI studies,
supports synthetic-root multi-cohort adaptation, and constructs declared
dataset/export tables after execution. v0.1.1 adds executable absolute dose
grids through `set dose tag <tag> to <symbol>`. Multiplicative
`scale tag <tag> by <symbol>` remains non-executable, and `state_total` remains
intentionally unsupported. PKNCA- and NONMEM-compatible artifacts generate
tables only; they do not execute PKNCA, R, or NONMEM and do not write files.

## 1. Objective

Implement v0.1 of the PyxCybSim declarative experiment specification layer.

v0.1 must support deterministic LTI simulation experiments declared in `.experimentspec` files and lower them to the existing PyxCybSim scenario and execution APIs.

The implementation must not duplicate simulation, input compilation, runners, grouping, datasets, or metrics infrastructure.

## 2. v0.1 scope

### Included

v0.1 supports:

```text
- `.experimentspec` parsing
- typed immutable IR
- diagnostics with source locations
- deterministic LTI model references
- unit declarations
- time grid declarations
- initial state declarations
- deterministic parameter overrides
- deterministic parameter grids
- dose regimens using bolus and finite infusion declarations
- ii/addl where compatible with existing DoseEvent behavior
- InputOptions lowering
- StudyPlan lowering
- ExecutionPolicy lowering
- RunnerSpec lowering
- SimSpec lowering
- execution through run_study / run_plan
- long-form dataset declaration
- basic dataset construction through existing dataset helpers
```

### Excluded

v0.1 explicitly excludes:

```text
- arbitrary u(t)
- UFunctionEvent in declarative sources
- population sampling
- covariates
- scalar distributions
- correlated distributions
- metric execution
- nonlinear execution
- hybrid/split execution
- Modelica execution
- notebook generation
- model code generation
```

Unsupported sections may be reserved syntactically but must be rejected clearly.

## 3. Proposed package layout

Create:

```text
core/scenarios/experiment_specs/
    __init__.py
    diagnostics.py
    expressions.py
    ir.py
    parser.py
    validator.py
    lowering.py
    execution.py
```

Optional but useful:

```text
core/scenarios/experiment_specs/examples.py
tools/agent/run_experiment_spec.py
tests/test_experiment_spec_parser.py
tests/test_experiment_spec_validator.py
tests/test_experiment_spec_lowering.py
tests/test_experiment_spec_execution_lti.py
tests/test_experiment_spec_datasets.py
```

Recommended example sources:

```text
experiments/experiment_specs/two_comp_depot_dose_grid.experimentspec
```

or:

```text
core/scenarios/example_experiment_specs/two_comp_depot_dose_grid.experimentspec
```

## 4. Internal architecture

### 4.1 Diagnostics layer

File:

```text
core/scenarios/experiment_specs/diagnostics.py
```

Define:

```python
SourceLocation
SourceSpan
ExperimentSpecParseError
ExperimentSpecValidationError
ExperimentSpecDiagnostic
DiagnosticSeverity
```

Diagnostics must support:

```text
file path
line
column
section
message
optional hint
```

Do not reuse model-spec diagnostics by importing from `core.models_py.specs` unless there is a deliberate shared foundation. Avoid creating scenario-to-model-spec coupling.

### 4.2 Expression layer

File:

```text
core/scenarios/experiment_specs/expressions.py
```

v0.1 only needs simple expressions:

```text
numeric literal
quantity literal
symbol reference
list literal
basic arithmetic for quantities if already available and safe
```

Recommended conservative start:

```text
- parse numbers
- parse numbers with units
- parse lists of homogeneous quantities
- parse strings / identifiers
```

Do not implement v0.2 population expressions yet, but design the IR so v0.2 can extend it.

### 4.3 IR layer

File:

```text
core/scenarios/experiment_specs/ir.py
```

Define frozen dataclasses:

```python
ExperimentSpec
ModelRefSpec
UnitContextSpec
TimeGridSpec
InitialStateSpec
InputOptionsSpec
RegimenSpecDecl
DoseEventDecl
StudySpecDecl
CohortDecl
GridDecl
ArmDecl
ExecutionSpecDecl
OutputSpecDecl
VariableOutputDecl
DatasetSpecDecl
MetaDecl
```

Avoid naming conflicts with existing `core.scenarios.study_api.RegimenSpec`. Use suffixes such as `Decl`, `IR`, or `SpecDecl` for declarative-source IR objects.

Example:

```python
@dataclass(frozen=True)
class ExperimentSpec:
    name: str
    version: str
    model: ModelRefSpec
    units: UnitContextSpec
    time: TimeGridSpec
    initial: InitialStateSpec
    input_options: InputOptionsSpec
    regimens: tuple[RegimenSpecDecl, ...]
    study: StudySpecDecl
    execution: ExecutionSpecDecl
    outputs: OutputSpecDecl | None = None
    datasets: tuple[DatasetSpecDecl, ...] = ()
    meta: Mapping[str, str] = field(default_factory=dict)
```

### 4.4 Parser layer

File:

```text
core/scenarios/experiment_specs/parser.py
```

Public functions:

```python
parse_experiment_spec(text: str, *, source_name: str | None = None) -> ExperimentSpec
parse_experiment_spec_file(path: str | Path) -> ExperimentSpec
```

v0.1 parser responsibilities:

```text
- split sections
- preserve declaration order
- parse experiment name and version
- parse model reference
- parse units
- parse time grid
- parse initial values
- parse input options
- parse regimens
- parse deterministic study hierarchy
- parse execution
- parse outputs
- parse datasets
- parse metadata
```

Parser non-responsibilities:

```text
- import model
- instantiate model
- build matrices
- simulate
- construct StudyPlan
- validate scientific semantics beyond basic syntax
```

### 4.5 Validator layer

File:

```text
core/scenarios/experiment_specs/validator.py
```

Public functions:

```python
validate_experiment_spec(spec: ExperimentSpec, *, registry: ExperimentRegistry | None = None) -> ValidationReport
raise_for_invalid_experiment_spec(spec: ExperimentSpec, *, registry: ExperimentRegistry | None = None) -> None
```

Recommended report:

```python
ValidationReport(
    issues=tuple[ExperimentSpecDiagnostic, ...],
    model_contract=ResolvedModelContract | None,
)
```

Validation should have two phases.

#### Phase 1 — static validation

No imports.

Checks:

```text
- required sections exist
- version is supported
- no duplicate section names where forbidden
- no duplicate regimen names
- no duplicate arm names within a block
- no duplicate variable names
- quantities have units where required
- time grid is well-formed
- dose event syntax is well-formed
- unsupported v0.2/v0.3/v0.4/v0.5 blocks are rejected
```

#### Phase 2 — bound validation

Imports and builds model only as needed to inspect contract. No simulation.

Checks:

```text
- model module is importable
- factory exists
- factory returns compatible model
- requested variant exists or is meaningful
- model exposes state names
- model exposes input names
- observables requested in OUTPUTS exist
- initial states exist
- dose targets resolve unambiguously
- parameter override names exist if discoverable
- units are dimensionally compatible
- engine is compatible with model type
```

The validator must never silently map a name if the mapping is ambiguous.

### 4.6 Lowering layer

File:

```text
core/scenarios/experiment_specs/lowering.py
```

Public function:

```python
lower_experiment_spec(
    spec: ExperimentSpec,
    *,
    registry: ExperimentRegistry | None = None,
    validate: bool = True,
) -> LoweredExperiment
```

Define:

```python
@dataclass(frozen=True)
class LoweredExperiment:
    model: Any
    sim_spec: Any
    runner_spec: RunnerSpec
    study_plan: StudyPlan
    dataset_specs: tuple[LoweredDatasetSpec, ...]
    output_specs: tuple[LoweredOutputSpec, ...]
    execution_metadata: Mapping[str, Any]
```

Lowering responsibilities:

```text
- import and instantiate model
- construct time vector with units
- construct A0 with units
- construct InputOptions
- lower regimen declarations to existing RegimenSpec with DoseEvent events
- lower study hierarchy to StudyPlan
- lower execution block to ExecutionPolicy and RunnerSpec
- lower outputs to dataset variable declarations
- preserve provenance metadata
```

Lowering must not:

```text
- execute simulation
- compute metrics
- export files unless explicitly requested by execution facade
- mutate models
- generate model code
```

### 4.7 Execution facade

File:

```text
core/scenarios/experiment_specs/execution.py
```

Public functions:

```python
prepare_experiment(path_or_text, ...) -> LoweredExperiment
run_experiment_spec(path_or_text, ...) -> ExperimentRunResult
```

Recommended result:

```python
@dataclass(frozen=True)
class ExperimentRunResult:
    spec: ExperimentSpec
    lowered: LoweredExperiment
    outcomes: tuple[RunOutcome, ...]
    datasets: Mapping[str, Any]
    diagnostics: tuple[ExperimentSpecDiagnostic, ...] = ()
```

Execution facade responsibilities:

```text
- parse
- validate
- lower
- call run_study or run_plan
- build requested datasets
- return structured result
```

Execution facade non-responsibilities:

```text
- model code generation
- notebook generation
- PKNCA execution in v0.1
- metrics in v0.1
```

## 5. v0.1 lowering details

### 5.1 Model lowering

From:

```text
MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended
```

To:

```python
module = importlib.import_module(...)
factory = getattr(module, "make_model")
model = factory()
```

The selected engine must match model type.

For v0.1:

```text
engine = lin
```

requires a `LinModel`-compatible object.

### 5.2 Time lowering

From:

```text
TIME:
start = 0 h
end = 72 h
dt = 0.25 h
```

To:

```python
t = np.arange(start, end + tolerance, dt) * time_unit
```

The implementation must avoid floating-point endpoint surprises. Recommended policy:

```text
include_end = true by default if end lies on the grid within tolerance
otherwise raise unless include_end = false
```

### 5.3 Initial state lowering

From:

```text
INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg
```

To:

```python
A0 = np.array([...]) * amount_unit
```

State ordering must follow the model variant state order.

### 5.4 Regimen lowering

From:

```text
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=1 mg, tag=iv)
```

To:

```python
DoseEvent(
    time=0.0,
    cmt=<resolved 1-based index>,
    amt=1.0,
    time_unit="h",
    amt_unit="mg",
    tag="iv",
)
```

The source uses named targets; the lowered object uses the existing numeric `cmt` convention.

### 5.5 Study lowering

From deterministic cohort/grid/arms declarations to existing `StudyPlan` helpers.

Target pattern:

```python
StudyPlan(
    levels=(
        cohort(
            "nominal",
            overrides={...},
            children=(
                grid("dose", {"D": [...]}, children=(...)),
            ),
        ),
    ),
    execution=ExecutionPolicy(...),
)
```

Dose scaling by a grid variable must lower to existing regimen scaling semantics where possible. If a requested scaling cannot be represented by existing `RegimenSpec` fields, v0.1 must reject it or implement a minimal compile-time transformation using existing event helpers.

### 5.6 Execution lowering

From:

```text
EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
```

To:

```python
RunnerSpec(...)
ExecutionPolicy(group_by="regimen", compile_inputs_from="dose_events")
```

The exact `RunnerSpec` fields should follow the current runner contract.

### 5.7 Dataset lowering

From:

```text
DATASETS:
long:
  variables = [Cp, A_total]
```

To existing long-form dataset helpers.

v0.1 should support only:

```text
source = observable
source = state
```

No arbitrary extractors.

## 6. Parser grammar v0.1

Minimum accepted sections:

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
META
```

Required sections for runnable v0.1:

```text
EXPERIMENT
MODEL
UNITS
TIME
INITIAL
REGIMENS
STUDY
EXECUTION
```

Optional sections:

```text
INPUT_OPTIONS
OUTPUTS
DATASETS
META
```

Unsupported reserved sections in v0.1:

```text
COVARIATES
POPULATION
DISTRIBUTIONS
METRICS
MODELICA
```

These should produce diagnostics such as:

```text
Section POPULATION is reserved for .experimentspec v0.2 and is not supported in v0.1.
```

## 7. Testing strategy

### 7.1 Parser tests

File:

```text
tests/test_experiment_spec_parser.py
```

Tests:

```text
- parse minimal valid experiment
- parse units
- parse time grid
- parse initial states
- parse bolus regimen
- parse infusion regimen
- parse cohort/grid/arms
- reject duplicate regimen names
- reject malformed quantity
- reject unsupported reserved sections
```

### 7.2 Validator tests

File:

```text
tests/test_experiment_spec_validator.py
```

Tests:

```text
- reject missing required sections
- reject unknown model module
- reject unknown model factory
- reject unsupported engine/model combination
- reject unknown state in INITIAL
- reject unknown dose target
- reject ambiguous dose target
- reject incompatible output unit
- reject non-monotone time grid
- reject negative dose
- reject infusion with inconsistent amt/rate/tinf
- reject free u(t)-like declarations
```

### 7.3 Lowering tests

File:

```text
tests/test_experiment_spec_lowering.py
```

Tests:

```text
- lower model reference to model instance
- lower time grid to quantity vector
- lower initial states in model state order
- lower bolus to DoseEvent with 1-based cmt
- lower input options to InputOptions
- lower study hierarchy to StudyPlan
- lower execution to ExecutionPolicy and RunnerSpec
- preserve provenance metadata
```

### 7.4 Execution tests

File:

```text
tests/test_experiment_spec_execution_lti.py
```

Use a minimal one-compartment or `TwoCompDepot` generated model.

Tests:

```text
- run minimal IV bolus experiment
- run depot bolus experiment
- run dose grid with two arms
- grouped execution matches direct execution
- state jump bolus gives expected result in trivial model
- finite infusion gives expected result in trivial model
```

### 7.5 Dataset tests

File:

```text
tests/test_experiment_spec_datasets.py
```

Tests:

```text
- build long-form dataset for observable
- build long-form dataset for state
- include metadata columns
- preserve units
- reject unknown output variable
```

## 8. Implementation phases

### Phase 1 — skeleton and IR

Deliverables:

```text
core/scenarios/experiment_specs/__init__.py
diagnostics.py
ir.py
```

Acceptance:

```text
imports are lightweight
dataclasses are frozen
no dependency on simulation managers
no dependency on model specs
```

### Phase 2 — parser

Deliverables:

```text
parser.py
initial parser tests
```

Acceptance:

```text
valid examples parse
syntax errors report useful locations
unsupported reserved sections are detected
```

### Phase 3 — static validator

Deliverables:

```text
validator.py static validation
validation tests
```

Acceptance:

```text
missing/duplicate/malformed declarations rejected
no model import required for static validation
```

### Phase 4 — model-bound validator

Deliverables:

```text
model import and contract resolution
state/input/observable validation
```

Acceptance:

```text
unknown states rejected
unknown model factory rejected
engine/model mismatch rejected
no simulation performed during validation
```

### Phase 5 — lowering to existing APIs

Deliverables:

```text
lowering.py
LoweredExperiment
StudyPlan lowering
RegimenSpec lowering
SimSpec lowering
RunnerSpec lowering
```

Acceptance:

```text
lowered objects use existing PyxCybSim APIs
no duplicated input compiler
no duplicated runner
no duplicated dataset engine
```

### Phase 6 — execution facade

Deliverables:

```text
execution.py
run_experiment_spec
prepare_experiment
```

Acceptance:

```text
a v0.1 .experimentspec runs through run_study/run_plan
structured result returned
diagnostics preserved
```

### Phase 7 — dataset support

Deliverables:

```text
lowered dataset specs
long-form dataset construction
dataset tests
```

Acceptance:

```text
declared outputs produce long-form dataframe
units preserved where possible
unknown output rejected
```

### Phase 8 — documentation and example

Deliverables:

```text
example .experimentspec
developer documentation
brief user documentation
```

Acceptance:

```text
example parses, validates, lowers, runs
documentation states v0.1 limitations clearly
```

## 9. Validation commands

Recommended focal tests:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_parser.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_validator.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_lowering.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_execution_lti.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_datasets.py
```

Optional integration command after implementation stabilizes:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py tests/test_experiment_spec_lowering.py tests/test_experiment_spec_execution_lti.py tests/test_experiment_spec_datasets.py
```

## 10. Definition of done for v0.1

v0.1 is complete when:

```text
- a deterministic LTI .experimentspec can be parsed
- validation rejects ambiguous or unsupported declarations
- model reference resolves to an existing LinModel-compatible model
- regimens lower to DoseEvent-compatible structures
- inputs are compiled by the existing input compiler
- study hierarchy lowers to StudyPlan
- execution uses run_study/run_plan
- outputs can be converted to a long-form dataset
- tests cover parser, validator, lowering, execution, and datasets
- unsupported v0.2+ features fail with clear diagnostics
- no new simulation backend is introduced
- `.modelspec` and `.experimentspec` remain strictly separated
```

## 11. v0.1 non-negotiable constraints

The implementation must not:

```text
- accept arbitrary Python callables from .experimentspec
- accept free u(t)
- silently infer dose target if ambiguous
- silently convert dimensionally incompatible units
- silently choose central observable
- silently choose core versus extended variant
- silently infer systemic versus apparent quantities
- mutate generated model modules
- generate notebooks
- duplicate the runner
- duplicate input compilation
- couple scenario specs into core.models_py.specs
```

## 12. Recommended first implementation example

Use `TwoCompDepot` as the canonical v0.1 smoke experiment because it exercises:

```text
extended model variant
central compartment
depot compartment
two dose targets
observable concentration
total amount observable
dose grid
IV versus depot arm
state-jump bolus
grouping by regimen
long-form dataset
```

The example should remain small and deterministic.
