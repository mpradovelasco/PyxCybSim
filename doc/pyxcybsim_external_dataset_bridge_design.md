# PyxCybSim External Dataset Bridge Design

Phase 18 design note for the CybSim/OpenModelica/FMU external model roadmap.

## Decision

PyxCybSim should add an explicit dataset/table bridge for external
Modelica/FMU/CybSim outcomes in a later phase. The bridge should transform
normalized external results into PyxCybSim-compatible tabular time-series
artifacts without pretending that those results were executed by
`core.scenarios`.

Allowed future flow:

```text
ExternalSimulationOutcome / ExternalBatchResult
  -> ExternalDatasetBridgeSpec
  -> ExternalBridgedDatasetArtifact
  -> long time-series table
  -> downstream analysis or metrics functions
```

Forbidden flows remain forbidden:

```text
ExternalCaseSpec -> core.scenarios.Case
ExternalFailedCase -> core.scenarios.FailedCase
ExternalBatchResult -> RunOutcome
ExternalSimulationOutcome -> SimResult
ExternalPopulationSpec -> StudyPlan
ExternalStudyDefinition -> StudyPlan
```

The bridge is a table adapter, not a scenario adapter. It should live under
`core.models_mo`, most likely in a future
`core/models_mo/external_dataset_bridge.py` module.

## Boundary With `external_datasets`

`core.models_mo.external_datasets` is the raw external outcome table extraction
layer. It is intentionally permissive:

- it consumes `ExternalSimulationOutcome`;
- it can export all selected variables exactly as they appear in the external
  outcome;
- it preserves external variable names, units, roles, descriptions, metadata,
  diagnostics, provenance, backend, model, and case identity;
- it does not assign PyxCybSim analysis semantics to variables.

The future dataset bridge should sit above that layer. Its responsibility is
stricter semantic binding:

- require explicit external-to-target variable mappings;
- validate time and case identity policy;
- validate units and optional unit conversion requests;
- control which metadata columns propagate;
- produce a PyxCybSim-compatible tabular artifact with stable columns;
- preserve diagnostics and provenance without converting to scenario result
  objects.

The bridge may reuse pure table-building logic from `external_datasets`, but
it should expose its own mapping contract rather than treating every external
variable as semantically usable by default.

## Proposed Module

Recommended future module:

```text
core/models_mo/external_dataset_bridge.py
```

The module should be pure and import-safe. It must not import or call FMPy,
PyFMI, OMPython, OpenModelica, `omc`, `core.scenarios` runners, or
`.experimentspec` infrastructure.

## Proposed Contracts

Names may be refined in Phase 19, but the following concepts should remain
explicit and small.

### `ExternalVariableBridgeSpec`

Maps one external outcome variable to one target table variable.

Suggested fields:

- `external_name`: exact variable name in `ExternalSimulationOutcome.values`;
- `target_name`: target variable name for the bridged dataset, stored in `VAR`;
- `role`: caller-declared role such as `observable`, `state_like`,
  `signal`, `controller_output`, `sensor`, `physiology`, or `unknown`;
- `source_unit`: expected source unit, if known;
- `target_unit`: requested target unit, if conversion is requested;
- `label`: target label for human-facing tables;
- `description`: optional description;
- `required`: whether a missing external variable is an error;
- `metadata`: mapping of variable-level provenance or annotations;
- `unit_policy`: `preserve`, `require_exact`, or future `convert`.

No external variable is semantically usable by PyxCybSim-style datasets unless
it appears in one of these mappings.

### `ExternalTimeBridgeSpec`

Defines how external time is mapped to the target `TIME` column.

Suggested fields:

- `source`: default `outcome.t`;
- `target_column`: default `TIME`;
- `source_unit`: optional source time unit if declared;
- `target_unit`: optional target time unit if conversion is requested;
- `require_finite`: default true;
- `require_non_decreasing`: default true;
- `allow_repeated_times`: default true, because FMI event handling may repeat
  time points.

The default bridge may use `ExternalSimulationOutcome.t` as the `TIME` source,
but it must document and validate that choice.

### `ExternalIdentityBridgeSpec`

Defines how external case identity is mapped to the target `ID` column.

Suggested fields:

- `source`: one of explicit case id, outcome metadata key, outcome provenance
  key, batch case order, or `CASE_IDX` fallback;
- `target_column`: default `ID`;
- `require_unique`: whether identities must be unique across outcomes;
- `allow_case_idx_fallback`: whether numeric case order may be used when no
  explicit identity is available;
- `metadata_source_keys`: optional metadata/provenance keys to search.

Ambiguous or missing identity must be diagnosed. The bridge should not silently
invent scientific subject IDs.

### `ExternalDatasetBridgeSpec`

Defines a complete mapping from external outcomes or batches to one target
dataset artifact.

Suggested fields:

- `variables`: tuple of `ExternalVariableBridgeSpec`;
- `time`: `ExternalTimeBridgeSpec`;
- `identity`: `ExternalIdentityBridgeSpec`;
- `metadata_columns`: explicit case metadata keys to propagate;
- `required_metadata_columns`: metadata keys that must exist on every included
  outcome;
- `failure_policy`: `error`, `exclude`, or `include_diagnostics`;
- `table_shape`: primary `long`, optional future `wide`;
- `include_backend_columns`: default true;
- `include_model_columns`: default true;
- `provenance`: bridge-level provenance;
- `diagnostic_policy`: how bridge warnings/errors are reported.

### `ExternalBridgedDatasetArtifact`

Represents the bridge output without becoming a scenario result.

Suggested fields:

- `long_table`: primary pandas DataFrame;
- `wide_table`: optional pandas DataFrame;
- `spec`: bridge spec used to build the artifact;
- `source_outcome_count`;
- `source_failure_count`;
- `diagnostics`: bridge and backend diagnostics;
- `provenance`: source and bridge provenance;
- `failures_table`: optional non-numeric table describing external failures.

### `ExternalDatasetBridgeError`

Raised for unsafe, ambiguous, or unsupported bridge mappings.

Examples:

- missing required external variable;
- duplicate target variable name;
- missing time vector;
- non-finite or non-monotone time vector;
- unknown unit when conversion is requested;
- incompatible source and target units;
- heterogeneous source units without an explicit policy;
- missing required metadata column;
- ambiguous case identity;
- existing failure with `failure_policy="error"`;
- reserved target column collision.

## Target Table Semantics

The primary target should be a long time-series table compatible with the
general conventions used by PyxCybSim dataset helpers:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
DESCRIPTION
ROLE
BACKEND
MODEL
<explicit metadata columns>
```

Required columns for Phase 19 should be:

- `CASE_IDX`;
- `ID`;
- `TIME`;
- `VAR`;
- `VALUE`;
- `UNIT`;
- `LABEL`.

`DESCRIPTION`, `ROLE`, `BACKEND`, `MODEL`, diagnostics references, and
metadata columns should be included when requested or when already available
without inventing meaning.

A wide table can be designed as a secondary artifact:

```text
CASE_IDX
ID
TIME
<one column per target variable>
<explicit metadata columns>
```

Wide output is convenient for plotting and some numerical functions, but long
output is the canonical bridge target because it preserves per-variable unit,
label, role, and provenance information more naturally.

## Variable Mapping Policy

The bridge must enforce this rule:

```text
No external variable is semantically usable by PyxCybSim-style datasets unless
it is explicitly mapped.
```

For each variable, the caller must declare:

- external variable name;
- target variable name;
- role;
- source unit, if available;
- target unit, if conversion is requested;
- label or description;
- required or optional behavior;
- metadata propagation policy.

External FMI/OpenModelica metadata may suggest causality, variability, or unit,
but the bridge should treat those as evidence, not as a semantic decision.
Target names and roles come from the explicit bridge spec.

## Time Handling

The default source for `TIME` is `ExternalSimulationOutcome.t`.

Validation rules:

- time vector must exist;
- it must be one-dimensional and finite;
- every included variable trajectory must have the same length;
- default monotonic policy is non-decreasing, not strictly increasing, because
  event handling may repeat time points;
- non-monotone time vectors should fail unless a future explicit policy allows
  a specific backend behavior;
- time unit conversion should be explicit and should fail when the source unit
  is unknown.

## Identity Handling

The bridge should produce a stable `CASE_IDX` for row ordering and a stable
`ID` for case identity.

Recommended priority for `ID`:

1. explicit identity supplied to the bridge function;
2. case label from `ExternalSimulationOutcome.spec`;
3. configured metadata key, such as `case_id`;
4. configured provenance key;
5. `CASE_IDX` fallback only when the spec explicitly allows it.

Ambiguous identity is an error. External identities are not internal
`core.scenarios` case IDs and should not be treated as subjects, dosing arms,
or StudyPlan cases without a later domain-specific bridge.

## Unit Handling

Unit policy must be conservative:

- preserve source unit strings exactly when no target conversion is requested;
- if `source_unit` is declared, compare it with outcome variable metadata and
  fail on mismatch unless the policy explicitly allows missing source metadata;
- if `target_unit` is declared, require a known source unit and a validated
  conversion path;
- reject incompatible source and target units;
- reject heterogeneous source units for the same target variable unless a
  target conversion policy resolves them;
- never invent units for missing metadata;
- do not hard-code PK-specific units or dimensions.

Phase 19 can start with `preserve` and `require_exact` policies. General unit
conversion should only be implemented if an existing project unit helper can be
used without coupling to scenario execution semantics.

## Metadata, Diagnostics, and Provenance

Metadata propagation should be explicit:

- only requested metadata columns appear in the table;
- required metadata columns must exist on every included outcome;
- bridge-level provenance records the spec version, module, and mapping;
- outcome provenance remains available in the artifact metadata;
- backend diagnostics and external failures are preserved as diagnostics or a
  separate failure table, not as fake numeric observations.

Reserved table columns such as `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`,
`UNIT`, `LABEL`, `DESCRIPTION`, `ROLE`, `BACKEND`, and `MODEL` must not be
overwritten by metadata columns.

## Handling `ExternalBatchResult`

For `ExternalBatchResult`, the bridge should consume successful outcomes and
handle failures by explicit policy.

Recommended failure policies:

- `error`: default for metric-ready datasets. Any failed external case raises
  `ExternalDatasetBridgeError`.
- `exclude`: successful outcomes are bridged; failures are preserved in
  artifact diagnostics/provenance.
- `include_diagnostics`: successful outcomes are bridged, and failures are
  emitted in a separate non-numeric failure diagnostics table.

Failures must not become internal `core.scenarios.FailedCase` objects. They
must not be represented as numeric rows with invented time or variable values.

## Relationship to Downstream Metrics

The bridge enables downstream analysis by producing an explicit, validated
time-series table. Metrics should consume the resulting table through declared
columns such as `ID`, `TIME`, `VAR`, `VALUE`, and `UNIT`, or through a future
table artifact contract.

Phase 18 does not implement metrics and does not assume PK semantics. The same
bridge must be suitable for:

- observable trajectories;
- state-like trajectories;
- signal trajectories;
- controller outputs;
- sensor values;
- physiological variables;
- algebraic or event-driven outputs when represented as aligned trajectories.

PK-specific metrics, PKNCA/NONMEM exports, dose events, regimens, `CMT`, `EVID`,
`AMT`, and `RATE` are deliberately outside this bridge. A later pharmacometric
adapter would need a separate explicit mapping from external variables and
events to those domain concepts.

## Non-Goals

Phase 18 does not add or design automatic conversion into:

- `core.scenarios.Case`;
- `core.scenarios.ResultCase`;
- `core.scenarios.FailedCase`;
- `core.scenarios.RunOutcome`;
- `core.scenarios.SimResult`;
- `core.scenarios.StudyPlan`;
- `.experimentspec` execution.

The bridge must not integrate with:

- `run_cases`;
- `run_plan`;
- `run_study`;
- `SimulationManager`;
- metrics execution;
- PKNCA;
- NONMEM;
- dose events or regimens;
- PyFMI;
- notebooks.

It must not inspect or modify `CybSim/`, and it must not call FMPy, OMPython,
OpenModelica, PyFMI, `omc`, or FMU runtime execution.

## Phase 19 Implementation Proposal

Phase 19 should implement a minimal pure prototype under:

```text
core/models_mo/external_dataset_bridge.py
```

Recommended first contracts:

- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalDatasetBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- `ExternalDatasetBridgeError`.

Recommended first functions:

- `external_outcome_to_bridged_long_dataframe(...)`;
- `external_outcomes_to_bridged_long_dataframe(...)`;
- `external_batch_to_bridged_long_dataframe(...)`.

Minimal Phase 19 behavior:

1. Consume `ExternalSimulationOutcome` and `ExternalBatchResult` only.
2. Require explicit variable mappings.
3. Produce the canonical long table.
4. Validate missing variables, duplicate target names, trajectory lengths,
   time vector presence, non-decreasing time, case identity, reserved metadata
   columns, and required metadata columns.
5. Preserve explicit variable order from the bridge spec.
6. Preserve source units and labels.
7. Implement `preserve` and `require_exact` unit policies.
8. Reject requested unit conversion with a clear error unless a safe existing
   conversion helper is deliberately selected.
9. Preserve failures through `error`, `exclude`, or `include_diagnostics`
   policy without converting them to internal scenario failures.
10. Add pure tests using synthetic external outcomes and batch results.

Phase 19 should not modify `core.scenarios`, `.experimentspec`, notebooks,
metrics, PyFMI dependencies, or runtime backends.

## Phase 19 Implementation Note

Phase 19 implemented the minimal pure prototype in
`core.models_mo.external_dataset_bridge`.

Implemented contracts:

- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalDatasetBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- `ExternalDatasetBridgeError`.

Implemented helpers:

- `external_outcome_to_bridged_long_dataframe`;
- `external_outcomes_to_bridged_long_dataframe`;
- `external_batch_to_bridged_long_dataframe`;
- `external_outcomes_to_bridged_dataset_artifact`;
- `external_batch_to_bridged_dataset_artifact`.

The prototype consumes `ExternalSimulationOutcome` and `ExternalBatchResult`
only. It emits the canonical long table, requires explicit variable mappings,
validates time vectors and identity policy, preserves explicit metadata
columns, and supports unit preservation or exact unit matching. General unit
conversion remains deferred because Phase 19 does not introduce a unit
conversion dependency or couple the bridge to scenario semantics.

Failures in `ExternalBatchResult` remain external. With `failure_policy="error"`
they stop bridging; with `failure_policy="exclude"` successful outcomes are
bridged while failures remain available on the original batch result. No
internal `core.scenarios.FailedCase`, `RunOutcome`, `SimResult`, `StudyPlan`,
or `.experimentspec` integration was added.

## Phase 20 Hardening Note

Phase 20 hardened `core.models_mo.external_dataset_bridge` while preserving the
same external-only boundary.

Implemented hardening:

- safe explicit scalar unit conversion through the existing
  `core.ownSetting.units.convert_scalar_unit` helper;
- exact unit preservation when no target unit is requested;
- rejection of missing source units, incompatible units, and failed
  conversions;
- wide bridged tables from outcomes and external batch results;
- deterministic wide unit columns named `<TARGET_VAR>_UNIT`;
- external-only failure diagnostics tables for `ExternalBatchResult` failures;
- `ExternalBridgedDatasetArtifact` support for long, wide, failure, metadata,
  diagnostics, and provenance payloads.

The bridge still requires explicit variable mappings and still rejects
duplicate target variables, reserved metadata column collisions, invalid time
vectors, missing required metadata, and missing identity unless `CASE_IDX`
fallback is explicitly enabled.

Failure policy is:

- `error`: reject batches with failed external cases;
- `exclude`: bridge successful outcomes only;
- `diagnostics`: bridge successful outcomes and expose failed cases through a
  separate external diagnostics table.

No Phase 20 behavior converts external failures into internal
`core.scenarios.FailedCase`, and no Phase 20 helper calls FMPy, OMPython,
OpenModelica, PyFMI, `omc`, `.experimentspec`, or scenario execution code.

Remaining debt:

- no interpolation;
- no wide-table export/reload specialization beyond the existing table/export
  layers;
- no metrics execution;
- no domain-specific PK, NONMEM, PKNCA, dose-event, regimen, `CMT`, `EVID`,
  `AMT`, or `RATE` mapping.

## Phase 21 Analysis Design Note

Phase 21 added `doc/pyxcybsim_external_timeseries_analysis_design.md` as the
downstream analysis design for bridged external tables.

The dataset bridge remains the required semantic boundary. Future external
metrics must consume `ExternalBridgedDatasetArtifact`, bridged long DataFrames,
or bridged wide DataFrames. They must not consume raw
`ExternalSimulationOutcome` or `ExternalBatchResult` objects directly unless
those objects are first routed through this bridge.

The planned analysis layer should preserve the bridge's explicit variable,
time, identity, unit, metadata, diagnostics, and failure policies. It should
support generic time-series metrics only at first, such as final value,
extrema, time of extrema, and trapezoidal AUC. PK-specific metrics,
PKNCA/NONMEM exports, dose/regimen semantics, scenario result conversion,
`.experimentspec`, PyFMI, notebooks, and runtime execution remain non-goals.

## Phase 22B Tutorial Note

Phase 22B added notebook coverage for the explicit dataset bridge in:

- `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The notebook demonstrates caller-supplied external variable mappings, bridged
long and wide tables, external-only failure diagnostics, and downstream
generic metrics. It uses deterministic synthetic external outcomes for the
main workflow and does not depend on real FMU artifacts, FMPy, OpenModelica,
OMPython, PyFMI, internal scenario execution objects, or `CybSim/` contents.
