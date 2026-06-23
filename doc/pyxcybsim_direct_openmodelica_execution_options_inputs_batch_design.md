# PyxCybSim Direct OpenModelica Execution Options, Inputs, and Batch Design

Phase 22I is a design-only phase for the direct OpenModelica runtime. It closes
the remaining execution-option, external-input, and batch-design questions from
Phases 22F through 22H without implementing those features.

The architectural rule remains unchanged:

```text
External execution remains external.
```

Direct OpenModelica execution must remain separate from the FMU/FMPy path and
must not be converted into internal `core.scenarios` execution objects.

## 1. Current Direct OM Runtime Baseline

After Phase 22H, the public direct OM runtime surface is:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

The lower-level explicit path remains:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Current capabilities:

- `OMVariableRequest` declares requested variables, aliases, roles,
  descriptions, required flags, units, and normalized `unit_source`
  provenance.
- `OMSimulationRequest` describes one model run, including time bounds, output
  grid, requested variables, parameter overrides, start-value overrides,
  optional working directory, result prefix, provenance, and
  `query_variable_metadata=False` by default.
- `OMDirectRuntimeBackend` performs one OpenModelica `simulate(...)` call and
  extracts requested values through repeated `val(...)`.
- `OMSimulationResult` preserves values, diagnostics, request provenance,
  result-file provenance, cleanup diagnostics, and optional metadata-query
  diagnostics.
- `run_om_external(...)` returns `ExternalSimulationOutcome` directly.
- `run_om_external_case(...)` remains an OM-request convenience path, not an
  `ExternalCaseSpec` runner.

Phase 22H added private helpers:

- `core.models_mo._om_metadata` for normalized metadata/unit-source
  provenance and optional best-effort OpenModelica metadata probing.
- `core.models_mo._om_result_files` for result-file path normalization,
  ownership, format annotation, and cleanup diagnostics.

The baseline is single-run oriented. It is not yet a robust direct OM batch
runtime, input-trajectory runtime, or parallel execution layer.

## 2. Richer Simulation Options

Direct OM simulation options should be extended conservatively. Options that
can change scientific interpretation must be explicit, typed, validated, and
recorded in provenance.

Recommended first-class fields:

- `start_time` and `stop_time`, already present;
- `number_of_intervals`, `output_interval`, and `output_times`, already
  present in single-run form;
- `tolerance`;
- `solver` or `method`;
- `result_prefix` and eventual result-file naming policy;
- `result_format`, only after OpenModelica behavior and parser support are
  designed and tested;
- requested output variables / variable filter;
- `working_directory`;
- timeout policy;
- cleanup policy;
- logging or diagnostic verbosity.

Recommended `backend_options` role:

- reserved for narrow, documented backend-specific switches that do not
  silently alter solver semantics, tolerance, result interpolation, units, or
  extraction semantics;
- must be allowlisted before execution;
- must be copied into provenance exactly as interpreted;
- must not accept arbitrary OpenModelica command strings.

Options that affect solver, tolerances, output grid, result interpolation,
units, variable extraction, or result-file format must never change silently.
If a default differs from OpenModelica's default, the runtime should make that
explicit in the request, diagnostics, or provenance.

Initial implementation should keep the public API small. A future prototype can
add optional fields to `OMSimulationRequest` rather than exposing raw
`simulate(...)` text assembly to callers.

## 3. Input Trajectories and External Inputs

Direct OM input trajectories are not equivalent to PyxCybSim internal scenario
inputs. They are Modelica-model dependent and may require one or more of:

- `Modelica.Blocks.Sources.CombiTimeTable`;
- external table files;
- parameterized file paths;
- redeclare/replaceable source blocks;
- model modifications;
- start-value overrides only;
- parameter sweeps only;
- precompiled model variants;
- CSV/table resources;
- custom model wrappers.

The design must distinguish:

- parameter overrides: scalar or constant values applied before simulation;
- start-value overrides: initial values for states or variables where
  OpenModelica accepts them;
- time-varying inputs: trajectories supplied through Modelica-compatible input
  mechanisms;
- external table files: caller- or runtime-owned files referenced by model
  parameters;
- event-like discontinuities: discontinuous input profiles that require
  explicit Modelica handling;
- model structural changes: wrapper models, redeclarations, or replacement
  source components.

PyxCybSim must not pretend that direct OM input trajectories are the same as
internal compiled inputs or scenario events. Direct OM input design must not
reuse internal dose/event/regimen semantics, internal input compilation, or
compartment-event vocabulary.

Phase 22I recommendation:

- parameter overrides and start-value overrides are the only safe direct OM
  input-like mechanisms for a first prototype;
- time-varying inputs require a separate Modelica-specific design or an
  explicit wrapper-model contract;
- external table resources must include path ownership, cleanup, provenance,
  unit policy, interpolation policy, and discontinuity semantics before
  implementation.

## 4. Direct OM Case Execution

The existing external case abstractions are useful but currently FMU-shaped.
`ExternalCaseSpec` owns an `fmu_path`, and `external_case_to_fmu_request(...)`
lowers that case into `FMUSimulationRequest`.

Direct OM should not overload `ExternalCaseSpec.fmu_path` to mean a Modelica
class or package. That would blur the FMU and direct OM execution paths.

Recommended mapping for a future direct OM case adapter:

```text
DirectOMCaseSpec or OMExternalCaseSpec
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

The OM-specific case wrapper, if added later, should carry:

- `case_id` and label;
- `model_class`;
- requested `OMVariableRequest` values;
- start/stop/grid options;
- parameter overrides;
- start-value overrides;
- optional metadata/query policy;
- case metadata and provenance;
- working-directory policy;
- result-prefix policy;
- cleanup policy;
- safe backend options.

Relationship to existing abstractions:

- `ExternalCaseSpec` should remain FMU-oriented unless it is generalized by a
  deliberate future design.
- `ExternalSimulationOutcome` remains the shared downstream contract.
- Dataset bridge, metrics, and export should continue consuming outcomes
  without knowing whether they came from FMU/FMPy or direct OM.
- A backend-neutral population or study design can produce abstract external
  case definitions, then lower them through explicit FMU or direct OM adapters.

## 5. Direct OM Batch Execution

A direct OM batch prototype should start sequentially.

Required design properties:

- deterministic case ordering;
- one run request per case;
- per-case diagnostics and provenance;
- failure isolation;
- partial results when policy allows continuing after failures;
- clear fail-fast versus continue-on-error policy;
- unique result filenames;
- per-case working directories or equivalent collision-safe subdirectories;
- preservation of result-file path and cleanup status in provenance;
- no deletion of caller-owned directories;
- best-effort cleanup for runtime-owned directories;
- non-fatal cleanup failures for successful simulations;
- explicit timeout policy before enabling long-running batches;
- retry policy omitted initially unless a specific retryable failure is
  designed and tested.

Reuse guidance:

- `ExternalBatchResult` and `ExternalFailedCase` are good downstream shapes for
  external-only successes and failures.
- `ExternalExecutionPolicy` may be reused only for semantics that already map
  cleanly to direct OM, such as fail-fast/continue and deterministic order.
- `max_workers` should be fixed to `1` for a first direct OM batch prototype.
- `ExternalBatchSpec` should not be reused directly while it requires FMU case
  specs. Use an explicit OM-specific batch spec or an adapter from a future
  backend-neutral case definition.

The first direct OM batch implementation, if added later, should be a thin
adapter around `OMSimulationRequest` and `run_om_external(...)`, not a new
simulation stack.

## 6. Parallel Execution Safety

Parallel direct OM execution is risky until proven otherwise.

Known or likely hazards:

- OMPython session thread-safety is uncertain;
- OpenModelica compiler/server state may be shared inside a session;
- class loading and package loading may mutate session state;
- `simulate(...)` can write fixed result filenames such as `*_res.mat`;
- working-directory collisions can corrupt or overwrite results;
- Windows file locks can delay cleanup, as observed with
  `PermissionError [WinError 32] ... biCmpPK_res.mat`;
- concurrent commands against one session may interleave;
- package loading cost may encourage unsafe session sharing.

Conservative recommendation:

- first direct OM batch prototype must be sequential;
- no thread-based direct OM parallelism initially;
- future parallel execution, if needed, should use process-based workers with
  independent OM sessions, independent working directories, unique result
  filenames, and strict cleanup/provenance rules;
- parallel safety should be validated with fake tests first, then optional
  marked real-OM smoke tests.

## 7. Relationship with Stochastic Populations

Phase 23 can start after Phase 22I without implementing direct OM batch
execution, provided Phase 23 remains backend-neutral and design-only.

Limits for Phase 23:

- design stochastic external population abstractions without requiring direct
  OM batch execution;
- keep runtime execution out of scope;
- do not require direct OM input trajectories;
- do not require parallel OM execution;
- do not convert external cases into internal scenario execution objects;
- do not integrate with `.experimentspec` execution.

Phase 23 can use the existing external layer as evidence that the shared
downstream contract is `ExternalSimulationOutcome`, while acknowledging that
current `ExternalCaseSpec`, `ExternalBatchSpec`, `ExternalStudyDefinition`, and
`ExternalPopulationSpec` are FMU-oriented in implementation.

Blocking debt before Phase 23:

- none of the direct OM options/input/batch implementation debt blocks a
  backend-neutral stochastic population design.

Non-blocking debt to track:

- direct OM safe simulation-option fields;
- direct OM input/table/wrapper model design;
- direct OM case wrapper;
- direct OM sequential batch runner;
- direct OM working-directory and result-file collision policy;
- direct OM timeout policy;
- direct OM parallel execution safety.

## 8. Mandatory Roadmap Decision After Phase 22I

Recommendation A: Continue directly to Phase 23 — External Stochastic
Population Design.

Justification:

- stochastic external populations can be designed around backend-neutral case
  expansion and provenance without requiring direct OM batch execution;
- the existing external abstractions already demonstrate deterministic
  population/ensemble expansion and external-only downstream outcomes;
- direct OM batch execution is useful, but not required before any meaningful
  population design can proceed;
- input trajectories are Modelica-specific and can remain deferred because the
  next phase is population design, not direct OM input execution;
- current single-run `run_om_external(...)` plus shared
  `ExternalSimulationOutcome` is enough to keep direct OM represented in the
  design without prematurely coupling OM-specific working-directory,
  result-file, and input-table policies into population abstractions.

Decision table:

| Topic | Phase 23 requirement classification | Rationale |
| --- | --- | --- |
| richer simulation options | can be deferred to Phase 22J or later | important for execution fidelity, but not required for backend-neutral population design |
| input trajectories | should remain design-only for now | Modelica-specific mechanisms are not safe to prototype before a separate input contract |
| direct OM sequential batch | can be deferred to Phase 22J or later | useful prototype, but Phase 23 can design population expansion without executing OM batches |
| direct OM parallel execution | should remain design-only for now | OMPython/OpenModelica session safety and Windows locks are unresolved |
| per-case working directories | can be deferred to Phase 22J or later | needed for OM batch implementation, not for population design |
| result-file naming/collision policy | can be deferred to Phase 22J or later | batch implementation detail already identified, not a Phase 23 blocker |
| `ExternalBatchSpec` relationship | should remain design-only for now | current spec is FMU-shaped; premature reuse would couple OM to FMU fields |
| `ExternalExecutionPolicy` relationship | should remain design-only for now | fail-fast semantics may be reusable, but parallel/max-worker semantics need OM-specific limits |
| stochastic population design dependency | not required before Phase 23 | Phase 23 can stay backend-neutral and execution-free |

Phase 23 guardrails:

- keep stochastic population design backend-neutral;
- do not require direct OM batch implementation;
- do not require direct OM input trajectories;
- do not require parallel OM execution;
- do not integrate `.experimentspec` execution;
- do not convert to internal `core.scenarios` execution objects;
- preserve explicit backend lowering decisions for FMU/FMPy and direct OM.

Recommended next phase: Phase 23 — External Stochastic Population Design.

## 9. Non-Goals

Phase 22I does not implement:

- production runtime changes;
- direct OM batch code;
- direct OM input trajectory code;
- external table/input-resource code;
- parallel OM execution;
- `ExternalBatchSpec` integration;
- `ExternalExecutionPolicy` integration;
- PKNCA/NONMEM integration;
- `.experimentspec` integration;
- `core.scenarios` integration;
- PyFMI support;
- direct edits under `CybSim/`.

## 10. Validation Strategy for Future Implementation

Future prototypes should validate with fake tests before optional real runtime
smoke.

Recommended fake tests:

- safe simulation-option allowlist and provenance tests;
- rejection tests for unsupported arbitrary backend options;
- parameter/start override mapping tests;
- OM case-to-request mapping tests;
- sequential batch deterministic ordering tests;
- partial-failure and fail-fast tests;
- cleanup diagnostics tests;
- result-file naming and collision-avoidance tests;
- caller-owned versus runtime-owned working-directory tests;
- import-safety tests without OMPython/FMPy installed;
- no PyFMI reference checks.

Recommended optional marked real-OM smoke:

- simple MSL scalar simulation with one requested variable;
- optional CybSim `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`
  simulation if OpenModelica, OMPython, `CybSim/package.mo`, the class, and
  `central.c[lvchems.MD]` are available;
- explicit skip behavior for runtime absence, class absence, simulation
  failure, requested-variable failure, timeout, parser unavailability, and
  Windows result-file cleanup locks.

Normal CI should not require real OpenModelica.

## 11. Phase 30A Prototype Implementation Note

Phase 30A implemented the conservative direct OM sequential options/case/batch
prototype described by this design in `core.models_mo.om_external_runner`.

Implemented contracts:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`.

Implemented behavior:

- direct OM cases remain Modelica-class oriented and do not reuse the
  FMU-shaped `ExternalCaseSpec`;
- each case maps explicitly to `OMSimulationRequest`;
- requested `OMVariableRequest` fields, aliases, roles, required flags, units,
  descriptions, and provenance are preserved through the request;
- scalar parameter overrides and start-value overrides are passed through the
  existing `OMSimulationRequest` path;
- overlapping parameter/start override names are rejected by the existing OM
  request validation;
- a small safe `backend_options` allowlist is supported:
  `load_cybsim`, `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported options, including solver/tolerance shortcuts, timeout options,
  input trajectories, external input tables, and parallel execution switches,
  are rejected explicitly;
- batch execution is sequential only (`max_workers=1`);
- batch execution preserves case order, supports `fail_fast=True/False`,
  collects partial successful `ExternalSimulationOutcome` values, and records
  failed cases with structured diagnostics;
- optional caller-owned batch working-directory roots produce deterministic
  per-case subdirectories such as `0001_case_id`;
- each case receives a deterministic result-file stem, or a caller-supplied
  stem when provided;
- caller-owned directories are preserved;
- runtime-owned temporary cleanup remains delegated to `om_runtime`;
- cleanup warnings from the underlying runtime, including Windows
  `PermissionError` / `WinError 32`-style failures, are propagated as
  diagnostics without turning successful outcomes into failed cases.

Phase 30A tests are fake-first in `tests/test_om_external_runner.py`; normal CI
does not require OpenModelica, OMPython, CybSim resources, FMU execution,
notebook execution, R/PKNCA, NONMEM, or PyFMI.

Still deferred after Phase 30A:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OpenModelica sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- broader external orchestration/export hardening;
- optional marked real-OM smoke.

Mandatory roadmap decision after Phase 30A:

Recommendation A: Continue to Phase 31 — Book Documentation Integration.

Recommended next phase: Phase 31 — Book Documentation Integration.

## 12. External Layer vNext Phase 3/4 Parallel-Safety Note

External Layer vNext Phase 3 refines the parallel-safety section of this
document in:

```text
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
```

Phase 3 keeps Direct OM sequential as the stable supported policy and rejects
thread-based or shared-session real OpenModelica parallelism. Any future Phase
4 prototype must be process-isolated, fake-first, and explicit about per-case
working directories, result prefixes, runtime-active table files, W2 wrapper
metadata, timeout boundaries, and best-effort Windows cleanup diagnostics.

Phase 4 implements only the fake-first hardening subset: stable execution
remains `max_workers=1`, `parallel_mode="process_isolated_prototype"` is
validation-only, shared real OM backend/session objects are rejected in that
mode, and duplicate working-directory/result-prefix/table-ownership
diagnostics are covered in sandbox tests. Phase 4 still does not execute real
OpenModelica in parallel.

No runtime parallel execution, `.experimentspec` syntax, generated wrappers,
PyFMI support, FMU input trajectories, R/PKNCA execution, NONMEM execution, or
internal scenario input compilation is added by the Phase 3/4 path.
