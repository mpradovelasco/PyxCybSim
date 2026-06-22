# PyxCybSim External Layer vNext Roadmap

Status: vNext kickoff roadmap after the closed Phases 22F-32 external
CybSim/OpenModelica/FMU development cycle.

This document refines the future-version sequence from
`doc/pyxcybsim_external_layer_final_handoff_report.md` and
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

## Scope and Boundary

External execution remains external. vNext work must keep runtime contracts
under `core.models_mo` and keep the explicit external `.experimentspec` path
under `core.scenarios.experiment_specs`. External outcomes must not be
converted into internal scenario runtime objects.

The current implemented baseline is:

- direct OM single-run execution through `OMSimulationRequest`,
  `OMVariableRequest`, and `run_om_external(...)`;
- direct OM sequential case/batch execution through `OMExternalCaseSpec`,
  `OMExternalBatchSpec`, `run_om_external_case_spec(...)`, and
  `run_om_external_batch(...)`;
- FMU/FMPy execution, external dataset bridge, external metrics, external
  exports, stochastic population materialization, table-only PKNCA/NONMEM
  exports, and explicit external `.experimentspec` V1.1 single-run execution.

## Debt Classification

Blocking debt for vNext Phase 1:

- none. Phase 1 is a design-only direct OM input trajectory phase.

Blocking debt before selected future prototypes:

- direct OM input trajectory prototype work requires a documented trajectory
  schema, table-file ownership policy, unit/time policy, Modelica model
  requirements, and fake-testable diagnostics;
- external `.experimentspec` tooling must distinguish internal VERSION 1.0
  specs from external VERSION 1.1 specs before new input-trajectory prototype
  work starts using or referencing declarative tooling;
- external `.experimentspec` runner semantics must remain explicit: runner
  functions execute the model, while current `dose_tables` support downstream
  table-only exports and do not feed dynamic solver inputs;
- direct OM parallel execution requires proven per-case working-directory,
  result-file, input-table, and OpenModelica session isolation;
- real stochastic execution requires explicit backend lowering, batching, seed
  reproducibility, and partial-failure semantics;
- R/PKNCA and NONMEM execution require runtime discovery, preflight, result
  schema, and error mapping before any production path is supported;
- external `.experimentspec` expansion requires matching runtime capabilities
  to exist first.

Non-blocking debt carried as documented limitations:

- timeout hardening for real OM sessions;
- optional marked real backend smoke coverage;
- guarded real external `.experimentspec` examples;
- broader export/orchestration hardening beyond the conservative table-only
  subset;
- PyFMI environment availability, provided it remains non-production.

## Recommended vNext Phases

### External Layer vNext Phase 1 - Direct OM Input Trajectory Design

Type: design phase; backend-specific; blocking design for Phase 2.

Objective: define the direct OpenModelica input trajectory contract without
implementing runtime behavior.

Deliverable:

- `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`.

Must not implement:

- trajectory dataclasses;
- table writers;
- direct OM runtime changes;
- parallel direct OM execution;
- `.experimentspec` syntax;
- stochastic execution;
- R/PKNCA, NONMEM, or PyFMI support.

### External Layer vNext Phase 1A - External .experimentspec Tooling and VS Code Task Alignment

Type: tooling phase; declarative `.experimentspec` phase; non-runtime.

Objective: align existing `.experimentspec` helper scripts and VS Code tasks
with the current split between internal VERSION 1.0 specs and external VERSION
1.1 specs with `EXTERNAL_*` blocks.

Required behavior:

- preserve internal VERSION 1.0 runner generation through
  `run_experiment_spec_file(...)`;
- preserve internal didactic lowering helpers only for internal specs;
- detect external VERSION 1.1 specs by parsing and checking `spec.external`;
- never generate external runners that call `run_experiment_spec_file(...)`,
  `lower_experiment_spec(...)`, `prepare_experiment(...)`, or
  `materialize_experiment_cases(...)`;
- provide either a safe external scaffold using
  `run_external_experiment_spec_file(...)` or a clear diagnostic;
- expose a stable `run()` entry point for generated external scaffolds so
  notebook tooling can call the same function shape;
- add VS Code task labels that distinguish internal generation from external
  tutorial/scaffold tasks;
- keep the existing internal lowering guard for external specs intact.

This phase must not implement direct OM input trajectories, direct OM parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution,
PyFMI production support, or new `.experimentspec` syntax.

Future note: the `.experimentspec` scripts and VS Code tasks must be revisited
again after the current vNext block introduces a newer external
`.experimentspec` version or expands VERSION 1.1+ syntax for input
trajectories or real execution.

### External Layer vNext Phase 1B - External .experimentspec Runner Semantics and Real-Backend Example Planning

Type: semantic/documentation phase; declarative `.experimentspec` phase;
non-runtime.

Objective: clarify the current execution semantics of external VERSION 1.1
`.experimentspec` runs before the Phase 2 input trajectory prototype.

Deliverable:

- `doc/pyxcybsim_external_experimentspec_runner_semantics.md`.

Required clarifications:

- runner functions execute the external model and return
  `ExternalSimulationOutcome`;
- `fmu_runner` injection means an FMU-compatible runner such as
  `run_fmu_external(...)` or a fake runner with the same output contract;
- `om_runner` injection means a direct OM runner such as
  `run_om_external(...)` that consumes an `OMSimulationRequest`, or a fake
  runner with the same output contract;
- current `dose_tables` are explicit post-simulation dose/event data for
  table-only PKNCA/NONMEM exports;
- current `dose_tables` do not feed FMU or direct OpenModelica solver inputs;
- scalar parameter/start overrides configure models, but they are not dynamic
  input trajectories;
- future input trajectories, not current `dose_tables`, are the planned
  dynamic solver input mechanism.

Real-backend example strategy:

- real FMU `.experimentspec` examples should be guarded around the existing
  Ryu2022 FMU, actual FMU metadata variable names, and FMPy availability;
- real direct OM `.experimentspec` examples should be guarded around
  OpenModelica, OMPython, the CybSim `package.mo` source tree, target class
  loading, and requested variable availability;
- normal sandbox tests must remain fake-first and must not require real FMU,
  OpenModelica, R, PKNCA, NONMEM, PyFMI, or CybSim resources.

This phase must not implement direct OM input trajectories, new
`.experimentspec` syntax, direct OM parallel execution, real stochastic
execution, R/PKNCA execution, NONMEM execution, PyFMI production support, or
parser/IR/runtime behavior changes.

### External Layer vNext Phase 2 - Direct OM Input Trajectory Prototype

Type: prototype phase; backend-specific; fake-first.

Objective: implement the smallest safe direct OM input trajectory subset
accepted by Phase 1.

Likely scope:

- input trajectory dataclasses;
- validation for monotonic time/value tables, interpolation policy, units, and
  ownership;
- deterministic per-case table-file writer;
- direct OM case/request adapter extension;
- fake runner tests;
- optional marked real OM smoke with a tiny wrapper model.

Must not implement:

- parallel execution;
- broad Modelica source rewriting;
- `.experimentspec` expansion;
- stochastic trajectory execution.

### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

Type: design phase; backend-specific.

Objective: define safe direct OM concurrency boundaries after trajectory file
ownership and result-file isolation are understood.

Key topics:

- OpenModelica session isolation;
- process versus thread execution;
- per-case working directories;
- input/result file collision avoidance;
- Windows cleanup and file-lock behavior;
- timeout and cancellation policy.

### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

Type: prototype phase; backend-specific; optional real smoke.

Objective: prove a conservative parallel direct OM path, or explicitly keep
sequential execution as the supported policy if session/file isolation is not
robust.

### External Layer vNext Phase 5 - External Export Hardening

Type: prototype/hardening phase; export-specific.

Objective: harden table-only PKNCA/NONMEM artifacts before any execution bridge.

Key topics:

- stricter schema diagnostics;
- unit preservation and no-conversion diagnostics;
- multi-analyte and observation mapping policy;
- BLQ/BLOQ representation policy if supported;
- deterministic collision/overwrite behavior;
- golden fixture tests.

### External Layer vNext Phase 6 - Real Stochastic Execution Design

Type: design phase; cross-backend.

Objective: design execution of materialized stochastic external populations
without changing materialization semantics.

Key topics:

- lowering materialized cases to FMU and direct OM execution;
- deterministic ordering and seed provenance;
- partial failures;
- backend-specific capabilities;
- result aggregation through external outcomes and external tables.

### External Layer vNext Phase 7 - Real Stochastic Execution Prototype

Type: prototype phase; cross-backend; fake-first.

Objective: execute materialized external population cases through explicit
external runners, with fake tests first and optional marked backend smoke.

### External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design

Type: optional design phase; runtime-specific.

Objective: design an optional R/PKNCA execution layer over existing table-only
exports.

This remains optional because table generation is already useful without
requiring R, rpy2, PKNCA, or package-version stability.

### External Layer vNext Phase 9 - Optional R/PKNCA Execution Bridge Prototype

Type: optional prototype phase; runtime-specific.

Objective: implement a guarded, preflighted R/PKNCA execution bridge if the
design is approved.

### External Layer vNext Phase 10 - Optional NONMEM Workflow Design

Type: optional design phase; runtime-specific.

Objective: design NONMEM dataset/control/execution/result handling around
explicit environment and licensing assumptions.

### External Layer vNext Phase 11 - Optional NONMEM Workflow Prototype

Type: optional prototype phase; runtime-specific.

Objective: implement only the accepted subset, likely fixture-first for result
parsing and optionally marked for real NONMEM execution.

### External Layer vNext Phase 12 - External .experimentspec Expansion Design

Type: design phase; declarative `.experimentspec` phase.

Objective: design declarative exposure only for runtime features that already
exist as explicit external contracts.

Candidate future blocks include direct OM input trajectories, external
population execution, dataset/metric descriptors, and backend-specific
execution policies. The design must keep the external V1.1 branch separate
from internal scenario lowering.

### External Layer vNext Phase 13 - External .experimentspec Expansion Prototype

Type: prototype phase; declarative `.experimentspec` phase; fake-first.

Objective: implement the accepted parser/IR/validation/lowering subset with
explicit non-conversion tests and no hidden routing into internal scenario
execution.

## Sequencing Rationale

Direct OM input trajectories are the first runtime-facing vNext debt because
they are closest to the implemented Phase 30A direct OM sequential case/batch
prototype. Phase 1A is inserted before the Phase 2 prototype because current
developer tooling must stop advertising the internal VERSION 1.0 execution
route for external VERSION 1.1 specs before new external features are added.
Phase 1B is inserted before Phase 2 because users need a precise distinction
between model execution runners, post-simulation export `dose_tables`, scalar
model overrides, and future dynamic input trajectories. Trajectory work also
affects file ownership, per-case directories, provenance, and future parallel
safety. Parallel work should wait until trajectory and result files have a
stable collision policy.

Export hardening comes before R/PKNCA and NONMEM execution because the current
table-only artifacts are the input contract for those optional runtimes. Real
stochastic execution comes before declarative expansion because the
`.experimentspec` grammar should not promise execution semantics that do not
exist in the explicit Python API.

## PyFMI Policy

PyFMI may appear in environment or packaging files as optional availability.
vNext does not support PyFMI as a production backend unless a future approved
phase explicitly designs and implements that path. Until then, there should be
no PyFMI imports in core code, no PyFMI runtime path, no PyFMI tests, and no
PyFMI tutorial usage.

## Immediate Recommendation

Decision: continue to Phase 2. Do not insert a Phase 1C real-backend example
implementation phase before the direct OM input trajectory prototype.

Recommended next phase: External Layer vNext Phase 2 - Direct OM Input
Trajectory Prototype.
