# PyxCybSim External Layer Book Integration

Status: current book/user-facing source material after Phase 31 and external
layer vNext Phase 16 final closure audit and handoff.

This document is the coherent narrative source for integrating the external
model layer into the PyxCybSim book or technical manual. It synthesizes the
implemented external-layer work from Phases 22F through 30A and the vNext
wrapper/expression-input tutorial boundary through Phase W7 plus the Phase 9
optional fake-first R/PKNCA bridge and expanded remaining roadmap without replacing
the phase design documents, which remain traceability artifacts.

## 1. Architectural Boundary

The external layer lives under `core.models_mo`. It provides explicit
contracts for running and normalizing results from external FMU/FMPy and direct
OpenModelica workflows.

The declarative external `.experimentspec` bridge lives under
`core.scenarios.experiment_specs`, but the boundary remains:

```text
External execution remains external.
```

External FMU/OpenModelica declarations can be parsed, validated, prepared,
lowered into external descriptors, and executed through external entry points.
They are not silently converted into internal PyxCybSim scenario execution
objects such as `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
`StudyPlan`, `run_study`, `run_plan`, or `run_cases`.

The external flow is intentionally explicit:

```text
external model/runtime contract
  -> external execution backend or injected fake runner
  -> ExternalSimulationOutcome
  -> external dataset bridge
  -> external metrics and table-only exports
```

## 2. FMU/FMPy Execution Path

The FMU path is the stable external runtime path for Functional Mock-up Units.
The core request/result objects are:

- `FMUSimulationRequest`
- `FMPyRuntimeBackend`
- `FMUSimulationResult`
- `ExternalSimulationOutcome`

The common FMU flow is:

```text
FMUSimulationRequest
  -> FMPyRuntimeBackend.simulate(...)
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
```

Higher-level helpers in `core.models_mo.external_runner` provide FMU-oriented
case and batch contracts:

- `ExternalCaseSpec`
- `ExternalExecutionPolicy`
- `ExternalBatchSpec`
- `ExternalFailedCase`
- `ExternalBatchResult`
- `run_fmu_external(...)`
- `run_fmu_external_case(...)`
- `run_external_batch(...)`

These contracts are FMU-shaped: a case owns an `fmu_path`, time grid,
requested outputs, parameter overrides, start-value overrides, backend
options, metadata, and provenance. Direct OpenModelica does not reuse
`fmu_path` as a Modelica class; it has its own direct OM case contract.

The FMU runtime uses FMPy. PyFMI may be present in local environment files as
optional availability, but PyFMI is not a supported production backend in the
current external layer.

## 3. Direct OpenModelica Execution Path

The direct OpenModelica path executes Modelica classes through the external
OpenModelica runtime contract:

- `OMVariableRequest`
- `OMSimulationRequest`
- `run_om_external(...)`
- `ExternalSimulationOutcome`

The lower-level backend flow is:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Phase 22H added conservative metadata and result-file provenance helpers:

- `core.models_mo._om_metadata`
- `core.models_mo._om_result_files`

The runtime preserves requested variable aliases, roles, units, normalized
`unit_source`, diagnostics, request provenance, result-file provenance, cleanup
diagnostics, and optional metadata-query diagnostics. The primary direct OM
value extraction path remains `val(...)`; full result-file parsing is still
deferred.

Phase 30A added direct OM case/options/batch support in
`core.models_mo.om_external_runner`:

- `OMExternalCaseSpec`
- `OMExternalExecutionPolicy`
- `OMExternalBatchSpec`
- `OMExternalBatchDiagnostic`
- `OMExternalFailedCase`
- `OMExternalBatchResult`
- `OMExternalRunnerError`
- `OMExternalBackendOptionError`
- `om_external_case_to_request(...)`
- `run_om_external_case_spec(...)`
- `run_om_external_batch(...)`

The direct OM case contract owns Modelica-specific fields such as
`modelica_class`, optional package paths, `OMVariableRequest` declarations,
time grid, parameter overrides, start-value overrides, safe backend options,
working-directory policy, result-file stem policy, cleanup policy, metadata,
and provenance.

The stable direct OM batch runner remains sequential by default. It preserves
input order, supports `fail_fast=True` and `fail_fast=False`, returns partial
results when continuing after failures, records structured failed-case
diagnostics, assigns deterministic per-case working directories and result
stems, and treats cleanup warnings as diagnostics rather than failed
simulations.

External Layer vNext Phase 11O adds an advanced opt-in process-isolated batch
mode:

```text
OMExternalExecutionPolicy(parallel_mode="process_isolated", max_workers=N)
```

That mode is not automatic and is not the default. It uses worker processes,
one Direct OpenModelica backend/session per concurrent case, per-case working
directories and result prefixes, deterministic declared-case output ordering,
and structured partial-failure records. It rejects thread/shared-session
parallelism and shared `OMDirectRuntimeBackend` objects. The optional real
runtime smoke is marked `modelica` and `integration`; ordinary validation
remains fake-first/sandbox.

Current direct OM limitations:

- direct OM stable execution remains sequential; real parallel execution is
  explicit opt-in through process isolation only;
- arbitrary model input trajectories are not supported without an explicit
  scalar override or wrapper contract;
- the proven table-file input path is the explicit
  `CombiTimeTableSmoke.TableSignal` wrapper path, not arbitrary CybSim or user
  Modelica source modification;
- external expression inputs materialize to table artifacts first and require
  explicit wrapper binding before runtime;
- generated analytic wrappers remain opt-in review artifacts and are not
  automatically registered, bound, or used as the default execution path;
- real-session timeout enforcement is not yet a hardened feature.

Safe options are allowlisted. Unsupported backend options are rejected rather
than silently changing solver, tolerance, output grid, result interpolation,
units, or variable-extraction semantics.

## 4. External Datasets and Metrics

`core.models_mo.external_dataset_bridge` maps normalized external outcomes into
book-friendly tabular artifacts.

Important contracts include:

- `ExternalVariableBridgeSpec`
- `ExternalTimeBridgeSpec`
- `ExternalIdentityBridgeSpec`
- `ExternalDatasetBridgeSpec`
- `ExternalBridgedDatasetArtifact`
- `external_outcome_to_bridged_long_dataframe(...)`
- `external_outcomes_to_bridged_long_dataframe(...)`
- `external_batch_to_bridged_long_dataframe(...)`
- `external_outcome_to_bridged_wide_dataframe(...)`
- `external_batch_to_bridged_wide_dataframe(...)`
- `external_batch_failures_to_diagnostics_dataframe(...)`

The canonical long-table shape includes case identity, subject identity where
available, time, variable name, value, unit, label, role, and description plus
explicitly requested metadata columns. Wide tables preserve the same external
identity/provenance discipline while spreading variables across columns.

`core.models_mo.external_timeseries_metrics` consumes bridged long tables. It
keeps metrics logic separate from simulation orchestration and export logic.

`core.models_mo.external_exports` writes deterministic external artifacts such
as long/wide CSV files, metadata JSON, diagnostics JSON, and a manifest.

## 5. External Stochastic Population Materialization

`core.models_mo.external_stochastic_population` provides materialization
contracts for stochastic external populations without executing external
models.

Key concepts include:

- `ExternalStochasticPopulationSpec`
- `ExternalRandomVariable`
- deterministic covariates
- parameter rules
- start-value rules
- reproducible seeds
- materialized subject/case records

The current scope is materialization only. A population specification can
produce deterministic subject/case records with covariates, sampled variables,
parameter overrides, start-value overrides, metadata, and provenance. It does
not perform real stochastic execution, does not invoke FMU or direct OM
batches by itself, and does not convert to internal scenario runtime objects.

External Layer vNext Phase 6 defines the future execution boundary for these
materialized records without changing runtime behavior. A later fake-first
prototype should execute the ordered `ExternalPopulationMaterialization.cases`
through explicit FMU or Direct OM runner primitives, preserve seed/case
provenance, report per-case failures separately from successful
`ExternalSimulationOutcome` values, and then feed successes through the
external dataset bridge. Dataset, export, and metrics layers remain downstream
consumers; they do not own stochastic execution.

External Layer vNext Phase 7 implements that fake-first Python API prototype.
`ExternalStochasticExecutionPlan` lowers an immutable materialization to either
FMU `ExternalCaseSpec`/`ExternalBatchSpec` values or Direct OM
`OMExternalCaseSpec`/`OMExternalBatchSpec` values, then
`run_external_stochastic_population(...)` executes through explicit runner
injection. Successes remain `ExternalSimulationOutcome` values and failures are
reported as `ExternalStochasticFailedCase` records. Ordinary validation remains
fake-first; real FMU/OpenModelica smoke coverage is optional future work.

## 6. Table-Only PKNCA/NONMEM Exports

`core.models_mo.external_pk_exports` provides table-only pharmacometric export
support.

Important contracts include:

- `ExternalObservationMapping`
- `ExternalDoseTableSpec`
- `ExternalPKNCAExportSpec`
- `ExternalNONMEMExportSpec`
- `ExternalPKNCAExportArtifact`
- `ExternalNONMEMExportArtifact`
- `build_external_pknca_tables(...)`
- `build_external_nonmem_dataset(...)`
- `write_external_pknca_export(...)`
- `write_external_nonmem_export(...)`

The current PKNCA path builds concentration and dose tables from an external
bridged long table plus an explicit dose source. The current NONMEM path
builds a NONMEM-compatible observation/dose dataset with explicit observation
and dose mappings.

The table-only export artifacts expose a small schema contract:

- `schema_id = pyxcybsim.external_pk_export`;
- `schema_version = 1.0`;
- `table_contract = post_simulation_table_only`;
- generated table column lists and row counts in artifact metadata;
- explicit flags showing that no external tool execution, no unit conversion,
  and no dose-table-as-solver-input conversion occurred.

Phase 5 hardening rejects ambiguous table shapes before writing or returning
artifacts: generated columns cannot be overwritten by configured observation
or metadata columns, duplicate export artifact names are rejected even if a
caller bypasses source validation, and supplying two different dose tables for
the same declared dose source is rejected.

This is table-only support:

- no R session is started;
- no PKNCA package call is made;
- no NONMEM execution is started;
- no NONMEM control stream is generated;
- no NONMEM result parsing is performed.

External simulation outputs alone are not assumed to contain dosing semantics.
Dose/event information must come from explicit dose tables or declared external
dose sources.

External Layer vNext Phase 8 designs the future optional R/PKNCA execution
bridge over these table-only artifacts, and Phase 9 implements the fake-first
prototype in `core.models_mo.external_pknca_execution`. The bridge keeps
`ExternalPKNCAExportArtifact`, `pknca_concentration.csv`, `pknca_dose.csv`,
and the export manifest as the input contract. It writes a separate execution
artifact family with raw PKNCA-style results, optional wide metrics, metadata,
diagnostics, and a manifest that references the input export manifest or
in-memory table fingerprints.

The mandatory path remains fake-first: it validates table-only PKNCA artifacts,
supports deterministic fake/custom runner injection without R, and can return
structured failed/skipped execution artifacts. Optional real execution is
guarded behind `ExternalPKNCARuntimeSpec(backend="pknca_client",
allow_real_execution=True)` and a lazy `rpy2` preflight before delegating to
`core.models_r.pknca_wrapper.PKNCAClient`. `Rscript` subprocess execution,
NONMEM execution, `.experimentspec` syntax for executable PKNCA, broad unit
conversion, and automatic metrics-layer integration remain deferred.

External Layer vNext Phase 11R adds optional real-runtime smoke evidence for
that guarded `PKNCAClient` path in
`tests/test_external_pknca_execution_real_smoke.py`. The smoke is marked `r`,
preflighted for R/rpy2/PKNCA, and writes separate execution artifacts when the
runtime is available. It is not ordinary sandbox validation and does not make
R/PKNCA mandatory for examples, tests, or book workflows.

External Layer vNext Phase 10 adds only the NONMEM workflow design. The future
NONMEM path will consume existing table-only `ExternalNONMEMExportArtifact`
inputs or written `nonmem_events.csv` export directories, then write a separate
execution artifact family for descriptor/request/result/failure/diagnostic
records. Phase 10 does not implement NONMEM control-stream generation,
executable discovery, command construction, result parsing, real execution, or
`.experimentspec` executable NONMEM syntax.

External Layer vNext Phase 11 implements that NONMEM path only as a fake-first
Python API in `core.models_mo.external_nonmem_execution`. It validates
table-only NONMEM exports, prepares data-only execution requests, supports
fake/custom runner injection, writes separate metadata/diagnostics/raw-result/
manifest artifacts, and includes fixture-first result/listing parser helpers.
It still does not execute NONMEM, discover executables, check licenses,
generate production control streams, parse live run outputs, or add executable
NONMEM `.experimentspec` syntax.

## 7. External `.experimentspec` VERSION 1.1

External `.experimentspec` support is version-gated by `VERSION: 1.1`.

The current external syntax subset includes:

- `EXTERNAL_MODEL`
- `EXTERNAL_RUNTIME`
- `EXTERNAL_VARIABLES`
- `EXTERNAL_DOSE_SOURCES`
- `EXTERNAL_EXPORTS`

The current explicit external entry points are:

- `prepare_external_experiment(...)`
- `lower_external_experiment_spec(...)`
- `run_external_experiment_spec(...)`
- `run_external_experiment_spec_file(...)`

Supported execution scope is deliberately narrow:

- FMU single-run execution through `run_fmu_external(...)` or an injected fake
  FMU runner;
- direct OM single-run execution through `OMSimulationRequest` and
  `run_om_external(...)` or an injected fake direct OM runner;
- default external bridge artifact construction from
  `ExternalSimulationOutcome`;
- table-only PKNCA/NONMEM artifacts when declared and when explicit dose
  tables are supplied.

The external `.experimentspec` layer does not expand into direct OM batch
syntax yet. Phase 30A direct OM sequential batch support is available as an
external-layer API and can be considered for future declarative orchestration,
but Phase 31 does not add parser, IR, or lowering syntax.

## 8. Tutorial Workflow

The minimal fake-first tutorial files are:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`
- `experiments/tutorial/external_experimentspec_single_run_demo.py`

Run the tutorial script from the repository root:

```powershell
python experiments/tutorial/external_experimentspec_single_run_demo.py
```

The tutorial reads and validates the `.experimentspec`, prepares and lowers it
through the explicit external path, runs it with an injected deterministic fake
FMU runner, creates an external bridge table, and builds a table-only PKNCA
artifact from an explicit dose table.

The fake runner simulates backend output; it does not open the placeholder FMU
path. The tutorial dose table provides explicit post-simulation dose/event
data for the PKNCA export table. It is not a dynamic input to the FMU or to
OpenModelica, and it is not an internal scenario dose event. Real FMU or
direct OM runners can be injected through the same external entry point only
when the `.experimentspec` names a real-compatible model artifact/class and
requested variables that exist in that backend.

The tutorial is safe without a real FMU, OpenModelica, R, PKNCA, NONMEM, or
PyFMI runtime.

## 9. vNext Wrapper And Expression-Input Examples

Phase W5/W6/W7 consolidate the direct OM wrapper and expression-input examples
into a book-ready taxonomy. Each path prints stable classification fields such as
`CLASSIFICATION`, `TUTORIAL_PATH`, original/simulated Modelica class, wrapper
or generated package path when relevant, output variable, report path when
relevant, and runtime evidence status.

| Path | Tutorial file | Classification |
|---|---|---|
| Scalar parameter override | `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` | Simulates the original CybSim class with scalar parameter overrides. It is not input-trajectory consumption. |
| Explicit wrapper/table dynamic input | `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py` | Simulates `CombiTimeTableSmoke.TableSignal`, binds `inputFileName`/`inputTableName`, and optionally proves real table-file consumption. |
| Table-first expression input | `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py` | Validates/lowers `VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`, writes deterministic `modelica_text` tables, binds them to the explicit wrapper request, after W6 exercises `run_external_experiment_spec(...)` through a fake Direct OM runner with explicit artifact ownership, and after W7 optionally records real OpenModelica evidence for that same path. |
| Generated analytic wrapper artifact | `experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py` | Generates one X8 analytic wrapper artifact, writes an X9 review report, and optionally records X10 runtime-smoke evidence for a smooth reviewed path. |
| Reviewed analytic wrapper binding | `experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py` | Generates X8, writes X9, prepares the X11 reviewed binding, and optionally records X12 runtime evidence through the prepared request. |

The important book distinction is that table-first expression inputs are the
current declarative `.experimentspec` path. Analytic generated wrappers are
reviewable optional artifacts with X9/X10/X11/X12 evidence gates; they are not
production defaults and are not automatically selected from
`EXTERNAL_INPUT_TRAJECTORIES`.

Phase 15W adds `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` as
expert-facing source material for an explicit Modelica wrapper authoring
chapter. It consolidates the scalar override versus dynamic input boundary,
explicit wrapper capability metadata, table-first `.experimentspec`
expectations, diagnostics, author validation checklists, anti-patterns,
process-isolated Direct OM considerations, and future-only generated-wrapper
auto-binding prerequisites without changing runtime behavior.

Phase 16 closes the expanded vNext block as a documentation/status audit. It
does not add runtime behavior. For book purposes, the external-layer routes
should be described as productive, opt-in productive, fake-first, optional real
smoke, reserved, or future-only according to the closure classification in
`doc/pyxcybsim_external_layer_vnext_roadmap.md`.

## 10. Limitations and Future Work

Current limitations are part of the user-facing contract:

- arbitrary direct OM input trajectories are not implemented;
- `.experimentspec` execution of external expression-input trajectories is
  implemented only for the W6 table-first X5/X6 explicit-wrapper path with
  caller/runtime-owned artifacts, with W7 optional real OpenModelica evidence
  for one smooth sampled `CombiTimeTableSmoke.TableSignal` smoke;
- generated analytic wrappers are not automatically registered, bound, or
  treated as production/default runtime paths;
- direct OM parallel execution is implemented only as an explicit
  process-isolated Direct OM batch option; it is not the default route and is
  not exposed through `.experimentspec`;
- CybSim/OpenModelica model knowledge and capability catalogs are designed in
  Phase 12 and prototyped in Phase 13 as import-safe inert descriptors around
  read-only `CybSim/` source evidence, fixture descriptors, wrapper
  capabilities, unsupported-target diagnostics, and JSON-like metadata;
- real stochastic execution has a fake-first Python API prototype, but
  mandatory real backend execution and declarative `.experimentspec` exposure
  are not implemented;
- R/PKNCA execution has a fake-first optional bridge over table-only PKNCA
  export artifacts; real R/PKNCA remains explicitly opt-in and environment
  dependent;
- NONMEM execution, control-stream generation, and result parsing are not
  implemented;
- PyFMI is not a production backend;
- direct edits to `CybSim/` are not part of this layer;
- `.experimentspec` VERSION 1.1 remains a focused external subset.
  VERSION 1.2 expression-input declarations are vNext and guarded by their own
  phase contracts. Phase 14 designs broader declarative exposure around
  optional model-knowledge references, model-bound diagnostics, explicit
  wrapper specs, and table-only export preservation. Phase 15 implements the
  fake-first prototype step, using model knowledge and wrapper capabilities for
  validation and lowered provenance without treating them as automatic runtime
  bindings.
- automatic generated-wrapper binding remains future-ready only; generated
  wrapper eligibility, review reports, optional runtime evidence, and
  diagnostics may be prepared, but auto-registration and auto-binding from
  `.experimentspec` remain outside the current block.

The canonical future-debt record is
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

## 11. Recommended Book Placement

For a future book source integration pass, this content can be split across:

- the Modelica/external runtime chapter for FMU/FMPy and direct OM;
- a Modelica wrapper authoring chapter or appendix sourced from
  `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md`;
- the experiment-spec chapter for external `.experimentspec` VERSION 1.1;
- the datasets/metrics/export chapters for external bridge, metrics, and
  table-only pharmacometric exports;
- an appendix or status table for future technical debt.

Until then, this file is the current book-oriented handoff document.
