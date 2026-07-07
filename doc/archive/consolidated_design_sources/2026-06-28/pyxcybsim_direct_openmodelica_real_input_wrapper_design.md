# PyxCybSim Direct OpenModelica Real Input Wrapper Design

Status: External Layer vNext Phase 2A design with Phase 2B prototype,
Phase 2R/2C hardening updates, Phase W0 wrapper/table contract audit, and
Phase W1/W2 wrapper registry and first-class Direct OM binding, Phase W4
deterministic generated-wrapper artifacts, Phase X8 optional analytic wrapper
generation, Phase X9 fake-first analytic wrapper equivalence review, Phase X10
guarded analytic wrapper runtime smoke, Phase X11 reviewed analytic wrapper
binding contract, Phase X12 guarded reviewed binding runtime smoke, Phase W5
tutorial/book-ready wrapper example consolidation, Phase W6 optional
`.experimentspec` integration gate, Phase W7 optional `.experimentspec`
table-first runtime smoke, plus Phase 3
parallel-safety design and Phase 4 fake-first parallel-safety prototype.
Phase 2B implements the fake-tested table-file/parameter bridge pieces but
does not claim real OpenModelica solver consumption without an explicit
wrapper model. Phase 2C adds that guarded real backend smoke for a tiny generic
`CombiTimeTable` wrapper. Phase 2R adds a guarded real direct OM scalar
override smoke for CybSim `biCmpPK`; it remains separate from trajectory
consumption.

## Phase W0 Wrapper/Table Contract Audit Result

Phase W0 resolves the current Direct OM dynamic-input boundary before parser or
runtime work:

1. Scalar parameter/start override path.

   PyxCybSim simulates the original `modelica_class` and passes
   `OMSimulationRequest.parameter_overrides` and `start_value_overrides` through
   OpenModelica `simflags="-override ..."`. This is valid only for quantities
   OpenModelica can actually override. It is not a dynamic input trajectory
   path.

2. Explicit Modelica wrapper/table path.

   PyxCybSim simulates a wrapper class, not the original model class. The
   current proven wrapper is `CombiTimeTableSmoke.TableSignal`, loaded from
   `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`. The generated
   `modelica_text` table path and table name are passed to wrapper String
   parameters `inputFileName` and `inputTableName`.

3. Table preparation path.

   `core.models_mo.om_input_trajectories` prepares deterministic CSV or
   Modelica text artifacts and can build wrapper parameter overrides. It does
   not generate arbitrary Modelica wrapper classes, infer connectors, or prove
   that an arbitrary model consumed the table.

4. Unsupported dynamic/expression input path.

   If no safe scalar override, explicit wrapper, connector, or future wrapper
   registry entry exists, the request must fail with clear diagnostics. It must
   not fall back to `parameter_overrides`, raw Modelica fragments, hidden source
   rewriting, or internal scenario input compilation.

The `biCmpPK` investigation is the concrete scalar-override boundary example.
An attempted `desk.Dose.miV` override was rejected by OpenModelica because that
name is an input/equation-side value, not an overridable parameter of the
original class. The corrected scalar smoke keeps `desk.Dose.miV` as documented
context and applies the effective override to `desk.Dose.m`.

### Decisions Resolved For Future Expression Inputs

These W0 decisions should be treated as the starting contract for W1 and for
the later X1/W6 `.experimentspec` design:

- Canonical external section name: `EXTERNAL_INPUT_TRAJECTORIES`.
  `EXTERNAL_INPUTS` remains reserved as a possible broader alias but should not
  be implemented first.
- Sampling policy: the first version requires an explicit
  `sample = simulation_grid` declaration and writes samples on the simulation
  grid. Refined or separate input grids are deferred.
- Interpolation policy: the first runtime path is piecewise constant,
  matching the current `CombiTimeTable` wrapper's `ConstantSegments` setting.
  Linear interpolation is reserved but rejected until the wrapper and writer
  contracts support it explicitly.
- Time-unit policy: Direct OM table files write numeric time in simulation
  seconds after any declared unit conversion. Provenance must retain the source
  time unit and conversion policy.
- Expression symbol policy: the first expression subset depends only on
  `time`, `pi`, numeric literals, units, and approved pure math functions.
  Case parameters, covariates, Python functions, and raw Modelica expressions
  are deferred.
- Multi-input policy: one table file per driven scalar input for the first
  implementation. Multi-column shared tables are deferred.
- Discontinuity policy: helpers such as `ifelse`, `heaviside`, and
  `pulse_train` are deferred until event/discontinuity semantics are designed.
- Wrapper registry policy: W1 should introduce an internal module,
  `core.models_mo.om_wrapper_registry`, with inert data objects first. It
  should not be treated as public API until a later stabilization phase.
- Scalar override proof policy: fake tests can prove request construction, but
  the first reliable proof that a scalar target is overridable remains
  OpenModelica runtime acceptance and preserved logs. Metadata probing can be a
  later hardening feature.
- Generated wrapper policy: W4 adds opt-in generated wrapper artifacts under a
  caller-supplied controlled output root with a manifest/checksum. Generated
  wrappers are review artifacts only until a later explicit binding/runtime
  phase registers and exercises them; they are not hidden temp-only source and
  are not committed repository source unless explicitly promoted.
- Analytic generated wrapper policy: X8 adds opt-in analytic wrapper artifacts
  rendered from trusted inert expression ASTs, with explicit unit normalization
  and time-conversion metadata. These artifacts are still review artifacts:
  X9 can produce fake-first analytic-vs-table review reports for approved
  smooth cases, X10 can produce optional guarded runtime-smoke evidence for one
  reviewed artifact, and X11 can prepare explicit reviewed Direct OM
  case/request metadata. These artifacts, reports, smoke results, and reviewed
  bindings still do not register themselves, bind `.experimentspec`
  declarations, or authorize automatic production execution.
- Model-specific wrapper policy: each wrapper spec must record target
  `modelica_class`, wrapper class, source path/version, expected connector or
  input contract, wrapper parameters, table semantics, result mappings, and
  smoke-test status.

## Phase W4 Deterministic Wrapper Generation Result

Phase W4 adds:

```text
core/models_mo/wrapper_generation.py
tests/test_om_wrapper_generation.py
```

The W4 helper renders one approved `CombiTimeTable`-style wrapper package from
structured data, writes `package.mo` plus `package.manifest.json` only below a
caller-supplied output root, and records generator version, source-spec
metadata, generated files, checksum, and generated-wrapper flags.

W4 intentionally does not:

- translate analytic expressions to Modelica;
- register generated wrappers in `om_wrapper_registry`;
- bind generated wrappers to Direct OM cases automatically;
- execute OpenModelica;
- modify CybSim or user Modelica packages.

## Phase X8 Analytic Wrapper Generation Result

Phase X8 adds:

```text
core/models_mo/expression_wrapper_generation.py
tests/test_om_expression_wrapper_generation.py
```

The X8 helper accepts trusted inert expression AST data, explicit unit
normalization factors, and explicit source-to-Modelica time conversion
metadata. It renders only a narrow Modelica expression subset into a generated
wrapper package and writes the package through the W4 controlled artifact
policy.

X8 intentionally does not:

- parse raw expression strings in the generator;
- accept raw Modelica fragments or Python callables;
- support discontinuity helpers as analytic wrappers;
- register or bind generated wrappers automatically;
- execute OpenModelica;
- modify CybSim or user Modelica packages.

## Phase X9 Analytic Wrapper Equivalence Review Result

Phase X9 adds:

```text
core/models_mo/expression_wrapper_equivalence.py
tests/test_om_expression_wrapper_equivalence.py
```

The X9 helper compares an X8 analytic wrapper generation spec against the X5
trusted expression evaluator on explicit deterministic sample grids. It records
source expression metadata, rendered expression metadata, time conversion,
unit-normalization factors, output units, sample bounds/count, tolerances,
table/evaluator values, analytic-normalization values, max absolute/relative
differences, pass/fail status, and validation-only provenance.

X9 intentionally does not:

- parse raw expression strings or raw Modelica source;
- write generated wrapper artifacts;
- register or bind generated wrappers automatically;
- execute OpenModelica;
- change X5 table materialization, X6 binding, or `.experimentspec` runtime
  rejection;
- claim equivalence for discontinuous, eventful, ZOH, or unit-ambiguous
  expressions.

## Phase X10 Guarded Analytic Wrapper Runtime Smoke Result

Phase X10 adds:

```text
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py
tests/test_om_expression_wrapper_real_smoke.py
```

The X10 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, and then
uses the existing Direct OM runtime helpers to load and simulate
`GeneratedExpressionWrappers.AnalyticSignal` only when OpenModelica/OMPython
resources are available. Runtime output for `y` is compared against the X9
deterministic table-materialization samples, with runtime tolerances,
max absolute/relative differences, artifact paths, manifest/checksum
provenance, result-file provenance, diagnostics, and OpenModelica version
recorded in `x10_runtime_smoke_report.json`.

X10 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 binding, Direct OM sequential execution,
  or `.experimentspec` runtime rejection for expression inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

## Phase X11 Reviewed Analytic Wrapper Binding Contract Result

Phase X11 adds:

```text
core/models_mo/expression_wrapper_binding.py
tests/test_om_expression_wrapper_binding.py
```

The X11 helper validates a caller-owned reviewed analytic wrapper bundle before
preparing Direct OM metadata. The bundle must include X8 generated artifact
metadata, a passing X9 equivalence-review report, and may include X10
runtime-smoke evidence. X11 checks wrapper class, output variable, source and
Modelica time units, output unit, unit-normalization factors, manifest/checksum
paths, generated-source flags, X9 validation-only flags, and optional X10
pass/skip consistency. When valid, it prepares an `OMExternalCaseSpec` and
`OMSimulationRequest` that load the generated wrapper package explicitly and
carry the full reviewed-binding provenance in metadata.

X11 intentionally does not:

- execute OpenModelica;
- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs.

## Phase X12 Guarded Reviewed Binding Runtime Smoke Result

Phase X12 adds:

```text
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py
tests/test_om_expression_wrapper_binding_real_smoke.py
```

The X12 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, prepares
an X11 reviewed analytic wrapper binding, and optionally simulates the
resulting X11-prepared `OMSimulationRequest` when OpenModelica/OMPython
resources are available. Runtime output for `y` is compared against the X9
deterministic table-materialization samples, with runtime tolerances,
pass/fail/skip status, X8 artifact provenance, X9 review metadata, X11 binding
metadata, result-file provenance, diagnostics, and OpenModelica version
recorded in `x12_reviewed_binding_runtime_smoke_report.json`.

X12 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- make X11 reviewed bindings sufficient authorization for automatic
  production execution.

## Phase W5 Tutorial And Book-Ready Wrapper Examples Result

Phase W5 updates tutorial-facing output fields and book-oriented
documentation so readers can distinguish the implemented paths without reading
the full test suite:

| Path | Example | Runtime meaning |
|---|---|---|
| Scalar override | `direct_om_bicmpk_dose_override_demo.py` | Simulates the original class and changes scalar parameters only. |
| Explicit wrapper/table input | `direct_om_combitimetable_wrapper_demo.py` | Simulates an explicit wrapper class and binds table-file parameters. |
| Table-first expression input | `external_expression_input_trajectory_wrapper_demo.py` | Materializes expression-input tables, prepares explicit wrapper binding, after W6 exercises `run_external_experiment_spec(...)` through the fake-first X5/X6 gate with explicit artifact ownership, and after W7 optionally records real OpenModelica evidence for that same W6 path. |
| Generated analytic wrapper | `direct_om_analytic_expression_wrapper_demo.py` | Writes X8/X9 artifacts and optional X10 runtime evidence for one smooth reviewed path. |
| Reviewed analytic wrapper binding | `direct_om_reviewed_expression_wrapper_binding_demo.py` | Prepares X11 binding and optional X12 runtime evidence for one reviewed request. |

The examples now print stable fields such as `TUTORIAL_PATH`,
`ORIGINAL_MODELICA_CLASS`, `SIMULATED_MODELICA_CLASS`, wrapper or generated
package path, output variable, report path where relevant, and
`RUNTIME_EVIDENCE_STATUS`. W5 intentionally does not add backend semantics or
register generated wrappers. W6 adds only the narrow fake-first
`.experimentspec` table-first integration gate, and W7 adds only optional
real-runtime evidence for that same gate; generated analytic wrappers remain
separate and unregistered.

## Phase W6 `.experimentspec` Table-First Integration Result

Phase W6 updates `run_external_experiment_spec(...)` so a validated/lowered
`VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES` spec can execute through the
existing X5/X6 materialize-then-bind path when the caller supplies
`external_input_output_dir` or the spec declares `EXTERNAL_RUNTIME
working_directory`. The branch writes caller/runtime-owned `modelica_text`
tables, binds them to `CombiTimeTableSmoke.TableSignal`, and invokes the
existing Direct OM runner abstraction or an injected fake runner.

W6 does not change parser grammar, add `EXTERNAL_INPUTS`, enable external
`DYNAMIC_INPUT`, register generated wrappers, make analytic wrappers the
default path, or require OpenModelica in sandbox validation.

## Phase W7 `.experimentspec` Table-First Runtime Smoke Result

Phase W7 adds a guarded, skip-friendly runtime-smoke mode to
`external_expression_input_trajectory_wrapper_demo.py`. The smoke uses
`CombiTimeTableSmoke.TableSignal`, calls `run_external_experiment_spec(...)`
with an explicit `external_input_output_dir`, and therefore still executes only
through W6, X5 table materialization, and X6 explicit wrapper binding. It
compares real Direct OM `y` output against the deterministic
piecewise-constant runtime values derived from the X5 `modelica_text` table
and records
`w7_experimentspec_table_first_runtime_smoke_report.json` with artifact paths,
wrapper metadata, table provenance, parameter overrides, diagnostics,
result-file provenance, raw sampled values, deterministic piecewise-constant
runtime expected values, runtime values, tolerances, and pass/fail/skip status.

W7 does not add mandatory OpenModelica validation, broaden `.experimentspec`
runtime semantics, register or bind generated analytic wrappers, or claim
general behavior for discontinuous, eventful, ZOH, solver-dependent,
unit-ambiguous, or arbitrary Modelica model inputs.

## Phase W1 Wrapper Registry IR Result

Phase W1 adds an internal, inert registry module:

```text
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_registry.py
```

The registry is not exported from `core.models_mo` and is not yet a public API.
It defines frozen spec objects for:

- `scalar_parameter_override`, where Direct OM simulates the original
  `modelica_class`;
- `explicit_table_file_wrapper`, where Direct OM must simulate the wrapper
  class and record any original class separately;
- `unsupported`, where a target is documented with diagnostics and no runtime
  binding.

The built-in registry entry is:

```text
spec_id: combitimetable_smoke.table_signal
wrapper_class/simulated_modelica_class: CombiTimeTableSmoke.TableSignal
wrapper_source_path: core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
file_parameter_name: inputFileName
table_name_parameter_name: inputTableName
table_name: u_in
columns: (2,)
interpolation: piecewise_constant
extrapolation: hold
result mapping: y -> y
```

W1 remains inert: it does not execute OpenModelica, generate Modelica source,
rewrite models, add `.experimentspec` syntax, or call internal scenario input
compilation.

Recommended next phase after W1: External Layer vNext Phase W2 - Explicit
Wrappers As First-Class Direct OM Targets.

## Phase W2 First-Class Direct OM Wrapper Target Result

Phase W2 uses the W1 registry/spec metadata during Direct OM case/request
preparation:

```text
OMExternalCaseSpec.wrapper_spec
OMExternalCaseSpec.wrapper_spec_id
```

The built-in `combitimetable_smoke.table_signal` registry entry can now be
referenced by case specs. For explicit table-file wrapper cases, Direct OM
request preparation:

- resolves the wrapper spec before table-file parameter overrides are merged;
- requires `modelica_text` input trajectories to have an explicit
  `explicit_table_file_wrapper` spec;
- rejects missing registry ids, unsupported specs, scalar-only specs,
  wrapper/case class mismatches, and wrapper parameter mismatches;
- uses the wrapper class as `OMSimulationRequest.model_class`;
- preserves the conceptual original class separately when one is present;
- records wrapper metadata/provenance including wrapper spec id, wrapper class,
  simulated class, source path, target input, table source type, file/table
  parameter names, columns, interpolation, extrapolation, and result mappings.

W2 remains fake-first. It does not generate wrappers, modify Modelica source,
add `.experimentspec` syntax, introduce expression parsing/lowering, run
OpenModelica in normal sandbox tests, or call internal scenario input
compilation.

Recommended next phase after W2: External Layer vNext Phase 3 - Direct OM
Parallel-Safety Design.

## Phase 3 Parallel-Safety Design Result

Phase 3 adds:

```text
doc/design/pyxcybsim_active_design_notes.md
```

The design treats wrapper/table cases as runtime-active filesystem users.
Direct OM remains sequential as the stable supported policy. Thread-based or
shared-session real OpenModelica parallelism is rejected. A future Phase 4
prototype, if implemented, must use process-isolated workers, independent
OpenModelica sessions, per-case working directories, unique result prefixes,
per-case generated table files, W2 wrapper metadata propagation, and
best-effort cleanup diagnostics.

Phase 4 adds `OMExternalExecutionPolicy.parallel_mode` and a validation-only
`process_isolated_prototype` mode. The prototype preserves sequential Direct
OM as the stable runtime path, rejects shared real OM backend/session objects,
raises before real process-parallel dispatch, and fake-tests diagnostics for
duplicate working directories, duplicate result prefixes, and missing
deterministic table ownership.

Recommended next phase after Phase 4: External Layer vNext Phase X1 -
External Expression Inputs Design Contract.

## Phase 2C CombiTimeTable Wrapper Smoke Result

Phase 2C adds:

```text
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Wrapper source now follows this repository policy:

```text
core/models_mo/wrappers/<model_or_demo_name>/
```

Generic smoke wrappers use a generic subfolder such as
`CombiTimeTableSmoke`. Model-specific wrappers, if ever approved, must use a
model-specific subfolder such as `core/models_mo/wrappers/biCmpPK/`. No wrapper
source is placed inside `CybSim/`, and this phase does not generate wrappers
for arbitrary user models.

The Phase 2C wrapper class is:

```text
CombiTimeTableSmoke.TableSignal
```

with:

```modelica
parameter String inputFileName = "";
parameter String inputTableName = "u_in";
Modelica.Blocks.Sources.CombiTimeTable table(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2});
output Real y;
equation
  y = table.y[1];
```

The demo builds two generated `modelica_text` tables and passes:

```text
inputFileName=<generated table path>
inputTableName=u_in
```

through `OMExternalCaseSpec` / `run_om_external_batch(...)`. The local
Phase 2C smoke result was:

```text
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

This proves real OpenModelica consumption of a generated direct OM input
trajectory table for the explicit generic wrapper path. It does not prove that
arbitrary OpenModelica or CybSim models consume prepared trajectory files.

## Phase 2R Scalar Override Smoke Result

Phase 2R adds:

```text
experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
tests/test_direct_om_bicmpk_real_smoke.py
```

The script is a skip-friendly real-runtime demo. It uses the existing
`OMExternalCaseSpec` and `run_om_external_batch(...)` path to run the original
Modelica class:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
context input name:       desk.Dose.miV
effective override target: desk.Dose.m
central.c[chemicals.MD]
0..86400 s, 100 intervals
```

The failed investigation proved that `desk.Dose.miV` cannot be safely treated
as an OpenModelica `-override` target for the original class. The corrected
script uses:

```text
dose_5x75:  desk.Dose.m = 1.0
dose_10x75: desk.Dose.m = 0.5
```

which represents effective dose values 375 and 750 for this model's operation
block. Successful runs plot both `central_MD` curves under:

```text
experiments/generated_outputs/direct_om/direct_om_bicmpk_dose_override_demo/
```

This is deliberately classified as `real direct OM scalar override smoke`.
`desk.Dose.miV` is documented as the attempted input-side name, not as the
effective override. The demo does not rewrite CybSim source, does not generate
a wrapper for `biCmpPK`, does not use `dose_tables`, and does not silently
rename the requested output from `central.c[chemicals.MD]` to
`central.c[lvchems.MD]`. After Phase 2C, if the requested output is not
returned and `central.c[lvchems.MD]` is available, the demo plots
`central.c[lvchems.MD]` as the actual output with an explicit printed note
recording the name mismatch.

Therefore the Phase 2B table-file path remains:

```text
prepared table file + explicit wrapper parameter overrides + explicit wrapper
```

and Phase 2C proves that path for `CombiTimeTableSmoke.TableSignal`. It is
still not:

```text
hidden trajectory consumption by arbitrary Modelica models
```

## Phase 2B Prototype Result

Implemented in Phase 2B:

- preserved the Phase 2 CSV audit/debug writer;
- added a Modelica-compatible text table writer selected with
  `table_format="modelica_text"`;
- added deterministic table names, `file_parameter_name`, and
  `table_name_parameter_name` binding metadata to `OMInputTrajectory`;
- added `build_om_input_trajectory_parameter_overrides(...)`;
- added `OMExternalCaseSpec.input_trajectory_table_format`;
- maps Modelica text table files into `OMSimulationRequest.parameter_overrides`
  using only explicit wrapper parameter names;
- records table path, table name, table format, interpolation/extrapolation
  intent, units, binding mode, and runtime-override readiness in provenance;
- keeps `.experimentspec`, FMU input trajectories, PyFMI, internal scenario
  input compilation, and direct OM parallel execution untouched.

The exact Modelica text table format implemented is:

```text
#1
double u_in(n,2)
t0 v0
t1 v1
...
```

For a three-point trajectory this becomes:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

The intended wrapper contract remains:

```modelica
parameter String inputFileName;
parameter String inputTableName = "u_in";
Modelica.Blocks.Sources.CombiTimeTable u(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2});
```

Phase 2B fake tests prove that the generated file path and table name reach
the direct OM request as `parameter_overrides`. They do not prove that a real
OpenModelica run consumed the file. Phase 2R adds a real-runtime scalar
override smoke, which confirms the direct OM override path when resources are
available, but it still does not consume a generated input-trajectory table.
Phase 2C closes that specific proof gap for
`CombiTimeTableSmoke.TableSignal`.

## 1. Current Prepared-Only Trajectory State

Phase 2 implemented direct OM input trajectory preparation, not dynamic solver
input execution. Phase 2B extends that state with an explicit
wrapper-parameter bridge for Modelica text tables.

Current flow:

```text
OMExternalCaseSpec.input_trajectories
  -> prepare_om_input_trajectory_files(...)
  -> OMInputTrajectoryFile
  -> OMSimulationRequest.metadata["input_trajectories"]
  -> OMSimulationRequest.provenance["input_trajectory_files"]
  -> run_om_external(...)
```

`prepare_om_input_trajectory_files(...)` validates scalar time/value
trajectories and writes deterministic CSV files with columns:

```text
time,value
```

`om_external_case_to_request(...)` attaches generated file metadata and
prepared-only provenance to the `OMSimulationRequest`.

Current real runtime boundary after Phase 2B:

- `OMSimulationRequest` still has no dedicated `input_trajectories` execution
  field.
- `OMExternalCaseSpec` can opt into `modelica_text` table files and map those
  files into `parameter_overrides`.
- `_simulate_expression(...)` emits `simulate(...)` arguments for model class,
  time bounds, interval count, result prefix, and scalar `-override` values.
- `simulation_options` remains empty for direct OM case mapping and is rejected
  by the runtime if arbitrary values are supplied.

Therefore CSV files remain prepared artifacts only. Modelica text files are
runtime-override-ready only when a case opts into the wrapper binding path.
OpenModelica consumption still requires the wrapper model to declare and use
the supplied parameters.

## 2. Required Modelica-Side Structure

Real input consumption requires explicit Modelica structure. PyxCybSim cannot
infer that an arbitrary model variable can safely be driven by an external
table.

Supported design candidates:

- explicit input connector on a model that can receive a scalar time signal;
- parameterized table file path consumed by a source block;
- wrapper model containing `Modelica.Blocks.Sources.CombiTimeTable`;
- replaceable source component with a documented redeclaration contract;
- user-provided wrapper model checked by the caller;
- generated wrapper model, only after a separate design/prototype proves safe
  source generation and cleanup.

Rejected for the first real bridge:

- direct modification of existing user or CybSim models;
- hidden source replacement;
- searching arbitrary model internals for source blocks;
- interpreting an output variable name as a writable input binding.

The model-side contract must be explicit: either the model already exposes a
safe input connector or the caller supplies a wrapper model that connects a
table source to the target model.

## 3. Candidate Mechanisms

`Modelica.Blocks.Sources.CombiTimeTable`

- Strong first candidate because it is standard Modelica and designed for
  time/table signals.
- A wrapper can set `tableOnFile=true` and read a per-case table file.
- The wrapper can connect `table.y[1]` to the wrapped model input connector.
- Interpolation and extrapolation behavior must be represented explicitly and
  validated against what OpenModelica/MSL actually supports.

`CombiTimeTable tableOnFile=true`

- Avoids embedding large tables into generated Modelica source.
- Requires a Modelica-compatible file format, `fileName`, and `tableName`.
- Requires robust path quoting for Windows paths.
- Works best with one table per trajectory in a per-case working directory.

`fileName` and `tableName` parameterization

- The safest runtime mapping is a wrapper parameter such as:

```modelica
parameter String inputFileName;
parameter String inputTableName = "u_in";
```

- PyxCybSim can pass those parameters through the existing scalar/string
  `-override` mechanism, for example:

```text
-override inputFileName="C:/.../0001_case_A_input_u_in.txt",inputTableName="u_in"
```

- This requires the wrapper to declare those parameter names.

External CSV/text table compatibility

- Phase 2 writes CSV with a header row (`time,value`).
- `CombiTimeTable` file support typically expects a Modelica table text format
  with a declared `tableName`, numeric matrix dimensions, and numeric rows, or
  another format accepted by the active Modelica Standard Library/OpenModelica
  combination.
- A real prototype should not assume that the Phase 2 CSV header format is
  directly consumable.

Wrapper model generated outside CybSim

- Good for a test-local fixture and for user documentation.
- Keeps PyxCybSim from editing CybSim source.
- Can be loaded as a small additional Modelica package in an optional smoke
  test.

Wrapper model checked into PyxCybSim tests/tutorials

- Good first real-smoke target if kept tiny and generic.
- Should not depend on CybSim for the minimal smoke.
- Should be optional/marked so ordinary sandbox tests do not require
  OpenModelica.

User-supplied wrapper model

- Recommended production-facing approach after the prototype.
- The user owns the scientific meaning of connecting a table to a model input.
- PyxCybSim validates declarations and passes paths/parameters explicitly.

OM `-override` parameters for file path/table name

- Fits the current direct OM runtime because `_override_simflags(...)` already
  maps scalar/string parameter overrides into OpenModelica `-override`.
- Needs stricter validation for file path parameters before enabling real
  consumption.

Start/parameter overrides as non-dynamic fallback

- Already supported.
- Suitable only for scalar constants or model configuration.
- Not a substitute for a time-varying input trajectory.

## 4. Minimal Safe Mechanism

The recommended first real-consumption mechanism is:

```text
user-provided or test-local wrapper model
  + Modelica.Blocks.Sources.CombiTimeTable
  + tableOnFile=true
  + file path and table name passed through parameter_overrides
  + explicit connection from table.y[1] to the target model input
```

Phase 2B should not modify arbitrary Modelica classes. It should require a
wrapper class whose parameter contract is known before simulation.

Minimal conceptual wrapper:

```modelica
model PyxCybSimInputWrapper
  parameter String inputFileName;
  parameter String inputTableName = "u_in";
  Modelica.Blocks.Sources.CombiTimeTable u(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2});
  TargetModel target;
equation
  connect(u.y[1], target.u);
end PyxCybSimInputWrapper;
```

The exact Modelica fixture should be tested against OpenModelica before it is
documented as executable.

## 5. File Format Compatibility

Phase 2 CSV format:

```text
time,value
0,10
1,20
```

This is good for Python-side preparation and inspection, but it may not be the
best direct `CombiTimeTable` file format.

Phase 2B chose this approach:

Add a Modelica-compatible writer mode while preserving the Phase 2 CSV writer
for audit/debug use.

Implemented Modelica text table shape:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

Compatibility items still requiring real-backend validation:

- delimiter: whitespace is safer for Modelica table text than comma-separated
  CSV unless OpenModelica accepts the CSV variant explicitly;
- header: Modelica table text needs a table declaration, not `time,value`;
- `tableName`: must match the wrapper parameter or generated table name;
- columns: first column is time, value column is selected through `columns={2}`;
- interpolation: Phase 2 `piecewise_constant` must map to a real
  `CombiTimeTable` smoothness setting only after verified;
- extrapolation: Phase 2 `hold`/`error` must map to real Modelica behavior or
  be constrained by pre-validation;
- paths: absolute paths are easiest for real OM smoke; relative paths are
  attractive for per-case directories but must be validated after
  `OpenModelica.Scripting.cd(...)`;
- Windows paths: use forward slashes or carefully quoted escaped strings in
  `-override`.

## 6. Runtime Mapping

Phase 2B should map prepared trajectory artifacts into runtime-active wrapper
parameters only when the case declares a real-consumption binding mode.

Proposed mapping:

| Phase 2 artifact | Phase 2B runtime mapping |
| --- | --- |
| `OMInputTrajectoryFile.path` | wrapper string parameter override such as `inputFileName` |
| `modelica_binding` | wrapper file parameter name or named wrapper input binding, not an arbitrary internal model variable |
| `binding_mode` | explicit mode such as `table_file_parameter` |
| `interpolation` | validated against supported `CombiTimeTable` settings |
| `extrapolation` | validated against supported table behavior and simulation time domain |
| `time_unit`, `value_unit`, `unit_source` | provenance and validation only; no hidden unit conversion |

The implemented `parameter_overrides` route is:

```text
OMExternalCaseSpec.input_trajectories
  -> write Modelica-compatible table file
  -> add parameter_overrides[inputFileName] = <path>
  -> add parameter_overrides[inputTableName] = <table name> when declared
  -> run_om_external(...)
  -> _override_simflags(...)
  -> simulate(..., simflags="-override inputFileName=...,inputTableName=...")
```

The provenance must distinguish:

- prepared file path;
- active wrapper parameter overrides;
- wrapper class name;
- table name;
- whether the trajectory was actually mapped to runtime-active model
  parameters;
- whether OpenModelica simulation succeeded.

## 7. Validation Policy

Phase 2B real-consumption support should validate:

- wrapper declares the required file path parameter name;
- wrapper declares or fixes the required table name;
- generated file exists before simulation;
- table format is compatible with the selected wrapper/source block;
- `modelica_binding` matches the wrapper parameter/input contract;
- simulation time lies within table domain when extrapolation is `error`;
- `hold` extrapolation is explicitly accepted and represented by the wrapper;
- units are explicit;
- no hidden unit conversion is performed;
- interpolation is supported by the actual Modelica source settings;
- no unsupported multidimensional trajectory is accepted;
- no unsafe path traversal or filename collision is possible;
- no arbitrary `simulation_options` are used as a back door.

Validation should fail before `simulate(...)` when the wrapper contract is not
met.

## 8. Test Strategy for Phase 2B

Fake tests:

- validate Modelica-specific table writer output;
- validate wrapper parameter mapping into `parameter_overrides`;
- validate absolute/relative path normalization and Windows path escaping;
- validate failure when the wrapper mapping is missing;
- validate that current CSV writer remains available or that provenance
  records the selected writer format;
- validate sequential batch per-case path uniqueness;
- validate no `.experimentspec` syntax is introduced.

Optional real-OM smoke for true table consumption:

- marked/optional;
- skip-friendly when OpenModelica or OMPython is missing;
- independent of PyFMI;
- independent of CybSim for the minimal test;
- use a tiny test-local Modelica package or fixture;
- simulate a simple wrapper that connects `CombiTimeTable.y[1]` to a first
  order or passthrough model;
- assert that changing the table changes the observed output;
- use short simulation duration and per-test temporary working directories;
- preserve clear skip diagnostics on Windows.

CybSim-based scalar override smoke now exists as Phase 2R guarded tutorial
coverage. It is useful real-runtime evidence for scalar `-override` behavior,
but it must remain documented separately from dynamic table-file input
trajectory consumption.

## 9. Interaction with Batch

The real wrapper design should preserve Phase 2 batch properties:

- one per-case working directory;
- deterministic table filenames;
- deterministic result file prefix;
- sequential execution only;
- failure to write or validate a table fails that case before runtime;
- failure to map wrapper parameters fails that case before runtime;
- cleanup follows working-directory ownership.

Future parallel safety depends on:

- each case having unique input files;
- each case having unique result files;
- no shared mutable wrapper source generated in a common directory;
- no shared OpenModelica session state assumption;
- Windows file locks around table/result cleanup being handled explicitly.

This is why a real wrapper prototype before parallel-safety design is valuable:
parallel design should include the actual runtime-active file path and wrapper
parameter flow, not only prepared-only metadata.

## 10. Relationship With FMU

This design is direct OpenModelica only.

The FMU runtime has not gained input trajectory support. The current
`FMUSimulationRequest.input_trajectories` field is conceptual; the FMPy runtime
rejects non-empty input trajectories with `NotImplementedError`.

Phase 2B does not change FMU/FMPy behavior.

## 11. Relationship With `.experimentspec`

External `.experimentspec` input-trajectory syntax remains deferred.

Future syntax should bind only to stable external contracts after direct OM
real consumption is proven. It should not expose trajectory declarations while
the runtime can only prepare files.

When syntax is eventually added, it should distinguish:

- post-simulation `dose_tables` for PKNCA/NONMEM table-only exports;
- scalar parameter/start overrides;
- dynamic direct OM input trajectories consumed by an explicit wrapper.

## 12. Non-Goals

Phase 2A and the proposed Phase 2B must not implement:

- automatic rewriting of arbitrary Modelica models;
- hidden source replacement;
- internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or
  `compile_inputs` semantics;
- pharmacometric `CMT`, `EVID`, `AMT`, or `RATE` semantics as solver input
  definitions;
- FMU trajectory implementation;
- PyFMI production support;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution/control/result workflows;
- `.experimentspec` input-trajectory syntax.

## 13. Recommended Phase 2B Scope

Recommendation: insert External Layer vNext Phase 2B - Direct OM Real Input
Wrapper Prototype before Phase 3.

Phase 2B implemented this minimal scope except the optional real
`CombiTimeTable` smoke, which Phase 2C later added:

- add a Modelica-compatible table writer or writer mode;
- keep the Phase 2 CSV writer stable for audit/debug use unless a migration is
  explicitly accepted;
- define a small wrapper binding contract for `table_file_parameter`;
- map trajectory file path and table name into `parameter_overrides`;
- add fake tests proving the generated `OMSimulationRequest` would pass the
  required wrapper parameters through `-override`;
- defer a tiny Modelica wrapper fixture for optional marked real
  `CombiTimeTable` smoke to a follow-up, now closed by Phase 2C;
- run no real OpenModelica in normal sandbox tests;
- add no direct OM parallel execution;
- add no `.experimentspec` expansion.

Recommended next phase after Phase W2: External Layer vNext Phase 3 - Direct OM Parallel-Safety Design.
