# Phase 27 - External .experimentspec Integration Design

Phase 27 designs how the declarative `.experimentspec` layer can later bind to
the external CybSim/OpenModelica/FMU layer under `core.models_mo`.

This is a design-only phase. It does not change parser, IR, validator,
lowering, model binding, execution, notebooks, or runtime code.

The architectural rule remains:

```text
External execution remains external.
```

External FMU/OpenModelica contracts may be orchestrated by a future
declarative layer, but they must not be converted into internal scenario
execution objects such as `SimResult`, `ResultCase`, `FailedCase`,
`RunOutcome`, or `StudyPlan`.

## 1. Current .experimentspec Baseline

The current `.experimentspec` implementation lives under
`core.scenarios.experiment_specs` and is an internal experiment layer:

- `parser.py` accepts `VERSION: 1.0` and internal sections such as `MODEL`,
  `UNITS`, `TIME`, `INITIAL`, `REGIMENS`, `STUDY`, `EXECUTION`, `OUTPUTS`,
  `DATASETS`, `COVARIATES`, `POPULATION`, `METRICS`, `SUMMARIES`,
  `RESIDUAL_ERROR`, `OCCASIONS`, `IOV`, and `META`.
- `parser.py` currently reserves `MODELICA` and `DISTRIBUTIONS`; those names
  are not active external integration points.
- `ir.py` defines `ExperimentEngine.LIN` as the only engine enum value.
- `validator.py` rejects non-`lin` engines. It explicitly treats
  `engine = modelica` as a reserved future extension.
- `model_binding.py` imports and validates internal Python model factories and
  internal model contracts.
- `lowering.py` lowers validated declarations into internal runtime
  specifications, internal study/case structures, and internal dataset/metric
  declarations.
- `execution.py`, `dynamic.py`, `datasets.py`, `metrics.py`, `population.py`,
  and `iov.py` operate on internal lowered experiments and internal execution
  outcomes.
- Internal dataset artifacts already include NONMEM/PKNCA-shaped table support,
  but those helpers are tied to internal scenario outcomes and are conceptual
  references only for the external layer.

The current layer supports internal linear, nonlinear, and hybrid experiment
workflows through the internal scenario stack. It does not support external FMU
or direct OpenModelica declarations.

## 2. Current External-Layer Baseline

After Phase 26, the external layer has stable standalone contracts:

- `ExternalSimulationOutcome` in `core.models_mo.external_adapter`;
- FMU/FMPy path:
  `FMUSimulationRequest -> FMPyRuntimeBackend -> FMUSimulationResult ->
  ExternalSimulationOutcome`;
- direct OpenModelica path:
  `OMVariableRequest -> OMSimulationRequest -> run_om_external(...) ->
  ExternalSimulationOutcome`;
- lower-level direct OpenModelica path:
  `OMDirectRuntimeBackend.simulate(...) -> OMSimulationResult ->
  om_result_to_external_outcome(...) -> ExternalSimulationOutcome`;
- `external_dataset_bridge` for external long/wide tables;
- `external_timeseries_metrics` for external time-series metrics;
- `external_exports` for deterministic CSV/JSON/manifest artifacts;
- `external_stochastic_population` for backend-neutral population
  materialization, subject/case records, parameter overrides, start-value
  overrides, reproducible seeds, and request-level FMU/OM mapping helpers;
- `external_pk_exports` for table-only PKNCA concentration/dose tables and
  NONMEM-compatible event/observation datasets.

The external layer still does not have real stochastic execution, direct OM
batch execution, direct OM input trajectories, R/PKNCA execution, NONMEM
execution, NONMEM control streams, or `.experimentspec` integration.

## 3. Design Goals

External `.experimentspec` integration should provide:

- declarative external model references;
- explicit backend selection: `fmu` or `openmodelica`;
- explicit requested variables, aliases, roles, required flags, units, and
  `unit_source` policy;
- explicit time grid and safe runtime options;
- explicit parameter and start-value overrides;
- explicit external stochastic population declarations or references;
- explicit external dose/event sources for PKNCA/NONMEM table exports;
- explicit external datasets, metrics, and table-only export declarations;
- strict static validation before execution;
- backend-neutral declarations where possible and backend-specific declarations
  only where required;
- future compatibility with FMU and direct OM runtime paths;
- no silent conversion to internal scenario execution objects.

## 4. Non-Goals

Phase 27 does not implement:

- parser, IR, validator, lowering, model binding, or execution changes;
- real external execution;
- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI support;
- edits under `CybSim/`;
- conversion to `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, or
  `StudyPlan`;
- reuse of internal scenario execution objects as external outcome contracts.

## 5. Proposed External .experimentspec Syntax

External support should be version-gated and explicit. Phase 28 should add a
new external branch rather than overloading current internal `MODEL`,
`REGIMENS`, `DATASETS`, or `EXECUTION` semantics.

Recommended version gate:

```text
VERSION: 1.1
```

The existing `VERSION: 1.0` contract should remain unchanged. Phase 28 may
choose a feature-flagged experimental alias such as `external-0.1`, but the
recommended long-term contract is numeric `1.1` because it extends the existing
spec family without changing internal V1.0 behavior.

Candidate minimal FMU declaration:

```text
NAME: ryu_fmu_external_demo
VERSION: 1.1

EXTERNAL_MODEL:
  backend: fmu
  model_id: ryu2022
  fmu_path: core/models_mo/models/fmu/ryu2022/Ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time: 0
  stop_time: 24
  number_of_intervals: 24
  time_unit: h

EXTERNAL_VARIABLES:
  central_concentration:
    source: central_concentration
    alias: central_concentration
    role: observable
    required: true
    unit: mg/L
    unit_source: request

EXTERNAL_DATASETS:
  long_profile:
    kind: long
    variables: [central_concentration]
    metadata_columns: [backend, model, case_id]

EXTERNAL_METRICS:
  auc:
    source: long_profile
    variable: central_concentration
    kind: auc

EXTERNAL_EXPORTS:
  pk_tables:
    kind: pknca
    observations:
      concentration:
        dataset: long_profile
        variable: central_concentration
        concentration_column: CONC
    dose_source:
      table: dose_table
```

Candidate minimal direct OpenModelica declaration:

```text
NAME: bicmppk_direct_om_external_demo
VERSION: 1.1

EXTERNAL_MODEL:
  backend: openmodelica
  model_class: CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
  package_path: CybSim/package.mo

EXTERNAL_RUNTIME:
  start_time: 0
  stop_time: 24
  number_of_intervals: 24
  time_unit: h
  query_variable_metadata: false

EXTERNAL_VARIABLES:
  central_concentration:
    source: central.c[lvchems.MD]
    alias: central_concentration
    role: observable
    required: true
    unit: null
    unit_source: unknown

EXTERNAL_OUTPUTS:
  dataset: long_profile
  metrics: [auc, cmax, tmax]
```

Candidate population declaration:

```text
EXTERNAL_POPULATION:
  population_id: demo_pop
  n_subjects: 100
  seed: 2026027
  subject_id_template: "sub-{index:03d}"
  covariates:
    WT:
      unit: kg
      fixed: 70
  random_variables:
    CL_eta:
      kind: normal
      mean: 0
      sd: 0.2
  parameters:
    CL:
      rule: affine
      source: CL_eta
      offset: 10
      factor: 1
      unit: L/h
  start_values: {}
```

Candidate NONMEM export declaration:

```text
EXTERNAL_EXPORTS:
  nonmem_dataset:
    kind: nonmem
    source_dataset: long_profile
    observations:
      central:
        variable: central_concentration
        dv_column: DV
        cmt: 2
    dose_source:
      inline_records:
        - {ID: sub-001, TIME: 0, AMT: 100, CMT: 1, UNIT: mg}
```

The exact grammar can follow the existing indentation/block style, but the
block names should make the external branch unmistakable:

- `EXTERNAL_MODEL`;
- `EXTERNAL_RUNTIME`;
- `EXTERNAL_VARIABLES`;
- `EXTERNAL_POPULATION`;
- `EXTERNAL_DATASETS`;
- `EXTERNAL_METRICS`;
- `EXTERNAL_EXPORTS`;
- `EXTERNAL_DOSE_SOURCES`, if dose sources are substantial enough to deserve a
  separate top-level block.

## 6. IR Design

Phase 28 should add external IR objects that are separate from current internal
scenario IR objects:

- `ExternalExperimentSpecDecl`: top-level external declaration branch.
- `ExternalBackendKind`: enum-like value for `fmu` and `openmodelica`.
- `ExternalModelRefDecl`: backend, model id, FMU path, Modelica class,
  package/library paths, and backend-specific metadata.
- `ExternalRuntimeDecl`: time grid, time unit, safe runtime options,
  metadata-query flag, cleanup policy, and backend options.
- `ExternalVariableDecl`: source variable, alias, role, required flag, unit,
  `unit_source`, description, and metadata policy.
- `ExternalPopulationDecl`: external stochastic population fields aligned with
  `ExternalStochasticPopulationSpec`.
- `ExternalRandomVariableDecl`, `ExternalCovariateDecl`,
  `ExternalParameterRuleDecl`, and `ExternalStartValueRuleDecl`: declarative
  equivalents of Phase 24 materialization concepts.
- `ExternalDoseSourceDecl`: inline records, table/file references, required
  columns, units, route/formulation metadata, and NONMEM CMT mapping.
- `ExternalDatasetDecl`: external long/wide dataset declarations targeting
  `external_dataset_bridge`, not `core.scenarios.datasets`.
- `ExternalMetricDecl`: external time-series metric declarations targeting
  `external_timeseries_metrics`.
- `ExternalPKExportDecl`: table-only PKNCA/NONMEM export declarations targeting
  `external_pk_exports`.
- `ExternalExecutionDecl`: future execution policy for external single run,
  materialization-only mode, and later explicit external batch execution.

Shared concepts such as names, units, metadata maps, and ordered declarations
may reuse pure parsing helpers, but external IR should not inherit runtime
meaning from internal `ModelRefDecl`, `DatasetDecl`, `PopulationDecl`, or
`ExecutionDecl`.

## 7. Parser Design

Phase 28 parser work should:

- accept external blocks only under the new version gate;
- preserve declaration order for diagnostics and deterministic lowering;
- reject external blocks in `VERSION: 1.0` specs;
- reject internal/external block mixing unless a later phase explicitly designs
  mixed-mode behavior;
- diagnose malformed blocks with section-specific messages;
- reject duplicate external model/runtime/population declarations unless
  explicitly allowed;
- reject unknown backends;
- require FMU path for `backend: fmu`;
- require Modelica class and package/library declarations when needed for
  `backend: openmodelica`;
- require at least one requested external variable for executable external
  simulations;
- reject reserved names that collide with existing internal blocks in a way
  that could change current V1.0 semantics;
- remain backward-compatible for all existing V1.0 specs and tests.

The parser should only produce inert declarations. It should not check that
files exist, import FMUs, start OpenModelica, run simulations, call R, or write
exports.

## 8. Validation Design

Static validation should verify:

- backend kind is supported;
- backend-specific required fields are present;
- requested variable names and aliases are non-empty and unique;
- required/optional variable flags are boolean;
- variable roles are from an allowlist such as `observable`, `state`,
  `parameter`, `input`, or `diagnostic`;
- unit declarations follow the external unit policy and never infer units from
  names;
- `unit_source` is one of `request`, `openmodelica_metadata`,
  `result_file_metadata`, `modelica_si_fallback`, or `unknown`;
- time grid is deterministic and does not silently change solver or
  interpolation semantics;
- parameter and start-value rules reference declared covariates, random
  variables, or fixed values;
- stochastic population declarations are internally consistent;
- PKNCA exports have an explicit observation mapping and a valid dose source
  when dose output is requested;
- NONMEM exports have explicit observation mappings and user-declared CMT
  mappings when CMT is required;
- dose/event sources include required columns and units when the export spec
  requires known units;
- direct OM input trajectories are rejected in the initial prototype unless a
  later input-trajectory design enables them;
- direct OM population execution is rejected unless a future direct OM batch
  prototype exists;
- internal scenario engines and external backends are not mixed silently.

Validation should not require real FMU, OpenModelica, R, NONMEM, or CybSim
resources in normal tests.

## 9. Model Binding / External Binding Design

External binding should be a separate binding path from current internal model
binding.

Future external binding may perform:

- FMU metadata inspection through existing FMU helpers when FMPy resources are
  available, with skip-friendly diagnostics otherwise;
- direct OM class/package availability checks through optional OpenModelica
  session probes;
- requested variable existence checks when metadata is available;
- unit and `unit_source` reconciliation;
- backend capability reporting;
- optional dependency diagnostics.

Phase 28 should not require real backend checks. Normal tests should use fake
metadata and fake binding responses. Real FMU/OpenModelica probes should remain
marked optional smoke tests and should skip cleanly when resources are absent.

## 10. Lowering Design

External lowering should lower declarative external specs into external
contracts, not internal runtime objects.

Recommended mappings:

- FMU model/runtime/variables -> inert descriptor for
  `FMUSimulationRequest`;
- direct OM model/runtime/variables -> inert descriptor for
  `OMSimulationRequest`;
- external population declaration -> `ExternalStochasticPopulationSpec` or an
  inert equivalent that can later materialize to
  `ExternalPopulationMaterialization`;
- external dataset declarations -> descriptors for
  `external_dataset_bridge`;
- external metric declarations -> descriptors for
  `external_timeseries_metrics`;
- external PKNCA export declarations -> `ExternalPKNCAExportSpec` descriptors;
- external NONMEM export declarations -> `ExternalNONMEMExportSpec`
  descriptors.

Phase 28 should implement inert lowering only if it stays small and testable.
Execution dispatch, artifact writing, real batch orchestration, and real
backend availability checks should wait for Phase 29 or later.

## 11. Execution Design

Future execution should be explicit external execution:

- single FMU run through the FMU/FMPy external path;
- single direct OM run through the direct OM external path;
- FMU batch/study execution only through existing external batch contracts when
  supported;
- stochastic population materialization through
  `external_stochastic_population`;
- dataset/metric/export generation through external bridge, metrics, exports,
  and PK export contracts;
- failure handling with external diagnostics and external failed-case records,
  not internal `FailedCase` or `RunOutcome`;
- provenance that records backend, model, variables, units, seeds, case ids,
  and export specs.

Initial external `.experimentspec` execution should not support direct OM
population execution because direct OM batch execution is not implemented.
Direct OM support should initially be single-run only, or materialization-only
for population specs. If a future Phase 24A implements a safe sequential direct
OM batch runner, external `.experimentspec` execution can bind to it
explicitly.

## 12. Dataset, Metrics, and Export Design

External `.experimentspec` declarations should bind to external output
contracts:

- external long/wide datasets through `external_dataset_bridge`;
- external time-series metrics through `external_timeseries_metrics`;
- external CSV/JSON/manifest artifacts through `external_exports`;
- PKNCA concentration/dose tables through `external_pk_exports`;
- NONMEM-compatible event/observation datasets through `external_pk_exports`.

External output declarations must not route through
`core.scenarios.datasets`. Internal artifact table conventions can inform
column names, but external output builders own their own validation and
diagnostics.

## 13. Population Design

External `.experimentspec` population syntax should expose the Phase 24
materialization model:

- fixed, normal, lognormal, uniform, and categorical random variables;
- deterministic covariates;
- parameter override rules;
- start-value override rules;
- stable subject ids and case ids;
- deterministic global and per-subject seeds;
- materialization-only mode;
- future execution mode.

This must remain separate from the internal `.experimentspec` population
implementation. Conceptual alignment is useful, but external population IR
should target `ExternalStochasticPopulationSpec` and
`ExternalPopulationMaterialization`, not internal population materialization
classes.

## 14. Dose/Event Source Design for Exports

External export declarations should require explicit dose/event sources when
dose rows are needed.

Supported future source forms:

- inline normalized dose records;
- a referenced table in the spec file;
- an external CSV/JSON file reference;
- explicit dose metadata attached to external cases or outcomes, if already
  present and validated;
- a future external study declaration.

Required validation:

- PKNCA dose sources need at least ID, TIME, and dose amount columns;
- NONMEM dose sources need at least ID, TIME, and AMT columns;
- CMT is required only when the NONMEM export spec requires it, and must be
  user-declared;
- route, formulation, RATE, DUR, ADDL, II, SS, and unit columns are optional
  until explicitly requested;
- missing or unknown units are diagnostics or errors according to export unit
  policy.

Internal `DoseEvent`, CMT/EVID/AMT/RATE semantics, and internal regimen
lowering should not be the source of truth for external export declarations.

## 15. Versioning and Compatibility

Recommended version policy:

- keep current `VERSION: 1.0` behavior unchanged;
- introduce external blocks under `VERSION: 1.1`;
- reject external blocks in V1.0 with a clear diagnostic;
- keep `engine = modelica` reserved in current V1.0 semantics;
- prefer `EXTERNAL_MODEL.backend` over overloading internal
  `EXECUTION.engine`;
- preserve current parser tests and existing tutorial/spec behavior.

If implementation risk is high, Phase 28 may introduce an experimental
`VERSION: external-0.1` alias behind a narrow test contract, but the design
recommendation is a forward-compatible `VERSION: 1.1` extension.

## 16. Error and Diagnostic Policy

Diagnostics should be layer-specific and actionable:

- parser diagnostics: malformed blocks, unknown keys, duplicate declarations,
  reserved names, invalid version/block combinations;
- validation diagnostics: missing backend fields, invalid variables, invalid
  units, invalid population rules, missing dose source, missing CMT mapping,
  unsupported input trajectories;
- binding diagnostics: missing FMU file, unavailable OpenModelica, missing
  package, missing Modelica class, unavailable variable metadata;
- lowering diagnostics: unsupported lowering target, missing request fields,
  ambiguous export mapping;
- execution diagnostics: backend skip, runtime failure, missing required
  variable, partial results;
- export diagnostics: missing observation/dose table columns, unknown units,
  non-finite values, ambiguous mappings;
- optional dependency diagnostics: skip-friendly messages for FMPy,
  OpenModelica, R, NONMEM, or CybSim resources.

Diagnostics should report the external section, declaration name, field, and
recommended fix when possible.

## 17. Test Strategy for Phase 28

Phase 28 tests should be fake-first and import-safe:

- parser accepts a minimal external FMU spec;
- parser accepts a minimal direct OM spec;
- parser rejects malformed external blocks;
- parser rejects external blocks under V1.0;
- IR preserves declaration order;
- validation rejects missing FMU path for FMU backend;
- validation rejects missing Modelica class/package for direct OM backend;
- validation rejects missing requested variables;
- validation rejects unsupported input trajectories;
- validation checks unit-source vocabulary;
- validation checks PKNCA observation mapping;
- validation checks NONMEM CMT mapping policy;
- validation checks dose source requirements for PKNCA/NONMEM exports;
- inert lowering creates external descriptors or request-level specs;
- normal tests require no real FMU, OpenModelica, R, NONMEM, or CybSim;
- optional marked real backend tests remain skip-friendly;
- static checks confirm no `core.models_mo` coupling back to internal scenario
  runtime objects.

## 18. Phase 28 Prototype Scope

Recommended conservative Phase 28 scope:

- parser and IR support for `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`, and
  `EXTERNAL_VARIABLES`;
- parser and IR support for basic `EXTERNAL_DATASETS`,
  `EXTERNAL_METRICS`, and `EXTERNAL_EXPORTS`;
- static validation for backend-specific required fields, variables, units,
  dose sources, and export mappings;
- inert lowering to external request/spec descriptors if it remains small;
- fake parser/validator/lowering tests;
- no execution;
- no direct OM batch;
- no direct OM input trajectories;
- no R/PKNCA or NONMEM execution;
- no internal scenario conversion.

Population declarations may be included in Phase 28 if the implementation
stays small and maps directly to Phase 24 contracts. If that scope becomes too
large, external population syntax should be deferred to a follow-up subphase
without blocking parser/IR/validation for single external runs and table-only
exports.

## 19. Debt Tracking

Phase 27 does not resolve:

- direct OM safe options;
- direct OM case wrapper;
- sequential direct OM batch execution;
- direct OM result-file collision and timeout policy;
- direct OM input trajectories;
- direct OM parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, or result parsing;
- export hardening;
- tutorial refresh for external `.experimentspec`.

This debt is non-blocking for Phase 28 because Phase 28 can implement
parser/IR/static validation and inert lowering against stable external
contracts without executing external runtimes.

## Mandatory Roadmap Decision After Phase 27

Recommendation A: Continue to Phase 28 — External `.experimentspec`
Parser/IR/Validation Prototype.

Decision rationale:

- Phase 28 parser/IR/validation can proceed without direct OM batch execution
  because it can validate direct OM declarations and lower only single-run or
  inert descriptors.
- Phase 28 can proceed without real stochastic execution because Phase 24
  population materialization contracts already define the declaration target;
  execution can wait.
- Phase 28 can proceed without R/PKNCA/NONMEM execution because Phase 26
  table-only export contracts already define stable declaration targets.
- Phase 26 export contracts are stable enough for declarative binding because
  observation mappings, dose sources, unit diagnostics, and CMT policy are
  explicit.
- Phase 24 population contracts are stable enough for declarative binding as
  long as Phase 28 keeps population execution out of scope.
- The external syntax/IR scope is large but can be constrained to model,
  runtime, variables, datasets, metrics, exports, and optional direct mapping
  to existing external population contracts.
- Remaining direct OM debt is non-blocking for parser/IR/validation.

Blocking debt before Phase 28:

- none.

Non-blocking debt tracked after Phase 27:

- direct OM safe options and case wrapper;
- sequential direct OM batch execution;
- direct OM input trajectories and parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams/execution/result parsing;
- export hardening;
- external `.experimentspec` execution prototype.

Recommended next phase: Phase 28 — External .experimentspec Parser/IR/Validation Prototype.

## Phase 28 Prototype Implementation Note

Phase 28 implemented the first conservative external parser/IR/validation
prototype.

Implemented syntax subset:

- `VERSION: 1.1` gate for explicit external declarations;
- `EXTERNAL_MODEL` with `backend = fmu`, `backend = openmodelica`, or
  `backend = direct_om` alias, plus `fmu_path`, `model_class`,
  `package_path`, `library_paths`, and `model_id`;
- `EXTERNAL_RUNTIME` with time-grid fields, selected scalar runtime settings,
  `query_variable_metadata`, `parameters:` / `parameter_overrides:`,
  `start_values:` / `start_value_overrides:`, `backend_options:`, and
  `metadata:`;
- `EXTERNAL_VARIABLES` with ordered `variable <name>:` declarations, `source`,
  `alias`, `role`, `required`, `unit`, `unit_source`, `description`, and
  per-variable metadata;
- `EXTERNAL_DOSE_SOURCES` with explicit table/file/inline dose source
  descriptors;
- `EXTERNAL_EXPORTS` with table-only `pknca` and `nonmem` declarations,
  explicit `observation_variable`, optional `dose_source`, and explicit CMT
  policy through `cmt` / `require_cmt`.

Added IR declarations:

- `ExternalBackendKind`;
- `ExternalModelRefDecl`;
- `ExternalRuntimeDecl`;
- `ExternalVariableDecl`;
- `ExternalDoseSourceDecl`;
- `ExternalPKExportDecl`;
- `ExternalExperimentDecl`.

These declarations are carried on `ExperimentSpec.external`; they are not
represented as internal `MODEL`, `STUDY`, `REGIMENS`, or internal population
declarations.

Added validation:

- external declarations require `VERSION: 1.1`;
- V1.1 without an external branch is invalid;
- external sections in V1.0 are rejected by the parser;
- FMU backend requires `fmu_path`;
- direct OM/OpenModelica backend requires `model_class`;
- requested variables are required, preserve declaration order, and require
  unique aliases;
- variable roles and `unit_source` values are allowlisted;
- runtime time settings are checked for simple coherence;
- parameter/start override names must be non-empty;
- unsupported direct OM input-trajectory/batch/parallel backend options are
  rejected;
- PKNCA/NONMEM exports require explicit observation mappings;
- NONMEM exports with `require_cmt = true` require explicit `cmt`;
- exports referencing dose sources must reference declared dose sources.

No external execution was added. A defensive guard in
`lower_experiment_spec(...)` rejects external declarations with a clear error
instead of letting them enter the internal lowering/model-binding path.

Phase 28 did not implement:

- external execution;
- inert external lowering descriptors beyond parse/validate IR storage;
- direct OM batch execution;
- direct OM input trajectories;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution/control streams/result parsing;
- PyFMI support;
- internal scenario runtime-object conversion.

Recommended next phase after Phase 28: Phase 29 — External .experimentspec
Execution Prototype.

## Phase 29 Prototype Implementation Note

Phase 29 implements the first explicit external `.experimentspec` execution
prototype for `VERSION: 1.1`.

Implemented entry points live in
`core.scenarios.experiment_specs.external_execution` and are re-exported from
`core.scenarios.experiment_specs`:

- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

These entry points are separate from the internal preparation/lowering/execution
path. The defensive guard in `lower_experiment_spec(...)` remains in place, so
external specs cannot enter internal scenario lowering by accident.

Added prepared descriptors:

- `LoweredExternalExperiment`;
- `LoweredExternalModelSpec`;
- `LoweredExternalRuntimeSpec`;
- `LoweredExternalVariableSpec`;
- `LoweredExternalDoseSourceSpec`;
- `LoweredExternalPKExportSpec`;
- `ExternalExperimentRunResult`;
- `ExternalExperimentDiagnostic`.

Supported execution scope:

- exactly one explicit external run per call;
- FMU declarations map to `run_fmu_external(...)` through injected/default
  external runner callables;
- direct OM declarations map to `OMSimulationRequest` and
  `run_om_external(...)` through injected/default direct OM runner callables;
- requested variable source names, aliases, roles, required flags, units, and
  `unit_source` provenance are preserved in runtime requests;
- a default external bridge artifact may be built from the returned
  `ExternalSimulationOutcome` for result inspection and table-only export
  support;
- declared table-only PKNCA/NONMEM exports can be built in memory through
  `core.models_mo.external_pk_exports` when the caller supplies the explicit
  dose table referenced by `EXTERNAL_DOSE_SOURCES`.

Phase 29 intentionally does not add:

- external stochastic population execution;
- `EXTERNAL_DATASETS` or `EXTERNAL_METRICS` parser/runtime declarations;
- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI support;
- conversion to `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`,
  `RunOutcome`, `run_study`, `run_plan`, or `run_cases`.

The implementation is fake-first. Normal tests monkeypatch FMU/direct OM runner
callables and do not require real FMUs, FMPy execution, OpenModelica,
OMPython, R, PKNCA, NONMEM, CybSim resources, or notebook execution.

Roadmap decision after Phase 29:

Recommendation A: Continue to Phase 30 — Tutorial Refresh and External
`.experimentspec` Example.

Blocking debt before Phase 30:

- none for a tutorial/example phase that demonstrates explicit single-run
  external `.experimentspec` execution with fake or guarded runtimes.

Non-blocking debt tracked after Phase 29:

- direct OM safe options and case wrapper;
- sequential direct OM batch execution;
- direct OM input trajectories and parallel safety;
- real stochastic execution;
- richer external dataset/metric declarations;
- R/PKNCA execution;
- NONMEM control streams/execution/result parsing;
- export hardening;
- optional real backend smoke coverage.

Recommended next phase: Phase 30 — Tutorial Refresh and External .experimentspec Example.

## Phase 30 Tutorial Implementation Note

Phase 30 adds a minimal fake-first external `.experimentspec` tutorial:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

The example demonstrates the currently implemented external syntax subset:

- `VERSION: 1.1`;
- `EXTERNAL_MODEL` with an FMU declaration and placeholder FMU path;
- `EXTERNAL_RUNTIME` with a single-run time grid and scalar
  parameter/start-value overrides;
- `EXTERNAL_VARIABLES` with source, alias, role, required flag, unit, and
  `unit_source`;
- `EXTERNAL_DOSE_SOURCES` with an explicit table source;
- `EXTERNAL_EXPORTS` with a table-only PKNCA export.

The tutorial script parses and validates the file, prepares and lowers it with
`prepare_external_experiment(...)` and `lower_external_experiment_spec(...)`,
and executes it with `run_external_experiment_spec_file(...)` using an injected
deterministic fake FMU runner. It builds the default external bridge artifact
and an in-memory table-only PKNCA artifact from the explicit dose table.

Phase 30 does not add direct OM batch execution, input trajectories, parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution or
control/result handling, PyFMI support, or conversion to internal scenario
runtime objects.

Roadmap decision after Phase 30:

Recommendation B: Insert Phase 30A — Direct OM Sequential Options/Case/Batch
Prototype before Phase 31.

Recommended next phase: Phase 30A — Direct OM Sequential Options/Case/Batch Prototype.
