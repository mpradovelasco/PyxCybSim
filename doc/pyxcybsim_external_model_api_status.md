# PyxCybSim External Model API Status

Phase 12 documentation and stability review for the CybSim/OpenModelica access
roadmap.

Active-planning note: this document is an implementation/API status reference
for the external model layer. It is not the active vNext roadmap. Historical
"recommended next phase" lists in this file are preserved for traceability;
current planning is governed by
`doc/pyxcybsim_external_layer_documentation_index.md`,
`doc/pyxcybsim_external_layer_vnext_roadmap.md`,
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, and
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

## Status

The external model layer is currently an explicit Python API under
`core.models_mo`. It supports:

- canonical CybSim and FMU path resolution;
- XML-only FMU metadata inspection;
- a thin, mockable OpenModelica/OMPython control layer;
- backend-neutral FMU runtime contracts;
- FMPy-backed single-FMU execution;
- conversion to `ExternalSimulationOutcome`;
- explicit external case execution APIs;
- pure long/wide dataset extraction;
- explicit export and reload helpers;
- generic external time-series metrics over bridged tables;
- direct OpenModelica single-run execution through explicit requests;
- direct OM metadata/provenance helpers and result-file lifecycle diagnostics;
- materialization-first external stochastic populations;
- table-only external PKNCA/NONMEM export builders and writers;
- explicit external `.experimentspec` V1.1 preparation/lowering/execution entry
  points;
- script and notebook tutorials for the external FMU/direct OM workflows.

It is not a PyxCybSim scenario engine. It is not wired into internal
`core.scenarios` execution routes such as `run_cases`, `run_plan`,
`run_study`, or `StudyPlan`. The external `.experimentspec` V1.1 path is a
separate explicit external branch under `core.scenarios.experiment_specs`; it
does not convert external runs into internal scenario lowering or internal
scenario result objects.
Phase 13 formalizes this as a long-lived boundary rather than a temporary gap:
external workflows are first-class external contracts by default.
Phase 16 adds the design-only population/ensemble boundary in
`doc/pyxcybsim_external_population_ensemble_design.md`.
Phase 18 accepts a narrow future dataset/table bridge, documented in
`doc/pyxcybsim_external_dataset_bridge_design.md`, from external outcomes or
external batch results to PyxCybSim-compatible tabular time-series artifacts.
It does not approve conversion into internal scenario execution objects.
Phase 21 designs the future external time-series analysis layer in
`doc/pyxcybsim_external_timeseries_analysis_design.md`. That analysis layer
must consume bridged tables or `ExternalBridgedDatasetArtifact`, not raw
external outcomes, batches, or internal scenario result objects.

## Layer Flow

```text
OMPython control / FMU runtime
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> external datasets
  -> external export/reload
  -> tutorial script
```

For the implemented FMU execution path:

```text
FMU artifact
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
  -> external_outcome_to_long_dataframe / external_outcome_to_wide_dataframe
  -> export_external_outcomes
  -> load_external_export
```

## Module Boundaries

| Module | Responsibility | Optional runtime use | Public status |
|---|---|---|---|
| `core.models_mo.config` | Project, CybSim, FMU search, and FMU output paths | None | Intended-public infrastructure |
| `core.models_mo.om_session` | Thin OMPython command/session control | OMPython/OpenModelica only when a real session is requested | Intended-public control layer |
| `core.models_mo.fmu_runtime` | Backend-neutral FMU contracts, XML inspection, FMPy backend | FMPy only when FMPy backend methods are invoked | Intended-public runtime layer |
| `core.models_mo.fmu_tools` | FMU discovery, XML inspection compatibility helpers, FMPy-oriented utilities | FMPy only for FMPy metadata/simulation helpers | Mixed compatibility/tooling surface |
| `core.models_mo.export_fmu` | CLI/tooling helper for OpenModelica FMU export | OMPython/OpenModelica when export is invoked | Tooling helper |
| `core.models_mo.om_runtime` | Direct OpenModelica runtime prototype for explicit Modelica class simulation and `val(...)` extraction | OMPython/OpenModelica only when a real backend run is invoked | Intended-public prototype runtime layer |
| `core.models_mo.external_adapter` | Pure external model contracts and FMU result normalization | None | Intended-public adapter contracts |
| `core.models_mo.external_runner` | Explicit Python FMU runner and external case runner | FMPy through injected/default runtime backend when execution is invoked | Intended-public Python API prototype |
| `core.models_mo.external_study` | Pure external study/case definitions that build external cases and batches | None | Intended-public external definition helpers |
| `core.models_mo.external_population` | Pure external population/ensemble declarations that lower to external case definitions, cases, and batches | None | Intended-public external definition helpers |
| `core.models_mo.external_datasets` | Pure long/wide DataFrame extraction from external outcomes | None beyond pandas | Intended-public data extraction helpers |
| `core.models_mo.external_dataset_bridge` | Explicit external variable/time/identity mapping to PyxCybSim-compatible time-series tables | None beyond pandas | Intended-public dataset bridge prototype |
| `core.models_mo.external_timeseries_metrics` | Generic metrics over bridged external time-series tables | None beyond pandas/numpy | Intended-public metric artifact prototype |
| `core.models_mo.external_stochastic_population` | Materialization-first stochastic population declarations and fake/request-level FMU/direct OM mappings | None beyond pandas/numpy | Intended-public materialization prototype |
| `core.models_mo.external_pk_exports` | Table-only PKNCA/NONMEM-compatible export builders and writers for explicit external tables and dose sources | None beyond pandas | Intended-public table export prototype |
| `core.models_mo.external_exports` | Pure export/reload helpers for external outcome artifacts | None beyond pandas and optional Parquet writer/reader | Intended-public artifact helpers |
| `core.scenarios.experiment_specs.external_execution` | Explicit V1.1 external `.experimentspec` preparation, lowering descriptors, and single-run execution entry points | Optional FMU/direct OM runtime only when real runners are invoked | Intended-public external declarative execution prototype |
| `experiments/tutorial/external_fmu_roundtrip_demo.py` | Script tutorial using the intended APIs | FMPy and local FMU only for real execution | Tutorial, not a stable library module |

The package import `import core.models_mo` should remain safe without OMPython,
FMPy, PyFMI, OpenModelica, `omc`, local FMU artifacts, or CybSim source
contents.

## Intended-Public Python APIs

The following module-level APIs are suitable for examples and later tutorial
work, while still being pre-scenario-integration contracts:

- Path/configuration:
  - `project_root`
  - `cybsim_root`
  - `cybsim_package_mo`
  - `fmu_models_root`
  - `fmu_search_root`
  - `fmu_output_root`
- OMPython control:
  - `OMSessionController`
  - `OMSessionConfig`
  - `OMCommandResult`
  - `OMDiagnostic`
  - `OMModelRef`
  - `OMFMUExportRequest`
  - `OMFMUExportResult`
  - `create_ompython_session`
- Direct OpenModelica runtime:
  - `OMVariableRequest`
  - `OMSimulationRequest`
  - `OMSimulationResult`
  - `OMSimulationDiagnostic`
  - `OMRuntimeCapabilities`
  - `OMDirectRuntimeBackend`
  - `OMRuntimeError`
  - `om_result_to_external_outcome`
  - `run_om_external`
  - `run_om_external_case`
- FMU runtime:
  - `FMUDiagnostic`
  - `FMUVariableMetadata`
  - `FMUModelMetadata`
  - `FMURuntimeCapabilities`
  - `FMUSimulationRequest`
  - `FMUSimulationResult`
  - `FMURuntimeBackend`
  - `FMPyRuntimeBackend`
  - `inspect_fmu_xml`
  - `read_model_description_xml`
  - `simulate_fmu_with_fmpy`
- External outcome adapter:
  - `ExternalDiagnostic`
  - `ExternalModelRef`
  - `ExternalVariableRef`
  - `ExternalSimulationSpec`
  - `ExternalSimulationOutcome`
  - `DefaultExternalResultAdapter`
  - `ExternalAdapterError`
  - `external_model_ref_from_fmu_metadata`
  - `external_variable_ref_from_fmu_metadata`
  - `external_outcome_from_fmu_result`
- External runner:
  - `ExternalCaseSpec`
  - `ExternalExecutionPolicy`
  - `ExternalBatchSpec`
  - `ExternalFailedCase`
  - `ExternalBatchResult`
  - `ExternalBatchError`
  - `build_fmu_external_request`
  - `run_fmu_external`
  - `external_case_to_fmu_request`
  - `run_fmu_external_case`
  - `run_external_batch`
- External study/case definitions:
  - `ExternalParameterSet`
  - `ExternalStartValueSet`
  - `ExternalCaseDefinition`
  - `ExternalStudyDefinition`
  - `ExternalStudyBuildError`
  - `external_case_definition_to_case`
  - `external_study_to_cases`
  - `external_study_to_batch`
- External population/ensemble definitions:
  - `ExternalEnsembleMemberSpec`
  - `ExternalSubjectSpec`
  - `ExternalReplicateSpec`
  - `ExternalCovariateSpec`
  - `ExternalRandomVariableSpec`
  - `ExternalEnsembleSpec`
  - `ExternalPopulationSpec`
  - `ExternalPopulationBuildPolicy`
  - `ExternalPopulationBuildError`
  - `external_ensemble_to_case_definitions`
  - `external_population_to_case_definitions`
  - `external_ensemble_to_cases`
  - `external_population_to_cases`
  - `external_ensemble_to_batch`
  - `external_population_to_batch`
- External datasets:
  - `ExternalDatasetError`
  - `external_outcome_to_long_dataframe`
  - `external_outcomes_to_long_dataframe`
  - `external_outcome_to_wide_dataframe`
  - `external_outcomes_to_wide_dataframe`
- External dataset bridge:
  - `ExternalVariableBridgeSpec`
  - `ExternalTimeBridgeSpec`
  - `ExternalIdentityBridgeSpec`
  - `ExternalDatasetBridgeSpec`
  - `ExternalBridgedDatasetArtifact`
  - `ExternalDatasetBridgeError`
  - `external_outcome_to_bridged_long_dataframe`
  - `external_outcomes_to_bridged_long_dataframe`
  - `external_batch_to_bridged_long_dataframe`
  - `external_outcome_to_bridged_wide_dataframe`
  - `external_outcomes_to_bridged_wide_dataframe`
  - `external_batch_to_bridged_wide_dataframe`
  - `external_batch_failures_to_diagnostics_dataframe`
  - `external_outcomes_to_bridged_dataset_artifact`
  - `external_batch_to_bridged_dataset_artifact`
- External time-series metrics:
  - `ExternalTimeSeriesAnalysisSpec`
  - `ExternalMetricSpec`
  - `ExternalMetricVariableSpec`
  - `ExternalMetricResult`
  - `ExternalMetricArtifact`
  - `ExternalMetricDiagnostic`
  - `ExternalMetricError`
  - `SUPPORTED_EXTERNAL_METRICS`
  - `compute_external_metric_table`
  - `build_external_metric_artifact`
  - `compute_external_timeseries_metrics`
- External stochastic population:
  - `ExternalPopulationSamplingSpec`
  - `ExternalRandomVariable`
  - `ExternalParameterRule`
  - `ExternalStartValueRule`
  - `ExternalStochasticPopulationSpec`
  - `ExternalPopulationSubject`
  - `ExternalPopulationCase`
  - `ExternalPopulationMaterialization`
  - `ExternalStochasticPopulationError`
  - `materialize_external_stochastic_population`
  - `external_population_case_to_fmu_case`
  - `external_population_case_to_om_request`
- External PKNCA/NONMEM table-only exports:
  - `ExternalDoseTableSpec`
  - `ExternalObservationMapping`
  - `ExternalPKNCAExportSpec`
  - `ExternalNONMEMExportSpec`
  - `ExternalPKNCAExportArtifact`
  - `ExternalNONMEMExportArtifact`
  - `ExternalPKExportDiagnostic`
  - `ExternalPKExportError`
  - `build_external_pknca_tables`
  - `build_external_nonmem_dataset`
  - `external_pk_export_paths`
  - `write_external_pknca_export`
  - `write_external_nonmem_export`
- External export/reload:
  - `ExternalExportArtifact`
  - `ExternalExportManifest`
  - `ExternalLoadedExport`
  - `ExternalExportError`
  - `ExternalReloadError`
  - `external_export_paths`
  - `export_external_outcomes`
  - `export_external_outcome_tables`
  - `write_external_export_manifest`
  - `load_external_export_manifest`
  - `load_external_export_tables`
  - `load_external_export`
  - `validate_external_export`
- External `.experimentspec` V1.1 preparation/execution:
  - `ExternalBackendKind`
  - `ExternalModelRefDecl`
  - `ExternalRuntimeDecl`
  - `ExternalVariableDecl`
  - `ExternalDoseSourceDecl`
  - `ExternalPKExportDecl`
  - `ExternalExperimentDecl`
  - `LoweredExternalExperiment`
  - `LoweredExternalModelSpec`
  - `LoweredExternalRuntimeSpec`
  - `LoweredExternalVariableSpec`
  - `LoweredExternalDoseSourceSpec`
  - `LoweredExternalPKExportSpec`
  - `ExternalExperimentRunResult`
  - `ExternalExperimentDiagnostic`
  - `ExperimentSpecExternalExecutionError`
  - `prepare_external_experiment(...)`
  - `lower_external_experiment_spec(...)`
  - `run_external_experiment_spec(...)`
  - `run_external_experiment_spec_file(...)`

Internal helpers are the underscore-prefixed functions in these modules. They
should not be used by notebooks, examples, or future scenario code.

## Dependency Policy

| Operation | Requires OMPython/OpenModelica | Requires FMPy | Requires PyFMI | Requires CybSim contents |
|---|---:|---:|---:|---:|
| Import `core.models_mo` | No | No | No | No |
| Resolve paths with `config` | No | No | No | No |
| XML-only FMU inspection | No | No | No | No |
| Real OMPython session creation | Yes | No | No | No |
| Load CybSim package through OMPython | Yes | No | No | Requires configured `package.mo` only at call time |
| Direct OpenModelica class simulation | Yes | No | No | Requires configured Modelica package only when requested |
| Export FMU through OpenModelica | Yes | No | No | Requires configured Modelica package at call time |
| FMPy metadata enrichment/simulation | No | Yes | No | No |
| External outcome normalization | No | No | No | No |
| External study/case definition building | No | No | No | No |
| External population/ensemble definition building | No | No | No | No |
| Long/wide dataset extraction | No | No | No | No |
| CSV/JSON export and reload | No | No | No | No |
| Parquet export/reload | No | No | No | No, but requires a pandas Parquet engine |
| Round-trip tutorial script with real FMU | No | Yes | No | No, but requires a local FMU artifact |

FMPy is the current production FMU runtime backend. XML inspection remains
backend-independent and pure. PyFMI was feasibility-tested in Phase 3.x but is
not a production dependency, optional extra, import path, backend, or test
target.

## Contract Review

Current contract conventions are consistent enough to carry forward:

- primary request/result/metadata contracts use frozen dataclasses;
- provenance is explicit and mapping-shaped rather than hidden in backend raw
  objects;
- diagnostics are structured and propagated as data;
- backend names use stable lower-case strings such as `fmpy`;
- case metadata remains separate from backend provenance;
- external variables keep backend/model names unless an explicit normalized name
  is supplied;
- dataset columns are deterministic:
  - long: `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, `ROLE`,
    `DESCRIPTION`, `BACKEND`, `MODEL`, plus requested metadata/provenance
    columns;
  - wide: `CASE_IDX`, `ID`, `TIME`, `BACKEND`, `MODEL`, selected variable
    columns, plus optional unit columns and requested metadata/provenance
    columns;
- export artifact names are deterministic:
  - `external_long.csv`
  - `external_wide.csv`
  - `external_metadata.json`
  - `external_diagnostics.json`
  - `external_manifest.json`;
- reload returns `ExternalLoadedExport` and intentionally does not silently
  reconstruct `ExternalSimulationOutcome`.

No broad API renames are recommended in Phase 12. Potential naming refinements
should be handled as a separate compatibility-aware cleanup after scenario
integration requirements are clearer.

## Notebook Policy

Existing notebooks are historical feasibility artifacts:

- `experiments/tests/JupyterOMTest1.ipynb`
- `experiments/tutorial/FMU_Inspect_and_Simulate_Demo.ipynb`

They are not compatibility targets for the external model API. Phase 12 does
not update them and does not preserve old helper names for their sake. Future
notebooks should be rebuilt from the stable Python APIs after the scenario
boundary is approved.

## Deliberately Not Implemented

The external model layer still deliberately excludes:

- `core.scenarios` runner integration;
- `run_cases`, `run_plan`, `run_study`, or `StudyPlan` integration;
- broad internal `.experimentspec` support or new `engine = modelica`,
  `engine = fmu`, or `engine = external` routes beyond the explicit external
  V1.1 branch;
- conversion to `ResultCase`, `FailedCase`, `RunOutcome`, or `SimResult`;
- `core.scenarios.datasets` integration;
- PKNCA/NONMEM runtime execution or import; table-only export builders are
  implemented separately in `core.models_mo.external_pk_exports`;
- PyFMI production backend, dependency, optional extra, import, or tests;
- multi-FMU co-simulation or master algorithms;
- notebook compatibility shims;
- inspection or modification of external `CybSim/` contents.

## Standalone Workflow Direction

Phase 13 adds the standalone workflow roadmap in
`doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`.

The key decision is that external Modelica/FMU/CybSim runs should grow their own
run-cases-like workflow under `core.models_mo` before any optional bridge to
internal scenario structures is considered. Future external batch and study
objects may reuse general ideas such as cases, parameter sets, metadata,
provenance, execution policy, and fail-fast/continue-on-error behavior. They
must not assume internal model categories such as `lin`, `nl`, or `hybrid`, and
they must not assume PK/PBPK/PD, amount-coordinate, mass-balance, compartment,
dose, or observable semantics.

The population/ensemble design extends this standalone direction. Future
external population builders should treat subjects, members, replicates,
covariates, random variables, and perturbations as neutral external-system
descriptors. They should materialize explicit `ExternalCaseDefinition` or
`ExternalCaseSpec` objects before execution, with deterministic ordering and
provenance, rather than sampling or executing implicitly.

Any bridge to `core.scenarios.datasets` or internal scenario outcomes must be
explicit, opt-in, and based on normalized external outcomes plus a validated
variable/unit mapping.

Phase 18 narrows the next approved bridge to dataset/table artifacts only:
`ExternalSimulationOutcome` or `ExternalBatchResult` may be mapped through an
explicit bridge specification into long time-series tables with columns such as
`CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, and `LABEL`. External
variables are not semantically usable by PyxCybSim-style datasets until they
are explicitly mapped. This remains separate from internal `SimResult`,
`ResultCase`, `FailedCase`, `RunOutcome`, `StudyPlan`, and `.experimentspec`
contracts.

## Technical Debt and Open Decisions

- `fmu_tools.py` remains a mixed compatibility/tooling module. Its XML-only
  inspection overlaps with `fmu_runtime.py`; future cleanup should clarify
  which helpers remain public.
- `export_fmu.py` remains a CLI/tooling surface for OpenModelica export. It is
  intentionally separate from the OMPython controller, but future CLI cleanup
  may route more command construction through `om_session`.
- `ExternalSimulationOutcome` reload is intentionally incomplete. Reconstructing
  a full outcome from exported artifacts needs an explicit manifest version and
  tests that prove all required model/variable metadata is present.
- Variable roles come from available FMI metadata and conservative adapter rules.
  True scientific state/output semantics still require explicit user selection.
- Input trajectory support is not normalized for the FMPy runtime path.
- Dataset column names are stable for the explicit external helpers, but future
  `core.scenarios.datasets` integration should map them deliberately instead of
  treating them as existing scenario dataset columns.
- Parquet support depends on pandas optional engines and should stay
  dependency-safe.
- PyFMI can remain documented as a possible future backend only. It should not
  become a dependency or backend without a separate approval phase.
- Direct OpenModelica simulation now has a minimal external runtime prototype
  in `core.models_mo.om_runtime`. Metadata/result-file extraction remains
  intentionally conservative and is designed separately from FMU execution.

## Recommended Next Phases

Historical note: this list records the standalone-external sequence from the
old cycle. Many entries are now implemented or superseded by vNext planning.
For the active current next phase, use
`doc/pyxcybsim_external_layer_documentation_index.md`.

The remaining roadmap is now standalone-external first:

1. Phase 14: explicit external batch runner. Implemented in
   `core.models_mo.external_runner`.
2. Phase 15: external study/case definition layer. Implemented in
   `core.models_mo.external_study`.
3. Phase 16: external population/ensemble design. Designed in
   `doc/pyxcybsim_external_population_ensemble_design.md`.
4. Phase 17: external population/ensemble prototype. Implemented in
   `core.models_mo.external_population`.
5. Phase 18: external dataset bridge design. Designed in
   `doc/pyxcybsim_external_dataset_bridge_design.md`.
6. Phase 19: minimal external dataset bridge prototype. Implemented in
   `core.models_mo.external_dataset_bridge`.
7. Phase 20: external dataset bridge hardening. Implemented in
   `core.models_mo.external_dataset_bridge`.
8. Phase 21: external time-series analysis/metrics design. Designed in
   `doc/pyxcybsim_external_timeseries_analysis_design.md`.
9. Phase 22A: minimal external time-series metrics prototype.
10. Phase 22B: rebuild OpenModelica/FMU tutorial notebooks after the prototype
    validates the public metric artifact shape.
11. Phase 22F: direct OM runtime tutorial migration and gated CybSim smoke.
12. Phase 22G: direct OM runtime metadata and result extraction design.
    Designed in
    `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.
13. Phase 22H: direct OM runtime metadata and result extraction prototype.
    Implemented in `core.models_mo.om_runtime`,
    `core.models_mo._om_metadata`, and `core.models_mo._om_result_files`.
14. Phase 22I: direct OM runtime execution options, inputs, and batch design.
    Designed in
    `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
15. Phase 23: external stochastic population design.
    Designed in `doc/pyxcybsim_external_stochastic_population_design.md`.
16. Phase 24: external stochastic population prototype. Implemented in
    `core.models_mo.external_stochastic_population`.
17. Optional Phase 24A: direct OM sequential options/case/batch prototype.
18. Optional Phase 24B: direct OM input trajectories / table-input design.
19. Optional Phase 24C: direct OM input trajectories prototype, only if needed.
20. Phase 25: external PKNCA/NONMEM export design. Designed in
    `doc/pyxcybsim_external_pknca_nonmem_export_design.md`.
21. Phase 26: external PKNCA/NONMEM export prototype. Implemented in
    `core.models_mo.external_pk_exports`.
22. Phase 27: external `.experimentspec` integration design.
23. Phase 28: external `.experimentspec` parser/IR/validation prototype.
24. Phase 29: external `.experimentspec` execution prototype.
25. Phase 30: tutorial refresh and external `.experimentspec` example.
26. Deferred Phase 30A: direct OM sequential options/case/batch prototype, if
    needed after the tutorial/example refresh. This is the current placement
    for the earlier optional Phase 24A direct OM debt.
27. Phase 31: book documentation integration.
28. Phase 32: final external layer audit and cleanup.

## Phase 14 Implementation Note

Phase 14 added a serial external batch runner under `core.models_mo`:
`ExternalBatchSpec`, `ExternalExecutionPolicy`, `ExternalFailedCase`,
`ExternalBatchResult`, `ExternalBatchError`, and `run_external_batch`. The
runner executes `ExternalCaseSpec` objects in declaration order through an
injected compatible case runner or the default `run_fmu_external_case` path.
It returns external outcomes and external failures only; it does not create or
consume internal `core.scenarios` case/result types.

## Phase 15 Implementation Note

Phase 15 added `core.models_mo.external_study` with pure programmatic
definitions for external parameter sets, start-value sets, case definitions,
and study definitions. The builders lower those definitions to
`ExternalCaseSpec` and `ExternalBatchSpec` without executing, importing external
runtimes, using internal `StudyPlan`, or assuming PK/PBPK/PD, dose, regimen,
compartment, mass-balance, linear, nonlinear, or hybrid semantics.

## Phase 16 Design Note

Phase 16 added `doc/pyxcybsim_external_population_ensemble_design.md`. It
defines the future neutral external population/ensemble boundary for concepts
such as `ExternalPopulationSpec`, `ExternalSubjectSpec`,
`ExternalCovariateSpec`, `ExternalRandomVariableSpec`, `ExternalEnsembleSpec`,
`ExternalPopulationBuildPolicy`, and `ExternalPopulationBuildError`. No code,
runtime feature, optional dependency, scenario conversion, `.experimentspec`
integration, notebook update, or CybSim repository change was introduced.

## Phase 17 Implementation Note

Phase 17 added `core.models_mo.external_population`, a pure deterministic
prototype for external population and ensemble expansion. It introduces neutral
member-first contracts for explicit ensemble members, population subjects,
replicates/provided samples, covariates, population/ensemble specs, and build
policy. The helpers lower those declarations to `ExternalCaseDefinition`,
`ExternalCaseSpec`, and `ExternalBatchSpec` without executing, importing
external runtimes, generating random samples, adding PyFMI, using internal
scenario types, or integrating with `.experimentspec`.

## Phase 18 Design Note

Phase 18 added `doc/pyxcybsim_external_dataset_bridge_design.md`. The design
accepts a future explicit dataset/table bridge under `core.models_mo`, likely
`external_dataset_bridge.py`, for mapping `ExternalSimulationOutcome` and
`ExternalBatchResult` objects into PyxCybSim-compatible time-series tables. It
requires explicit external variable, time, identity, unit, metadata,
diagnostic, and failure policies. It does not add code, scenario conversion,
metrics execution, `.experimentspec` integration, PyFMI, notebook updates, or
CybSim repository changes.

## Phase 19 Implementation Note

Phase 19 added `core.models_mo.external_dataset_bridge`, a pure minimal bridge
from `ExternalSimulationOutcome` and `ExternalBatchResult` to explicit
long-form time-series tables. The bridge requires caller-supplied variable
mappings, validates time vectors and case identity, preserves or exact-matches
units without conversion, propagates explicit metadata columns, and leaves
failed external cases as external diagnostics rather than internal scenario
failures. It does not execute simulations, import optional runtime backends,
add PyFMI, integrate with metrics, convert to scenario result objects, update
notebooks, or modify `CybSim/`.

## Phase 20 Hardening Note

Phase 20 hardened `core.models_mo.external_dataset_bridge` without changing
the architectural boundary. The bridge now supports explicit scalar unit
conversion through existing PyxCybSim unit utilities, wide bridged tables with
deterministic `<VAR>_UNIT` columns, and external-only failure diagnostics
tables for batch failures. `ExternalBridgedDatasetArtifact` can carry long,
wide, failure, metadata, diagnostics, and provenance payloads. The bridge
still does not import optional runtime backends, call external simulators,
convert to internal scenario result types, integrate with `.experimentspec`,
run metrics, add PyFMI, update notebooks, or inspect `CybSim/`.

## Phase 21 Design Note

Phase 21 added `doc/pyxcybsim_external_timeseries_analysis_design.md`. The
design keeps future external analysis downstream of `external_dataset_bridge`.
Allowed inputs are `ExternalBridgedDatasetArtifact`, bridged long DataFrames,
or bridged wide DataFrames with explicit unit and variable metadata. Proposed
contracts include `ExternalTimeSeriesAnalysisSpec`, `ExternalMetricSpec`,
`ExternalMetricVariableSpec`, `ExternalMetricArtifact`,
`ExternalMetricDiagnostic`, and `ExternalMetricError`.

The design deliberately excludes direct metrics on `ExternalSimulationOutcome`
or `ExternalBatchResult`, conversion to internal scenario result objects,
`.experimentspec` execution, notebooks, PyFMI, runtime calls, PKNCA/NONMEM, and
PK-specific metrics. It recommends Phase 22A, a small pure generic metrics
prototype, before rebuilding tutorial notebooks.

## Phase 22A Implementation Note

Phase 22A added `core.models_mo.external_timeseries_metrics`, a pure generic
metrics prototype over bridged external time-series tables. It introduces
`ExternalMetricSpec`, `ExternalMetricVariableSpec`,
`ExternalTimeSeriesAnalysisSpec`, `ExternalMetricResult`,
`ExternalMetricArtifact`, `ExternalMetricDiagnostic`, and
`ExternalMetricError`.

The prototype accepts `ExternalBridgedDatasetArtifact` or bridged long
DataFrames. It computes `final_value`, `min_value`, `max_value`,
`time_of_min`, `time_of_max`, `range`, `mean_value`, and
`auc_trapezoidal` per case and variable. It preserves value units, applies a
deterministic AUC unit string policy, validates finite/non-decreasing time, and
handles non-finite values through an explicit missing-data policy. It does not
call external runtimes, import PyFMI, use internal scenario results, run
PK-specific metrics, update notebooks, or integrate with `.experimentspec`.

## Phase 22B Tutorial Notebook Note

Phase 22B rebuilt the OpenModelica/FMU tutorial material as new notebooks under
`experiments/tutorial/`:

- `external_openmodelica_fmu_control_tutorial.ipynb`;
- `external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The first notebook demonstrates the low-level external control path:

```text
config
  -> OMSessionController
  -> optional OpenModelica load/check/export
  -> FMU XML metadata
  -> optional FMPyRuntimeBackend simulation
```

The second notebook demonstrates the standalone external workflow:

```text
ExternalCaseSpec / ExternalBatchSpec / external study and population builders
  -> ExternalSimulationOutcome / ExternalBatchResult
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports reload/validation
```

Both notebooks use stable external APIs and guarded optional runtime cells. The
workflow notebook uses deterministic synthetic external outcomes for the main
path so it remains executable without a real FMU, FMPy, OpenModelica,
OMPython, PyFMI, or `CybSim/` contents. No production code, scenario runner,
`.experimentspec` integration, PyFMI backend, legacy notebook compatibility
shim, or `CybSim/` change was introduced.

## Phase 22C Tutorial Extension Note

Phase 22C extended the Phase 22B tutorial notebooks without adding production
code.

`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` now
separates two runtime paths:

```text
Direct OpenModelica path:
  CybSim/package.mo
    -> OMSessionController.send("simulate(...)")
    -> OMSessionController.send("val(...)")
    -> central.c[lvchems.MD] trajectory plot

FMU path:
  core/models_mo/models/fmu/Ryu2022/*.fmu
    -> FMPyRuntimeBackend
    -> FMUSimulationResult
    -> ExternalSimulationOutcome
    -> dataset bridge / metrics / trajectory plot
```

At Phase 22C, direct OpenModelica simulation was still notebook-local through
`OMSessionController.send(...)`; no `simulate_model(...)`, `evaluate_variable`
wrapper, scenario engine, or OpenModelica result abstraction was added. This
historical state is superseded by Phase 22E/22F: `core.models_mo.om_runtime`
now provides the direct OM runtime API, and the tutorial uses that API as its
primary direct OM path. The low-level `send(...)` examples remain only for
diagnostic/control use.

The FMU folder audit found the current default recursive FMU search root is
`core/models_mo/models`, while the default FMU export/output root is
`core/models_mo/models/fmu`. Bundled/local FMU families should live below:

```text
core/models_mo/models/fmu/<model_or_family_id>/
```

The Ryu2022 artifact is located at
`core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`.
It is discovered by the existing recursive search helpers and inspected as an
FMI 2.0 Model Exchange FMU. No FMU files were moved and no config defaults were
changed.

`experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`
now adds small matplotlib plots from the bridged long table for the synthetic
`OBS` and `SENSOR` trajectories by external `ID`. These plots consume only the
external dataset bridge output, not raw backend objects or internal scenario
results.

## Phase 22D Direct OpenModelica Runtime Design Note

Phase 22D added `doc/pyxcybsim_direct_openmodelica_runtime_design.md` as an
audit and design document for a future direct OpenModelica runtime path. It
does not add production code.

The design keeps the direct OpenModelica path parallel to the FMU path:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

The future direct OM runner should be explicit, likely `run_om_external(...)`
and later `run_om_external_case(...)`, rather than hidden dispatch inside
`run_fmu_external(...)` or `run_fmu_external_case(...)`. The audit confirms
that `OMSessionController.send(...)` is already sufficient as the low-level
mockable control primitive, but a robust runtime needs typed requests,
diagnostics, controlled working directories, explicit output-variable requests,
unit provenance, and pure normalization into `ExternalSimulationOutcome`.

Recommended future contracts include `OMVariableRequest`,
`OMSimulationRequest`, `OMSimulationResult`, `OMSimulationDiagnostic`,
`OMRuntimeCapabilities`, `OMDirectRuntimeBackend`, and `OMRuntimeError`.
Phase 22H normalizes unit provenance toward `request`,
`openmodelica_metadata`, `result_file_metadata`, `modelica_si_fallback`, and
`unknown`, with compatibility for older request names. Unit conversion remains
the responsibility of `external_dataset_bridge`, not the direct OM runtime.

No scenario runner, `.experimentspec` integration, PyFMI backend, notebook
compatibility shim, FMU API change, or `CybSim/` change was introduced.

## Phase 22E Direct OpenModelica Runtime Prototype Note

Phase 22E added `core.models_mo.om_runtime`, a minimal direct OpenModelica
runtime path parallel to the FMU/FMPy path.

Implemented flow:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge / external_timeseries_metrics / external_exports
```

The backend uses `OMSessionController.send(...)` for controlled
OpenModelica commands. It can load CybSim, check class existence, run
`simulate(...)`, and extract requested variable trajectories with repeated
`val(variable, time)` calls. It is mockable through injected controllers and
does not create a real OMPython session until a real backend run is invoked.

The prototype supports explicit user-declared variable units, explicit
Modelica/SI default fallback, and per-variable `unit_source` provenance. It
does not infer units from variable names and does not perform unit conversion;
conversion remains in `external_dataset_bridge`.

Parameter and start-value overrides are encoded only for conservative scalar
values through OpenModelica `-override` simulation flags. Complex values are
rejected with `OMRuntimeError`.

`run_om_external_case(...)` is an explicit OM-request-based helper. It does not
consume the FMU-specific `ExternalCaseSpec` and does not alter the stable FMU
runner APIs.

## Phase 22F Direct OM Tutorial Migration and Gated Smoke Note

Phase 22F migrated
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` so the
primary direct OpenModelica execution workflow uses the `core.models_mo`
`om_runtime` API instead of notebook-local `simulate(...)` and `val(...)`
commands.

The tutorial now presents the direct OM API path as:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> matplotlib plot
```

The inspected `run_om_external(...)` contract returns an
`ExternalSimulationOutcome` directly, so the notebook does not call
`om_result_to_external_outcome(...)` a second time. The lower-level explicit
conversion path remains documented as:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Manual `OMSessionController.send(...)` remains only in the short
OpenModelica diagnostic/control section.

The real CybSim smoke targets:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

and requests:

```text
central.c[lvchems.MD] -> central_concentration
```

It skips cleanly if OMPython, OpenModelica, `CybSim/package.mo`, the target
class, simulation execution, or requested variable extraction is unavailable.
If the real smoke is skipped, the downstream bridge/metrics/plot section uses
an explicitly labelled synthetic `ExternalSimulationOutcome`, keeping the
book-friendly workflow executable.

Unit policy for `central.c[lvchems.MD]` remains conservative: Phase 22F does
not infer units from the variable name and does not add OpenModelica unit
metadata querying. The tutorial request uses `unit=None` and
`unit_source="unknown"` while preserving/exposing `unit_source` provenance when
available. Unit conversion remains in `external_dataset_bridge`.

The Ryu2022 FMU section remains a separate FMU/FMPy path:

```text
CybSim-derived Ryu2022 FMU
  -> FMU/FMPy runtime
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> dataset bridge
  -> metrics
  -> plot
```

Phase 22G designed direct OM metadata/result extraction, Phase 22H implemented
the conservative metadata/provenance prototype, and Phase 22I designed direct
OM execution options, input trajectories, and batch execution without
implementing runtime features.

Remaining direct OM implementation debt is still tracked separately:

- result-file parsing and making result-file parsing primary remain deferred;
- richer simulation options remain deferred until a safe allowlisted option
  policy is prototyped;
- input trajectories/external inputs remain deferred because they may require
  Modelica-specific tables, `CombiTimeTable`, external files, wrapper models,
  redeclarations, or model changes;
- direct OM batch execution, `ExternalBatchSpec` relationship,
  `ExternalExecutionPolicy` reuse/non-reuse, failure handling, per-case working
  directories, result-file collision policy, timeout policy, and parallel
  execution safety remain future prototype work.

## Phase 22G Direct OM Metadata and Result Extraction Design Note

Phase 22G added
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.
It is a design-only phase and did not change production runtime code.

The design identifies the current direct OM limitations:

- values are extracted with repeated `val(...)` calls;
- unit/displayUnit/quantity/comment/causality/variability metadata are not
  reliably queried yet;
- result files are recorded as paths but not parsed;
- result-file lifecycle must handle Windows locks such as
  `PermissionError [WinError 32] ... *_res.mat`;
- direct OM batch execution and input trajectories remain out of scope.

The recommended Phase 22H path is conservative: keep `val(...)` as the default
extraction route, add metadata/provenance normalization and cleanup diagnostics
behind private helpers, and treat result-file parsing as secondary unless a
dependency-safe parser path proves robust. Direct OM and FMU/FMPy execution
remain separate public paths.

## Phase 22H Direct OM Metadata and Result Extraction Prototype Note

Phase 22H implemented the accepted conservative subset of the Phase 22G design.

Implemented:

- `core.models_mo._om_metadata`, a private helper for normalized unit-source
  provenance and optional fake-testable OpenModelica metadata queries;
- `core.models_mo._om_result_files`, a private helper for result-file path,
  format, source, ownership, and cleanup provenance;
- optional `query_variable_metadata` support on direct OM requests and the
  `run_om_external(...)` convenience path;
- normalized new unit-source provenance values:
  `request`, `openmodelica_metadata`, `result_file_metadata`,
  `modelica_si_fallback`, and `unknown`;
- compatibility for legacy request values such as `user`, `openmodelica`, and
  `modelica_si_default`;
- non-fatal cleanup diagnostics for runtime-owned temporary directories,
  including Windows result-file locks reported as
  `PermissionError [WinError 32]`;
- fake tests covering request units, missing metadata, metadata query failure,
  metadata conflict, result-file provenance, cleanup diagnostics, and unchanged
  downstream bridge/metrics behavior.

The primary direct OM extraction path remains OpenModelica `val(...)`.
Result-file parsing remains deferred and secondary. Phase 22H does not add
richer simulation options, input trajectories, direct OM batch execution,
parallel execution, `ExternalBatchSpec` integration, `.experimentspec`
integration, PyFMI support, or changes under `CybSim/`.

## Phase 22I Direct OM Execution Options, Inputs, and Batch Design Note

Phase 22I added
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It is a design-only phase and does not change production runtime behavior.

The design keeps direct OM execution single-run oriented after Phase 22H:
`OMSimulationRequest` and `run_om_external(...)` remain the explicit direct OM
API, values continue to come from `val(...)`, and result-file parsing remains
secondary/deferred. Future richer simulation options should be explicit,
allowlisted, provenance-recorded fields rather than arbitrary OpenModelica
command strings. Direct OM input trajectories remain Modelica-specific design
work because they may require `CombiTimeTable`, external table files, wrapper
models, redeclarations, or model changes.

Phase 22I recommends continuing directly to Phase 23, with guardrails: Phase 23
must remain backend-neutral and must not require direct OM batch execution,
direct OM input trajectories, parallel OM execution, `.experimentspec`
execution, or conversion into internal `core.scenarios` runtime objects.

## Phase 23 External Stochastic Population Design Note

Phase 23 added `doc/pyxcybsim_external_stochastic_population_design.md`. It is
a design-only phase and does not change production runtime or population code.

The design keeps stochastic population support backend-neutral. It defines a
future materialization-first path for random variables, deterministic
covariates, parameter/start override rules, stable subject IDs, seed
provenance, subject/case tables, and fake/request-level backend mappings.
Execution remains separate from materialization.

The mandatory Phase 23 roadmap decision is to continue directly to Phase 24:
External Stochastic Population Prototype. Direct OM sequential batch execution,
direct OM input trajectories, direct OM parallel execution, PKNCA/NONMEM
export, and `.experimentspec` integration remain non-blocking debt and should
not be required by the Phase 24 prototype.

## Phase 24 External Stochastic Population Prototype Note

Phase 24 implemented the conservative materialization-first stochastic
population prototype in `core.models_mo.external_stochastic_population`.

Implemented:

- backend-neutral stochastic population dataclasses;
- `fixed`, `normal`, `lognormal`, `uniform`, and `categorical` random
  variables;
- deterministic covariate materialization;
- fixed, direct, multiplicative, and affine parameter/start-value rules;
- stable subject IDs and case IDs;
- reproducible SHA-256-derived per-subject/per-variable streams;
- materialization records carrying population, subject, case, seed,
  covariate, random-variable, parameter, start-value, metadata, and provenance
  fields;
- request-level mapping helpers for FMU-shaped `ExternalCaseSpec` and single
  direct OM `OMSimulationRequest`.

The Phase 24 prototype does not execute simulations, add direct OM batch
execution, add direct OM input trajectories, add parallel OM execution,
implement PKNCA/NONMEM export, integrate `.experimentspec`, import
`core.scenarios`, add PyFMI support, or change `CybSim/`.

The mandatory Phase 24 roadmap decision is to continue to Phase 25: External
PKNCA/NONMEM Export Design. Direct OM execution debt remains non-blocking for
that export-design phase.

## Phase 25 External PKNCA/NONMEM Export Design Note

Phase 25 designed table-only external PKNCA/NONMEM export support in
`doc/pyxcybsim_external_pknca_nonmem_export_design.md`.

The design recommends that Phase 26 consume bridged external long tables plus
explicit observation-variable mappings, explicit dose/event sources, optional
Phase 24 stochastic population materialization metadata, and conservative unit
policies. It proposes PKNCA concentration/dose table artifacts and
NONMEM-compatible event/observation datasets with CSV/JSON/manifest outputs
through the existing external export style.

The design does not add export implementation, R/PKNCA execution, NONMEM
execution, NONMEM control streams, direct OM batch execution, direct OM input
trajectories, real stochastic execution, `.experimentspec` integration,
`core.scenarios` coupling, PyFMI support, or direct CybSim edits.

The mandatory Phase 25 roadmap decision is to continue to Phase 26 — External
PKNCA/NONMEM Export Prototype. Remaining direct OM execution debt and real
stochastic execution debt are non-blocking for table-only export artifacts.

## Phase 26 External PKNCA/NONMEM Export Prototype Note

Phase 26 implemented the table-only external PKNCA/NONMEM export prototype in
`core.models_mo.external_pk_exports`.

Implemented:

- `ExternalObservationMapping`;
- `ExternalDoseTableSpec`;
- `ExternalPKNCAExportSpec`;
- `ExternalNONMEMExportSpec`;
- `ExternalPKNCAExportArtifact`;
- `ExternalNONMEMExportArtifact`;
- `ExternalPKExportDiagnostic`;
- `ExternalPKExportError`;
- `build_external_pknca_tables(...)`;
- `build_external_nonmem_dataset(...)`;
- `write_external_pknca_export(...)`;
- `write_external_nonmem_export(...)`;
- `external_pk_export_paths(...)`.

The prototype consumes bridged external long tables and explicit dose tables.
It generates PKNCA-compatible concentration/dose tables and NONMEM-compatible
event/observation datasets. It preserves selected population/covariate
metadata, keeps dose/event inputs explicit, preserves units without broad unit
conversion, requires or diagnoses CMT mappings according to the export spec,
and writes deterministic CSV/JSON/manifest artifacts.

The prototype does not call R/PKNCA, does not call NONMEM, does not generate
NONMEM control streams, does not parse NONMEM results, does not implement
direct OM batch execution or input trajectories, does not integrate
`.experimentspec`, does not import `core.scenarios`, does not add PyFMI
support, and does not change `CybSim/`.

The mandatory Phase 26 roadmap decision is to continue to Phase 27 — External
`.experimentspec` Integration Design. Remaining direct OM execution debt, real
stochastic execution, R/PKNCA execution, NONMEM execution/control streams, and
export hardening are non-blocking for that design phase.

## Phase 27 External .experimentspec Integration Design Note

Phase 27 designed external `.experimentspec` integration in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

The design keeps external execution explicit and separate from the current
internal `.experimentspec` scenario path. The current `.experimentspec`
implementation remains `VERSION: 1.0`, internal-engine oriented, and rejects
`engine = modelica` as a reserved future extension. Phase 27 recommends a
version-gated external branch, preferably `VERSION: 1.1`, with explicit blocks
such as:

- `EXTERNAL_MODEL`;
- `EXTERNAL_RUNTIME`;
- `EXTERNAL_VARIABLES`;
- `EXTERNAL_POPULATION`;
- `EXTERNAL_DATASETS`;
- `EXTERNAL_METRICS`;
- `EXTERNAL_EXPORTS`;
- `EXTERNAL_DOSE_SOURCES`, when dose/event sources need a separate block.

The proposed future IR should lower to external contracts such as
`FMUSimulationRequest`, `OMSimulationRequest`,
`ExternalStochasticPopulationSpec`, external dataset/metric descriptors,
`ExternalPKNCAExportSpec`, and `ExternalNONMEMExportSpec`. It should not lower
external declarations into internal `StudyPlan`, `SimResult`, `ResultCase`,
`FailedCase`, or `RunOutcome` objects.

Phase 27 did not modify parser, IR, validator, lowering, execution, notebooks,
runtime code, or tests. It did not add direct OM batch execution, direct OM
input trajectories, real stochastic execution, R/PKNCA execution, NONMEM
execution/control streams/result parsing, `.experimentspec` implementation, or
PyFMI support.

The mandatory Phase 27 roadmap decision is to continue to Phase 28 — External
`.experimentspec` Parser/IR/Validation Prototype. Blocking debt before Phase 28
is none. Remaining direct OM execution debt, real stochastic execution,
R/PKNCA/NONMEM execution, export hardening, and external execution remain
non-blocking for parser/IR/static validation.

## Phase 28 External .experimentspec Parser/IR/Validation Prototype Note

Phase 28 implemented the first conservative external `.experimentspec`
parser/IR/validation prototype in `core.scenarios.experiment_specs`.

Implemented public declaration names:

- `ExternalBackendKind`;
- `ExternalModelRefDecl`;
- `ExternalRuntimeDecl`;
- `ExternalVariableDecl`;
- `ExternalDoseSourceDecl`;
- `ExternalPKExportDecl`;
- `ExternalExperimentDecl`.

Implemented parser subset:

- `VERSION: 1.1` external branch gate;
- `EXTERNAL_MODEL`;
- `EXTERNAL_RUNTIME`;
- `EXTERNAL_VARIABLES`;
- `EXTERNAL_DOSE_SOURCES`;
- `EXTERNAL_EXPORTS`.

The parser preserves requested variable order, aliases, roles, required flags,
units, unit-source strings, parameter overrides, start-value overrides,
selected backend options, explicit dose-source declarations, and table-only
PKNCA/NONMEM export declarations.

Implemented validation:

- external declarations require `VERSION: 1.1`;
- external blocks in V1.0 are rejected;
- unknown backend values are rejected;
- FMU declarations require `fmu_path`;
- direct OM/OpenModelica declarations require `model_class`;
- requested variables are required and aliases must be unique;
- variable roles and `unit_source` values are allowlisted;
- runtime time settings are checked for simple coherence;
- unsupported direct OM input-trajectory/batch/parallel backend options are
  rejected;
- PKNCA/NONMEM exports require explicit observation mappings;
- NONMEM exports with `require_cmt = true` require explicit `cmt`;
- export dose-source references must point at declared external dose sources.

Phase 28 did not add external execution or inert external lowering descriptors.
It added a defensive `lower_experiment_spec(...)` guard so external specs cannot
enter the internal lowering/model-binding path accidentally.

Phase 28 did not implement direct OM batch execution, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
support, or internal scenario runtime-object conversion.

The mandatory Phase 28 roadmap decision is to continue to Phase 29 — External
`.experimentspec` Execution Prototype. Blocking debt before Phase 29 is none
for a conservative single-run explicit external execution prototype. Remaining
direct OM batch/input/parallel debt, real stochastic execution, R/PKNCA/NONMEM
execution, and export hardening remain non-blocking.

## Phase 29 External .experimentspec Execution Prototype Note

Phase 29 adds an explicit external `.experimentspec` execution prototype in
`core.scenarios.experiment_specs.external_execution`.

New public entry points:

- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

New prepared/result contracts:

- `LoweredExternalExperiment`;
- `LoweredExternalModelSpec`;
- `LoweredExternalRuntimeSpec`;
- `LoweredExternalVariableSpec`;
- `LoweredExternalDoseSourceSpec`;
- `LoweredExternalPKExportSpec`;
- `ExternalExperimentRunResult`;
- `ExternalExperimentDiagnostic`;
- `ExperimentSpecExternalExecutionError`.

The prototype is intentionally single-run only. FMU declarations map to the
existing external FMU runner (`run_fmu_external(...)`) or to an injected fake
runner in tests. Direct OM declarations map to `OMSimulationRequest` and
`run_om_external(...)` or to an injected fake runner in tests.

Variable declarations preserve source names, aliases, required flags, roles,
units, and `unit_source` provenance. A default external dataset bridge artifact
can be built from the `ExternalSimulationOutcome`, and table-only PKNCA/NONMEM
exports can be constructed when the `.experimentspec` declares an explicit
export and the caller supplies the referenced dose table.

The internal `lower_experiment_spec(...)` guard remains active. External specs
do not enter internal model binding, internal lowering, `run_study`,
`run_plan`, `run_cases`, `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`,
or `RunOutcome`.

Phase 29 does not implement direct OM batch execution, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
support, or direct CybSim edits.

The mandatory Phase 29 roadmap decision is to continue to Phase 30 — Tutorial
Refresh and External `.experimentspec` Example. Blocking debt before Phase 30
is none for a tutorial/example based on the explicit single-run path. Direct
OM batch/input/parallel debt, real stochastic execution, R/NONMEM runtime work,
and broader export hardening remain non-blocking.

## Phase 30 Tutorial Refresh and External .experimentspec Example Note

Phase 30 adds a minimal fake-first tutorial/example for the external
`VERSION: 1.1` declarative path:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

The example uses the existing public Phase 29 entry points:

- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

The tutorial spec declares `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
`EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, and `EXTERNAL_EXPORTS`. The
script parses and validates the file, prepares/lowers it through the explicit
external path, runs it with an injected deterministic fake FMU runner, builds
the default external bridge artifact, and constructs an in-memory table-only
PKNCA concentration/dose artifact from an explicit dose table.

This is tutorial/status material only. Phase 30 does not add production PyFMI
support, direct OM batch execution, direct OM input trajectories, direct OM
parallel execution, real stochastic execution, R/PKNCA execution, NONMEM
execution/control streams/result parsing, or conversion into internal
scenario runtime objects.

The mandatory Phase 30 roadmap decision is to insert Phase 30A — Direct OM
Sequential Options/Case/Batch Prototype before Phase 31 book documentation
integration. Blocking debt before Phase 30A is none for a fake-tested direct OM
case/options/batch prototype. Direct OM input trajectories, direct OM parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution, and
broader export/orchestration hardening remain non-blocking.

## Phase 30A Direct OM Sequential Options/Case/Batch Prototype Note

Phase 30A adds a direct OpenModelica external case and sequential batch layer
in `core.models_mo.om_external_runner`.

New public module-level contracts:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `OMExternalRunnerError`;
- `OMExternalBackendOptionError`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`.

The prototype is external-layer only. It maps direct OM cases into
`OMSimulationRequest`, executes cases sequentially through an injected runner
or `run_om_external(...)`, preserves `ExternalSimulationOutcome` as the shared
downstream result contract, and never converts direct OM outcomes into
internal scenario runtime objects.

Implemented policy:

- direct OM cases use `modelica_class`, requested `OMVariableRequest` values,
  scalar parameter overrides, scalar start-value overrides, explicit time grid,
  optional working directory, deterministic result-file stem, metadata, and
  provenance;
- accepted safe `backend_options` are `load_cybsim`,
  `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported options are rejected explicitly rather than passed to
  OpenModelica command strings;
- per-case working directories are deterministic when a caller-owned batch root
  is supplied, and caller-owned directories are preserved;
- sequential batch execution preserves order, supports fail-fast or
  continue-on-error behavior, collects partial successes, and records
  structured failures/diagnostics;
- cleanup warnings from `om_runtime`, including Windows file-lock style
  failures, remain diagnostics and do not turn successful outcomes into failed
  cases.

Phase 30A adds `tests/test_om_external_runner.py` with the standard `sandbox`
marker. The tests use fake runners and do not require real OpenModelica,
OMPython, CybSim resources, FMU execution, notebooks, R/PKNCA, NONMEM, or
PyFMI.

Phase 30A does not implement direct OM input trajectories, external input
tables, `CombiTimeTable` workflows, direct OM parallel execution,
`.experimentspec` parser/IR expansion, `.experimentspec` batch execution,
real stochastic execution, R/PKNCA execution, NONMEM execution/control
streams/result parsing, PyFMI support, or direct CybSim edits.

The mandatory Phase 30A roadmap decision is to continue to Phase 31 — Book
Documentation Integration. Blocking debt before Phase 31 is none. Remaining
input-trajectory, external-table, parallel direct OM, real-backend smoke,
stochastic execution, R/PKNCA, NONMEM, and broader export/orchestration debt is
tracked as non-blocking.

## Phase 31 Book Documentation Integration Note

Phase 31 adds book/user-facing documentation sources and does not change the
public runtime API.

New current documentation:

- `doc/pyxcybsim_external_layer_book_integration.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`.

The book integration document is the current synthesis source for external
architecture, FMU/FMPy execution, direct OpenModelica single-run and sequential
batch support, external dataset bridge/metrics/exports, stochastic population
materialization, table-only PKNCA/NONMEM exports, external `.experimentspec`
`VERSION: 1.1`, and the fake-first tutorial workflow.

The future debt document is the current debt register for direct OM input
trajectories, external input tables, `CombiTimeTable` workflows, direct OM
parallel execution, real-session timeout hardening, real stochastic execution,
R/PKNCA execution, NONMEM execution/control/result parsing, export hardening,
optional real backend smoke coverage, broader orchestration, and future
external `.experimentspec` expansion.

Phase 31 does not add runtime/parser/IR/execution changes, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
production support, new `.experimentspec` features, or internal scenario
runtime-object conversion.

The mandatory Phase 31 roadmap decision is to continue to Phase 32 — Final
External Layer Audit and Cleanup. Blocking debt before Phase 32 is none.
Remaining future-version debt is tracked as non-blocking in
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

## Phase 32 Final External Layer Audit and Cleanup Note

Phase 32 adds the final handoff/status report:

- `doc/pyxcybsim_external_layer_final_handoff_report.md`.

No public runtime API changes were made in Phase 32.

Confirmed current public surfaces:

- package-level external modules exported from `core.models_mo.__init__`,
  including `om_external_runner`;
- explicit external `.experimentspec` declarations and entry points exported
  from `core.scenarios.experiment_specs.__init__`;
- direct OM sequential case/options/batch contracts remain in
  `core.models_mo.om_external_runner`;
- external `.experimentspec` execution remains in
  `core.scenarios.experiment_specs.external_execution`.

Phase 32 confirms that external execution remains external. External outcomes
are not converted into internal scenario runtime objects, and external
`.experimentspec` execution does not route through internal `run_study`,
`run_plan`, or `run_cases`.

The current Phases 22F-32 external-layer development cycle is closed. Future
work should start from
`doc/pyxcybsim_external_layer_future_technical_debt.md` and
`doc/pyxcybsim_external_layer_final_handoff_report.md`.
