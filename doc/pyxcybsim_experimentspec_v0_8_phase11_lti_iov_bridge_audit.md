# V0.8 Phase 11 Design Audit — LTI Executable IOV Bridge

## 1. Current LTI execution path

The current `.experimentspec` LTI execution path is:

```text
run_experiment_spec(...)
  -> prepare_experiment(...)
  -> lower_experiment_spec(...)
  -> run_study(lowered.model, lowered.study_plan, lowered.sim_spec, lowered.runner_spec, ...)
  -> compile_study_to_sweep_plan(...)
  -> build_case_preprocessor(...)
  -> run_plan(...)
  -> generate_cases(...)
  -> optional preprocess_cases_inherit_dose_events(...)
  -> run_cases(...)
  -> ResultCase / FailedCase outcomes
  -> dataset artifacts
  -> metric artifacts
  -> summary artifacts
```

Key implementation points:

- `core/scenarios/experiment_specs/lowering.py` lowers `.experimentspec` study declarations into the existing `StudyPlan`, `SimSpec`, and `RunnerSpec` objects.
- `core/scenarios/study_api.py::run_study(...)` is a thin facade. It compiles the `StudyPlan`, builds the dose-event preprocessor, resolves runner auto-grouping, and delegates to `core.scenarios.runners.run_plan(...)`.
- `core/scenarios/runners.py::run_plan(...)` generates `core.scenarios.sweeps.Case` objects, optionally applies the case preprocessor, and delegates to `run_cases(...)`.
- `core/scenarios/runners.py::run_cases(...)` already executes a pre-generated sequence of `sweeps.Case` objects through the same manager dispatch, override validation, grouped dose-event input compilation, error handling, and `ResultCase` / `FailedCase` outcome shape.
- `core/scenarios/preprocess.py::preprocess_cases_inherit_dose_events(...)` is the important StudyPlan-derived preprocessing stage for LTI dose semantics. It resolves inherited `dose_events_*` and `dose_input_options_*` metadata into final `case.meta["dose_events"]` and `case.meta["dose_input_options"]`.
- LTI dataset construction in `core/scenarios/experiment_specs/datasets.py` expects ordinary runner outcomes. Long datasets use `core.scenarios.datasets.outcomes_to_long_dataframe(...)`; dose-event, NONMEM-event, and PKNCA-table artifacts consume the same `ResultCase.case.meta` convention.
- LTI metric construction in `core/scenarios/experiment_specs/metrics.py` consumes built dataset artifacts, dose-event artifacts, outcomes, and the `materialized_cases` tuple. Matrix metrics can reconstruct case-specific matrices using the materialized cases.

## 2. Current dynamic executable IOV path

V0.8 phase 10 introduced `core/scenarios/experiment_specs/iov.py`.

The current dynamic path is:

```text
lower_experiment_spec(...)
  -> materialize_experiment_cases(...)
  -> materialize_iov_occasion_cases(...)
  -> execute_dynamic_experiment(...)
  -> dynamic datasets
  -> residual error
  -> metrics
  -> summaries
```

Important properties:

- The source `ExperimentSpec`, lowered descriptors, and base `MaterializedExperimentCase` objects are not mutated.
- `MaterializedExperimentCase` objects are expanded in deterministic order:

```text
for base_case in base materialized order:
  for interval in referenced occasion declaration order:
    emit expanded case
```

- Final expanded cases get contiguous `case_idx` values.
- `base_case_idx`, occasion metadata, and IOV eta/factor/seed metadata are added to case metadata.
- IOV parameter values are sampled using deterministic SHA-256-derived seeds and a row-local NumPy RNG.
- Base parameter resolution is base-case override first, then the lowered model parameter object.
- The helper rejects LTI, `metrics_only`, multiple occasion sets, duplicate IOV targets, and reserved metadata collisions for the current executable scope.

## 3. Materialized-case bridge feasibility

The materialized-case bridge is feasible and should be preferred for V0.8 phase 12.

`MaterializedExperimentCase` contains the information needed for LTI execution after `materialize_experiment_cases(...)` has run:

- parameter overrides;
- final case metadata;
- preprocessed `dose_events`;
- preprocessed `dose_input_options`;
- regimen, arm, cohort, and synthetic-root metadata;
- population subject metadata and subject-level parameter overrides;
- absolute-dose-grid metadata;
- experiment provenance metadata supplied through `base_meta`.

The crucial point is that `materialize_experiment_cases(...)` already uses the same StudyPlan compilation and case preprocessor as `run_study(...)`:

```text
compile_study_to_sweep_plan(lowered.study_plan)
build_case_preprocessor(lowered.study_plan)
generate_cases(...)
preprocessor(generated)
```

Therefore a phase 12 LTI IOV bridge can safely avoid duplicating StudyPlan semantics:

```text
base_cases = materialize_experiment_cases(lowered, base_meta=base_meta)
expanded_cases = materialize_iov_occasion_cases(lowered, base_cases)
sweep_cases = convert expanded MaterializedExperimentCase -> sweeps.Case
outcomes = run_cases(lowered.model, sweep_cases, lowered.sim_spec, lowered.runner_spec, ...)
```

This route preserves the accepted StudyPlan compiler, absolute dose grids, dose-event inheritance, and population materialization while giving IOV the same occasion-as-case meaning used by dynamic execution.

## 4. Required conversion or execution bridge

Phase 12 should add a small LTI execution bridge rather than modifying `run_study(...)`.

Recommended helper:

```text
core/scenarios/experiment_specs/lti_cases.py
```

or a focused function inside `execution.py` if the helper stays tiny.

Recommended responsibilities:

```text
materialized_case_to_sweep_case(case: MaterializedExperimentCase) -> sweeps.Case
execute_lti_materialized_cases(lowered, materialized_cases) -> tuple[RunOutcome, ...]
```

Conversion is straightforward:

```text
sweeps.Case(
  overrides=dict(materialized_case.overrides),
  meta=dict(materialized_case.meta)
)
```

Phase 12 should not run the StudyPlan preprocessor again. By the time a `MaterializedExperimentCase` exists, dose-event inheritance has already resolved. Re-running preprocessing could duplicate or transform dose metadata incorrectly.

The bridge should call `run_cases(...)`, not `run_plan(...)`, because cases are already materialized and IOV-expanded:

```text
run_cases(
  lowered.model,
  converted_cases,
  lowered.sim_spec,
  lowered.runner_spec,
  return_params=lowered.spec.execution.return_params,
  auto_group_by_events=resolve_runner_auto_grouping(lowered.study_plan.execution),
)
```

`run_cases(...)` already preserves:

- model manager dispatch;
- linear `SimulationManager`;
- `RunnerSpec.variant`;
- override validation through `_validated_param_overrides`;
- automatic dose-event grouping;
- input compilation from dose events and `InputOptions`;
- `return_params`;
- fallback error handling;
- `ResultCase` and `FailedCase` outcome shape.

The bridge should set or override an execution-only `case_id` in converted `sweeps.Case.meta` to a deterministic final expanded-case identifier. Current base `case_id` is generated before IOV expansion, so multiple occasion cases from one base case can otherwise share a runner tag. This should be done only in the converted `sweeps.Case` metadata, not by mutating the immutable materialized case.

Recommended conversion metadata:

```text
case_id = str(materialized_case.case_idx)
CASE_IDX = materialized_case.case_idx
```

`CASE_IDX` is useful for LTI datasets and metric matching if downstream table builders can surface it through `meta_cols`. This does not change source IR or lowered descriptors.

## 5. Parameter-resolution policy

Use the same policy as dynamic IOV:

1. If the base materialized case has an override for the target parameter, use that as `theta_i`.
2. Otherwise resolve the nominal value from `lowered.model.params`.
3. Preserve units by multiplying the original value by the dimensionless lognormal factor.
4. Reject unresolved, non-scalar, non-finite, or non-positive base values.
5. Reject transformed values that are non-scalar or non-finite.
6. Do not silently create new parameters.

This can reuse `materialize_iov_occasion_cases(...)` unchanged if LTI support is enabled in its execution-mode guard. The helper is already model-kind-agnostic except for its current guard.

Recommended phase 12 adjustment:

- Split the current phase-10 guard into:
  - a generic occasion-as-case expansion validator;
  - dynamic-specific execution support checks;
  - LTI-specific execution support checks.

The RNG, metadata, duplicate-target, multiple-occasion-set, and parameter-resolution logic should stay shared.

## 6. Metadata and ordering contract

LTI executable IOV should use the same metadata contract as dynamic IOV:

- final `CASE_IDX` reassigned after expansion;
- `base_case_idx`;
- `occasion_set`;
- `occasion`;
- `occasion_index`;
- `occasion_start`;
- `occasion_end`;
- `occasion_time_unit`;
- `iov_eta.<effect>`;
- `iov_factor.<effect>`;
- `iov_seed.<effect>`;
- `iov_target.<effect>`.

Existing metadata must be preserved:

- `subject_id`;
- `population_seed`;
- `covariate.<name>`;
- `eta.<name>`;
- cohort;
- arm;
- regimen;
- absolute-dose-grid metadata;
- synthetic-root metadata;
- dose events;
- input options.

Ordering should match dynamic IOV:

```text
for each base LTI case in materialized order:
  for each occasion interval in declaration order:
    emit one expanded LTI case
```

Multiple IOV effects can apply to one expanded case only if all effects reference the same occasion set and target distinct parameters. Multiple occasion sets and duplicate target parameters should remain rejected initially.

Occasion intervals remain metadata and RNG indexing inputs only. They must not trim, shift, segment, crop, or splice LTI trajectories.

## 7. Interactions with datasets, metrics, summaries, and residual error

### Datasets

Long LTI datasets should continue to be built from ordinary `ResultCase` outcomes. Requested occasion and IOV metadata should propagate through existing `meta_cols` mechanisms after the converted `sweeps.Case` metadata carries those keys.

Dose-event artifacts should continue to reflect the same case metadata and the same preprocessed `dose_events`. IOV does not change dose timing, amount, `cmt`, rate, route-like metadata, or input options.

NONMEM and PKNCA table construction may continue as table export for LTI experiments where already supported. Phase 12 must not add dynamic PKNCA/NONMEM export and must not change public `cmt` semantics.

### Metrics

Dataset/profile metrics should work after LTI IOV because they consume built long datasets.

Matrix/LTI metrics need careful tests. The implementation already passes `materialized_cases` to matrix metric construction, and `_compute_matrix_metric(...)` is case-aware. Phase 12 should verify that matrix metrics compute one row per expanded occasion case or reject clearly if the current matrix metric schema cannot represent occasion-expanded rows safely.

Moment metrics that pair profiles with dose-event artifacts need explicit tests. Since IOV creates repeated occasion cases with identical dose-event schedules but different parameter overrides, dose matching should include stable case/metadata keys when available. Phase 12 should require occasion metadata in `meta_cols` for tests that summarize or match by occasion.

### Residual error

Residual error remains a post-sampling observation layer. LTI IOV changes clean simulation trajectories before dataset construction; residual error then writes `OBS_VALUE` without mutating clean `VALUE`.

IOV RNG and residual RNG must remain independent. Changing the IOV seed may change clean `VALUE`, but it must not change residual epsilon draws for equivalent row identity if the residual seed and row keys are unchanged.

### Summaries

Summaries should consume already built datasets and metric artifacts. They should not inspect IOV descriptors, recompute metrics, or invoke runners. Grouping by `occasion` should work when the source dataset or metric table includes the occasion metadata.

## 8. Unsupported modes and guards

Phase 12 should accept LTI executable IOV only for:

```text
linear/LTI model
EXECUTION.mode = simulation
ordinary run_cases-compatible LTI execution
```

Still reject:

- `metrics_only` with IOV;
- `OCCASIONS` without IOV effects;
- multiple executable occasion sets;
- duplicate IOV target parameters;
- unsupported transforms other than `lognormal`;
- unsupported distributions other than `Normal`;
- unresolved base parameter values;
- non-positive lognormal base parameters;
- reserved metadata collisions;
- segmented simulation;
- state carry-over;
- time-window trimming;
- hidden occasion inference;
- route/F/systemic-dose inference;
- public `cmt` remapping beyond existing LTI dose-event semantics;
- replicates;
- BLQ/censoring;
- noisy metrics;
- dynamic PKNCA/NONMEM export;
- mutation of source IR or lowered descriptors.

Dynamic executable IOV tests must continue to pass unchanged.

## 9. Test plan for phase 12

Recommended tests:

- LTI executable IOV no longer rejects for a valid LTI simulation spec.
- Expanded case count equals `base_cases * occasion_intervals`.
- Converted `sweeps.Case` outcomes preserve `ResultCase` / `FailedCase` shapes.
- Final expanded `materialized_cases` have deterministic final `case_idx`.
- Converted runner case metadata includes deterministic `case_id` and `CASE_IDX`.
- Occasion and IOV metadata propagate to long datasets via `meta_cols`.
- Occasion and IOV metadata propagate to dose-event artifacts when requested.
- Profile metrics compute after LTI IOV expansion.
- Summaries can group by `occasion`.
- Matrix metrics either compute per expanded occasion case or reject with a precise diagnostic.
- Moment metrics with dose-event artifacts still match profiles and dose rows deterministically.
- Absolute dose grid plus IOV works and preserves dose grid metadata.
- Population plus IOV works if subject-level overrides resolve base parameter values safely.
- Residual error plus IOV works; `VALUE` remains clean and `OBS_VALUE` remains post-sampling.
- Repeated run with same IOV seed gives identical eta values, overrides, outcomes, datasets, metrics, and summaries.
- Changing IOV seed changes eta values and affected trajectories.
- Population materialization is not perturbed by IOV.
- Source `ExperimentSpec`, `LoweredExperiment`, and base `MaterializedExperimentCase` objects are not mutated.
- No state carry-over: each occasion case starts from declared LTI initial state.
- No automatic time-window trimming: each occasion case uses the declared LTI time grid.
- Existing dynamic IOV tests continue passing.
- Existing V0.1-V0.8 regression tests continue passing.

## 10. Risks and recommendations

Risk: duplicate preprocessing.

- If phase 12 calls `run_plan(...)` after materializing cases, StudyPlan generation and dose preprocessing may run twice.
- Recommendation: call `run_cases(...)` with converted cases and do not pass a case preprocessor.

Risk: duplicate base `case_id` values after expansion.

- Base `case_id` is generated before occasion expansion.
- Recommendation: conversion to `sweeps.Case` should set execution-only `case_id = str(final_case_idx)` and preserve `base_case_idx`.

Risk: matrix metric schema ambiguity.

- Matrix metrics can be case-aware, but expanded occasion metadata must be represented clearly.
- Recommendation: phase 12 should test matrix metrics explicitly and reject only if the existing table schema cannot preserve expanded-case identity.

Risk: dose/profile moment matching.

- Expanded occasion cases may have the same `ID`, arm, regimen, and dose rows.
- Recommendation: encourage `CASE_IDX` and `occasion` metadata in datasets/dose artifacts where moment matching depends on expanded-case identity. Add tests for matching stability.

Risk: unit loss in parameter overrides.

- IOV should multiply the original parameter value by a dimensionless factor, preserving Pint units where present.
- Recommendation: reuse the shared IOV helper and add LTI unit-bearing parameter tests.

Risk: hidden semantics around occasion intervals.

- Intervals look like simulation windows but are not windows in occasion-as-case semantics.
- Recommendation: diagnostics and tests must state no carry-over and no trimming.

## 11. Go/no-go recommendation for V0.8 phase 12

Go for V0.8 phase 12 using the materialized-case bridge.

Preferred implementation route:

```text
prepare/lower
  -> materialize_experiment_cases(lowered, base_meta=...)
  -> materialize_iov_occasion_cases(lowered, base_cases)
  -> convert expanded MaterializedExperimentCase to sweeps.Case
  -> run_cases(...)
  -> existing dataset/metric/summary construction
```

Required code touch points for phase 12:

- `core/scenarios/experiment_specs/iov.py`: generalize the execution guard so LTI simulation can use the shared expansion helper.
- `core/scenarios/experiment_specs/execution.py`: route LTI IOV specs through the materialized-case bridge instead of `run_study(...)`.
- Optional focused helper module such as `core/scenarios/experiment_specs/lti_cases.py`.
- Tests covering LTI IOV execution, dataset metadata, dose-event artifacts, metrics, summaries, residual error, population, absolute dose grids, and regressions.

StudyPlan expansion should remain a fallback only. The current repository already has a stable lower-level case runner, and `materialize_experiment_cases(...)` already preserves the relevant StudyPlan compilation semantics.

