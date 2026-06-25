# PyxCybSim External Stochastic Population Design

Phase 23 designs stochastic population support for the external model layer
under `core.models_mo`. It is documentation-only and does not add production
population, sampling, execution, direct OM batch, input trajectory,
PKNCA/NONMEM, or `.experimentspec` behavior.

The architectural rule remains:

```text
External execution remains external.
```

External population contracts may later be orchestrated by declarative layers,
but they must not be silently converted into internal PyxCybSim scenario
execution objects.

## 1. Current External-Layer Baseline

Implemented external execution and normalization contracts include:

- `ExternalCaseSpec`: one FMU-oriented external case with `fmu_path`, time
  grid, requested outputs, parameter overrides, start-value overrides,
  backend options, case metadata, and provenance.
- `ExternalBatchSpec`: an ordered collection of `ExternalCaseSpec` cases with
  shared requested outputs, shared backend options, metadata, provenance, and
  `ExternalExecutionPolicy`.
- `ExternalExecutionPolicy`: current external batch policy with fail-fast,
  preserve-order, and maximum-case limits.
- `ExternalFailedCase`: external-only failure record for one failed case.
- `ExternalBatchResult`: external-only success/failure collection with
  outcomes, failures, diagnostics, case order, and provenance.
- `ExternalStudyDefinition`: pure programmatic FMU-oriented study definition
  that lowers deterministic case definitions to external cases/batches.
- `ExternalPopulationSpec`: current deterministic external population
  declaration with explicit subjects, covariates, replicates, and
  random-variable placeholders, lowering to FMU-oriented case definitions.
- `ExternalSimulationOutcome`: shared normalized result object consumed by
  bridge, metrics, and exports.
- FMU path:

```text
FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
```

- direct OM path:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

Implemented downstream external contracts include:

- `external_dataset_bridge`, which maps external outcomes or external batch
  results into explicit long/wide tables with user-selected metadata columns;
- `external_timeseries_metrics`, which consumes bridged long tables;
- `external_exports`, which writes external long/wide/metadata/diagnostics
  artifacts and manifests.

Important baseline limits:

- current `ExternalCaseSpec`, `ExternalBatchSpec`, `ExternalStudyDefinition`,
  and `ExternalPopulationSpec` are implemented with FMU-shaped case lowering;
- direct OM is single-run oriented and has no direct OM batch runner;
- existing external population support is deterministic/materialized from
  explicit subjects/replicates, not stochastic sampling;
- internal `.experimentspec` population code has useful reproducibility
  concepts but must remain separate from the external layer.

## 2. Design Goals

External stochastic population support should provide:

- backend-neutral population definitions;
- deterministic reproducibility;
- clear subject identity;
- no hidden scenario conversion;
- deterministic covariates;
- random-variable declarations;
- parameter and start-value materialization;
- clear separation between sampling and execution;
- compatibility with FMU/FMPy and direct OM paths;
- downstream compatibility with dataset bridge, metrics, exports, future
  PKNCA/NONMEM exports, and future `.experimentspec` integration.

The design must separate:

```text
population design
population materialization
population execution
population datasets/metrics
future declarative .experimentspec integration
```

## 3. Non-Goals

Phase 23 does not implement:

- production runtime or population code;
- stochastic execution engine;
- random sampling runtime;
- direct OM batch execution;
- direct OM input trajectories;
- parallel execution;
- PKNCA/NONMEM export;
- `.experimentspec` parser, IR, validation, lowering, or execution changes;
- `core.scenarios` integration;
- conversion to `SimResult`, `ResultCase`, `RunOutcome`, or internal
  `FailedCase`;
- PyFMI support;
- direct edits under `CybSim/`.

## 4. Population Abstraction

The external stochastic population layer should refine the existing
`ExternalPopulationSpec` family while keeping the public contract pure and
backend-neutral.

Recommended concepts:

- `ExternalStochasticPopulationSpec`: owns the population identity,
  sampling policy, covariate declarations, random variables, materialization
  rules, default metadata, provenance, and backend-neutral execution defaults.
- `ExternalPopulationSubject`: one materialized subject/member with stable
  `subject_id`, covariates, sampled variables, parameter overrides,
  start-value overrides, metadata, and provenance.
- `ExternalPopulationSamplingSpec`: owns `n_subjects`, global seed, subject ID
  policy, stream policy, and materialization policy version.
- `ExternalRandomVariable`: one declarative random source with distribution,
  unit, bounds, transform, target role, metadata, and provenance.
- `ExternalCovariateSpec`: existing covariate descriptor, extended by design to
  distinguish deterministic fixed values, sampled covariates, required fields,
  units, and defaults.
- `ExternalParameterRule`: declarative rule that maps constants, covariates,
  and sampled variables to model parameter overrides.
- `ExternalStartValueRule`: declarative rule that maps constants, covariates,
  and sampled variables to start-value overrides.
- `ExternalPopulationMaterialization`: immutable table-like result of sampling
  and rule evaluation before execution.
- `ExternalPopulationCase`: one backend-neutral materialized case row before
  lowering to `ExternalCaseSpec`, `FMUSimulationRequest`, or
  `OMSimulationRequest`.

At minimum, a population specification should own:

- `population_id` and optional name/label;
- `n_subjects`;
- global seed;
- subject ID policy;
- deterministic covariate declarations and fixed covariate rows;
- random-variable declarations;
- parameter override rules;
- start-value override rules;
- backend-independent case metadata;
- provenance.

Subject IDs should be stable strings by default, for example
`<population_id>__subject-001`. Numeric subject indexes can be preserved as
metadata, but external tables should not depend on mutable row positions.

## 5. Random Variable Design

Random variables should be declarative and import-safe. They must not be
arbitrary Python callables.

Recommended distribution families for the first prototype:

- fixed/deterministic values;
- normal;
- lognormal;
- uniform;
- categorical/discrete.

Deferred or advanced:

- correlated random variables, such as multivariate normal;
- occasion-like variables;
- mixture models;
- custom distribution plugins.

Each `ExternalRandomVariable` should define:

- `name`;
- distribution family and parameters;
- unit, if dimensional;
- optional lower/upper bounds or truncation policy;
- optional transform name such as identity, log, exp, or logit/inv_logit if
  later accepted;
- target role: sampled covariate, sampled parameter source, sampled
  start-value source, latent eta-like variable, or metadata;
- validation policy;
- diagnostics/provenance labels.

Validation should reject:

- non-finite distribution parameters;
- negative standard deviations;
- invalid categorical probabilities;
- invalid truncation bounds;
- duplicate variable names;
- target-rule references to unknown variables;
- unit-incompatible rule outputs when units are declared.

Correlated random variables should remain deferred unless Phase 24 can add a
small, tested, dependency-safe implementation. The internal `.experimentspec`
materializer proves correlated draws are conceptually useful, but the external
layer should not import or reuse that implementation.

## 6. Deterministic Covariates and Parameter Rules

The design distinguishes:

- covariate table: subject-level descriptors and fixed values;
- sampled variable: a random draw with seed/provenance;
- parameter override: model-specific scalar override;
- start-value override: model-specific initial value override;
- backend option: runtime configuration, not a scientific covariate;
- metadata only: fields carried to bridge/metrics/export but not sent to the
  backend.

Recommended safe rule types:

- direct assignment from a constant, covariate, or sampled variable;
- affine transform;
- log-affine transform;
- multiplicative factor;
- simple declarative expression over named variables;
- lookup by category.

Rules must not rely on arbitrary Python functions as the public contract.
If expressions are needed, use a small declarative expression language with
explicit allowed operators and named references. Rule provenance should record
the source expression or transform name.

Parameter and start-value materialization should produce explicit dictionaries
per materialized case. Backend-specific lowering should then map those
dictionaries to FMU start values or OM parameter/start overrides.

## 7. Reproducibility Policy

Reproducibility is a core contract.

Required policy:

- every stochastic population has a global population seed;
- each subject receives a deterministic per-subject seed derived from the
  population seed, population ID, subject index, and stream name;
- each random-variable stream is isolated so adding one variable does not
  silently change previously declared variable values;
- subject/case ordering is deterministic;
- materialized values are independent of execution order;
- partial simulation failure does not change materialized subject values;
- future parallel execution must not change sampling results;
- materialization stores seed/provenance metadata;
- subject IDs are stable and generated before execution.

Recommended provenance fields:

- `population_id`;
- `population_seed`;
- `sampling_policy_version`;
- `subject_id`;
- `subject_index`;
- `subject_seed`;
- `random_stream`;
- `random_variable_values`;
- `covariates`;
- `parameter_rule_versions`;
- `start_value_rule_versions`;
- `case_id`.

Changing batch size, fail-fast policy, or parallel execution policy must not
alter sampled values for any existing subject ID.

## 8. Materialization Pipeline

The intended pipeline is:

```text
population spec
  -> population materialization
  -> subject/case table
  -> backend-specific request mapping
  -> execution
  -> ExternalSimulationOutcome collection
  -> dataset bridge / metrics / exports
```

Phase 23 does not implement this pipeline.

Phase 24 should implement materialization first:

- dataclasses for backend-neutral stochastic population specs;
- random variable materialization;
- deterministic covariates;
- parameter/start override materialization;
- subject/case table materialization;
- reproducibility tests;
- fake backend/request mapping tests.

Phase 24 should not require real execution. If any execution demonstration is
included later, it should be fake/injected or use already existing FMU external
paths without making direct OM batch a prerequisite.

## 9. Relationship With Existing External Batch/Study Abstractions

`ExternalCaseSpec`:

- suitable for FMU execution because it owns `fmu_path`;
- should not be forced to represent direct OM model classes;
- can be a lowering target for FMU materialized cases.

`ExternalBatchSpec`:

- useful external-only result and policy shape for FMU cases;
- not backend-neutral while it requires `ExternalCaseSpec` instances;
- should either remain FMU-oriented or be complemented by a future
  backend-neutral materialized case table and backend-specific adapters.

`ExternalExecutionPolicy`:

- fail-fast and preserve-order semantics are reusable concepts;
- parallel/max-worker semantics should not be assumed for direct OM;
- Phase 24 materialization should not execute, so execution policy can be
  recorded but not applied to sampling.

`ExternalFailedCase` and `ExternalBatchResult`:

- suitable external-only execution result shapes;
- should not be replaced with internal `FailedCase` or `RunOutcome`;
- may need backend-neutral case references if direct OM batch is added later.

`ExternalStudyDefinition`:

- useful existing deterministic case expansion layer;
- currently FMU-oriented through `fmu_path`;
- can inform precedence rules for parameter/start-value/default merging.

`ExternalPopulationSpec`:

- current deterministic implementation is a useful starting point;
- stochastic Phase 24 work should either extend it conservatively or add
  explicit stochastic siblings rather than changing deterministic behavior.

## 10. Backend-Specific Mapping

Backend-neutral materialized fields:

- `case_id`;
- `population_id`;
- `subject_id`;
- `replicate_id`, if present;
- `sample_id`, if present;
- time grid;
- requested variables;
- parameter overrides;
- start-value overrides;
- metadata;
- provenance.

FMU mapping:

```text
ExternalPopulationCase
  -> ExternalCaseSpec
  -> FMUSimulationRequest
```

FMU parameter/start values map cleanly to the existing FMU request path through
`ExternalCaseSpec.parameter_overrides`, `ExternalCaseSpec.start_value_overrides`,
and ultimately `FMUSimulationRequest.start_values`.

Direct OM mapping:

```text
ExternalPopulationCase
  -> OMSimulationRequest
  -> run_om_external(...)
```

Direct OM mapping should be request-level only in Phase 24 unless a later
direct OM batch prototype exists. It should support parameter/start overrides
at the design level and keep time-varying inputs deferred. It must not require
direct OM batch execution, direct OM input trajectories, or parallel OM
execution.

Backend-specific fields should remain isolated in explicit mapping layers.
The population materializer should not know about OpenModelica result files,
FMPy internals, OMPython sessions, or FMU metadata XML details.

## 11. Failure Handling

Failure categories:

- materialization errors: invalid population specs, duplicate names, invalid
  distributions, invalid bounds, unknown rule references, unit conflicts;
- invalid sampled values: non-finite values, out-of-bounds values, failed
  transforms, invalid categorical draws;
- backend request construction errors: missing FMU path, missing OM model
  class, unsupported backend option, invalid requested variable mapping;
- simulation failures: backend exceptions, missing runtimes, timeouts, result
  extraction errors;
- missing required variables;
- downstream bridge/metrics/export validation errors.

Materialization failures should stop materialization because there is no stable
case table. Execution failures should be external-only and represented through
external diagnostics, partial results, `ExternalFailedCase`-like records, or a
future backend-neutral external failure record.

Fail-fast versus continue applies to execution, not sampling. Sampling must
materialize the same subject table regardless of execution policy.

Diagnostics should include:

- population ID;
- subject ID;
- case ID;
- random variable or rule name;
- backend family, if applicable;
- exception type/message;
- provenance needed to reproduce the failure.

## 12. Dataset, Metrics, and Export Compatibility

Population materialization should produce metadata that can flow through
`external_dataset_bridge`, `external_timeseries_metrics`, and
`external_exports`.

Recommended stable metadata columns/fields:

- `population_id`;
- `subject_id`;
- `subject_index`;
- `replicate_id`, if applicable;
- `sample_id`, if applicable;
- `population_seed`;
- `subject_seed`;
- covariate values, preferably under names such as `covariate.WT`;
- sampled random variables, preferably under names such as `rv.eta_CL`;
- parameter override summaries, preferably under `parameter.CL`;
- start-value override summaries, preferably under `start_value.x`;
- `backend`;
- `model`;
- `case_id`;
- `arm` or `cohort`, if supplied by the external user.

Bridge specs should continue requiring explicit metadata column selection.
Metrics should operate on bridged tables, not population specs. Exports should
write population metadata in metadata/manifest sidecars without inventing
PK-specific semantics.

## 13. Relationship With Future PKNCA/NONMEM Export

Phase 23 does not implement PKNCA/NONMEM export.

Population metadata should still preserve fields likely needed later:

- subject ID;
- nominal time through bridged `TIME`;
- observation variable name through bridged `VAR`;
- covariates;
- arm/cohort labels;
- replicate/sample labels;
- backend/model/case provenance;
- units for observed variables and covariates where available.

Dose/event compatibility, if ever needed for PKNCA/NONMEM, must be designed in
Phase 25/26 without importing internal dose/regimen/CMT/EVID/AMT/RATE semantics
into the external population layer.

## 14. Relationship With Future `.experimentspec` Integration

Phase 23 does not modify `.experimentspec` parser, IR, validator, lowering, or
execution.

Future `.experimentspec` integration should bind to stable external population
contracts rather than backend-specific runtime internals. It should declare an
external population, materialize an external subject/case table, and then lower
explicitly to backend-specific external requests only when an external
execution phase has been approved.

Internal `.experimentspec` population materialization remains a conceptual
reference for reproducibility and safe expression design only. It must not be
reused directly by `core.models_mo`.

## 15. Phase 24 Prototype Scope

Minimal Phase 24 scope:

- dataclasses for backend-neutral external stochastic population specs;
- `ExternalRandomVariable` distribution descriptors for fixed, normal,
  lognormal, uniform, and categorical values;
- deterministic covariate handling;
- parameter/start override rule descriptors;
- subject/case table materialization;
- reproducibility tests for stable seeds, ordering, and variable streams;
- fake request mapping tests for FMU and direct OM;
- no direct OM batch requirement;
- no input trajectories;
- no `.experimentspec`;
- no PKNCA/NONMEM.

Phase 24 should materialize cases, not execute simulations. If a smoke path is
included, it should be fake/injected or request-level only. Real FMU or OM
execution should remain optional and outside the core Phase 24 proof.

## 16. Mandatory Roadmap Decision After Phase 23

Recommendation A: Continue directly to Phase 24 — External Stochastic
Population Prototype.

Justification:

- Phase 24 can prototype stochastic population materialization without direct
  OM batch execution.
- Phase 24 should initially remain backend-neutral and use fake/request-level
  mappings.
- Meaningful Phase 24 materialization does not require direct OM batch
  execution.
- Direct OM input trajectories are not required for initial stochastic
  populations because parameter/start overrides are sufficient for the first
  materialization prototype.
- Existing FMU/external abstractions are sufficient for a first FMU-oriented
  request mapping, while direct OM can remain request-level.
- Implementing direct OM batch first would risk coupling OM-specific working
  directory, result-file, input-trajectory, and parallel-safety details into
  population abstractions too early.

Blocking debt before Phase 24:

- none outside the accepted Phase 24 prototype scope. Direct OM execution,
  input trajectories, parallel execution, PKNCA/NONMEM, and `.experimentspec`
  integration do not block Phase 24.

Required Phase 24 prototype work:

- backend-neutral stochastic population dataclasses;
- random variable materialization;
- deterministic covariate handling;
- parameter/start override materialization;
- reproducibility tests and provenance.

Non-blocking debt:

- direct OM sequential batch;
- direct OM input trajectories;
- direct OM parallel execution;
- PKNCA/NONMEM export;
- `.experimentspec` integration;
- real runtime execution of stochastic populations.

Decision table:

| Topic | Phase 24 requirement classification | Rationale |
| --- | --- | --- |
| random variable materialization | required before Phase 24 | core purpose of the prototype |
| deterministic covariate handling | required before Phase 24 | needed to build stable subject metadata and rules |
| parameter override materialization | required before Phase 24 | first useful backend-neutral model perturbation |
| start-value override materialization | required before Phase 24 | first useful initial-condition perturbation |
| backend-neutral subject/case table | required before Phase 24 | separates sampling from execution |
| FMU request mapping | required before Phase 24 | fake/request-level mapping should be tested; real execution can remain deferred |
| direct OM request mapping | required before Phase 24 | fake/request-level mapping should be tested; direct OM batch is not required |
| direct OM sequential batch | can be deferred to Phase 24A or later | not required for materialization |
| direct OM input trajectories | should remain design-only for now | Modelica-specific and not needed for initial stochastic populations |
| direct OM parallel execution | should remain design-only for now | OMPython/OpenModelica safety remains unresolved |
| PKNCA/NONMEM dependency | should remain design-only for now | later export phases own this |
| `.experimentspec` dependency | should remain design-only for now | later declarative phases own this |

Phase 24 guardrails:

- remain backend-neutral;
- materialize population subject/case tables before execution;
- do not require direct OM batch implementation;
- do not require direct OM input trajectories;
- do not require parallel OM execution;
- do not integrate `.experimentspec`;
- do not convert into internal `core.scenarios` objects;
- do not implement PKNCA/NONMEM export;
- keep real runtime execution optional and outside the core prototype.

Recommended next phase: Phase 24 — External Stochastic Population Prototype.

## Phase 24 Prototype Implementation Note

Phase 24 implemented the conservative materialization-first prototype described
by this design in `core.models_mo.external_stochastic_population`.

Implemented:

- `ExternalStochasticPopulationSpec` for backend-neutral stochastic population
  declarations;
- `ExternalPopulationSamplingSpec` for `n_subjects`, global seed, subject ID
  policy, and policy version;
- `ExternalRandomVariable` with `fixed`, `normal`, `lognormal`, `uniform`, and
  `categorical` distributions;
- `ExternalParameterRule` and `ExternalStartValueRule` with fixed, direct,
  multiplicative, and affine rule types;
- `ExternalPopulationSubject`, `ExternalPopulationCase`, and
  `ExternalPopulationMaterialization`;
- deterministic materialization via
  `materialize_external_stochastic_population(...)`;
- stable per-subject and per-variable stream seeds derived from SHA-256 over
  population seed, population ID, subject index, and variable name;
- flattened metadata fields such as `population_id`, `subject_id`, `case_id`,
  `covariate.<name>`, `rv.<name>`, `parameter.<name>`, and
  `start_value.<name>`;
- request-level mapping helpers:
  `external_population_case_to_fmu_case(...)` and
  `external_population_case_to_om_request(...)`.

The implementation intentionally does not execute simulations. The direct OM
mapping helper creates one `OMSimulationRequest` only; it is not a direct OM
batch runner.

Still deferred:

- direct OM batch execution;
- direct OM input trajectories / external tables;
- direct OM parallel execution;
- result-file parsing as the primary direct OM extraction path;
- full OpenModelica metadata reliability;
- PKNCA/NONMEM export;
- `.experimentspec` integration;
- real stochastic execution over FMU or direct OM backends.

## Mandatory Roadmap Decision After Phase 24

Recommendation A: Continue to Phase 25 — External PKNCA/NONMEM Export Design.

Justification:

- Phase 24 materialization is complete enough to support later export/design
  phases because it produces stable subject/case identities, covariates,
  random-variable values, parameter/start overrides, and metadata/provenance.
- Remaining direct OM batch debt is not blocking for Phase 25 because Phase 25
  is export design, not direct OM execution.
- Focused stochastic population tests cover distribution validation,
  reproducibility, stable IDs, metadata, and request-level FMU/direct OM
  mappings.
- Request-level backend mappings are sufficient for now; real execution can
  remain deferred.
- Inserting direct OM batch before PKNCA/NONMEM export design would couple
  execution mechanics into an export-design phase too early.
- No Phase 24 prototype gaps require a separate hardening phase before export
  design.

Blocking debt before Phase 25:

- none.

Non-blocking debt:

- direct OM safe option prototype;
- direct OM case wrapper;
- sequential direct OM batch runner;
- result-file collision policy;
- timeout policy;
- direct OM input trajectories / external tables;
- parallel OM safety;
- PKNCA/NONMEM export implementation;
- `.experimentspec` integration;
- real stochastic execution over direct OM or FMU backends.

Recommended next phase: Phase 25 — External PKNCA/NONMEM Export Design.

## Phase 25 Export Design Cross-Reference

Phase 25 designed external PKNCA/NONMEM export support in
`doc/pyxcybsim_external_pknca_nonmem_export_design.md`.

For stochastic populations, the relevant decision is that Phase 24
materialization metadata may flow into future export tables through explicit
column-selection policy. Stable fields such as `population_id`, `subject_id`,
`case_id`, selected covariates, selected sampled random variables, backend,
model, and seed/provenance fields should be available to PKNCA/NONMEM table
builders without requiring real stochastic execution.

The export design keeps dose/event information explicit. External population
materialization can carry dose metadata in the future, but Phase 25 does not
make population metadata, direct OM execution, or internal `core.scenarios`
dose-event semantics an implicit source of PKNCA/NONMEM dosing rows.

Phase 25 recommends continuing to Phase 26 — External PKNCA/NONMEM Export
Prototype.

## Phase 27 External .experimentspec Cross-Reference

Phase 27 designed future external `.experimentspec` binding in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

The integration design treats Phase 24 stochastic population contracts as the
external population target for future declarative specs. Future external
`.experimentspec` population declarations should map to
`ExternalStochasticPopulationSpec` and `ExternalPopulationMaterialization`, not
to the internal `core.scenarios.experiment_specs.population` implementation.

Phase 27 does not change the Phase 24 prototype and does not add population
execution. Population execution, direct OM batch execution, input trajectories,
and `.experimentspec` execution remain deferred.

## External Layer vNext Phase 6 Real Stochastic Execution Design

Phase 6 designs how already materialized stochastic external populations should
be executed later. It does not change `ExternalStochasticPopulationSpec`,
`materialize_external_stochastic_population(...)`, the seed policy, subject/case
identifier construction, or the current materialization-only behavior.

Current ownership boundary:

- `ExternalPopulationMaterialization` is the immutable population snapshot. It
  owns the ordered `subjects`, ordered `cases`, `population_id`, population
  `seed`, metadata, and provenance.
- Each `ExternalPopulationCase` is a backend-neutral simulation case row. It
  owns covariates, sampled random variables, parameter overrides,
  start-value overrides, time grid, requested outputs, backend options,
  metadata, and provenance.
- `external_population_case_to_fmu_case(...)` maps a case to an
  `ExternalCaseSpec` without execution.
- `external_population_case_to_om_request(...)` maps a case to one
  `OMSimulationRequest` without execution.

The future execution layer should sit after materialization and before dataset
bridging:

```text
ExternalStochasticPopulationSpec
  -> materialize_external_stochastic_population(...)
  -> ExternalPopulationMaterialization
  -> future stochastic execution plan
  -> backend case/request mapping
  -> fake-first or real explicit runner
  -> ExternalSimulationOutcome values plus external failure records
  -> external dataset bridge
  -> table-only exports and metrics
```

### Future execution descriptors

The prototype phase should introduce small explicit execution artifacts rather
than adding execution methods to the materialization objects:

- `ExternalStochasticExecutionPlan`: references one
  `ExternalPopulationMaterialization`, selects a backend family (`fmu` or
  `direct_om` first), stores backend target settings, execution policy, batch
  metadata, and provenance.
- `ExternalStochasticExecutionResult`: records the plan, successful
  `ExternalSimulationOutcome` objects, failed materialized cases, full
  `case_order`, diagnostics, metadata, and provenance.
- `ExternalStochasticFailedCase`: records the materialized case identity,
  case index, backend family, backend request construction status where
  available, exception type/message, diagnostics, metadata, and provenance.

These names are design placeholders. The prototype may choose shorter names,
but it should preserve the same responsibilities and should not turn
materialization records into runtime-active objects.

### Backend lowering

FMU execution should lower each ordered `ExternalPopulationCase` to
`ExternalCaseSpec` using `external_population_case_to_fmu_case(...)`, then call
the existing explicit runner path (`run_external_batch(...)`) with an injected
fake runner in ordinary tests. Real FMU execution remains optional and marked.

Direct OM execution should lower each ordered materialized case through an
explicit direct OM case/request contract. The existing
`external_population_case_to_om_request(...)` proves single-request mapping,
while `core.models_mo.om_external_runner` already provides
`OMExternalCaseSpec`, `OMExternalBatchSpec`, `OMExternalExecutionPolicy`, and
`run_om_external_batch(...)` for fake-first sequential batch execution. Phase 7
should prefer an `ExternalPopulationCase -> OMExternalCaseSpec` adapter so that
Direct OM batch policies, wrapper metadata, per-case directories, result-file
stems, partial failures, and diagnostics stay in the Direct OM runner layer.

Backend capability checks must happen before execution. The first prototype
should reject unsupported combinations instead of degrading silently:

- missing FMU path for FMU execution;
- missing Direct OM model class or output variables for Direct OM execution;
- invalid output grid combinations;
- blocked Direct OM backend options;
- unsupported input trajectories, external tables, or parallel execution unless
  a later phase explicitly enables them.

### Deterministic ordering and seeds

Execution order is the order of `ExternalPopulationMaterialization.cases`.
`case_order` should include every declared case id, including cases that fail or
are skipped after `fail_fast`. Successful outcomes may be fewer than declared
cases, but no downstream bridge should infer that a missing outcome is a
successful zero-row simulation.

Seed provenance belongs to the materialization and must be copied forward, not
recomputed by execution. Outcomes and failures should retain:

- `population_id`;
- `subject_id`;
- `subject_index`;
- `case_id`;
- `population_seed`;
- `subject_seed`;
- `sampled_random_variables`;
- `parameter_overrides`;
- `start_value_overrides`;
- the materialization policy/version fields already present in provenance.

The execution layer may add execution-specific metadata such as backend family,
runner kind, batch id, working-directory policy, and runtime diagnostics, but it
must not alter stochastic draws or materialized overrides.

### Partial failures

Materialization validation failures remain pre-execution failures. Once a valid
`ExternalPopulationMaterialization` exists, request-construction and runtime
failures should be isolated per materialized case when possible.

Failure policy:

- `fail_fast=False` should attempt remaining cases after a case failure.
- `fail_fast=True` should stop execution after the first isolated failure while
  still returning the full declared `case_order`.
- failed cases should be represented as external diagnostics/failure records,
  not as fake `ExternalSimulationOutcome` rows.
- dataset bridging should reuse the existing external bridge failure policies:
  exclude failures, raise on failures, or emit diagnostics depending on the
  caller-selected bridge contract.

### Aggregation through datasets, exports, and metrics

The stochastic execution result should adapt to existing external bridge
contracts rather than teaching exports or metrics how to run simulations.
Successful outcomes flow through `external_outcomes_to_bridged_long_dataframe`
or a small result adapter that exposes the same shape as current batch results.
Failures flow to diagnostics tables and manifests.

Table-only PKNCA/NONMEM exports remain post-simulation table builders. They may
consume bridged successful observations plus explicit dose tables and selected
population metadata columns, but they must not execute R/PKNCA or NONMEM and
must not reinterpret export dose tables as solver inputs.

Metrics continue to consume bridged long tables. Route-dependent and
PK-specific semantics remain outside the stochastic execution runner.

### Deferred behavior after Phase 6

Phase 6 does not implement:

- real stochastic execution code;
- new public APIs;
- new `.experimentspec` syntax;
- Direct OM parallel execution;
- Direct OM input-trajectory execution for stochastic populations;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- implicit unit conversion;
- dose table to solver-input conversion.

Recommended next phase: External Layer vNext Phase 7 - Real Stochastic
Execution Prototype. The prototype should be fake-first, preserve the
materialization contract, and introduce only the minimal execution/result
artifacts needed to run ordered materialized cases through explicit FMU and/or
Direct OM runner injections.

## External Layer vNext Phase 7 Real Stochastic Execution Prototype

Phase 7 implements the fake-first prototype described above in
`core.models_mo.external_stochastic_population`.

Implemented prototype surface:

- `ExternalStochasticExecutionPlan`;
- `ExternalStochasticExecutionResult`;
- `ExternalStochasticFailedCase`;
- `external_population_case_to_om_case(...)`;
- `external_stochastic_plan_to_fmu_batch(...)`;
- `external_stochastic_plan_to_om_batch(...)`;
- `run_external_stochastic_population(...)`.

The prototype keeps `ExternalPopulationMaterialization` immutable and does not
add execution methods to materialization records. Instead, callers construct an
explicit execution plan over a materialization and select either `fmu` or
`direct_om`.

FMU execution lowers ordered materialized cases to `ExternalCaseSpec` values and
uses the existing `run_external_batch(...)` runner-injection path. Direct OM
execution lowers ordered materialized cases to `OMExternalCaseSpec` values and
uses the existing sequential `run_om_external_batch(...)` runner-injection path.
Ordinary sandbox coverage uses fake runners only.

Success semantics:

- each successful run returns an `ExternalSimulationOutcome`;
- outcome provenance is augmented with `case_id`, `population_id`,
  `subject_id`, `subject_index`, `population_seed`, `subject_seed`, and
  `case_metadata`;
- existing external dataset bridge functions can consume the successful
  outcomes without knowing about stochastic execution internals.

Failure semantics:

- per-case failures become `ExternalStochasticFailedCase` records;
- failures preserve the materialized case, backend case, case index, case id,
  backend family, exception details, diagnostics, metadata, and provenance;
- failed cases are not converted into fake successful outcome rows;
- `fail_fast=False` continues after isolated case failures, while
  `fail_fast=True` stops after the first failure and still preserves full
  declared `case_order`.

Deferred after Phase 7:

- mandatory real FMU/OpenModelica validation;
- Direct OM parallel execution;
- Direct OM stochastic input trajectories;
- `.experimentspec` population-execution syntax;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- implicit unit conversion or dose-table-as-solver-input conversion.

Recommended next phase: External Layer vNext Phase 8 - Optional R/PKNCA
Execution Bridge Design.
