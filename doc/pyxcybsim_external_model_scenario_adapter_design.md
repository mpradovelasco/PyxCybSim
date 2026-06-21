# PyxCybSim External Model Scenario Adapter Design

Phase 4 design note for CybSim/OpenModelica access.

> Phase 13 boundary update: this document records the earlier adapter design,
> but the active roadmap now treats external Modelica/FMU/CybSim workflows as
> first-class standalone external workflows under `core.models_mo` by default.
> External outcomes should not be converted to internal `SimResult`,
> `ResultCase`, `FailedCase`, `RunOutcome`, `StudyPlan`, or `.experimentspec`
> semantics unless a later explicit bridge is designed and approved. See
> `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`.
>
> Phase 18 update: the approved next bridge is a dataset/table bridge only,
> documented in `doc/pyxcybsim_external_dataset_bridge_design.md`. It maps
> external outcomes and external batch results to explicit time-series tables;
> it does not convert external runs into internal scenario execution objects.

## Scope

This document designs the adapter boundary between external Modelica/FMU
runtime results and PyxCybSim scenario-style outcomes. It does not implement
scenario execution, `.experimentspec` support, a new `SimulationManager`, PyFMI,
multi-FMU co-simulation, or notebook compatibility.

The design builds on:

- Phase 1: `core.models_mo.config` path policy, FMU discovery, XML-only inspection,
  and import safety.
- Phase 2: `core.models_mo.om_session` controlled OpenModelica access.
- Phase 3: `core.models_mo.fmu_runtime` backend-neutral FMU metadata/runtime
  contracts with FMPy as the first optional backend.
- Phase 3.x: PyFMI feasibility only; PyFMI remains a possible future backend,
  not a production dependency.

## Boundary

External Modelica/FMU execution should enter PyxCybSim through an explicit
adapter module, not through datasets, metrics, parsers, notebooks, or existing
Python model managers.

Recommended future module:

```text
core/models_mo/
  config.py              # paths and external library locations
  om_session.py          # OpenModelica control/session commands
  fmu_runtime.py         # backend-neutral FMU metadata/runtime contracts
  external_adapter.py    # future inert adapter contracts and normalization

core/scenarios/
  engines/
    external_model.py    # future runner/engine entrypoint, after approval
```

`core.models_mo` owns external model infrastructure and raw backend normalization.
`core.scenarios` should only receive PyxCybSim-owned request/result objects.
Datasets and metrics must consume normalized outcomes only.

## Text Flow

```text
FMU artifact path
  -> inspect_fmu_xml / FMPyRuntimeBackend.inspect_metadata
  -> FMUModelMetadata
  -> ExternalModelRef + ExternalVariableRef selection
  -> ExternalSimulationSpec
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> ResultCase / FailedCase later
  -> datasets/metrics later
```

Future direct OpenModelica execution should use the same output side:

```text
ExternalSimulationSpec
  -> OMPython/OpenModelica executor
  -> backend-owned raw result
  -> ExternalSimulationOutcome
  -> ResultCase / FailedCase later
```

## Proposed Contracts

These are proposed for Phase 5. They should remain small, immutable, and
backend-neutral.

### `ExternalModelRef`

Identifies one external model artifact or class without interpreting its
scientific meaning.

Fields:

- `kind`: `"fmu"` or `"modelica_class"`.
- `name`: model display/class name.
- `artifact_path`: optional FMU path.
- `modelica_class`: optional Modelica class path.
- `metadata`: optional `FMUModelMetadata` or future OpenModelica metadata.
- `provenance`: mapping with artifact path, export command, backend, timestamps,
  and source identifiers when available.

### `ExternalVariableRef`

Names one external variable after metadata inspection.

Fields:

- `name`: backend/model variable name.
- `role`: `"state"`, `"output"`, `"parameter"`, `"input"`, `"local"`, or `"unknown"`.
- `unit`: textual unit if available.
- `value_reference`: FMI value reference if available.
- `description`: backend description if available.
- `source_backend`: `"xml"`, `"fmpy"`, `"openmodelica"`, etc.
- `required`: whether a requested output must be present before execution.

### `ExternalSimulationSpec`

Minimal request shape before lowering to `FMUSimulationRequest` or another
backend-specific request.

Fields:

- `model`: `ExternalModelRef`.
- `time`: ordered output grid or `start_time`, `stop_time`, `output_interval`.
- `parameters`: mapping from external variable name to value.
- `initial_values`: mapping from external state/variable name to value.
- `inputs`: input trajectories or backend-supported input declarations.
- `requested_outputs`: tuple of `ExternalVariableRef` or names.
- `backend`: `"fmpy"` initially; future values may include `"openmodelica"` or
  `"pyfmi"` after separate approval.
- `backend_options`: explicit mapping.
- `case_metadata`: scenario case metadata to preserve through the run.

### `ExternalSimulationOutcome`

Normalized successful or failed external execution result.

Fields:

- `spec`: `ExternalSimulationSpec`.
- `t`: normalized 1D time vector.
- `values`: mapping from variable name to 1D values aligned with `t`.
- `variables`: tuple of `ExternalVariableRef` with resolved roles/units.
- `units`: mapping from variable name to textual unit or `None`.
- `backend_name`: backend that executed the model.
- `metadata`: model metadata, e.g. `FMUModelMetadata`.
- `diagnostics`: structured diagnostics from runtime and adapter.
- `provenance`: artifact/backend/export/runtime provenance.
- `success`: boolean.

For compatibility with current dataset helpers, the outcome should expose `t`.
It should not pretend that external variables are Python-model state matrix `A`
unless a future adapter explicitly builds a state-like view.

### `ExternalResultAdapter`

Pure conversion object/function from backend result contracts to
`ExternalSimulationOutcome`.

Initial adapters:

- `from_fmu_result(result: FMUSimulationResult, spec: ExternalSimulationSpec)`.
- Later, `from_openmodelica_result(...)` once a direct OpenModelica execution
  result contract exists.

The adapter consumes PyxCybSim-owned contracts only, not raw FMPy, raw PyFMI, or
raw OMPython objects.

## Mapping Table

| FMU runtime concept | External adapter concept | PyxCybSim scenario concept later |
|---|---|---|
| `FMUSimulationRequest.fmu_path` | `ExternalModelRef.artifact_path` | Case/model provenance |
| `FMUModelMetadata.model_name` | `ExternalModelRef.name` | Model label only |
| `FMUVariableMetadata.name` | `ExternalVariableRef.name` | Dataset extractor reference |
| `causality=input` | `ExternalVariableRef.role=input` | Future input binding target |
| `causality=parameter` | `ExternalVariableRef.role=parameter` | Future parameter override target |
| `causality=output` | `ExternalVariableRef.role=output` | Declared output variable |
| `variability=continuous` with local/output | possible state/output role | Requires explicit user selection |
| `FMUSimulationResult.time` | `ExternalSimulationOutcome.t` | Dataset TIME column |
| `FMUSimulationResult.variables` | `ExternalSimulationOutcome.values` | Dataset VALUE via extractors |
| `FMUDiagnostic` | adapter diagnostics | `FailedCase.error_msg` or result diagnostics |
| backend provenance | outcome provenance | Dataset metadata/trace columns later |

## Units

FMU units are partial metadata, not a complete PyxCybSim unit context.

Rules:

- Preserve textual FMU units exactly in `ExternalVariableRef.unit`.
- Do not infer dimensions from missing units.
- Do not convert values unless a caller supplies an explicit target unit and a
  validated conversion path.
- Missing units remain `None` and should be visible in datasets if unit columns
  are requested.
- Unit mismatches should fail during adapter/dataset extraction, not during
  metadata inspection.

## Requested Outputs

Requested outputs should be resolved before execution:

1. Inspect metadata.
2. Match requested variable names exactly.
3. Validate role when the user requires a role, e.g. output-only.
4. Reject missing required variables.
5. Allow optional variables to produce warnings and absent result columns.

No adapter should parse Modelica source to infer observables. For FMUs, variable
metadata comes from `modelDescription.xml` or backend metadata.

## Diagnostics and Failures

Backend diagnostics must be preserved, not flattened away.

Future runner mapping:

- Adapter construction/validation error before execution:
  `FailedCase(error_type="ExternalAdapterValidationError", ...)`.
- Backend runtime exception:
  `FailedCase(error_type=<backend exception type>, error_msg=<message + diagnostics>)`.
- Backend returned structured failure result:
  `ResultCase` only if `success=True`; otherwise `FailedCase`.

The adapter may keep successful-run warnings in `ExternalSimulationOutcome.diagnostics`.

## Future Integration Points

No Phase 4 code should modify these modules. Phase 5 should target them
deliberately:

- `core.scenarios.runners`
  - Add an explicit external branch only after an external manager contract
    exists.
  - Preserve `ResultCase` / `FailedCase` ordering and fallback semantics.
- `core.scenarios.engines.external_model`
  - New future module for external case execution.
  - Should consume `ExternalSimulationSpec` and return
    `ExternalSimulationOutcome`.
- `core.scenarios.datasets`
  - Should consume external outcomes through extractors or a small adapter that
    exposes `t` and named variable access.
  - Must not import FMPy, PyFMI, OMPython, or OpenModelica.
- `core.scenarios.experiment_specs.ir`
  - Keep `ExperimentEngine` unchanged in Phase 4.
  - Future `engine="fmu"` / `"modelica"` should be a separate schema/version
    decision.
- `core.scenarios.experiment_specs.validator`
  - Continue rejecting reserved external engines until Phase 5+ explicitly
    introduces them.
- `core.scenarios.experiment_specs.lowering` and `execution`
  - Must not simulate during parse/validation/lowering.
  - Future lowering may create inert external execution plans only.

## Required Invariants

- Importing `core.models_mo` and `core.scenarios` must not require optional
  external runtimes.
- External runtime code consumes paths and typed PyxCybSim contracts, not
  notebook state.
- External FMU/Modelica artifacts are runtime artifacts, not scientific source
  of truth.
- Time vectors are 1D, finite, and non-decreasing; strict monotonicity is not
  guaranteed because FMU event handling may repeat times.
- Every variable series in an outcome has length equal to `len(t)`.
- Variable names remain backend/model names unless an explicit alias mapping is
  supplied.
- Units are explicit strings or `None`; no silent conversion.
- Provenance records artifact path, metadata source, backend name, and relevant
  backend version when available.
- Datasets and metrics never call FMPy, PyFMI, OMPython, or `omc`.
- `.experimentspec` parsing, validation, and lowering remain non-executing.

## Non-Goals

- No `engine = modelica`, `engine = fmu`, or `engine = external`.
- No external `SimulationManager` in Phase 4.
- No PyFMI backend or dependency.
- No multi-FMU co-simulation or master algorithm.
- No direct metrics/dataset calls into external backends.
- No notebook compatibility shims.
- No parsing of arbitrary Modelica source.
- No CybSim repository inspection.

## Phase 5 Staged Implementation Plan

1. Add inert adapter contracts in `core.models_mo.external_adapter`.
2. Add pure conversion from `FMUSimulationResult` to
   `ExternalSimulationOutcome`.
3. Add pure output-resolution helpers using `FMUModelMetadata`.
4. Add dataset extractor helpers that read `ExternalSimulationOutcome.values`
   without importing external runtimes.
5. Add a minimal external engine prototype under
   `core.scenarios.engines.external_model` that runs one already-built
   `ExternalSimulationSpec` through the FMPy backend.
6. Add runner integration only for explicit Python API calls, not
   `.experimentspec`.
7. Defer `.experimentspec` syntax and validation changes to a later schema
   phase.

## Recommended Phase 5 Pure Tests

- Import `core.models_mo.external_adapter` without FMPy, OMPython, PyFMI, or
  local FMU artifacts.
- Convert synthetic `FMUSimulationResult` into `ExternalSimulationOutcome`.
- Preserve variable order and units from `FMUModelMetadata`.
- Validate requested output success, optional missing output warning, and
  required missing output failure.
- Verify all value arrays align with the time vector.
- Verify diagnostics and provenance survive conversion.
- Verify dataset extractor helpers can create `VarSpec`-compatible extractors
  without importing FMPy.

## Recommended Phase 5 Gated Integration Tests

- FMPy local FMU artifact -> `FMUSimulationResult` ->
  `ExternalSimulationOutcome`.
- Optional Python API runner prototype returns `ResultCase` for success.
- Backend exception maps to `FailedCase` with diagnostics.
- Dataset long export consumes an external outcome through pure extractors.
- OpenModelica/OMPython export remains separately gated and not required for
  FMPy runtime execution.

## Risks and Open Decisions

- FMU metadata may not reliably distinguish true states from outputs/locals;
  user selection may be required.
- Input trajectory support differs across FMPy, future PyFMI, and direct
  OpenModelica execution.
- Current dataset helpers expect extractor functions and a result with `t`;
  this is compatible but needs careful public examples.
- Units in FMUs may be incomplete or textual; conversions require explicit
  policy.
- Failure mapping should avoid hiding backend diagnostics while still fitting
  `FailedCase`.
- `.experimentspec` support needs a separate schema decision: whether external
  models are model refs, artifacts, engines, or a new declaration family.

## Recommendation

Phase 5 should implement the inert adapter contracts and pure
`FMUSimulationResult -> ExternalSimulationOutcome` conversion first. Only after
that should a narrow Python API runner prototype be considered. Declarative
`.experimentspec` support should remain disabled until external outcome
semantics, output binding, and dataset extraction are stable.

## Phase 5 Implementation Note

Phase 5 added `core.models_mo.external_adapter` with inert external model
contracts and pure `FMUSimulationResult -> ExternalSimulationOutcome`
normalization. It intentionally does not add scenario execution, runner
integration, `.experimentspec` support, PyFMI, notebook compatibility shims, or
multi-FMU orchestration.

## Phase 6 Implementation Note

Phase 6 added `core.models_mo.external_runner` as a minimal Python API that
builds one `FMUSimulationRequest`, executes it through an injected backend or
the default FMPy runtime backend, and normalizes the result to
`ExternalSimulationOutcome`. It remains outside `core.scenarios` and does not
add `.experimentspec`, study, runner, PyFMI, or multi-FMU integration.

## Phase 7 Implementation Note

Phase 7 extended `core.models_mo.external_runner` with `ExternalCaseSpec`,
`external_case_to_fmu_request`, and `run_fmu_external_case` as an explicit
Python API for one external FMU case. The case runner preserves case labels,
metadata, overrides, requested outputs, diagnostics, and provenance while
delegating execution to the Phase 6 single-FMU runner. It remains outside
`core.scenarios` and does not add `.experimentspec`, study, runner, PyFMI, or
multi-FMU integration.

## Phase 8 Implementation Note

Phase 8 added `core.models_mo.external_datasets` with pure long- and wide-form
pandas extraction helpers for `ExternalSimulationOutcome`. The helpers preserve
time, variable order, units, roles, descriptions, case metadata, diagnostics,
and provenance when requested. They consume only PyxCybSim-owned external
outcome contracts and do not integrate with `core.scenarios.datasets`, study
execution, `.experimentspec`, PyFMI, notebooks, or external runtime backends.

## Phase 9 Implementation Note

Phase 9 added `core.models_mo.external_exports` with explicit CSV and optional
Parquet table export plus JSON sidecars for metadata, diagnostics, and a
deterministic manifest. The helpers export `ExternalSimulationOutcome` objects
or prebuilt external outcome DataFrames without simulating, calling optional
runtime backends, converting to internal scenario result types, or integrating
with `core.scenarios.datasets`, study execution, `.experimentspec`, PyFMI,
notebooks, or PKNCA/NONMEM export.

## Phase 10 Implementation Note

Phase 10 extended `core.models_mo.external_exports` with explicit reload
helpers for Phase 9 artifacts. Reload returns `ExternalLoadedExport`, preserving
the manifest, long/wide DataFrames, metadata, diagnostics, provenance, artifact
paths, warnings, and reconstruction notes. It intentionally does not silently
reconstruct `ExternalSimulationOutcome`, convert loaded exports to internal
scenario result types, or integrate with `core.scenarios.datasets`, study
execution, `.experimentspec`, PyFMI, notebooks, or PKNCA/NONMEM import.

## Phase 11 Implementation Note

Phase 11 added `experiments/tutorial/external_fmu_roundtrip_demo.py`, a
script-based tutorial for the explicit external FMU path:
`ExternalCaseSpec -> run_fmu_external_case -> ExternalSimulationOutcome ->
long/wide DataFrames -> export -> reload -> consistency checks`. The script
uses the stable Python APIs from Phases 7--10, writes generated artifacts under
`experiments/sim_output/external_fmu_roundtrip_demo`, and skips gracefully when
FMPy or a local FMU artifact is unavailable. It does not update notebooks,
preserve legacy notebook APIs, or integrate with `core.scenarios.datasets`,
study execution, `.experimentspec`, PyFMI, or PKNCA/NONMEM workflows.

## Phase 12 Documentation Note

Phase 12 added `doc/pyxcybsim_external_model_api_status.md` as the current API
status and stability review for the external model layer. It documents the
intended-public `core.models_mo` APIs, optional dependency boundaries, notebook
policy, PyFMI policy, non-goals, and technical debt before any future
`core.scenarios` or `.experimentspec` integration. No runtime feature,
scenario runner, notebook update, PyFMI backend, or CybSim repository change was
introduced in Phase 12.

## Phase 13 Boundary Note

Phase 13 added
`doc/pyxcybsim_external_model_standalone_workflow_roadmap.md` and reframed the
remaining roadmap around standalone external workflows. External Modelica, FMU,
and CybSim systems are treated as general external DAE/dynamic systems rather
than internal PK/PBPK/PD scenario results. Future external batch, study, and
population/ensemble APIs should live under `core.models_mo` unless a later
bridge is explicitly justified. No runtime feature, scenario conversion,
`.experimentspec` integration, PyFMI backend, notebook update, or CybSim
repository change was introduced in Phase 13.

## Phase 14 Implementation Note

Phase 14 added `run_external_batch` and external batch result contracts under
`core.models_mo.external_runner`. The batch runner is serial, deterministic,
and external-only: successful cases remain `ExternalSimulationOutcome` objects,
failed cases are `ExternalFailedCase` objects, and no internal
`core.scenarios` runner/result type or `.experimentspec` integration is used.

## Phase 15 Implementation Note

Phase 15 added `core.models_mo.external_study`, a pure external study/case
definition layer that constructs `ExternalCaseSpec` and `ExternalBatchSpec`
objects from external parameter sets, start-value sets, explicit case
definitions, and simple grids. It does not execute, import external runtimes,
reuse internal `StudyPlan`, add `.experimentspec`, or convert external outcomes
to internal scenario structures.

## Phase 16 Design Note

Phase 16 added `doc/pyxcybsim_external_population_ensemble_design.md` as a
design-only boundary for future external population and ensemble declarations.
The design keeps population concepts under the standalone `core.models_mo`
workflow and treats subjects, members, replicates, covariates, random variables,
and perturbations as neutral external-system descriptors. Future builders should
materialize explicit `ExternalCaseDefinition` or `ExternalCaseSpec` objects
before any execution path. No population engine, runtime call, internal
scenario conversion, `.experimentspec` integration, PyFMI backend, notebook
update, or CybSim repository change was introduced.

## Phase 17 Implementation Note

Phase 17 added `core.models_mo.external_population`, a pure prototype that
expands explicit external ensemble and population declarations to
`ExternalCaseDefinition`, `ExternalCaseSpec`, and `ExternalBatchSpec`. The
prototype uses `member` as the canonical neutral identity and reserves
`subject` for population-specific declarations. It supports deterministic
replicate/provided-sample rows but does not execute simulations, sample
distributions, import optional runtime backends, infer pharmacometric
semantics, convert to internal scenario result types, or integrate with
`.experimentspec`.

## Phase 18 Design Note

Phase 18 added `doc/pyxcybsim_external_dataset_bridge_design.md`. The approved
bridge direction is a table bridge from `ExternalSimulationOutcome` or
`ExternalBatchResult` to explicit PyxCybSim-compatible time-series artifacts.
It requires caller-supplied mappings for variables, time, identity, units,
metadata, diagnostics, and failure handling. It does not convert external
outcomes into `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
`StudyPlan`, `.experimentspec`, or any internal scenario execution object.

## Phase 22D Direct OpenModelica Note

Phase 22D adds `doc/pyxcybsim_direct_openmodelica_runtime_design.md` as the
current design for direct OpenModelica execution. The intended direct OM path is
parallel to the FMU path and normalizes into `ExternalSimulationOutcome` before
using the existing dataset bridge, metrics, and export layers. It is not a
scenario adapter, does not introduce `engine = modelica`, and does not convert
direct OM results into internal scenario result objects.
