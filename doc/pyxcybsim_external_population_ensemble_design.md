# PyxCybSim External Population and Ensemble Design

Phase 16 design note for the CybSim/OpenModelica/FMU external model roadmap.

## Decision

External population and ensemble concepts belong to the standalone external
model workflow under `core.models_mo`. They are not internal PyxCybSim scenario
objects and should not be treated as pharmacometric population objects by
default.

The word "population" in this layer means an explicitly described collection of
external system instances, subjects, members, samples, or wrapper-generated
cases. The word "ensemble" means a collection of external runs that share a
model reference and may vary parameters, start values, inputs, backend options,
or metadata. Neither term implies PK/PBPK/PD, dosing, compartments,
mass-balance, amount coordinates, IIV/IOV, or linear/nonlinear/hybrid model
classes.

The future implementation flow should be explicit:

```text
ExternalPopulationSpec / ExternalEnsembleSpec
  -> explicit subject/member definitions
  -> ExternalCaseDefinition objects
  -> ExternalCaseSpec objects
  -> ExternalBatchSpec
  -> run_external_batch(...)
```

Phase 16 does not implement these contracts. It defines the intended boundary
so Phase 17 can add a small pure prototype without runtime execution or hidden
sampling.

Phase 17 implementation note: the first prototype now lives in
`core.models_mo.external_population`. It implements explicit deterministic
member/subject and replicate/sample declarations, lowers them to
`ExternalCaseDefinition`, and reuses Phase 15 helpers to build
`ExternalCaseSpec` and `ExternalBatchSpec`. It does not execute, sample from
distributions, import optional runtimes, inspect CybSim source, or integrate
with internal scenario structures.

Phase 18 design note: population and ensemble outputs may later feed the
explicit external dataset bridge only after they have been materialized as
`ExternalSimulationOutcome` objects or `ExternalBatchResult` objects. The bridge
is tabular and explicit; it does not convert population specs, ensemble specs,
or generated cases into internal `StudyPlan`, `RunOutcome`, `SimResult`, or
scenario dataset objects.

## Scope of the Population/Ensemble Layer

The population/ensemble layer should own:

- neutral declarations of external members, subjects, samples, or system
  instances;
- optional covariate descriptors as metadata, not as pharmacometric effects;
- random-variable declarations or provided samples that can later produce
  deterministic parameter/start-value perturbations;
- reproducible build policy, including seed and ordering policy;
- provenance for how each derived case was produced;
- pure lowering to `ExternalCaseDefinition` or `ExternalCaseSpec`.

It should not own:

- external runtime execution;
- FMPy, PyFMI, OMPython, OpenModelica, or `omc` calls;
- internal `core.scenarios` objects;
- dataset/export helpers, except through already normalized external outcomes;
- scientific interpretation of variables as PK states, doses, compartments,
  concentrations, or observables.

## Boundary With `external_study`

`core.models_mo.external_study` remains the layer that turns explicit study and
case definitions into executable external cases and batches:

- `ExternalParameterSet` stores named parameter override maps.
- `ExternalStartValueSet` stores named start-value override maps.
- `ExternalCaseDefinition` describes one external case before conversion to
  `ExternalCaseSpec`.
- `ExternalStudyDefinition` organizes explicit cases, defaults, and simple
  Cartesian grids.

The future population/ensemble layer should lower into those objects instead
of duplicating their responsibilities. In particular, Phase 17 should prefer
producing `ExternalCaseDefinition` objects and then reusing
`external_study_to_cases(...)` or `external_study_to_batch(...)`.

## Proposed Contracts

The exact class names may change in Phase 17, but the concepts should remain
small, immutable, import-safe, and pure.

### `ExternalPopulationSpec`

Describes a neutral collection of external subjects or system instances.

Suggested fields:

- `population_id` or `label`;
- optional base FMU path or external model reference;
- tuple of `ExternalSubjectSpec`;
- tuple of `ExternalCovariateSpec`;
- tuple of `ExternalRandomVariableSpec`;
- default requested outputs;
- default backend options;
- metadata mapping;
- provenance mapping;
- `ExternalPopulationBuildPolicy`.

This object should not execute or sample on construction.

### `ExternalSubjectSpec`

Describes one neutral subject, system instance, wrapper member, or materialized
source member.

Suggested fields:

- `subject_id` or `member_id`;
- optional label;
- parameter overrides;
- start-value overrides;
- input setting references or future input overrides;
- covariate values as metadata-like descriptors;
- replicate count or explicit replicate labels only if needed;
- metadata mapping;
- provenance mapping.

The name "subject" should be interpreted broadly. For non-biological external
models, it can represent a controller instance, sensor configuration,
artificial subsystem, or any other system member.

### `ExternalCovariateSpec`

Describes a named descriptor available to population builders.

Suggested fields:

- `name`;
- optional unit string;
- optional value type or expected Python type name;
- optional default value;
- `required` flag;
- description;
- metadata mapping;
- provenance mapping.

Covariates do not have built-in effects. A covariate becomes scientifically
meaningful only when a future explicit transform maps it to parameter,
start-value, input, or metadata overrides.

### `ExternalRandomVariableSpec`

Describes a future reproducible source of perturbations without executing it at
import or declaration time.

Suggested fields:

- `name`;
- `target_kind`, such as `parameter`, `start_value`, `input`, `backend_option`,
  or `metadata`;
- `target_name`;
- distribution or sample-source descriptor;
- optional unit;
- optional transform descriptor;
- metadata mapping;
- provenance mapping.

Phase 17 should be conservative. Provided samples and deterministic enumerated
values are safer first targets than general stochastic distribution execution.
If stochastic sampling is added later, it must require an explicit seed and
must materialize sampled values into provenance.

### `ExternalEnsembleSpec`

Describes an external ensemble when "population" language is too biological or
too tied to a source wrapper.

Suggested fields:

- `ensemble_id` or label;
- base FMU path or model reference;
- tuple of explicit members or member definitions;
- shared requested outputs;
- shared backend options;
- shared metadata;
- shared provenance;
- build policy.

An ensemble member may correspond to a parameter set, a start-value set, a
controller configuration, an input configuration, or a generated sample. It is
not assumed to be a human subject.

### `ExternalPopulationBuildPolicy`

Controls deterministic materialization of declarations into explicit external
case definitions.

Suggested fields:

- `mode`, initially one of `enumerated`, `provided_samples`, or
  `deterministic_grid`;
- optional `seed`;
- `replicates_per_subject` or explicit replicate labels;
- `preserve_order`, default true;
- duplicate identifier policy;
- missing covariate policy;
- whether generated case ids include population, subject, and replicate ids;
- policy version string for provenance.

The policy should never hide execution. Building a population should be a pure
operation that returns materialized definitions.

### `ExternalPopulationBuildError`

Raised by pure builders when a population or ensemble declaration cannot be
materialized.

Examples:

- duplicate subject/member/case identifiers;
- missing required covariate values;
- unsupported random-variable source;
- missing base FMU path when no case-level path is supplied;
- invalid replicate count;
- conflicting target overrides.

## Merge and Precedence Rules

Population-derived overrides should merge with the Phase 15 study layer using a
documented low-to-high precedence:

```text
study defaults
  < named parameter/start-value set
  < population or ensemble defaults
  < subject/member overrides
  < replicate/sample overrides
  < explicit case-definition overrides
```

For metadata and provenance, use the same low-to-high idea while preserving
trace keys:

```text
study provenance
  < named set provenance
  < population/ensemble provenance
  < subject/member provenance
  < replicate/sample provenance
  < explicit case provenance
```

The builder should add stable trace fields, for example:

- `population_id`;
- `ensemble_id`;
- `subject_id` or `member_id`;
- `replicate_id`;
- `sample_id`;
- `build_policy`;
- `build_seed`;
- `population_builder_version`;
- source parameter/start-value set names.

Case-level overrides remain final because explicit user intent should win over
generated defaults.

## Reproducibility

Population/ensemble expansion must be deterministic and auditable:

- object construction must not sample or execute;
- expansion must be an explicit function call;
- generated cases must have stable order;
- generated case ids must be deterministic;
- stochastic sampling, when eventually supported, must require an explicit
  seed or explicit provided samples;
- sampled values must be materialized into case definitions and provenance;
- source definitions must not be mutated;
- the builder should record enough provenance to reproduce or audit the
  materialized cases.

Recommended deterministic order:

```text
population/ensemble order
  -> subject/member declaration order
  -> replicate order
  -> random-variable/sample axis order
  -> explicit case order
```

## Subjects, Replicates, Members, and Perturbations

The layer should use neutral terms carefully:

- **Subject**: a stable external unit or system instance. It may be a person,
  organ system wrapper, controller instance, sensor configuration, or synthetic
  member.
- **Member**: a non-biological synonym useful for cyber-physical, control, or
  artificial systems.
- **Replicate**: repeated materialization of the same subject/member under a
  different sample, perturbation, seed, or input configuration.
- **Perturbation**: explicit parameter, start-value, input, backend-option, or
  metadata override. It is not automatically random and not automatically PK.

No part of this design should infer IIV, IOV, covariate effects, dose effects,
or compartment semantics from these labels.

## Avoiding Hidden Behavior

The Phase 17 prototype should avoid:

- hidden runtime execution;
- hidden stochastic sampling in constructors;
- hidden conversion to internal scenario objects;
- hidden import of optional runtimes;
- hidden CybSim source inspection;
- hidden variable role inference beyond existing external metadata.

Builders should return explicit materialized definitions. If random variables
are present but unsupported, the builder should raise
`ExternalPopulationBuildError` rather than silently ignoring them.

## Phase 17 Prototype Shape

Phase 17 should add a pure module such as
`core.models_mo.external_population` only after this design is accepted.

Recommended first prototype:

1. Define frozen dataclasses for:
   - `ExternalPopulationSpec`;
   - `ExternalSubjectSpec`;
   - `ExternalCovariateSpec`;
   - `ExternalEnsembleSpec`;
   - `ExternalPopulationBuildPolicy`;
   - `ExternalPopulationBuildError`.
2. Support enumerated subjects/members with explicit parameter and start-value
   overrides.
3. Optionally support provided deterministic sample rows, but not arbitrary
   stochastic distribution sampling yet.
4. Implement pure functions such as:
   - `external_population_to_case_definitions(...)`;
   - `external_ensemble_to_case_definitions(...)`;
   - optionally `external_population_to_study_definition(...)`.
5. Reuse Phase 15 lowering from `ExternalCaseDefinition` to
   `ExternalCaseSpec` and `ExternalBatchSpec`.
6. Add pure tests for import safety, deterministic order, merge precedence,
   metadata/provenance, duplicate id rejection, missing covariate rejection,
   and input immutability.

Phase 17 should not call `run_external_batch(...)` by default. A convenience
example may show that materialized cases can be passed to Phase 14, but the
population module itself should remain a pure builder first.

## Phase 17 Implemented Prototype

Phase 17 added:

- `ExternalEnsembleMemberSpec`;
- `ExternalSubjectSpec`;
- `ExternalReplicateSpec`;
- `ExternalCovariateSpec`;
- `ExternalRandomVariableSpec` as a provided-sample/design descriptor, not a
  distribution execution engine;
- `ExternalEnsembleSpec`;
- `ExternalPopulationSpec`;
- `ExternalPopulationBuildPolicy`;
- `ExternalPopulationBuildError`;
- conversion helpers for ensemble/population specs to case definitions, cases,
  and batches.

The implemented flow is:

```text
ExternalEnsembleSpec / ExternalPopulationSpec
  -> ExternalCaseDefinition
  -> external_case_definition_to_case(...)
  -> ExternalCaseSpec
  -> ExternalBatchSpec
```

The prototype supports explicit deterministic declarations only. Replicates and
samples are represented as already-materialized rows through
`ExternalReplicateSpec`; there is no internal RNG, no distribution sampling, no
correlated effects model, and no pharmacometric IIV/IOV semantics.

Implemented precedence is:

```text
population or ensemble defaults
  < subject/member overrides
  < replicate/sample overrides
  < explicit case-definition overrides
```

The Phase 15 positions for study defaults and named parameter/start-value sets
remain reserved and continue to apply when callers compose the generated case
definitions with `external_study`.

## Open Questions for Phase 17

- Should the canonical neutral term be `subject`, `member`, or both?
- Should `ExternalPopulationSpec` reference an `ExternalStudyDefinition`, or
  should it produce one?
- Should random variables initially support only provided samples, leaving
  distribution sampling to a later phase?
- How should units on covariates and random variables be represented without a
  project-wide unit registry?
- How should CybSim population wrappers expose source provenance without
  inspecting the external `CybSim/` repository?
- What is the least surprising duplicate-id policy for generated case ids?
- Should replicate identifiers be user-supplied, generated, or both?
- How much build provenance should be embedded in each case versus stored in a
  separate expansion manifest?

## Non-Goals Preserved

Phase 16 and the proposed Phase 17 direction do not add:

- `core.scenarios` integration;
- `core.scenarios.datasets` integration;
- internal `run_cases`, `run_plan`, `run_study`, or `StudyPlan` integration;
- `.experimentspec` support;
- `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome` conversion;
- metrics, PKNCA, or NONMEM integration;
- PyFMI backend, dependency, optional extra, import, or tests;
- FMPy, OMPython, OpenModelica, or `omc` calls in population builders;
- multi-FMU co-simulation or master algorithms;
- notebook updates or legacy notebook compatibility;
- inspection or modification of external `CybSim/` contents.
