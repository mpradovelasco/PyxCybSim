# PyxCybSim External Layer vNext Expression Inputs Plan

Status: planning document after the proper close of External Layer vNext
Phase 2C, the guarded Phase 2R biCmpPK scalar override smoke, Phase W2
explicit wrapper case/request binding, Phase 3 parallel-safety design, and
Phase 4 fake-first parallel-safety prototype, Phase X1 external
expression-input design contract, Phase X2 parser/inert IR, Phase X3
static/model-bound validation, Phase X4 backend-neutral lowering, Phase X5
expression evaluator/table materialization, Phase X6 explicit Direct OM wrapper
binding, Phase X7 tutorial/notebook visibility, and Phase W4 optional
deterministic wrapper generation, and Phase X8 optional analytic Modelica
wrapper generation, and Phase X9 fake-first analytic wrapper equivalence
review, Phase X10 guarded analytic wrapper runtime smoke, Phase X11 reviewed
analytic wrapper binding contract, Phase X12 guarded reviewed binding runtime
smoke, Phase W5 tutorial/book-ready wrapper example consolidation, Phase W6
optional `.experimentspec` integration gate, and Phase W7 guarded
`.experimentspec` table-first runtime smoke, Phase 5 external export
hardening, Phase 6 real stochastic execution design, Phase 7 real stochastic
execution prototype, Phase 8 optional R/PKNCA execution bridge design, Phase 9
optional R/PKNCA execution bridge prototype, Phase 10 optional NONMEM workflow
design, Phase 11 optional NONMEM workflow prototype, and Phase 11R optional
real R/PKNCA smoke. The next recommended phase is External Layer vNext Phase
11O - Direct OM Real Process-Isolated Parallel Execution, and this document
records a one-phase-at-a-time execution guard.

This plan integrates the external model expression-input proposal into the
external layer vNext roadmap. It records the required boundary decisions for
future phases, the implemented parser/IR source gate from Phase X2, the
implemented validation/model-bound gate from Phase X3, the implemented inert
lowering gate from Phase X4, the Phase X5 evaluator and inert Modelica table
materialization gate, the Phase X6 explicit wrapper request-binding gate, and
the Phase X7 tutorial visibility gate, and the Phase W4 generated-wrapper
artifact policy, and the Phase X8 optional analytic wrapper renderer/artifact
gate, the Phase X9 analytic-vs-table review harness gate, the Phase X10
optional real-runtime smoke gate, the Phase X11 reviewed-binding metadata
gate, the Phase X12 reviewed-binding runtime evidence gate, the Phase W5
tutorial/book-readiness boundary, the Phase W6 fake-first `.experimentspec`
table-first integration gate, and the Phase W7 optional real-runtime evidence
for that same table-first gate, plus the Phase 6 materialized stochastic
execution design boundary, the Phase 7 fake-first stochastic execution
prototype boundary, the Phase 8/9 R/PKNCA execution bridge boundary, the Phase
10 NONMEM workflow design boundary, and the Phase 11 fake-first NONMEM
workflow prototype boundary.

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
attempted input-side name: desk.Dose.miV
effective scalar override: desk.Dose.m
```

That smoke remains classified as:

```text
real direct OM scalar override smoke
```

It is not a proof of input trajectory consumption.

The follow-up `biCmpPK` dose-override investigation sharpened the boundary:
the direct OM scalar override path can simulate the original Modelica class and
pass `simflags="-override ..."`, but OpenModelica only applies those overrides
to quantities that are actually overridable parameters or start values. It
cannot turn an internal input, protected value, structural value, or
equation-assigned variable into a modifiable parameter by command-line
override. In that investigation, `desk.Dose.miV` was documented as a model
input/equation-side quantity rather than a general safe override target; the
effective scalar smoke uses `desk.Dose.m` and must therefore be treated
separately from any dynamic input or table-consumption proof.

The current external `.experimentspec` VERSION: 1.1 path is intentionally
external-only and currently rejects internal sections such as `DYNAMIC_INPUT`.
Therefore expression inputs must not be added by simply enabling
`DYNAMIC_INPUT` in external specs.

## 2. Target Capability

Add safe, declarative expression-defined dynamic inputs for external model
control:

```text
.experimentspec VERSION: 1.2
  EXTERNAL_INPUT_TRAJECTORIES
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
  - explicit Modelica wrapper source locations;
  - future wrapper registry/spec objects;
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
doc/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md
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
- add a new external section, `EXTERNAL_INPUT_TRAJECTORIES`;
- reserve `EXTERNAL_INPUTS` as a possible later umbrella alias, not the first
  implementation name;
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

### 5.1 Problem Statement: Overrides Are Not Dynamic Inputs

Expression inputs for external Modelica models must not be treated as direct
overrides of arbitrary Modelica variables.

OpenModelica `-override` is suitable for true parameters and selected start
values that the compiler reports as modifiable. It is not a mechanism for
adding equations, connecting sources, changing protected or structural values,
or feeding an internal input signal. A dynamic or expression-defined input
requires a Modelica-side equation source, connector, or wrapper class.

Therefore every future external expression input must lower through exactly one
explicit path:

```text
A. scalar parameter override path
B. existing explicit wrapper path
C. planned wrapper-spec / wrapper-generation / wrapper-registry path
D. unsupported with clear diagnostics
```

Path A simulates the original `modelica_class` and uses
`parameter_overrides`. It is valid only for quantities OpenModelica can
actually override, and it is not dynamic input-trajectory consumption.

Path B simulates an explicit wrapper class, not the original model class. The
current proven example is:

```text
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
CombiTimeTableSmoke.TableSignal
inputFileName / inputTableName
```

Path C is a planned capability. It may introduce wrapper specs, a registry, and
eventually deterministic wrapper generation, but only after the hand-written
wrapper contract is documented and tested. Generated wrappers must be
reviewable artifacts under controlled paths, not hidden temporary runtime
source.

Path D is required when no overridable parameter, connector, or wrapper
contract exists. The system must reject the request with diagnostics instead
of silently substituting a variable name, generating untracked Modelica source,
or treating raw Modelica strings as user input.

### 5.2 Modelica Wrapper Architecture

The roadmap distinguishes two meanings of "wrapper":

- Python-side connection wrapper: Python code that builds `OMExternalCaseSpec`,
  `OMSimulationRequest`, parameter overrides, metadata, and provenance.
- Modelica wrapper class: a real Modelica class that instantiates or exposes
  a model and declares equations, sources, connectors, and parameters used by
  OpenModelica.

Dynamic/expression inputs require the second kind when they are not scalar
parameter overrides.

Initial source policy:

- hand-written, versioned generic or model-specific wrapper packages live under
  `core/models_mo/wrappers/<wrapper_or_model_name>/`;
- generic smoke wrappers use a clearly named generic subfolder;
- model-specific wrappers use a model-specific subfolder, for example
  `core/models_mo/wrappers/biCmpPK/`;
- wrappers are loaded as Modelica source and the wrapper class becomes the
  `modelica_class` simulated by Direct OM;
- PyxCybSim prepares table artifacts and passes wrapper parameters such as
  `inputFileName` and `inputTableName`;
- PyxCybSim does not modify CybSim source and does not inject
  `CombiTimeTable` into arbitrary user models.

Wrapper generation is not part of the first executable expression-input path.
If added later, it must be deterministic, reviewable, versioned, provenance
tracked, and written under explicit repository or artifact paths selected by a
wrapper artifact policy.

### 5.3 Wrapper Contract

Future wrapper specs or registry entries should record at least:

- `original_modelica_class`: the external model the user conceptually targets;
- `simulated_modelica_class`: the actual class passed to Direct OM;
- `wrapper_class`: the Modelica wrapper class, if different from the original;
- `wrapper_source_path`: the controlled wrapper package path;
- `wrapped_model_class`: the class instantiated inside the wrapper, if any;
- `target_input`: the external connector/input/parameter being driven;
- `binding_kind`: scalar override, table file parameter, generated wrapper, or
  unsupported;
- `table_source_type`: initially `CombiTimeTable`;
- `file_parameter_name`: for example `inputFileName`;
- `table_name_parameter_name`: for example `inputTableName`;
- `columns`: time column and value column mapping, initially column 1 time and
  column 2 scalar value;
- `table_name`: deterministic table name such as `u_in`;
- `scaling`: optional explicit scale/offset metadata, never implicit unit
  invention;
- `interpolation` and `extrapolation` intent;
- result variable mapping, aliases, units, and provenance;
- metadata proving whether Direct OM simulated the original model class or a
  wrapper class;
- OpenModelica load/simulate diagnostics and result-file provenance.

The wrapper contract is the boundary where expression inputs become external
Modelica execution. It must remain inspectable before simulation.

### 5.4 Safe Expression Input Lowering

Safe expression syntax stays in the PyxCybSim declarative layer. Expression
inputs must be lowered as follows:

```text
source expression
  -> inert AST
  -> static symbol/function/unit validation
  -> model-bound target validation
  -> explicit time grid
  -> sampled finite trajectory
  -> Modelica text table artifact
  -> wrapper parameter overrides
  -> Direct OM simulation of wrapper class
```

The first backend must not execute Python callables, `eval`, `exec`, imported
functions, raw Modelica expression strings, or arbitrary user-provided Modelica
fragments. Raw Modelica expression strings remain out of scope unless a later
design adds a separate, explicit, audited source-language contract.

### 5.5 Diagnostics Contract

Diagnostics must distinguish:

- scalar override validation failure;
- OpenModelica override rejection for a non-overridable value;
- table artifact preparation failure;
- wrapper registry/spec binding failure;
- wrapper package load failure;
- wrapper class not found;
- wrapper parameter override collision;
- simulation failure after a valid wrapper binding.

For dynamic/expression input failures, diagnostics should report:

- original model class;
- simulated model class;
- wrapper class and wrapper source path, if any;
- target connector/input/parameter;
- table file path and table name, if prepared;
- generated parameter overrides;
- generated `simulate(...)` command or normalized request fields;
- preserved OpenModelica logs and result-file provenance.

Attempts to drive non-overridable variables by `parameter_overrides` should be
rejected or classified as failed scalar override attempts, not reinterpreted as
dynamic expression inputs.

## 6. Proposed External Syntax Direction

Preferred first external syntax:

```text
VERSION: 1.2

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

Reserved later umbrella section name, not the first implementation target:

```text
VERSION: 1.2

EXTERNAL_INPUTS:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

The first implementation should use `EXTERNAL_INPUT_TRAJECTORIES`. The
reserved `EXTERNAL_INPUTS` spelling should remain invalid until a later design
chooses a broader input namespace. The expression target, `u_c`, must bind to a
known external model input or a known wrapper input contract. It must not be
inferred from output variable names.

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
```

Phase X3 validates the listed function set. `abs`, per-case parameters,
covariates, logical piecewise expressions, pulses, and event-producing
functions remain out of scope until a later evaluator/source-language phase
explicitly adds them.

## 7. Phased Roadmap

Recommended high-level order after the Phase 2C wrapper smoke is:

```text
W0 -> W1 -> W2 -> Phase 3 -> Phase 4 -> X1 -> X2 -> X3 -> X4 -> X5
   -> W3/X6 -> optional Phase 4R -> optional W4 -> W5 -> optional W6
```

The W-track makes Modelica wrapper support explicit before expression inputs
are connected to runtime execution. Phase 3/4 parallel-safety work remains
valuable, but wrapper contracts should be audited first so parallel isolation
can account for wrapper source, wrapper package loading, and table artifacts.
W3/W6 were not removed or skipped permanently; they are intentionally deferred
until X1-X5 provide a reviewed expression source, validation, lowering,
evaluator, and table-materialization contract. W4/W5/W6 are documented with
the wrapper track for coherence, but they remain later phases in the
recommended order.

Real Direct OM parallel execution is also intentionally deferred. Phase 4 is a
fake-first artifact-isolation prototype only. A separate optional Phase 4R
should be inserted only after W3/X6 has a concrete table/wrapper runtime path
to exercise, or earlier only if a user explicitly asks for real Direct OM
parallel execution as the dominant objective. Phase 4R must not block the
sequential expression-input MVP.

After Phase 9, the remaining external-layer block is expanded before broad
`.experimentspec` exposure:

```text
Phase 10   NONMEM workflow design
Phase 11   NONMEM workflow prototype
Phase 11R  Optional real R/PKNCA smoke
Phase 11O  Direct OM real process-isolated parallel execution
Phase 12   CybSim/OpenModelica model knowledge design
Phase 13   CybSim/OpenModelica model knowledge prototype
Phase 14   External .experimentspec expansion design
Phase 15   External .experimentspec expansion prototype
Phase 16   Final closure audit and handoff
```

The ordering intentionally places model knowledge and capability descriptors
before declarative expansion. External `.experimentspec` syntax should not
promise model-specific parameters, input targets, outputs, units, wrappers, or
generated-wrapper eligibility until those facts can be validated against a
stable catalog and wrapper capability layer. Automatic generated-wrapper
binding remains future-ready only and outside this block.

### Phase Completion And Roadmap Update Guard

Every future phase in this plan must be executed one phase at a time.

Required closeout after each implemented phase:

1. Stop after the requested phase is complete.
2. Write the final report for that phase.
3. Record the implemented phase status in this roadmap.
4. Update the recommended next phase and the ready-to-use prompt in section 9
   if the roadmap changed.
5. Do not begin the next phase in the same turn unless the user explicitly
   asks for that exact next phase in a new message.

This guard applies after context compaction too. If a resume/compaction occurs,
the agent must re-read the newest user request and this section before acting.
If the previous phase has already been closed, the agent must not execute the
next section 9 prompt automatically; it may only report the current status or
perform the single phase explicitly requested by the user.

### External Layer vNext Phase W0 - Direct OM Wrapper/Table Contract Audit

Objective:

Audit the current Direct OM scalar override, table writer, explicit wrapper,
and result provenance contracts after Phase 2C and the `biCmpPK` investigation.

Status:

Closed by this audit. W0 adds documentation/design updates only; it does not
implement parser, runtime, wrapper registry, or generated-wrapper behavior.

Scope:

- inspect `OMInputTrajectory` table preparation;
- inspect `build_om_input_trajectory_parameter_overrides(...)`;
- inspect `OMExternalCaseSpec.modelica_class` and `parameter_overrides`;
- inspect `CombiTimeTableSmoke.TableSignal`;
- inspect `biCmpPK` scalar override diagnostics;
- document what is proven, unsupported, and wrapper-dependent.

Contracts:

- no code changes;
- no new `.experimentspec` syntax;
- no new wrapper generation;
- scalar override and wrapper/table consumption remain separately classified.

Validation:

```powershell
git diff --check
rg -n "CombiTimeTable|tableOnFile|inputFileName|inputTableName|parameter_overrides|modelica_class" core/models_mo tests experiments/tutorial doc
```

Acceptance criteria:

- current wrapper/table behavior is documented as an explicit execution
  contract;
- the plan states that `om_input_trajectories.py` prepares tables but does not
  generate arbitrary wrappers;
- `biCmpPK` scalar override is documented as separate from dynamic input
  consumption.

Risks and mitigations:

- risk: future expression phases assume `-override` can drive arbitrary values;
  mitigation: W0 records the failure mode and required wrapper path.

Explicit exclusions:

- no parser, validator, runtime, or test implementation.

Dependencies:

- Phase 2C and the `biCmpPK` comparison note.

### External Layer vNext Phase W1 - Wrapper Contract And Registry IR

Status: implemented as an inert internal registry/spec layer.

Objective:

Define inert wrapper-spec and wrapper-registry objects for Direct OM without
executing or generating wrappers.

Scope:

- define wrapper source location policy;
- define the registry fields listed in the wrapper contract;
- define provenance for original class versus simulated wrapper class;
- define table source binding metadata;
- define diagnostics for unsupported connector/wrapper contracts.

Implemented files:

```text
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_registry.py
```

Contracts:

- registry/spec objects are inert data;
- the module remains internal and is not exported from `core.models_mo`;
- `scalar_parameter_override` specs simulate the original class directly;
- `explicit_table_file_wrapper` specs simulate the wrapper class and record the
  original class separately when present;
- `unsupported` specs record diagnostics without declaring runtime targets;
- the built-in registry includes `CombiTimeTableSmoke.TableSignal`;
- no OpenModelica execution;
- no wrapper generation;
- no `.experimentspec` integration;
- no raw Modelica strings.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_wrapper_registry.py
conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
git diff --check
```

Acceptance criteria:

- unit tests prove valid and invalid registry entries;
- registry entries distinguish original and simulated classes;
- unsupported targets produce structured diagnostics.
- generated wrappers and invalid wrapper parameter names are rejected.

Explicit exclusions:

- no runtime binding;
- no generated Modelica source;
- no expression parser.

Dependencies:

- W0.

### External Layer vNext Phase W2 - Explicit Wrappers As First-Class Direct OM Targets

Status: implemented as fake-tested Direct OM case/request binding.

Objective:

Allow existing explicit wrappers to be referenced as first-class Direct OM
targets through registry/spec metadata.

Implemented scope:

- bind a registry entry to `CombiTimeTableSmoke.TableSignal`;
- add `OMExternalCaseSpec.wrapper_spec` / `wrapper_spec_id`;
- resolve wrapper specs from the internal default registry during Direct OM
  case/request preparation;
- keep wrapper package sources explicit in metadata/provenance;
- prepare `modelica_text` table files;
- pass wrapper parameters through `parameter_overrides`;
- simulate the wrapper class rather than the conceptual original class for
  explicit table-file wrapper cases;
- preserve original-versus-wrapper provenance;
- reject missing, scalar-only, unsupported, mismatched, or parameter-incompatible
  wrapper bindings before runtime.

Implemented files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
tests/test_om_input_trajectories.py
```

Contracts:

- wrapper class, not original model class, is simulated for table-driven
  wrapper cases;
- `om_input_trajectories.py` still prepares artifacts only;
- wrapper parameter names are explicit and collision-checked;
- no automatic wrapper generation.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py tests/test_om_input_trajectories.py tests/test_om_wrapper_registry.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake tests verify wrapper class provenance and parameter overrides;
- optional real smoke passes or skips cleanly;
- attempts to bind a table trajectory without a wrapper contract are rejected.

Explicit exclusions:

- no `.experimentspec` parser or lowering changes;
- no internal dose/input compilation.

Dependencies:

- W1.

### External Layer vNext Phase W3 - Expression Lowering To Tables And Explicit Wrappers

Objective:

Connect validated expression-input lowering to table preparation and explicit
wrapper registry bindings.

Planned position:

After X1-X5. W3 is the first phase that should connect expression-input
artifacts to Direct OM wrapper execution. It should not start until the design
contract, VERSION: 1.2 parser/IR, static/model-bound validation,
backend-neutral lowering, evaluator, and table materialization have been
implemented and reviewed. W3 may be merged with or supersede X6 if the roadmap
decides that one combined wrapper-integration phase is clearer.

Scope:

- consume backend-neutral expression-input lowering from X4/X5;
- materialize table files through `OMInputTrajectory`;
- resolve wrapper registry entries;
- bind table file and table name parameters;
- simulate the wrapper class through Direct OM;
- collect numeric pre-plot comparisons and provenance.

Likely editable files:

```text
core/scenarios/experiment_specs/external_input_trajectories.py
core/scenarios/experiment_specs/lowering.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experiment_spec_external_execution.py
tests/test_om_external_runner.py
```

Contracts:

- safe expression syntax lowers to sampled table artifacts first;
- wrappers consume tables through explicit parameters;
- raw Modelica strings and Python callables remain invalid;
- provenance records expression source, table file, wrapper class, and
  simulated class.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py tests/test_experiment_spec_external_execution.py tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake execution proves generated expression tables become wrapper parameter
  overrides;
- optional real wrapper smoke confirms table consumption;
- no unsupported target is silently downgraded to scalar override.

Explicit exclusions:

- no wrapper generation;
- no direct OM parallel execution;
- no FMU input trajectories.

Dependencies:

- W2, X4, X5, and the Phase 3/4 artifact-isolation policy if expression
  execution can create per-case runtime files.

### External Layer vNext Phase W4 - Optional Deterministic Wrapper Generation

Objective:

Add wrapper generation only after explicit wrapper specs and runtime binding are
stable.

Implementation status:

Implemented after W3/X6 and X7 as an optional artifact-generation prototype.
W4 is still not required for the first expression-input MVP, because the
current runtime path continues to use existing explicit wrappers.

Implemented files:

```text
core/models_mo/wrapper_generation.py
tests/test_om_wrapper_generation.py
```

Implemented scope:

- renders one small approved `CombiTimeTable`-style package from structured
  generation data;
- writes `package.mo` plus `package.manifest.json` only below a
  caller-supplied output root;
- records generator version, source-spec metadata, checksum, generated files,
  generated-wrapper flags, and provenance;
- rejects invalid names, table metadata, unsupported interpolation/
  extrapolation, invalid result mappings, path escapes, and conflicting
  existing artifacts before rewriting source;
- does not register generated wrappers automatically and does not change
  Direct OM runtime binding.

Original planned position:

Optional after W3/X6. W4 is not required for the first expression-input MVP,
because the first runtime path should use existing explicit wrappers. Insert W4
only if real model-specific wrapper coverage requires deterministic generated
wrapper artifacts.

Scope:

- generate small Modelica wrapper packages from approved wrapper specs;
- write generated source under controlled artifact paths;
- record wrapper source path, checksum, generator version, and provenance;
- keep generated wrappers reviewable and reproducible.

Likely editable files:

```text
core/models_mo/wrapper_generation.py
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_generation.py
doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md
```

Contracts:

- generation is explicit and opt-in;
- no hidden temp-only source;
- no raw user Modelica fragments;
- generated source does not modify CybSim or user packages.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_wrapper_generation.py tests/test_om_wrapper_registry.py
git diff --check
```

Acceptance criteria:

- generated wrappers are deterministic byte-for-byte for a fixed spec;
- output paths are controlled and provenance tracked;
- invalid specs are rejected before source is written.

Explicit exclusions:

- no arbitrary wrapper generation for unknown models;
- no analytic expression-to-Modelica backend unless separately designed.

Dependencies:

- W1 through W3.

### External Layer vNext Phase W5 - Tutorial And Book-Ready Wrapper Examples

Objective:

Provide clear examples that distinguish scalar overrides from wrapper/table
dynamic inputs, table-first expression-input materialization, generated wrapper
artifacts, review artifacts, reviewed bindings, and optional runtime evidence.

Status:

Implemented as a tutorial/book-readiness phase. W5 does not change parser,
lowering, runner, registry, or OpenModelica runtime semantics.

Planned position:

After W3/X6 for expression-input examples. Existing scalar and generic
CombiTimeTable demos may be documented earlier, but a book-ready external
expression-input tutorial should wait until the lower parser/validation/
lowering/evaluator/wrapper path exists. Since W4/X8 wrapper generation is now
available as an optional artifact helper and X9/X10/X11/X12 provide review,
smoke, binding, and reviewed-binding smoke evidence, W5 classifies all current
example paths without promoting generated analytic wrappers to production or
default use.

Scope:

- scalar override example: `direct_om_bicmpk_dose_override_demo.py`;
- explicit wrapper/table dynamic input example:
  `direct_om_combitimetable_wrapper_demo.py`;
- table-first expression-input materialize-and-bind example:
  `external_expression_input_trajectory_wrapper_demo.py`;
- generated analytic wrapper runtime evidence example:
  `direct_om_analytic_expression_wrapper_demo.py`;
- reviewed analytic wrapper binding runtime evidence example:
  `direct_om_reviewed_expression_wrapper_binding_demo.py`;
- notebooks remain thin wrappers around scripts or reusable modules; W5 does
  not require notebook output churn;
- examples print stable classification fields such as `TUTORIAL_PATH`,
  original/simulated class, wrapper/generated package path when relevant,
  output variable, report path when relevant, and runtime-evidence status.

Contracts:

- scalar override smoke remains classified separately;
- wrapper/table smoke proves input trajectory consumption only for an explicit
  wrapper contract;
- table-first expression-input materialization remains fake-first and
  `run_external_experiment_spec(...)` remains blocked for
  `EXTERNAL_INPUT_TRAJECTORIES`;
- X8 generated wrappers remain opt-in artifacts;
- X9 reports remain validation artifacts;
- X10 and X12 runtime reports remain optional pass/skip/fail evidence for one
  smooth reviewed path;
- X11 reviewed bindings remain explicit request/case preparation, not
  automatic `.experimentspec` execution;
- no duplicated notebook simulation logic;
- optional real runtime skips cleanly.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_equivalence.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_generation.py
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_bicmpk_real_smoke.py tests/test_direct_om_combitimetable_wrapper_smoke.py tests/test_om_expression_wrapper_real_smoke.py tests/test_om_expression_wrapper_binding_real_smoke.py
```

Acceptance criteria:

- examples show the original class, simulated class, wrapper class or generated
  package path if any, output variable, report path when relevant, and runtime
  evidence status;
- documentation classifies scalar override, explicit wrapper/table input,
  table-first expression input, X8 artifact generation, X9 review, X10
  runtime smoke, X11 reviewed binding, and X12 runtime evidence;
- notebooks, if touched in a later pass, remain import-safe and contain no
  large outputs.

Explicit exclusions:

- no new backend semantics;
- no `.experimentspec` syntax beyond what lower phases have stabilized.

Dependencies:

- W3 and X6 for expression-input examples; existing scalar and wrapper demos
  may be documented earlier.

### External Layer vNext Phase W6 - Optional `.experimentspec` Integration Gate

Objective:

Open a narrow `.experimentspec` integration gate for `VERSION: 1.2`
`EXTERNAL_INPUT_TRAJECTORIES` only through the already implemented X5
table-materialization and X6 explicit-wrapper binding path.

Status:

Implemented as a fake-first, injectable runner integration. W6 does not change
parser grammar and does not add a new input language. It changes the external
execution branch so a validated/lowered external spec with
`EXTERNAL_INPUT_TRAJECTORIES` can execute only when table artifacts have an
explicit caller/runtime-owned output root.

Implemented scope:

- `run_external_experiment_spec(...)` now accepts optional
  `external_input_output_dir`;
- when a lowered external spec contains `EXTERNAL_INPUT_TRAJECTORIES`, W6
  requires `external_input_output_dir` or `EXTERNAL_RUNTIME working_directory`
  before any table artifact is written;
- W6 materializes expression-input tables with
  `materialize_external_input_trajectory_tables(...)` under an explicit
  `tables/` directory;
- W6 binds those tables with
  `bind_materialized_external_input_trajectory_tables_to_om_case(...)`;
- W6 executes the resulting explicit Direct OM wrapper case through
  `run_om_external_case_spec(...)`, using either the injected fake runner or
  the existing Direct OM runtime abstraction;
- request-visible `inputFileName` and `inputTableName` overrides are preserved
  in the `OMSimulationRequest`;
- run-result provenance records W6 integration, X5 materialization, X6
  binding, table paths, parameter overrides, and the fact that generated
  wrapper auto-binding remains disabled.

Contracts:

- do not add `DYNAMIC_INPUT` directly to external specs;
- VERSION: 1.2 is the gate for external expression inputs;
- expression inputs lower to table artifacts first;
- unsupported targets receive diagnostics rather than runtime improvisation;
- generated analytic wrappers remain caller-owned review/evidence artifacts,
  not automatic/default `.experimentspec` execution targets.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
```

Acceptance criteria:

- VERSION: 1.1 behavior remains unchanged;
- VERSION: 1.2 accepts only explicit external input declarations that already
  pass parser, validation, model binding, lowering, materialization, and
  wrapper-binding checks;
- parser rejects internal `DYNAMIC_INPUT` in external specs;
- lowering records wrapper classification;
- runner-facing fake tests prove that `run_external_experiment_spec(...)`
  reaches a fake OM runner only through X5/X6 and explicit artifact ownership.

Explicit exclusions:

- no new internal scenario input compilation;
- no dose-table-to-solver-input conversion;
- no raw Modelica strings;
- no mandatory sandbox OpenModelica execution;
- no generated analytic wrapper auto-registration, auto-binding, or default
  runtime selection.

Dependencies:

- W1 through W3 and X1 through X6.

### External Layer vNext Phase W7 - Guarded `.experimentspec` Table-First Runtime Smoke

Objective:

Add optional real OpenModelica runtime evidence for the narrow W6
`run_external_experiment_spec(...)` table-first `.experimentspec` path without
making OpenModelica part of mandatory sandbox validation.

Status:

Implemented as a guarded, skip-friendly `modelica` smoke and tutorial mode.

Implemented scope:

- `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`
  now exposes `run_runtime_smoke(...)` and `--runtime-smoke`;
- the smoke uses a `VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES` spec targeting
  `CombiTimeTableSmoke.TableSignal`;
- it calls `run_external_experiment_spec(...)` with explicit
  `external_input_output_dir`, so execution still flows through W6, X5 table
  materialization, and X6 explicit wrapper binding;
- it compares real Direct OM `y` output against the deterministic
  piecewise-constant runtime values derived from the X5 `modelica_text` table
  artifact and preserves the raw samples in the report;
- it writes
  `w7_experimentspec_table_first_runtime_smoke_report.json` under the
  caller/test output root with artifact paths, wrapper metadata, table
  provenance, parameter overrides, OpenModelica version when available,
  diagnostics, result-file provenance, raw sampled values, deterministic
  piecewise-constant runtime expected values, runtime values, tolerances, and
  pass/fail/skip status;
- `tests/test_experiment_spec_external_input_runtime_smoke.py` owns the
  optional `modelica` coverage.

Contracts:

- W7 does not change parser grammar, add `EXTERNAL_INPUTS`, add external
  `DYNAMIC_INPUT`, or add Python callables/raw Modelica expression execution;
- W7 does not register generated analytic wrappers, make analytic wrappers the
  default path, or change W4/X8/X9/X10/X11/X12 artifact/review/evidence
  boundaries;
- W7 proves one smooth, sampled, table-first `.experimentspec` path through an
  explicit wrapper. It is not a broad guarantee for discontinuous, branch-like,
  eventful, ZOH, solver-dependent, unit-ambiguous, or arbitrary Modelica
  model input behavior;
- fake/sandbox W6 tests remain the mandatory authority.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_experiment_spec_external_input_runtime_smoke.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no broad `.experimentspec` runtime expansion beyond the W6 table-first gate;
- no production/default generated analytic wrapper execution;
- no Direct OM parallel-runtime change.

### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

Status: implemented as documentation/design.

Objective:

Define direct OM concurrency boundaries after Phase 2C, including future
expression-generated table artifacts.

Rationale:

Expression inputs will produce additional runtime-owned table files. Parallel
safety should define session, working-directory, table-file, result-file, and
cleanup isolation before new external syntax starts generating those artifacts.

Implemented scope:

- direct OM sequential execution remains the stable supported policy;
- thread-based and shared-session real OpenModelica parallelism are rejected;
- any future true parallel prototype must use process-isolated workers and one
  OpenModelica session per worker;
- per-case working directories, result prefixes, runtime-active table files,
  W2 wrapper metadata, timeout boundaries, Windows cleanup, and diagnostics
  are specified;
- optional real smoke remains marked `modelica` / `integration` and
  skip-friendly.

Editable files:

```text
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md
doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md
doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md
MARKED_TESTS_MANIFEST.md
```

Contracts:

- no implementation of parallel execution;
- no expression-input syntax;
- design must account for future table artifacts from expression inputs.
- generated wrapper source remains out of scope;
- external execution remains external.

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
- design recommends the next implementation phase.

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

- Phase 2C, W0, W1, and W2.

### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

Objective:

Prototype the conservative isolation policy accepted in Phase 3.

Status:

Implemented as a fake-first prototype. Stable Direct OM execution remains
sequential.

Scope:

- per-case working directory enforcement;
- result prefix/file isolation;
- runtime-owned table file isolation;
- fake-first batch tests;
- optional marked real OM smoke only if Phase 3 allows it.

Implemented scope:

- added explicit `OMExternalExecutionPolicy.parallel_mode`;
- kept `parallel_mode="sequential"` and `max_workers=1` as the stable default;
- added `parallel_mode="process_isolated_prototype"` as an opt-in
  validation-only mode;
- added `validate_om_external_parallel_safety(...)` for fake-first artifact
  collision diagnostics;
- reject process-isolated prototype dispatch before OpenModelica is run;
- reject injected shared `OMDirectRuntimeBackend` objects in the prototype
  mode;
- diagnose duplicate resolved working directories;
- diagnose duplicate result prefixes inside a resolved working directory;
- diagnose input trajectory cases without deterministic per-case table
  ownership;
- preserve sequential case ordering, fail-fast behavior, cleanup diagnostics,
  W2 wrapper metadata, and existing table-file behavior.

Contracts:

- expression-generated tables are not implemented, but the artifact policy
  must be compatible with them;
- current `OMInputTrajectory` table behavior remains backward compatible.
- no real Direct OM parallel execution is implemented or claimed;
- fake tests prove request/artifact isolation only.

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
- process-isolated prototype mode never shares a real OM backend/session and
  never starts real parallel OpenModelica execution.

Explicit exclusions:

- no VERSION: 1.2 parser work;
- no expression input syntax;
- no internal scenario input compilation.

### External Layer vNext Phase 4R - Optional Real Direct OM Process-Isolated Parallel Execution

Objective:

Implement real Direct OM process-isolated parallel execution only after the
fake-first Phase 4 isolation checks and a concrete wrapper/table runtime path
are stable.

Planning status:

Deferred. Phase 4R is not the next recommended phase. It should normally come
after W3/X6, because real parallel testing should exercise the same
runtime-active table files, wrapper specs, per-case working directories, and
result-file provenance that expression inputs will use. It may be inserted
earlier only if a user explicitly prioritizes real Direct OM parallel execution
over the expression-input MVP.

Scope:

- one worker process per concurrent case;
- one OpenModelica/OMPython session per worker process;
- no shared `OMDirectRuntimeBackend`, `OMSessionController`, or OMPython
  session across workers;
- deterministic per-case working directories;
- unique result prefixes;
- case-local `modelica_text` table files;
- preserved W2 wrapper metadata and Phase 4 artifact diagnostics;
- optional marked real smoke using the tiny `CombiTimeTableSmoke.TableSignal`
  wrapper before any claim of real parallel support.

Likely editable files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
tests/test_om_external_runner.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
MARKED_TESTS_MANIFEST.md
```

Contracts:

- stable default remains sequential;
- real parallel execution is opt-in;
- no thread-based real OpenModelica execution;
- no shared-session real OpenModelica execution;
- fake tests must prove worker request construction before real smoke;
- optional real smoke must be marked `modelica` and `integration`;
- failures must preserve per-case diagnostics and logs.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
git diff --check
```

Acceptance criteria:

- sequential behavior remains unchanged;
- real parallel path is explicitly opt-in;
- shared backend/session injection is rejected;
- concurrent cases use independent processes and independent OM sessions;
- output order and partial failure semantics are deterministic;
- optional real smoke passes or skips cleanly.

Explicit exclusions:

- no `.experimentspec` syntax;
- no expression parser/evaluator changes;
- no wrapper generation;
- no PyFMI, R/PKNCA, NONMEM, or internal scenario input compilation.

Dependencies:

- Phase 4;
- preferably W3/X6, unless real parallel execution is explicitly prioritized
  as its own objective.

### External Layer vNext Phase X1 - External Expression Inputs Design Contract

Objective:

Convert the attached expression-input plan into a repository design document.

Status:

Closed as a design/documentation phase. X1 created
`doc/pyxcybsim_external_model_expression_inputs_design.md`, recorded the
source/AST/validation/lowering/wrapper/provenance contracts, and did not add
parser, runtime, evaluator, wrapper-generation, or OpenModelica execution
behavior.

Scope:

- use section name `EXTERNAL_INPUT_TRAJECTORIES`;
- keep `EXTERNAL_INPUTS` reserved but invalid in the first parser phase;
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
- depend on W0/W1 wrapper-contract decisions and W2 first-class wrapper
  binding before parser work begins.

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

- pressure to implement reserved `EXTERNAL_INPUTS` before its broader
  namespace semantics are designed;
- mismatch between internal `DYNAMIC_INPUT` and external input trajectories.

Mitigations:

- keep `EXTERNAL_INPUT_TRAJECTORIES` as the first parser target;
- reject reserved `EXTERNAL_INPUTS` until a later design approves it;
- document that internal `DYNAMIC_INPUT` is not reused.

### External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR

Objective:

Parse external expression input declarations into inert source IR only.

Status: implemented. Phase X2 added `ExternalInputTrajectoryDecl`,
`ExternalExperimentDecl.input_trajectories`, parser support for external
`VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`, parser-level rejection for
reserved `EXTERNAL_INPUTS`, continued rejection of external `DYNAMIC_INPUT`,
and parser-level rejection for callable/import/eval/raw-Modelica markers. It
did not add validation, lowering, expression evaluation, table materialization,
wrapper binding, Direct OM request construction, or OpenModelica execution.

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
- add `EXTERNAL_INPUT_TRAJECTORIES`;
- keep `EXTERNAL_INPUTS` rejected until explicitly designed;
- do not permit internal `DYNAMIC_INPUT` in VERSION: 1.2 external specs;
- parse expression text into inert declarations;
- preserve source text and referenced names;
- preserve target names as declarations only until model/wrapper binding;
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

Status:

Implemented as static validation plus inert model-bound wrapper-contract
validation. X3 added VERSION: 1.2 external validation, approved policy checks,
safe expression source validation, dimensional checks for time-dependent
functions, declared source-unit compatibility checks, and wrapper-spec/target
checks against the existing Direct OM wrapper registry. It did not add
expression evaluation, sampling, backend-neutral lowering, table
materialization, wrapper binding, Direct OM request construction, or
OpenModelica execution.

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
- Direct OM external input trajectories require an OpenModelica wrapper spec
  before model-bound validation can accept dynamic input targets.
- The built-in `combitimetable_smoke.table_signal` wrapper spec validates
  `CombiTimeTableSmoke.TableSignal` with target/table name `u_in`.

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
- missing, unknown, mismatched, or unsupported wrapper specs are rejected at
  model-bound validation;
- existing VERSION: 1.1 external specs remain unchanged.

Explicit exclusions:

- no sampled values;
- no table materialization;
- no callables;
- no raw Modelica.

### External Layer vNext Phase X4 - Backend-Neutral Lowering

Status: implemented as inert external execution lowering.

Objective:

Lower validated expression inputs to a backend-neutral runtime specification.

Implemented editable files:

```text
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/__init__.py
tests/test_experiment_spec_external_execution.py
```

Implemented scope:

- added `LoweredExternalInputTrajectorySpec`;
- added `LoweredExternalExperiment.input_trajectories`;
- preserved target input, expression source, referenced names, source unit,
  kind, sample policy, interpolation, extrapolation, wrapper spec id, metadata,
  binding metadata, and provenance;
- records table-first/wrapper-required status, table materialization deferred,
  Direct OM parameter override preparation deferred, and runtime binding
  deferred;
- records declared model class and resolved wrapper metadata when the existing
  wrapper registry can resolve `wrapper_spec_id`;
- `run_external_experiment_spec(...)` now refuses runtime execution for lowered
  expression-input declarations until evaluator/table/runtime binding phases
  exist;
- specs without `EXTERNAL_INPUT_TRAJECTORIES` keep existing external runner
  behavior.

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
- no Direct OM wrapper parameter binding;
- no OpenModelica execution.

### External Layer vNext Phase X5 - Expression Evaluator And Table Materialization

Objective:

Evaluate lowered expression inputs on a declared grid and write deterministic
table artifacts.

Status: implemented. Phase X5 adds inert materialization only. It samples the
validated expression AST on the declared `EXTERNAL_RUNTIME` simulation grid and
writes one deterministic `modelica_text` table per external expression input.
It does not bind wrapper parameters into Direct OM runtime requests and does
not execute OpenModelica.

Likely editable files:

```text
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/external_input_trajectories.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/__init__.py
core/models_mo/om_input_trajectories.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experiment_spec_external_execution.py
tests/test_experiment_spec_ir.py
tests/test_om_input_trajectories.py
```

Implemented scope:

- added `MaterializedExternalInputTrajectory`;
- added `materialize_external_input_trajectory_tables(...)`;
- evaluates only the PyxCybSim-owned expression AST through
  `evaluate_scalar_expr(...)`;
- adds `sin`, `cos`, and `tan` to the trusted AST evaluator because those
  functions were already part of the external expression-input validation
  contract;
- samples `sample = simulation_grid` from `EXTERNAL_RUNTIME` using
  `number_of_intervals` or `output_interval`;
- evaluates `time` in the declared runtime time unit;
- writes table time in seconds for the first Direct OM table backend;
- converts sampled values to the declared `unit` when present;
- writes deterministic Phase 2B/2C `modelica_text` files through
  `prepare_om_input_trajectory_files(...)`;
- records source expression, source/grid/table units, sampled source times,
  table times, table path, table name, wrapper spec id, and wrapper metadata in
  provenance;
- preserves `runtime_binding_prepared = False`,
  `parameter_overrides_prepared = False`, and
  `backend_runtime_invoked = False`;
- `run_external_experiment_spec(...)` still refuses expression-input specs
  before runtime.

Contracts:

- expression evaluator uses trusted AST only;
- no Python source evaluation;
- all sampled values must be finite;
- units must be enforced before numeric table output;
- table format is Phase 2B/2C `modelica_text` unless explicitly revised.
- materialized artifacts are inert until X6/W3 binds them to explicit wrapper
  parameters.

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
- specs without `EXTERNAL_INPUT_TRAJECTORIES` keep existing behavior.

Explicit exclusions:

- no OpenModelica execution required;
- no Direct OM wrapper parameter binding;
- no Direct OM runtime request construction for expression inputs;
- no analytic Modelica wrapper generation;
- no discontinuity/event insertion.

### External Layer vNext Phase X6 - Direct OM Wrapper Integration Through Tables

Objective:

Connect expression-generated table artifacts to explicit direct OM wrapper
execution.

Status: implemented.

Implemented scope:

- added a caller-owned `input_trajectory_files` path on `OMExternalCaseSpec`
  for already materialized `OMInputTrajectoryFile` artifacts;
- added `BoundExternalInputTrajectoryOMCase`;
- added
  `bind_materialized_external_input_trajectory_tables_to_om_case(...)`;
- binds Phase X5 `MaterializedExternalInputTrajectory` artifacts only through
  explicit `explicit_table_file_wrapper` registry specs;
- creates a Direct OM case that simulates the wrapper class rather than the
  declared original class;
- preserves original model class, declared model class, simulated wrapper
  class, wrapper source path, wrapper spec id, table path, table name, units,
  expression source, sampled grid, and cleanup policy provenance;
- maps table file path and table name through existing
  `build_om_input_trajectory_parameter_overrides(...)`;
- lets fake Direct OM runners observe `inputFileName` and `inputTableName` on
  `OMSimulationRequest.parameter_overrides`;
- keeps `run_external_experiment_spec(...)` blocked for specs with
  `EXTERNAL_INPUT_TRAJECTORIES` until callers explicitly materialize and bind
  tables;
- does not generate Modelica wrappers, rewrite Modelica source, run
  OpenModelica in mandatory tests, add direct OM parallel execution, add
  external `EXTERNAL_INPUTS`, add external `DYNAMIC_INPUT`, add PyFMI/FMU
  trajectory support, or couple to internal input compilation.

Likely editable files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/om_wrapper_registry.py
tests/test_om_external_runner.py
tests/test_experiment_spec_external_execution.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Contracts:

- fake backend verifies file path/table name overrides;
- wrapper registry/spec metadata identifies original class versus simulated
  wrapper class;
- per-case artifacts are isolated by Phase 3/4 policy;
- optional real OM smoke remains marked `modelica`;
- table artifacts require an explicit wrapper/table-file binding;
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
- provenance records original model class, simulated wrapper class, wrapper
  source path, table file path, and table name;
- attempts to execute a table artifact without a wrapper contract are rejected;
- optional real wrapper smoke passes or skips cleanly;
- specs without expression inputs keep prior behavior.

Explicit exclusions:

- no direct OM parallel implementation;
- no PyFMI or FMU input trajectories.
- no automatic conversion of scalar override declarations into dynamic inputs.

### External Layer vNext Phase X7 - Tutorial And Notebook Visibility

Objective:

Add guarded tutorial material only after the table path is stable.

Status:

Implemented as a fake-first tutorial visibility phase.

Implemented files:

```text
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
tests/test_experiment_spec_external_input_trajectories.py
doc/pyxcybsim_external_layer_documentation_index.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md
```

Contracts:

- tutorial calls reusable Python functions;
- notebook contains no duplicated simulation logic;
- ordinary tutorial execution uses request inspection and a fake Direct OM
  runner, so OpenModelica is not required;
- no large saved outputs;
- `run_external_experiment_spec(...)` remains blocked for specs with
  `EXTERNAL_INPUT_TRAJECTORIES` until callers explicitly materialize and bind
  tables.

Implemented scope:

- adds a minimal external `VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`
  tutorial source in the script;
- validates, prepares/lowers, materializes deterministic `modelica_text` table
  artifacts through the X5 helper, and binds them to
  `CombiTimeTableSmoke.TableSignal` through the X6 helper;
- prints table path, table name, wrapper spec id, declared/original/simulated
  Modelica class metadata, wrapper source path, and generated
  `inputFileName`/`inputTableName` overrides;
- uses a fake Direct OM runner for sandbox-safe request visibility;
- the thin notebook imports and calls the script helper and previews the table
  artifact;
- no optional real OpenModelica mode or marked runtime test was added in X7.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs --cells
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --clear-first --inplace
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

Acceptance criteria:

- script/notebook are import-safe;
- ordinary execution has no OpenModelica dependency;
- no ordinary CI dependency on OpenModelica;
- tutorial stays distinct from the `biCmpPK` scalar override smoke.

### External Layer vNext Phase X8 - Optional Analytic Modelica Wrapper Generation

Status:

Implemented as an opt-in generated-artifact helper. Phase X8 adds
`core.models_mo.expression_wrapper_generation` plus shared W4 artifact-writing
composition in `core.models_mo.wrapper_generation`. It renders a narrow,
trusted expression AST subset to deterministic generated Modelica wrapper
source, writes `package.mo` plus `package.manifest.json` below a
caller-supplied output root, and records generator, time-conversion, unit
normalization, checksum, and provenance metadata. It does not register, bind,
execute, or promote generated wrappers automatically.

Objective:

Add a second backend policy only after the table path and W4 wrapper-generation
artifact policy are stable.

Contracts:

- AST-to-Modelica translation only;
- generated source follows the W4 deterministic wrapper artifact contract;
- no raw user Modelica strings;
- generated wrapper source is deterministic;
- time-unit conversion is explicit;
- analytic-vs-table equivalence is not claimed by generation and is deferred
  to a separate approved smooth-case review phase.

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
- no parser grammar, `.experimentspec`, runtime, registry, or binding changes;
- no mandatory OpenModelica validation;
- no guarantee for discontinuous, branch-like, or unit-ambiguous expressions.

### External Layer vNext Phase X9 - Analytic Wrapper Equivalence Review Harness

Objective:

Add a fake-first review/equivalence harness for the approved smooth expression
subset rendered by X8, comparing the analytic Modelica expression metadata
against the X5 table-materialization path on deterministic time grids before
any future runtime smoke or binding phase.

Contracts:

- generated analytic wrappers remain optional review artifacts;
- equivalence reports are validation artifacts, not runtime requests;
- only smooth, dimensionally explicit expressions may be compared;
- discontinuity helpers, branch-like expressions, unsupported functions, and
  missing unit/time metadata remain rejected;
- table-first X5/X6 execution and `run_external_experiment_spec(...)`
  rejection for `EXTERNAL_INPUT_TRAJECTORIES` remain unchanged;
- no mandatory OpenModelica execution and no automatic registry/binding.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_equivalence.py
```

Explicit exclusions:

- no runtime execution of analytic wrappers;
- no real OpenModelica smoke by default;
- no claim of equivalence for discontinuous, eventful, ZOH, or
  unit-ambiguous expressions;
- no changes to parser grammar, external `.experimentspec` execution, or Direct
  OM parallel policy.

Implementation result:

Phase X9 adds:

```text
core/models_mo/expression_wrapper_equivalence.py
tests/test_om_expression_wrapper_equivalence.py
```

The X9 helper accepts an X8 analytic wrapper generation spec and explicit
sampling metadata, checks time/unit metadata, evaluates the trusted AST through
the table-materialization evaluator, evaluates the same AST through the X8
numeric normalization semantics, and emits a deterministic report with sample
grid, tolerances, max absolute/relative differences, pass/fail status, and
validation-only provenance.

X9 intentionally does not:

- parse raw Modelica or raw expression strings;
- write, register, bind, or execute generated wrappers;
- change X5 materialization, X6 binding, or `.experimentspec` runtime
  rejection;
- claim equivalence for discontinuous, eventful, ZOH, or unit-ambiguous
  expressions.

### External Layer vNext Phase X10 - Guarded Analytic Wrapper Runtime Smoke

Objective:

Add an optional, marked real OpenModelica smoke for one already-reviewed X8/X9
analytic wrapper artifact, comparing runtime output against the X9 review
samples without making analytic wrappers a default execution path.

Contracts:

- X10 may run only behind explicit optional Modelica/runtime availability
  checks;
- generated analytic wrappers remain caller-controlled artifacts, not
  repository Modelica source;
- runtime smoke coverage is evidence for one approved wrapper class, not a
  general proof for arbitrary analytic wrappers;
- X10 must not auto-register generated wrappers, bind `.experimentspec`
  declarations, or change table-first X5/X6 execution.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_real_smoke.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim for discontinuous, eventful, ZOH, or unit-ambiguous expressions.

Implementation result:

Phase X10 adds:

```text
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py
tests/test_om_expression_wrapper_real_smoke.py
```

The X10 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 deterministic equivalence
report, and then runs a real Direct OM smoke only when OpenModelica/OMPython
resources are available. The runtime smoke loads the generated
`GeneratedExpressionWrappers.AnalyticSignal` package, simulates the generated
`y` output on the same deterministic sample grid, compares those values against
the X9 trusted table-materialization samples, and writes
`x10_runtime_smoke_report.json` with artifact paths, manifest/checksum
provenance, generator/review versions, tolerances, max absolute/relative
runtime differences, pass/fail/skip status, runtime diagnostics, result-file
provenance, and OpenModelica version when available.

X10 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

### External Layer vNext Phase X11 - Reviewed Analytic Wrapper Binding Contract

Objective:

Add the smallest explicit, fake-first binding contract needed to prepare a
Direct OM case/request target for a caller-owned analytic wrapper artifact that
has X8 generation provenance, a passing X9 review report, and optional X10
runtime-smoke evidence.

Contracts:

- X11 validates caller-owned artifact metadata, manifest/checksum files, X9
  pass status, and optional X10 pass/skip status before preparing a request;
- X11 carries X8/X9/X10 provenance into case/request metadata so the prepared
  Direct OM target is inspectable before any runtime action;
- generated analytic wrappers remain caller-controlled artifacts loaded through
  explicit request metadata, not automatically registered repository packages;
- X11 must not execute OpenModelica, change parser grammar, or make
  `.experimentspec` expression inputs execute automatically.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim that X10 evidence authorizes automatic production execution.

Implementation result:

Phase X11 adds:

```text
core/models_mo/expression_wrapper_binding.py
tests/test_om_expression_wrapper_binding.py
```

The X11 helper defines an internal reviewed analytic wrapper binding spec and
prepared-binding report. It accepts caller-owned X8 artifact metadata, a
passing X9 equivalence-review report, and optional X10 runtime-smoke metadata;
checks wrapper class, output variable, time/output units, unit-normalization
metadata, manifest/checksum consistency, review flags, and runtime-smoke
pass/skip consistency; then prepares an `OMExternalCaseSpec` plus
`OMSimulationRequest` that load the generated wrapper package through explicit
request metadata.

X11 intentionally does not:

- run OpenModelica;
- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs.

### External Layer vNext Phase X12 - Guarded Reviewed Binding Runtime Smoke

Objective:

Add optional real OpenModelica runtime evidence for one X11-prepared reviewed
analytic wrapper binding, while keeping generated wrappers caller-controlled,
unregistered, and outside automatic `.experimentspec` execution.

Contracts:

- X12 constructs one X8 analytic wrapper artifact under a caller/test-owned
  output root, obtains a passing X9 review report, prepares an X11 reviewed
  binding, and only then attempts Direct OM runtime execution;
- runtime execution uses the `OMSimulationRequest` prepared by the X11 binding
  path and compares output values against the X9 deterministic samples;
- the smoke is optional, marked `modelica`, skip-friendly, and outside normal
  sandbox validation;
- X12 records pass/fail/skip evidence without making analytic wrappers the
  default runtime path, auto-registering generated wrappers, or changing
  `.experimentspec` runtime behavior.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_binding_real_smoke.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim that an X11 reviewed binding authorizes automatic production use.

Implementation result:

Phase X12 adds:

```text
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py
tests/test_om_expression_wrapper_binding_real_smoke.py
```

The X12 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, prepares
an X11 reviewed analytic wrapper binding, and optionally simulates the
resulting X11-prepared `OMSimulationRequest` when OpenModelica/OMPython
resources are available. The deterministic X12 report is written as
`x12_reviewed_binding_runtime_smoke_report.json` and includes artifact paths,
manifest/checksum provenance, X9 review metadata, X11 binding/request
metadata, runtime diagnostics, result-file provenance, tolerances, runtime
values, and OpenModelica version when available.

X12 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

## 8. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 15 - External .experimentspec Expansion Prototype
```

Reason:

Phase 14 adds
`doc/pyxcybsim_external_experimentspec_expansion_design.md`, a
documentation-only design for broader external `.experimentspec` expansion.
It keeps current `VERSION: 1.1` behavior stable, keeps `VERSION: 1.2` as the
gate for `EXTERNAL_INPUT_TRAJECTORIES`, and recommends a narrow Phase 15
fake-first implementation slice around optional `EXTERNAL_MODEL.model_knowledge_id`,
model-bound diagnostics against the inert model-knowledge catalog and wrapper
registry, lowered provenance, and non-conversion guardrails.

The next item in the expanded roadmap is Phase 15, a fake-first prototype. It
should implement only the accepted design subset and must not turn model
knowledge, wrapper capability, generated-wrapper eligibility, PKNCA/NONMEM
artifacts, Direct OM parallelism, or optional runtime evidence into automatic
runtime binding.

## 9. Ready-To-Use Prompt For Recommended Following Phase

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/action-plan-roadmap.prompt.md

Task:
Produce External Layer vNext Phase 15 - External .experimentspec Expansion
Prototype.

Execute only Phase 15 in this turn. This is a fake-first implementation phase
for the accepted Phase 14 subset.
After the final report, update section 9 of
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md` with the
recommended Phase 16 prompt, then stop. Do not begin the following phase
in the same turn. After context compaction, re-read the newest user request and
the Phase Completion And Roadmap Update Guard before acting.

Context:
External Layer vNext Phase 14 produced
`doc/pyxcybsim_external_experimentspec_expansion_design.md`, a design-only
authority for the next external `.experimentspec` expansion. Phase 14
recommends a narrow Phase 15 prototype:

- optional `EXTERNAL_MODEL.model_knowledge_id`;
- model-bound validation against `default_om_model_knowledge_catalog()` and
  `default_om_wrapper_registry()`;
- stronger diagnostics for known, unknown, unsupported, source-observed, and
  non-binding generated-wrapper-eligible targets;
- lowered external provenance/request metadata that remains inert and
  fake-first;
- explicit tests proving current V1.1/V1.2 behavior and reserved future routes
  remain guarded.

External Layer vNext Phase 13 implemented the fixture-first inert
CybSim/OpenModelica model knowledge prototype in
`core/models_mo/om_model_knowledge.py`, with sandbox tests in
`tests/test_om_model_knowledge.py`. Treat this catalog as PyxCybSim-owned
validation evidence.

The remaining roadmap order is:
Phase 15 fake-first external `.experimentspec` expansion prototype, then Phase
16 final closure audit.

Phase 15 exists because Phase 14 has now decided the first safe declarative
expansion boundary: enrich the existing external branch with inert
model-knowledge references and diagnostics before considering any broader
syntax, generated-wrapper binding, or runtime execution expansion.

The key repository to inspect and extract source-backed knowledge from is
still `CybSim/`, but Phase 14 should treat existing Phase 13 descriptors as
the PyxCybSim-owned knowledge source for declarative design. Keep `CybSim/`
read-only and do not modify Modelica source.

Current contracts to preserve:
1. External execution remains external and separate from internal scenario
   lowering/execution.
2. Current external `.experimentspec` V1.1 behavior remains unchanged unless a
   Phase 15 test intentionally proves a backward-compatible metadata-only
   extension.
3. Model knowledge is inert metadata; it does not execute OpenModelica during
   sandbox validation or at import time.
4. Wrapper capability, model knowledge, and concrete wrapper binding must be
   distinct concepts.
5. Generated-wrapper eligibility is not automatic generated-wrapper binding.
6. Unsupported targets must produce diagnostics rather than speculative
   runtime behavior.
7. Direct OM sequential execution remains the stable default; Phase 11O
   process-isolated parallelism remains explicit opt-in.
8. Phase 15 must not add runtime execution binding beyond existing fake-first
   external paths and request preparation.
9. Do not auto-register generated wrappers, auto-bind generated wrappers,
   generate source at runtime, modify CybSim source, or infer targets from
   output names.
10. Do not change PKNCA/NONMEM, FMU, stochastic execution, expression-input,
    dataset/export, metrics, solver, ZOH, state-jump, time, or event semantics.

Phase 15 objective:
Implement the accepted fake-first subset from
`doc/pyxcybsim_external_experimentspec_expansion_design.md`.

The prototype should implement at least:
- optional `model_knowledge_id` on `EXTERNAL_MODEL`;
- parser/IR preservation of the new optional field;
- static validation for safe shape/version compatibility;
- model-bound validation that resolves explicit model-knowledge ids and, when
  omitted, may use unique model-class lookup where already supported by the
  catalog;
- model-class mismatch diagnostics for direct OM/OpenModelica specs;
- diagnostics for external variables and runtime overrides when model
  knowledge records known, unknown, source-observed, unsupported, scalar
  override, wrapper-capable, or generated-wrapper-eligible targets;
- lowered external metadata/provenance carrying resolved descriptor identity
  without changing backend execution;
- tests proving generated-wrapper eligibility is not binding and wrapper specs
  remain the concrete reviewed route;
- tests proving current `VERSION: 1.1` and `VERSION: 1.2`
  `EXTERNAL_INPUT_TRAJECTORIES` behavior remains compatible.

Likely editable files:
- `core/scenarios/experiment_specs/ir.py`;
- `core/scenarios/experiment_specs/parser.py`;
- `core/scenarios/experiment_specs/validator.py`;
- `core/scenarios/experiment_specs/model_binding.py`;
- `core/scenarios/experiment_specs/external_execution.py` only if lowered
  provenance/request metadata needs to carry resolved model-knowledge identity;
- `core/scenarios/experiment_specs/__init__.py` only if new public helper names
  are introduced;
- focused tests under `tests/test_experiment_spec_external_parser.py`,
  `tests/test_experiment_spec_external_validator.py`,
  `tests/test_experiment_spec_model_binding.py`,
  `tests/test_experiment_spec_external_execution.py`, and, if needed,
  `tests/test_experiment_spec_external_input_trajectories.py`;
- `doc/pyxcybsim_external_layer_vnext_roadmap.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`;
- `doc/pyxcybsim_external_layer_documentation_index.md`;
- `doc/pyxcybsim_external_layer_book_integration.md` if the book-facing
  future-work/status section changes;
- `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md` section 9 only
  for the following recommended prompt.

Read-only context:
- `.github/copilot-instructions.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/action-plan-roadmap.prompt.md`;
- `doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md`;
- `doc/pyxcybsim_external_layer_vnext_roadmap.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`;
- `doc/pyxcybsim_external_layer_documentation_index.md`;
- `doc/pyxcybsim_external_layer_book_integration.md`;
- `doc/pyxcybsim_external_experimentspec_expansion_design.md`;
- `doc/pyxcybsim_external_experimentspec_integration_design.md`;
- `doc/pyxcybsim_external_experimentspec_runner_semantics.md`;
- `doc/pyxcybsim_external_model_expression_inputs_design.md`;
- `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md`;
- `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`;
- `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`;
- `core/models_mo/om_model_knowledge.py`;
- `tests/test_om_model_knowledge.py`;
- `core/models_mo/om_wrapper_registry.py`;
- `tests/test_om_wrapper_registry.py`;
- `core/scenarios/experiment_specs/`;
- `tests/test_experiment_spec_external_parser.py`;
- `tests/test_experiment_spec_external_validator.py`;
- `tests/test_experiment_spec_external_execution.py`;
- `tests/test_experiment_spec_external_input_trajectories.py`;
- `CybSim/package.mo`;
- `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo`;

Constraints:
- Implement only the Phase 14 accepted fake-first subset.
- Do not add or change `.experimentspec` source examples or tutorial scripts
  unless a focused test fixture string in `tests/` needs the new field.
- Do not execute OpenModelica as part of Phase 15 ordinary validation.
- Do not edit Modelica source under `core/models_mo/wrappers/` or `CybSim/`.
- Wrapper capability, model knowledge, and concrete wrapper binding must remain
  distinct.
- Do not edit `core/models_mo/om_model_knowledge.py` or
  `core/models_mo/om_wrapper_registry.py` unless Phase 15 discovers a small
  descriptor/metadata bug required by the new validation tests.
- Do not add Direct OM parallel syntax, executable PKNCA/NONMEM syntax,
  PyFMI support, automatic generated-wrapper binding, runtime source
  generation, raw Modelica fragments, Python callables, or internal
  `DYNAMIC_INPUT` external support.
- Do not change dataset/export/metrics semantics or solver/ZOH/state-jump/time
  semantics.

Deliverable:
- implement the minimal parser/IR/static-validation/model-bound-validation/
  lowering-provenance subset from Phase 14;
- add focused sandbox tests for accepted, rejected, and preserved behavior;
- update roadmap/debt/index/book-facing docs to record Phase 15 prototype
  status and preserve the remaining order: Phase 16 closure;
- keep Phase 15 from claiming real runtime, generated-wrapper, PKNCA/NONMEM,
  FMU, stochastic, dataset/export, or metrics behavior that was not
  implemented;
- update section 9 with the recommended Phase 16 prompt after the final report.

Validation:
- conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_model_binding.py tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_input_trajectories.py tests/test_om_model_knowledge.py tests/test_om_wrapper_registry.py
- rg -n "model knowledge|capability|wrapper binding|generated-wrapper|OpenModelica|CybSim|experimentspec|process_isolated|PKNCA|NONMEM" core tests doc
- git diff --check
- git status --short

Final report:
List affected layers, files inspected/changed, the Phase 15 implemented
behavior, explicit non-implementation boundaries, how Phase 13 model knowledge
and wrapper capabilities are used only as validation evidence, preserved
Direct OM/R/PKNCA/NONMEM/FMUs/stochastic/dataset/export/metrics semantics,
validation commands with exit codes, search classifications, and the
recommended next phase after Phase 15.
```
## 10. Resolved Decisions For Phase X1/W6

W0 resolves these decisions before parser/runtime work:

1. Use `EXTERNAL_INPUT_TRAJECTORIES` as the canonical first section name.
   Reserve `EXTERNAL_INPUTS` as a possible future umbrella alias.
2. Require explicit `sample = simulation_grid` for the first VERSION: 1.2
   design. Separate input grids and refined grids are deferred.
3. Use piecewise-constant interpolation first, matching the current
   `CombiTimeTableSmoke.TableSignal` `ConstantSegments` setting. Linear
   interpolation is reserved but rejected until wrapper/writer support exists.
4. Write Direct OM table time as numeric seconds in simulation time. Preserve
   source units and conversion policy in provenance.
5. Allow first expressions to depend only on `time`, `pi`, numeric literals,
   units, and approved pure math functions. Case parameters, covariates, Python
   functions, and raw Modelica expressions are deferred.
6. Use one table file per scalar input for the first implementation.
   Multi-column shared tables are deferred.
7. Defer `ifelse`, `heaviside`, `pulse_train`, and similar discontinuous
   helpers until an explicit event/discontinuity policy exists.
8. Use an internal module named `core.models_mo.om_wrapper_registry` for W1.
   Do not treat it as public API until a later stabilization phase.
9. Treat scalar override proof as runtime/log based in the first version:
   fake tests prove request construction, while OpenModelica acceptance and
   preserved logs prove target overridability. Metadata probing is future
   hardening.
10. After W4, generated wrappers remain user-approved generated artifacts under
    a caller-supplied controlled output root with a manifest/checksum. They are
    not hidden temp-only source, not automatically registered or executed, and
    not committed repository source unless explicitly promoted.
11. Model-specific wrapper specs must record target `modelica_class`, wrapper
    class, source path/version, expected connector/input contract, parameter
    names, table semantics, result mappings, and smoke-test status.
