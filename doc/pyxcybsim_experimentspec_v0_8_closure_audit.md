# V0.8 Closure Audit - `.experimentspec`

## 1. Final V0.8 Capabilities

V0.8 closes the `.experimentspec` population-observation layer around the
already accepted dynamic, regimen, event-artifact, and PK metric work:

- Dynamic nonlinear and hybrid execution remains supported through the existing
  dynamic runtime path.
- Linear/LTI execution remains supported through the existing study/sweep
  infrastructure.
- Residual error is parsed, validated, lowered, and applied as a post-sampling
  observation layer on long datasets.
- Population summaries are parsed, validated, lowered, and built from already
  available dataset or metric artifacts.
- IOV declarations are parsed, validated, lowered, and executable through
  occasion-as-case semantics for nonlinear, hybrid, and linear/LTI simulation.
- LTI executable IOV uses the materialized-case bridge and `run_cases`; ordinary
  non-IOV LTI execution continues to use the pre-existing study execution path.

No V0.8 feature changes model builders, solvers, input compilation semantics,
state-jump semantics, residual-error-free `VALUE` rows, or metric formulas.

## 2. Final Execution Ordering

The accepted ordering is:

1. Parse `.experimentspec` declarations.
2. Run static validation.
3. Resolve model contracts and run model-/dataset-/metric-bound validation.
4. Lower declarations into inert descriptors.
5. Materialize base experiment cases, including population subjects when present.
6. Expand materialized cases by IOV occasions when executable IOV is declared.
7. Execute simulation or `metrics_only`:
   - nonlinear/hybrid dynamic simulation uses the dynamic execution path;
   - linear/LTI without IOV uses the ordinary study path;
   - linear/LTI with IOV converts expanded materialized cases to sweep cases and
     calls `run_cases`;
   - `metrics_only` with IOV is rejected.
8. Build dataset artifacts from execution outcomes.
9. Apply residual error to built long dataset rows when declared.
10. Build metric artifacts from built datasets or LTI model results according to
    existing metric contracts.
11. Build summary artifacts from existing dataset and metric artifacts.

This ordering preserves the scientific boundaries: IOV occurs before
simulation; residual error occurs after clean dataset construction; metrics
continue to consume their accepted clean or explicitly declared sources; and
summaries consume already built artifacts only.

## 3. Residual-Error Contract

Residual error is a dataset observation layer, not a simulation layer.

- It applies only to explicitly targeted long dataset variables.
- `VALUE` remains the clean sampled or interpolated value.
- Residual-enabled long datasets add `OBS_VALUE`, `OBS_UNIT`,
  `RESIDUAL_MODEL`, `RESIDUAL_SEED`, `EPS_ADD`, `EPS_PROP`, and `EPS_LOG`.
- Non-targeted rows in the same residual-enabled dataset use
  `OBS_VALUE = VALUE` and null residual metadata/epsilon columns.
- Supported kinds are `none`, `additive`, `proportional`, `combined`, and
  `lognormal`.
- Residual RNG is deterministic and row-local, and does not perturb simulation,
  population, or IOV RNG streams.
- Metrics do not consume `OBS_VALUE` in V0.8.

## 4. Summary Contract

Summaries are artifact consumers only.

- Dataset summaries require `source = dataset <name>`, an explicit `variable`,
  explicit `group_by`, and explicit `statistics`.
- Metric summaries require `source = metric <name>`, explicit `group_by`, and
  explicit `statistics`.
- Dataset summaries default to clean `VALUE`; `OBS_VALUE` requires
  `value_column = OBS_VALUE` and a matching residual-error target.
- Metric summaries do not accept `variable` or `value_column`.
- Supported statistics are `n`, `mean`, `sd`, `median`, `p05`, and `p95`.
- Summary construction does not recompute metrics, mutate datasets, call models,
  or call solvers.
- Summary declaration order, group order, and statistic column order are
  deterministic.

## 5. Executable IOV Contract

Executable IOV uses occasion-as-case semantics only:

```text
base materialized case x occasion interval
  -> independent materialized case
  -> fixed occasion-specific parameter overrides
  -> ordinary simulation
```

The accepted IOV syntax declares explicit occasion intervals and parameter IOV
effects:

```text
OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 7) day
    occ2 = [7, 14) day

IOV:
effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
```

Accepted executable behavior:

- Target kind is model parameter only.
- Distribution is `Normal(mu, sigma)` only.
- Transform is `lognormal` only.
- Parameter override is `theta_i,o = theta_base * exp(eta_i,o)`.
- Base parameter resolution uses case override first, then the lowered model
  parameter object when safely available.
- Unsupported or ambiguous parameter resolution is rejected.
- One executable occasion set is supported per run.
- Multiple IOV effects on the same target parameter are rejected.

Explicit non-goals remain segmented execution, state carry-over, time-window
trimming, event-level IOV, input/event/initial-state IOV, residual-error sigma
IOV, metric IOV, and hidden occasion inference.

## 6. LTI Materialized-Case Bridge Contract

LTI executable IOV follows the accepted materialized-case bridge:

```text
lower_experiment_spec
  -> materialize_experiment_cases
  -> materialize_iov_occasion_cases
  -> materialized_case_to_sweep_case
  -> run_cases
  -> existing datasets, metrics, and summaries
```

Important properties:

- Non-IOV LTI specs continue to use the ordinary study execution path.
- IOV LTI specs do not route through `run_study` or `run_plan`.
- The bridge does not duplicate StudyPlan compilation semantics; base case
  materialization remains the source of case metadata, overrides, and dose
  preprocessing.
- Converted sweep cases use copied overrides and metadata.
- Final `CASE_IDX` and execution case IDs are assigned in expanded execution
  order.
- Existing LTI dose-event artifacts, long datasets, metrics, residual error, and
  summaries consume the expanded outcomes through their ordinary contracts.

## 7. Unsupported and Deferred Features

The following remain intentionally unsupported after V0.8:

- segmented execution;
- state carry-over between occasions;
- automatic time-window trimming;
- hidden occasion inference;
- route, bioavailability, systemic-dose, event-dose, or public `cmt` inference;
- executable PKNCA/NONMEM or dynamic PKNCA/NONMEM export;
- replicates;
- BLQ/censoring;
- noisy metrics and metric `value_column`;
- population-model wrappers;
- safe algebraic expressions;
- broader IOV target kinds;
- population summary semantics beyond explicit artifact summaries.

## 8. Test Coverage Summary

V0.8 coverage is distributed across focused and regression tests:

- residual-error parsing, validation, application, reproducibility, metrics
  isolation, and population interaction;
- summary parsing, validation, lowering, dataset summaries, metric summaries,
  clean/observed value policy, and ordering;
- inert IOV parsing, validation, model-bound validation, lowering, and guards;
- dynamic executable IOV case expansion, metadata, reproducibility, residual
  coexistence, summaries by occasion, and no source/base-case mutation;
- LTI executable IOV bridge execution, metadata, dose-event artifacts,
  reproducibility, residual coexistence, summaries by occasion, metrics, absolute
  dose grids, population cases, and ordinary non-IOV path preservation;
- regression coverage for V0.4 dynamic execution, V0.5 population execution,
  V0.6 dynamic regimens and `dynamic_events`, V0.7 PK metrics, and LTI
  v0.1-v0.3 behavior.

## 9. Known Technical Debt

- Executable IOV is occasion-as-case only; segmented within-subject execution is
  not designed or implemented.
- Matrix and moment metric behavior over expanded LTI IOV cases should remain
  covered as metric use cases grow.
- Dynamic PKNCA/NONMEM export still needs a separate design because dynamic
  `dynamic_events` are traceability artifacts, not automatic dose references.
- Noisy metric policy and metric `value_column` remain deferred.
- Replicates, BLQ/censoring, broader IOV targets, and population-model wrappers
  remain out of scope.
- Public `cmt` mapping, route/F inference, and event-based explicit dose
  selectors remain deferred.

## 10. Recommendation for V0.9 Entry

V0.8 is recommended for closure provided the phase 13 validation suite remains
green. The next roadmap entry should be:

```text
V0.9 - dynamic PKNCA/NONMEM export design audit
```

V0.9 should begin with a design audit rather than implementation, because export
requires explicit public dose/event semantics, observation pairing, units, route
metadata, and `cmt`/target mapping policy without violating the accepted
dynamic-event and PK-metric guards.
