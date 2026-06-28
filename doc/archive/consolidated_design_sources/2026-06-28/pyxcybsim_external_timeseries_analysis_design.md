# PyxCybSim External Time-Series Analysis Design

Phase 21 design note for the CybSim/OpenModelica/FMU external model roadmap.

## Decision

PyxCybSim should add a future external time-series analysis layer that consumes
only validated external dataset bridge artifacts or equivalent bridged tables.
The layer should live under `core.models_mo`, likely in a future module such as
`core/models_mo/external_timeseries_analysis.py`.

Accepted flow:

```text
ExternalSimulationOutcome / ExternalBatchResult
  -> external_dataset_bridge
  -> ExternalBridgedDatasetArtifact or bridged long/wide DataFrame
  -> external time-series analysis / metrics
  -> ExternalMetricArtifact
```

Forbidden flow:

```text
ExternalSimulationOutcome -> metrics directly
ExternalBatchResult -> metrics directly
ExternalSimulationOutcome -> SimResult
ExternalBatchResult -> RunOutcome
ExternalFailedCase -> core.scenarios.FailedCase
ExternalStudyDefinition -> StudyPlan
```

The analysis layer is a table analysis layer, not a scenario or execution
adapter. It must not imply that the external model was run by `core.scenarios`.

## Boundary With Existing External Tables

`core.models_mo.external_datasets` remains a permissive extraction layer for
external outcomes. `core.models_mo.external_dataset_bridge` is the semantic
binding layer that maps external variables, time, identity, units, metadata,
and failures to PyxCybSim-compatible time-series tables.

The future analysis layer should start after the bridge:

- it may consume an `ExternalBridgedDatasetArtifact`;
- it may consume a bridged long DataFrame;
- it may consume a bridged wide DataFrame if enough unit and variable mapping
  metadata is supplied;
- it must not consume raw backend objects, raw FMPy/PyFMI/OMPython objects, or
  internal scenario result objects.

The preferred input is `ExternalBridgedDatasetArtifact` because it can carry
long and wide tables, failure diagnostics, bridge metadata, and provenance
together. A bare long DataFrame should be accepted only when it contains the
required bridge columns. A bare wide DataFrame should be normalized internally
to the same long-table view before metric calculation, using explicit variable
and unit declarations.

## Proposed Contracts

Names can be refined in implementation, but these concepts should remain small
and explicit.

### `ExternalTimeSeriesAnalysisSpec`

Defines one analysis run over a bridged table or artifact.

Suggested fields:

- `metrics`: tuple of `ExternalMetricSpec`;
- `variables`: optional tuple of `ExternalMetricVariableSpec`;
- `case_columns`: default `("CASE_IDX", "ID")`;
- `time_column`: default `"TIME"`;
- `var_column`: default `"VAR"` for long inputs;
- `value_column`: default `"VALUE"` for long inputs;
- `unit_column`: default `"UNIT"`;
- `metadata_columns`: explicit metadata columns to propagate;
- `group_by`: optional grouping columns for grouped summaries;
- `time_policy`: missing, non-finite, monotonic, repeated-time, and interpolation
  policy;
- `missing_data_policy`: error, drop, or diagnostic;
- `unit_policy`: require, preserve, or explicit conversion policy;
- `diagnostic_policy`: whether per-case invalid results become diagnostic rows
  or errors;
- `provenance`: analysis-level provenance.

### `ExternalMetricSpec`

Defines one metric calculation.

Suggested fields:

- `name`: stable metric name such as `max_value` or `auc_trapezoidal`;
- `variables`: tuple of target variable names from the bridged table;
- `parameters`: explicit mapping for metric-specific parameters, such as
  thresholds or windows;
- `time_window`: optional inclusive/exclusive time range;
- `per_case`: default true;
- `group_by`: optional override of the analysis-level grouping columns;
- `required`: whether missing data is an error;
- `unit_policy`: expected unit behavior for this metric;
- `repeated_time_policy`: reject, allow, or metric-specific handling;
- `missing_data_policy`: error, drop, or diagnostic.

Metric specifications should refer to target variable names after the dataset
bridge, not raw external FMU/OpenModelica variable names.

### `ExternalMetricVariableSpec`

Defines how a bridged variable may be used by metrics.

Suggested fields:

- `target_name`: variable name in `VAR` or a wide-table column;
- `role`: caller-declared role such as `observable`, `state_like`, `signal`,
  `controller_output`, `sensor`, `physiology`, or `unknown`;
- `required_unit`: optional unit required before analysis;
- `threshold_unit`: optional unit for threshold metrics;
- `required`: whether absence is a specification error;
- `label`: optional human label;
- `description`: optional description;
- `metadata`: additional variable-level provenance.

The analysis layer should never infer a metric variable's scientific meaning
from a name alone.

### `ExternalMetricResult`

Represents one metric result row before or after DataFrame conversion.

Suggested fields:

- `case_idx`;
- `identity`;
- `metric`;
- `var`;
- `value`;
- `unit`;
- `status`;
- `message`;
- `metadata`;
- `provenance`.

Implementations may store results directly in a DataFrame, but the conceptual
contract should remain explicit.

### `ExternalMetricArtifact`

Represents a complete analysis output.

Suggested fields:

- `results`: metric result DataFrame;
- `diagnostics`: tuple or DataFrame of `ExternalMetricDiagnostic`;
- `source`: source artifact or table provenance;
- `spec`: analysis spec used to produce the artifact;
- `metadata`: analysis metadata;
- `provenance`: source and analysis provenance.

### `ExternalMetricDiagnostic`

Structured diagnostic data for invalid cases, missing variables, incomplete
series, unit failures, and bridge failure propagation.

Suggested fields:

- `severity`;
- `metric`;
- `var`;
- `case_idx`;
- `identity`;
- `message`;
- `source_column`;
- `source_row`;
- `exception_type`, if applicable;
- `provenance`.

### `ExternalMetricError`

Raised for invalid analysis specifications or tables that cannot be interpreted
safely. Per-case invalid metric calculations may instead become diagnostic
result rows when the spec explicitly allows that behavior.

## Input Artifact Policy

Allowed inputs:

- `ExternalBridgedDatasetArtifact`;
- bridged long DataFrame with at least `CASE_IDX`, `ID`, `TIME`, `VAR`,
  `VALUE`, and `UNIT`;
- bridged wide DataFrame with `CASE_IDX`, `ID`, `TIME`, target-variable
  columns, and either deterministic unit columns or explicit unit specs.

Disallowed inputs:

- `ExternalSimulationOutcome` directly;
- `ExternalBatchResult` directly;
- `core.scenarios.RunOutcome`;
- `core.scenarios.ResultCase`;
- `core.scenarios.SimResult`;
- `StudyPlan`;
- `.experimentspec` execution outputs.

When a caller has external outcomes or batch results, they must first call the
dataset bridge. This preserves explicit variable, unit, time, identity, and
failure policies before analysis.

## Table Semantics

The canonical internal analysis view should be long-form:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
ROLE
DESCRIPTION
<explicit metadata columns>
```

Wide input can be convenient for numerical implementation, but it should be
normalized to the same conceptual long view before metric validation. Wide
unit columns such as `<VAR>_UNIT` may be used as input evidence, but missing or
heterogeneous units must be diagnosed according to the metric specification.

`CASE_IDX` and `ID` identify the external case. They do not become internal
scenario case identifiers. `VAR` is the bridged target variable name. `VALUE`
must be numeric for numerical metrics. Metadata columns are propagated only
when explicitly requested.

## Unit Policy

The analysis layer should respect units already normalized by the dataset
bridge.

General rules:

- do not silently drop units;
- do not infer missing units;
- reject mixed units for the same variable within a metric group unless the
  analysis spec explicitly requests a safe conversion;
- require compatible units for threshold metrics;
- preserve result units where meaningful;
- produce diagnostics when a unit is absent, incompatible, or insufficient to
  form a meaningful result unit.

Expected result units:

| Metric type | Result unit policy |
|---|---|
| `final_value`, `min_value`, `max_value`, `mean_over_time`, `time_weighted_mean`, `range` | variable unit |
| `time_of_max`, `time_of_min` | time unit |
| `auc_trapezoidal` | variable unit times time unit |
| `duration_above_threshold`, `duration_below_threshold` | time unit |
| dimensionless metrics | explicit dimensionless marker |

The current bridge table does not require a `TIME_UNIT` column. A future
metrics prototype should therefore include an explicit `time_unit` field in
`ExternalTimeSeriesAnalysisSpec` or require a bridge artifact metadata entry
before computing unit-bearing time metrics such as AUC and duration.

## Time Policy

Metric calculation should require finite time values and a per-case,
per-variable non-decreasing time vector.

Default policy for a future prototype:

- no hidden interpolation;
- no hidden resampling;
- no smoothing;
- reject non-finite `TIME`;
- reject non-monotone `TIME`;
- require an explicit repeated-time policy.

Repeated times may appear in FMI/OpenModelica outputs around events. The metric
layer should not erase that distinction silently. A future spec should support
policies such as:

- `reject`: repeated times are invalid for the metric;
- `allow`: repeated times are passed to metrics that explicitly support them;
- `last`: collapse repeated times by taking the last value at a time point;
- `first`: collapse repeated times by taking the first value at a time point.

Interpolation, event-aware calculations, and resampling should remain later
extensions.

## Missing Data Policy

The analysis layer should distinguish invalid specifications from per-case
metric failures.

Examples of specification errors:

- requested metric name is unknown;
- metric references a variable that is absent from the bridge spec;
- duplicate metric output names collide;
- threshold metric lacks threshold units when units are required;
- required table columns are missing.

Examples of per-case metric diagnostics:

- variable is present globally but missing for one case;
- a case has fewer samples than required;
- a trajectory contains missing or non-finite `VALUE`;
- time vector for one case/variable violates the metric's repeated-time policy;
- bridge failure diagnostics exist for a case.

Recommended policies:

- `error`: raise `ExternalMetricError`;
- `diagnostic`: emit a result row with `STATUS="error"` or
  `STATUS="warning"`;
- `drop`: ignore missing values only when the metric spec explicitly allows it.

## Result Table and Diagnostics

The canonical metric result table should be easy to inspect:

```text
CASE_IDX
ID
METRIC
VAR
VALUE
UNIT
STATUS
MESSAGE
<explicit metadata/grouping columns>
```

Optional implementation columns:

- `N_POINTS`;
- `TIME_START`;
- `TIME_STOP`;
- `GROUP`;
- `PARAMS`;
- `SOURCE_TABLE`;
- `SOURCE_FAILURE`.

`STATUS` should distinguish at least `ok`, `warning`, and `error`. Diagnostics
should not be hidden only in exceptions; invalid per-case results can be useful
as table rows when the analysis spec allows diagnostic output.

Grouped metrics should be represented as table rows with explicit grouping
columns. They should not overload `CASE_IDX` or `ID` to imply an internal
scenario result. Per-case metrics should be the first prototype target;
cross-case/group summaries can follow after result-row semantics are stable.

## Minimal Generic Metrics for a Future Prototype

Reasonable generic metrics for a later small prototype:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_max`;
- `time_of_min`;
- `auc_trapezoidal`;
- `mean_over_time`;
- `time_weighted_mean`;
- `range`;
- `duration_above_threshold`;
- `duration_below_threshold`.

These metrics are general time-series operations. They do not assume PK,
compartments, doses, regimens, mass balance, amount coordinates, or internal
PyxCybSim model classes.

Suggested Phase 22A subset:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_max`;
- `time_of_min`;
- `auc_trapezoidal`.

Threshold-duration metrics should wait until threshold-unit policy is tested.

## PK-Specific Metrics Remain Out of Scope

The following require additional domain semantics and must remain outside the
generic external analysis layer:

- clearance;
- `Vss`;
- `Vz`;
- `MRT`;
- `AUMC` as a pharmacometric moment;
- bioavailability;
- accumulation index;
- dose-normalized exposure;
- PKNCA interval tables;
- NONMEM event records;
- `CMT`;
- `EVID`;
- `AMT`;
- `RATE`;
- regimen-derived quantities.

A later pharmacometric adapter may be possible, but it would need explicit
mapping from external variables and events to PK concepts.

## Relationship With Existing Internal Metrics

`core.metrics.moments` contains sampled NCA and semi-NCA utilities for
concentration-time profiles. It assumes concepts such as concentration, dose,
terminal tails, AUC/AUMC, clearance, MRT, Vss, and CLz.

`core.metrics.ltimetrics` contains LTI PK matrix metrics such as AUC/AUMC,
Vss, Vz, CL, CLz, flip-flop detection, and mammillary closed forms. It assumes
matrix structures, central observations, input directions, PK sign conventions,
and terminal modes.

Those modules are valuable internal metrics, but they should not be imported
by the generic external time-series analysis layer by default. A future adapter
may call them only after an explicit domain bridge proves that the external
data satisfy the required mathematical and scientific assumptions.

The external analysis layer may reuse broad conventions such as explicit unit
checks, finite-time validation, structured diagnostics, and tabular result
formats. It should not reuse PK/LTI semantics implicitly.

## Non-Goals

Phase 21 does not add or design automatic conversion into:

- `core.scenarios.Case`;
- `core.scenarios.ResultCase`;
- `core.scenarios.FailedCase`;
- `core.scenarios.RunOutcome`;
- `core.scenarios.SimResult`;
- `core.scenarios.StudyPlan`;
- `.experimentspec` execution.

The analysis layer must not integrate with:

- `run_cases`;
- `run_plan`;
- `run_study`;
- `SimulationManager`;
- PKNCA;
- NONMEM;
- dose events or regimens;
- PyFMI;
- notebooks.

It must not inspect or modify `CybSim/`, and it must not call FMPy, OMPython,
OpenModelica, PyFMI, `omc`, or FMU runtime execution.

## Phase 22 Recommendation

Recommend Phase 22A: Minimal External Time-Series Metrics Prototype.

Reasoning:

- the dataset bridge is already explicit, unit-aware, and failure-aware;
- a small generic prototype can validate the analysis contract before tutorial
  notebooks are rebuilt;
- notebooks should teach stable behavior, so they should wait until the first
  metric artifact shape and diagnostics policy are tested;
- the prototype can remain pure and import-safe, using synthetic bridged tables
  in unit tests.

Phase 22A should implement a minimal module under `core.models_mo` without
calling runtimes or internal scenario execution:

```text
ExternalBridgedDatasetArtifact / bridged long DataFrame
  -> ExternalTimeSeriesAnalysisSpec
  -> ExternalMetricArtifact
```

First implementation targets:

- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- `ExternalMetricError`;
- `external_metric_artifact_from_long_dataframe(...)`;
- optional `external_metric_artifact_from_bridged_dataset(...)`;
- metrics: `final_value`, `min_value`, `max_value`, `time_of_max`,
  `time_of_min`, and `auc_trapezoidal`.

Phase 22A should still exclude notebooks, PK-specific metrics, scenario
conversion, `.experimentspec`, PyFMI, and runtime execution.

## Phase 22A Implementation Note

Phase 22A implemented the minimal pure prototype in
`core.models_mo.external_timeseries_metrics`.

Implemented contracts:

- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricResult`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- `ExternalMetricError`.

Implemented helpers:

- `compute_external_metric_table`;
- `build_external_metric_artifact`;
- `compute_external_timeseries_metrics`.

Implemented generic metrics:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_min`;
- `time_of_max`;
- `range`;
- `mean_value`;
- `auc_trapezoidal`.

The prototype consumes `ExternalBridgedDatasetArtifact` or bridged long
DataFrames only. It does not consume raw `ExternalSimulationOutcome` or raw
`ExternalBatchResult` directly, and it does not normalize wide tables yet.

Result rows use:

```text
CASE_IDX
ID
METRIC
VAR
VALUE
UNIT
STATUS
MESSAGE
<explicit metadata columns>
```

Implemented time policy:

- `TIME` must be finite;
- `TIME` must be non-decreasing per `CASE_IDX`/`ID`/`VAR` group;
- repeated times are allowed;
- extrema use first occurrence after stable time/order sorting;
- `final_value` uses the last row after stable time/order sorting;
- no interpolation, resampling, smoothing, event correction, or extrapolation.

Implemented missing-data policy:

- `missing_policy="error"` emits per-case/per-variable metric rows with
  `STATUS="error"` for non-finite `VALUE`;
- `missing_policy="drop"` removes non-finite `VALUE` rows before metric
  calculation and emits an error row if no valid trajectory remains;
- non-finite `TIME` is always rejected.

Implemented unit policy:

- value metrics preserve the bridged variable unit;
- `time_of_min` and `time_of_max` use `ExternalTimeSeriesAnalysisSpec.time_unit`;
- `auc_trapezoidal` uses deterministic string units:
  `<value_unit>*<time_unit>`, `<value_unit>*time`, `value*<time_unit>`, or
  `None` when both units are absent;
- no hidden unit conversion is performed.

Deferred items:

- wide-table metric input normalization;
- grouped/cross-case metric summaries;
- threshold-duration metrics;
- richer derived-unit algebra;
- explicit export/reload helpers for metric artifacts;
- PK-specific adapters to NCA/LTI metrics.

## Phase 22B Tutorial Note

Phase 22B added notebook coverage for the implemented external time-series
analysis prototype in:

- `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The notebook routes external outcomes and batch results through
`external_dataset_bridge` before computing metrics with
`core.models_mo.external_timeseries_metrics`. It demonstrates the generic
metrics implemented in Phase 22A and keeps the boundary explicit: no raw
`ExternalSimulationOutcome`, raw `ExternalBatchResult`, internal scenario
result object, `.experimentspec`, PyFMI, PKNCA/NONMEM, or PK-specific metric
path is used.
