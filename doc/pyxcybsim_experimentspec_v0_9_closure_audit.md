# V0.9 Closure Audit - Dynamic PKNCA/NONMEM Table Artifacts

## 1. Final V0.9 Capabilities

V0.9 extends `.experimentspec` dynamic nonlinear/hybrid table artifact construction to support declared `pknca_tables` and `nonmem_events` artifacts from already built dynamic artifacts.

The accepted dynamic export pipeline is:

```text
dynamic execution outcomes
  -> dynamic long dataset
  -> explicit dynamic_events dataset/artifact
  -> declared pknca_tables / nonmem_events artifacts
  -> DataFrames only
```

V0.9 is table construction only. It does not execute R/PKNCA, execute NONMEM, write files during `run_experiment_spec`, alter simulation semantics, introduce BLQ/censoring, add noisy metrics, or add metric `value_column`.

The implemented dynamic export options are:

```text
value_column = VALUE | OBS_VALUE
events = <dynamic_events dataset>
target_cmt = {u_c: 1}
```

`value_column` defaults to clean `VALUE`.

## 2. Dynamic PKNCA Artifact Contract

A dynamic PKNCA declaration uses:

```text
dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = VALUE
```

The source `observations` must be an earlier dynamic long dataset. The source `events` must be an earlier `dynamic_events` artifact. Hidden event discovery is not supported.

The artifact kind remains `pknca_tables` and exposes:

- `conc`: concentration/profile rows with `ID`, `TIME`, `CONC`, and requested `meta_cols`.
- `dose`: dynamic event dose rows with `ID`, `TIME`, `DOSE`, `RATE`, `DUR`, optional unit columns, and requested `meta_cols`.

`CONC` is copied from the selected `value_column` for rows where `VAR == conc_var`. The source long dataset and source `dynamic_events` artifact are copied from, not mutated.

Dose rows are constructed only from explicit dynamic event fields. No systemic dose, apparent dose, bioavailable dose, depot-effective dose, route transformation, or dose normalization is inferred.

## 3. Dynamic NONMEM Artifact Contract

A dynamic NONMEM declaration uses:

```text
dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  value_column = VALUE
  target_cmt = {u_c: 1}
```

The artifact kind remains `nonmem_events` and exposes table key `events`.

Observation rows are built from the selected long dataset rows where `VAR == obs_var`:

- `EVID = 0`
- `MDV = 0`
- `DV = selected value_column`
- `AMT = 0`
- `RATE = 0`
- `DUR = 0`
- `II`, `ADDL`, and `SS` are null
- requested metadata are preserved

The implementation uses `CMT = 0` for dynamic observation rows. This is a table-only placeholder convention and is not a promise that the table can be executed by every NONMEM control stream without an explicit model/control-stream mapping. V0.9 deliberately does not add `obs_cmt`.

Dose rows are built from the explicit dynamic events source. Dynamic NONMEM dose rows require a complete `target_cmt` map from dynamic event target names to positive integer CMT values. Missing mappings and unused mappings are rejected. CMT is not inferred from state names, input names, output names, route names, comments, labels, or model equations.

## 4. `VALUE` / `OBS_VALUE` Policy

Export `value_column` is local to PKNCA/NONMEM table artifacts.

- `VALUE` is the clean sampled/interpolated value and remains the default.
- `OBS_VALUE` requires explicit `value_column = OBS_VALUE`.
- `OBS_VALUE` is accepted only when a matching `RESIDUAL_ERROR` declaration targets the source long dataset and selected variable.
- Residual error does not mutate clean `VALUE`.
- Existing metrics continue to use their accepted clean input policy.
- Metric `value_column` remains rejected/reserved for a future noisy metric policy.

## 5. Dynamic Event Source and `target_cmt` Policy

Dynamic exports require:

```text
events = <dynamic_events dataset>
```

The referenced artifact must be declared earlier and must have `kind = dynamic_events`.

The `target_cmt` parser accepts only explicit inline maps of target names to positive integer CMT values:

```text
target_cmt = {u_c: 1, depot: 2}
```

Empty maps, duplicate keys, malformed names, non-integer values, zero, negative values, and expression-like values are rejected. This grammar is intentionally narrow and does not introduce general expression parsing.

For dynamic NONMEM, the set of `target_cmt` keys must match the dynamic event targets in the source artifact. For dynamic PKNCA, `target_cmt` is not required.

## 6. Metadata Contract

Dynamic export tables preserve only requested `meta_cols` plus canonical required columns.

The export path supports existing V0.8 metadata when requested, including:

- `cohort`
- `arm`
- `regimen`
- `subject_id`
- `population_seed`
- `covariate.<name>`
- `eta.<name>`
- `base_case_idx`
- `occasion`
- `occasion_index`
- `occasion_start`
- `occasion_end`
- `occasion_time_unit`
- `iov_eta.<effect>`
- `iov_factor.<effect>`
- `iov_seed.<effect>`
- `iov_target.<effect>`

Metadata are copied through table construction and do not change IOV, population, residual-error, metric, or summary semantics.

## 7. LTI Regression Status

The existing LTI export path remains the ordinary table artifact path:

- `long`
- `dose_events`
- `nonmem_events`
- `pknca_tables`

Dynamic-only options `events`, `value_column != VALUE`, and `target_cmt` remain rejected for LTI export declarations. LTI `nonmem_events` and `pknca_tables` continue to use existing `DoseEvent`-based table helpers and do not require `events = dyn_events`.

## 8. Unsupported/Deferred Features

V0.9 does not implement:

- external R/PKNCA execution
- NONMEM execution
- file writing during `run_experiment_spec`
- BLQ/censoring
- noisy metrics
- metric `value_column`
- public route/F/bioavailability/systemic-dose/apparent-dose/depot-effective-dose inference
- public `cmt` remapping beyond explicit dynamic NONMEM `target_cmt` for dose rows
- dose normalization
- event-based dose selectors
- safe algebraic expressions
- `obs_cmt`

## 9. Test Coverage Summary

Focused V0.9 coverage includes:

- dynamic PKNCA tables from clean `VALUE`
- dynamic NONMEM event tables from clean `VALUE`
- explicit `events = <dynamic_events>` required
- dynamic NONMEM `target_cmt` required
- missing and unused target mappings rejected
- no CMT inference from names
- `OBS_VALUE` accepted only with matching residual error
- source long and dynamic event artifacts remain unmutated
- subject/occasion metadata propagation
- IOV dynamic export metadata propagation
- LTI export regression coverage
- malformed `target_cmt` map syntax rejected

## 10. Known Technical Debt

Remaining work is intentionally deferred:

- `obs_cmt` or executable NONMEM-control mapping policy
- dynamic PKNCA/NONMEM file export commands
- external R/PKNCA or NONMEM execution
- BLQ/censoring
- noisy metric policy
- event-based dose selectors
- safe algebraic expressions
- richer route/CMT mapping semantics

## 11. Recommendation for V0.9 Closure

V0.9 is recommended for closure if the focused dynamic export tests, the relevant experiment-spec regression suite, Ruff checks, `git diff --check`, and repository status checks pass.

The implemented contract is conservative and aligned with the accepted V0.9 phase 1 audit: dynamic exports are explicit, table-only, metadata-preserving, and do not infer PK semantics.

## 12. Recommended Next Roadmap Step

The recommended next roadmap step is:

```text
V0.9.1 - safe algebraic expressions design audit
```

That phase should remain design-first and should not retroactively change V0.9 dynamic export semantics.
