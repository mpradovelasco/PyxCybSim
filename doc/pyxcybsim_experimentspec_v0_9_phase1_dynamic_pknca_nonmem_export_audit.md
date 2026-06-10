# V0.9 Phase 1 Design Audit - Dynamic PKNCA/NONMEM Export

## 1. Current LTI Export Contract

The current LTI-oriented export path is implemented as table artifact
construction in `core/scenarios/experiment_specs/datasets.py`, backed by mature
helpers in `core/scenarios/datasets.py`.

Accepted dataset artifact kinds:

- `long`: builds table key `data` from run outcomes.
- `dose_events`: builds table key `dose_events` from `case.meta["dose_events"]`.
- `nonmem_events`: builds table key `events` by merging long observation rows
  with exportable `DoseEvent` rows.
- `pknca_tables`: builds table keys `conc` and `dose`.

Existing declaration options already parsed and lowered include:

- `observations`: earlier declared long dataset used by derived export tables.
- `obs_var`: variable selected from long rows for NONMEM `DV`.
- `conc_var`: variable selected from long rows for PKNCA `CONC`.
- `id_col`: currently validated as canonical `ID`.
- `time_col`: currently validated as canonical `TIME`.
- `meta_cols`: copied from long rows and case metadata into export tables.
- `include_tag`, `expand_addl`, and `require_exportable_regimen`.
- `dose_time_unit`, `dose_amount_unit`, `dose_rate_unit`.
- `include_unit_cols`.

Current LTI NONMEM table semantics:

- Observation rows come from `df_long[df_long["VAR"] == obs_var]`.
- Observation rows use `EVID = 0`, `MDV = 0`, `DV = VALUE`, `AMT = 0`,
  `RATE = 0`, `II = NaN`, `ADDL = NaN`, `SS = NaN`, and `CMT = 0`.
- Dose rows come from `DoseEvent` objects in each run outcome's case metadata.
- Dose rows use `EVID`, `AMT`, `CMT`, `RATE`, `II`, `ADDL`, `SS`, `TAG`, and
  optional unit columns.
- `UFunctionEvent` is rejected unless `require_exportable_regimen = false`.
- Rows are stably sorted by `ID`, `TIME`, and `EVID`.

Current LTI PKNCA table semantics:

- Concentration rows come from `df_long[df_long["VAR"] == conc_var]`.
- Concentration rows use `ID`, `TIME`, `CONC = VALUE`, plus requested metadata.
- Dose rows come from `DoseEvent` objects.
- Dose rows use `ID`, `TIME`, `DOSE`, `RATE`, `DUR`, optional unit columns,
  plus requested metadata.

This path is table construction only. It does not execute NONMEM, execute R,
write files during `run_experiment_spec`, or run PKNCA.

## 2. Current Dynamic Dataset and Artifact Contract

Dynamic nonlinear/hybrid execution returns `DynamicRunOutcome` objects with:

- `case_idx`;
- `model_kind`;
- `t`;
- `A`;
- `params`;
- `state_names`;
- explicit `outputs`;
- `output_units`;
- `output_labels`;
- `discontinuity_times`;
- `meta`;
- `overrides`;
- `provenance`.

Dynamic dataset artifacts currently support only:

- `kind = long`, table key `data`;
- `kind = dynamic_events`, table key `dynamic_events`.

Dynamic long rows have:

- `CASE_IDX`;
- `ID`;
- `TIME`;
- `VAR`;
- `VALUE`;
- `UNIT`;
- `LABEL`;
- requested `meta_cols`.

Residual error is applied after clean long table construction. When enabled, the
same long table gains:

- `OBS_VALUE`;
- `OBS_UNIT`;
- `RESIDUAL_MODEL`;
- `RESIDUAL_SEED`;
- `EPS_ADD`;
- `EPS_PROP`;
- `EPS_LOG`.

Dynamic event artifact rows have:

- case identity and event index columns;
- `EVENT_KIND = state_jump | infusion`;
- `TIME`, `END_TIME`, and unit columns;
- `TARGET_KIND = state | input`;
- `TARGET`;
- `AMOUNT`, `RATE`, `DURATION`;
- provenance columns including `SOURCE`, `SOURCE_REGIMEN`, `SOURCE_EVENT`,
  `SOURCE_ORDER`, `REPEAT_INDEX`, and `TAG`;
- requested `meta_cols`.

Dynamic compact regimens and explicit dynamic primitives lower to the same
runtime event descriptors, so `dynamic_events` is the accepted trace of expanded
runtime dynamic events. It is not currently a public dose-reference source for
metrics and should not become one implicitly for export.

## 3. Dynamic NONMEM Table Design

Dynamic NONMEM export should be a declared table artifact built after dynamic
long datasets and, if requested, after `dynamic_events` artifacts are available.
It must not inspect solvers or mutate dynamic outcomes.

Recommended observation-row design:

- Source is a declared dynamic long dataset.
- `obs_var` selects exactly one long dataset `VAR`.
- Default value column is clean `VALUE`.
- Optional observed export may use `OBS_VALUE` only when explicitly declared
  and residual error created that column.
- Observation rows use `EVID = 0`, `MDV = 0`, `DV = <selected value column>`,
  `AMT = 0`, `RATE = 0`, `II = NaN`, `ADDL = NaN`, `SS = NaN`.
- Observation `CMT` should remain `0` unless a future explicit observation CMT
  policy is accepted. It must not be inferred from observable names, state
  names, labels, or `Cp = Ac / Vc`.

Recommended dose-row design:

- Dynamic dose rows may be generated only from an explicitly referenced
  `dynamic_events` artifact.
- Constant and piecewise dynamic inputs are not dose/regimen events and must
  remain excluded.
- `state_jump` rows are dose-like only when the export declaration explicitly
  maps their target state to a NONMEM numeric `CMT`.
- `infusion` rows are dose-like only when the export declaration explicitly maps
  their target input to a NONMEM numeric `CMT`.
- `AMT`, `RATE`, `DUR`, `TIME`, unit columns, `TAG`, and provenance can come
  from `dynamic_events`.
- `II`, `ADDL`, and `SS` should be blank/null in exported dynamic rows because
  dynamic regimens are already expanded. `SS` remains unsupported.
- Repeated `ii/addl` events should appear as one row per expanded occurrence,
  matching the V0.6 `dynamic_events` contract.

Required NONMEM-specific extension:

Dynamic dose rows require an explicit export-only target-to-CMT mapping. Without
that mapping, phase 2 should either emit observation-only NONMEM rows or reject
the dynamic NONMEM artifact if dose rows are requested. It must not infer `CMT`
from state order, input order, central state names, route, comments, observable
names, or labels.

Candidate syntax for a later implementation phase:

```text
dataset nonmem:
  kind = nonmem_events
  observations = observations
  obs_var = Cp
  events = dynamic_events
  value_column = VALUE
  cmt_map:
    state Ac = 1
    input u_c = 1
```

If parser support for nested maps is too large for phase 2, use an equivalent
flat, declarative, explicit spelling. The semantic requirement is explicit
target mapping, not the exact syntax above.

## 4. Dynamic PKNCA Table Design

Dynamic PKNCA export is less constrained than NONMEM because PKNCA dose rows do
not require numeric `CMT`.

Recommended concentration table:

- Source is a declared dynamic long dataset.
- `conc_var` selects exactly one long dataset `VAR`.
- Default value column is clean `VALUE`.
- Optional observed export may use `OBS_VALUE` only when explicitly declared
  and residual error created that column.
- Output schema should be `ID`, `TIME`, `CONC`, plus requested `meta_cols`.
- Unit columns may be included if the project accepts concentration unit output
  columns in this artifact; otherwise concentration units remain traceable
  through the source long dataset `UNIT` column.

Recommended dose table:

- Dose rows may be generated from an explicitly referenced `dynamic_events`
  artifact.
- `state_jump` rows map to bolus-like dose rows with `TIME`, `DOSE`, `RATE = 0`,
  and `DUR = 0` or null according to the existing LTI helper convention.
- `infusion` rows map to infusion-like dose rows with `TIME`, `DOSE`, `RATE`,
  and `DUR`.
- `END_TIME` remains provenance and is not a replacement for `DUR`.
- Unit columns should include `TIME_UNIT`, `DOSE_UNIT`, `RATE_UNIT`, and
  `DUR_UNIT` when `include_unit_cols = true`.
- `TAG`, source regimen/event, target kind/name, source order, and repeat index
  should be preserved when requested through metadata or dedicated provenance
  columns.

Candidate syntax:

```text
dataset pknca:
  kind = pknca_tables
  observations = observations
  conc_var = Cp
  events = dynamic_events
  value_column = VALUE
  meta_cols = [cohort, arm, regimen, subject_id, occasion]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
```

The existing `observations`, `conc_var`, `id_col`, `time_col`, `meta_cols`, dose
unit options, and `include_unit_cols` options are reusable. The missing pieces
are `events` and `value_column`.

## 5. Residual-Error Value-Column Policy

The conservative policy is compatible with V0.8:

- Default export value column is clean `VALUE`.
- `OBS_VALUE` is exportable only when explicitly declared.
- `OBS_VALUE` requires a residual-error declaration targeting the selected
  source dataset and variable, and the built table must contain `OBS_VALUE`.
- Exporting `OBS_VALUE` does not enable noisy metrics.
- Exporting `OBS_VALUE` does not mutate `VALUE`.
- Residual epsilon columns should not be exported unless explicitly requested
  later through metadata/provenance policy.

Required syntax extension:

```text
value_column = VALUE
```

or:

```text
value_column = OBS_VALUE
```

This is an export dataset option, not a metric option. Metric `value_column`
remains unsupported.

## 6. Dose-Event and Dynamic-Event Policy

Dynamic export must distinguish event traceability from export dose semantics.

Accepted source for dynamic event rows:

- the already accepted `dynamic_events` artifact;
- or an equivalent internal table built by the same helper, with identical
  semantics and ordering, if implementation chooses not to require the user to
  declare a separate artifact.

Recommended first implementation policy:

- Require an explicit event source reference for dose rows, for example
  `events = dynamic_events`.
- Fail clearly when the event source is missing and dose rows are required.
- Do not generate dose rows from constant or piecewise dynamic inputs.
- Do not generate dose rows from route names, regimen names, tags, labels, or
  comments.
- Do not use dynamic event amounts as systemic, apparent, bioavailable, or
  depot-effective doses.
- Do not infer `CMT`.

PKNCA can use dynamic event dose rows without `CMT`. NONMEM dose rows require
an explicit target-to-CMT mapping.

## 7. Metadata Contract

Dynamic PKNCA/NONMEM artifacts should preserve metadata only when requested
through `meta_cols`, following existing dataset behavior.

Recommended metadata candidates:

- `cohort`;
- `arm`;
- `regimen`;
- `subject_id`;
- `population_seed`;
- `covariate.<name>`;
- `eta.<name>`;
- `base_case_idx`;
- `occasion`;
- `occasion_index`;
- `occasion_start`;
- `occasion_end`;
- `occasion_time_unit`;
- `iov_eta.<effect>`;
- `iov_factor.<effect>`;
- `iov_seed.<effect>`;
- `iov_target.<effect>`.

Dynamic event provenance should be available through either requested columns or
standard dose table provenance columns:

- `TAG`;
- `TARGET_KIND`;
- `TARGET`;
- `SOURCE`;
- `SOURCE_REGIMEN`;
- `SOURCE_EVENT`;
- `SOURCE_ORDER`;
- `REPEAT_INDEX`.

Metadata inclusion should not be automatic, to avoid wide export tables and to
preserve current `meta_cols` behavior.

## 8. Parser, IR, Lowering, and Validation Impact

Existing syntax is sufficient for clean observation/concentration row selection:

- `kind = nonmem_events` or `kind = pknca_tables`;
- `observations = <long_dataset>`;
- `obs_var = <VAR>` or `conc_var = <VAR>`;
- canonical `id_col = ID`;
- canonical `time_col = TIME`;
- `meta_cols`;
- dose unit options;
- `include_unit_cols`.

Existing syntax is not sufficient for full dynamic export because it lacks:

- dynamic event source reference;
- export value-column selection;
- explicit NONMEM target-to-CMT mapping.

Recommended minimal IR additions for phase 2:

- `DatasetDecl.events: str | None`, referencing a dynamic event artifact.
- `DatasetDecl.value_column: str | None`, allowed values `VALUE` and
  `OBS_VALUE` for export artifacts only.
- a declarative CMT mapping structure for dynamic NONMEM dose rows, such as
  target kind/name to integer CMT.

Validation rules for phase 2:

- Dynamic `nonmem_events` and `pknca_tables` must reference an earlier dynamic
  long dataset through `observations`.
- The selected source variable must exist in that long dataset.
- `id_col` must be `ID` and `time_col` must be `TIME`.
- `value_column` defaults to `VALUE`.
- `OBS_VALUE` requires a matching residual-error declaration for the selected
  dataset and variable.
- Dynamic dose rows require an explicit `events` source or must be disabled by
  an explicit observation-only policy.
- The event source must be a `dynamic_events` artifact.
- Dynamic `dynamic_events` cannot be used as the observation/concentration
  source.
- PKNCA dynamic dose rows may use `state_jump` and `infusion` rows from
  `dynamic_events`.
- NONMEM dynamic dose rows require an explicit target-to-CMT map for every
  exported dynamic event target.
- Missing dose units must fail when conversion units are requested.
- `ss`, route/F/systemic-dose inference, BLQ/censoring, external execution, and
  file writing remain rejected.

Lowering should remain inert: no DataFrames, runtime objects, file paths,
external execution handles, or model calls should be stored.

## 9. Implementation Plan for V0.9 Phase 2

Recommended touch points:

- `core/scenarios/experiment_specs/ir.py`: add explicit export options for
  dynamic event source, value column, and NONMEM CMT mapping.
- `core/scenarios/experiment_specs/parser.py`: parse the minimal new options.
- `core/scenarios/experiment_specs/validator.py`: validate static option
  combinations and preserve guards.
- `core/scenarios/experiment_specs/model_binding.py`: validate dynamic long
  source variables, dynamic event artifact references, `OBS_VALUE` residual
  prerequisites, and explicit CMT maps.
- `core/scenarios/experiment_specs/lowering.py`: lower the new options inertly.
- `core/scenarios/experiment_specs/datasets.py`: extend the dynamic dataset
  branch to build `nonmem_events` and `pknca_tables`.
- `tests/test_experiment_spec_dynamic_exports.py`: add focused V0.9 export
  tests.

Implementation shape:

- Keep LTI artifact construction unchanged.
- Add dynamic-specific adapter functions in `experiment_specs/datasets.py`.
- Reuse existing table conventions and unit conversion helpers where safe.
- Do not force `DynamicRunOutcome` into LTI `ResultCase` assumptions.
- Do not call external R/PKNCA or NONMEM.
- Do not write files during `run_experiment_spec`.
- Build exports after dynamic long datasets and residual-error application, so
  explicitly selected `OBS_VALUE` is available.
- Keep summaries unchanged; dynamic export artifacts should not be summary
  sources in phase 2.

## 10. Test Plan for V0.9 Phase 2

Add focused tests for:

- dynamic PKNCA table artifact from clean long dataset;
- dynamic NONMEM observation rows from clean long dataset;
- dynamic PKNCA dose rows from explicit `dynamic_events`;
- dynamic NONMEM dose rows with explicit target-to-CMT mapping;
- rejection of dynamic NONMEM dose rows without explicit CMT mapping;
- export `value_column = OBS_VALUE` when residual error exists;
- rejection of `OBS_VALUE` without residual error;
- population dynamic export with `subject_id`, covariate, and eta metadata;
- dynamic IOV export with `occasion` and IOV metadata;
- deterministic ordering of concentration, observation, and dose rows;
- unit columns and requested unit conversion;
- source long dataset not mutated;
- summaries unaffected and unable to source dynamic export artifacts in phase 2;
- failure when dynamic dose-event information is unavailable and dose rows are
  required;
- rejection of implicit `cmt`, route, F, systemic-dose, BLQ, and censoring
  options;
- LTI `dose_events`, `nonmem_events`, and `pknca_tables` regressions unchanged;
- no external PKNCA/NONMEM execution and no runtime file writing.

Existing reusable examples:

- LTI artifact schema tests in `tests/test_experiment_spec_datasets.py`.
- Dynamic `dynamic_events` provenance tests in
  `tests/test_experiment_spec_nonlinear_hybrid.py`.
- Population metadata tests in `tests/test_experiment_spec_population_execution.py`.
- Residual-error `OBS_VALUE` tests in dynamic dataset and execution tests.
- IOV occasion metadata tests in `tests/test_experiment_spec_iov_execution.py`
  and `tests/test_experiment_spec_iov_lti_execution.py`.

## 11. Risks and Recommendations

Risks:

- Ambiguous NONMEM `CMT` semantics for dynamic states and inputs.
- Treating `dynamic_events` amounts as systemic or bioavailable doses by
  accident.
- Confusing clean `VALUE` and residual `OBS_VALUE`.
- Unit conversion mismatches between dynamic event rows and LTI dose helpers.
- Metadata explosion when population, IOV, residual error, and dynamic event
  provenance are all requested.
- Accidental summary support for export artifacts before a summary contract is
  designed.
- Accidental file writing or external PKNCA/NONMEM execution.
- Reconstructing dynamic events differently from runtime lowering.

Recommendations:

- Keep V0.9 phase 2 table-only.
- Start with dynamic PKNCA plus dynamic NONMEM observation rows and mapped dose
  rows only.
- Require explicit event source references for dynamic dose rows.
- Require explicit target-to-CMT mapping for NONMEM dynamic dose rows.
- Default to clean `VALUE`.
- Allow `OBS_VALUE` only through explicit `value_column = OBS_VALUE` and only
  when residual error is present.
- Preserve LTI export behavior unchanged.

## 12. Go/No-Go Recommendation for Implementation

Go for V0.9 phase 2 if the implementation accepts the minimal declarative
extensions identified above:

- export `value_column`;
- dynamic event source reference;
- explicit NONMEM target-to-CMT mapping.

No-go for any implementation that attempts to infer `CMT`, route, F,
systemic-dose, apparent-dose, bioavailable-dose, or depot-effective-dose
semantics from dynamic model structure, event tags, names, labels, or metadata.

V0.9 phase 2 should remain table construction only. External R/PKNCA execution,
NONMEM execution, runtime file writing, BLQ/censoring, noisy metrics, replicates,
and public route/F/cmt remapping remain deferred.
