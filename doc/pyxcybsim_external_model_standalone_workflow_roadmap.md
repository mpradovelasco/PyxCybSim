# PyxCybSim External Model Standalone Workflow Roadmap

Phase 13 design note for the CybSim/OpenModelica access roadmap.

Active-planning note: this document is historical traceability plus broad
implementation roadmap for the closed external-layer cycle and vNext kickoff.
It is not the active current-next-phase authority. For current planning after
External Layer vNext Phase 11R, read
`doc/pyxcybsim_external_layer_documentation_index.md`,
`doc/pyxcybsim_external_layer_vnext_roadmap.md`,
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, and
`doc/pyxcybsim_external_layer_future_technical_debt.md`. The current
recommended next phase is Phase 11O - Direct OM Real Process-Isolated
Parallel Execution.

## Decision

External Modelica, FMU, and CybSim workflows remain structurally external by
default. They are first-class PyxCybSim external contracts under
`core.models_mo`, not temporary wrappers around the internal PyxCybSim scenario
system.

This is a deliberate boundary. CybSim/OpenModelica models can describe general
DAE and dynamic systems: physiology, cyber-physical systems, controls, sensors,
actuators, algebraic signals, events, artificial subsystems, or population
wrappers. They are not necessarily PK/PBPK/PD models, amount-coordinate systems,
mass-balance systems, or compartmental models. Their variables are not
necessarily doses, compartments, amounts, concentrations, observables, or
classical pharmacometric states.

Therefore `ExternalSimulationOutcome`, `ExternalCaseSpec`, external dataset
helpers, external export/reload helpers, and future external batch/study objects
should remain semantically external unless an explicit bridge is later designed,
approved, and tested.

Phase 18 accepts one narrow future bridge: an explicit external dataset/table
bridge from `ExternalSimulationOutcome` or `ExternalBatchResult` to
PyxCybSim-compatible tabular time-series artifacts. It does not approve
conversion to internal scenario execution objects.

## Boundary Principles

- External Modelica/FMU/CybSim results remain external by default.
- External models are general DAE/dynamic systems, not internal PyxCybSim
  `linear`, `nonlinear`, or `hybrid` models.
- External variables preserve backend/model names and metadata. No layer should
  silently classify them as PK states, concentrations, compartments, doses, or
  observables.
- External population or ensemble wrappers may exist, including CybSim
  population wrappers, but they are not assumed to follow pharmacometric IIV/IOV
  semantics.
- `core.models_mo` owns external model path/configuration, backend control,
  runtime contracts, external outcomes, external case execution, external
  datasets, and external artifact export/reload.
- `core.scenarios` remains the internal PyxCybSim scenario/study system for
  internal Python model contracts unless a future explicit bridge is approved.
- External dataset/export helpers under `core.models_mo` are the default output
  path for external outcomes.
- Any future bridge to `core.scenarios.datasets` or scenario outcomes must be
  opt-in and must consume normalized external outcomes, not raw FMPy, PyFMI,
  OMPython, OpenModelica, or `omc` objects.
- No internal layer should call FMPy, PyFMI, OMPython, OpenModelica, or `omc`
  directly.
- Legacy notebooks remain historical feasibility prototypes, not compatibility
  targets.

## Current External Workflow

```text
FMU path / external case settings
  -> ExternalCaseSpec
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
  -> external long/wide DataFrames
  -> external export/reload artifacts
```

This is already sufficient for explicit one-case Python workflows and tutorial
scripts. Phase 13 does not add runtime behavior.

## Future External Run-Cases-Like API

The standalone external workflow may reuse general ideas from internal
PyxCybSim cases and studies: case metadata, parameter sets, start-value
overrides, provenance, batches, execution policy, fail-fast behavior, and
continue-on-error behavior. It must not reuse internal model categories or PK
semantics by default.

### `ExternalCaseSpec`

Already implemented as the one-case execution request. It should remain the
canonical case-level object for one execution of one external artifact or model
with:

- FMU path or future external model reference;
- case identifier or label;
- start time, stop time, output interval or output times;
- parameter/start-value overrides;
- future input settings or input trajectories;
- requested output variables;
- backend name and backend options;
- case metadata;
- provenance.

One `ExternalCaseSpec` corresponds to one external parameter/start/input/output
configuration, not necessarily one subject, regimen, dosing arm, or PK scenario.

### Proposed `ExternalBatchSpec`

`ExternalBatchSpec` should represent an explicitly enumerated collection of
external cases plus shared execution policy:

```text
ExternalBatchSpec
  cases: tuple[ExternalCaseSpec, ...]
  batch_id: str | None
  shared_backend_options: mapping
  shared_requested_outputs: tuple[str, ...] | None
  metadata: mapping
  provenance: mapping
  execution_policy: ExternalExecutionPolicy
```

It should support:

- one case per parameter/start-value set;
- explicitly enumerated cases;
- generated cases from a parameter grid only after a pure builder exists;
- shared requested outputs that individual cases may override;
- shared backend options that individual cases may override;
- case-level metadata and provenance;
- fail-fast or continue-on-error behavior;
- deterministic result ordering matching the input case order.

### Proposed `ExternalExecutionPolicy`

`ExternalExecutionPolicy` should stay minimal:

```text
ExternalExecutionPolicy
  on_error: "fail_fast" | "continue"
  max_workers: int | None
  preserve_order: bool
  validate_before_run: bool
```

Parallel execution can be designed later. The initial implementation should be
serial and deterministic unless there is a clear need for concurrency.

### Proposed `ExternalFailedCase`

Failures should be external objects, not `core.scenarios.FailedCase`:

```text
ExternalFailedCase
  case: ExternalCaseSpec
  error_type: str
  error_message: str
  diagnostics: tuple[ExternalDiagnostic, ...]
  provenance: mapping
```

This preserves backend diagnostics without implying that the failure came from
an internal PyxCybSim scenario runner.

### Proposed `ExternalBatchResult`

The canonical external batch result should be:

```text
ExternalBatchResult
  batch: ExternalBatchSpec
  outcomes: tuple[ExternalSimulationOutcome, ...]
  failures: tuple[ExternalFailedCase, ...]
  success: bool
  metadata: mapping
  provenance: mapping
  diagnostics: tuple[ExternalDiagnostic, ...]
```

It should expose deterministic ordering metadata so callers can align outcomes
and failures with input cases. It should not contain `ResultCase`, `FailedCase`,
`RunOutcome`, `SimResult`, or `StudyPlan`.

### Optional `ExternalStudySpec`

`ExternalStudySpec` can organize multiple batches, parameter grids, named
scenario families, system instances, or ensemble definitions:

```text
ExternalStudySpec
  study_id: str
  batches: tuple[ExternalBatchSpec, ...]
  metadata: mapping
  provenance: mapping
```

It should not imply a pharmacometric study. The word "study" here means a
human-readable organization of external dynamic-system runs.

### External Population/Ensemble Concepts

Population and ensemble support should use neutral language:

- external ensemble member;
- system instance;
- parameter set;
- initial condition set;
- input setting;
- wrapper metadata;
- population source or generator provenance.

The minimal information for an external ensemble case is:

- base external model reference or artifact;
- member identifier;
- parameter/start/input overrides for that member;
- requested outputs;
- backend options;
- metadata/provenance describing how the member was generated.

Do not assume subjects, IIV, IOV, doses, covariates, PK compartments, or
population PK semantics unless a future bridge explicitly maps those meanings.

## Internal Concept Reuse

Useful ideas to reuse:

- explicit case objects;
- deterministic case order;
- metadata and provenance maps;
- shared execution policy;
- fail-fast versus continue-on-error;
- parameter-grid builders;
- pure dataset extraction;
- structured export/reload artifacts.

Unsafe ideas to reuse implicitly:

- internal `lin`, `nl`, or `hybrid` model selection;
- `SimulationManager` selection;
- dose-event preprocessing and ZOH policy;
- `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`;
- `StudyPlan` lowering;
- `.experimentspec` engines;
- PK-specific dataset exports such as PKNCA/NONMEM;
- assumptions about central compartments, observables, amount units, or
  concentration units.

## Bridge Policy

A future bridge to internal PyxCybSim scenario or dataset systems may be useful
only when all of the following are true:

- the external model variables have an explicit semantic mapping to the target
  internal concept;
- units and time semantics are validated rather than inferred;
- failure diagnostics can be preserved;
- the bridge consumes `ExternalSimulationOutcome` or external batch results,
  not raw backend objects;
- the bridge is opt-in and documented as a conversion layer;
- tests prove that unsupported variables or missing units fail clearly.

Potentially useful bridges:

- read-only conversion from external long/wide DataFrames into a downstream
  analysis table;
- explicit adapter from selected external variables to internal dataset
  extractors;
- tutorial examples showing how to compare an internal model output with an
  external FMU output after the user supplies an explicit variable mapping.

Unsafe bridges:

- automatic conversion of external outcomes to `SimResult`;
- automatic conversion of failed external cases to `core.scenarios.FailedCase`;
- treating every external time series as a PK observable;
- routing external execution through `run_cases`, `run_plan`, or `run_study`
  without a separate bridge contract;
- adding `engine = fmu`, `engine = modelica`, or `engine = external` to
  `.experimentspec` before an external declarative layer is designed.

## External Declarative Layer

A future declarative external layer should probably be separate from current
`.experimentspec` at first. Reasons:

- `.experimentspec` currently expresses internal model/scenario/dataset/metric
  semantics.
- External systems may need artifact paths, backend selectors, Modelica class
  names, export policies, input trajectories, solver options, and variable
  bindings that do not fit the internal schema cleanly.
- A separate external declaration can mature without weakening existing
  `.experimentspec` validation.

A restricted `.experimentspec` extension should only be reconsidered after the
standalone external batch/study workflow is implemented and documented.

## Roadmap

### Phase 14: Explicit External Batch Runner

Objective: implement serial, deterministic batch execution for explicitly
enumerated `ExternalCaseSpec` objects.

Status: implemented. The API lives in `core.models_mo.external_runner` as
`ExternalBatchSpec`, `ExternalExecutionPolicy`, `ExternalFailedCase`,
`ExternalBatchResult`, `ExternalBatchError`, and `run_external_batch`.

May implement:

- `ExternalBatchSpec`;
- `ExternalExecutionPolicy`;
- `ExternalFailedCase`;
- `ExternalBatchResult`;
- `run_external_batch`;
- pure tests with injected fake case runners;
- gated FMPy integration test for a small local FMU batch.

Must not implement:

- `core.scenarios` integration;
- `run_cases`, `run_plan`, `run_study`, or `StudyPlan` integration;
- `.experimentspec` support;
- PyFMI backend;
- multi-FMU co-simulation or master algorithms.

Validation strategy:

- pure tests for ordering, metadata, shared settings, failure capture, and
  fail-fast/continue behavior;
- existing external adapter/runner/dataset/export/reload tests;
- optional gated FMPy smoke if artifacts are available.

Risks/open decisions:

- how much shared option merging belongs in the batch runner;
- whether parallelism should wait until after the serial contract is stable.

Implementation note:

- Phase 14 implements shared requested-output and backend-option defaults, with
  case-level settings taking precedence.
- `fail_fast=False` continues after failures and returns all collected
  `ExternalFailedCase` objects.
- `fail_fast=True` stops at the first failure and returns a partial
  `ExternalBatchResult` containing successes before the failure plus that
  failure.
- The runner remains separate from `core.scenarios.run_cases`.

### Phase 15: External Study/Case Definition Layer

Objective: add pure builders for external cases and batches from parameter
sets, grids, and explicit lists.

Status: implemented. The API lives in `core.models_mo.external_study` as
`ExternalParameterSet`, `ExternalStartValueSet`, `ExternalCaseDefinition`,
`ExternalStudyDefinition`, `ExternalStudyBuildError`,
`external_case_definition_to_case`, `external_study_to_cases`, and
`external_study_to_batch`.

May implement:

- `ExternalStudySpec`;
- grid/list builders that emit `ExternalBatchSpec`;
- validation for duplicate case ids and inconsistent shared settings;
- metadata/provenance propagation rules.

Must not implement:

- internal `StudyPlan` lowering;
- `.experimentspec`;
- dose-event or PK-specific study semantics;
- scenario result conversion.

Validation strategy:

- pure builder tests for deterministic case generation;
- metadata/provenance tests;
- no external runtime required.

Risks/open decisions:

- naming of grids versus ensembles;
- whether builders should live in `external_runner.py` or a new
  `external_study.py` module.

Implementation note:

- Phase 15 uses `external_study.py`.
- Builders are pure and do not simulate.
- Explicit case definitions and simple Cartesian grids over parameter and
  start-value sets lower to deterministic `ExternalCaseSpec` order.
- Precedence is study defaults, then named parameter/start-value sets, then
  case-level overrides. Metadata/provenance use the same low-to-high precedence.

### Phase 16: External Population/Ensemble Design

Objective: design neutral population/ensemble contracts for external dynamic
systems, including CybSim population wrappers, without pharmacometric
assumptions.

Status: designed in
`doc/pyxcybsim_external_population_ensemble_design.md`.

May implement:

- design documentation only;
- proposed contracts for ensemble sources, members, and generated cases.

Must not implement:

- runtime ensemble execution;
- IIV/IOV semantics;
- PK covariate assumptions;
- CybSim repository inspection.

Validation strategy:

- documentation review;
- no runtime tests unless inert contracts are added.

Risks/open decisions:

- how to represent generated versus enumerated ensemble members;
- how to preserve source-wrapper provenance.

Design note:

- Phase 16 keeps population and ensemble concepts external-first under
  `core.models_mo`.
- Proposed contracts include `ExternalPopulationSpec`, `ExternalSubjectSpec`,
  `ExternalCovariateSpec`, `ExternalRandomVariableSpec`,
  `ExternalEnsembleSpec`, `ExternalPopulationBuildPolicy`, and
  `ExternalPopulationBuildError`.
- Future population expansion should be explicit, deterministic, and pure. It
  should materialize `ExternalCaseDefinition` or `ExternalCaseSpec` objects
  before any call to `run_external_batch`.
- Merge precedence is study defaults, then named parameter/start-value sets,
  then population/ensemble defaults, then subject/member overrides, then
  replicate/sample overrides, then explicit case overrides.

### Phase 17: External Population/Ensemble Prototype

Objective: implement the first inert or minimally executable ensemble prototype
after Phase 16 design approval.

Status: implemented. The API lives in `core.models_mo.external_population` as
explicit deterministic population/ensemble declarations and pure lowering
helpers.

May implement:

- external ensemble member specs;
- pure expansion from ensemble members to `ExternalCaseSpec`;
- optional serial execution through the Phase 14 batch runner.

Must not implement:

- pharmacometric population assumptions;
- internal scenario/study integration;
- multi-FMU master algorithms;
- PyFMI backend.

Validation strategy:

- pure expansion tests;
- fake-runner batch tests;
- optional gated FMPy test with a tiny enumerated ensemble.

Risks/open decisions:

- whether an ensemble is a batch subtype or a separate study organization.

Implementation note:

- Phase 17 implements `ExternalEnsembleMemberSpec`, `ExternalSubjectSpec`,
  `ExternalReplicateSpec`, `ExternalCovariateSpec`,
  `ExternalRandomVariableSpec`, `ExternalEnsembleSpec`,
  `ExternalPopulationSpec`, `ExternalPopulationBuildPolicy`, and
  `ExternalPopulationBuildError`.
- Helpers lower external ensemble/population specs to
  `ExternalCaseDefinition`, `ExternalCaseSpec`, and `ExternalBatchSpec`.
- The prototype supports explicit declarations and provided deterministic
  replicate/sample rows only. It does not sample distributions, infer
  pharmacometric IIV/IOV semantics, execute simulations, or call external
  runtimes.
- Implemented precedence is population/ensemble defaults, then member/subject
  overrides, then replicate/sample overrides, then explicit case-definition
  overrides. Study defaults and named parameter/start-value sets remain Phase
  15 composition points.

### Phase 18: External Dataset Bridge Design

Objective: design an explicit dataset/table bridge from external outcomes and
external batch results to PyxCybSim-compatible tabular time-series artifacts.

Status: designed in `doc/pyxcybsim_external_dataset_bridge_design.md`.

May implement:

- design document;
- bridge invariants;
- mapping requirements for variables, units, time, identity, diagnostics,
  metadata, and failures.

Must not implement:

- production bridge code;
- `.experimentspec`;
- automatic `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
  `StudyPlan`, or `core.scenarios.Case` conversion;
- metrics execution;
- PK/NONMEM/PKNCA export.

Validation strategy:

- documentation review;
- no runtime tests unless inert mapping contracts are added.

Risks/open decisions:

- how much unit conversion can be supported without scenario coupling;
- how downstream metrics should consume bridged tables without assuming PK
  semantics.

Design note:

- Phase 18 defines the future bridge as a table adapter under `core.models_mo`,
  likely `external_dataset_bridge.py`.
- Existing `external_datasets` remains the permissive raw extraction layer.
  The future bridge must require explicit variable mappings before external
  variables become usable as PyxCybSim-style dataset variables.
- The canonical target is a long table with `CASE_IDX`, `ID`, `TIME`, `VAR`,
  `VALUE`, `UNIT`, `LABEL`, and explicit metadata columns.
- `ExternalBatchResult` failures remain external diagnostics or a separate
  failure table; they do not become internal `core.scenarios.FailedCase`
  objects.

### Phase 19: Minimal External Dataset Bridge Prototype

Objective: implement the minimal pure external dataset bridge approved by
Phase 18.

Status: implemented in `core.models_mo.external_dataset_bridge`.

May implement:

- `ExternalDatasetBridgeSpec`;
- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- pure long-table bridge functions for outcomes and batch results;
- tests for explicit variable mapping, time, identity, units, metadata, and
  failure policies.

Must not implement:

- hidden runtime execution;
- implicit scenario runner use;
- broad `.experimentspec` support;
- PK/NONMEM/PKNCA export from external outcomes;
- automatic scenario result conversion.

Validation strategy:

- pure tests for mapping, unit checks, failure diagnostics, and rejection paths;
- no external runtime required for core bridge tests.

Risks/open decisions:

- compatibility with existing dataset column conventions;
- how to communicate partial mappings.

Implementation note:

- Phase 19 implements `ExternalVariableBridgeSpec`,
  `ExternalTimeBridgeSpec`, `ExternalIdentityBridgeSpec`,
  `ExternalDatasetBridgeSpec`, `ExternalBridgedDatasetArtifact`, and
  `ExternalDatasetBridgeError`.
- The bridge emits canonical long tables from `ExternalSimulationOutcome`
  objects and successful outcomes in `ExternalBatchResult`.
- Variable mappings are mandatory; unmapped external variables are not
  implicitly included.
- Phase 19 supports unit preservation and exact unit matching only. Unit
  conversion remains deferred.
- Failed external cases remain external failures/diagnostics and do not become
  internal `core.scenarios.FailedCase` objects.

### Phase 20: External Declarative Layer Design

Objective: after Phase 20 hardening, decide whether external workflows need a
separate declaration file family or a restricted `.experimentspec` extension.

Status: dataset bridge hardening implemented in
`core.models_mo.external_dataset_bridge`; declarative-layer design remains
future work.

May implement:

- grammar/schema design only;
- examples of external declarations;
- validation/lowering architecture notes.

Must not implement:

- parser;
- execution;
- `.experimentspec` engine changes.

Validation strategy:

- documentation review;
- optional parser spike only in a later phase.

Risks/open decisions:

- schema overlap with internal `.experimentspec`;
- artifact path portability and environment overrides.

Implementation note:

- Phase 20 hardened the external dataset bridge rather than adding a
  declarative layer.
- The bridge now supports explicit scalar unit conversion using existing
  PyxCybSim unit helpers, wide bridged tables, and external-only failure
  diagnostics tables.
- `.experimentspec` execution, scenario conversion, metrics execution, and
  notebook updates remain non-goals.

### Phase 21: External Time-Series Analysis/Metrics Design

Objective: design a generic external time-series analysis layer that consumes
bridged external dataset artifacts without treating external runs as internal
scenario results.

Status: designed in `doc/pyxcybsim_external_timeseries_analysis_design.md`.

May implement:

- design documentation only;
- proposed metric specs, result artifacts, diagnostics, unit/time policy, and
  input table policy.

Must not implement:

- production metric execution;
- direct metrics on `ExternalSimulationOutcome` or `ExternalBatchResult`
  without routing through the dataset bridge;
- internal scenario result conversion;
- PK-specific metrics, PKNCA, NONMEM, dose-event, or regimen semantics;
- notebook updates.

Validation strategy:

- documentation review;
- focused external bridge/study/runner tests;
- import-safety and forbidden-dependency searches.

Risks/open decisions:

- how much unit algebra belongs in the first prototype;
- how repeated event times should be handled by each metric;
- how grouped metrics should represent cross-case summaries.

Design note:

- Phase 21 keeps analysis downstream of `external_dataset_bridge`.
- Allowed inputs are `ExternalBridgedDatasetArtifact`, bridged long tables, or
  bridged wide tables with explicit unit/variable metadata.
- Proposed generic metrics include final/min/max values, time of extrema,
  trapezoidal AUC, means, ranges, and threshold durations.
- Internal NCA and LTI PK metrics remain out of scope unless a later explicit
  domain bridge proves their assumptions.

### Phase 22A: Minimal External Time-Series Metrics Prototype

Objective: implement the first pure generic external metrics prototype over
bridged dataset artifacts.

Status: implemented in `core.models_mo.external_timeseries_metrics`.

May implement:

- inert dataclasses and pure metric functions under `core.models_mo`;
- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- generic metrics such as `final_value`, `min_value`, `max_value`,
  `time_of_max`, `time_of_min`, and `auc_trapezoidal`;
- pure tests with synthetic bridged tables.

Must not implement:

- PK-specific metrics;
- metrics over raw external outcomes or batches;
- scenario or `.experimentspec` integration;
- runtime execution;
- notebooks.

Validation strategy:

- pure metric tests;
- existing external dataset bridge tests;
- import-safety checks;
- forbidden-dependency search.

Risks/open decisions:

- time-unit representation for AUC;
- repeated-time policy defaults;
- per-case diagnostic row semantics.

Implementation note:

- Phase 22A implements `ExternalMetricSpec`,
  `ExternalMetricVariableSpec`, `ExternalTimeSeriesAnalysisSpec`,
  `ExternalMetricResult`, `ExternalMetricArtifact`,
  `ExternalMetricDiagnostic`, and `ExternalMetricError`.
- Implemented helpers are `compute_external_metric_table`,
  `build_external_metric_artifact`, and
  `compute_external_timeseries_metrics`.
- Implemented metrics are `final_value`, `min_value`, `max_value`,
  `time_of_min`, `time_of_max`, `range`, `mean_value`, and
  `auc_trapezoidal`.
- The prototype accepts `ExternalBridgedDatasetArtifact` and bridged long
  DataFrames only. Wide-table metric input, grouped summaries, threshold
  metrics, notebooks, PK-specific adapters, scenario conversion, and
  `.experimentspec` integration remain deferred.

### Phase 22B: Rebuild OpenModelica/FMU Tutorial Notebooks

Objective: rebuild tutorial notebooks from the stable external Python APIs
after the dataset bridge and first metric artifact shape are validated.

May implement:

- new clean tutorial notebooks under `experiments/tutorial/`;
- notebook tests using canonical notebook tooling;
- examples based on the script tutorial flow and optional bridged metrics.

Must not implement:

- legacy notebook compatibility shims;
- production code changes solely for notebook convenience;
- scenario or `.experimentspec` integration.

Validation strategy:

- `inspect_notebook.py`;
- `run_notebook.py` with relevant preflight;
- preserved output hygiene.

Risks/open decisions:

- choosing a small, portable FMU artifact;
- keeping notebooks useful when optional runtimes are missing.

Implementation note:

- Phase 22B added
  `experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`
  for path configuration, OMPython/OpenModelica control, optional FMU export,
  XML metadata inspection, and optional FMPy-backed runtime simulation.
- Phase 22B added
  `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`
  for the standalone external case, batch, study, population/ensemble, dataset
  bridge, generic metrics, export, reload, and validation workflow.
- Both notebooks use guarded optional runtime cells. The workflow notebook uses
  deterministic synthetic external outcomes for its main path, so it remains
  executable without real FMUs or external runtimes.
- No production code, scenario integration, `.experimentspec`, PyFMI, legacy
  notebook compatibility shim, or `CybSim/` change was added.

### Phase 22C: Direct OpenModelica, Ryu2022 FMU, and Plotting Extension

Objective: extend the clean tutorial notebooks with the two execution paths
needed for book material: direct OpenModelica execution of a historical CybSim
class and FMU-based execution of the existing Ryu2022 artifact.

Implementation note:

- `external_openmodelica_fmu_control_tutorial.ipynb` now demonstrates direct
  `OMSessionController.send(...)` control for
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, including guarded
  `simulate(...)`, guarded `val(central.c[lvchems.MD], time)` extraction, and a
  compact matplotlib trajectory plot.
- The same notebook now demonstrates the Ryu2022 FMU path under
  `core/models_mo/models/fmu/Ryu2022/`, including metadata inspection,
  FMPy-backed short simulation, conversion to `ExternalSimulationOutcome`,
  dataset bridge, generic metrics, and a compact matplotlib trajectory plot.
- `external_fmu_workflow_dataset_metrics_tutorial.ipynb` now plots synthetic
  bridged `OBS` and `SENSOR` trajectories by external `ID`.
- The current default recursive FMU search root remains
  `core/models_mo/models`; the FMU family convention remains
  `core/models_mo/models/fmu/<family>/`; the default FMU output root remains
  `core/models_mo/models/fmu`.
- No production code, config default, FMU file movement, scenario integration,
  `.experimentspec`, PyFMI, legacy notebook compatibility shim, or `CybSim/`
  change was added.

### Phase 22D: Direct OpenModelica Runtime Audit and Design

Objective: audit the notebook-local direct OpenModelica execution pattern and
design a first-class external runtime path for Modelica/CybSim classes that do
not yet have FMU artifacts.

Status: designed in `doc/pyxcybsim_direct_openmodelica_runtime_design.md`.

May implement in the next phase:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`;
- `om_result_to_external_outcome`;
- `run_om_external`.

Must not implement:

- hidden dispatch inside the FMU runner;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- result conversion to `SimResult`, `ResultCase`, `FailedCase`, or
  `RunOutcome`.

Validation strategy:

- pure fake-session tests for command formation, diagnostics, unit provenance,
  value extraction, and external outcome normalization;
- gated OpenModelica/CybSim integration tests only when the runtime and
  configured `CybSim/package.mo` are available.

Risks/open decisions:

- whether result extraction should stay with repeated `val(...)` calls or move
  to direct result-file parsing after the prototype;
- whether `run_om_external_case(...)` needs a separate OM-specific case spec or
  can safely reuse external case-building concepts without overloading
  `ExternalCaseSpec`;
- how much OpenModelica unit metadata is reliable enough to use before relying
  on user-declared units.

### Phase 22E: Minimal Direct OpenModelica Runtime Prototype

Objective: implement the first explicit direct OpenModelica runtime path under
`core.models_mo`, parallel to the FMU runtime path.

Status: implemented in `core.models_mo.om_runtime`.

Implemented:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`;
- `om_result_to_external_outcome`;
- `run_om_external`;
- `run_om_external_case`.

The prototype:

- executes `simulate(...)` through `OMSessionController.send(...)`;
- extracts requested variables through repeated `val(variable, time)` calls;
- normalizes results to `OMSimulationResult`;
- converts direct OM results to `ExternalSimulationOutcome`;
- preserves variable unit provenance and time-unit provenance;
- supports conservative scalar parameter/start-value overrides via
  `simflags="-override ..."`;
- remains import-safe without OMPython/OpenModelica until real execution is
  requested.

Must still not implement:

- hidden dispatch inside the FMU runner;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- internal scenario result conversion.

Validation strategy:

- pure fake-controller tests in `tests/test_om_runtime.py`;
- existing OM session, FMU, external runner, bridge, metrics, and export tests;
- Modelica/FMU preflight for environment status.

Risks/open decisions:

- result-file parsing remains future work;
- OpenModelica unit metadata extraction remains future work;
- richer simulation options, input trajectories, and OM batch execution remain
  future work.

### Phase 22F: Direct OM Runtime Tutorial Migration and Gated CybSim Smoke

Objective: migrate the direct OpenModelica tutorial path from notebook-local
`OMSessionController.send("simulate(...)")` / `send("val(...)")` calls to the
first-class `core.models_mo.om_runtime` API, and add a guarded real CybSim
smoke for `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`.

Status: implemented in
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`.

Implemented:

- the primary direct OM tutorial path now uses `OMVariableRequest`,
  `OMSimulationRequest`, and `run_om_external(...)`;
- `run_om_external(...)` is documented as returning
  `ExternalSimulationOutcome` directly, so the notebook does not duplicate
  `om_result_to_external_outcome(...)`;
- the low-level `OMSessionController.send(...)` pattern remains only in the
  diagnostic/control section;
- the real CybSim smoke is guarded for OMPython/OpenModelica availability,
  `CybSim/package.mo`, class existence, simulation execution, and requested
  variable extraction;
- if the real runtime is unavailable, the downstream bridge/metrics/plot
  demonstration uses an explicitly labelled synthetic
  `ExternalSimulationOutcome`;
- the direct OM result path demonstrates
  `ExternalSimulationOutcome -> external_dataset_bridge ->
  external_timeseries_metrics -> matplotlib plot`;
- the Ryu2022 FMU path remains a separate FMU/FMPy section using the recursive
  FMU search root `core/models_mo/models` and bundled-family convention
  `core/models_mo/models/fmu/<model_family>/`.

Unit policy:

- `central.c[lvchems.MD]` units are not inferred from the variable name;
- Phase 22F does not add OpenModelica unit metadata querying;
- the tutorial request uses `unit=None` and `unit_source="unknown"` for that
  variable, while preserving/exposing `unit_source` provenance when present;
- future reliable metadata or a user-declared unit can be carried through the
  same `OMVariableRequest` and dataset bridge path.

Must still not implement:

- OpenModelica unit metadata querying;
- result-file parsing;
- richer simulation options;
- input trajectories;
- direct OM batch execution;
- hidden dispatch inside `run_fmu_external(...)`;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- CybSim source changes.

Validation strategy:

- notebook inspection before/after execution;
- clean execution of modified tutorial notebooks through
  `tools/agent/run_notebook.py`;
- focused external runtime and bridge/metrics tests;
- Modelica/FMU preflight for optional runtime status.

Risks/open decisions:

- real CybSim smoke remains optional and environment-dependent;
- direct OM units remain unknown unless supplied by the user or a future
  reliable metadata query;
- direct OM result extraction still uses OpenModelica `val(...)`.

### Phase 22G: Direct OM Runtime Metadata and Result Extraction Design

Objective: design the next direct OM metadata/result-extraction layer before
any prototype.

Status: designed in
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

Design only. Cover:

- OpenModelica unit metadata querying;
- result-file parsing;
- variable metadata extraction;
- time unit metadata;
- result file location/provenance;
- fallback policy when metadata is unavailable;
- whether `val(...)` should remain the default extraction path or whether
  result-file parsing should become primary;
- whether result-file parsing belongs in `om_runtime` or an internal helper.

Must not implement:

- metadata querying code;
- result-file parsers;
- production API changes;
- real runtime tests beyond design notes.

Phase 22G design decisions:

- keep `val(...)` as the default Phase 22H extraction path;
- treat result-file parsing as secondary until parser reliability, metadata
  availability, and Windows result-file lifecycle behavior are proven;
- preserve a normalized unit-source policy without inferring units from
  variable names;
- keep public direct OM APIs small and place future metadata/result-file helpers
  behind private module boundaries;
- make Windows result-file locks such as
  `PermissionError [WinError 32] ... *_res.mat` explicit diagnostics in future
  non-strict cleanup policy.

### Phase 22H: Direct OM Runtime Metadata and Result Extraction Prototype

Objective: implement the Phase 22G design only after the design is accepted.

Status: implemented in `core.models_mo.om_runtime`,
`core.models_mo._om_metadata`, and `core.models_mo._om_result_files`.

Intended scope:

- OM variable metadata query if reliable;
- result-file parsing if robust;
- fallback to `val(...)` if result-file parsing is unavailable;
- preserve `unit_source`;
- tests with fake OM responses;
- optional marked real OM smoke.

Implemented Phase 22H subset:

- normalized unit-source provenance with compatibility for legacy request
  values;
- optional, failure-tolerant metadata query scaffolding through existing
  `OMSessionController.send(...)` mechanisms;
- result-file path, format, source, and ownership provenance;
- best-effort cleanup diagnostics for runtime-owned temporary directories;
- non-fatal handling of Windows result-file cleanup locks;
- fake tests for metadata and cleanup behavior.

Deferred from Phase 22H:

- result-file parsing;
- making result-file parsing primary;
- mandatory real OpenModelica tests;
- optional marked real-OM smoke beyond the guarded tutorial section.

Must not implement:

- richer simulation options;
- input trajectories;
- direct OM batch execution;
- `.experimentspec` integration.

### Phase 22I: Direct OM Runtime Execution Options, Inputs, and Batch Design

Objective: design the execution-option/input/batch extension for the direct OM
runtime before any prototype.

Design only. Cover:

- richer simulation options;
- input trajectories / external inputs;
- direct OM batch execution;
- relationship with `ExternalBatchSpec`;
- reuse or non-reuse of `ExternalExecutionPolicy`;
- failure handling;
- working directories per case;
- parallel execution safety.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They must not be
prototyped before this design phase.

Status: designed in
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.

Phase 22I recommends continuing directly to Phase 23 rather than inserting a
direct OM batch/input prototype before population design. The design concludes
that stochastic external populations can be designed safely around
backend-neutral case expansion and `ExternalSimulationOutcome` without
requiring direct OM batch execution, direct OM input trajectories, or parallel
OM execution. Direct OM execution-option, input-resource, working-directory,
result-file collision, and batch-runner implementation debt remains
non-blocking and should be tracked for a later prototype.

### Phase 23: External Stochastic Population Design

Objective: design stochastic external population sampling on top of the
existing deterministic external population/ensemble builders.

May implement:

- design documentation for distributions, random seeds, reproducibility,
  provenance, deterministic expansion, validation, and failure semantics.

Must not implement:

- stochastic sampling code;
- runtime execution;
- scenario conversion;
- `.experimentspec` support.

Status: designed in `doc/pyxcybsim_external_stochastic_population_design.md`.

Phase 23 recommends continuing directly to Phase 24 rather than inserting a
direct OM batch/input prototype first. The design concludes that stochastic
population materialization can be prototyped with backend-neutral subject/case
tables and fake/request-level backend mappings, without requiring direct OM
batch execution, direct OM input trajectories, parallel OM execution,
PKNCA/NONMEM export, or `.experimentspec` integration.

### Phase 24: External Stochastic Population Prototype

Objective: implement the accepted Phase 23 design.

May implement:

- deterministic seeded sample expansion;
- pure tests for reproducible generated external cases.

Must not implement:

- runtime execution;
- hidden coupling to internal scenario population machinery;
- PyFMI or new production dependencies.

Status: implemented in `core.models_mo.external_stochastic_population`.

Implemented:

- backend-neutral stochastic population contracts;
- fixed, normal, lognormal, uniform, and categorical random variables;
- deterministic covariates;
- parameter/start-value override materialization rules;
- stable subject IDs and case IDs;
- reproducible per-subject/per-variable random streams;
- materialized subject/case records with metadata/provenance;
- fake/request-level FMU and direct OM mapping helpers.

Still deferred:

- real stochastic execution;
- direct OM batch execution;
- direct OM input trajectories / external tables;
- parallel OM execution;
- PKNCA/NONMEM export;
- `.experimentspec` integration.

Roadmap decision: continue to Phase 25. Phase 24A/24B/24C remain optional,
non-blocking direct OM follow-up phases.

### Optional Phase 24A: Direct OM Sequential Options/Case/Batch Prototype

Pre-Phase 30 audit note: this optional slot was not taken before Phases 25-30.
The same direct OM sequential options/case/batch debt is currently tracked as
deferred Phase 30A, after the Phase 30 tutorial/example refresh.

Objective: optionally prototype the minimum direct OM execution infrastructure
only if later work requires executing materialized stochastic populations
through direct OM before the planned export/declarative phases.

May implement only:

- direct OM case-to-request adapter;
- sequential direct OM batch runner;
- per-case working directory and result filename policy;
- safe backend-options subset;
- parameter/start overrides only;
- failure isolation and partial results;
- fake tests first;
- optional marked real OM smoke.

Must not implement:

- input trajectories;
- parallel execution;
- `core.scenarios` integration;
- `.experimentspec` integration;
- PKNCA/NONMEM;
- PyFMI;
- direct CybSim edits.

### Optional Phase 24B: Direct OM Input Trajectories / Table-Input Design

Objective: design direct OM input trajectories only if a later direct OM
population workflow needs time-varying inputs.

Design only. Cover Modelica-specific mechanisms such as tables,
`CombiTimeTable`, external files, wrapper models, redeclarations, and model
changes.

### Optional Phase 24C: Direct OM Input Trajectories Prototype

Objective: prototype the accepted Phase 24B input design only if it proves
safe and necessary.

Must not implement:

- parallel execution;
- internal scenario dose/event semantics;
- `.experimentspec` execution;
- PyFMI;
- direct CybSim edits.

### Phase 25: External PKNCA/NONMEM Export Design

Objective: design optional external export shapes for PKNCA/NONMEM-facing
tables without implementing those integrations.

Status: designed in `doc/pyxcybsim_external_pknca_nonmem_export_design.md`.

Design note:

- future exports should consume bridged external long tables plus explicit
  observation-variable mappings, explicit dose/event sources, and optional
  Phase 24 population materialization metadata;
- Phase 26 should be table-only: PKNCA concentration/dose tables and
  NONMEM-compatible event/observation datasets, with CSV/JSON/manifest
  artifacts and validation diagnostics;
- dose/event data must be explicit. External outcomes alone are not an
  authoritative dose source;
- NONMEM `CMT` mappings must be user-declared or omitted with diagnostics,
  never invented silently;
- units must be preserved, explicit, and diagnosed when missing or unknown;
- internal `core.scenarios.datasets` PKNCA/NONMEM helpers are table-shape
  references only, not runtime dependencies.

Must not implement:

- PKNCA or NONMEM execution;
- dose/event semantics;
- scenario conversion;
- runtime calls.

Roadmap decision: continue to Phase 26. Phase 25R and Phase 24A are not needed
before a table-only export prototype.

### Phase 26: External PKNCA/NONMEM Export Prototype

Objective: implement the accepted Phase 25 export design only.

Status: implemented in `core.models_mo.external_pk_exports`.

Expected initial scope:

- external PKNCA and NONMEM export spec dataclasses;
- explicit observation-variable mapping;
- explicit dose table or dose metadata input;
- table-only artifact builders;
- unit metadata preservation and conservative validation;
- population/covariate metadata propagation;
- CSV/JSON/manifest export using the existing external export style;
- fake table tests.

Implemented:

- table-only export specs/artifacts for PKNCA-compatible and
  NONMEM-compatible datasets;
- explicit observation mapping through `ExternalObservationMapping`;
- explicit dose table mapping through `ExternalDoseTableSpec`;
- PKNCA concentration and dose table builders from bridged external long
  tables plus explicit dose tables;
- NONMEM event/observation table builder from bridged external long tables
  plus explicit dose tables;
- conservative unit preservation and missing-unit diagnostics;
- selected population/covariate metadata propagation;
- deterministic CSV/JSON/manifest artifact writing;
- fake table tests in `tests/test_external_pk_exports.py`.

Must not implement:

- PKNCA or NONMEM execution;
- NONMEM control-stream generation;
- direct OM batch execution;
- direct OM input trajectories;
- real stochastic execution;
- `.experimentspec` integration;
- PK-specific metrics hidden in generic external metrics;
- internal scenario result conversion.

Roadmap decision: continue to Phase 27. Phase 24A and Phase 26R are not needed
before external `.experimentspec` integration design because Phase 27 can bind
to stable external contracts without direct OM batch execution or additional
export hardening.

### Phase 27: External .experimentspec Integration Design

Objective: design how declarative experiment specifications may reference
external contracts while preserving the boundary that external execution
remains external.

Status: designed in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

Design outcome:

- external `.experimentspec` integration should use an explicit external branch
  rather than forcing FMU/OpenModelica through the current internal
  `MODEL`/`EXECUTION`/scenario lowering path;
- the recommended version gate is `VERSION: 1.1`, with current V1.0 behavior
  preserved unchanged;
- proposed external blocks include `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
  `EXTERNAL_VARIABLES`, `EXTERNAL_POPULATION`, `EXTERNAL_DATASETS`,
  `EXTERNAL_METRICS`, `EXTERNAL_EXPORTS`, and, when needed,
  `EXTERNAL_DOSE_SOURCES`;
- future IR should remain separate from internal `ModelRefDecl`,
  `ExecutionDecl`, `DatasetDecl`, and internal population declarations;
- external lowering should target `FMUSimulationRequest`,
  `OMSimulationRequest`, `ExternalStochasticPopulationSpec`,
  external dataset/metric descriptors, and `ExternalPKNCAExportSpec` /
  `ExternalNONMEMExportSpec` descriptors;
- Phase 28 should be fake-first and should not require real FMU,
  OpenModelica, R, NONMEM, or CybSim resources.

Must not implement:

- parser changes;
- lowering/execution changes;
- automatic conversion to internal scenario objects.

Roadmap decision: continue to Phase 28. Phase 24A, Phase 26R, and Phase 27R
are not needed before parser/IR/validation because the next phase can bind to
stable external contracts without direct OM batch execution, real stochastic
execution, R/PKNCA/NONMEM execution, or additional export hardening.

### Phase 28: External .experimentspec Parser/IR/Validation Prototype

Objective: prototype parser/IR/validation changes accepted in Phase 27.

Status: implemented in `core.scenarios.experiment_specs`.

Implemented:

- `VERSION: 1.1` external branch gate;
- external IR declarations for model refs, runtime settings, requested
  variables, dose sources, and table-only PK exports;
- parser support for `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
  `EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, and `EXTERNAL_EXPORTS`;
- static validation for backend-specific required fields, variable aliases,
  roles, unit-source vocabulary, runtime-grid coherence, explicit export
  observation mappings, explicit dose-source references, and NONMEM CMT policy;
- defensive rejection if an external spec enters the internal lowering path;
- fake parser/validator tests with no real FMU, OpenModelica, R, NONMEM, or
  CybSim dependency.

Must not implement:

- execution;
- dataset export semantics beyond declarations;
- hidden runtime dispatch.

Roadmap decision: continue to Phase 29. The Phase 28 syntax and static
validation coverage are sufficient for a first explicit execution prototype.
Direct OM batch/input/parallel debt, real stochastic execution, R/PKNCA
execution, NONMEM control streams/execution/result parsing, and export
hardening remain non-blocking for Phase 29 as long as initial execution is
single-run and explicitly external.

### Phase 29: External .experimentspec Execution Prototype

Objective: prototype explicit external `.experimentspec` execution only after
Phase 27 design and Phase 28 parser/IR/validation work are accepted.

Status: implemented in `core.scenarios.experiment_specs.external_execution`.

Implemented:

- explicit entry points:
  `prepare_external_experiment(...)`,
  `lower_external_experiment_spec(...)`,
  `run_external_experiment_spec(...)`, and
  `run_external_experiment_spec_file(...)`;
- immutable lowered external descriptors for model, runtime, variables, dose
  sources, table-only PK exports, diagnostics, and run results;
- single-run FMU execution mapping through `run_fmu_external(...)` or an
  injected fake runner;
- single-run direct OM execution mapping through `OMSimulationRequest` and
  `run_om_external(...)` or an injected fake runner;
- preservation of requested variable source names, aliases, roles, required
  flags, units, and `unit_source` provenance;
- default external bridge artifact construction from `ExternalSimulationOutcome`;
- in-memory table-only PKNCA/NONMEM export construction for declared exports
  when the caller supplies the explicit dose table referenced by the spec;
- fake-first tests with no real FMU, OpenModelica, R, NONMEM, CybSim, or
  notebook dependency.

Must not implement:

- silent conversion into `run_cases`, `run_plan`, `run_study`,
  `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`;
- PyFMI or new production dependencies.

Still deferred:

- real stochastic population execution;
- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- declarative external dataset/metric blocks.

Roadmap decision: continue to Phase 30. The Phase 29 path is sufficient for a
minimal tutorial refresh because it supports explicit single-run external
`.experimentspec` execution with fake-first tests and guarded real-backend
possibilities. Direct OM batch/input/parallel debt and R/NONMEM runtime debt
remain non-blocking for a tutorial/example phase.

### Phase 30: Tutorial Refresh and External .experimentspec Example

Objective: refresh tutorials after the explicit external `.experimentspec`
path exists.

Status: implemented with a fake-first script tutorial and a minimal external
`.experimentspec` source.

Added tutorial/example material:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

The example demonstrates:

- `VERSION: 1.1`;
- `EXTERNAL_MODEL` with an FMU declaration and placeholder FMU path;
- `EXTERNAL_RUNTIME` single-run time grid plus parameter/start overrides;
- `EXTERNAL_VARIABLES` with source, alias, role, required flag, unit, and
  `unit_source`;
- `EXTERNAL_DOSE_SOURCES` with an explicit in-memory dose table reference;
- `EXTERNAL_EXPORTS` with a table-only PKNCA export declaration;
- parsing, validation, `prepare_external_experiment(...)`,
  `lower_external_experiment_spec(...)`, and
  `run_external_experiment_spec_file(...)`;
- injected fake FMU execution that never requires a real FMU or OpenModelica;
- default external bridge artifact construction;
- in-memory table-only PKNCA concentration/dose artifacts from the explicit
  dose table.

Must not implement:

- runtime features;
- parser or execution behavior hidden in notebooks.

Phase 30 intentionally does not add:

- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI runtime, test, or tutorial support;
- internal scenario runtime-object conversion.

Roadmap decision after Phase 30:

Recommendation B: Insert Phase 30A — Direct OM Sequential Options/Case/Batch
Prototype before Phase 31.

Rationale:

- the external `.experimentspec` tutorial/example is stable enough for future
  book synthesis because it is fake-first, deterministic, single-run, and
  covered by sandbox tests;
- fake-first tutorial coverage is sufficient for the declarative path; optional
  real backend smoke remains useful but is not required before documentation;
- the example can remain single-run without direct OM batch support;
- table-only PKNCA export demonstration is stable enough when fed an explicit
  dose table; broader PKNCA/NONMEM runtime work remains deferred;
- the direct OM options/case/batch debt has now been intentionally deferred
  through Phases 22I-30 and should be addressed before long-form book
  integration depends on direct OM tutorial semantics.

Blocking debt before Phase 30A:

- none for a fake-tested direct OM case/options/batch prototype.

Non-blocking debt carried past Phase 30:

- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- broader external orchestration and export hardening;
- optional real backend smoke coverage.

### Phase 30A: Direct OM Sequential Options/Case/Batch Prototype

Objective: prototype the minimum direct OM execution infrastructure after
Phase 30, without adding input trajectories, parallelism, parser changes, or
internal scenario integration.

Status: implemented in `core.models_mo.om_external_runner`.

Implemented:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`;
- focused fake-first tests in `tests/test_om_external_runner.py`.

Phase 30A behavior:

- direct OM cases remain Modelica-class oriented and do not reuse the
  FMU-shaped `ExternalCaseSpec`;
- each case maps explicitly to `OMSimulationRequest`;
- scalar parameter and start-value overrides are preserved through the
  existing direct OM request path;
- safe backend options are allowlisted to `load_cybsim`,
  `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported solver/tolerance shortcuts, timeout options, input trajectories,
  external input tables, and parallel switches are rejected explicitly;
- sequential batch execution preserves order, supports fail-fast or
  continue-on-error behavior, isolates failures, and returns partial successful
  `ExternalSimulationOutcome` values;
- caller-owned batch working-directory roots produce deterministic per-case
  subdirectories and deterministic result-file stems;
- caller-owned directories are preserved;
- cleanup warnings from the underlying runtime remain diagnostics and do not
  turn successful outcomes into failed cases.

Phase 30A intentionally does not add:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- `.experimentspec` parser/IR expansion;
- `.experimentspec` batch execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI support;
- direct CybSim edits.

Roadmap decision after Phase 30A:

Recommendation A: Continue to Phase 31 — Book Documentation Integration.

Rationale:

- direct OM sequential case/options/batch support is stable enough for
  documentation as a fake-tested external-layer prototype;
- remaining direct OM input-trajectory debt is important, but it is explicitly
  out of scope for the current external documentation and does not block book
  integration;
- remaining direct OM parallel debt does not block book integration because the
  documented batch behavior is sequential only;
- optional real backend smoke remains useful but is not required before book
  synthesis;
- fake-tested batch support is sufficient for the external-layer documentation
  boundary;
- table-only PKNCA/NONMEM exports remain stable enough for documentation and
  do not require Phase 26R before Phase 31;
- the Phase 30 external `.experimentspec` tutorial remains valid because
  Phase 30A did not change parser/IR or external `.experimentspec` execution.

Blocking debt before Phase 31:

- none.

Non-blocking debt carried past Phase 30A:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OM sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- broader external orchestration/export hardening;
- optional marked real backend smoke.

### Phase 31: Book Documentation Integration

Objective: integrate the stable external model workflow into project book or
long-form documentation.

Status: implemented as a book-oriented handoff document and future-debt
register under `doc/`.

Added documentation:

- `doc/pyxcybsim_external_layer_book_integration.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`.

The book integration handoff covers:

- external-layer architecture and the external/internal scenario boundary;
- FMU/FMPy execution through `FMUSimulationRequest`,
  `FMPyRuntimeBackend`, `FMUSimulationResult`, and
  `ExternalSimulationOutcome`;
- direct OpenModelica execution through `OMSimulationRequest`,
  `run_om_external(...)`, `OMExternalCaseSpec`,
  `run_om_external_case_spec(...)`, and `run_om_external_batch(...)`;
- direct OM metadata/provenance, safe backend options, sequential batch
  behavior, and explicit limitations;
- external dataset bridge, time-series metrics, exports, stochastic
  population materialization, and table-only PKNCA/NONMEM exports;
- external `.experimentspec` `VERSION: 1.1` syntax and explicit execution
  entry points;
- the fake-first Phase 30 tutorial workflow;
- current limitations and future-book placement.

The future debt register records:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OM sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control-stream generation, and result parsing;
- broader orchestration/export hardening;
- optional real backend smoke coverage;
- export hardening;
- future `.experimentspec` expansion beyond the current `VERSION: 1.1`
  subset.

Must not implement:

- runtime features;
- notebooks as hidden source of truth;
- scenario integration.

Phase 31 intentionally does not add:

- runtime/parser/IR/execution changes;
- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI production support;
- new `.experimentspec` syntax;
- material notebook edits.

Validation:

- focused sandbox tests for the tutorial, direct OM external runner,
  external execution, table-only exports, and stochastic materialization;
- fake-first tutorial script execution;
- import checks;
- static searches for PyFMI, pharmacometric executor coupling, and internal
  scenario runtime-object coupling;
- `git diff --check`.

Roadmap decision after Phase 31:

Recommendation A: Continue to Phase 32 — Final External Layer Audit and
Cleanup.

Rationale:

- book/user-facing documentation is coherent enough for final audit because it
  has a single book handoff source and points back to authoritative API/status
  and roadmap documents;
- the future technical debt document is complete enough for final audit and
  records status, deferral rationale, blocking status, likely future phase,
  technical risks, and validation strategy for each remaining item;
- current limitations are documented explicitly, including direct OM
  input-trajectory, external-table, parallel direct OM, stochastic execution,
  R/PKNCA, NONMEM, PyFMI, and `.experimentspec` subset limits;
- remaining direct OM input-trajectory debt does not block final external-layer
  cleanup because current user-facing documentation names it as unsupported;
- table-only PKNCA/NONMEM export documentation is sufficient for final audit
  because it does not imply R/PKNCA or NONMEM execution;
- final audit can proceed without implementing future-version debt.

Blocking debt before Phase 32:

- none.

Non-blocking debt carried past Phase 31:

- all items listed in
  `doc/pyxcybsim_external_layer_future_technical_debt.md`.

### Phase 32: Final External Layer Audit and Cleanup

Objective: audit the external model layer after standalone workflows and docs
are mature.

Status: implemented as the final external-layer audit and handoff.

Added:

- `doc/pyxcybsim_external_layer_final_handoff_report.md`.

May implement:

- deprecation notes for compatibility helpers;
- doc cleanup;
- test marker review;
- removal of stale experimental references after approval.

Must not implement:

- semantic behavior changes without separate approval;
- notebook compatibility shims;
- PyFMI production support unless a new roadmap approves it.

Validation strategy:

- focused external model test suite;
- import-safety checks;
- preflight checks;
- static search for forbidden dependencies and accidental scenario coupling.

Risks/open decisions:

- preserving useful compatibility helpers while tightening public API guidance.

Phase 32 audit findings:

- implemented external-layer modules, tests, tutorial files, documentation
  authorities, public package exports, and environment/config notes were
  verified;
- `core.models_mo` remains import-safe and does not depend on internal
  scenario runtime objects;
- external `.experimentspec` execution remains explicit and separated from
  internal `run_study`, `run_plan`, and `run_cases` paths;
- the Phase 30 tutorial remains fake-first and does not require real
  FMU/OpenModelica/R/NONMEM/PyFMI resources;
- the future technical debt register includes the required direct OM input,
  table, parallel, timeout, stochastic, R/PKNCA, NONMEM, export hardening,
  real-smoke, and future `.experimentspec` expansion items.

Phase 32 intentionally does not add:

- runtime/parser/IR/execution features;
- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI production support;
- new `.experimentspec` syntax.

Recommended future version sequence:

1. Direct OM input trajectories design.
2. Direct OM input trajectories prototype.
3. Direct OM parallel-safety design/prototype.
4. Table-only PKNCA/NONMEM export hardening.
5. Real stochastic external execution design/prototype.
6. Optional R/PKNCA execution integration.
7. Optional NONMEM control/execution/result parsing integration.
8. External `.experimentspec` expansion only after matching runtime support.

## Immediate Recommendation

Close the current Phases 22F-32 external-layer development cycle.

Phase 32 added the final handoff report and verified the implemented external
surfaces, documentation authorities, tutorial state, future debt register, and
architecture boundaries without changing runtime/parser/IR/execution code,
direct OM input trajectory behavior, direct OM parallel execution, R/PKNCA,
NONMEM, PyFMI, or internal scenario integration.

Current cycle status: closed after Phase 32.

## vNext Roadmap Kickoff

The next external-layer cycle starts after the closed Phases 22F-32 baseline.
The focused vNext roadmap is documented in
`doc/pyxcybsim_external_layer_vnext_roadmap.md`.

The recommended vNext order is:

1. External Layer vNext Phase 1 - Direct OM Input Trajectory Design.
1A. External Layer vNext Phase 1A - External .experimentspec Tooling and VS
    Code Task Alignment.
1B. External Layer vNext Phase 1B - External .experimentspec Runner Semantics
    and Real-Backend Example Planning.
2. External Layer vNext Phase 2 - Direct OM Input Trajectory Prototype.
3. External Layer vNext Phase 3 - Direct OM Parallel-Safety Design.
4. External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype.
5. External Layer vNext Phase 5 - External Export Hardening.
6. External Layer vNext Phase 6 - Real Stochastic Execution Design.
7. External Layer vNext Phase 7 - Real Stochastic Execution Prototype.
8. External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design.
9. External Layer vNext Phase 9 - Optional R/PKNCA Execution Bridge Prototype.
10. External Layer vNext Phase 10 - Optional NONMEM Workflow Design.
11. External Layer vNext Phase 11 - Optional NONMEM Workflow Prototype.
11R. External Layer vNext Phase 11R - Optional Real R/PKNCA Smoke.
11O. External Layer vNext Phase 11O - Direct OM Real Process-Isolated Parallel
     Execution.
12. External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge
    Design.
13. External Layer vNext Phase 13 - CybSim/OpenModelica Model Knowledge
    Prototype.
14. External Layer vNext Phase 14 - External .experimentspec Expansion Design.
15. External Layer vNext Phase 15 - External .experimentspec Expansion
    Prototype.
16. External Layer vNext Phase 16 - Final Closure Audit and Handoff.

Phase 6 completion update:

- `doc/pyxcybsim_external_stochastic_population_design.md` now records the
  real stochastic execution design for already materialized external
  populations;
- the design keeps materialization immutable and places execution after
  `ExternalPopulationMaterialization` and before external dataset bridging;
- the next implementation step is a fake-first Phase 7 prototype with explicit
  execution/result/failure artifacts, deterministic case order, preserved seed
  provenance, backend capability checks, and partial-failure diagnostics.

Phase 7 completion update:

- `core.models_mo.external_stochastic_population` now provides the fake-first
  stochastic execution prototype over immutable
  `ExternalPopulationMaterialization` objects;
- the prototype lowers materialized cases to FMU `ExternalBatchSpec` or Direct
  OM `OMExternalBatchSpec` values and executes only through explicit runner
  injection or existing explicit runner contracts;
- successes remain `ExternalSimulationOutcome` values, failures are recorded as
  `ExternalStochasticFailedCase`, and bridge propagation is covered without
  moving dataset/export/metrics concerns into execution.

Phase 8 completion update:

- `doc/pyxcybsim_external_pknca_nonmem_export_design.md` now records the
  optional R/PKNCA execution bridge design over existing table-only
  `ExternalPKNCAExportArtifact` inputs;
- the design keeps `pknca_concentration.csv`, `pknca_dose.csv`, metadata,
  diagnostics, and manifest artifacts as post-simulation table inputs, not
  solver inputs;
- future execution results must be separate artifacts that reference the input
  export manifest rather than mutating table-only export metadata;
- Phase 9 was scoped to be fake-first, validate table contracts without R, and
  use optional preflighted real PKNCA execution only through the existing
  `core.models_r.pknca_wrapper.PKNCAClient` boundary unless a later phase
  explicitly approves an `Rscript` subprocess backend.

Phase 9 completion update:

- `core.models_mo.external_pknca_execution` now implements a fake-first
  optional R/PKNCA bridge over table-only `ExternalPKNCAExportArtifact` inputs;
- the bridge validates the table-only export metadata contract, preserves input
  artifact metadata, records table fingerprints or manifest references, and
  writes separate execution-result or failed-execution artifacts;
- deterministic fake/custom runner injection is the mandatory validation path
  and requires no R runtime;
- the optional real path is limited to explicit `PKNCAClient` opt-in with lazy
  `rpy2` preflight;
- NONMEM workflow design is complete as Phase 10 and the fake-first NONMEM
  workflow prototype is complete as Phase 11.

Phase 11R completion update:

- `tests/test_external_pknca_execution_real_smoke.py` adds a marked optional
  real R/PKNCA smoke over the guarded Phase 9 `PKNCAClient` backend;
- the smoke builds a tiny table-only `ExternalPKNCAExportArtifact`, preserves
  the input export manifest, and writes separate execution artifacts;
- R, rpy2, and PKNCA remain optional and preflighted, and the smoke remains
  outside ordinary sandbox validation;
- NONMEM remains separate and fake-first unless a later explicit phase designs
  real NONMEM execution.

Blocking debt before vNext Phase 1: none. vNext Phase 1 is documentation and
design only.

Blocking debt before later prototype phases is feature-specific:

- Phase 2 requires the input trajectory schema, Modelica binding requirements,
  table-file ownership policy, unit/time policy, and diagnostics defined by
  Phase 1.
- Phase 1A requires tooling to detect VERSION 1.1 external specs and avoid the
  internal VERSION 1.0 runner/lowering path for `EXTERNAL_*` declarations.
- Phase 1B requires current runner and `dose_tables` semantics to be explicit:
  injected runners execute the model, while `dose_tables` are currently
  post-simulation export data and not solver inputs.
- Phase 4 requires stable per-case input/result file isolation and direct OM
  session-safety decisions from Phase 3.
- Phase 7 is implemented as a fake-first prototype; any real backend smoke or
  declarative exposure remains optional future work.
- Phase 9 implements the optional fake-first R/PKNCA bridge; any real R/PKNCA
  hardening remains optional, explicitly preflighted, and outside normal
  sandbox validation.
- Phase 11R adds optional real R/PKNCA smoke evidence over the existing
  guarded Phase 9 `PKNCAClient` boundary; it remains preflighted,
  marked/skip-friendly, outside sandbox validation, and separate from NONMEM.
- Optional Phase 11O may add real Direct OM process-isolated parallel execution
  only as an explicit opt-in path; sequential execution remains the default.
- External `.experimentspec` expansion must wait for matching explicit Python
  runtime contracts and the Phase 12/13 model-knowledge capability layer, so
  model-specific targets can be validated before they are exposed
  declaratively.

Non-blocking debt remains documented in
`doc/pyxcybsim_external_layer_future_technical_debt.md`: timeout hardening,
optional real backend smoke coverage, broader export/orchestration hardening,
and PyFMI environment availability as long as PyFMI remains non-production.

The Phase 1 design deliverable is
`doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`. It addresses
direct OM input trajectories without adding runtime code, direct OM parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution,
PyFMI production support, or new `.experimentspec` syntax.

Phase 1A aligns `scripts/experimentspec_generate.py`,
`scripts/experimentspec_py_to_notebook.py`, and `.vscode/tasks.json` with the
current declarative split:

- internal `.experimentspec` VERSION 1.0 uses `run_experiment_spec_file(...)`
  and the internal lowering/materialization route;
- external `.experimentspec` VERSION 1.1 with `EXTERNAL_*` blocks uses
  `prepare_external_experiment(...)`, `lower_external_experiment_spec(...)`,
  and `run_external_experiment_spec_file(...)`;
- `run_experiment_spec_file(...)` and `lower_experiment_spec(...)` remain
  invalid for external specs.

The `.experimentspec` scripts and VS Code tasks must be revisited again after
the current vNext block introduces a newer external `.experimentspec` version
or expands VERSION 1.1+ syntax for input trajectories or real execution.

Phase 1B adds
`doc/pyxcybsim_external_experimentspec_runner_semantics.md`. It clarifies that
external VERSION 1.1 runner injection is the model execution hook, current
`dose_tables` are explicit dose/event data for downstream table-only
PKNCA/NONMEM exports, and future input trajectories are the planned mechanism
for dynamic solver inputs. It defines guarded real-backend example strategies
for the existing Ryu2022 FMU and for direct OM `biCmpPK`, but does not add
real-runner scripts, parser/IR changes, runtime behavior, input trajectories,
PyFMI support, or new `.experimentspec` syntax.

Phase 1B decision: continue to Phase 2. Do not insert a Phase 1C real-backend
example implementation phase before the direct OM input trajectory prototype.

Phase 2 implements the conservative direct OM input trajectory preparation
prototype:

- `core.models_mo.om_input_trajectories` defines scalar trajectory contracts,
  strict finite increasing time-grid validation, interpolation/extrapolation
  policy checks, explicit unit metadata, and deterministic CSV table writing;
- `OMExternalCaseSpec.input_trajectories` allows a direct OM case to prepare
  one or more trajectory table files under a deterministic per-case working
  directory;
- generated files use the `time,value` CSV schema and are attached to
  `OMSimulationRequest.metadata` and `OMSimulationRequest.provenance` as
  prepared-only artifacts;
- the implementation does not add `.experimentspec` input-trajectory syntax,
  does not convert `dose_tables` into solver inputs, does not modify Modelica
  source, does not add direct OM parallel execution, and does not add PyFMI
  production support.

Phase 2 decision: continue to Phase 3. The prototype is stable enough for
parallel-safety design because per-case input-file ownership and provenance now
exist. Real OM consumption and optional real-OM smoke remain deferred.

Recommended next phase: External Layer vNext Phase 3 - Direct OM
Parallel-Safety Design.
