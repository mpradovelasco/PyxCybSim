# PyxCybSim Direct OpenModelica Metadata and Result Extraction Design

Phase 22G design note.

This document designs the next direct OpenModelica metadata and result
extraction layer. It does not implement metadata queries, result-file parsing,
simulation option expansion, input trajectories, direct OM batch execution, or
any production runtime behavior.

The architectural rule remains:

```text
External execution remains external.
```

Direct OpenModelica execution stays under `core.models_mo` and remains separate
from `core.scenarios`, scenario datasets, `run_cases`, `run_plan`, `run_study`,
`StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, and
`.experimentspec` execution.

## Current Direct OM Runtime Contract

Phase 22E introduced `core.models_mo.om_runtime`; Phase 22F made it the primary
direct OM tutorial path.

Primary public path:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

Lower-level explicit path:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The current backend:

- uses `OMSessionController.send(...)` as the low-level OMPython/OpenModelica
  control primitive;
- optionally loads `CybSim/package.mo`;
- optionally checks `existClass(...)`;
- runs `simulate(...)`;
- extracts requested trajectories with repeated `val(variable, time)` calls;
- records the returned result file path when OpenModelica reports one;
- returns direct OM outcomes that can be consumed by
  `external_dataset_bridge`, `external_timeseries_metrics`, and
  `external_exports`.

The current runtime capability declaration has `supports_val_extraction=True`
and `supports_result_file_extraction=False`.

## Current Extraction Limitations

The current extraction layer is intentionally conservative:

- variable values are extracted with `val(...)`, not by parsing result files;
- OpenModelica unit, display unit, quantity, causality, variability, and
  description metadata are not queried;
- result-file format is not normalized beyond the returned file path;
- time unit metadata is request/fallback based, not OpenModelica-derived;
- temporary working-directory cleanup can fail on Windows when OpenModelica
  still holds the result file;
- no direct OM batch execution or parallel working-directory policy exists.

Phase 22F observed this real CybSim smoke failure after simulating
`CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`:

```text
PermissionError [WinError 32] ... biCmpPK_res.mat
```

A Phase 22G exploratory probe on a simple Modelica Standard Library model
confirmed the same lifecycle class: simulation and `val(y, 0.05)` succeeded,
but recursive deletion of the temporary directory failed while
`Modelica.Blocks.Sources.Sine_res.mat` was still locked. That makes result-file
lifecycle and delayed/best-effort cleanup part of the metadata/result
extraction design, not a cosmetic cleanup concern.

## Metadata Requirements

For each requested direct OM variable, future metadata extraction should try to
preserve the following fields when available:

- Modelica variable name, exactly as requested for OpenModelica extraction;
- PyxCybSim alias, if supplied by `OMVariableRequest`;
- unit;
- display unit;
- quantity;
- description/comment;
- variability, if accessible;
- causality, if accessible;
- runtime role from the direct OM request contract;
- required flag;
- request-level metadata/provenance;
- source of each metadata field;
- extraction policy used for values;
- per-variable diagnostics when metadata is missing or conflicting.

For the run and result file, future metadata/provenance should preserve:

- model class name;
- backend name and OpenModelica version when available;
- simulation command or normalized simulation options;
- output grid semantics;
- time unit and `time_unit_source`;
- working directory path and ownership;
- result file path;
- result file format, such as `mat` or `csv`;
- result file path provenance, including whether OpenModelica returned it or
  PyxCybSim derived it;
- cleanup policy and cleanup status;
- cleanup diagnostics, especially Windows file-lock errors.

## Unit-Source Policy

Units must never be inferred from variable names such as
`central.c[lvchems.MD]`.

Phase 22H should normalize toward this stable conceptual vocabulary:

| `unit_source` | Meaning |
| --- | --- |
| `request` | The unit was explicitly declared by `OMVariableRequest`. |
| `openmodelica_metadata` | The unit was obtained from a reliable OpenModelica metadata query. |
| `result_file_metadata` | The unit was obtained from parsed result-file metadata. |
| `modelica_si_fallback` | The unit is an explicit Modelica/SI default fallback selected by request policy. |
| `unknown` | No trusted unit is available. |

The current runtime uses `user`, `openmodelica`, `modelica_si_default`, and
`unknown`. Phase 22H must preserve backward compatibility if it changes public
values. A safe migration is to add normalized metadata fields while accepting or
mapping the existing values:

- existing `user` corresponds to conceptual `request`;
- existing `openmodelica` corresponds to conceptual
  `openmodelica_metadata`;
- existing `modelica_si_default` corresponds to conceptual
  `modelica_si_fallback`.

Recommended precedence for the unit used in the public outcome:

1. explicit request unit, because it is the user-declared downstream contract;
2. reliable OpenModelica metadata, if no request unit is supplied;
3. reliable result-file metadata, if no request or OpenModelica metadata is
   supplied;
4. explicit Modelica/SI fallback, only when requested by policy;
5. `None` with `unit_source="unknown"`.

If a request unit conflicts with discovered metadata, the runtime should not
silently override either value. It should keep the request unit as the outcome
contract, preserve discovered metadata separately, and emit a warning
diagnostic describing the conflict.

## OpenModelica Metadata Feasibility

OpenModelica scripting provides many reflection-like commands, but Phase 22G
does not find a reliable production-ready path from an arbitrary flattened
simulation variable to complete unit/displayUnit/quantity metadata.

Observed limitations from code inspection and a small manual probe:

- existing repository code uses commands such as `existClass`, `checkModel`,
  `list`, `getClassNames`, `isModel`, `isPartial`, `buildModelFMU`, `cd`,
  `simulate`, and `val`;
- `getVersion()` is easy to query and should be useful provenance;
- class/component commands can be available but are sensitive to load state,
  inherited declarations, flattened variables, generated names, and array or
  indexed expressions;
- in the probe, simple commands such as `getComponents` did not yield usable
  metadata for `Modelica.Blocks.Sources.Sine.y`, and some plausible component
  annotation/modifier commands were unavailable or returned empty values;
- mapping `central.c[lvchems.MD]` back to a declaration is likely harder than a
  scalar top-level variable because it involves nested components and indexing.

Conclusion: OpenModelica metadata querying is feasible to investigate but
uncertain for robust Phase 22H behavior. Phase 22H should start with fake OM
responses and conservative optional real-OM smoke, not mandatory real metadata
tests.

## Result-File Format Options

OpenModelica commonly writes MAT result files by default. CSV may be selectable
through simulation options, but changing output format is itself a simulation
option behavior and must be handled carefully.

Design comparison:

| Option | Strengths | Risks |
| --- | --- | --- |
| `val(...)` | Already implemented, no parser dependency, works with fake tests, preserves current API behavior. | Many calls for dense grids or many variables, limited metadata, depends on OpenModelica session/result state, weaker provenance. |
| MAT result parsing | Potentially faster bulk extraction and closer to canonical OM results. | Parser availability and format variants are uncertain; may need optional dependencies; Windows locks must be handled; metadata availability must be proven. |
| CSV result parsing | Easier to inspect and parse with stdlib/csv or pandas if already available. | Requires changing output format policy; may lose metadata; may not match default OM behavior; still has lifecycle/cleanup concerns. |
| Hybrid | Use result-file parsing when robust, fall back to `val(...)`. | More branches and diagnostics; must keep reproducibility and unit_source clear. |

## `val(...)` Versus Result-File Parsing

For Phase 22H, `val(...)` should remain the primary/default extraction path.
Result-file parsing should be secondary and experimental unless a dependency-
safe, cross-platform parser wrapper is proven.

Reasons:

- `val(...)` is the current tested behavior;
- it does not add production dependencies;
- it keeps optional OpenModelica absence skip-friendly;
- it can preserve current `ExternalSimulationOutcome` behavior;
- result-file parsing still has unresolved parser, metadata, and Windows
  lifecycle questions.

Longer term, result-file parsing may become the primary value extraction path
for larger grids or many variables, but only after Phase 22H proves:

- parser reliability for the selected OpenModelica result formats;
- deterministic file provenance;
- closed-file behavior on Windows;
- exact fallback behavior when parsing fails;
- equivalent or better diagnostics than `val(...)`.

## Result-File Lifecycle and Windows Lock Policy

Future code needs an explicit lifecycle policy for result files and working
directories.

Recommended policy:

- every run gets a unique result prefix or unique working directory unless the
  caller explicitly owns the directory and collision policy;
- the result file path returned by OpenModelica is preserved in provenance;
- result file format is detected from the response/options/path and recorded;
- runtime-created temporary directories are PyxCybSim-owned;
- caller-supplied working directories are caller-owned and must not be deleted
  by the runtime;
- cleanup failures must be diagnostics, not silent failures;
- successful simulation should not become a failed simulation solely because
  best-effort cleanup hit a Windows file lock;
- strict cleanup can be a future explicit option, but should not be the default;
- Windows `PermissionError [WinError 32]` should be recorded with the locked
  path, cleanup phase, and planned retention/delayed cleanup behavior;
- result-file parser code must close every file handle before cleanup;
- optional delayed cleanup or preserved artifacts should be book-friendly and
  reproducible through provenance.

Suggested design-only cleanup statuses:

- `not_attempted`;
- `success`;
- `preserved_caller_owned`;
- `preserved_for_provenance`;
- `failed_best_effort`;
- `failed_strict`.

Suggested design-only working-directory ownership values:

- `runtime_temporary`;
- `caller_supplied`;
- `test_fixture`;
- `unknown`.

The Phase 22F and Phase 22G Windows lock observations imply that Phase 22H
should prioritize cleanup diagnostics and non-strict behavior before any broad
result-file parser rollout.

## Proposed Internal Module and API Boundaries

Keep the public API small. `core.models_mo.om_runtime` should remain the public
entry point for direct OM requests, results, backend execution, and conversion
to `ExternalSimulationOutcome`.

Recommended future internals:

- `core.models_mo._om_metadata`: private helpers for OpenModelica metadata
  command construction, response normalization, source tagging, and conflict
  diagnostics;
- `core.models_mo._om_result_files`: private helpers for result-file path
  normalization, format detection, parser wrappers, lifecycle diagnostics, and
  cleanup policy;
- tests-only utilities: fake OM controller/session responses for metadata,
  result-file, and cleanup edge cases.

Do not put result-file parsing in `external_dataset_bridge`,
`external_timeseries_metrics`, or `external_exports`. Those layers should
continue to consume normalized `ExternalSimulationOutcome` objects and remain
independent of OpenModelica.

Do not hide direct OM execution inside `run_fmu_external(...)` or the FMU/FMPy
runtime. The direct OM and FMU paths remain parallel and explicit.

## Proposed Diagnostics and Provenance Fields

Future diagnostics/provenance should be JSON-friendly and export-safe.

Recommended run-level provenance fields:

- `backend`;
- `openmodelica_version`;
- `model`;
- `simulate_command` or normalized command/options;
- `extraction_policy`;
- `metadata_policy`;
- `working_directory`;
- `working_directory_owner`;
- `result_prefix`;
- `result_file`;
- `result_file_format`;
- `result_file_source`;
- `cleanup_policy`;
- `cleanup_status`;
- `cleanup_error`;
- `temporary_working_directory`;
- `cybsim_package`;
- `load_cybsim`;
- `require_class_exists`.

Recommended variable-level metadata/provenance fields:

- `requested_name`;
- `alias`;
- `unit`;
- `unit_source`;
- `display_unit`;
- `quantity`;
- `description`;
- `variability`;
- `causality`;
- `role`;
- `required`;
- `metadata_source`;
- `metadata_status`;
- `metadata_query`;
- `metadata_conflicts`;
- `value_extraction_source`.

## Proposed Fake-Test Strategy

Phase 22H should be driven primarily by fake OM responses.

Recommended tests:

- metadata query success with unit/displayUnit/quantity/comment;
- missing metadata produces `unit_source="unknown"` without failure for optional
  variables;
- required variable metadata missing does not imply required values are missing;
- request unit wins over discovered unit and emits a conflict warning;
- result-file path normalization preserves absolute paths and format;
- result-file parser unavailable falls back to `val(...)`;
- cleanup `PermissionError` becomes a warning diagnostic in non-strict cleanup;
- caller-owned working directories are not deleted;
- fake `getVersion()` provenance is preserved;
- downstream bridge/metrics behavior is unchanged.

No test should require real OpenModelica for the core Phase 22H behavior.

## Optional Real-OM Smoke Strategy

Optional real-OM smoke tests may be marked and skipped unless OMPython,
OpenModelica, and any model resources are available. They should be used only to
observe integration behavior, not to define mandatory unit metadata correctness.

Recommended optional smoke variants:

- Modelica Standard Library scalar variable smoke for result-file path,
  `val(...)`, and cleanup diagnostics;
- real CybSim `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` smoke for
  `central.c[lvchems.MD]` only when `CybSim/package.mo` and the target class are
  available;
- explicit skip reasons for missing OMPython, missing OpenModelica, missing
  package, missing class, simulation failure, requested variable failure, parser
  unavailability, or cleanup lock.

The optional real CybSim smoke must keep the conservative unit policy:
`central.c[lvchems.MD]` has no inferred unit. If no reliable metadata is
available, use `unit=None` and `unit_source="unknown"` or an explicit
user-declared request unit.

## Phase 22H Implementation Plan

Phase 22H should implement only the accepted subset of this design.

Safe first scope:

- normalize metadata/unit-source provenance without changing external layer
  boundaries;
- query OpenModelica version for run provenance if available;
- add private metadata normalization helpers backed by fake OM tests;
- add result-file path/format/provenance normalization;
- add cleanup diagnostics and non-strict Windows lock handling;
- preserve the current `val(...)` extraction path as default;
- add a parser wrapper only if it is robust without new production
  dependencies;
- preserve `unit_source` and metadata conflict diagnostics;
- add optional marked real-OM smoke that skips cleanly.

Phase 22H must not implement:

- richer simulation options;
- input trajectories or external inputs;
- direct OM batch execution;
- relationship to `ExternalBatchSpec`;
- `.experimentspec` execution;
- scenario runner integration;
- PyFMI/pyfmi support;
- PKNCA/NONMEM exports.

## Phase 22I Deferrals

The following remain Phase 22I design topics:

- richer simulation options;
- input trajectories and external inputs;
- external input tables;
- direct OM batch execution;
- working directories per case;
- parallel execution safety;
- relationship with `ExternalBatchSpec`;
- reuse or non-reuse of `ExternalExecutionPolicy`;
- failure handling across multiple direct OM cases.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They must not be
prototyped before the Phase 22I design is accepted.

Phase 22I accepted this deferral boundary in
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It recommends continuing directly to Phase 23 while keeping direct OM
execution options, input trajectories, batch execution, per-case working
directories, and parallel execution as non-blocking implementation debt.

## Phase 22H Implementation Note

Phase 22H implemented the conservative prototype described by this design.

Implemented:

- private `core.models_mo._om_metadata` scaffolding for normalized
  `unit_source` values, optional best-effort OpenModelica metadata queries,
  fake-testable metadata payloads, and non-fatal metadata diagnostics;
- private `core.models_mo._om_result_files` helpers for result-file path
  normalization, result-file format/source provenance, working-directory
  ownership, and best-effort cleanup diagnostics;
- backward-compatible unit-source input handling for legacy values such as
  `user`, `openmodelica`, and `modelica_si_default`, normalized in new
  results/provenance to `request`, `openmodelica_metadata`,
  `modelica_si_fallback`, or `unknown`;
- an optional `query_variable_metadata` flag on `OMSimulationRequest` and
  `run_om_external(...)`; it defaults to `False` and does not make metadata
  querying mandatory for successful simulation;
- preservation of request units over conflicting OpenModelica metadata, with a
  warning diagnostic;
- result-file provenance fields including `result_file_format`,
  `result_file_source`, `working_directory_owner`,
  `result_file_extraction_policy`, `cleanup_policy`, and `cleanup_status`;
- non-strict cleanup behavior for runtime-owned temporary directories, where
  `PermissionError [WinError 32]` cleanup failures become warning diagnostics
  instead of masking successful `val(...)` extraction;
- fake tests in `tests/test_om_runtime.py`.

Still secondary/deferred:

- MAT/CSV result-file parsing;
- making result-file parsing the primary extraction path;
- reliable OpenModelica metadata for arbitrary flattened variables;
- mandatory real OpenModelica tests;
- optional marked real-OM smoke beyond the guarded tutorial behavior.

The primary Phase 22H value extraction path remains repeated `val(...)`.

## Explicit Non-Goals

Phase 22G did not add or change production runtime behavior. Phase 22H adds
only the conservative prototype described above.

Non-goals:

- mandatory runtime metadata querying;
- result-file parser implementation;
- richer simulation option implementation;
- input trajectory support;
- direct OM batch execution;
- hidden direct OM dispatch inside FMU helpers;
- internal `core.scenarios` execution objects;
- `.experimentspec` parser, IR, validation, or execution;
- PKNCA or NONMEM support;
- dose/event/regimen/CMT/EVID/AMT/RATE semantics;
- PyFMI/pyfmi support;
- changes under `CybSim/`;
- new production dependencies.
