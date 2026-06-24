# PyxCybSim External Model Expression Inputs Design

Status: External Layer vNext Phase X1 design contract. This document does not
implement parser, runtime, evaluator, wrapper generation, or OpenModelica
execution behavior. It records the lower-level contract that later phases must
follow before any `VERSION: 1.2` external `.experimentspec` syntax becomes
active.

## 1. Current Context

External `.experimentspec` support currently uses `VERSION: 1.1` with explicit
external sections:

```text
EXTERNAL_MODEL
EXTERNAL_RUNTIME
EXTERNAL_VARIABLES
EXTERNAL_DOSE_SOURCES
EXTERNAL_EXPORTS
```

That contract remains unchanged. `EXTERNAL_DOSE_SOURCES` and the current
`dose_tables` execution argument are table-only export inputs for downstream
PKNCA/NONMEM artifacts. They are not solver input trajectories.

Internal `DYNAMIC_INPUT` belongs to the internal `.experimentspec` execution
contract. It must not be enabled directly for external specs and must not be
used as the source of truth for Direct OM input trajectories.

The current Direct OM external layer has four separate paths:

1. Scalar parameter/start override path:
   - simulates the original Modelica class;
   - passes values through `parameter_overrides` or start-value overrides;
   - works only for quantities OpenModelica accepts as overridable.
2. Explicit wrapper path:
   - simulates a wrapper Modelica class, not the original target class;
   - passes file/table parameters such as `inputFileName` and
     `inputTableName`;
   - requires a real wrapper source, for example
     `CombiTimeTableSmoke.TableSignal`.
3. Input trajectory preparation:
   - prepares deterministic table artifacts;
   - records table path, table name, interpolation, extrapolation, units, and
     ownership;
   - does not generate arbitrary Modelica wrappers.
4. Unsupported dynamic target path:
   - rejects requests where no scalar override, connector, or wrapper contract
     exists;
   - preserves diagnostics instead of silently reinterpreting the target.

The `biCmpPK` dose-override investigation demonstrated the key boundary:
`desk.Dose.miV` is not safely driven by OpenModelica `-override`, while
`desk.Dose.m` can be used as a scalar override target in that smoke. That smoke
remains scalar override evidence, not dynamic input trajectory evidence.

Phase 2C proved real table consumption only for an explicit generic wrapper:

```text
OMInputTrajectory
  -> modelica_text table file
  -> inputFileName/inputTableName wrapper parameters
  -> CombiTimeTableSmoke.TableSignal
  -> CombiTimeTable(tableOnFile=true)
  -> OpenModelica output y
```

## 2. Target Capability

The future expression-input feature should allow external users to declare
safe, deterministic, expression-defined trajectories for external model inputs.

The first executable policy is table-first:

```text
external expression declaration
  -> inert PyxCybSim expression AST
  -> static validation
  -> model/wrapper binding validation
  -> explicit simulation-grid sampling
  -> Modelica text table artifact
  -> explicit wrapper file/table parameters
  -> Direct OM simulation of wrapper class
```

The feature must not execute user Python, import callables, evaluate raw
Modelica strings, rewrite arbitrary Modelica sources, or reuse internal
scenario input compilation semantics.

## 3. Source Syntax Contract

The future source version gate is:

```text
VERSION: 1.2
```

The canonical first section name is:

```text
EXTERNAL_INPUT_TRAJECTORIES
```

`EXTERNAL_INPUTS` remains reserved as a possible later umbrella namespace, but
it must be rejected in the first parser phase. External `DYNAMIC_INPUT` must
also remain rejected.

A representative future source shape is:

```text
VERSION: 1.2

EXTERNAL_MODEL:
backend = openmodelica
model_class = CombiTimeTableSmoke.TableSignal
package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
start_time = 0 s
stop_time = 86400 s
number_of_intervals = 200
time_unit = s

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(2*pi*time/(24 h)))
```

This example is design guidance only. X2 will decide the exact parser grammar
and error wording.

The first contract should support one scalar expression trajectory per target
input. Multi-column shared tables, separate input grids, refined grids,
case-parameter symbols, covariate symbols, stochastic expressions, and event
helpers are deferred.

## 4. Expression AST Contract

Expression source text is declarative data. It must be parsed into a
PyxCybSim-owned inert AST.

The AST should preserve:

- original source text;
- target input name;
- source span or section context for diagnostics;
- referenced symbols;
- referenced units;
- function/operator names;
- normalized tree nodes for validation and later evaluation.

Initial node families:

- numeric literal;
- unit-bearing quantity;
- symbol reference;
- unary operator;
- binary operator;
- pure function call.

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

Rejected in the first contract:

- Python `lambda`, callables, imports, `eval`, `exec`, comprehensions, or
  attribute access;
- raw Modelica expression strings;
- user-defined function names;
- boolean conditionals, `ifelse`, `heaviside`, `pulse_train`, and event-like
  helper functions;
- random or stochastic functions;
- implicit references to case parameters, covariates, subjects, arms, or
  internal scenario objects.

## 5. Unit And Time Semantics

`time` is the independent variable. It has the experiment runtime time unit.

The first Direct OM table backend writes numeric table time in simulation
seconds. Source time units and conversion policy must be preserved in
provenance.

Unit validation must happen before numeric sampling is accepted:

- trigonometric, logarithmic, and exponential arguments must be dimensionless;
- `sqrt` must preserve dimensional consistency according to the existing unit
  policy chosen by the validator;
- addition/subtraction require compatible dimensions;
- multiplication/division propagate dimensions;
- the final expression unit must be compatible with the target wrapper input
  unit;
- unit conversions must be deterministic and recorded.

No phase may silently alter solver semantics, interpolation semantics, ZOH
semantics, state-jump semantics, or PK interpretation to make units pass.

## 6. Validation Stages

Future phases should validate in this order:

1. Source version and section validation:
   - `VERSION: 1.2` is required for `EXTERNAL_INPUT_TRAJECTORIES`;
   - `VERSION: 1.1` remains unchanged and rejects expression-input sections;
   - `EXTERNAL_INPUTS` is reserved and rejected;
   - external `DYNAMIC_INPUT` is rejected.
2. Syntax validation:
   - expression text parses into inert AST;
   - duplicate target names are rejected;
   - missing `kind`, `sample`, `interpolation`, or values are rejected.
3. Static expression validation:
   - only approved symbols, operators, and functions are allowed;
   - referenced symbols are recorded;
   - forbidden Python/Modelica markers are rejected.
4. Unit validation:
   - time and value units are dimensionally valid;
   - expression result is compatible with the declared or bound target unit.
5. Model and wrapper binding validation:
   - scalar override declarations remain separate from dynamic trajectories;
   - expression trajectories require a known wrapper/input contract;
   - unsupported targets produce diagnostics rather than runtime fallbacks.
6. Sampling policy validation:
   - first policy is `sample = simulation_grid`;
   - the simulation grid is finite, monotonic, and bounded by runtime start/stop;
   - all sampled values must be finite.
7. Table artifact validation:
   - one scalar table per input in the first contract;
   - table format is `modelica_text`;
   - table path, table name, ownership, interpolation, and extrapolation are
     deterministic.
8. Runtime binding validation:
   - wrapper parameters for file path and table name are explicit;
   - wrapper class, not original class, is simulated for table-bound inputs;
   - Direct OM parallel-safety diagnostics own per-case artifact isolation.

## 7. Lowering Contract

The lower-level representation may use new internal names in later phases, but
the semantic boundary should be:

```text
ExternalExpressionInputDecl
  -> ValidatedExternalExpressionInput
  -> LoweredExternalExpressionInputSpec
  -> SampledExternalInputTrajectory
  -> OMInputTrajectory
  -> OMInputTrajectoryFile
  -> explicit wrapper parameter overrides
```

Lowering remains backend-neutral until table artifacts are materialized.

The lowered spec must preserve:

- external spec version;
- target input name;
- source expression text;
- expression AST metadata;
- source and target units;
- sample policy;
- interpolation and extrapolation policy;
- model binding context;
- wrapper binding context, when available;
- provenance that this feature is external expression-input lowering, not
  internal `DYNAMIC_INPUT`.

Expression declarations do not automatically become scalar overrides. Even a
constant expression inside `EXTERNAL_INPUT_TRAJECTORIES` should follow the
trajectory/table contract unless a later phase defines an explicit conversion
rule.

## 8. Modelica Table Artifact Contract

The first table materialization target is the Phase 2B/2C `modelica_text`
format:

```text
#1
double u_in(n,2)
t0 v0
t1 v1
...
```

Required artifact metadata:

- trajectory id;
- target input name;
- table file path;
- table format;
- table name;
- file ownership;
- time unit in source and table;
- value unit in source and table;
- interpolation intent, initially `piecewise_constant`;
- extrapolation intent, initially `hold`;
- source expression text;
- wrapper spec id;
- simulated wrapper class;
- original modelica class, if applicable;
- generated parameter overrides;
- per-case working directory and result prefix when execution occurs.

The CSV audit/debug writer remains separate and must not be treated as proof
that `CombiTimeTable(tableOnFile=true)` can consume the file.

## 9. Wrapper Binding Contract

Dynamic expression inputs require a Modelica-side equation source, connector,
or wrapper. They must not be treated as `-override` assignments to arbitrary
variables.

The first supported runtime-active wrapper path uses an existing explicit
wrapper spec:

```text
binding_kind = explicit_table_file_wrapper
table_source_type = combitimetable
file_parameter_name = inputFileName
table_name_parameter_name = inputTableName
columns = (1, 2)
interpolation = piecewise_constant
extrapolation = hold
```

Wrapper metadata must distinguish:

- `original_modelica_class`: the conceptual external model target, when known;
- `simulated_modelica_class`: the class passed to Direct OM;
- `wrapper_class`: the Modelica wrapper class, if different;
- `wrapper_source_path`: controlled wrapper source;
- `wrapper_spec_id`: registry id;
- `target_input`: connector/input/parameter being driven;
- result variable mappings and aliases.

If no wrapper spec exists, the system must reject the expression input with
clear diagnostics. It must not generate a hidden wrapper, rewrite CybSim source,
or silently fall back to scalar override.

Generated wrappers remain deferred to W4/X8 and require a separate controlled
artifact policy.

## 10. Provenance Contract

Future runtime requests and results should retain enough metadata to audit the
source-to-runtime chain:

- `.experimentspec` path and version;
- `EXTERNAL_INPUT_TRAJECTORIES` declaration source;
- expression source text;
- normalized AST summary;
- target input name;
- source time/value units;
- target time/value units;
- sample policy and concrete sample grid;
- interpolation and extrapolation policies;
- table format;
- table file path and table name;
- table file ownership and cleanup policy;
- wrapper spec id;
- wrapper class and wrapper source path;
- original versus simulated Modelica class;
- generated parameter overrides for wrapper file/table parameters;
- Direct OM working directory, result prefix, result file, logs, and
  diagnostics;
- proof status: prepared-only, fake-bound, real-wrapper-smoked, or failed.

## 11. Diagnostics Contract

Diagnostics must be specific enough to prevent accidental semantic fallbacks.

Required diagnostic classes:

- unsupported external section/version;
- reserved `EXTERNAL_INPUTS` use;
- external `DYNAMIC_INPUT` use;
- invalid expression syntax;
- forbidden callable, Python marker, import marker, or raw Modelica marker;
- unknown symbol or function;
- unit incompatibility;
- missing simulation grid;
- non-finite sampled time or value;
- target input not found in model/wrapper contract;
- attempt to drive non-overridable value by scalar override;
- missing wrapper spec;
- wrapper binding kind mismatch;
- wrapper parameter collision;
- table write failure;
- Direct OM request preparation failure;
- wrapper package load or class-not-found failure;
- runtime simulation failure with preserved OpenModelica logs.

Every dynamic/expression-input failure should report:

- original model class;
- simulated model class, if known;
- wrapper class and source path, if known;
- target input;
- table file path and table name, if prepared;
- parameter overrides generated or attempted;
- OpenModelica command/request fields and logs when runtime has started.

## 12. Future Phase Test Matrix

Phase X2 - parser and inert IR:

- accept minimal `VERSION: 1.2` with `EXTERNAL_INPUT_TRAJECTORIES`;
- reject expression-input sections in `VERSION: 1.1`;
- reject external `DYNAMIC_INPUT`;
- reject reserved `EXTERNAL_INPUTS`;
- preserve source text and target names without lowering.

Phase X3 - static and model-bound validation:

- reject unknown symbols/functions;
- reject forbidden Python/Modelica markers;
- enforce unit/dimension checks;
- reject unknown target inputs;
- reject missing wrapper specs for dynamic targets.

Phase X4 - backend-neutral lowering:

- create inert lowered expression-input specs;
- preserve source, units, sample policy, interpolation, and provenance;
- keep specs without expression inputs behavior-compatible with `VERSION: 1.1`.

Phase X5 - evaluator and table materialization:

- evaluate trusted AST only;
- sample deterministically on the simulation grid;
- reject non-finite values;
- write deterministic `modelica_text` tables;
- record table and expression provenance.

Phase X6/W3 - Direct OM wrapper integration:

- fake runner observes wrapper file/table parameter overrides;
- requests record original class versus wrapper class;
- table artifacts require explicit wrapper contracts;
- optional real CombiTimeTable smoke passes or skips cleanly.

Phase W4/X8 - optional wrapper generation:

- generated source is deterministic, reviewable, and manifest-tracked;
- no raw user Modelica fragments;
- generated artifacts live under controlled output paths, not hidden runtime
  temp directories.

## 13. Migration Notes From VERSION: 1.1

`VERSION: 1.1` remains the current external `.experimentspec` runtime
contract. It must continue to parse and validate existing external files
without expression-input sections.

No current `EXTERNAL_DOSE_SOURCES` or `dose_tables` behavior changes. Those
artifacts remain export-only.

No existing external runner injection path should require expression-input
objects when a spec omits `EXTERNAL_INPUT_TRAJECTORIES`.

`EXTERNAL_INPUT_TRAJECTORIES` belongs to `VERSION: 1.2` only. Parser support is
deferred to X2.

## 14. Explicit Exclusions

X1 does not add:

- parser support for `VERSION: 1.2`;
- `EXTERNAL_INPUT_TRAJECTORIES` runtime behavior;
- `EXTERNAL_INPUTS` behavior;
- direct external `DYNAMIC_INPUT`;
- Python callables;
- raw Modelica expression strings;
- internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or `compile_inputs`
  coupling;
- automatic `dose_tables` to solver-input conversion;
- hidden Modelica source rewriting;
- arbitrary wrapper generation;
- Direct OM real parallel execution;
- FMU input trajectories;
- PyFMI production support;
- R/PKNCA execution;
- NONMEM execution.

## 15. Recommended Following Phase

Recommended next phase:

```text
External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR
```

Reason:

The source contract, reserved names, expression AST boundary, validation
sequence, table-first lowering policy, wrapper binding boundary, provenance
requirements, and future test matrix are now recorded. The next safe step is
to implement parser and inert IR support only, with no validation/lowering/
runtime/evaluator behavior beyond preserving declarations and rejecting
reserved or forbidden sections.
