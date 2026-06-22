# PyxCybSim Direct OpenModelica Runtime Design

Phase 22D audit and design note for a future direct OpenModelica execution
path in the external CybSim/OpenModelica/FMU layer.

## Scope

This document designs a first-class direct OpenModelica runtime path under
`core.models_mo`. It does not implement the runtime. It does not add
`core.scenarios`, `.experimentspec`, `run_cases`, `run_study`, `StudyPlan`,
`SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, PyFMI, PKNCA/NONMEM,
notebook compatibility shims, or changes inside `CybSim/`.

The future direct OpenModelica path should be parallel to the current FMU path:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

It should not be hidden inside the FMU runner. The preferred future public
entry points are explicit:

```text
run_om_external(...)
run_om_external_case(...)
```

parallel to:

```text
run_fmu_external(...)
run_fmu_external_case(...)
```

## Audit Findings

### Current `OMSessionController`

`core.models_mo.om_session` already provides the right control-layer base for a
future direct runtime:

- import-safe package import with lazy `OMPython` import only when a real
  session is requested;
- injected session object support for pure tests;
- `OMCommandResult` and `OMDiagnostic` for structured command responses;
- `OMSessionConfig` with configured CybSim `package.mo` and FMU output root;
- `load_modelica_standard_library()`;
- `load_cybsim()`;
- `class_exists()`;
- `list_classes()` and `list_candidate_models()`;
- `export_fmu()` through `buildModelFMU`;
- `close()` for sessions exposing `close` or `quit`.

Phase 22C proved that direct simulation can be performed today as notebook-local
control commands:

```text
load CybSim package.mo
existClass(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK)
simulate(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK, ...)
val(time, ...)
val(central.c[lvchems.MD], ...)
```

This is enough for a tutorial demonstration, but it is not yet a robust runtime
contract. The missing pieces are request typing, output variable declarations,
result extraction, diagnostics, unit provenance, temporary-directory policy,
and conversion to `ExternalSimulationOutcome`.

### Current FMU Path

The existing FMU path is stable and should not be generalized or broken:

```text
FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
```

The direct OM path should reuse the downstream external contracts only after it
has produced an `OMSimulationResult`. It should not call FMPy, parse FMU
metadata, or depend on FMU artifacts.

### Downstream External Contracts

`ExternalSimulationOutcome` is already sufficient as the common normalized
outcome:

- `t`: finite non-decreasing time vector;
- `values`: mapping from PyxCybSim-facing variable names to aligned samples;
- `variables`: `ExternalVariableRef` records with external names, aliases,
  roles, units, descriptions, and provenance;
- `model`: `ExternalModelRef`;
- `backend_name`;
- diagnostics;
- provenance;
- success flag;
- optional spec/metadata.

Existing downstream modules consume this outcome without needing backend raw
objects:

- `external_dataset_bridge`;
- `external_timeseries_metrics`;
- `external_exports`.

Therefore the direct OM runtime should normalize into
`ExternalSimulationOutcome`, not into internal scenario result objects.

## Proposed Contracts

The first implementation prototype should add a new module, likely:

```text
core/models_mo/om_runtime.py
```

or, if the team prefers a more explicit name:

```text
core/models_mo/openmodelica_runtime.py
```

Recommended contracts:

```text
OMVariableRequest
OMSimulationRequest
OMSimulationResult
OMSimulationDiagnostic
OMRuntimeCapabilities
OMRuntimeBackend
OMDirectRuntimeBackend
OMRuntimeError
```

These should be small frozen dataclasses or protocols, import-safe without
OMPython, and testable with fake `OMSessionController` or fake session objects.

### `OMVariableRequest`

One requested OpenModelica variable, with no semantic inference from its name.

Recommended fields:

- `name`: exact OpenModelica variable expression, e.g.
  `central.c[lvchems.MD]`;
- `alias`: optional PyxCybSim-facing output name;
- `role`: external role such as `state`, `output`, `input`, `parameter`,
  `local`, or `unknown`;
- `unit`: optional user-declared output unit;
- `description`;
- `required`;
- `unit_source`: optional predeclared value, normally filled by the runtime;
- `metadata`: mapping;
- `provenance`: mapping.

Example:

```python
OMVariableRequest(
    name="central.c[lvchems.MD]",
    alias="central_concentration",
    unit="mol/m3",
)
```

### `OMSimulationRequest`

One direct OpenModelica simulation request.

Recommended fields:

- `model_name`: exact Modelica class path;
- `start_time`;
- `stop_time`;
- `number_of_intervals` or `output_interval`;
- optional explicit `output_times`;
- `time_unit`;
- `variables`: tuple of `OMVariableRequest`;
- `parameter_overrides`: mapping;
- `start_value_overrides`: mapping;
- `simulation_options`: mapping for non-scientific OMC/simulation settings;
- `working_dir`: optional directory for generated result files;
- `cybsim_package`: optional `package.mo` override;
- `load_cybsim`: bool;
- `require_class_exists`: bool;
- `backend_options`: explicit OMC/runtime options;
- `label`;
- `provenance`.

The request should validate:

- non-empty model name;
- `stop_time >= start_time`;
- exactly one supported time-grid declaration where applicable;
- no overlapping parameter/start keys unless explicitly allowed;
- requested variable names are non-empty;
- no simulation execution at construction time.

### `OMSimulationResult`

Backend-neutral direct OM result before external adaptation.

Recommended fields:

- `time`: tuple of floats;
- `variables`: mapping from OM variable name to tuples of values;
- `variable_requests`: tuple of `OMVariableRequest`;
- `backend_name`: e.g. `openmodelica-direct`;
- `model_name`;
- `request`;
- `result_file`: optional path returned by `simulate`;
- `working_dir`;
- `diagnostics`;
- `success`;
- `provenance`.

It should not expose raw OMPython objects as the public result.

### `OMSimulationDiagnostic`

Structured diagnostic for direct OM commands.

Recommended fields:

- `message`;
- `severity`;
- `expression`;
- `raw_response`;
- `exception_type`;
- `exception_message`;
- `result_file`;
- `source`: e.g. `simulate`, `val`, `getErrorString`, `metadata`;
- `provenance`.

It may wrap or reference `OMDiagnostic` from `om_session`, but the runtime
result should own the final diagnostics tuple.

### `OMRuntimeCapabilities`

Recommended fields:

- `backend_name`;
- `can_create_session`;
- `can_load_cybsim`;
- `can_simulate`;
- `can_extract_values`;
- `supports_result_file_extraction`;
- `supports_val_extraction`;
- `supports_parameter_overrides`;
- `supports_start_value_overrides`;
- `dependency_available`;
- diagnostics.

### `OMDirectRuntimeBackend`

Thin backend around an injected or lazily created `OMSessionController`.

Recommended methods:

- `capabilities`;
- `simulate(request: OMSimulationRequest) -> OMSimulationResult`;
- `close()`.

The backend should accept an injected controller for pure tests and create a
real controller lazily only when requested.

## Command Strategy

### Simulation Command

The future backend should invoke OpenModelica with a structured command built
from `OMSimulationRequest`, for example:

```text
simulate(
  Modelica.Class.Name,
  startTime=...,
  stopTime=...,
  numberOfIntervals=...,
  simflags="-override a=b,c=d"
)
```

The initial prototype should keep command generation small and conservative:

- support `startTime`, `stopTime`, and `numberOfIntervals`;
- derive `numberOfIntervals` from `output_interval` only when the interval
  divides the duration cleanly enough for a deterministic grid;
- reserve arbitrary solver flags for explicit `simulation_options`;
- quote paths with the existing `quote_om_string()` helper;
- record the final expression in diagnostics/provenance.

### Parameter and Start-Value Overrides

OpenModelica can accept overrides through simulation flags such as:

```text
simflags="-override a=b,c=d"
```

The future API must keep these categories distinct:

- model parameters;
- start values;
- simulation options;
- output variable requests.

Do not assume that every `ExternalCaseSpec` override is a valid Modelica
override. Future `external_case_to_om_request(...)` should require explicit
mapping from external case override names to Modelica override names, or should
only pass already-Modelica-named overrides.

Recommended first policy:

- merge `parameter_overrides` and `start_value_overrides` into a single OMC
  override string only after checking duplicate keys;
- preserve the original categories in request/result provenance;
- quote or reject values that cannot be represented safely in
  `-override`;
- reject complex structured values until a typed input-trajectory policy exists.

## Result Extraction Strategy

Three extraction strategies are possible.

### Repeated `val(variable, time)` Calls

This matches the historical notebook and Phase 22C tutorial.

Pros:

- simple;
- easy to mock;
- no additional parser;
- works through `OMSessionController.send(...)`;
- lets the caller define an explicit output grid.

Cons:

- many OMC round-trips for large grids or many variables;
- relies on the active simulation result context unless the result file is
  selected explicitly;
- may hide interpolation behavior performed by OpenModelica.

Recommended for Phase 22E prototype.

### Result File Extraction

OpenModelica writes result files, often `.mat`. Reading them directly can be
faster and less chatty.

Pros:

- better for many variables and large grids;
- can preserve the result artifact path;
- avoids repeated OMC value calls after simulation.

Cons:

- requires a stable parser/tooling decision;
- may introduce extra optional dependencies or file-format assumptions;
- needs more tests across OpenModelica versions.

Recommended future hardening after the `val(...)` prototype.

### Hybrid Approach

The backend can simulate into a controlled working directory, keep the result
file path, and initially extract requested variables through `val(...)`.
Later, a result-file extractor can be added behind an explicit extraction
policy.

Recommended long-term policy:

```text
extraction_policy = "val" | "result_file"
```

Phase 22E should implement only `"val"`.

## Working Directory and Result Files

Direct OM simulation writes artifacts. The runtime must not spray generated
files into the repository root.

Recommended policy:

- `OMSimulationRequest.working_dir` may be supplied by the caller;
- if absent, create a temporary directory for the run;
- use `OpenModelica.Scripting.cd(...)` to enter the working directory;
- restore the previous OMC working directory after simulation;
- preserve `working_dir`, returned result file, and whether the directory was
  caller-owned in provenance;
- never delete caller-owned directories;
- for temporary directories, either keep for debugging only when requested or
  clean after extracting values.

The first implementation should prefer temporary directories for API calls and
tutorial-chosen directories for book demonstrations.

## Diagnostics Policy

Every command should produce or contribute to structured diagnostics:

- `loadModel(Modelica)`;
- `loadFile(package.mo)`;
- `existClass(...)` or class validation;
- working directory changes;
- `simulate(...)`;
- every failed `val(...)`;
- `getErrorString()` when an expression returns `false`.

The result should preserve:

- expression string;
- raw response;
- severity;
- exception type/message;
- result file when known;
- model name and variable name context.

Missing required output variables should fail clearly. Optional variables may
produce warnings and be absent from the normalized result.

## Unit Policy

Direct OM unit extraction is less reliable than FMU XML metadata unless tested
against specific OpenModelica APIs. The first robust API must therefore support
user-declared units on `OMVariableRequest`.

Required precedence:

```text
known OM unit
  > user-declared unit
  > explicit SI/default Modelica fallback
  > None
```

Policy details:

- do not infer units from variable names;
- preserve OM-provided units only if the implementation can obtain them through
  a tested OpenModelica command;
- allow `OMVariableRequest.unit` as the main reliable Phase 22E unit source;
- record `unit_source` for each normalized external variable:
  - `openmodelica`;
  - `user`;
  - `modelica_si_default`;
  - `unknown`;
- apply the Modelica default/SI fallback only when the request explicitly
  enables it, for example `use_modelica_default_units=True`;
- if no reliable unit is available and no explicit fallback is enabled, store
  `unit=None` and `unit_source="unknown"`;
- leave unit conversion to `external_dataset_bridge`.

The direct OM runtime should extract values and unit metadata. It should not
convert units silently.

## Time Policy

`OMSimulationRequest` should define the time domain explicitly:

- `start_time`;
- `stop_time`;
- `number_of_intervals` or `output_interval`;
- optional future `output_times`;
- `time_unit`.

Recommended initial policy:

- require finite `start_time` and `stop_time`;
- require `stop_time >= start_time`;
- support `number_of_intervals` directly;
- support `output_interval` by deriving a deterministic grid and
  `number_of_intervals` when possible;
- keep arbitrary `output_times` future unless implemented as repeated
  `val(...)` extraction over caller-supplied times after a simulation with an
  adequate interval;
- return a finite non-decreasing time vector;
- do not interpolate in PyxCybSim;
- document that OpenModelica may interpolate `val(...)` internally;
- use request `time_unit` if provided;
- if absent, record the explicit Modelica default assumption: time is seconds.

The result provenance should include the time-unit source:

```text
time_unit_source = "user" | "modelica_default"
```

## Output Variable Policy

Output variables must be explicit. The future API should not run all variables
by default for normalized external workflows.

Recommended behavior:

- require at least one `OMVariableRequest` for `run_om_external(...)`;
- each request has exact OM variable name plus optional alias;
- normalize values under `alias` if supplied, otherwise under exact name;
- preserve exact OM name in `ExternalVariableRef.external_name`;
- preserve alias in `ExternalVariableRef.name`;
- reject missing required variables;
- preserve optional missing variables as warning diagnostics.

## External Case Relationship

The implementation should prefer a parallel OM case runner:

```text
run_om_external_case(...)
```

not hidden dispatch inside `run_fmu_external_case(...)`.

Two options exist:

### Option A: Reuse `ExternalCaseSpec` with OM Mapping

Pros:

- reuses case metadata, time, requested outputs, backend options, provenance;
- aligns with batch/study/population builders eventually.

Cons:

- `ExternalCaseSpec` currently requires an `fmu_path`;
- FMU-specific field names would be awkward for direct Modelica classes.

### Option B: Add `OMExternalCaseSpec`

Pros:

- exact fields for Modelica class name, package loading, and OM working dirs;
- avoids weakening or overloading the FMU case API;
- keeps the parallel path explicit.

Cons:

- duplicates some case metadata/time/override concepts.

Recommendation for Phase 22E:

- add `OMSimulationRequest` and `run_om_external(...)` first;
- add `OMExternalCaseSpec` or equivalent only if a case-level API is included;
- do not mutate `ExternalCaseSpec` in the first OM runtime prototype;
- later evaluate a shared abstract external case-definition builder if OM and
  FMU case APIs need common construction.

## Batch Execution Strategy

Initial direct OM batch execution should not alter `run_external_batch(...)`.

Two safe approaches:

1. Use the existing external batch runner with an injected compatible OM case
   runner only after an OM case spec is stable.
2. Add a separate `run_om_external_batch(...)` later, if OM case objects differ
   too much from FMU case objects.

For Phase 22E, keep batch execution out of scope unless the single-case OM
runner lands cleanly. The existing `run_external_batch(...)` should remain
FMU-oriented by default.

## Result Normalization

A pure adapter helper should convert direct OM results to the existing external
outcome:

```text
om_result_to_external_outcome(...)
```

Recommended normalized fields:

- `ExternalModelRef`:
  - `name=request.model_name`;
  - `backend_family="openmodelica"`;
  - no artifact path unless a result file is treated as artifact provenance;
  - provenance with package path, result file, working directory, and backend.
- `ExternalVariableRef` for each requested variable:
  - `external_name=requested.name`;
  - `name=requested.alias or requested.name`;
  - `role=requested.role or "unknown"`;
  - `unit` from the unit precedence policy;
  - `description`;
  - provenance with `unit_source` and extraction method.
- `ExternalSimulationSpec`:
  - backend name `openmodelica-direct`;
  - parameter and start-value overrides preserved separately;
  - requested outputs preserved.
- `ExternalSimulationOutcome`:
  - `t=result.time`;
  - `values` keyed by aliases or exact names;
  - `backend_name="openmodelica-direct"`;
  - diagnostics from commands and extraction;
  - provenance with command expressions, result file, working directory, and
    time-unit source.

The adapter should be pure and should not call OpenModelica.

## Relationship With the FMU Path

The direct OM path and FMU path should remain separate at execution time:

```text
Direct OM:
  Modelica class
    -> OMSimulationRequest
    -> OMDirectRuntimeBackend
    -> OMSimulationResult
    -> ExternalSimulationOutcome

FMU:
  FMU artifact
    -> FMUSimulationRequest
    -> FMPyRuntimeBackend
    -> FMUSimulationResult
    -> ExternalSimulationOutcome
```

Shared downstream infrastructure begins only at `ExternalSimulationOutcome`.

Do not introduce hidden backend dispatch in `run_fmu_external(...)` or
`run_fmu_external_case(...)`. If a future common function is useful, it should
be named generically and accept already-normalized backend-specific request
objects, not infer execution mode from ambiguous fields.

## Import Safety

All new OM runtime modules must import safely without:

- OMPython;
- OpenModelica;
- FMPy;
- PyFMI;
- local FMUs;
- local `CybSim/` contents.

Real OMPython session creation must remain lazy and localized. Missing
OMPython/OpenModelica should raise a clear error only when a real direct OM run
is requested.

## Tutorial and Book Updates

After implementation, update the tutorial notebooks to replace direct
notebook-local `controller.send("simulate(...)")` snippets with the stable API
where appropriate:

```text
run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

The tutorials should still show the distinction between:

- direct OM execution of a Modelica class;
- FMU execution of an artifact through FMPy.

The direct OM tutorial should keep a small advanced cell showing raw
`OMSessionController.send(...)` only as a control-layer diagnostic, not as the
main runtime workflow.

## Recommended Phase 22E Prototype

Phase 22E should implement the smallest useful direct OM runtime:

1. Add `core.models_mo.om_runtime` or `core.models_mo.openmodelica_runtime`.
2. Define:
   - `OMVariableRequest`;
   - `OMSimulationRequest`;
   - `OMSimulationResult`;
   - `OMSimulationDiagnostic`;
   - `OMRuntimeCapabilities`;
   - `OMDirectRuntimeBackend`;
   - `OMRuntimeError`.
3. Implement `OMDirectRuntimeBackend` with injected `OMSessionController`.
4. Support:
   - optional CybSim loading;
   - class existence validation;
   - controlled working directory;
   - `simulate(...)`;
   - repeated `val(variable, time)` extraction over a deterministic grid;
   - parameter/start-value overrides through conservative `-override`;
   - user-declared units and explicit default time unit provenance.
5. Add pure adapter:
   - `om_result_to_external_outcome(...)`.
6. Add explicit runner:
   - `run_om_external(...)`.
7. Defer:
   - `run_om_external_case(...)`;
   - OM batch execution;
   - result-file parsing;
   - metadata-driven unit extraction;
   - input trajectories;
   - notebooks, until the later Phase 22F tutorial migration.

Phase 22E/22F status notes below supersede this original recommendation where
implementation has already occurred.

## Recommended Tests for Phase 22E

Pure tests with fake sessions:

- module imports without OMPython/OpenModelica/FMPy/PyFMI;
- `OMSimulationRequest` validates model name, time interval, variables, and
  override collisions;
- simulate command formation;
- working directory change and restore;
- `load_cybsim` and `class_exists` calls when requested;
- `val(...)` extraction command formation and result normalization;
- missing required variable diagnostic/error;
- optional missing variable warning;
- parameter/start-value override string construction;
- user-declared unit propagation;
- explicit Modelica default time unit provenance;
- `om_result_to_external_outcome(...)` creates an
  `ExternalSimulationOutcome`;
- no raw OMPython objects exposed;
- no import or use of `core.scenarios`;
- no PyFMI references.

Gated integration tests:

- `preflight_runtime.py modelica fmu`;
- load configured CybSim package when available;
- run
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` for a short interval;
- extract `central.c[lvchems.MD]`;
- normalize to `ExternalSimulationOutcome`;
- bridge to long table and compute one generic metric.

Integration tests must be marked/gated and skipped when OMPython,
OpenModelica, or configured `CybSim/package.mo` is unavailable.

## Non-Goals Preserved

- No internal `core.scenarios` runner.
- No `run_cases`, `run_plan`, or `run_study` integration.
- No `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`
  conversion.
- No `.experimentspec` execution or external engine declaration.
- No PKNCA/NONMEM export/import.
- No PyFMI backend, dependency, optional extra, import, or tests.
- No multi-FMU co-simulation or master algorithm.
- No changes inside `CybSim/`.
- No production code in Phase 22D.

## Phase 22E Implementation Note

Phase 22E implemented the minimal direct OpenModelica runtime prototype in
`core.models_mo.om_runtime`.

Implemented contracts:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`.

Implemented helpers:

- `om_result_to_external_outcome(...)`;
- `run_om_external(...)`;
- `run_om_external_case(...)`.

The direct OM execution flow is now:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The backend uses `OMSessionController` as its low-level boundary. It can use an
injected controller for tests or lazily create a real controller only when a
real simulation is requested. It can optionally load CybSim, optionally verify
class existence, enter a controlled working directory, execute `simulate(...)`,
and extract explicitly requested variables through repeated `val(variable,
time)` calls.

The prototype supports one explicit time-grid declaration per request:

- `output_times`;
- `number_of_intervals`;
- or `output_interval` when it divides the duration deterministically.

It returns finite non-decreasing time vectors. It does not interpolate inside
PyxCybSim; values are whatever OpenModelica returns through `val(...)` at the
requested times.

Unit handling is intentionally conservative. Phase 22E does not query
OpenModelica unit metadata. It supports user-declared variable units and the
explicit Modelica/SI default fallback flag. Per-variable `unit_source` is
preserved as:

- `openmodelica`, reserved for future reliable metadata extraction;
- `user`;
- `modelica_si_default`;
- `unknown`.

Time unit provenance is preserved as `user`, `modelica_si_default`, or
`unknown`. Unit conversion remains in `external_dataset_bridge`.

Parameter and start-value overrides are supported through a conservative
`simflags="-override ..."` string for scalar finite numeric, boolean, and
simple string values. Duplicate parameter/start keys are rejected. Complex
override values are rejected with `OMRuntimeError`; they are not ignored.

`run_om_external_case(...)` is explicit and OM-request based. It does not
consume or overload the FMU-specific `ExternalCaseSpec`. It only merges
case-level metadata/provenance into an `OMSimulationRequest` before calling the
direct OM runner.

Phase 22G completed the metadata/result extraction design in
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

Still deferred:

- Phase 22I: design richer simulation options, input trajectories/external
  inputs, direct OM batch execution, relationship to `ExternalBatchSpec`,
  reuse or non-reuse of `ExternalExecutionPolicy`, failure handling,
  per-case working directories, and parallel execution safety;
- declarative external OM specs;
- optional marked real-CybSim integration tests for the direct OM runtime
  after the metadata/result extraction design is accepted.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They remain a
Phase 22I design topic and must not be prototyped before that design.

## Phase 22F Tutorial Migration and Gated CybSim Smoke Note

Phase 22F migrated
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` from
notebook-local direct `OMSessionController.send("simulate(...)")` /
`send("val(...)")` calls to the public `core.models_mo.om_runtime` API.

The primary notebook path is now:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> matplotlib plot
```

The inspected `run_om_external(...)` helper returns an
`ExternalSimulationOutcome` directly. The notebook therefore does not perform a
duplicate conversion. The lower-level backend path remains available and
documented as:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Manual `OMSessionController.send(...)` examples remain only in the low-level
diagnostic/control subsection.

The real CybSim smoke attempts the class:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

with:

```python
OMVariableRequest(
    name="central.c[lvchems.MD]",
    alias="central_concentration",
    unit=None,
    unit_source="unknown",
    required=True,
    role="output",
    description="Central concentration of MD from the historical CybSim notebook",
)
```

The smoke is explicitly optional and skips if OMPython, OpenModelica,
`CybSim/package.mo`, the target Modelica class, simulation execution, or the
requested variable is unavailable. When skipped, the notebook uses a clearly
labelled synthetic `ExternalSimulationOutcome` only for the downstream
bridge/metrics/plot demonstration.

Unit policy remains conservative:

- units are not inferred from `central.c[lvchems.MD]`;
- Phase 22F does not add unit metadata querying;
- the tutorial uses `unit=None` and `unit_source="unknown"` for the requested
  central concentration;
- the current `OMVariableRequest.role` contract does not include
  `"observable"`, so the runtime request uses `role="output"` and the dataset
  bridge maps the variable to `role="observable"`;
- future reliable metadata or a user-declared unit can be preserved through the
  same request and bridge path.

The Ryu2022 FMU tutorial section remains a separate FMU/FMPy path and continues
to use the recursive FMU search root `core/models_mo/models` plus the
bundled-family convention `core/models_mo/models/fmu/<model_family>/`.

## Phase 22G Metadata and Result Extraction Design Note

Phase 22G added the focused design document
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

The design keeps the current direct OM API contract intact and recommends that
Phase 22H preserve `val(...)` as the default extraction path while introducing
metadata/result-file provenance and cleanup diagnostics behind private helper
boundaries. Result-file parsing remains secondary until parser reliability,
metadata availability, and Windows result-file lifecycle behavior are proven.

The recommended conceptual `unit_source` vocabulary is:

- `request`;
- `openmodelica_metadata`;
- `result_file_metadata`;
- `modelica_si_fallback`;
- `unknown`.

The current implementation values (`user`, `openmodelica`,
`modelica_si_default`, and `unknown`) must remain backward-compatible if Phase
22H normalizes or extends this vocabulary.

The design explicitly incorporates the Phase 22F/22G Windows result-file lock
observation:

```text
PermissionError [WinError 32] ... *_res.mat
```

Future cleanup failures should be surfaced as diagnostics and should not make a
successful non-strict simulation fail solely because OpenModelica still holds a
result-file handle. Phase 22G did not implement this behavior; it only designs
it for Phase 22H.

## Phase 22H Metadata and Result Extraction Prototype Note

Phase 22H implemented the conservative metadata/provenance and result-file
lifecycle prototype while preserving the direct OM public execution paths:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

and:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The primary result extraction mechanism remains repeated `val(...)`. Phase 22H
does not parse MAT or CSV result files and does not make result-file parsing
primary.

Implemented runtime scaffolding:

- private `core.models_mo._om_metadata` helpers for normalized unit-source
  provenance and optional, failure-tolerant metadata queries;
- private `core.models_mo._om_result_files` helpers for result-file path,
  format, source, ownership, and cleanup provenance;
- optional `query_variable_metadata=False` on `OMSimulationRequest` and
  `run_om_external(...)`;
- normalized new unit-source values: `request`, `openmodelica_metadata`,
  `result_file_metadata`, `modelica_si_fallback`, and `unknown`;
- backward-compatible acceptance of legacy `user`, `openmodelica`, and
  `modelica_si_default` request values;
- best-effort cleanup diagnostics for runtime-owned temporary directories,
  including non-fatal `PermissionError [WinError 32]` result-file locks.

Caller-supplied working directories are recorded as caller-owned and are not
deleted by the runtime. Runtime-owned cleanup failure is reported through
diagnostics/provenance and does not turn successful `val(...)` extraction into
a failed simulation.

Still deferred after Phase 22H:

- result-file parsing;
- making result-file parsing primary;
- richer simulation options;
- input trajectories or external input tables;
- direct OM batch execution;
- `ExternalBatchSpec` / `ExternalExecutionPolicy` integration;
- parallel OM execution;
- `.experimentspec` integration.

## Phase 22I Execution Options, Inputs, and Batch Design Note

Phase 22I added
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It is a design-only phase and does not change production runtime behavior.

The design keeps the post-22H baseline intact:

- `run_om_external(...)` remains the primary direct OM API path for one run;
- `OMDirectRuntimeBackend.simulate(...)` remains the lower-level explicit path;
- repeated OpenModelica `val(...)` remains the primary extraction mechanism;
- result-file parsing remains secondary/deferred;
- optional metadata querying remains failure-tolerant;
- direct OM and FMU/FMPy execution remain separate paths.

Phase 22I recommends that future direct OM simulation options be explicit,
allowlisted, provenance-recorded fields rather than arbitrary OpenModelica
command strings. It also concludes that direct OM input trajectories require
Modelica-specific design because they may depend on tables,
`CombiTimeTable`, external files, wrapper models, redeclarations, or model
changes.

The roadmap recommendation from Phase 22I is to continue directly to Phase 23:
External Stochastic Population Design. Direct OM batch execution, per-case
working directories, result-file collision policy, timeout policy, and parallel
execution safety remain non-blocking implementation debt for a later prototype.
