# PyxCybSim Direct OpenModelica Input Trajectory Design

Status: External Layer vNext Phase 1 design with Phase 2, 2B, 2R, 2C, W2,
Phase 3, and Phase 4 prototype/hardening/design updates.
This document defines a direct OpenModelica input trajectory direction and now
records the conservative Phase 2 table-preparation prototype plus the Phase 2B
explicit wrapper/table-file parameter prototype. Phase 2C proves the generated
Modelica text table path against a tiny explicit `CombiTimeTable` wrapper.
Phase 2R adds a guarded real
direct OM scalar override smoke for CybSim `biCmpPK`; that smoke is not
evidence that table-file input trajectories are consumed by OpenModelica.
Phase W2 makes explicit wrapper specs first-class Direct OM case/request
targets. Phase 3 defines the parallel-safety policy for runtime-active table
artifacts: any future concurrent Direct OM execution must isolate generated
tables under per-case working directories and preserve wrapper/table
provenance across process boundaries. Phase 4 adds fake-tested diagnostics for
those artifact contracts while preserving sequential execution as the stable
Direct OM behavior.

## Phase 3 Parallel-Safety Design Update

Phase 3 adds:

```text
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
```

The design keeps the stable Direct OM batch policy sequential and rejects
thread-based or shared-session real OpenModelica parallelism. Any future
parallel prototype must use process-isolated workers, one OpenModelica session
per worker, unique per-case working directories, unique result prefixes,
per-case generated table files, W2 wrapper metadata propagation, and
best-effort cleanup diagnostics.

Phase 4 adds an opt-in validation-only `process_isolated_prototype` policy
mode, rejects real prototype dispatch before OpenModelica is run, rejects
shared real OM backend/session objects in that mode, and diagnoses duplicate
working directories, duplicate result prefixes, and input-trajectory cases
without deterministic table ownership.

The Phase 3/4 path still does not add real Direct OM parallel execution,
expression input syntax, generated wrappers, or internal scenario input
compilation.

## Phase 2C CombiTimeTable Wrapper Smoke Update

Phase 2C adds the missing real-consumption smoke:

```powershell
python experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
```

The demo uses:

```text
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
CombiTimeTableSmoke.TableSignal
parameter String inputFileName
parameter String inputTableName = "u_in"
output y = table.y[1]
```

It builds two `OMInputTrajectory` objects, writes `modelica_text` files, maps
`inputFileName` and `inputTableName` through explicit wrapper parameter
overrides, runs `run_om_external_batch(...)`, and plots `y` under:

```text
experiments/sim_output/direct_om_combitimetable_wrapper_demo/combitimetable_wrapper_y.png
```

The local Phase 2C smoke passed with:

```text
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

Therefore real table-file consumption is now proven for this explicit generic
wrapper path only. The proof does not apply to arbitrary Modelica models and
does not add automatic wrapper generation, hidden source rewriting, FMU input
trajectories, `.experimentspec` input-trajectory syntax, or direct OM parallel
execution.

## Phase 2R Scalar Override Hardening Update

Phase 2R adds a guarded tutorial-local real-runtime smoke:

```powershell
python experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
```

The demo checks OMPython/OpenModelica availability, resolves `CybSim/package.mo`
through the repository CybSim path policy, loads CybSim through the existing OM
session helper, checks for
`CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, and then runs two direct OM
external cases through `OMExternalCaseSpec` / `run_om_external_batch(...)`:

```text
dose_5x75:  requested/input-side context desk.Dose.miV = 375
             effective scalar override desk.Dose.m = 1.0
dose_10x75: requested/input-side context desk.Dose.miV = 750
             effective scalar override desk.Dose.m = 0.5
output:     central.c[chemicals.MD] as central_MD, if available;
            otherwise central.c[lvchems.MD] with an explicit diagnostic note
interval:   0 to 86400 s with 100 intervals
```

Successful runs write a plot to:

```text
experiments/sim_output/direct_om_bicmpk_dose_override_demo/central_MD_dose_override.png
```

The output directory is ignored by Git. The demo prints `RESULT=PASSED` or a
documented `RESULT=SKIPPED` when OpenModelica, OMPython, CybSim, the model, or
the requested names are unavailable.

This Phase 2R smoke is classified as:

```text
real direct OM scalar override smoke
```

`desk.Dose.miV` is retained as the requested input-side context, but the
original `biCmpPK` class does not accept it as an OpenModelica `-override`
target. The effective Direct OM scalar override uses the overridable parameter
`desk.Dose.m`, which scales the dose input and yields the requested effective
5x75 and 10x75 cases. The demo first tries the requested
`central.c[chemicals.MD]`. If that variable is unavailable and the older
tutorial name `central.c[lvchems.MD]` returns data, the demo plots
`central.c[lvchems.MD]` with an explicit `VARIABLE_NAME_NOTE`. This remains a
scalar override smoke and not an input trajectory consumption proof.

## Phase 2B Real Wrapper Prototype Update

Phase 2B keeps the external boundary intact and adds only the production pieces
needed for an explicit wrapper model to consume a prepared table:

- `OMInputTrajectoryTableFormat` with `csv` and `modelica_text`;
- a Modelica text-table writer for one scalar trajectory;
- deterministic table names, defaulting from `trajectory_id`;
- optional `file_parameter_name` and `table_name_parameter_name` fields on
  `OMInputTrajectory`;
- `build_om_input_trajectory_parameter_overrides(...)`, which maps generated
  Modelica text table files to explicit wrapper parameter overrides;
- `OMExternalCaseSpec.input_trajectory_table_format`, defaulting to `csv` for
  backward-compatible audit/debug behavior;
- request-time mapping of Modelica text files into
  `OMSimulationRequest.parameter_overrides`.

The exact Phase 2B Modelica text table format is:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

The first column is time, the second column is the scalar value. The table name
in the declaration must match the wrapper's `CombiTimeTable.tableName`.
Whitespace delimiters are used. A trailing newline is written. Existing Phase 2
CSV files remain available for audit/debug:

```text
time,value
0,10
1,20
```

Runtime-active mapping is explicit and parameter-only:

```text
OMExternalCaseSpec.input_trajectories
  -> prepare_om_input_trajectory_files(..., table_format="modelica_text")
  -> build_om_input_trajectory_parameter_overrides(...)
  -> OMSimulationRequest.parameter_overrides[file_parameter_name] = <table path>
  -> OMSimulationRequest.parameter_overrides[table_name_parameter_name] = <table name>
```

Phase 2B does not modify Modelica source, generate wrappers for arbitrary
models, infer bindings from variable names, add `.experimentspec` syntax, or
claim that OpenModelica consumed the trajectory without an explicit wrapper
model using those parameters. Focused sandbox tests cover the writer, metadata,
override mapping, collision rejection, and sequential fake-runner propagation.
An optional real OpenModelica smoke was deferred to a hardening phase so normal
sandbox validation remains free of OpenModelica/OMPython requirements.

## Phase 2A Real Wrapper Design Update

The Phase 2 follow-up audit confirmed that prepared CSV trajectory files were
not consumed by OpenModelica. Phase 2B adds an opt-in Modelica text-table path
that is mapped through explicit wrapper parameters. Phase 2C proves that path
against the explicit generic `CombiTimeTableSmoke.TableSignal` wrapper; other
models still need an explicit wrapper or model-side contract declaring and
using those parameters.

The real-consumption bridge is designed separately in:

```text
doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md
```

That design recommends a Phase 2B prototype before parallel-safety work:

- use a user-provided or test-local wrapper model;
- use `Modelica.Blocks.Sources.CombiTimeTable` with `tableOnFile=true`;
- pass file path and table name through explicit wrapper parameters using the
  existing `parameter_overrides` / `-override` path;
- add a Modelica-compatible table writer or writer mode if the Phase 2 CSV
  `time,value` format is not accepted directly by OpenModelica;
- keep `.experimentspec` input-trajectory syntax deferred.

## Phase 2 Prototype Update

Phase 2 implemented the fake-testable preparation subset in
`core.models_mo.om_input_trajectories` and the explicit direct OM case adapter
hook in `core.models_mo.om_external_runner`.

Implemented:

- `OMInputTrajectoryPoint`;
- `OMInputTrajectoryBinding`;
- `OMInputTrajectory`;
- `OMInputTrajectoryFile`;
- `OMInputTrajectoryError`;
- `prepare_om_input_trajectory_files(...)`;
- `validate_om_input_trajectory_time_domain(...)`;
- optional `OMExternalCaseSpec.input_trajectories`;
- request `metadata` and `provenance` entries for generated trajectory files.

The Phase 2 prototype validates scalar time/value trajectories, writes one CSV
file per trajectory, and attaches file metadata to the direct OM
`OMSimulationRequest`. It is intentionally `prepared_only`: it does not modify
Modelica source, inject `CombiTimeTable`, assume that an arbitrary model has
consumed the file, or add `.experimentspec` syntax.

The generated CSV schema is:

```text
time,value
0,10
1,20
```

One trajectory file is written per trajectory under the case working directory.
Filenames are deterministic, for example:

```text
0001_case_A_input_u_in.csv
```

Supported Phase 2 policies:

- interpolation: `piecewise_constant`;
- extrapolation: `hold` or `error`;
- binding mode: `table_file_parameter`;
- file ownership metadata: `runtime_owned` or `caller_owned`;
- explicit `time_unit`, `value_unit`, and `unit_source`.

Remaining debt:

- optional real Modelica smoke proving a wrapper consumes the generated file;
- optional real `CombiTimeTable` wrapper smoke proving a table file is consumed;
- richer Modelica binding modes;
- `.experimentspec` declaration syntax;
- direct OM parallel execution.

## 1. Current Direct OM Baseline

The current direct OpenModelica path is external-layer only and lives under
`core.models_mo`.

Single-run baseline:

- `OMVariableRequest` declares requested output variables, aliases, roles,
  required flags, units, unit sources, metadata, and provenance.
- `OMSimulationRequest` describes one Modelica class simulation, including
  start/stop time, exactly one output grid policy, scalar parameter overrides,
  scalar start-value overrides, optional working directory, optional result
  prefix, unit policy, metadata, and provenance.
- `run_om_external(...)` executes one `OMSimulationRequest` through
  `OMDirectRuntimeBackend` or an injected backend and returns
  `ExternalSimulationOutcome`.

Sequential direct OM case/batch baseline:

- `OMExternalCaseSpec` wraps one direct OM case around a Modelica class,
  requested variables, scalar overrides, time grid, safe backend options,
  working directory, result-file stem, metadata, and provenance.
- `OMExternalBatchSpec` enumerates direct OM cases with optional shared safe
  backend options, caller-owned working-directory root, execution policy,
  metadata, and provenance.
- `run_om_external_case_spec(...)` maps one `OMExternalCaseSpec` to
  `OMSimulationRequest`.
- `run_om_external_batch(...)` executes cases sequentially, preserves order,
  records partial successes and external failed cases, and rejects parallel
  execution.

Current direct OM input support is limited to scalar parameter and start-value
overrides. There is no supported time-varying direct OM input trajectory path,
external table input path, or `CombiTimeTable` workflow.

## 2. Problem Statement

Direct OM input trajectories are Modelica execution inputs, not internal
PyxCybSim scenario inputs. A time-varying signal supplied to a Modelica model
depends on the model structure: it may be an input connector, a source block,
a table component, a wrapper model, a parameterized file path, or a compiled
variant.

For that reason, direct OM input trajectories must not use the internal
PyxCybSim input system as their source of truth. The external direct OM design
must not reuse `DoseEvent`, `UFunctionEvent`, `InputOptions`,
`compile_inputs`, or pharmacometric `CMT`/`EVID`/`AMT`/`RATE` semantics as the
runtime meaning of a direct OM input. Those concepts may appear in future
explicit export or comparison layers, but they cannot define the direct OM
input contract.

The direct OM contract needs to preserve:

- Modelica variable/source binding;
- time grid semantics;
- interpolation and extrapolation policy;
- units and unit-source provenance;
- file ownership and working-directory behavior;
- diagnostics that fail loudly when a model cannot accept the requested input.

## 3. Candidate Input Mechanisms

`Modelica.Blocks.Sources.CombiTimeTable`

- Strong candidate for a first real Modelica implementation because it is a
  standard table-based source block.
- Requires a model or wrapper that already exposes the table component or a
  parameterized table file path.
- Interpolation, extrapolation, event generation, smoothness, and column
  selection must be explicit. PyxCybSim must not assume default settings are
  scientifically acceptable.

External CSV/table files

- Good fit for fake-first tests and deterministic per-case artifacts.
- Requires a stable schema, likely one time column plus one or more scalar
  value columns.
- Needs collision avoidance, cleanup policy, caller-owned versus runtime-owned
  policy, and provenance.
- May need conversion to Modelica table formats if the model expects a
  non-CSV representation.

Parameterized file paths

- Best first Modelica binding mechanism when a wrapper model exposes a
  parameter such as `inputTableFile`.
- Keeps PyxCybSim from rewriting Modelica source.
- Requires safe string quoting in OpenModelica command construction and clear
  diagnostics when the parameter is absent or unsupported.

Replaceable source blocks

- Useful for model families designed for source replacement.
- Riskier for a first prototype because redeclarations can alter model
  structure and may depend on package-specific source classes.
- Should remain design-only until a strict wrapper contract exists.

Model wrapper variants

- Safe when the wrapper is explicit source controlled by the user or project.
- The wrapper can connect table outputs to model input connectors and expose
  a file path parameter.
- PyxCybSim should invoke the named wrapper class rather than performing hidden
  source replacement.

Start-value/parameter-only approximations

- Already supported for scalar constants.
- Not a general trajectory mechanism. A constant parameter can approximate a
  constant input only when the model explicitly interprets that parameter as a
  constant source.
- Should be documented as an approximation, not silently treated as an input
  trajectory.

Precompiled model variants

- Useful when models are generated or compiled with embedded table resources.
- Poor first prototype fit because it can multiply model artifacts and blur
  provenance.
- May be relevant later for performance or regulatory reproducibility.

OM command-line or simulation flags

- OpenModelica flags may select result behavior, output format, or file names,
  but they are not a portable general input trajectory mechanism.
- Arbitrary flags must remain rejected unless explicitly designed and
  allowlisted.

Result-file and working-directory implications

- Input table files and result files share per-case filesystem concerns.
- Direct OM already records working-directory ownership and result-file
  provenance. Input files must join the same provenance family rather than
  becoming untracked side effects.

## 4. Minimal Supported Trajectory Class

The recommended first supported subset is:

- scalar time/value trajectories;
- one explicit time column and one value column per named Modelica input/source
  binding;
- piecewise constant interpolation and piecewise linear interpolation, with
  piecewise constant as the first implementation candidate;
- explicit interpolation policy, for example `constant` or `linear`;
- explicit extrapolation policy, initially `hold` or `error`;
- finite numeric time and value arrays;
- strictly increasing time values;
- one or more named Modelica input/source variables, each with a stable binding
  name and optional table column name;
- explicit `time_unit`, `value_unit`, and `unit_source`;
- no unit inference from variable names;
- caller-owned or runtime-owned file policy recorded in provenance.

Unsupported in the first subset:

- vector, matrix, or multidimensional trajectories;
- event-table semantics;
- automatic dose/regimen lowering;
- implicit unit conversion;
- hidden model rewriting;
- automatic source replacement.

## 5. Model Requirements

A Modelica model must expose a safe binding point before PyxCybSim can supply a
trajectory. Acceptable first-phase model contracts are:

- a named input connector wired by an explicit user-supplied wrapper model;
- a parameterized table file path consumed by a known table source component;
- a wrapper model with `Modelica.Blocks.Sources.CombiTimeTable` and explicit
  column/time/interpolation settings;
- a replaceable source component only after a future design defines the
  redeclaration contract.

The model contract must be explicit. PyxCybSim should not search for arbitrary
source blocks, mutate hidden source components, or infer that a variable name
can be overwritten safely.

The first prototype should require the caller to provide the binding parameter
or source variable name and should record it in request provenance. A missing
binding should be a validation error, not a fallback to scalar overrides.

## 6. File and Working-Directory Policy

Input trajectory files should be per-case artifacts.

Recommended policy:

- write runtime-owned trajectory files under the direct OM per-case working
  directory when one exists;
- when a batch root is supplied, place each case in its deterministic
  subdirectory, alongside the case result file;
- use deterministic names derived from case index, safe case id, and binding
  name, for example `0001_case_A_input_u.csv`;
- slug unsafe path components and reject names that cannot produce a safe
  filename;
- avoid writing outside the case working directory unless the caller supplies
  an explicit caller-owned file path;
- never delete caller-owned input files;
- cleanup runtime-owned input files only as part of runtime-owned temporary
  directory cleanup;
- record file paths, ownership, schema version, interpolation policy,
  extrapolation policy, and cleanup status in provenance.

Windows file-lock considerations:

- OpenModelica or the result parser may keep files open briefly after
  simulation.
- Cleanup failures should be non-fatal diagnostics when the simulation
  succeeded and the directory was runtime-owned.
- Caller-owned directories and input files should be preserved.

## 7. Units and Time Policy

Time policy:

- `time_unit` is required for the trajectory unless inherited explicitly from
  the `OMSimulationRequest.time_unit`;
- no unit inference from variable names;
- no automatic conversion in the first prototype;
- trajectory time values must be finite and strictly increasing;
- the trajectory time domain must be checked against the simulation interval.

Input unit policy:

- each trajectory requires `value_unit` or an explicit documented reason for
  `None`;
- `unit_source` must be explicit, using the existing normalized vocabulary
  where possible: `request`, `openmodelica_metadata`,
  `result_file_metadata`, `modelica_si_fallback`, or `unknown`;
- request-declared units win over metadata if a future metadata check
  conflicts, with a diagnostic;
- unit conversion is deferred.

## 8. Batch Interaction

`OMExternalCaseSpec` should eventually own per-case trajectory declarations.
`OMExternalBatchSpec` should not define implicit shared trajectories unless a
future design defines safe merging rules.

Recommended first interaction:

- each case declares its own input trajectories;
- batch-level working-directory root creates deterministic per-case
  directories;
- table filenames include case order and case id;
- sequential execution remains the only supported mode;
- provenance records case id, batch id, input file paths, ownership, and
  policies;
- future parallel execution must require independent OM sessions or
  process-isolated workers, independent working directories, unique input
  files, and unique result files.

## 9. Validation and Diagnostics

The first prototype should raise structured diagnostics for:

- missing model input binding or missing file-path parameter;
- unsupported interpolation policy;
- unsupported extrapolation policy;
- non-monotonic time grid;
- duplicate time values;
- non-finite time or value entries;
- missing units when units are required;
- unsupported unit conversion request;
- file-write failure;
- cleanup failure;
- unsupported multidimensional trajectories;
- unsafe model modification request;
- unsafe or non-portable file name;
- caller-owned file path outside the allowed working area when policy forbids
  it;
- trajectory time domain incompatible with simulation start/stop time;
- unsupported attempt to pass trajectory declarations through generic
  `backend_options`.

Diagnostics should identify the case id, binding name, file path when known,
policy field, and whether the failure happened during validation, table
materialization, request mapping, simulation, or cleanup.

## 10. Prototype Recommendation

External Layer vNext Phase 2 should be conservative and fake-testable.

Recommended minimal scope:

- dataclasses for scalar direct OM input trajectories and table bindings;
- validation for finite values, strictly increasing times, units, interpolation
  policy, extrapolation policy, and ownership;
- deterministic table-file writer;
- `OMExternalCaseSpec` adapter extension or a closely scoped companion helper
  that maps trajectories to a future `OMSimulationRequest` extension;
- fake runner tests proving request/provenance propagation and rejection paths;
- optional marked real OM smoke using a tiny wrapper model with an explicit
  table-file parameter.

Phase 2 should not add parallel execution, `.experimentspec` syntax,
stochastic execution, R/PKNCA execution, NONMEM execution, or PyFMI support.

## 11. Relationship with Future .experimentspec

Direct OM input trajectories can later be exposed declaratively only after the
Python API exists and has fake tests. A future external `.experimentspec`
extension might add an explicit external input block that references:

- model binding name;
- interpolation policy;
- extrapolation policy;
- time unit;
- value unit;
- inline table data or external table file reference;
- ownership policy;
- optional metadata/provenance.

That declarative extension must remain in the external V1.1+ branch and lower
to external direct OM contracts. It must not enter internal scenario input
compilation or internal scenario execution.

## 12. Non-Goals

This design does not implement or approve:

- direct OM parallel execution;
- arbitrary Modelica source rewriting;
- hidden source replacement;
- internal dose-event semantics;
- full PBPK input libraries;
- stochastic input trajectory execution;
- PyFMI;
- R/PKNCA execution;
- NONMEM execution;
- new `.experimentspec` syntax;
- conversion of external results into internal scenario runtime objects.

## 13. Phase 1 Decision

Proceed to a fake-first Phase 2 prototype with scalar, explicit, table-backed
direct OM input trajectories, keeping implementation under `core.models_mo`
and preserving the external execution boundary.
