# PyxCybSim Direct OpenModelica Real Input Wrapper Design

Status: External Layer vNext Phase 2A design. This phase does not implement
real OpenModelica input consumption. It designs the bridge needed after the
Phase 2 prepared-only input trajectory prototype.

## 1. Current Prepared-Only Trajectory State

Phase 2 implemented direct OM input trajectory preparation, not dynamic solver
input execution.

Current flow:

```text
OMExternalCaseSpec.input_trajectories
  -> prepare_om_input_trajectory_files(...)
  -> OMInputTrajectoryFile
  -> OMSimulationRequest.metadata["input_trajectories"]
  -> OMSimulationRequest.provenance["input_trajectory_files"]
  -> run_om_external(...)
```

`prepare_om_input_trajectory_files(...)` validates scalar time/value
trajectories and writes deterministic CSV files with columns:

```text
time,value
```

`om_external_case_to_request(...)` attaches generated file metadata and
prepared-only provenance to the `OMSimulationRequest`.

Current real runtime boundary:

- `OMSimulationRequest` has no dedicated `input_trajectories` execution field.
- `OMDirectRuntimeBackend.simulate(...)` does not pass trajectory file paths or
  `modelica_binding` values to OpenModelica.
- `_simulate_expression(...)` emits `simulate(...)` arguments for model class,
  time bounds, interval count, result prefix, and scalar `-override` values.
- `simulation_options` remains empty for direct OM case mapping and is rejected
  by the runtime if arbitrary values are supplied.

Therefore the generated trajectory CSV files are prepared artifacts only.
OpenModelica does not consume them in Phase 2.

## 2. Required Modelica-Side Structure

Real input consumption requires explicit Modelica structure. PyxCybSim cannot
infer that an arbitrary model variable can safely be driven by an external
table.

Supported design candidates:

- explicit input connector on a model that can receive a scalar time signal;
- parameterized table file path consumed by a source block;
- wrapper model containing `Modelica.Blocks.Sources.CombiTimeTable`;
- replaceable source component with a documented redeclaration contract;
- user-provided wrapper model checked by the caller;
- generated wrapper model, only after a separate design/prototype proves safe
  source generation and cleanup.

Rejected for the first real bridge:

- direct modification of existing user or CybSim models;
- hidden source replacement;
- searching arbitrary model internals for source blocks;
- interpreting an output variable name as a writable input binding.

The model-side contract must be explicit: either the model already exposes a
safe input connector or the caller supplies a wrapper model that connects a
table source to the target model.

## 3. Candidate Mechanisms

`Modelica.Blocks.Sources.CombiTimeTable`

- Strong first candidate because it is standard Modelica and designed for
  time/table signals.
- A wrapper can set `tableOnFile=true` and read a per-case table file.
- The wrapper can connect `table.y[1]` to the wrapped model input connector.
- Interpolation and extrapolation behavior must be represented explicitly and
  validated against what OpenModelica/MSL actually supports.

`CombiTimeTable tableOnFile=true`

- Avoids embedding large tables into generated Modelica source.
- Requires a Modelica-compatible file format, `fileName`, and `tableName`.
- Requires robust path quoting for Windows paths.
- Works best with one table per trajectory in a per-case working directory.

`fileName` and `tableName` parameterization

- The safest runtime mapping is a wrapper parameter such as:

```modelica
parameter String inputFileName;
parameter String inputTableName = "u_in";
```

- PyxCybSim can pass those parameters through the existing scalar/string
  `-override` mechanism, for example:

```text
-override inputFileName="C:/.../0001_case_A_input_u_in.txt",inputTableName="u_in"
```

- This requires the wrapper to declare those parameter names.

External CSV/text table compatibility

- Phase 2 writes CSV with a header row (`time,value`).
- `CombiTimeTable` file support typically expects a Modelica table text format
  with a declared `tableName`, numeric matrix dimensions, and numeric rows, or
  another format accepted by the active Modelica Standard Library/OpenModelica
  combination.
- A real prototype should not assume that the Phase 2 CSV header format is
  directly consumable.

Wrapper model generated outside CybSim

- Good for a test-local fixture and for user documentation.
- Keeps PyxCybSim from editing CybSim source.
- Can be loaded as a small additional Modelica package in an optional smoke
  test.

Wrapper model checked into PyxCybSim tests/tutorials

- Good first real-smoke target if kept tiny and generic.
- Should not depend on CybSim for the minimal smoke.
- Should be optional/marked so ordinary sandbox tests do not require
  OpenModelica.

User-supplied wrapper model

- Recommended production-facing approach after the prototype.
- The user owns the scientific meaning of connecting a table to a model input.
- PyxCybSim validates declarations and passes paths/parameters explicitly.

OM `-override` parameters for file path/table name

- Fits the current direct OM runtime because `_override_simflags(...)` already
  maps scalar/string parameter overrides into OpenModelica `-override`.
- Needs stricter validation for file path parameters before enabling real
  consumption.

Start/parameter overrides as non-dynamic fallback

- Already supported.
- Suitable only for scalar constants or model configuration.
- Not a substitute for a time-varying input trajectory.

## 4. Minimal Safe Mechanism

The recommended first real-consumption mechanism is:

```text
user-provided or test-local wrapper model
  + Modelica.Blocks.Sources.CombiTimeTable
  + tableOnFile=true
  + file path and table name passed through parameter_overrides
  + explicit connection from table.y[1] to the target model input
```

Phase 2B should not modify arbitrary Modelica classes. It should require a
wrapper class whose parameter contract is known before simulation.

Minimal conceptual wrapper:

```modelica
model PyxCybSimInputWrapper
  parameter String inputFileName;
  parameter String inputTableName = "u_in";
  Modelica.Blocks.Sources.CombiTimeTable u(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2});
  TargetModel target;
equation
  connect(u.y[1], target.u);
end PyxCybSimInputWrapper;
```

The exact Modelica fixture should be tested against OpenModelica before it is
documented as executable.

## 5. File Format Compatibility

Phase 2 CSV format:

```text
time,value
0,10
1,20
```

This is good for Python-side preparation and inspection, but it may not be the
best direct `CombiTimeTable` file format.

Phase 2B should choose one of these approaches:

1. Add a Modelica-compatible writer mode while preserving the Phase 2 CSV
   writer for audit/debug use.
2. Replace the writer only if compatibility with existing fake tests and
   provenance is preserved.

Recommended Phase 2B approach: add a second Modelica-specific writer mode.

Candidate Modelica text table shape:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

Compatibility items to validate:

- delimiter: whitespace is safer for Modelica table text than comma-separated
  CSV unless OpenModelica accepts the CSV variant explicitly;
- header: Modelica table text needs a table declaration, not `time,value`;
- `tableName`: must match the wrapper parameter or generated table name;
- columns: first column is time, value column is selected through `columns={2}`;
- interpolation: Phase 2 `piecewise_constant` must map to a real
  `CombiTimeTable` smoothness setting only after verified;
- extrapolation: Phase 2 `hold`/`error` must map to real Modelica behavior or
  be constrained by pre-validation;
- paths: absolute paths are easiest for real OM smoke; relative paths are
  attractive for per-case directories but must be validated after
  `OpenModelica.Scripting.cd(...)`;
- Windows paths: use forward slashes or carefully quoted escaped strings in
  `-override`.

## 6. Runtime Mapping

Phase 2B should map prepared trajectory artifacts into runtime-active wrapper
parameters only when the case declares a real-consumption binding mode.

Proposed mapping:

| Phase 2 artifact | Phase 2B runtime mapping |
| --- | --- |
| `OMInputTrajectoryFile.path` | wrapper string parameter override such as `inputFileName` |
| `modelica_binding` | wrapper file parameter name or named wrapper input binding, not an arbitrary internal model variable |
| `binding_mode` | explicit mode such as `table_file_parameter` |
| `interpolation` | validated against supported `CombiTimeTable` settings |
| `extrapolation` | validated against supported table behavior and simulation time domain |
| `time_unit`, `value_unit`, `unit_source` | provenance and validation only; no hidden unit conversion |

The current `parameter_overrides` path is the most compatible route:

```text
OMExternalCaseSpec.input_trajectories
  -> write Modelica-compatible table file
  -> add parameter_overrides[inputFileName] = <path>
  -> add parameter_overrides[inputTableName] = <table name>
  -> run_om_external(...)
  -> _override_simflags(...)
  -> simulate(..., simflags="-override inputFileName=...,inputTableName=...")
```

The provenance must distinguish:

- prepared file path;
- active wrapper parameter overrides;
- wrapper class name;
- table name;
- whether the trajectory was actually mapped to runtime-active model
  parameters;
- whether OpenModelica simulation succeeded.

## 7. Validation Policy

Phase 2B real-consumption support should validate:

- wrapper declares the required file path parameter name;
- wrapper declares or fixes the required table name;
- generated file exists before simulation;
- table format is compatible with the selected wrapper/source block;
- `modelica_binding` matches the wrapper parameter/input contract;
- simulation time lies within table domain when extrapolation is `error`;
- `hold` extrapolation is explicitly accepted and represented by the wrapper;
- units are explicit;
- no hidden unit conversion is performed;
- interpolation is supported by the actual Modelica source settings;
- no unsupported multidimensional trajectory is accepted;
- no unsafe path traversal or filename collision is possible;
- no arbitrary `simulation_options` are used as a back door.

Validation should fail before `simulate(...)` when the wrapper contract is not
met.

## 8. Test Strategy for Phase 2B

Fake tests:

- validate Modelica-specific table writer output;
- validate wrapper parameter mapping into `parameter_overrides`;
- validate absolute/relative path normalization and Windows path escaping;
- validate failure when the wrapper mapping is missing;
- validate that current CSV writer remains available or that provenance
  records the selected writer format;
- validate sequential batch per-case path uniqueness;
- validate no `.experimentspec` syntax is introduced.

Optional real-OM smoke:

- marked/optional;
- skip-friendly when OpenModelica or OMPython is missing;
- independent of PyFMI;
- independent of CybSim for the minimal test;
- use a tiny test-local Modelica package or fixture;
- simulate a simple wrapper that connects `CombiTimeTable.y[1]` to a first
  order or passthrough model;
- assert that changing the table changes the observed output;
- use short simulation duration and per-test temporary working directories;
- preserve clear skip diagnostics on Windows.

CybSim-based smoke can come later and should remain optional because the
minimal real-consumption behavior does not require a PBPK model.

## 9. Interaction with Batch

The real wrapper design should preserve Phase 2 batch properties:

- one per-case working directory;
- deterministic table filenames;
- deterministic result file prefix;
- sequential execution only;
- failure to write or validate a table fails that case before runtime;
- failure to map wrapper parameters fails that case before runtime;
- cleanup follows working-directory ownership.

Future parallel safety depends on:

- each case having unique input files;
- each case having unique result files;
- no shared mutable wrapper source generated in a common directory;
- no shared OpenModelica session state assumption;
- Windows file locks around table/result cleanup being handled explicitly.

This is why a real wrapper prototype before parallel-safety design is valuable:
parallel design should include the actual runtime-active file path and wrapper
parameter flow, not only prepared-only metadata.

## 10. Relationship With FMU

This design is direct OpenModelica only.

The FMU runtime has not gained input trajectory support. The current
`FMUSimulationRequest.input_trajectories` field is conceptual; the FMPy runtime
rejects non-empty input trajectories with `NotImplementedError`.

Phase 2B should not change FMU/FMPy behavior.

## 11. Relationship With `.experimentspec`

External `.experimentspec` input-trajectory syntax remains deferred.

Future syntax should bind only to stable external contracts after direct OM
real consumption is proven. It should not expose trajectory declarations while
the runtime can only prepare files.

When syntax is eventually added, it should distinguish:

- post-simulation `dose_tables` for PKNCA/NONMEM table-only exports;
- scalar parameter/start overrides;
- dynamic direct OM input trajectories consumed by an explicit wrapper.

## 12. Non-Goals

Phase 2A and the proposed Phase 2B must not implement:

- automatic rewriting of arbitrary Modelica models;
- hidden source replacement;
- internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or
  `compile_inputs` semantics;
- pharmacometric `CMT`, `EVID`, `AMT`, or `RATE` semantics as solver input
  definitions;
- FMU trajectory implementation;
- PyFMI production support;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution/control/result workflows;
- `.experimentspec` input-trajectory syntax.

## 13. Recommended Phase 2B Scope

Recommendation: insert External Layer vNext Phase 2B - Direct OM Real Input
Wrapper Prototype before Phase 3.

Minimal Phase 2B scope:

- add a Modelica-compatible table writer or writer mode;
- keep the Phase 2 CSV writer stable for audit/debug use unless a migration is
  explicitly accepted;
- define a small wrapper binding contract for `table_file_parameter`;
- map trajectory file path and table name into `parameter_overrides`;
- add fake tests proving the generated `OMSimulationRequest` would pass the
  required wrapper parameters through `-override`;
- add a tiny Modelica wrapper fixture for optional marked real-OM smoke;
- run no real OpenModelica in normal sandbox tests;
- add no direct OM parallel execution;
- add no `.experimentspec` expansion.

Recommended next phase: External Layer vNext Phase 2B - Direct OM Real Input
Wrapper Prototype.
