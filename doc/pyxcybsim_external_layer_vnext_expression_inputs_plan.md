# PyxCybSim External Layer vNext Expression Inputs Plan

Status: planning document after the proper close of External Layer vNext
Phase 2C and the guarded Phase 2R biCmpPK scalar override smoke.

This plan integrates the external model expression-input proposal into the
external layer vNext roadmap without implementing code. It records the
required boundary decisions for future phases.

## 1. Current Context And Assumptions

Phase 2C closed the direct OpenModelica table-consumption proof gap for one
explicit generic wrapper path:

```text
OMInputTrajectory
  -> modelica_text table file
  -> explicit wrapper parameters inputFileName/inputTableName
  -> CombiTimeTableSmoke.TableSignal
  -> Modelica.Blocks.Sources.CombiTimeTable(tableOnFile=true)
  -> real OpenModelica output y
```

The Phase 2C smoke passed with:

```text
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

Phase 2R also added a guarded real direct OM scalar override smoke for:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
desk.Dose.miV = 375
desk.Dose.miV = 750
```

That smoke remains classified as:

```text
real direct OM scalar override smoke
```

It is not a proof of input trajectory consumption.

The current external `.experimentspec` VERSION: 1.1 path is intentionally
external-only and currently rejects internal sections such as `DYNAMIC_INPUT`.
Therefore expression inputs must not be added by simply enabling
`DYNAMIC_INPUT` in external specs.

## 2. Target Capability

Add safe, declarative expression-defined dynamic inputs for external model
control:

```text
.experimentspec VERSION: 1.2
  EXTERNAL_INPUT_TRAJECTORIES or EXTERNAL_INPUTS
        -> inert expression source
        -> PyxCybSim-owned expression AST
        -> static validation
        -> model-bound validation
        -> backend-neutral lowered expression input
        -> sampled table artifact
        -> explicit Modelica wrapper/table parameters
        -> OpenModelica simulation
        -> ExternalSimulationOutcome
```

The first executable backend policy is table-first:

```text
validated expression
  -> sampled finite values
  -> Modelica-compatible table artifact
  -> explicit wrapper with CombiTimeTable(tableOnFile=true)
```

Analytic Modelica wrapper generation is a later optional optimization, not the
initial execution path.

## 3. Non-Goals

Do not implement in the expression-input mini-track:

- direct OM parallel execution;
- direct addition of `DYNAMIC_INPUT` to external `.experimentspec`;
- reuse of internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or
  `compile_inputs` semantics;
- raw Modelica expression strings;
- Python callables, `lambda`, `ufun`, or user-defined Python functions;
- hidden Modelica source rewriting;
- arbitrary wrapper generation for user models;
- `.modelspec` changes;
- FMU input trajectories;
- PyFMI production support;
- R/PKNCA execution;
- NONMEM execution;
- compact formula export to PKNCA/NONMEM;
- guaranteed analytic equivalence between table-lowered and analytic-wrapper
  paths before an explicit comparison phase.

## 4. Affected Layers And Files

Primary layers:

- declarative experiment specs:
  - parser;
  - source IR;
  - diagnostics;
  - validator;
  - model binding;
  - lowering.
- external OpenModelica/direct OM layer:
  - input trajectory table artifacts;
  - wrapper parameter mapping;
  - direct OM request preparation;
  - optional real smoke scripts/tests.
- documentation, tests, and tutorial tooling.

Read-only or downstream layers:

- internal scenario dose events and input compilation;
- model specs and generated model modules;
- datasets/export;
- metrics/R/PKNCA;
- NONMEM export/execution;
- FMU/PyFMI runtime paths.

Current source context to inspect before implementation:

```text
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/lowering.py
core/models_mo/om_input_trajectories.py
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
tests/test_experiment_spec_parser.py
tests/test_experiment_spec_validator.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_external_validator.py
tests/test_om_input_trajectories.py
tests/test_om_external_runner.py
```

## 5. Architectural Contract

Expression inputs are declarative data. They are not executable user code.

Required source contract:

- add a new external spec version, `VERSION: 1.2`;
- add a new external section:
  - preferred first name: `EXTERNAL_INPUT_TRAJECTORIES`;
  - acceptable shorter alternative: `EXTERNAL_INPUTS`;
- do not enable internal `DYNAMIC_INPUT` in external specs;
- preserve VERSION: 1.1 external behavior unchanged;
- keep `EXTERNAL_DOSE_SOURCES` as table-only export data, not solver input.

Required expression contract:

- parse expression text into a PyxCybSim-owned inert AST;
- preserve source text and referenced symbols;
- allow only an approved symbol/function/operator set;
- reserve `time` as the independent variable;
- validate unit and dimensional compatibility before lowering;
- reject unknown symbols unless a later phase defines an explicit symbol
  environment;
- reject non-finite sampled values.

Required backend contract:

- lower external expression inputs to table artifacts first;
- use explicit wrapper parameters for file path/table name mapping;
- use the Phase 2B/2C Modelica text table path unless a later design changes
  table format;
- do not inject `CombiTimeTable` into arbitrary models;
- do not rewrite user or CybSim Modelica source;
- do not use arbitrary `simulation_options` passthrough for input binding.

## 6. Proposed External Syntax Direction

Preferred first external syntax:

```text
VERSION: 1.2

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = linear
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

Alternative section name if the roadmap chooses a broader input namespace:

```text
VERSION: 1.2

EXTERNAL_INPUTS:
kind = expression
sample = simulation_grid
interpolation = linear
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

The expression target, `u_c`, must bind to a known external model input or a
known wrapper input contract. It must not be inferred from output variable
names.

Initial allowed symbols:

```text
time
pi
```

Initial allowed operators:

```text
+  -  *  /  **  ^
unary +
unary -
parentheses
```

Initial allowed functions:

```text
sin
cos
exp
log
sqrt
min
max
clip
abs
```

First implementation should keep per-case parameters, covariates, logical
piecewise expressions, pulses, and event-producing functions out of scope.

## 7. Phased Roadmap

### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

Objective:

Define direct OM concurrency boundaries after Phase 2C, including future
expression-generated table artifacts.

Rationale:

Expression inputs will produce additional runtime-owned table files. Parallel
safety should define session, working-directory, table-file, result-file, and
cleanup isolation before new external syntax starts generating those artifacts.

Scope:

- OpenModelica session isolation;
- process/thread policy;
- per-case working directories;
- input table file naming and ownership;
- wrapper parameter isolation;
- result file collision avoidance;
- Windows cleanup and lock behavior;
- skip-friendly optional real smoke policy.

Editable files:

```text
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
```

Contracts:

- no implementation of parallel execution;
- no expression-input syntax;
- design must account for future table artifacts from expression inputs.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
git diff --check
git status --short
```

Acceptance criteria:

- design explicitly covers runtime-owned table files;
- design keeps current sequential direct OM behavior supported;
- design records how future expression-generated artifacts should be isolated.

Risks and mitigations:

- risk: future expression tables collide under parallel execution;
  mitigation: require deterministic per-case directories and table filenames.
- risk: OpenModelica session state leaks between cases;
  mitigation: design process/session isolation policy before prototype.

Explicit exclusions:

- no direct OM parallel prototype;
- no `.experimentspec` parser changes;
- no expression evaluator.

Dependencies:

- Phase 2C must be closed and documented.

### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

Objective:

Prototype the conservative isolation policy accepted in Phase 3.

Scope:

- per-case working directory enforcement;
- result prefix/file isolation;
- runtime-owned table file isolation;
- fake-first batch tests;
- optional marked real OM smoke only if Phase 3 allows it.

Contracts:

- expression-generated tables are not implemented, but the artifact policy
  must be compatible with them;
- current `OMInputTrajectory` table behavior remains backward compatible.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_runtime.py
```

Acceptance criteria:

- fake tests prove table/result path isolation;
- no regression to Phase 2C wrapper smoke behavior;
- direct OM remains sequential unless Phase 3 explicitly authorizes a
  conservative parallel path.

Explicit exclusions:

- no VERSION: 1.2 parser work;
- no expression input syntax;
- no internal scenario input compilation.

### External Layer vNext Phase X1 - External Expression Inputs Design Contract

Objective:

Convert the attached expression-input plan into a repository design document.

Scope:

- decide section name:
  - preferred: `EXTERNAL_INPUT_TRAJECTORIES`;
  - alternative: `EXTERNAL_INPUTS`;
- define `VERSION: 1.2`;
- define source grammar, AST, units, model binding, lowering, sampling,
  interpolation, provenance, and table-first backend policy.

Editable files:

```text
doc/pyxcybsim_external_model_expression_inputs_design.md
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
```

Contracts:

- do not add `DYNAMIC_INPUT` to external `.experimentspec`;
- do not implement parser/runtime behavior;
- do not accept raw Modelica strings or Python callables;
- table materialization is the first execution target.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
git diff --check
```

Acceptance criteria:

- design resolves the VERSION: 1.2 gate;
- design states that VERSION: 1.1 remains unchanged;
- design lists exact non-goals and validation phases.

Risks:

- section name ambiguity;
- mismatch between internal `DYNAMIC_INPUT` and external input trajectories.

Mitigations:

- choose one section name before parser work;
- document that internal `DYNAMIC_INPUT` is not reused.

### External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR

Objective:

Parse external expression input declarations into inert source IR only.

Likely editable files:

```text
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/diagnostics.py
core/scenarios/experiment_specs/__init__.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_ir.py
```

Contracts:

- add `VERSION: 1.2`;
- add `EXTERNAL_INPUT_TRAJECTORIES` or `EXTERNAL_INPUTS`;
- do not permit internal `DYNAMIC_INPUT` in VERSION: 1.2 external specs;
- parse expression text into inert declarations;
- preserve source text and referenced names;
- no lowering or execution.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_ir.py
```

Acceptance criteria:

- parser accepts a minimal VERSION: 1.2 expression input spec;
- parser rejects VERSION: 1.1 expression input sections;
- parser rejects `DYNAMIC_INPUT` in external specs;
- parser rejects `lambda`, `ufun`, `callable`, `import`, `eval`, `exec`, and
  raw Modelica-string markers.

Explicit exclusions:

- no unit validation;
- no model binding;
- no table writing;
- no OpenModelica execution.

### External Layer vNext Phase X3 - Static And Model-Bound Validation

Objective:

Validate expression input declarations before lowering.

Likely editable files:

```text
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/expressions.py
tests/test_experiment_spec_external_validator.py
tests/test_experiment_spec_model_binding.py
```

Contracts:

- only approved symbols, operators, and functions;
- `time` has experiment time units;
- trigonometric/log/exp arguments must be dimensionless;
- expression result must be compatible with the bound input unit;
- target input names must be known after model binding.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_validator.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_model_binding.py
```

Acceptance criteria:

- `sin(time)` is rejected when `time` is dimensional;
- `sin(time / 1 h)` is accepted when dimensionless;
- unknown functions and symbols are rejected;
- unit-incompatible final expressions are rejected;
- existing VERSION: 1.1 external specs remain unchanged.

Explicit exclusions:

- no sampled values;
- no table materialization;
- no callables;
- no raw Modelica.

### External Layer vNext Phase X4 - Backend-Neutral Lowering

Objective:

Lower validated expression inputs to a backend-neutral runtime specification.

Likely editable files:

```text
core/scenarios/experiment_specs/lowering.py
core/scenarios/experiment_specs/__init__.py
tests/test_experiment_spec_external_execution.py
```

Contracts:

- lowering remains inert;
- expression source and unit policy are preserved;
- sample policy and interpolation policy are explicit;
- provenance records the expression-input feature gate.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
```

Acceptance criteria:

- lowered object contains expression source, target input, units, sample
  policy, interpolation policy, and backend-neutral provenance;
- existing external runner injection paths remain unchanged for specs without
  expression inputs.

Explicit exclusions:

- no expression evaluation;
- no table writing;
- no OpenModelica execution.

### External Layer vNext Phase X5 - Expression Evaluator And Table Materialization

Objective:

Evaluate lowered expression inputs on a declared grid and write deterministic
table artifacts.

Likely editable files:

```text
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/external_input_trajectories.py
core/models_mo/om_input_trajectories.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_om_input_trajectories.py
```

Contracts:

- expression evaluator uses trusted AST only;
- no Python source evaluation;
- all sampled values must be finite;
- units must be enforced before numeric table output;
- table format is Phase 2B/2C `modelica_text` unless explicitly revised.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_input_trajectories.py
```

Acceptance criteria:

- smooth periodic expression samples deterministically;
- unit conversion is deterministic;
- non-finite values are rejected;
- table metadata records expression source, sampled times, units,
  interpolation, extrapolation, file path, and table name.

Explicit exclusions:

- no OpenModelica execution required;
- no analytic Modelica wrapper generation;
- no discontinuity/event insertion.

### External Layer vNext Phase X6 - Direct OM Wrapper Integration Through Tables

Objective:

Connect expression-generated table artifacts to explicit direct OM wrapper
execution.

Likely editable files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
tests/test_om_external_runner.py
tests/test_experiment_spec_external_execution.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Contracts:

- fake backend verifies file path/table name overrides;
- per-case artifacts are isolated by Phase 3/4 policy;
- optional real OM smoke remains marked `modelica`;
- no arbitrary wrapper generation;
- no source rewriting.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake external execution receives generated expression table overrides;
- optional real wrapper smoke passes or skips cleanly;
- specs without expression inputs keep prior behavior.

Explicit exclusions:

- no direct OM parallel implementation;
- no PyFMI or FMU input trajectories.

### External Layer vNext Phase X7 - Tutorial And Notebook Visibility

Objective:

Add guarded tutorial material only after the table path is stable.

Likely editable files:

```text
experiments/tutorial/external_expression_input_demo.py
experiments/tutorial/external_expression_input_demo.ipynb
doc/pyxcybsim_external_layer_documentation_index.md
MARKED_TESTS_MANIFEST.md
```

Contracts:

- tutorial calls reusable Python functions;
- notebook contains no duplicated simulation logic;
- notebook skips clearly when optional OpenModelica resources are unavailable;
- no large saved outputs.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_demo.ipynb --errors --large-outputs --cells
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

Acceptance criteria:

- script/notebook are import-safe;
- skipped real runtime is reported as skipped, not failed;
- no ordinary CI dependency on OpenModelica.

### External Layer vNext Phase X8 - Optional Analytic Modelica Wrapper Generation

Objective:

Add a second backend policy only after the table path is stable.

Contracts:

- AST-to-Modelica translation only;
- no raw user Modelica strings;
- generated wrapper source is deterministic;
- time-unit conversion is explicit;
- analytic-vs-table equivalence is tested only for approved smooth cases.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_generation.py
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_real_smoke.py
```

Explicit exclusions:

- no arbitrary Modelica fragments;
- no source rewriting;
- no guarantee for discontinuous expressions.

## 8. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 3 - Direct OM Parallel-Safety Design
```

Reason:

Expression inputs will create more runtime-owned input artifacts. Phase 3
should define how direct OM sessions, generated tables, result files, wrapper
parameters, and cleanup behave before VERSION: 1.2 starts producing expression
tables.

Expression-input implementation should start only after the Phase 3 design and
preferably after the Phase 4 isolation prototype.

## 9. Ready-To-Use Prompt For Recommended Following Phase

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-study.prompt.md

Task:
Implement documentation/design only for External Layer vNext Phase 3 - Direct
OM Parallel-Safety Design, starting from the closed Phase 2C state.

Context:
Phase 2C proved real OpenModelica consumption of generated modelica_text input
trajectory tables through the explicit CombiTimeTableSmoke.TableSignal wrapper.
Phase 2R's biCmpPK demo remains a scalar override smoke. Future external
expression inputs will use VERSION: 1.2 with EXTERNAL_INPUT_TRAJECTORIES or
EXTERNAL_INPUTS and must lower to table artifacts first.

Editable files:
- doc/pyxcybsim_external_layer_vnext_roadmap.md
- doc/pyxcybsim_external_layer_future_technical_debt.md
- doc/pyxcybsim_external_layer_documentation_index.md
- optional new doc: doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
- MARKED_TESTS_MANIFEST.md only if optional future tests are documented

Read-only context:
- doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md
- core/models_mo/om_external_runner.py
- core/models_mo/om_runtime.py
- core/models_mo/om_input_trajectories.py
- core/models_mo/om_session.py
- core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
- experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
- doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md
- doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md

Constraints:
- Do not implement direct OM parallel execution.
- Do not add VERSION: 1.2 parser behavior.
- Do not add EXTERNAL_INPUTS or EXTERNAL_INPUT_TRAJECTORIES yet.
- Do not add DYNAMIC_INPUT to external .experimentspec directly.
- Do not execute Python callables or raw Modelica strings.
- Do not reuse internal DoseEvent/InputOptions/compile_inputs semantics.
- Do not add PyFMI, FMU input trajectories, R/PKNCA, NONMEM, or internal
  scenario input compilation coupling.
- Keep external execution external.
- Preserve Phase 2C wrapper/table-file semantics.

Deliverable:
A Phase 3 design that defines safe direct OM concurrency boundaries for
sessions, result files, generated input tables, wrapper parameters, cleanup,
Windows locks, diagnostics, optional real smoke, and future expression-generated
table artifacts.

Validation:
- conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
- conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
- rg -n "PyFMI|pyfmi" core tests experiments/tutorial doc pyproject.toml om_env.yml
- rg -n "DoseEvent|UFunctionEvent|InputOptions|compile_inputs|CMT|EVID|AMT|RATE|dose_tables" core/models_mo tests experiments/tutorial doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md
- rg -n "CombiTimeTable|tableOnFile|fileName|tableName" core/models_mo tests experiments/tutorial doc
- git diff --check
- git status --short

Final report:
List files inspected/changed, phase contracts, validation exit codes, search
classifications, and a recommendation for the next phase after Phase 3.
```

## 10. Open Decisions For Phase X1

These decisions do not block Phase 3, but must be resolved before parser work:

1. Final section name: `EXTERNAL_INPUT_TRAJECTORIES` versus `EXTERNAL_INPUTS`.
2. Default sampling grid: simulation grid, explicit input grid, or refined
   input grid.
3. Default interpolation: linear for smooth expressions, constant only for
   explicitly piecewise future inputs, or always explicit.
4. Time unit policy for Modelica/OpenModelica table time.
5. Whether expressions initially depend only on `time` and `pi`.
6. Whether multi-input support is one table per input or one multicolumn table
   per case.
7. Whether discontinuous helpers such as `ifelse`, `heaviside`, and
   `pulse_train` are deferred until explicit discontinuity/event policy exists.
