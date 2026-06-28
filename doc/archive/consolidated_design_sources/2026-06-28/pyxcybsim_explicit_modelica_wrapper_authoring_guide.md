# Phase 15W - Explicit Modelica Wrapper Authoring Guide

Status: expert-facing documentation source for authoring explicit Modelica
wrappers for PyxCybSim Direct OM / OpenModelica workflows. This is a
documentation-only guide. It defines no runtime behavior, parser grammar,
wrapper generation, generated-wrapper registration, or automatic binding.

This guide is intended for expert Modelica and CybSim users who want to provide
explicit wrapper classes that PyxCybSim can simulate safely when an external
workflow needs dynamic input trajectories, table-first expression inputs, or
future `.experimentspec` integration. It is also structured as source material
for later conversion into a LaTeX or book chapter.

## 1. Why Explicit Wrappers Are Needed

OpenModelica parameter overrides and Modelica input wiring solve different
problems.

A scalar parameter override changes a true overridable Modelica parameter, or
in selected cases a start value accepted by the OpenModelica override path. It
does not add equations, connect source blocks, drive protected variables, drive
equation-assigned values, or turn arbitrary variables into inputs.

A dynamic input trajectory is a time-varying signal. It requires a Modelica-side
source, connector, equation, or wrapper contract that the simulated class
already exposes. A table file on disk is only data until a Modelica class reads
it and routes it into an assignable input.

Observed result variables are outputs read after simulation. Observability is
not controllability. A result variable may be visible in an `.mat` result file
while remaining non-overridable and non-assignable during simulation.

Source-observed but non-overridable values are values PyxCybSim or a model
knowledge descriptor can see in source or metadata, but cannot safely control.
Examples include protected variables, internal variables, variables assigned by
equations, or values that are only derived from state and parameters.

Unsupported dynamic targets are targets for which no scalar override and no
explicit wrapper capability exists. They must produce diagnostics. PyxCybSim
must not silently rewrite CybSim source, inject `CombiTimeTable` into arbitrary
models, or generate hidden wrapper source as a fallback.

Explicit wrapper capabilities are user- or repository-supplied Modelica classes
whose behavior is known enough for PyxCybSim to bind data and provenance. The
wrapper class may instantiate the original model internally, expose table-file
parameters, route connector signals, and map result variables.

Future generated-wrapper capabilities may create deterministic Modelica source
artifacts under a controlled policy. In the current block, generated wrappers
remain explicit, reviewable, provenance-tracked artifacts. They are not
automatically registered, automatically selected, or used as default production
bindings unless a later phase designs that policy.

## 2. Control Routes

### A. Scalar Parameter Override

The user declares a scalar value for a true Modelica parameter or accepted start
value. PyxCybSim can validate the declared model class, parameter name, unit
metadata when available, and generated OpenModelica override request. The
simulated class is the original Modelica class. Artifacts are limited to request
metadata, logs, and result files. Provenance must record the original class,
parameter name, override value, units, command/request metadata, and result
location. This route is not allowed for dynamic trajectories or arbitrary
variables.

### B. Existing Explicit Wrapper

The user provides or references a known wrapper capability. PyxCybSim can
validate the wrapper spec, wrapper source path, simulated wrapper class, target
input, file/table parameter names, table columns, result mappings, and
diagnostics. The simulated class is the wrapper class, which may differ from the
conceptual original model class. Artifacts include deterministic table files,
request metadata, logs, result files, and provenance records. This route is not
allowed to mutate arbitrary CybSim source or infer that an observed output is an
input.

### C. Reviewed Generated-Wrapper Artifact Explicitly Supplied By The Caller

The user supplies a generated wrapper artifact as an explicit Modelica source
bundle, together with its manifest, checksum, review metadata, and optional
runtime-smoke evidence. PyxCybSim can validate that the supplied metadata is
self-consistent, review-passed, checksum-matched, and caller-authorized. The
simulated class is the generated wrapper class named by the artifact. Artifacts
include the wrapper source, manifest, review report, optional smoke report,
request metadata, logs, and result files. This route is not automatic generated
wrapper binding; the caller has explicitly provided the artifact.

### D. Unsupported Target With Diagnostics

The user declares a target for which PyxCybSim has neither a scalar override
route nor an explicit wrapper capability. PyxCybSim can validate enough context
to produce a diagnostic: model class, target, source evidence when available,
and why the target is unsupported. No Modelica class should be simulated for
that target. Artifacts are diagnostic records only. This route is not allowed to
fall through to source rewriting, generated wrapper registration, or broad
runtime guesses.

### E. Future Automatic Generated-Wrapper Binding

This route is explicitly out of scope for the current block. A future phase
would need to define eligibility, authorization, deterministic artifact
generation, review policy, manifest/checksum rules, smoke policy, registry
interaction, and diagnostics before PyxCybSim could create and bind generated
wrappers automatically. Until that exists, automatic generated-wrapper binding
remains future-only.

## 3. Explicit Wrapper Concept

In an explicit wrapper route, the conceptual model and simulated Modelica class
may differ.

The original or conceptual model class is the CybSim/OpenModelica model the user
intends to study. The simulated class is the wrapper class that Direct OM loads
and simulates. The wrapper may instantiate the original CybSim model internally,
connect external source blocks, expose input connectors, or map result variables
to stable names. A table-first wrapper commonly exposes string parameters such
as `inputFileName` and `inputTableName`.

PyxCybSim supplies deterministic table artifacts and scalar parameter overrides
for the wrapper parameters. PyxCybSim does not modify arbitrary CybSim source,
inject `CombiTimeTable` into arbitrary models, or change solver, zero-order
hold, event, or state-jump semantics.

Conceptual flow:

```text
.experimentspec external input trajectory
  -> validated safe expression
  -> sampled values
  -> deterministic Modelica text table
  -> explicit wrapper parameters
  -> Direct OM simulation of wrapper class
  -> ExternalSimulationOutcome / diagnostics / provenance
```

## 4. Wrapper Types

### Table-Driven `CombiTimeTable` Wrapper

Use this when the input is naturally represented by a deterministic time/value
table and the wrapper can route `table.y[k]` into an exposed connector or
assignable input. The Modelica assumption is that the wrapper owns a
`Modelica.Blocks.Sources.CombiTimeTable` or equivalent source and that its
interpolation/extrapolation settings match the scientific intent. PyxCybSim
needs metadata for wrapper class, source path, table source type, file/table
parameter names, table name, columns, units, interpolation, extrapolation, and
result mappings. Limitations include table semantics, event semantics,
multi-column schema ambiguity, and target-specific routing. Diagnostics should
cover missing files, table name mismatch, bad columns, unit mismatch, and
unavailable result variables.

### Connector-Input Wrapper

Use this when the original model exposes a connector compatible with a source
block. The wrapper instantiates the original model and connects the source to
the connector. PyxCybSim needs the target connector path, connector dimensions,
input units, source contract, wrapper source path, and result mappings.
Limitations include connector causality, dimensions, and unit compatibility.
Diagnostics should report connector mismatch, non-loadable wrapper class, and
result extraction failures.

### Equation-Input Wrapper For Assignable Inputs

Use this only when the target is a valid assignable input variable and the
wrapper can define an equation such as `model.u = source.y[1]`. The Modelica
assumption is that the variable is an input or otherwise assignable by the
wrapper context. PyxCybSim needs target path, binding kind, source dimensions,
and unit metadata. This is not valid for protected, internal, or
equation-assigned variables.

### Scalar-Override Or Parameterized Wrapper

Use this when the wrapper needs scalar parameters as configuration rather than
time-varying inputs. PyxCybSim can use normal parameter overrides against the
wrapper class. Metadata should identify the original class, simulated wrapper
class, parameter names, units, defaults, result mappings, and provenance.
Limitations are the same as any scalar override: no dynamic signal can be
created by `-override` alone.

### Multi-Input Table Wrapper

Use this when a single table contains time plus multiple value columns, or when
several table sources are routed to several inputs. PyxCybSim needs stable
column metadata, target-to-column mapping, units for each value column, and
result mappings. Diagnostics should reject missing columns, ambiguous units,
inconsistent sample grids, and duplicate parameter ownership.

### Result-Mapping Wrapper

Use this when the wrapper maps model-specific result variables into stable
aliases that PyxCybSim can extract. The wrapper may expose `output Real y` or
similar aliases. PyxCybSim needs Modelica result variable paths, aliases, roles,
units, and required/optional status. Limitations include result-file extraction
support and OpenModelica naming. Diagnostics should preserve both the original
Modelica variable and the PyxCybSim-facing alias.

### Model-Specific Wrapper Around A CybSim Model

Use this for a real CybSim model whose source cannot or should not be changed.
The wrapper instantiates the model, connects explicit sources, and exposes the
desired outputs. PyxCybSim needs both `wrapped_model_class` and
`wrapper_class`, plus source path, target inputs, units, result mappings, and
provenance. Limitations are model-specific and should be documented with the
wrapper.

### Generic Smoke/Test Wrapper

Use this to prove a narrow runtime mechanism without claiming general CybSim
support. The checked-in `CombiTimeTableSmoke.TableSignal` wrapper is such a
path: it reads a table file and exposes `y = table.y[1]`. PyxCybSim can use it
for tests, tutorials, and optional runtime evidence, but it does not prove that
arbitrary CybSim variables are controllable.

### Reviewed Generated Wrapper Treated As An Explicit Artifact

Use this when deterministic wrapper source has been generated, reviewed, and
explicitly supplied by the caller with manifest/checksum metadata. The generated
source is treated like any other explicit wrapper artifact for that call. It is
not registered or selected automatically by the current wrapper registry.

## 5. Minimal Modelica Wrapper Structure

The repository contains this real smoke-wrapper shape, simplified here from
`core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`:

```modelica
within;

package CombiTimeTableSmoke
  model TableSignal
    parameter String inputFileName = "";
    parameter String inputTableName = "u_in";

    Modelica.Blocks.Sources.CombiTimeTable table(
      tableOnFile=true,
      table=[0, 0; 1, 0],
      fileName=inputFileName,
      tableName=inputTableName,
      columns={2},
      smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,
      extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint,
      verboseRead=false);

    output Real y;
  equation
    y = table.y[1];
  end TableSignal;
end CombiTimeTableSmoke;
```

A conceptual wrapper around a CybSim model with an exposed connector/input might
look like this. Treat it as a pattern, not a guaranteed compilable class:

```modelica
within UserWrappers;

model MyModelWithInputTable
  parameter String inputFileName = "";
  parameter String inputTableName = "u_in";

  Modelica.Blocks.Sources.CombiTimeTable inputTable(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2},
    smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,
    extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint);

  CybSim.SomePackage.SomeModel model;
  output Real central_concentration;
equation
  connect(inputTable.y[1], model.u);
  central_concentration = model.central_concentration;
end MyModelWithInputTable;
```

For an assignable `input Real u`, the routing may be an equation rather than a
connector:

```modelica
within UserWrappers;

model MyModelWithAssignableInput
  parameter String inputFileName = "";
  parameter String inputTableName = "u_in";

  Modelica.Blocks.Sources.CombiTimeTable inputTable(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2});

  CybSim.SomePackage.ModelWithInput model;
  output Real observed_y;
equation
  model.u = inputTable.y[1];
  observed_y = model.y;
end MyModelWithAssignableInput;
```

For a multi-column table, metadata must say which columns feed which targets:

```modelica
parameter String inputFileName = "";
parameter String inputTableName = "case_inputs";

Modelica.Blocks.Sources.CombiTimeTable table(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2, 3});

// Conceptual mapping:
// column 1: time, unit s
// column 2: infusion_rate, unit mg/h, target model.infusion_rate
// column 3: covariate_signal, unit kg, target model.weight_signal
```

Do not try to control protected, internal, or equation-assigned variables:

```modelica
model InvalidWrapper
  CybSim.SomePackage.SomeModel model;
equation
  // Anti-pattern: this is invalid unless model.internal_rate is exposed as a
  // valid connector/input/assignable target by the model contract.
  model.internal_rate = 1.0;
end InvalidWrapper;
```

Table semantics that must be documented:

- Table file path: absolute or resolved path passed to the wrapper parameter.
- Table name: Modelica text table name, for example `u_in`.
- Time column: first column by convention for `CombiTimeTable`.
- Value columns: one or more 1-based columns listed in wrapper metadata.
- Interpolation intent: for example piecewise constant / constant segments.
- Extrapolation intent: for example hold last point or error.
- Time units: source time unit and Modelica table time unit must be explicit.
- Value units: each input column needs unit metadata or a documented unitless
  policy.
- Deterministic per-case ownership: each runtime case owns its table artifacts.

## 6. Wrapper Registry And Capability Metadata

PyxCybSim needs enough metadata to distinguish model knowledge, wrapper
capability, and runtime binding.

Model knowledge describes what is known about an original model: classes,
parameters, observed variables, units, source evidence, and known unsupported
targets. It can improve diagnostics and future planning. It does not by itself
authorize runtime binding.

Wrapper capability describes what an explicit wrapper can do: which class is
simulated, which original class it represents, which target it can drive, what
table or scalar parameters it exposes, and which results it maps.

Runtime binding is a concrete case request: table files, parameter overrides,
working directory, result stem, command metadata, logs, diagnostics, and
provenance for one run or batch.

Metadata should include at least:

```text
original_modelica_class
simulated_modelica_class
wrapper_class
wrapper_source_path
wrapped_model_class
target_input
binding_kind
table_source_type
file_parameter_name
table_name_parameter_name
table_name
columns
interpolation
extrapolation
input units
time unit
result variable mappings
source hash/checksum, if available
wrapper version/provenance
OpenModelica load/simulate diagnostics
known unsupported targets
```

The current inert wrapper registry shape includes scalar parameter overrides,
explicit table-file wrapper specs, and unsupported-target diagnostics. It
rejects generated wrapper registration in the W1 registry path. Model knowledge
and capability metadata may support diagnostics and later planning, but they
must not automatically authorize generated-wrapper binding in the current
block.

## 7. Relationship To `.experimentspec`

External `.experimentspec` declarations can control an external Modelica model
only through explicit capabilities. A declaration such as
`EXTERNAL_INPUT_TRAJECTORIES` describes a safe expression and target intent. It
does not directly rewrite Modelica source or turn an arbitrary target into an
input.

Conceptually, table-first declarations bind this way:

```text
EXTERNAL_INPUT_TRAJECTORIES target
  -> static and model-bound validation
  -> safe expression lowering
  -> deterministic table materialization
  -> scalar override or explicit wrapper capability
  -> prepared Direct OM case/request
```

Current W6/W7 behavior should be described narrowly. The implemented
`.experimentspec` table-first route is for the X5/X6 explicit-wrapper path with
explicit artifact ownership, fake-first runner behavior, and optional guarded
real OpenModelica evidence for that same narrow path. It does not make
OpenModelica mandatory and does not broaden runtime behavior to arbitrary
targets.

External `DYNAMIC_INPUT` is not reused. `EXTERNAL_INPUTS` remains reserved
unless a later design enables it. Table-first external input trajectories must
bind to a scalar override or explicit wrapper capability. Targets without
capabilities are rejected. Generated-wrapper auto-binding is future-only.

## 8. Diagnostics

Expected diagnostic categories include:

- unknown model class;
- unknown target input;
- source-observed but non-overridable target;
- scalar override target not accepted by OpenModelica;
- no explicit wrapper capability;
- wrapper source missing;
- wrapper class not loadable;
- table file missing;
- table name mismatch;
- parameter override collision;
- unit mismatch;
- result variable unavailable;
- runtime failure after valid binding.

Diagnostics should preserve:

```text
original model class
simulated class
wrapper class
wrapper source path
target input
binding kind
table file path
table name
generated parameter overrides
OpenModelica command/request metadata
logs/result-file provenance
```

The diagnostic goal is to explain why a route is safe, unsupported, or failed.
It is not to hide the unsupported case behind automatic source editing.

## 9. Validation Checklist For Wrapper Authors

- Expose the target as a connector/input or valid assignable variable.
- Avoid protected, internal, or equation-assigned targets.
- Use explicit table-file parameters such as `inputFileName`.
- Use explicit table-name parameters such as `inputTableName`.
- Keep table names deterministic.
- Declare result variables and stable aliases.
- Document time units and value units.
- Document interpolation and extrapolation intent.
- Test the wrapper independently in OpenModelica.
- Provide wrapper source path, wrapper class, and wrapper version.
- Provide source hash/checksum when available.
- Provide result mappings.
- Confirm whether the wrapper simulates the original model directly or a
  wrapper class.
- Confirm expected output variables and result-file names.
- Preserve provenance for table files, parameter overrides, logs, and results.

## 10. Anti-Patterns

- Relying on `-override` for arbitrary variables.
- Assuming observed result variables are controllable inputs.
- Modifying CybSim source silently.
- Embedding Python callables in Modelica or `.experimentspec` runtime paths.
- Using raw Modelica expression strings from `.experimentspec`.
- Generating hidden temporary Modelica source without manifest/provenance.
- Using generated wrappers as default production bindings.
- Sharing table files across cases in parallel execution.
- Assuming OpenModelica parallelism is thread-safe.
- Changing time grids in wrapper code without preserving the declared output
  time semantics.
- Hiding unit conversions.
- Treating optional runtime smoke evidence as mandatory production support.

## 11. Parallel Execution Considerations

Direct OM process-isolated parallel execution is opt-in. It is not the default
route. Wrappers and table artifacts must behave correctly when separate worker
processes simulate separate cases.

Required practices:

- no shared mutable table files;
- deterministic per-case working directories;
- deterministic result stems;
- one table artifact owner per case;
- no hidden global Modelica state;
- no reliance on shared OpenModelica sessions;
- preserve resolved output times;
- preserve case order and provenance;
- record cleanup and diagnostics.

The wrapper should be deterministic from its parameter overrides and table
artifacts. Parallel execution must not depend on shared sessions, global mutable
files, or uncontrolled result-file names.

## 12. Future Automatic Generated-Wrapper Binding

Before automatic generated-wrapper binding could be enabled, a later phase
would need at least:

- stable model knowledge descriptors;
- explicit wrapper capability metadata;
- generated-wrapper eligibility policy;
- deterministic artifact generation;
- manifest/checksum records;
- equivalence review;
- optional or required runtime smoke policy;
- user authorization in `.experimentspec`;
- prohibition of arbitrary source rewriting;
- diagnostics for unsupported targets.

The current block prepares substrate through model knowledge, wrapper
capability, generated artifact, review, and explicit reviewed-binding phases.
It does not enable automatic generated-wrapper binding. Generated wrappers
remain explicit, reviewable, provenance-tracked artifacts unless a future phase
designs automatic binding.

## 13. Book/Source Suitability Notes

For book conversion, preserve these distinctions:

- scalar parameter override versus dynamic input trajectory;
- original conceptual model class versus simulated wrapper class;
- observed result variable versus controllable input;
- model knowledge versus wrapper capability versus runtime binding;
- explicit wrapper artifact versus automatic generated-wrapper binding;
- fake-first or optional runtime evidence versus mandatory production support.

The narrative should emphasize that PyxCybSim can safely control Direct OM
external inputs only when the Modelica side exposes a valid control route. A
wrapper is a contract, not a license to rewrite arbitrary models.
