# PyxCybSim External Model API Status

Phase 12 documentation and stability review for the CybSim/OpenModelica access
roadmap.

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
- a script tutorial for the external FMU round trip.

It is not a PyxCybSim scenario engine. It is not wired into `core.scenarios`,
`run_cases`, `run_plan`, `run_study`, `StudyPlan`, or `.experimentspec`.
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
| `core.models_mo.external_exports` | Pure export/reload helpers for external outcome artifacts | None beyond pandas and optional Parquet writer/reader | Intended-public artifact helpers |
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
- `.experimentspec` support or new `engine = modelica`, `engine = fmu`, or
  `engine = external`;
- conversion to `ResultCase`, `FailedCase`, `RunOutcome`, or `SimResult`;
- `core.scenarios.datasets` integration;
- PKNCA/NONMEM export or import;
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
- OpenModelica direct simulation remains unimplemented. The current OMPython
  layer is a source/control layer, not a simulation engine.

## Recommended Next Phases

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
11. Phase 23: book documentation integration.
12. Phase 24: final audit and cleanup.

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

Direct OpenModelica simulation remains notebook-local through
`OMSessionController.send(...)`; no `simulate_model(...)`, `evaluate_variable`
wrapper, scenario engine, or OpenModelica result abstraction was added. The
notebook guards OMPython, OpenModelica, `CybSim/package.mo`, class existence,
simulation success, and variable extraction before plotting.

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
`OMRuntimeCapabilities`, `OMDirectRuntimeBackend`, and `OMRuntimeError`. Units
should follow the explicit precedence `openmodelica > user >
modelica_si_default > unknown`, with `unit_source` provenance preserved per
variable. Unit conversion remains the responsibility of
`external_dataset_bridge`, not the direct OM runtime.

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
