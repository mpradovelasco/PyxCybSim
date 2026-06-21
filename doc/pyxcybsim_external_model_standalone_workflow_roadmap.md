# PyxCybSim External Model Standalone Workflow Roadmap

Phase 13 design note for the CybSim/OpenModelica access roadmap.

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
- OM batch execution remains future work;
- notebooks still use a notebook-local direct `controller.send(...)` section
  until a later tutorial migration phase.

### Phase 23: Book Documentation Integration

Objective: integrate the stable external model workflow into project book or
long-form documentation.

May implement:

- documentation chapters or sections;
- diagrams and tables describing standalone external workflows;
- tutorial narrative linked to validated scripts/notebooks.

Must not implement:

- runtime features;
- notebooks as hidden source of truth;
- scenario integration.

Validation strategy:

- documentation build if a canonical book build exists;
- link/path checks where available.

Risks/open decisions:

- keeping documentation synchronized with API status and tutorial scripts.

### Phase 24: Final Audit and Cleanup

Objective: audit the external model layer after standalone workflows and docs
are mature.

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

## Immediate Recommendation

Proceed with Phase 22F: Direct OpenModelica Runtime Tutorial Migration and
Gated CybSim Smoke. The direct OM prototype is now available; the next safest
step is to demonstrate it in the tutorial notebooks and add an explicitly
gated smoke check for `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`
without adding scenario or `.experimentspec` integration.
