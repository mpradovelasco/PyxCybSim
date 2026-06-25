# PyxCybSim External Layer vNext Roadmap

Status: vNext roadmap after External Layer vNext Phase 16 final closure audit
and handoff.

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
- direct OM real input wrapper work requires a documented Modelica-side
  contract before prepared trajectory files can be considered solver inputs;
- external expression inputs require a wrapper/table contract audit and an
  inert wrapper registry before parser or runtime work treats any dynamic input
  target as executable;
- direct OM parallel execution requires proven per-case working-directory,
  result-file, runtime-active input-table, wrapper-parameter, and OpenModelica
  session isolation;
- real stochastic execution requires explicit backend lowering, batching, seed
  reproducibility, and partial-failure semantics;
- R/PKNCA and NONMEM execution require runtime discovery, preflight, result
  schema, and error mapping before any production path is supported; Phase 10
  defines the NONMEM workflow contract but does not implement execution;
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

Status: implemented as a conservative table-preparation prototype.

Objective: implement the smallest safe direct OM input trajectory subset
accepted by Phase 1.

Implemented scope:

- input trajectory contracts in `core.models_mo.om_input_trajectories`;
- validation for finite scalar time/value tables, strictly increasing time,
  interpolation policy, extrapolation policy, units, unit source, and safe
  trajectory identifiers;
- deterministic one-file-per-trajectory CSV writer using `time,value` columns;
- optional `OMExternalCaseSpec.input_trajectories`;
- per-case working-directory compatibility through caller-supplied case
  directories or batch `working_directory_root`;
- prepared-only file metadata and provenance on `OMSimulationRequest`;
- fake-runner sandbox tests in `tests/test_om_input_trajectories.py`.

Deferred from Phase 2:

- real Modelica consumption through wrapper models or table-file parameters;
- optional marked real OM smoke;
- richer binding modes beyond `table_file_parameter`;
- linear interpolation support;
- automatic cleanup beyond working-directory ownership;
- `.experimentspec` syntax.

Must not implement:

- parallel execution;
- broad Modelica source rewriting;
- `.experimentspec` expansion;
- stochastic trajectory execution.

Phase 2 follow-up audit: the table writer and case/batch metadata path are
covered by focused sandbox tests, but Phase 2 itself left real OM consumption
deferred. Phase 2A designed the runtime-active wrapper bridge so future
file/session isolation could account for real input file consumption rather
than prepared-only provenance.

### External Layer vNext Phase 2A - Direct OM Real Input Wrapper Design

Type: design phase; backend-specific; runtime-consumption bridge design.

Status: inserted after the Phase 2 prepared-only trajectory audit.

Objective: design the missing bridge by which a prepared direct OM trajectory
file becomes an input actually consumed by a Modelica model.

Deliverable:

- `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`.

Key conclusions:

- Phase 2 trajectory CSVs are prepared artifacts only; they are not consumed by
  `OMDirectRuntimeBackend.simulate(...)`;
- real consumption requires explicit Modelica-side structure;
- the recommended first mechanism is a user-provided or test-local wrapper
  model containing `Modelica.Blocks.Sources.CombiTimeTable` with
  `tableOnFile=true`;
- file path and table name should be passed as wrapper parameters through the
  existing `parameter_overrides` / `-override` path;
- Phase 2 CSV `time,value` is useful for audit/debug but may not be directly
  compatible with `CombiTimeTable`; Phase 2B should add a Modelica-compatible
  table writer or writer mode;
- no arbitrary Modelica source rewriting, hidden source replacement,
  `.experimentspec` syntax, FMU trajectory implementation, PyFMI support, or
  direct OM parallel execution should be added in Phase 2A.

Phase 2A decision: insert Phase 2B before Phase 3. Prepared-only trajectory
support is not enough to claim dynamic direct OM input execution, and a small
wrapper/table smoke is feasible before parallel-safety design.

### External Layer vNext Phase 2B - Direct OM Real Input Wrapper Prototype

Type: prototype phase; backend-specific; fake-first with optional marked real
OM smoke.

Status: implemented as a fake-tested wrapper/table-file parameter prototype.

Objective: prove the minimal wrapper/table-file path designed in Phase 2A.

Implemented scope:

- `OMInputTrajectoryTableFormat` with `csv` and `modelica_text`;
- preserved Phase 2 CSV audit/debug writing;
- Modelica text-table writer with `#1`, `double <tableName>(n,2)`, and
  whitespace-delimited time/value rows;
- explicit wrapper binding metadata for file path and table name parameters;
- `build_om_input_trajectory_parameter_overrides(...)`;
- `OMExternalCaseSpec.input_trajectory_table_format`;
- mapping from prepared trajectory file path/table name into
  `OMSimulationRequest.parameter_overrides`;
- fake tests proving writer output, request mapping, provenance, collision
  rejection, and sequential batch propagation;
- no `.experimentspec` expansion;
- no direct OM parallel execution.

Deferred from Phase 2B:

- optional marked real-OM smoke with a tiny `CombiTimeTable` wrapper;
- hardening of string override compatibility against real OpenModelica;
- richer binding modes, multi-column tables, and caller-owned table reuse.

Phase 2B result: the external direct OM path is runtime-override-ready for an
explicit wrapper model. Phase 2C later proves real OpenModelica consumption for
the explicit generic `CombiTimeTableSmoke.TableSignal` wrapper.

### External Layer vNext Phase 2R - Direct OM Input Trajectory / Wrapper Hardening

Type: hardening phase; backend-specific; optional real smoke.

Status: implemented for guarded real scalar override smoke. Phase 2C later
proved true table-file wrapper consumption with a tiny generic wrapper.

Objective: harden the direct OM real-runtime path after Phase 2B.

Implemented scope:

- added `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`;
- added optional `tests/test_direct_om_bicmpk_real_smoke.py`, marked
  `integration` and `modelica`;
- uses `OMExternalCaseSpec` and `run_om_external_batch(...)` to run
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`;
- records `desk.Dose.miV` as the attempted input-side name and applies
  effective scalar overrides to the overridable target `desk.Dose.m`;
- first requests `central.c[chemicals.MD]` as `central_MD`;
- if that requested variable is unavailable and `central.c[lvchems.MD]`
  returns data, plots `central.c[lvchems.MD]` with an explicit diagnostic note;
- simulates `0..86400 s` with 100 intervals;
- plots both curves under
  `experiments/sim_output/direct_om_bicmpk_dose_override_demo/`;
- returns documented skips when OMPython/OpenModelica, `CybSim/package.mo`, the
  target class, or requested names are unavailable.

Classification:

```text
real direct OM scalar override smoke
```

This smoke is not a proof that Phase 2B table-file input trajectories are
consumed by OpenModelica. The failed `desk.Dose.miV` override attempt is
documented as evidence that Direct OM cannot override arbitrary input or
equation-assigned values. The script does not rewrite CybSim source, generate
wrappers around `biCmpPK`, or convert `dose_tables` into solver inputs.

Deferred from Phase 2R and closed by Phase 2C:

- tiny real `CombiTimeTable(tableOnFile=true)` wrapper smoke proving generated
  `modelica_text` files are consumed;
- OpenModelica string `-override` hardening for file path/table name parameters
  against a real wrapper model on Windows.

Still deferred after Phase 2R:

- keep `.experimentspec` input-trajectory syntax deferred;
- keep direct OM execution sequential.

### External Layer vNext Phase 2C - Direct OM CombiTimeTable Wrapper Smoke

Type: hardening phase; backend-specific; optional real smoke.

Status: implemented with a guarded real OpenModelica wrapper smoke.

Objective: prove that a generated direct OM input trajectory table can be
consumed by an explicit Modelica wrapper using
`Modelica.Blocks.Sources.CombiTimeTable(tableOnFile=true)`.

Implemented scope:

- added `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`;
- wrapper folder policy is `core/models_mo/wrappers/<model_or_demo_name>/`;
- wrapper class is `CombiTimeTableSmoke.TableSignal`;
- wrapper declares `parameter String inputFileName` and
  `parameter String inputTableName = "u_in"`;
- wrapper uses `CombiTimeTable(tableOnFile=true, fileName=inputFileName,
  tableName=inputTableName, columns={2})` and exposes output `y`;
- added `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`;
- demo builds two `OMInputTrajectory` tables, writes `modelica_text` files,
  maps `inputFileName`/`inputTableName` through explicit parameter overrides,
  runs the wrapper through `run_om_external_batch(...)`, and plots `y`;
- added optional `tests/test_direct_om_combitimetable_wrapper_smoke.py`,
  marked `integration` and `modelica`;
- added lightweight tutorial notebooks for the CombiTimeTable wrapper demo and
  the biCmpPK scalar override demo;
- hardened direct OM string parameter overrides so wrapper `String` parameters
  are quoted in OpenModelica `-override` flags.

Real smoke result on the Phase 2C development environment:

```text
python experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

This proves real table-file input trajectory consumption for the explicit
generic wrapper path only. It does not add arbitrary wrapper generation,
hidden Modelica source rewriting, FMU input trajectories, `.experimentspec`
input-trajectory syntax, or direct OM parallel execution.

biCmpPK update in Phase 2C:

- `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` keeps
  `desk.Dose.miV` as documented context and uses `desk.Dose.m` as the actual
  scalar override target, not a trajectory;
- the script first tries `central.c[chemicals.MD]`;
- if that requested variable is unavailable and `central.c[lvchems.MD]`
  returns data, it plots `central.c[lvchems.MD]` with an explicit printed
  `VARIABLE_NAME_NOTE`.

### External Layer vNext Phase W0 - Direct OM Wrapper/Table Contract Audit

Type: documentation/design audit; backend-specific.

Status: implemented as a contract audit after Phase 2C.

Objective: record the precise Direct OM boundary between scalar overrides,
explicit Modelica wrappers, table preparation, and unsupported dynamic input
targets before expression-input parser or runtime work.

Implemented scope:

- audited the scalar override path: Direct OM simulates the original class and
  `parameter_overrides` are valid only when OpenModelica accepts the target as
  overridable;
- audited the explicit wrapper path: Direct OM simulates the wrapper class and
  passes generated `modelica_text` table paths through wrapper parameters such
  as `inputFileName` and `inputTableName`;
- audited the table preparation path: `om_input_trajectories.py` prepares
  artifacts and wrapper parameter overrides, but does not generate arbitrary
  Modelica wrapper classes;
- audited unsupported dynamic/expression input targets: requests without a
  safe scalar override or wrapper/connector contract must fail with clear
  diagnostics;
- resolved initial expression-input decisions for future X1/W6 work:
  `EXTERNAL_INPUT_TRAJECTORIES` as the first section name, explicit
  `sample = simulation_grid`, piecewise-constant interpolation first, seconds
  as Direct OM table time, one table per input, discontinuity helpers deferred,
  and an internal `core.models_mo.om_wrapper_registry` module, now implemented
  by W1.

This phase adds no parser/runtime behavior, no generated wrappers, no
`.experimentspec` syntax, and no direct OM parallel execution.

### External Layer vNext Phase W1 - Wrapper Contract And Registry IR

Type: prototype/design-support phase; backend-specific; inert data only.
Status: implemented.

Objective: introduce an internal wrapper contract and registry IR so explicit
wrappers can be identified before runtime and future expression inputs can
diagnose unsupported targets without pretending arbitrary Modelica variables
are overridable.

Implemented scope:

- added internal inert wrapper-spec objects under
  `core.models_mo.om_wrapper_registry`;
- record original model class, simulated wrapper class, wrapper source path,
  target input/connector, table source type, parameter names, table columns,
  result mappings, and provenance fields;
- added pure sandbox tests for valid/invalid registry entries;
- registered the Phase 2C `CombiTimeTableSmoke.TableSignal` wrapper as
  `combitimetable_smoke.table_signal`;
- kept the module internal and did not export it from `core.models_mo`;
- do not execute OpenModelica, generate wrapper source, or integrate
  `.experimentspec`.

### External Layer vNext Phase W2 - Explicit Wrappers As First-Class Direct OM Targets

Type: prototype phase; backend-specific; fake-first with optional marked real
smoke.

Status: implemented as fake-tested Direct OM case/request binding.

Objective: use W1 registry metadata to make existing explicit wrappers such as
`CombiTimeTableSmoke.TableSignal` first-class Direct OM targets while
preserving original-class versus simulated-wrapper provenance.

Implemented scope:

- bind existing wrapper packages through registry entries;
- add `OMExternalCaseSpec.wrapper_spec` and `wrapper_spec_id`;
- resolve explicit wrapper specs during Direct OM case/request preparation;
- keep `om_input_trajectories.py` as an artifact-preparation layer only;
- reject table trajectories without explicit wrapper contracts;
- preserve wrapper metadata/provenance on `OMSimulationRequest`;
- keep optional real OpenModelica smoke marked and skip-friendly.

### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

Type: design phase; backend-specific.

Status: implemented as a documentation/design phase.

Objective: define safe direct OM concurrency boundaries after trajectory file
ownership and result-file isolation are understood.

Deliverable:

- `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md`.

Implemented decisions:

- direct OM remains sequential as the stable supported policy;
- no thread-based real OpenModelica parallelism;
- any future true parallel prototype must use process-isolated workers, one
  OpenModelica session per worker, independent working directories, unique
  result prefixes, and preserved wrapper/table provenance;
- runtime-active `modelica_text` table files must be written under per-case
  directories;
- W2 wrapper metadata must cross any worker boundary;
- optional real parallel smoke must remain marked `modelica` / `integration`
  and skip-friendly.

### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

Type: prototype phase; backend-specific; optional real smoke.

Objective: prototype the Phase 3 process-isolated parallel-safety contract
fake-first while preserving sequential execution as the stable default.

Status: implemented as a fake-first hardening phase.

Implemented scope:

- added an explicit `parallel_mode` policy field;
- preserved `max_workers=1` / `parallel_mode="sequential"` as the stable
  Direct OM default;
- added opt-in `parallel_mode="process_isolated_prototype"` validation;
- rejected process-isolated prototype dispatch before any OpenModelica run;
- rejected injected shared real OM backend/session objects in prototype mode;
- added fake-tested diagnostics for duplicate working directories, duplicate
  result prefixes, and input trajectory cases without deterministic table
  ownership;
- did not add thread-based, shared-session, or real process-parallel
  OpenModelica execution.

### External Layer vNext Phase X1 - External Expression Inputs Design Contract

Type: design phase; external `.experimentspec` and Direct OM wrapper contract.

Objective: record the source, validation, lowering, wrapper-binding,
provenance, diagnostics, and test contract for future external expression
inputs before parser or runtime work.

Status: implemented as a documentation/contract phase.

Implemented scope:

- added `doc/pyxcybsim_external_model_expression_inputs_design.md`;
- kept current external `VERSION: 1.1` behavior unchanged;
- selected future `VERSION: 1.2` as the expression-input gate;
- selected `EXTERNAL_INPUT_TRAJECTORIES` as the canonical first section name;
- kept `EXTERNAL_INPUTS` reserved but invalid for the first parser phase;
- kept external `DYNAMIC_INPUT` rejected;
- specified a PyxCybSim-owned inert expression AST boundary;
- specified table-first lowering to `modelica_text` artifacts;
- required explicit Modelica wrapper/table-file binding before runtime
  consumption;
- recorded the X2-X6 validation and test matrix;
- did not add parser, validator, lowering, evaluator, runtime, wrapper
  generation, or OpenModelica execution behavior.

### External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR

Type: parser/IR phase; external `.experimentspec` source gate.

Objective: recognize external `VERSION: 1.2` expression-input declarations as
inert source data, without validation, lowering, table materialization, wrapper
binding, runtime execution, or OpenModelica behavior.

Status: implemented.

Implemented scope:

- added an inert `ExternalInputTrajectoryDecl` IR object;
- extended `ExternalExperimentDecl` with `input_trajectories`;
- added parser support for `VERSION: 1.2` external specs with
  `EXTERNAL_INPUT_TRAJECTORIES`;
- preserved `VERSION: 1.1` external behavior;
- kept `EXTERNAL_INPUTS` reserved and rejected;
- kept external `DYNAMIC_INPUT` rejected as an internal section;
- preserved expression source text, target names, lexical referenced names,
  kind, sample policy, interpolation, extrapolation, wrapper spec id, and
  source unit text;
- rejected callable/import/eval markers and raw Modelica expression markers at
  parser level;
- did not add static/model-bound validation, expression evaluation, lowering,
  table writing, wrapper binding, runtime execution, or OpenModelica behavior.

### External Layer vNext Phase X3 - Static And Model-Bound Validation

Type: validation phase; external `.experimentspec` source and Direct OM wrapper
contract.

Objective: validate external `VERSION: 1.2` expression-input declarations and
their explicit wrapper/model-bound contracts before any lowering or runtime
work.

Status: implemented.

Implemented scope:

- extended static validation to accept external `VERSION: 1.2` specs;
- preserved `VERSION: 1.1` external behavior and internal `VERSION: 1.0`
  behavior;
- validated `EXTERNAL_INPUT_TRAJECTORIES` kind, sample, interpolation, and
  extrapolation policies;
- kept `EXTERNAL_INPUTS` reserved and external `DYNAMIC_INPUT` rejected;
- validated inert expression sources without evaluating Python code;
- accepted the first approved source symbols/functions: `time`, `pi`, numeric
  literals, unit symbols, `sin`, `cos`, `tan`, `exp`, `log`, `sqrt`, `min`,
  `max`, and `clip`;
- rejected dimensional arguments to dimensionless functions, such as
  `sin(time)`;
- accepted dimensionless time normalization, such as `sin(time / 1 h)`;
- rejected unknown symbols/functions and unit-incompatible final expressions;
- added model-bound wrapper registry checks for missing, unknown, mismatched,
  unsupported, or target-incompatible wrapper specs;
- validated the built-in `combitimetable_smoke.table_signal` wrapper spec as
  an explicit table-file wrapper target;
- did not add expression evaluation, sampling, backend-neutral lowering, table
  writing, Direct OM request binding, runtime execution, OpenModelica
  execution, wrapper generation, or real Direct OM parallel execution.

### External Layer vNext Phase X4 - Backend-Neutral Lowering

Type: lowering phase; external `.experimentspec` source and external execution
descriptor contract.

Objective: lower validated external `VERSION: 1.2` expression-input
declarations into inert backend-neutral external execution descriptors without
sampling expressions, writing tables, binding Direct OM wrapper parameters, or
running OpenModelica.

Status: implemented.

Implemented scope:

- added `LoweredExternalInputTrajectorySpec`;
- added `LoweredExternalExperiment.input_trajectories`;
- `prepare_external_experiment(...)` now uses model-bound validation before
  lowering external specs;
- lowered expression-input descriptors preserve target input, expression
  source, referenced names, source unit, kind, sample policy, interpolation,
  extrapolation, wrapper spec id, metadata, binding metadata, and provenance;
- binding metadata records the table-first/wrapper-required policy, deferred
  table materialization, deferred runtime binding, declared model class, and
  resolved wrapper registry metadata when available;
- `run_external_experiment_spec(...)` rejects specs with lowered expression
  inputs before runtime so the current execution path cannot silently ignore
  them;
- specs without `EXTERNAL_INPUT_TRAJECTORIES` preserve the prior external
  runner/fake-runner behavior;
- did not add expression evaluation, table materialization, Direct OM wrapper
  parameter binding, OpenModelica execution, wrapper generation, or real Direct
  OM parallel execution.

### External Layer vNext Phase X5 - Expression Evaluator And Table Materialization

Type: materialization phase; external `.experimentspec` expression inputs and
Direct OM table artifact preparation.

Objective: evaluate validated and lowered external expression-input
declarations on the declared simulation grid and write deterministic
Modelica-compatible table artifacts without binding those artifacts to Direct
OM runtime requests.

Status: implemented.

Implemented scope:

- added `MaterializedExternalInputTrajectory`;
- added `materialize_external_input_trajectory_tables(...)`;
- extended the trusted expression AST evaluator with `sin`, `cos`, and `tan`,
  matching the already-approved external expression-input validation contract;
- samples only `sample = simulation_grid` using `EXTERNAL_RUNTIME`
  `number_of_intervals` or `output_interval`;
- evaluates `time` in the declared runtime time unit and writes Direct OM table
  time in numeric seconds;
- converts sampled values to the declared external input `unit` when present;
- writes one scalar Phase 2B/2C `modelica_text` table per expression-input
  target through `prepare_om_input_trajectory_files(...)`;
- records source expression, sampled source times, table times, units, table
  path, table name, wrapper spec id, wrapper metadata, and no-runtime-binding
  provenance;
- keeps `run_external_experiment_spec(...)` blocked for expression-input specs
  until a later wrapper binding/runtime phase;
- did not add Direct OM wrapper parameter binding, OpenModelica execution,
  wrapper generation, external `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT`,
  PyFMI, FMU trajectories, R/PKNCA, NONMEM, internal input compilation
  coupling, or real Direct OM parallel execution.

### External Layer vNext Phase X6 - Direct OM Wrapper Integration Through Tables

Type: binding phase; external `.experimentspec` expression inputs and Direct
OM wrapper request preparation.

Objective: bind already materialized external expression-input table artifacts
to explicit Direct OM wrapper parameters and fake-tested request construction,
without generating wrappers or changing arbitrary Modelica source.

Status: implemented.

Implemented scope:

- added a caller-owned `input_trajectory_files` path on `OMExternalCaseSpec`
  for pre-materialized `OMInputTrajectoryFile` artifacts;
- added `BoundExternalInputTrajectoryOMCase`;
- added
  `bind_materialized_external_input_trajectory_tables_to_om_case(...)`;
- requires Phase X5 `MaterializedExternalInputTrajectory` artifacts to carry an
  explicit `explicit_table_file_wrapper` registry spec;
- creates Direct OM cases that simulate the wrapper class and preserve the
  declared/original model class as provenance;
- maps table path and table name through existing
  `build_om_input_trajectory_parameter_overrides(...)`;
- preserves wrapper spec id, wrapper class, wrapper source path, table file
  path, table name, expression source, sampled grid, units, and cleanup policy
  metadata/provenance;
- fake-runner tests prove the generated `inputFileName` and `inputTableName`
  overrides reach `OMSimulationRequest.parameter_overrides`;
- `run_external_experiment_spec(...)` remains blocked for specs containing
  `EXTERNAL_INPUT_TRAJECTORIES`; callers must explicitly materialize and bind
  tables before Direct OM request execution;
- did not add tutorial/notebook material, OpenModelica mandatory execution,
  wrapper generation, external `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT`,
  PyFMI, FMU trajectories, R/PKNCA, NONMEM, internal input compilation
  coupling, or real Direct OM parallel execution.

### External Layer vNext Phase X7 - Tutorial And Notebook Visibility

Type: tutorial/documentation visibility phase; fake-first.

Objective: make the implemented X5/X6 external expression-input table path
visible without adding runtime semantics.

Status: implemented.

Implemented scope:

- added `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`;
- added
  `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb`;
- added focused import/helper coverage in
  `tests/test_experiment_spec_external_input_trajectories.py`;
- the tutorial validates and prepares a minimal external `VERSION: 1.2`
  `EXTERNAL_INPUT_TRAJECTORIES` source, materializes deterministic
  `modelica_text` tables, binds them to the explicit
  `CombiTimeTableSmoke.TableSignal` wrapper request path, and inspects the
  generated `inputFileName`/`inputTableName` overrides through a fake Direct OM
  runner;
- after Phase W6, the tutorial also demonstrates the fake-first
  `run_external_experiment_spec(...)` integration gate that materializes and
  binds tables internally when the caller supplies an explicit artifact root;
- no OpenModelica mandatory execution, wrapper generation, parser grammar
  change, broad `.experimentspec` runtime execution, external
  `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT`, PyFMI/FMU trajectories,
  R/PKNCA, NONMEM, internal input compilation coupling, or real Direct OM
  parallel execution was added.

### External Layer vNext Phase W6 - Optional `.experimentspec` Integration Gate

Type: fake-first runtime integration phase; external `.experimentspec` path.

Objective: open only the table-first `VERSION: 1.2`
`EXTERNAL_INPUT_TRAJECTORIES` execution gate through X5 materialization and X6
explicit wrapper binding.

Status: implemented.

Implemented scope:

- added an optional `external_input_output_dir` parameter to
  `run_external_experiment_spec(...)` and `run_external_experiment_spec_file(...)`;
- specs with `EXTERNAL_INPUT_TRAJECTORIES` require that explicit output root
  or `EXTERNAL_RUNTIME working_directory` before table artifacts are written;
- the runner branch materializes deterministic `modelica_text` tables through
  the X5 helper, binds them through the X6 explicit wrapper helper, then runs
  the resulting Direct OM wrapper case through the existing runner abstraction
  or an injected fake runner;
- request-visible `inputFileName` and `inputTableName` overrides and wrapper
  metadata remain inspectable in the `OMSimulationRequest`;
- W6 does not change parser grammar, add `EXTERNAL_INPUTS`, add external
  `DYNAMIC_INPUT`, register generated wrappers, make analytic wrappers the
  default path, or require OpenModelica in sandbox validation.

### External Layer vNext Phase W7 - Guarded `.experimentspec` Table-First Runtime Smoke

Type: optional runtime evidence phase; marked `modelica`.

Objective: add skip-friendly real OpenModelica evidence for the W6 table-first
`run_external_experiment_spec(...)` path without making real OpenModelica part
of mandatory sandbox validation.

Status: implemented.

Implemented scope:

- adds a W7 runtime-smoke mode to
  `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`;
- uses `CombiTimeTableSmoke.TableSignal` and calls
  `run_external_experiment_spec(...)` with explicit artifact ownership;
- preserves W6/X5/X6 propagation: validated/lowered `.experimentspec` ->
  deterministic `modelica_text` table -> explicit wrapper binding -> existing
  Direct OM runtime abstraction;
- writes a deterministic JSON report with table artifact paths, wrapper
  metadata, table provenance, parameter overrides, OpenModelica version when
  available, diagnostics, result-file provenance, raw sampled values,
  deterministic piecewise-constant runtime expected values, runtime values,
  tolerances, and pass/fail/skip status;
- keeps fake/sandbox W6 tests as the mandatory authority.

Exclusions:

- no parser grammar changes, `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT`, or
  broad `.experimentspec` runtime expansion;
- no automatic generated analytic wrapper registration, binding, or default
  runtime selection;
- no mandatory sandbox OpenModelica execution.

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

Phase 5 implementation note:

- table-only PK export artifacts now carry explicit schema metadata
  (`pyxcybsim.external_pk_export`, schema version `1.0`) and table-column
  shape metadata in memory and file sidecars;
- builders reject generated-column and metadata-column collisions with
  structured `ExternalPKExportDiagnostic` errors instead of silently
  overwriting table values;
- NONMEM export builders preserve the declared observation value column when
  explicitly supplied, while retaining the historical default `DV` behavior;
- external `.experimentspec` export construction rejects duplicate lowered
  export artifact names and ambiguous dose table aliases before creating
  artifacts;
- R/PKNCA execution, NONMEM control streams, NONMEM execution, BLQ/BLOQ policy,
  and solver-input reinterpretation remain deferred.

### External Layer vNext Phase 6 - Real Stochastic Execution Design

Type: design phase; cross-backend.

Status: completed as documentation/design.

Objective: design execution of materialized stochastic external populations
without changing materialization semantics.

Key topics:

- lowering materialized cases to FMU and direct OM execution;
- deterministic ordering and seed provenance;
- partial failures;
- backend-specific capabilities;
- result aggregation through external outcomes and external tables.

Phase 6 design outcome:

- keeps `ExternalStochasticPopulationSpec`,
  `ExternalPopulationMaterialization`, seed derivation, subject/case ids,
  covariates, sampled variables, parameter overrides, and start-value
  overrides unchanged;
- places execution after materialization and before external dataset bridging;
- defines future explicit execution/result/failure artifacts without turning
  materialization records into runtime-active objects;
- maps FMU execution through `ExternalCaseSpec` and the existing
  `run_external_batch(...)` runner injection path;
- maps Direct OM execution through a future materialized-case to
  `OMExternalCaseSpec` adapter, preserving the existing sequential
  `run_om_external_batch(...)` policy and Direct OM diagnostics;
- requires deterministic `case_order`, seed/provenance retention, explicit
  backend capability checks, and per-case partial-failure records;
- routes successful `ExternalSimulationOutcome` values to the existing external
  dataset bridge, while failures remain diagnostics;
- keeps table-only PKNCA/NONMEM exports and metrics downstream of bridged
  tables, with no runtime execution or dose-table-as-solver-input conversion.

Explicit exclusions:

- no runtime implementation in Phase 6;
- no new public API;
- no `.experimentspec` syntax expansion;
- no Direct OM parallel execution;
- no R/PKNCA or NONMEM execution.

### External Layer vNext Phase 7 - Real Stochastic Execution Prototype

Type: prototype phase; cross-backend; fake-first.

Status: implemented as a fake-first Python API prototype.

Objective: execute materialized external population cases through explicit
external runners, with fake tests first and optional marked backend smoke.

Phase 7 implementation outcome:

- adds minimal stochastic execution plan/result/failure artifacts in
  `core.models_mo.external_stochastic_population`;
- lowers ordered materialized population cases to existing FMU
  `ExternalBatchSpec`/`ExternalCaseSpec` runner primitives;
- lowers ordered materialized population cases to Direct OM
  `OMExternalBatchSpec`/`OMExternalCaseSpec` runner primitives;
- executes both backend families only through explicit runner injection or
  existing explicit backend runners;
- preserves deterministic `case_order`, `case_id`, `population_id`,
  `subject_id`, population/subject seeds, covariates, sampled random variables,
  parameter overrides, start-value overrides, metadata, and provenance on
  successes and failures;
- records partial failures as `ExternalStochasticFailedCase` records and keeps
  failures out of fake `ExternalSimulationOutcome` rows;
- proves successful outcomes can flow to the existing external dataset bridge
  without moving dataset/export/metrics logic into execution;
- keeps ordinary validation fake-first and does not require real FMU,
  OpenModelica, R/PKNCA, or NONMEM execution.

Explicit exclusions:

- no `.experimentspec` syntax expansion;
- no Direct OM parallel execution;
- no mandatory real backend smoke;
- no R/PKNCA or NONMEM execution;
- no dose-table-as-solver-input conversion.

### External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design

Type: optional design phase; runtime-specific.

Status: completed as documentation/design.

Objective: design an optional R/PKNCA execution layer over existing table-only
exports.

This remains optional because table generation is already useful without
requiring R, rpy2, PKNCA, or package-version stability.

Phase 8 design outcome:

- keeps the current `ExternalPKNCAExportArtifact` and deterministic
  `pknca_concentration.csv` / `pknca_dose.csv` files as the future bridge
  input contract;
- preserves the table-only metadata flags on the input export artifacts and
  requires any future R execution result to be a separate artifact family that
  references, rather than mutates, the export manifest;
- defines future execution descriptor/result/failure/diagnostic artifacts for
  optional PKNCA runs;
- chooses fake-first runner injection as the mandatory Phase 9 validation
  authority;
- recommends `rpy2` through the existing `core.models_r.pknca_wrapper.PKNCAClient`
  as the first optional real backend, with `Rscript` subprocess execution
  reserved for later hardening;
- requires explicit preflight and skip diagnostics for missing R, rpy2, or
  PKNCA;
- keeps NONMEM execution, `.experimentspec` syntax, metrics-layer integration,
  broad unit conversion, and dose-table-as-solver-input conversion out of
  scope.

### External Layer vNext Phase 9 - Optional R/PKNCA Execution Bridge Prototype

Type: optional prototype phase; runtime-specific.

Status: implemented as a fake-first Python API prototype.

Objective: implement the guarded, fake-first R/PKNCA execution bridge designed
in Phase 8, with optional preflighted real PKNCA execution only when the
runtime is available.

Implemented Phase 9 subset:

- explicit execution descriptor/result/failure/diagnostic artifacts;
- validation of existing table-only PKNCA export artifacts;
- deterministic execution-result metadata, diagnostics, raw-result, optional
  wide-metric, and manifest artifacts;
- fake runner tests that require no R runtime;
- explicit custom runner injection;
- optional `PKNCAClient` backend selection guarded by
  `allow_real_execution=True` and an `rpy2` availability preflight;
- structured failed-execution artifacts for skipped/missing runtime and runner
  failures.

Must not implement in Phase 9:

- Rscript backend unless explicitly approved;
- NONMEM execution or result parsing;
- new `.experimentspec` syntax;
- broad unit conversion;
- automatic metrics-layer integration;
- dose tables as solver inputs.

### External Layer vNext Phase 10 - Optional NONMEM Workflow Design

Type: optional design phase; runtime-specific.

Status: implemented as a documentation-only design.

Objective: design NONMEM dataset/control/execution/result handling around
explicit environment and licensing assumptions.

Implemented Phase 10 design decisions:

- the input contract is an existing table-only `ExternalNONMEMExportArtifact`
  or its written `nonmem_events.csv` plus `external_pk_export_metadata.json`,
  `external_pk_export_diagnostics.json`, and
  `external_pk_export_manifest.json`;
- NONMEM execution results must be a separate artifact family that references
  the input export manifest or table fingerprints instead of mutating
  table-only export metadata;
- a future `ExternalNONMEMExecutionSpec` should record control-stream policy,
  model identity, column mappings, output root, overwrite policy, runtime
  policy, provenance, and any fixture/parser expectations;
- control-stream generation is deferred to Phase 11 and must remain
  deterministic, reviewable, caller-owned, and shell-free; Phase 10 does not
  author `.ctl` files;
- executable discovery and licensing are explicit preflight concerns for a
  later optional real path; sandbox validation must not call `nmfe`, `nonmem`,
  vendor scripts, shells, or license servers;
- command construction is data-only in Phase 10 and the first prototype should
  build an argument-vector request object rather than command strings;
- result and listing parsing should be fixture-first, beginning with stable
  table/listing fixtures and structured diagnostics before any real NONMEM
  run is attempted;
- successful future runs should write deterministic metadata, diagnostics,
  manifest, copied/declared control stream, raw tables, and normalized summary
  outputs; failed/skipped runs should write metadata, diagnostics, and manifest
  sidecars without pretending that estimates exist;
- NONMEM workflow artifacts stay in the external Modelica/pharmacometric export
  layer and must not be merged into `.experimentspec` syntax, metrics
  execution, internal datasets, or simulation orchestration during Phase 10.

Must not implement in Phase 10:

- Python runtime code;
- NONMEM control-stream generation;
- NONMEM executable discovery;
- subprocess or shell dispatch;
- NONMEM result/listing parser implementation;
- real NONMEM, R/PKNCA, FMU, or OpenModelica execution;
- executable `.experimentspec` NONMEM syntax;
- implicit unit conversion or reinterpretation of dose/export tables as solver
  inputs.

### External Layer vNext Phase 11 - Optional NONMEM Workflow Prototype

Type: optional prototype phase; runtime-specific.

Status: implemented as a fake-first Python API prototype.

Objective: implement only the accepted Phase 10 subset: fake-first
descriptor/request/result/failure artifacts, deterministic artifact writing,
fixture-first result/listing parser helpers, and data-only prepared execution
requests. Real NONMEM execution must remain optional future work and must not
become part of ordinary sandbox validation.

Implemented Phase 11 subset:

- `core.models_mo.external_nonmem_execution` with explicit runtime,
  descriptor, request, result, failed-execution, and diagnostic artifacts;
- validation of existing table-only `ExternalNONMEMExportArtifact` inputs and
  written `nonmem_events.csv` export directories;
- deterministic in-memory table fingerprints and manifest references;
- fake/custom runner injection without real NONMEM execution;
- deterministic execution metadata, diagnostics, raw-result, and manifest
  artifacts;
- fixture-first parser helpers for normalized result tables and listing
  diagnostics;
- focused sandbox tests proving import safety, fake-first execution,
  separate artifact writing, invalid-contract rejection, custom runner
  failures, and fixture parser behavior.

Must not implement in Phase 11:

- real NONMEM execution, executable discovery, license checks, or external
  service calls;
- shell/process dispatch or command-string execution;
- production control-stream generation;
- live-run result/listing parsing;
- executable NONMEM `.experimentspec` syntax;
- implicit unit conversion, dose-table-as-solver-input conversion, or mutation
  of table-only export metadata.

### External Layer vNext Phase 11R - Optional Real R/PKNCA Smoke

Type: optional integration-smoke phase; runtime-specific.

Status: implemented as a marked, preflighted optional real-runtime smoke over
the existing Phase 9 `PKNCAClient` backend.

Objective: add marked, skip-friendly evidence that the Phase 9
`PKNCAClient` path can call a real R/PKNCA runtime when `rpy2`, R, and PKNCA
are available. Missing runtime support must produce clean skips or failed
runtime diagnostics, not ordinary validation failures.

This phase must not make R/PKNCA mandatory, must not move PKNCA-specific
assumptions into dataset contracts, and must not broaden unit conversion or
metrics-layer integration.

Implemented Phase 11R subset:

- `tests/test_external_pknca_execution_real_smoke.py` is marked `r` and is
  outside ordinary sandbox validation;
- the smoke builds a tiny table-only `ExternalPKNCAExportArtifact` with the
  existing export helpers and writes an input manifest;
- the smoke uses `ExternalPKNCARuntimeSpec(backend="pknca_client",
  allow_real_execution=True, auto_install=False)`;
- canonical R/rpy2/PKNCA preflight gates the real runtime path, with direct
  test skips for unavailable optional runtime support;
- successful execution proves separate execution metadata, raw results,
  diagnostics, manifest artifacts, input-manifest references, and unchanged
  input export metadata.

### External Layer vNext Phase 11O - Direct OM Real Process-Isolated Parallel Execution

Type: optional prototype phase; runtime-specific.

Objective: convert the Phase 3/4 process-isolation diagnostics into an
explicit opt-in real Direct OM parallel execution path while preserving the
stable sequential default.

The required contract is:

```text
parallel_mode = sequential          # default
parallel_mode = process_isolated    # explicit opt-in
```

The real path must use one worker process and one OpenModelica/OMPython
session per concurrent case, per-case working directories, unique result
prefixes, per-case runtime-active table files, deterministic output ordering,
partial-failure diagnostics, and robust best-effort Windows cleanup. It must
not expose new `.experimentspec` syntax during this phase.

Implemented Phase 11O subset:

- `OMExternalExecutionPolicy.parallel_mode` keeps `sequential` as the stable
  default and adds explicit `process_isolated` opt-in real dispatch;
- `process_isolated_prototype` remains validation-only historical coverage;
- process-isolated dispatch rejects in-process `runner=` and shared
  `OMDirectRuntimeBackend` objects;
- worker dispatch uses Python process isolation, one Direct OM backend/session
  per worker, per-case request payloads, deterministic declared-case ordering,
  structured partial failures, and provenance-visible worker/request metadata;
- sandbox coverage proves ordering, partial failure reporting, duplicate
  artifact diagnostics, and shared-backend/shared-runner rejection without
  requiring OpenModelica;
- `tests/test_om_external_runner_process_isolated_real_smoke.py` is an
  optional `integration`/`modelica` smoke that proves the real
  `CombiTimeTableSmoke.TableSignal` wrapper path when OpenModelica/OMPython
  pass preflight.

### External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge Design

Type: design phase; external Modelica knowledge/capability phase.

Objective: design how PyxCybSim records what is known about CybSim and
OpenModelica models before exposing more declarative `.experimentspec`
features or any future generated-wrapper binding.

The design should distinguish:

- model knowledge: original class, source path/hash, parameters, start values,
  variables, inputs/connectors, outputs/result variables, units when available,
  and supported or unsupported override targets;
- wrapper capability: known scalar override targets, known table-wrapper
  targets, explicit wrapper specs, generated-wrapper eligibility, unsupported
  targets, diagnostics, and optional smoke evidence;
- wrapper binding: the concrete reviewed route used for execution, kept
  separate from knowledge and capability records.

This phase must not auto-register generated wrappers, auto-bind generated
wrappers, generate source at runtime, modify CybSim source, infer targets from
output names, or accept raw Modelica fragments.

Implemented Phase 12 deliverable:

- `doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md` defines the
  inert model knowledge and capability contract;
- `CybSim/` is identified as the primary read-only source repository for
  future knowledge extraction when present;
- Phase 13 should extract/curate source-backed fixtures from `CybSim/`, with
  `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo` and
  `CombiTimeTableSmoke.TableSignal` as the initial candidates;
- the design separates model knowledge, wrapper capability, and concrete
  wrapper binding;
- generated-wrapper eligibility remains non-binding metadata;
- OpenModelica metadata probes remain optional, skip-friendly evidence rather
  than mandatory sandbox validation.

### External Layer vNext Phase 13 - CybSim/OpenModelica Model Knowledge Prototype

Type: prototype phase; external Modelica knowledge/capability phase;
fixture-first.

Objective: implement only the accepted inert model-knowledge subset, likely
using manual or JSON fixture descriptors for known models, a small internal
catalog, consistency checks against the wrapper registry, and optional
skip-friendly OpenModelica metadata probes when the runtime is available.

Initial candidates include `biCmpPK` as a realistic CybSim model and
`CombiTimeTableSmoke.TableSignal` as a known explicit wrapper capability.
For `biCmpPK`, Phase 13 should inspect `CybSim/` as the key source repository
and derive fixtures from `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo` without
editing CybSim source.

This phase must not generate wrappers automatically, change `.experimentspec`,
execute models as part of normal sandbox validation, or depend on
OpenModelica metadata availability.

Implemented Phase 13 deliverable:

- `core/models_mo/om_model_knowledge.py` adds import-safe, inert descriptor and
  catalog dataclasses for model identity, variables, capabilities, evidence,
  unsupported-target diagnostics, wrapper capability references, and catalog
  lookup;
- `tests/test_om_model_knowledge.py` covers import safety without optional
  runtimes, JSON-like metadata shape, catalog lookup, source hashes,
  `desk.Dose.m` scalar capability, source-observed `desk.Dose.oV`,
  unsupported `desk.Dose.miV`, unknown-target diagnostics, wrapper-registry
  consistency for `combitimetable_smoke.table_signal`, and generated-wrapper
  eligibility remaining non-binding;
- fixture descriptors cover
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, grounded in
  `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo`, and
  `CombiTimeTableSmoke.TableSignal`, grounded in the existing wrapper source
  and default wrapper registry;
- the implementation does not execute OpenModelica, add metadata probes,
  expose `.experimentspec` syntax, bind generated wrappers, modify CybSim
  source, or touch datasets/export/metrics semantics.

### External Layer vNext Phase 14 - External .experimentspec Expansion Design

Type: design phase; declarative `.experimentspec` phase.

Objective: design declarative exposure only for runtime features that already
exist as explicit external contracts and, where model-specific targets are
needed, can be validated against model knowledge and wrapper capabilities.

Candidate future blocks include `EXTERNAL_INPUT_TRAJECTORIES`, external export
descriptors, PKNCA/NONMEM artifact descriptors, explicit Direct OM backend
policy, references to model-knowledge or wrapper-spec identifiers, diagnostics
for targets without capabilities, and reserved future routes for generated
wrapper binding. The design must keep `EXTERNAL_INPUTS` reserved, keep
internal `DYNAMIC_INPUT` unavailable in external specs, and keep the external
branch separate from internal scenario lowering.

Implemented Phase 14 deliverable:

- `doc/pyxcybsim_external_experimentspec_expansion_design.md` defines the
  accepted fake-first Phase 15 boundary;
- current `VERSION: 1.1` behavior remains stable and `VERSION: 1.2` remains
  the gate for `EXTERNAL_INPUT_TRAJECTORIES`;
- the first recommended implementation slice is an optional
  `EXTERNAL_MODEL.model_knowledge_id` reference plus static/model-bound
  diagnostics against `default_om_model_knowledge_catalog()` and
  `default_om_wrapper_registry()`;
- model knowledge, wrapper capability, and concrete wrapper binding remain
  distinct;
- generated-wrapper eligibility remains non-binding metadata;
- PKNCA/NONMEM exports remain table-only and Direct OM process-isolated
  parallel execution remains an explicit Python API option, not declarative
  syntax;
- Phase 14 adds no parser, IR, validator, lowering, runtime, dataset, export,
  metrics, tests, tutorials, or Modelica-source changes.

### External Layer vNext Phase 15 - External .experimentspec Expansion Prototype

Type: prototype phase; declarative `.experimentspec` phase; fake-first.

Objective: implement the accepted parser/IR/validation/lowering subset with
explicit non-conversion tests, model-knowledge and wrapper-registry binding
where approved, fake-first request preparation, and no hidden routing into
internal scenario execution.

This phase must keep out automatic generated-wrapper binding, raw Modelica
strings, Python callables, PyFMI production paths, mandatory R/PKNCA, real
NONMEM execution, and Direct OM parallel execution as a default path.

Implemented Phase 15 deliverable:

- `EXTERNAL_MODEL.model_knowledge_id` is preserved in parser/IR for external
  specs and remains optional;
- model-bound validation resolves explicit ids, supports unique model-class
  lookup through `default_om_model_knowledge_catalog()`, checks model-class
  mismatches, validates known result/output sources, and emits diagnostics for
  unknown, source-observed, unsupported, scalar-override, and generated-wrapper
  candidate targets;
- `default_om_wrapper_registry()` remains the concrete reviewed route for
  expression-input wrapper binding; generated-wrapper eligibility remains
  non-binding diagnostic metadata;
- external lowering records inert model-knowledge provenance on
  `LoweredExternalModelSpec` without executing OpenModelica or changing backend
  dispatch;
- source-hash metadata for the checked-in Phase 13 descriptors was refreshed
  to match the current read-only `CybSim` and wrapper source bytes;
- focused sandbox tests cover parser preservation, static shape validation,
  model-bound catalog diagnostics, lowered provenance, wrapper-registry
  compatibility, and existing V1.1/V1.2 guardrails.

### External Layer vNext Phase 15W - Explicit Modelica Wrapper Authoring Guide

Type: documentation-only phase; expert-facing wrapper authoring and book-source
phase.

Objective: create a comprehensive expert-facing guide for authoring explicit
Modelica wrappers for CybSim/OpenModelica models, documenting safe control
routes, wrapper patterns, registry/capability metadata, diagnostics, validation
checklists, anti-patterns, process-isolated Direct OM considerations,
`.experimentspec` integration expectations, and future automatic
generated-wrapper binding prerequisites.

Position: after Phase 15 - external `.experimentspec` expansion prototype, and
before Phase 16 - final closure audit and handoff.

Status:

Implemented as documentation-only expert wrapper authoring guidance. Phase 15W
created `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` and did
not change runtime code, parser/IR/lowering/execution behavior, tests,
notebooks, `.experimentspec` grammar, Modelica wrapper source, generated
artifacts, or scientific model implementations.

Deliverable:

- `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md`.

Constraints:

- documentation-only;
- no runtime behavior changes;
- no parser/IR/lowering/execution changes;
- no `.experimentspec` grammar changes;
- no Modelica wrapper source changes;
- no tests or notebooks unless only documentation references require
  correction;
- no automatic generated-wrapper binding;
- no generated-wrapper registration or default generated-wrapper execution;
- no PyFMI;
- no mandatory R/PKNCA;
- no mandatory NONMEM;
- no Direct OM parallel as default.

### External Layer vNext Phase 16 - Final Closure Audit And Handoff

Type: documentation and validation audit phase.

Status: implemented as the final closure audit for the expanded vNext block.

Objective: close the expanded vNext block by auditing roadmap, debt register,
documentation index, book integration notes, prompt handoff text, marked tests,
tutorials, and examples.

The closure must state what is productive, opt-in, optional smoke, reserved, or
future-only. Out-of-block items include PyFMI production support, automatic
generated-wrapper binding, mandatory NONMEM execution, mandatory R/PKNCA,
Direct OM parallel as a default, `EXTERNAL_INPUTS` umbrella syntax, and
discontinuous or eventful expression helpers.

Closure classification:

- Productive: existing external outcome adapters, table-only external dataset
  and export artifacts, direct OM sequential case/request surfaces already
  covered by sandbox tests, and external `.experimentspec` V1.1 behavior.
- Opt-in productive: explicit Python APIs for Direct OM process-isolated
  parallel execution and optional R/PKNCA execution bridge paths, when their
  own runtime preconditions and flags are supplied.
- Fake-first: external stochastic execution, NONMEM execution bridge, and the
  Phase 15 external `.experimentspec` model-knowledge validation/lowering
  prototype.
- Optional real smoke: guarded OpenModelica wrapper/table smokes, guarded
  process-isolated Direct OM smoke, guarded R/PKNCA smoke, and guarded reviewed
  generated-wrapper runtime evidence.
- Reserved: `EXTERNAL_INPUTS` umbrella syntax, external `DYNAMIC_INPUT`,
  executable PKNCA/NONMEM `.experimentspec` syntax, and broader declarative
  runtime binding not explicitly designed.
- Future-only: PyFMI production support, automatic generated-wrapper binding,
  arbitrary Modelica source rewriting, default Direct OM parallel execution,
  mandatory OpenModelica/FMUs/R/PKNCA/NONMEM validation, and discontinuous or
  eventful expression helpers without a later policy.

Closure findings:

- Phase 15 remains recorded as the accepted fake-first external
  `.experimentspec` expansion prototype.
- Phase 15W remains recorded as documentation-only explicit Modelica wrapper
  authoring guidance.
- Model knowledge, wrapper capability, and concrete wrapper binding remain
  separate concepts.
- Generated-wrapper eligibility and reviewed artifacts remain non-binding
  evidence unless explicitly supplied and authorized by a caller; automatic
  generated-wrapper binding is not implemented.
- Table-only exports remain export/dataset artifacts, not solver input
  semantics.

## Sequencing Rationale

Direct OM input trajectories are the first runtime-facing vNext debt because
they are closest to the implemented Phase 30A direct OM sequential case/batch
prototype. Phase 1A is inserted before the Phase 2 prototype because current
developer tooling must stop advertising the internal VERSION 1.0 execution
route for external VERSION 1.1 specs before new external features are added.
Phase 1B is inserted before Phase 2 because users need a precise distinction
between model execution runners, post-simulation export `dose_tables`, scalar
model overrides, and future dynamic input trajectories. Trajectory work also
affects file ownership, per-case directories, provenance, real table-file
consumption, wrapper source loading, and future parallel safety. Parallel work
should wait until trajectory/result files have a stable collision policy, at
least one explicit wrapper-consumption path has been prototyped, and the
W0/W1/W2 wrapper contract and binding path have been recorded.

Export hardening comes before R/PKNCA and NONMEM execution because the current
table-only artifacts are the input contract for those optional runtimes. Real
stochastic execution comes before declarative expansion because the
`.experimentspec` grammar should not promise execution semantics that do not
exist in the explicit Python API.

The expanded vNext block is closed by Phase 16. Phase 10 defines the NONMEM
workflow around table/request/result artifacts without making NONMEM mandatory.
Phase 11 implements only that accepted fake-first subset. Phase 11R adds
optional real R/PKNCA smoke evidence over the already guarded Phase 9 backend.
Phase 11O adds optional real process-isolated Direct OM evidence while
preserving the sequential default and avoiding declarative syntax changes.
Phase 12 designs the CybSim/OpenModelica model-knowledge layer, Phase 13
implements the fixture-first inert catalog, Phase 14 designs the expanded
external `.experimentspec` surface, Phase 15 prototypes the accepted fake-first
subset, Phase 15W documents explicit Modelica wrapper authoring, and Phase 16
closes the roadmap/status handoff.

Phase 12 and Phase 13 are inserted before the `.experimentspec` expansion
because external specs should not expose declarative model-specific targets
until a stable knowledge layer can say which parameters, inputs, outputs,
units, wrappers, capabilities, unsupported targets, and smoke evidence are
known for the referenced model. This keeps model knowledge, wrapper capability,
and wrapper binding separate, and keeps future automatic generated-wrapper
binding prepared but not implemented.

Phase 14 uses those explicit contracts to decide what can be exposed
declaratively. Phase 15 implements the accepted fake-first subset. Any
capability lacking a stable descriptor, validation, lowering,
fake-first tests, diagnostics, and, where applicable, optional real smoke
evidence should remain reserved, unsupported, or future-only.

## PyFMI Policy

PyFMI may appear in environment or packaging files as optional availability.
vNext does not support PyFMI as a production backend unless a future approved
phase explicitly designs and implements that path. Until then, there should be
no PyFMI imports in core code, no PyFMI runtime path, no PyFMI tests, and no
PyFMI tutorial usage.

## Immediate Recommendation

Decision: no further External Layer vNext phase is currently recommended in
this expanded block.

Rationale: Phase 16 closes the expanded vNext block by reconciling roadmap,
debt, documentation index, book-facing status, prompt handoff text, route
classification, and validation evidence. Future work should begin from a new
explicit roadmap or implementation request rather than continuing this closed
block implicitly.

Recommended post-closure action: start a new roadmap or implementation prompt
only when a future external-layer capability is explicitly requested.
