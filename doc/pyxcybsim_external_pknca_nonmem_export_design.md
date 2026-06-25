# Phase 25 - External PKNCA/NONMEM Export Design

Phase 25 designs table-only PKNCA/NONMEM export support for the external
model layer. It does not implement export code, R execution, NONMEM execution,
control-stream generation, direct OpenModelica batch execution, direct
OpenModelica input trajectories, stochastic runtime execution,
`.experimentspec` integration, or internal `core.scenarios` integration.

The architectural rule remains:

```text
External execution remains external.
```

External FMU/OpenModelica outcomes may be mapped into explicit external export
tables, but they must not be silently converted into internal scenario
execution objects such as `SimResult`, `ResultCase`, `FailedCase`,
`RunOutcome`, or `StudyPlan`.

## 1. Current External Export Baseline

The current external export baseline is made of implemented, external-layer
contracts:

- `ExternalSimulationOutcome` in `core.models_mo.external_adapter` stores one
  external simulation result with time values, variable values, variable
  metadata, model/backend names, diagnostics, metadata, and provenance.
- `external_dataset_bridge` maps `ExternalSimulationOutcome` or
  `ExternalBatchResult` into explicit long and wide tables. The canonical long
  columns are `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, `LABEL`,
  `ROLE`, and `DESCRIPTION`, plus explicitly requested metadata columns.
- `external_timeseries_metrics` computes metrics from bridged long tables and
  keeps metric logic separate from simulation execution.
- `external_exports` writes external long/wide tables plus JSON sidecars and a
  manifest. Current deterministic artifact names include
  `external_long.csv`, `external_wide.csv`, `external_metadata.json`,
  `external_diagnostics.json`, and `external_manifest.json`.
- `ExternalPopulationMaterialization` and `ExternalPopulationCase` in
  `external_stochastic_population` provide materialized population/case
  metadata, including population ID, subject ID, case ID, seed, covariates,
  sampled variables, parameter overrides, and start-value overrides.

No external-layer PKNCA or NONMEM export contracts exist yet. Existing
internal helpers such as `core.scenarios.datasets.to_pknca_tables` and
`to_nonmem_events` are scenario-bound and are conceptual references only.

## 2. Design Goals

External PKNCA/NONMEM export support should provide:

- backend-neutral table generation for FMU/FMPy and direct OpenModelica
  external outcomes;
- a table-only first prototype with no R, PKNCA, NONMEM, or control-stream
  execution;
- deterministic output rows and filenames;
- explicit observation-variable and dose/event mappings;
- explicit unit handling and diagnostics for missing or unknown units;
- propagation of population, subject, case, covariate, sampled-variable, and
  backend/model metadata;
- clear validation diagnostics before any future runtime execution;
- compatibility with `external_dataset_bridge`, `external_timeseries_metrics`,
  `external_exports`, and Phase 24 stochastic population materializations;
- future compatibility with `.experimentspec` through stable external export
  contracts, not backend internals;
- no hidden conversion into internal scenario execution objects.

## 3. Non-Goals

Phase 25 explicitly does not implement:

- production PKNCA/NONMEM export code;
- R or PKNCA execution;
- NONMEM execution;
- NONMEM control-stream generation, except as future design context;
- direct OpenModelica batch execution;
- direct OpenModelica input trajectories;
- real stochastic execution;
- `.experimentspec` parser, IR, validation, lowering, or execution changes;
- dependencies on internal `core.scenarios` execution objects;
- conversion to `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, or
  `StudyPlan`;
- PyFMI support;
- direct edits to `CybSim/`.

## 4. Source Data Model

Phase 26 should build export tables from a combination of:

- bridged long tables produced by `external_dataset_bridge`;
- explicit observation-variable mappings;
- explicit external dose/event declarations or user-supplied dose/event
  tables;
- optional `ExternalPopulationMaterialization` or `ExternalPopulationCase`
  metadata;
- external outcome metadata/provenance and diagnostics;
- explicit unit declarations and unit policies.

The recommended primary source is the bridged long table, not raw
`ExternalSimulationOutcome` objects. A raw-outcome convenience helper may be
added later, but it should first call the bridge using an explicit
`ExternalDatasetBridgeSpec`. This preserves the existing boundary:

```text
ExternalSimulationOutcome
  -> external_dataset_bridge
  -> bridged long table + metadata
  -> external PKNCA/NONMEM table builders
```

A new external export dataset object may be useful in Phase 26 as a structured
bundle of bridged observations, explicit dose/event data, metadata, and
diagnostics. It should remain external-layer data and should not reconstruct or
depend on internal scenario outcomes.

## 5. PKNCA Table Design

The first external PKNCA export should produce table-only artifacts:

- a concentration table;
- a dose table;
- JSON metadata/provenance;
- JSON diagnostics;
- a manifest.

Recommended concentration columns:

- `ID`: external subject/case identity;
- `TIME`: observation time;
- `CONC`: concentration value, or a configurable concentration-value column;
- `ANALYTE` or `VAR`: required when exporting multiple observation variables;
- `TIME_UNIT`: optional but recommended;
- `CONC_UNIT`: optional but recommended;
- population/covariate columns selected by the export spec.

Recommended dose columns:

- `ID`;
- `TIME`;
- `DOSE` or `AMT`;
- optional `RATE`;
- optional `DUR`;
- optional `ROUTE`;
- optional `FORMULATION`;
- `TIME_UNIT`, `DOSE_UNIT`, `RATE_UNIT`, and `DUR_UNIT` when units are known;
- selected population/covariate columns.

The export spec must distinguish nominal and actual time. Phase 26 should
default to the `TIME` values present in the bridged table and allow a separate
nominal-time column only when supplied explicitly.

Multiple analytes or variables require explicit mapping. Missing observations
should be handled through a declared policy such as error, drop with
diagnostic, or preserve as missing. BLQ/BLOQ and noisy observation features are
deferred; early support may preserve supplied flags as metadata columns, but it
must not invent censoring semantics.

PKNCA interval specifications are also deferred. Phase 26 may include a simple
metadata placeholder for interval policy, but it should not execute PKNCA or
derive interval-dependent NCA results.

## 6. NONMEM Table Design

The first external NONMEM export should produce a NONMEM-compatible dataset
table only. It should not generate control streams, execute NONMEM, or parse
NONMEM outputs.

Recommended columns:

- `ID`;
- `TIME`;
- `EVID`;
- `MDV`;
- `DV`;
- `AMT`;
- `RATE`;
- optional `DUR`;
- optional `CMT`;
- optional `ADDL`;
- optional `II`;
- optional `SS`;
- optional `ANALYTE` or `VAR` for multiple outputs;
- covariate and population metadata columns selected by the export spec;
- optional unit columns such as `TIME_UNIT`, `DV_UNIT`, `AMT_UNIT`,
  `RATE_UNIT`, and `DUR_UNIT`.

Observation rows should use `EVID=0`, `MDV=0`, and `DV` from an explicit
observation-variable mapping. Dose rows should come from an explicit external
dose/event source and should use `MDV=1`.

External FMU/OpenModelica models may not have native NONMEM compartments.
Therefore `CMT` must be user-declared or omitted with a diagnostic. The export
layer must never invent `CMT` values silently. Multiple outputs require
explicit observation-variable-to-column and, when applicable, variable-to-`CMT`
mapping.

Compact steady-state and repeated-dose fields (`SS`, `ADDL`, `II`) may be
preserved when explicitly supplied. Expansion policies should be explicit and
can remain deferred in Phase 26.

## 7. Dose/Event Source Policy

External simulation outcomes alone generally do not contain enough dose/event
information for PKNCA or NONMEM exports. Future external export specs should
accept dose/event information from explicit external sources:

- a user-supplied dose table;
- an `ExternalDoseTableSpec`;
- metadata attached to `ExternalPopulationCase`;
- metadata attached to `ExternalSimulationOutcome`;
- a future external study specification;
- a future `.experimentspec` binding that targets stable external export
  contracts.

Internal `DoseEvent` or `core.scenarios` dose-event semantics must not be the
external source of truth in Phase 25 or Phase 26. If compatibility with
internal table shapes is useful, it should be treated as table-shape
compatibility only, not as a runtime dependency.

When a dose/event source is absent, Phase 26 should allow concentration-only
PKNCA-style table generation if explicitly requested, but it should diagnose
that dose-dependent calculations are not supported. NONMEM export without dose
rows may be valid for observation-only datasets if the user declares that
policy.

## 8. Unit Policy

Units must be explicit and provenance-preserving:

- observation units come from `ExternalVariableRef.unit`, the bridged `UNIT`
  column, or explicit export mappings;
- direct OpenModelica `unit_source` provenance should be preserved when
  available;
- population random-variable and covariate units should propagate as metadata
  and optional table columns;
- dose, amount, rate, duration, and time units must be user-declared or
  supplied by the dose/event source;
- target units must be explicit when conversion is requested;
- units must not be inferred from variable names.

Phase 26 should be conservative. If safe conversion is not implemented in the
external export builders, the prototype should require same-unit validation and
preserve unit columns/metadata. If it reuses existing unit helpers, conversion
must be opt-in and must emit diagnostics for missing, unknown, or incompatible
units.

Unknown units are allowed only when the export spec explicitly permits them.
Otherwise missing or unknown units should produce structured diagnostics before
files are written.

## 9. Population Metadata Propagation

Phase 24 materialized population metadata should flow into export artifacts in
a controlled way.

Default table columns should include:

- `population_id`;
- `subject_id` or `ID`;
- `case_id`;
- selected covariates declared by the export spec;
- selected arm/cohort labels when present;
- selected replicate labels if future phases add them.

Optional columns may include:

- seed and subject-seed values;
- sampled random variables;
- parameter overrides;
- start-value overrides;
- backend;
- model;
- requested variable names.

Bulky metadata, full provenance maps, backend raw responses, and large
override dictionaries should remain in JSON sidecars by default rather than
becoming repeated table columns. The export spec should make column inclusion
explicit so sensitive or noisy metadata does not leak into datasets.

## 10. Validation and Diagnostics

Future export builders should validate and report actionable diagnostics for:

- missing `ID`;
- missing or non-finite `TIME`;
- missing observation variable mapping;
- observation variable not present in the bridged table;
- missing, unknown, or inconsistent units;
- missing or unknown dose/event source;
- inconsistent dose units within a table;
- multiple concentration variables without explicit mapping;
- missing `CMT` mapping for NONMEM when `CMT` is required;
- unknown route or formulation when required by the spec;
- duplicate observation or event rows;
- non-monotonic time within `ID`, when the chosen export policy requires
  monotonic time;
- missing required covariates;
- invalid `DV`, `AMT`, `RATE`, or `DUR` values;
- unsupported BLQ/BLOQ or noisy-observation features;
- unsupported steady-state or compact `ADDL` expansion policies.

Diagnostics should be structured, stable, and serializable. A future
`ExternalExportDiagnostic` should include at least severity, code, message,
source table, affected column, affected row or subject/case identity when
available, and provenance.

## 11. Artifact Contracts

Phase 26 should introduce small external-layer contracts such as:

- `ExternalPKNCAExportSpec`: observation mapping, dose source, unit policy,
  metadata-column policy, output policy, and validation policy for PKNCA
  tables.
- `ExternalNONMEMExportSpec`: observation mapping, dose/event source,
  `CMT`/compartment mapping policy, unit policy, metadata-column policy, and
  validation policy for NONMEM datasets.
- `ExternalDoseTableSpec`: explicit dose/event table contract with column
  mappings, units, route/formulation metadata, and validation policy.
- `ExternalObservationTableSpec`: explicit observation table or bridged-table
  mapping contract.
- `ExternalColumnMapping`: small reusable mapping from source column or
  variable to target export column.
- `ExternalExportDiagnostic`: structured diagnostics for validation and export.
- `ExternalPKNCAExportArtifact` and `ExternalNONMEMExportArtifact`: structured
  in-memory results containing generated tables, diagnostics, metadata, and
  provenance.

File writing should integrate with the existing `ExternalExportArtifact` and
`ExternalExportManifest` style in `external_exports`. New artifact types may
wrap or reference those existing manifest contracts, but should avoid changing
the existing public APIs for outcome-table export.

## 12. File/Export Policy

Phase 26 should write deterministic table artifacts only after in-memory table
builders are fake-tested.

Recommended file outputs:

- CSV concentration/dose tables for PKNCA;
- CSV event/observation dataset for NONMEM;
- JSON metadata sidecar;
- JSON diagnostics sidecar;
- JSON manifest;
- optional Parquet only if the existing pandas optional-engine behavior is
  reused safely.

Suggested deterministic filenames:

- `external_pknca_conc.csv`;
- `external_pknca_dose.csv`;
- `external_nonmem_dataset.csv`;
- `external_pknca_metadata.json`;
- `external_nonmem_metadata.json`;
- `external_export_diagnostics.json`;
- `external_export_manifest.json`.

No R execution, NONMEM execution, NONMEM control streams, or result parsing
belong in the first prototype.

## 13. Relationship With Existing Internal Scenario Dataset Helpers

Internal helpers provide useful table-shape guidance:

- `to_pknca_tables` produces concentration and dose tables with `ID`, `TIME`,
  `CONC`, `DOSE`, `RATE`, `DUR`, and optional unit columns.
- `to_nonmem_events` produces NONMEM-style rows with `ID`, `TIME`, `EVID`,
  `AMT`, `DV`, `MDV`, `CMT`, `RATE`, `II`, `ADDL`, and `SS`.
- internal dose-unit helpers show useful validation patterns for homogeneous
  unit columns.

Those helpers are coupled to `RunOutcome`, `ResultCase`, `FailedCase`,
`DoseEvent`, and related internal scenario semantics. The external export
prototype must not import or require those execution objects.

If later refactoring finds pure table utilities that can be shared without
scenario-object coupling, that should be a separate compatibility-aware
cleanup. Phase 25 recommends table-shape alignment, not code reuse.

## 14. Relationship With R/PKNCA Wrappers

`core.models_r.pknca_wrapper` already models concentration/dose table column
contracts, units, BLQ options, intervals, and R-side PKNCA execution. Phase 26
should not call it by default.

The external export layer should first produce table artifacts that a user or
later bridge can pass to an R/PKNCA runtime. Any direct R/PKNCA execution should
be a later phase with explicit runtime preflight, package availability
diagnostics, version provenance, and failure isolation.

## 15. Relationship With NONMEM

NONMEM support should be staged:

1. NONMEM-compatible event/observation dataset.
2. Optional future control-stream design.
3. Optional future NONMEM execution.
4. Optional future NONMEM result parsing.

Phase 26 should target only the first item. It should not infer compartments,
control-stream sections, residual error models, estimation methods, or engine
commands from external simulation outcomes.

## 16. Relationship With Future `.experimentspec`

Future `.experimentspec` integration should bind to stable external export
contracts such as `ExternalPKNCAExportSpec`, `ExternalNONMEMExportSpec`,
`ExternalDoseTableSpec`, and explicit observation mappings. It should not bind
directly to FMU metadata, OpenModelica result-file internals, or internal
scenario execution objects.

Phase 25 does not modify `.experimentspec` parser, IR, validator, lowering, or
execution behavior.

## 17. Phase 26 Prototype Scope

Recommended minimal Phase 26 scope:

- external PKNCA table spec dataclasses;
- external NONMEM table spec dataclasses;
- explicit observation-variable mapping;
- explicit dose-table input or dose metadata input;
- table-only in-memory builders;
- unit metadata preservation and conservative same-unit validation;
- population/covariate metadata propagation;
- structured validation diagnostics;
- CSV and JSON artifact export through the existing `external_exports` style;
- fake table tests for PKNCA concentration/dose outputs;
- fake table tests for NONMEM event/observation outputs;
- no R execution;
- no NONMEM execution;
- no direct OpenModelica batch execution;
- no direct OpenModelica input trajectories;
- no `.experimentspec` integration.

Phase 26 should not require real stochastic execution. It can test population
metadata propagation using Phase 24 materialization records and synthetic
bridged tables.

## 18. Debt Tracking

Phase 25 does not resolve:

- direct OpenModelica safe option prototype;
- direct OpenModelica case wrapper;
- sequential direct OpenModelica batch runner;
- direct OpenModelica result-file collision and timeout policy;
- direct OpenModelica input trajectories and external tables;
- direct OpenModelica parallel safety;
- real stochastic execution;
- `.experimentspec` integration.

This debt is non-blocking for Phase 26 because the recommended Phase 26 scope
is table-only and can operate on synthetic or already-bridged external tables.

## Mandatory Roadmap Decision After Phase 25

Recommendation A: Continue to Phase 26 — External PKNCA/NONMEM Export
Prototype.

Justification:

- Phase 26 can implement table-only PKNCA/NONMEM export without direct
  OpenModelica batch execution.
- Phase 26 does not require real stochastic execution; it can use bridged
  tables and Phase 24 materialization metadata.
- Dose/event source policy is sufficiently clear: dose/event data must be
  explicit, and outcomes alone are not treated as authoritative dose sources.
- CMT mapping policy is sufficiently clear: user-declared or omitted with
  diagnostics, never invented silently.
- Unit policy is sufficiently clear for a conservative prototype: preserve
  units, require explicit target units for conversion, and diagnose unknown
  units.
- Population metadata propagation is sufficiently clear for selected columns
  plus JSON sidecars.
- Existing `external_exports` infrastructure is sufficient as the file-output
  style for CSV/JSON/manifest artifacts.
- Remaining direct OpenModelica debt is non-blocking for table-only export.

Blocking debt before Phase 26:

- none.

Non-blocking debt:

- direct OpenModelica options/case/batch implementation;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- `.experimentspec` integration.

Recommended next phase: Phase 26 — External PKNCA/NONMEM Export Prototype.

## Phase 26 Prototype Implementation Note

Phase 26 implemented the conservative table-only prototype in
`core.models_mo.external_pk_exports`.

Implemented contracts:

- `ExternalObservationMapping`;
- `ExternalDoseTableSpec`;
- `ExternalPKNCAExportSpec`;
- `ExternalNONMEMExportSpec`;
- `ExternalPKNCAExportArtifact`;
- `ExternalNONMEMExportArtifact`;
- `ExternalPKExportDiagnostic`;
- `ExternalPKExportError`.

Implemented builders:

- `build_external_pknca_tables(...)` builds PKNCA-compatible concentration and
  dose tables from bridged external long tables plus an explicit dose table.
- `build_external_nonmem_dataset(...)` builds a NONMEM-compatible
  event/observation table from bridged external long tables plus an explicit
  dose table.
- `write_external_pknca_export(...)` writes deterministic CSV/JSON/manifest
  artifacts.
- `write_external_nonmem_export(...)` writes deterministic CSV/JSON/manifest
  artifacts.
- `external_pk_export_paths(...)` exposes deterministic file paths.

The Phase 26 implementation keeps bridged external long tables as the primary
source model. It does not require raw FMU/OpenModelica outcomes, real FMU
execution, real OpenModelica execution, or real stochastic execution.

PKNCA table behavior:

- one explicit observation mapping produces the concentration table;
- `ID`, `TIME`, `CONC`, `VAR`, optional unit columns, and selected metadata
  columns are deterministic;
- the dose table must come from an explicit external dose table unless
  `allow_missing_dose=True`;
- dose rows support `ID`, `TIME`, `DOSE`, optional `RATE`, `DUR`, `ROUTE`,
  `FORMULATION`, unit columns, and selected metadata.

NONMEM table behavior:

- one or more explicit observation mappings produce `EVID=0`, `MDV=0`, `DV`
  rows;
- explicit dose rows produce `EVID` dose rows with `MDV=1` and `AMT`;
- `CMT` is included only when supplied by observation mappings, a dose table
  column, or a fixed dose CMT. The prototype does not invent CMT values;
- `require_cmt=True` rejects missing observation or dose CMT mappings;
- optional `RATE`, `DUR`, `II`, `ADDL`, `SS`, `ROUTE`, `FORMULATION`, unit
  columns, and selected metadata columns are preserved when supplied.

Unit behavior:

- observation units come from explicit `ExternalObservationMapping.unit` or
  the bridged `UNIT` column;
- target units are validated conservatively; broad unit conversion is not
  implemented;
- `missing_unit_policy` controls whether missing/unknown units are allowed,
  emitted as diagnostics, or rejected;
- dose/event unit columns are preserved when supplied;
- units are never inferred from names.

Diagnostics and validation:

- missing required columns, missing observation variables, missing dose tables,
  missing CMT mappings when required, non-finite time/value/dose values, unit
  mismatches, and missing/unknown units under strict policy are reported with
  `ExternalPKExportDiagnostic` and `ExternalPKExportError`;
- diagnostics are serializable and included in file sidecars.

vNext Phase 5 hardening adds:

- `schema_id = pyxcybsim.external_pk_export`, `schema_version = 1.0`, and
  `table_contract = post_simulation_table_only` metadata on table-only
  artifacts;
- explicit metadata flags that no R/PKNCA/NONMEM execution, unit conversion,
  or dose-table-as-solver-input conversion occurred;
- table row-count and column-list metadata for generated PKNCA/NONMEM tables;
- rejection of generated-column and metadata-column collisions before table
  values can be overwritten;
- preservation of an explicitly declared NONMEM observation value column while
  retaining the historical direct-builder default `DV`;
- `.experimentspec` export artifact collision checks and ambiguous dose table
  alias rejection.

File artifacts:

- PKNCA: `pknca_concentration.csv`, `pknca_dose.csv`,
  `external_pk_export_metadata.json`, `external_pk_export_diagnostics.json`,
  and `external_pk_export_manifest.json`;
- NONMEM: `nonmem_events.csv`, `external_pk_export_metadata.json`,
  `external_pk_export_diagnostics.json`, and
  `external_pk_export_manifest.json`.

Still deferred:

- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- BLQ/noisy observation modeling;
- automatic dose/event inference from simulation outcomes;
- direct OpenModelica batch execution;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel execution;
- real stochastic simulation execution;
- `.experimentspec` integration.

## Mandatory Roadmap Decision After Phase 26

Recommendation A: Continue to Phase 27 — External .experimentspec Integration
Design.

Justification:

- Phase 26 table-only exports are complete enough for Phase 27 design because
  they provide stable external contracts for PKNCA and NONMEM-facing tables,
  explicit observation mappings, explicit dose/event sources, unit policies,
  metadata propagation, diagnostics, and deterministic artifacts.
- `.experimentspec` integration design can now target stable external
  contracts without requiring direct OpenModelica batch execution.
- Remaining direct OpenModelica batch/input/parallel debt is non-blocking for
  Phase 27 because Phase 27 is declarative integration design, not direct OM
  execution implementation.
- The export prototype has focused fake-table tests for table generation,
  validation, metadata propagation, CMT policy, unit policy, and artifact
  writing.
- Dose/event source policy is explicit: dose rows come from explicit external
  dose tables or future explicit metadata/spec sources, not from simulation
  outcomes alone.
- CMT policy is explicit: user-declared, dose-table supplied, fixed in the dose
  spec, or rejected when required.
- Unit policy is explicit and conservative: preserve units, diagnose or reject
  missing units when requested, and do not convert broadly.

Blocking debt before Phase 27:

- none.

Non-blocking debt:

- direct OpenModelica safe option prototype;
- direct OpenModelica case wrapper;
- sequential direct OpenModelica batch runner;
- result-file collision policy;
- timeout policy;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- external export hardening beyond the fake-tested table-only prototype.

Recommended next phase: Phase 27 — External .experimentspec Integration Design.

## Phase 27 External .experimentspec Cross-Reference

Phase 27 designed future external `.experimentspec` binding in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

For PKNCA/NONMEM exports, the relevant Phase 27 decision is that declarative
external specs should bind to `ExternalPKNCAExportSpec` and
`ExternalNONMEMExportSpec` through explicit observation mappings, explicit
dose/event sources, explicit unit policy, and explicit CMT mapping for NONMEM
when CMT is required.

The external `.experimentspec` design does not route table-only exports through
internal `core.scenarios.datasets`, does not execute R/PKNCA or NONMEM, and
does not generate NONMEM control streams. Phase 28 should validate export
declarations statically and lower them only to inert external export
descriptors.

## External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design

Phase 8 designs a future optional R/PKNCA execution bridge over the existing
external table-only PKNCA export artifacts. It does not implement a runner,
does not call R, does not call PKNCA, does not modify the export table
builders, and does not change NONMEM behavior.

### Current Table-Only Contract

The current external PKNCA export contract is already explicit enough to be
the future bridge input:

- `ExternalPKNCAExportArtifact.concentration_table`;
- `ExternalPKNCAExportArtifact.dose_table`;
- `ExternalPKNCAExportArtifact.metadata`;
- `ExternalPKNCAExportArtifact.diagnostics`;
- `ExternalPKNCAExportArtifact.provenance`;
- optional `ExternalExportManifest` from `write_external_pknca_export(...)`.

The deterministic written files are:

- `pknca_concentration.csv`;
- `pknca_dose.csv`;
- `external_pk_export_metadata.json`;
- `external_pk_export_diagnostics.json`;
- `external_pk_export_manifest.json`.

The bridge must treat these artifacts as post-simulation tables. They are not
solver inputs, not dose-event runtime declarations, not internal scenario
objects, and not proof that R/PKNCA has been executed.

The current metadata flags remain authoritative for table-only artifacts:

```text
schema_id = pyxcybsim.external_pk_export
schema_version = 1.0
table_contract = post_simulation_table_only
external_tool_execution = False
r_execution_performed = False
nonmem_execution_performed = False
dose_tables_used_as_solver_inputs = False
```

A future R/PKNCA result artifact may record `r_execution_performed = True`,
but it must not mutate the input export artifact metadata. It should instead
create a separate execution-result metadata sidecar that references the input
manifest and input table checksums.

### Future Bridge Placement

The future bridge should be explicit and optional. The recommended Phase 9
prototype shape is a small external PK execution bridge that consumes
`ExternalPKNCAExportArtifact` or the same deterministic files written by
`write_external_pknca_export(...)`.

The bridge should remain outside simulation orchestration:

```text
ExternalSimulationOutcome
  -> external_dataset_bridge
  -> ExternalPKNCAExportArtifact
  -> optional ExternalPKNCAExecutionSpec
  -> optional R/PKNCA runner
  -> ExternalPKNCAExecutionResult
```

It must not feed dose tables back into FMU, OpenModelica, input compilation,
internal scenarios, or metrics execution.

Implementation placement for Phase 9 should be conservative:

- descriptor/result/failure artifacts may live in a small external-layer
  module that depends only on table artifacts and runner injection;
- real PKNCA calls should delegate to the existing `core.models_r.pknca_wrapper`
  contract instead of duplicating PKNCA formulas or R-side result parsing;
- `core.models_mo.external_pk_exports` should remain table-only unless a very
  narrow adapter is needed;
- `core.models_r` remains the R/PKNCA runtime owner.

### Runtime Boundary Decision

Two runtime boundaries are possible:

1. `rpy2` through `core.models_r.pknca_wrapper.PKNCAClient`.
2. `Rscript` subprocess execution through a clean system-R environment.

Phase 9 should prefer `rpy2` for the first real optional backend because the
existing `PKNCAClient`, `NCARequest`, `NCAResult`, `UnitsSpec`,
`IntervalSpec`, `PKNCAOptionsSpec`, and raw-result helper utilities already
encode the current PyxCybSim PKNCA contract. This avoids reimplementing R
formula construction and output normalization in a second path.

`Rscript` should remain a designed alternative for a later hardening phase,
especially when process isolation is more important than minimal integration.
The clean R detection utilities in `core.models_r.utils_r_system` and
`tools/agent/preflight_runtime.py` remain relevant for environment discovery,
diagnostics, and future subprocess execution design.

The Phase 9 prototype should still be fake-first. Real R/PKNCA execution must
be optional, guarded by preflight, and skipped with structured diagnostics when
R, rpy2, or the R package `PKNCA` is unavailable.

### Proposed Future Artifacts

Phase 9 may introduce minimal explicit artifacts such as:

- `ExternalPKNCARuntimeSpec`
  - backend: `fake` or `rpy2`;
  - require_pknca: bool;
  - require_rpy2: bool;
  - prefer_system_r: bool;
  - timeout_seconds for future subprocess designs only;
  - package/version policy metadata.
- `ExternalPKNCAExecutionSpec`
  - input `ExternalPKNCAExportArtifact` or input artifact path;
  - concentration/dose table column mapping to `PKNCAClient.request_from_tables`;
  - group columns and analyte columns;
  - interval specs or interval preset reference;
  - units policy;
  - BLQ/BLOQ policy if explicitly supplied;
  - output artifact root and overwrite policy;
  - provenance.
- `ExternalPKNCAExecutionDiagnostic`
  - severity, code, message;
  - stage: preflight, input_validation, request_build, r_runtime,
    pknca_result, artifact_write;
  - table, column, row, ID/case_id when available;
  - exception type/message and runtime provenance.
- `ExternalPKNCAFailedExecution`
  - input artifact identity;
  - exception type/message;
  - diagnostics;
  - partial artifact paths if any.
- `ExternalPKNCAExecutionResult`
  - raw PKNCA result table;
  - optional normalized/wide metrics table from `pick_pknca_metrics(...)`;
  - intervals table when available;
  - diagnostics;
  - metadata;
  - provenance;
  - manifest.

Successful PKNCA execution should produce new artifacts such as:

- `pknca_raw_results.csv`;
- optional `pknca_metrics_wide.csv`;
- `external_pknca_execution_metadata.json`;
- `external_pknca_execution_diagnostics.json`;
- `external_pknca_execution_manifest.json`.

These files should reference, not overwrite, the table-only export manifest.

### Input Validation Policy

Before any real PKNCA call, the bridge must validate:

- the input table metadata has `schema_id = pyxcybsim.external_pk_export`;
- the input table metadata has `kind = pknca`;
- the input table metadata has `table_contract = post_simulation_table_only`;
- concentration and dose tables exist either in memory or at manifest paths;
- concentration table columns include `ID`, `TIME`, `CONC`, and any requested
  grouping/analyte columns;
- dose table columns include `ID`, `TIME`, and `DOSE` or the mapped dose
  value column when dose-dependent calculations are requested;
- time, concentration, dose, rate, and duration values are finite where
  required;
- units are explicit enough for the requested PKNCA call;
- multiple analytes or grouping columns are explicitly represented in the
  formula/group-column policy;
- interval specifications are explicit and serializable;
- missing dose tables are allowed only for declared concentration-only runs.

The bridge must never infer route-dependent pharmacokinetic interpretation from
column names alone. For example, the interpretation of `cl.obs` and `vz.obs`
as true CL/Vz versus apparent CL/F/Vz/F remains a caller-facing route
assumption and must be preserved in metadata.

### Unit Policy

The Phase 9 prototype should preserve the conservative external export unit
policy:

- no broad implicit unit conversion;
- concentration units from `CONC_UNIT` or explicit execution spec;
- time units from `TIME_UNIT` or explicit execution spec;
- dose/amount units from `DOSE_UNIT`/`AMT_UNIT` or explicit execution spec;
- contradictions between explicit execution units and export table units are
  errors;
- missing units are errors unless the execution spec explicitly allows a
  no-units run.

If `UnitsSpec` is passed to `PKNCAClient`, it must be recorded in execution
metadata. If no units are passed, the reason must be explicit.

### Diagnostics, Partial Output, And Skip Policy

The future bridge should distinguish:

- skipped because R/rpy2/PKNCA is unavailable;
- invalid input table contract;
- invalid unit policy;
- invalid interval policy;
- PKNCA request construction failure;
- R runtime failure;
- PKNCA returned excluded rows;
- output artifact write failure.

Missing R/PKNCA should not be reported as a project-code failure in sandbox
validation. It should produce a skipped/diagnostic result for optional runtime
paths and leave fake-first tests as the mandatory validation authority.

Partial outputs are allowed only when they are explicitly represented:

- input tables may remain valid even if execution fails;
- raw PKNCA results may exist without a normalized metrics table;
- diagnostics and metadata sidecars should still be written when the output
  root was created successfully;
- failed executions must not be disguised as successful metric tables.

### Phase 9 Prototype Scope

Phase 9 implements the accepted minimal subset:

- explicit execution descriptor/result/failure artifacts;
- fake-first runner injection that returns deterministic raw/wide metric
  tables without R;
- input validation against existing table-only PKNCA artifacts;
- artifact writing for execution results, diagnostics, metadata, and manifest;
- optional guarded `rpy2` execution through `PKNCAClient` only after preflight;
- no Rscript backend unless explicitly approved during implementation;
- focused sandbox tests that do not require R;
- optional marked R/PKNCA tests only when the runtime is available.

The implemented module is `core.models_mo.external_pknca_execution`. It adds:

- `ExternalPKNCARuntimeSpec`;
- `ExternalPKNCAExecutionSpec`;
- `ExternalPKNCAExecutionDiagnostic`;
- `ExternalPKNCAExecutionRequest`;
- `ExternalPKNCAExecutionResult`;
- `ExternalPKNCAFailedExecution`;
- `prepare_external_pknca_execution_request(...)`;
- `run_external_pknca_execution(...)`;
- `fake_external_pknca_runner(...)`;
- `write_external_pknca_execution(...)`;
- `external_pknca_execution_paths(...)`.

The successful execution artifact files are:

- `pknca_raw_results.csv`;
- optional `pknca_metrics_wide.csv`;
- `external_pknca_execution_metadata.json`;
- `external_pknca_execution_diagnostics.json`;
- `external_pknca_execution_manifest.json`.

The failed/skipped execution artifact family writes diagnostics, metadata, and
manifest sidecars without pretending that raw PKNCA results exist. The
mandatory sandbox path remains fake-first and does not call R, PKNCA, NONMEM,
FMU, or OpenModelica.

Still deferred after Phase 9 unless explicitly approved:

- Rscript subprocess execution;
- broad unit conversion;
- BLQ/BLOQ execution policy beyond explicit pass-through;
- NONMEM control streams, execution, and result parsing;
- `.experimentspec` syntax for executable PKNCA;
- automatic metrics-layer integration;
- routing PKNCA results back into simulation or internal scenario execution.

### Roadmap Decision After Phase 9

Recommendation: continue to External Layer vNext Phase 10 - Optional NONMEM
Workflow Design.

Justification:

- the table-only PKNCA artifact schema is now used by a fake-first execution
  bridge without mutating input export metadata;
- separate execution-result and failed-execution artifacts preserve manifest
  references, table fingerprints, diagnostics, and provenance;
- existing R helper utilities and `PKNCAClient` remain the only designed real
  R/PKNCA boundary, guarded by explicit opt-in and lazy preflight;
- R/PKNCA environment failures remain optional runtime diagnostics rather than
  project-code failures;
- NONMEM remains separate and should begin with design before any control
  stream, executable, result parser, or real runtime path is added.

Blocking debt before Phase 10: none, provided Phase 10 remains design-only and
does not execute NONMEM or introduce command construction before licensing,
environment, artifact ownership, and parsing policies are explicit.

Expanded remaining-roadmap note:

- Phase 11 should implement only the accepted fake-first NONMEM workflow
  prototype over existing table-only NONMEM datasets;
- optional Phase 11R may add a marked real R/PKNCA smoke over the existing
  Phase 9 `PKNCAClient` boundary, without making R/PKNCA mandatory;
- optional Phase 11O may harden real Direct OM process-isolated parallel
  execution as an explicit opt-in path, outside the PKNCA/NONMEM contracts;
- Phase 12/13 should add CybSim/OpenModelica model knowledge and capability
  descriptors before Phase 14/15 expose broader `.experimentspec` syntax;
- automatic generated-wrapper binding remains future-ready only and must not
  be merged into PKNCA/NONMEM workflow artifacts.
