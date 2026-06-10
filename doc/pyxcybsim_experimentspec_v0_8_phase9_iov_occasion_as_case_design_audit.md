# V0.8 Phase 9 Design Audit — Executable IOV via Occasion-as-Case

## 1. Current inert IOV implementation found in repository

The current repository already contains the V0.8 phase 5 inert IOV surface.

Inspected files:

- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/validator.py`
- `core/scenarios/experiment_specs/model_binding.py`
- `core/scenarios/experiment_specs/lowering.py`
- `core/scenarios/experiment_specs/execution.py`
- `core/scenarios/experiment_specs/cases.py`
- `core/scenarios/experiment_specs/population.py`
- `core/scenarios/experiment_specs/dynamic.py`
- `core/scenarios/study_api.py`
- `core/scenarios/study_compile.py`
- `core/scenarios/sweeps.py`
- `tests/test_experiment_spec_parser.py`
- `tests/test_experiment_spec_validator.py`
- `tests/test_experiment_spec_model_binding.py`
- `tests/test_experiment_spec_lowering.py`
- `tests/test_experiment_spec_execution.py`
- `tests/test_experiment_spec_population_execution.py`

Current source-level IR:

- `OccasionIntervalDecl(label, start, end, unit)`
- `OccasionDecl(name, intervals)`
- `IOVDistributionDecl(kind, mean, sigma)`
- `IOVEffectDecl(name, target_kind, target_name, occasion, distribution, transform, seed, metadata)`
- `ExperimentSpec.occasions`
- `ExperimentSpec.iov_effects`

Current lowered IR:

- `LoweredOccasionIntervalSpec(label, start, end, unit, provenance)`
- `LoweredOccasionSpec(name, intervals, provenance)`
- `LoweredIOVEffectSpec(name, target_parameter, occasion, distribution, mean, sigma, transform, seed, provenance)`
- `LoweredExperiment.occasion_specs`
- `LoweredExperiment.iov_effect_specs`

Current accepted syntax:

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

Current parser behavior:

- `OCCASIONS:` and `IOV:` are top-level blocks gated to `VERSION: 0.4`.
- Occasion declarations require an `intervals:` subsection.
- Intervals use `[start, end) unit` syntax.
- IOV effects support keys `target`, `occasion`, `distribution`, `transform`, and optional `seed`.
- Target syntax is `<kind> <name>`, with executable target kind currently limited by validation to `parameter`.
- Distribution syntax is `Normal(mean, sigma)`.
- Unsupported keys, duplicate names, duplicate interval labels, malformed intervals, malformed targets, unsupported distributions, and unsupported transforms are rejected.

Current static validation:

- Occasion intervals must have a time unit.
- Start and end must be finite and convertible to experiment time units.
- End must be greater than start.
- Intervals inside one occasion declaration must not overlap.
- IOV effects must reference an existing occasion declaration.
- IOV target kind must be `parameter`.
- Distribution kind must be `Normal`.
- Mean and sigma must be finite and dimensionless.
- Sigma must be non-negative.
- Transform must be `lognormal`.
- Seed, when present, must be a finite integer.
- Callable/free input syntax is rejected.

Current model-bound validation:

- IOV target parameters are validated against resolved model parameter names.
- Unknown parameter targets are rejected.
- There is no fallback to states, inputs, observables, labels, metadata, or route-like names.
- Model-bound validation does not simulate.

Current lowering:

- Occasion interval times are normalized to experiment time units.
- IOV distribution mean/sigma are lowered to floats.
- Seed is lowered to `int | None`.
- Lowered descriptors are immutable and inert.
- No RNG object, sampled eta, occasion case, dataset, metric, runtime object, model object, solver, manager, or callable is stored.

Current execution guard:

- `run_experiment_spec(...)` calls `_require_no_iov_execution(lowered)`.
- Specs with `OCCASIONS` or `IOV` currently reject execution with:

```text
IOV execution is deferred until segmented or occasion-as-case semantics are implemented.
```

## 2. Accepted executable semantics

Executable IOV in V0.8 should mean:

```text
base materialized case x occasion interval -> independent materialized case
```

Each expanded occasion case:

- is simulated independently;
- starts from the same declared `INITIAL` state policy as any other case;
- has no state carry-over from any other occasion;
- has fixed parameters for the full execution grid of that occasion case;
- carries occasion metadata and sampled IOV eta metadata;
- preserves base case metadata, population metadata, regimen metadata, residual-error compatibility, and summary compatibility.

Executable IOV is active only when `lowered.iov_effect_specs` is non-empty.

`OCCASIONS` without `IOV` should remain non-executable or explicitly rejected at execution until occasion-only metadata semantics are separately accepted. Silently treating it as a no-op would be misleading.

Occasions are not inferred. The only accepted occasion source is the explicit `OCCASIONS:` block. Dose tags, regimen names, routes, arms, cohorts, time windows, dynamic events, residual-error declarations, and dataset rows must not create occasion labels implicitly.

The first executable IOV implementation should require all IOV effects in one experiment to reference the same occasion declaration. Multiple occasion declarations may remain parseable/lowerable, but executable IOV should reject effects spanning multiple occasion sets until a Cartesian or nested occasion policy is explicitly designed.

Mathematical semantics:

```text
theta_i,o = theta_i * exp(eta_i,o)
eta_i,o ~ Normal(mu, sigma)
```

where:

- `theta_i` is the effective base parameter value for the base materialized case;
- `o` is the occasion interval label;
- `eta_i,o` is sampled independently per base case, occasion interval, and IOV effect;
- `mu` and `sigma` are dimensionless;
- `sigma = 0` is allowed and gives deterministic `eta = mu`;
- the transformed override preserves the unit of `theta_i`.

The effective base parameter value must be resolved before sampling the final override:

1. If the base materialized case already has an override for the target parameter, use that value.
2. Otherwise resolve the nominal parameter value from the already-lowered model object or resolved model contract using one narrow helper.
3. Reject if the base value cannot be resolved.
4. Reject if the lognormal target value is not a positive finite numeric or quantity-compatible parameter.

This resolver is required because current `MaterializedExperimentCase.overrides` stores only explicit override deltas; it does not store the full nominal parameter set.

## 3. Explicit non-goals

V0.8 executable IOV must not implement:

- continuous within-subject trajectories with time-varying parameters;
- segmented execution;
- state carry-over between occasions;
- automatic occasion time-window trimming;
- occasion-specific dynamic input schedules;
- occasion-specific dynamic state jumps;
- event-level IOV;
- residual-error sigma IOV;
- initial-state IOV;
- metric IOV;
- replicates;
- BLQ/censoring;
- noisy metrics or metric `value_column`;
- population summaries beyond already accepted summary artifacts;
- PKNCA/NONMEM export;
- route, `cmt`, bioavailability, systemic-dose, event-dose, or terminal extrapolation inference;
- new runners;
- new simulation managers;
- source IR mutation.

Occasion intervals are metadata and RNG indexing inputs for occasion-as-case expansion. They do not crop, shift, splice, or otherwise alter the simulation time grid.

## 4. Proposed architecture

Add a narrow IOV execution-preparation layer, preferably in a new module:

```text
core/scenarios/experiment_specs/iov.py
```

Proposed public helper:

```text
materialize_iov_occasion_cases(lowered, base_cases) -> tuple[MaterializedExperimentCase, ...]
```

Responsibilities:

- consume `LoweredOccasionSpec`, `LoweredIOVEffectSpec`, and already materialized base cases;
- sample deterministic eta values;
- compute occasion-specific parameter overrides;
- merge overrides with base case overrides;
- attach occasion and IOV metadata;
- assign final stable `CASE_IDX`;
- return immutable `MaterializedExperimentCase` objects.

Layer placement:

```text
parse/IR
-> static validation
-> model-bound validation
-> lowering
-> base case materialization
-> IOV occasion-as-case expansion
-> execution
-> datasets
-> residual error
-> metrics
-> summaries
```

Do not put IOV sampling in parser, validation, model binding, or lowering.

Do not put IOV sampling inside dataset construction, residual error, metrics, or summaries.

Execution integration:

- In `run_experiment_spec(...)`, keep current base materialization with `materialize_experiment_cases(...)`.
- If `lowered.iov_effect_specs` is non-empty, replace the current guard with `materialize_iov_occasion_cases(...)`.
- Pass expanded cases to dynamic execution.
- Keep residual error, metrics, and summaries downstream and unchanged.

Recommended first executable support:

- Support nonlinear/hybrid dynamic execution first, because `execute_dynamic_experiment(...)` already consumes `MaterializedExperimentCase` tuples directly and applies `case.overrides` plus `case.meta`.
- Support population dynamic execution in the same path because population subjects already materialize as base cases with subject metadata and subject-level parameter overrides.
- Keep `metrics_only` rejected because IOV changes simulation parameters and there are no simulated cases.
- Keep linear/LTI `run_study` execution rejected in the first executable IOV implementation unless a separate plan-level bridge is added. The current linear path executes `lowered.study_plan` through `run_study(...)`; it does not execute the post-materialized case tuple directly. Supporting LTI safely requires either an accepted study-plan occasion level bridge using existing `study_api.subjects(...)`/`MonteCarloNode`, or a separate accepted design for executing materialized case lists through existing runner APIs without adding a new runner.

This recommendation avoids hidden coupling between IOV and the existing `run_study` plan compiler.

## 5. Case materialization and metadata contract

Base case materialization remains unchanged:

- v0.2 population materialization remains the source of `subject_id`, `population_seed`, covariates, random effects, and subject parameter overrides.
- Existing cohort, arm, grid, regimen, and synthetic-root metadata remain unchanged.
- Source `ExperimentSpec` and lowered inert descriptors must not be mutated.

Expansion order:

```text
for base_case in base_cases in current order:
  for occasion interval in referenced occasion declaration order:
    create one expanded case
```

If there are multiple IOV effects referencing the same occasion declaration, all effects for the same interval are applied to the same expanded case.

Final `CASE_IDX`:

- Reassigned after expansion as zero-based contiguous indexes in final expanded-case order.
- Base case index is preserved in metadata as `base_case_idx`.

Required expanded-case metadata:

- `base_case_idx`
- `occasion_set`: occasion declaration name, for example `period`
- `occasion`: interval label, for example `occ1`
- `occasion_index`: zero-based interval order within the occasion declaration
- `occasion_start`
- `occasion_end`
- `occasion_time_unit`
- `iov_eta.<effect_name>`
- `iov_factor.<effect_name>`
- `iov_seed.<effect_name>`
- `iov_target.<effect_name>`

Population metadata preservation:

- Preserve `subject_id` and `population_seed` when present.
- Preserve `covariate.<name>` and `eta.<name>` when present.
- Preserve cohort, arm, regimen, and dose/regimen provenance metadata.

Metadata collision policy:

- Reject executable IOV if a base case already has any reserved IOV metadata key with incompatible value.
- Reserved prefixes: `iov_eta.`, `iov_factor.`, `iov_seed.`, `iov_target.`.
- Reserved scalar keys: `base_case_idx`, `occasion_set`, `occasion`, `occasion_index`, `occasion_start`, `occasion_end`, `occasion_time_unit`.
- Do not overwrite user metadata silently.

Parameter override policy:

- Occasion-specific overrides are merged after base overrides.
- If multiple IOV effects target the same parameter in one occasion case, reject in the first executable implementation. Multiplicative stacking order is scientifically ambiguous unless explicitly accepted later.
- Transformed override values must retain compatible units.

Dataset propagation:

- Built-in `CASE_IDX` will distinguish expanded occasion cases.
- `ID` continues to follow existing dataset `id_from_meta` behavior.
- Users can request `occasion`, `occasion_index`, `occasion_start`, `occasion_end`, and IOV metadata through `meta_cols`.
- Population default `ID = subject_id` means multiple occasion rows for one subject can share `ID`; users should group by both `CASE_IDX` and occasion metadata when occasion distinction matters.

## 6. RNG/reproducibility contract

IOV RNG must be independent from:

- population materialization RNG;
- residual-error RNG;
- dynamic execution;
- dataset construction;
- metric computation;
- summary construction.

Use row-local deterministic seeding. Do not use or perturb global RNG state.

Recommended effective seed derivation:

```text
stable_hash64(
  "experimentspec-iov-v1",
  experiment_name,
  experiment_version,
  effect_name,
  target_parameter,
  effect_seed_or_default,
  base_case_idx,
  subject_id_if_present,
  occasion_set,
  occasion_index,
  occasion_label,
  occasion_start,
  occasion_end
)
```

Implementation requirements:

- Use a stable hash such as SHA-256 or BLAKE2, not Python `hash(...)`.
- Convert the digest to a NumPy-compatible unsigned seed.
- Use `numpy.random.default_rng(effective_seed)` per effect and occasion case.
- Do not pass through the population RNG.
- Do not pass through the residual-error RNG.
- Same spec and seeds produce identical expanded cases, eta values, datasets, residual observations, metrics, and summaries.
- Changing an IOV effect seed changes only IOV eta values and downstream trajectories for affected cases.
- Changing a residual-error seed must not change IOV eta values.
- Changing a population seed may change base subject values and therefore trajectories, but must not change the deterministic IOV seed formula except through subject/base-case identity components.

If `seed` is omitted on an IOV effect, the base value should be deterministic with default `0` plus the stable components above. This preserves reproducibility while still encouraging explicit seeds in user-facing examples.

## 7. Validation contract

Existing static and model-bound validation should remain.

Additional executable-IOV validation should occur before simulation, after lowering and base case materialization:

- Reject executable IOV when no IOV effects are declared.
- Reject `OCCASIONS` without IOV effects at execution unless metadata-only occasions are explicitly accepted later.
- Reject IOV effects that reference more than one occasion declaration in one executable run.
- Reject duplicated IOV target parameter within the same occasion case.
- Reject reserved metadata collisions.
- Reject unresolved base parameter values.
- Reject non-positive or non-finite base parameter values for `lognormal`.
- Reject transformed parameter values that are non-finite or unit-incompatible.
- Reject unsupported distributions other than `Normal`.
- Reject unsupported transforms other than `lognormal`.
- Reject target kinds other than `parameter`.
- Reject linear/LTI IOV execution in the first executable implementation unless a tested plan-level bridge is implemented.
- Reject `metrics_only` IOV execution.
- Preserve existing guards for replicates, BLQ/censoring, noisy metrics, PKNCA/NONMEM, public `cmt`, `ss`, event-dose inference, route/F/systemic-dose inference, and terminal extrapolation.

Validation should not simulate and should not mutate source IR.

## 8. Interactions with residual error, metrics, datasets, summaries

Residual error:

- Residual error remains post-sampling.
- Residual RNG remains row-local and independent from IOV RNG.
- `VALUE` remains clean structural output from the IOV-expanded occasion case.
- `OBS_VALUE` remains observed/noisy output after residual-error application.
- Residual-error sigma parameters are not occasion-varying in V0.8.

Datasets:

- Dataset construction sees expanded cases as ordinary cases.
- `CASE_IDX` is final expanded occasion-case index.
- `ID` follows existing `id_from_meta`.
- Occasion and IOV metadata are included only when requested through `meta_cols`, except built-in `CASE_IDX`.
- No automatic time-window trimming from occasion intervals.
- No state carry-over.

Metrics:

- Metrics continue to operate on already built long datasets.
- Metrics must not inspect IOV descriptors, RNG state, or model objects.
- Default dynamic metric grouping should continue not to pool final `CASE_IDX`/`ID`.
- Users can explicitly group by occasion metadata when needed.
- No noisy metrics or `OBS_VALUE` metric consumption is introduced.

Summaries:

- Summaries consume already built datasets or metric artifacts.
- Summaries do not recompute metrics and do not inspect IOV descriptors.
- Occasion summaries are possible only when users request occasion metadata columns in datasets or when metric result tables contain occasion grouping columns.
- No inferred occasion grouping.

Dynamic compact regimens and dynamic events:

- Shared schedules remain shared across expanded occasion cases.
- Subject parameter overrides and IOV parameter overrides affect dynamics.
- Event timing, amount, rate, input, and state-jump targets do not become occasion-specific in V0.8.
- `dynamic_events` remains traceability, not a dose source for metrics.

Population:

- Population materialization runs before IOV expansion.
- Subject-level overrides define the base parameter value `theta_i`.
- IOV produces `theta_i,o` by occasion.
- Population RNG and IOV RNG remain independent.
- No population summaries are implied by IOV.

Synthetic root, cohorts, arms, grids:

- Base case metadata from the existing study plan must be preserved.
- `base_case_idx` preserves the pre-expansion identity.
- Synthetic root metadata must remain hidden from user-facing datasets, consistent with current behavior.
- Absolute dose grids and arm/cohort grids are part of base case materialization; IOV expansion occurs after those base dimensions.

## 9. Test plan for implementation phase

Parser/IR regression:

- Existing occasion and IOV parser tests continue to pass.
- Existing duplicate/malformed/unknown-key tests continue to pass.

Static/model-bound validation:

- Known parameter target accepted.
- Unknown parameter target rejected.
- State/input/observable fallback rejected.
- Multiple occasion declarations referenced by executable IOV rejected.
- Duplicate IOV target parameter in one occasion case rejected.
- Reserved metadata collision rejected.
- Unsupported execution modes rejected with clear diagnostics.

Materialization:

- `materialize_iov_occasion_cases(...)` expands `n_base * n_intervals`.
- Final `CASE_IDX` values are contiguous and deterministic.
- `base_case_idx`, `occasion`, `occasion_index`, `occasion_start`, `occasion_end`, and IOV metadata are present.
- Source `ExperimentSpec`, `LoweredExperiment`, and base cases are not mutated.
- Same seed gives identical eta values and overrides.
- Different IOV seed changes eta values and overrides.
- Changing residual seed does not change IOV eta values.
- Changing IOV seed does not change population subject draws.

Execution:

- Nonlinear dynamic IOV executes expanded occasion cases.
- Hybrid dynamic IOV executes expanded occasion cases.
- Subject-level population overrides combine with IOV effects.
- Parameter override changes trajectories when `sigma` or `mu` changes.
- `sigma = 0` gives deterministic `exp(mu)` factors.
- No state carry-over: an occasion with later interval metadata still starts from declared `INITIAL`, not a previous occasion terminal state.
- No automatic time trimming: each occasion case uses the declared execution grid.

Datasets:

- Long datasets contain one profile per expanded occasion case.
- `CASE_IDX` distinguishes occasion cases.
- Requested occasion metadata propagates through `meta_cols`.
- Requested `iov_eta.<effect>` metadata propagates through `meta_cols`.
- Dynamic `state:<name>` and `output:<observable>` remain correct.

Residual error:

- Residual error applies after IOV-expanded clean datasets.
- `VALUE` remains clean.
- `OBS_VALUE` reproducibility is independent from IOV RNG.

Metrics:

- Dynamic profile metrics compute per expanded case without pooling.
- V0.7 PK metrics compute from expanded-case long datasets.
- Metrics do not inspect IOV descriptors directly.

Summaries:

- Dataset summaries can group by `occasion` when requested in `meta_cols`.
- Metric summaries can group by occasion columns when the metric source grouped by occasion.
- Summary construction does not recompute metrics.

Guards/regression:

- Linear/LTI IOV rejected in first executable phase unless explicitly implemented and tested.
- `metrics_only` IOV rejected.
- Replicates, BLQ/censoring, noisy metrics, PKNCA/NONMEM remain rejected.
- V0.4 dynamic execution without IOV unchanged.
- V0.5 population without IOV unchanged.
- V0.6 regimens and `dynamic_events` unchanged.
- V0.7 PK metrics unchanged.
- V0.8 residual error and summaries unchanged when IOV absent.

## 10. Risks and recommendations

Risk: base parameter value resolution.

- Current case overrides may not include nominal model parameters.
- Lognormal IOV requires the effective base value.
- Recommendation: add one tested helper that resolves target values from base case overrides first, then from the already-lowered model parameter object. Reject unresolved targets.

Risk: LTI execution path mismatch.

- Dynamic execution already consumes `MaterializedExperimentCase` tuples.
- Linear/LTI execution currently uses `run_study(...)` and `lowered.study_plan`.
- Recommendation: support nonlinear/hybrid dynamic IOV first. Keep LTI IOV rejected until a plan-level bridge using existing sweep/study APIs is explicitly designed and tested.

Risk: metadata collisions.

- Occasion and IOV metadata must not overwrite user metadata.
- Recommendation: reserve explicit keys and prefixes and reject collisions.

Risk: hidden segmented semantics.

- Occasion intervals can look like time windows.
- Recommendation: diagnostics and documentation must state that intervals do not trim time grids, carry state, or splice simulations.

Risk: multiple occasion sets.

- Existing syntax can declare multiple occasion sets.
- Recommendation: first executable implementation requires all IOV effects to reference one occasion set. Defer Cartesian/nested occasion semantics.

Risk: unit handling.

- IOV eta is dimensionless but target parameter values may be unit-bearing.
- Recommendation: multiply the base parameter quantity by a dimensionless factor and validate finite compatible output.

## 11. Proposed next implementation phase

Proposed next phase:

```text
V0.8 phase 10 — executable IOV occasion-as-case materialization for nonlinear/hybrid dynamic execution
```

Implementation scope:

- Add `core/scenarios/experiment_specs/iov.py`.
- Implement deterministic IOV case expansion from lowered inert descriptors and base materialized cases.
- Replace the current execution guard only for supported nonlinear/hybrid dynamic execution.
- Preserve the guard for linear/LTI, `metrics_only`, and unsupported IOV semantics.
- Add tests for materialization, execution, datasets, residual-error coexistence, metrics, summaries, reproducibility, no state carry-over, no time trimming, and source IR immutability.

Do not implement in phase 10:

- segmented execution;
- state carry-over;
- linear/LTI IOV unless a separate plan-level bridge is accepted;
- executable IOV for metrics-only mode;
- event-level IOV;
- residual-error sigma IOV;
- replicates;
- BLQ/censoring;
- noisy metrics;
- PKNCA/NONMEM.
