# PyxCybSim Direct OpenModelica Input Trajectory Design

Status: External Layer vNext Phase 1 design. This document defines a direct
OpenModelica input trajectory direction without implementing runtime behavior.

## 1. Current Direct OM Baseline

The current direct OpenModelica path is external-layer only and lives under
`core.models_mo`.

Single-run baseline:

- `OMVariableRequest` declares requested output variables, aliases, roles,
  required flags, units, unit sources, metadata, and provenance.
- `OMSimulationRequest` describes one Modelica class simulation, including
  start/stop time, exactly one output grid policy, scalar parameter overrides,
  scalar start-value overrides, optional working directory, optional result
  prefix, unit policy, metadata, and provenance.
- `run_om_external(...)` executes one `OMSimulationRequest` through
  `OMDirectRuntimeBackend` or an injected backend and returns
  `ExternalSimulationOutcome`.

Sequential direct OM case/batch baseline:

- `OMExternalCaseSpec` wraps one direct OM case around a Modelica class,
  requested variables, scalar overrides, time grid, safe backend options,
  working directory, result-file stem, metadata, and provenance.
- `OMExternalBatchSpec` enumerates direct OM cases with optional shared safe
  backend options, caller-owned working-directory root, execution policy,
  metadata, and provenance.
- `run_om_external_case_spec(...)` maps one `OMExternalCaseSpec` to
  `OMSimulationRequest`.
- `run_om_external_batch(...)` executes cases sequentially, preserves order,
  records partial successes and external failed cases, and rejects parallel
  execution.

Current direct OM input support is limited to scalar parameter and start-value
overrides. There is no supported time-varying direct OM input trajectory path,
external table input path, or `CombiTimeTable` workflow.

## 2. Problem Statement

Direct OM input trajectories are Modelica execution inputs, not internal
PyxCybSim scenario inputs. A time-varying signal supplied to a Modelica model
depends on the model structure: it may be an input connector, a source block,
a table component, a wrapper model, a parameterized file path, or a compiled
variant.

For that reason, direct OM input trajectories must not use the internal
PyxCybSim input system as their source of truth. The external direct OM design
must not reuse `DoseEvent`, `UFunctionEvent`, `InputOptions`,
`compile_inputs`, or pharmacometric `CMT`/`EVID`/`AMT`/`RATE` semantics as the
runtime meaning of a direct OM input. Those concepts may appear in future
explicit export or comparison layers, but they cannot define the direct OM
input contract.

The direct OM contract needs to preserve:

- Modelica variable/source binding;
- time grid semantics;
- interpolation and extrapolation policy;
- units and unit-source provenance;
- file ownership and working-directory behavior;
- diagnostics that fail loudly when a model cannot accept the requested input.

## 3. Candidate Input Mechanisms

`Modelica.Blocks.Sources.CombiTimeTable`

- Strong candidate for a first real Modelica implementation because it is a
  standard table-based source block.
- Requires a model or wrapper that already exposes the table component or a
  parameterized table file path.
- Interpolation, extrapolation, event generation, smoothness, and column
  selection must be explicit. PyxCybSim must not assume default settings are
  scientifically acceptable.

External CSV/table files

- Good fit for fake-first tests and deterministic per-case artifacts.
- Requires a stable schema, likely one time column plus one or more scalar
  value columns.
- Needs collision avoidance, cleanup policy, caller-owned versus runtime-owned
  policy, and provenance.
- May need conversion to Modelica table formats if the model expects a
  non-CSV representation.

Parameterized file paths

- Best first Modelica binding mechanism when a wrapper model exposes a
  parameter such as `inputTableFile`.
- Keeps PyxCybSim from rewriting Modelica source.
- Requires safe string quoting in OpenModelica command construction and clear
  diagnostics when the parameter is absent or unsupported.

Replaceable source blocks

- Useful for model families designed for source replacement.
- Riskier for a first prototype because redeclarations can alter model
  structure and may depend on package-specific source classes.
- Should remain design-only until a strict wrapper contract exists.

Model wrapper variants

- Safe when the wrapper is explicit source controlled by the user or project.
- The wrapper can connect table outputs to model input connectors and expose
  a file path parameter.
- PyxCybSim should invoke the named wrapper class rather than performing hidden
  source replacement.

Start-value/parameter-only approximations

- Already supported for scalar constants.
- Not a general trajectory mechanism. A constant parameter can approximate a
  constant input only when the model explicitly interprets that parameter as a
  constant source.
- Should be documented as an approximation, not silently treated as an input
  trajectory.

Precompiled model variants

- Useful when models are generated or compiled with embedded table resources.
- Poor first prototype fit because it can multiply model artifacts and blur
  provenance.
- May be relevant later for performance or regulatory reproducibility.

OM command-line or simulation flags

- OpenModelica flags may select result behavior, output format, or file names,
  but they are not a portable general input trajectory mechanism.
- Arbitrary flags must remain rejected unless explicitly designed and
  allowlisted.

Result-file and working-directory implications

- Input table files and result files share per-case filesystem concerns.
- Direct OM already records working-directory ownership and result-file
  provenance. Input files must join the same provenance family rather than
  becoming untracked side effects.

## 4. Minimal Supported Trajectory Class

The recommended first supported subset is:

- scalar time/value trajectories;
- one explicit time column and one value column per named Modelica input/source
  binding;
- piecewise constant interpolation and piecewise linear interpolation, with
  piecewise constant as the first implementation candidate;
- explicit interpolation policy, for example `constant` or `linear`;
- explicit extrapolation policy, initially `hold` or `error`;
- finite numeric time and value arrays;
- strictly increasing time values;
- one or more named Modelica input/source variables, each with a stable binding
  name and optional table column name;
- explicit `time_unit`, `value_unit`, and `unit_source`;
- no unit inference from variable names;
- caller-owned or runtime-owned file policy recorded in provenance.

Unsupported in the first subset:

- vector, matrix, or multidimensional trajectories;
- event-table semantics;
- automatic dose/regimen lowering;
- implicit unit conversion;
- hidden model rewriting;
- automatic source replacement.

## 5. Model Requirements

A Modelica model must expose a safe binding point before PyxCybSim can supply a
trajectory. Acceptable first-phase model contracts are:

- a named input connector wired by an explicit user-supplied wrapper model;
- a parameterized table file path consumed by a known table source component;
- a wrapper model with `Modelica.Blocks.Sources.CombiTimeTable` and explicit
  column/time/interpolation settings;
- a replaceable source component only after a future design defines the
  redeclaration contract.

The model contract must be explicit. PyxCybSim should not search for arbitrary
source blocks, mutate hidden source components, or infer that a variable name
can be overwritten safely.

The first prototype should require the caller to provide the binding parameter
or source variable name and should record it in request provenance. A missing
binding should be a validation error, not a fallback to scalar overrides.

## 6. File and Working-Directory Policy

Input trajectory files should be per-case artifacts.

Recommended policy:

- write runtime-owned trajectory files under the direct OM per-case working
  directory when one exists;
- when a batch root is supplied, place each case in its deterministic
  subdirectory, alongside the case result file;
- use deterministic names derived from case index, safe case id, and binding
  name, for example `0001_case_A_input_u.csv`;
- slug unsafe path components and reject names that cannot produce a safe
  filename;
- avoid writing outside the case working directory unless the caller supplies
  an explicit caller-owned file path;
- never delete caller-owned input files;
- cleanup runtime-owned input files only as part of runtime-owned temporary
  directory cleanup;
- record file paths, ownership, schema version, interpolation policy,
  extrapolation policy, and cleanup status in provenance.

Windows file-lock considerations:

- OpenModelica or the result parser may keep files open briefly after
  simulation.
- Cleanup failures should be non-fatal diagnostics when the simulation
  succeeded and the directory was runtime-owned.
- Caller-owned directories and input files should be preserved.

## 7. Units and Time Policy

Time policy:

- `time_unit` is required for the trajectory unless inherited explicitly from
  the `OMSimulationRequest.time_unit`;
- no unit inference from variable names;
- no automatic conversion in the first prototype;
- trajectory time values must be finite and strictly increasing;
- the trajectory time domain must be checked against the simulation interval.

Input unit policy:

- each trajectory requires `value_unit` or an explicit documented reason for
  `None`;
- `unit_source` must be explicit, using the existing normalized vocabulary
  where possible: `request`, `openmodelica_metadata`,
  `result_file_metadata`, `modelica_si_fallback`, or `unknown`;
- request-declared units win over metadata if a future metadata check
  conflicts, with a diagnostic;
- unit conversion is deferred.

## 8. Batch Interaction

`OMExternalCaseSpec` should eventually own per-case trajectory declarations.
`OMExternalBatchSpec` should not define implicit shared trajectories unless a
future design defines safe merging rules.

Recommended first interaction:

- each case declares its own input trajectories;
- batch-level working-directory root creates deterministic per-case
  directories;
- table filenames include case order and case id;
- sequential execution remains the only supported mode;
- provenance records case id, batch id, input file paths, ownership, and
  policies;
- future parallel execution must require independent OM sessions or
  process-isolated workers, independent working directories, unique input
  files, and unique result files.

## 9. Validation and Diagnostics

The first prototype should raise structured diagnostics for:

- missing model input binding or missing file-path parameter;
- unsupported interpolation policy;
- unsupported extrapolation policy;
- non-monotonic time grid;
- duplicate time values;
- non-finite time or value entries;
- missing units when units are required;
- unsupported unit conversion request;
- file-write failure;
- cleanup failure;
- unsupported multidimensional trajectories;
- unsafe model modification request;
- unsafe or non-portable file name;
- caller-owned file path outside the allowed working area when policy forbids
  it;
- trajectory time domain incompatible with simulation start/stop time;
- unsupported attempt to pass trajectory declarations through generic
  `backend_options`.

Diagnostics should identify the case id, binding name, file path when known,
policy field, and whether the failure happened during validation, table
materialization, request mapping, simulation, or cleanup.

## 10. Prototype Recommendation

External Layer vNext Phase 2 should be conservative and fake-testable.

Recommended minimal scope:

- dataclasses for scalar direct OM input trajectories and table bindings;
- validation for finite values, strictly increasing times, units, interpolation
  policy, extrapolation policy, and ownership;
- deterministic table-file writer;
- `OMExternalCaseSpec` adapter extension or a closely scoped companion helper
  that maps trajectories to a future `OMSimulationRequest` extension;
- fake runner tests proving request/provenance propagation and rejection paths;
- optional marked real OM smoke using a tiny wrapper model with an explicit
  table-file parameter.

Phase 2 should not add parallel execution, `.experimentspec` syntax,
stochastic execution, R/PKNCA execution, NONMEM execution, or PyFMI support.

## 11. Relationship with Future .experimentspec

Direct OM input trajectories can later be exposed declaratively only after the
Python API exists and has fake tests. A future external `.experimentspec`
extension might add an explicit external input block that references:

- model binding name;
- interpolation policy;
- extrapolation policy;
- time unit;
- value unit;
- inline table data or external table file reference;
- ownership policy;
- optional metadata/provenance.

That declarative extension must remain in the external V1.1+ branch and lower
to external direct OM contracts. It must not enter internal scenario input
compilation or internal scenario execution.

## 12. Non-Goals

This design does not implement or approve:

- direct OM parallel execution;
- arbitrary Modelica source rewriting;
- hidden source replacement;
- internal dose-event semantics;
- full PBPK input libraries;
- stochastic input trajectory execution;
- PyFMI;
- R/PKNCA execution;
- NONMEM execution;
- new `.experimentspec` syntax;
- conversion of external results into internal scenario runtime objects.

## 13. Phase 1 Decision

Proceed to a fake-first Phase 2 prototype with scalar, explicit, table-backed
direct OM input trajectories, keeping implementation under `core.models_mo`
and preserving the external execution boundary.
