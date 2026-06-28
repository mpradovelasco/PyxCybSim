# PyxCybSim External .experimentspec Runner Semantics

Status: External Layer vNext Phase 1B semantic and planning note. This
document clarifies current `VERSION: 1.1` external `.experimentspec`
execution without changing parser, IR, validation, lowering, runtime, or
backend behavior.

## 1. Current Execution Route

External `.experimentspec` files are the explicit `VERSION: 1.1` branch with
`EXTERNAL_*` blocks. The current route is:

```text
.experimentspec VERSION 1.1 EXTERNAL_*
  -> parse_experiment_spec_file(...)
  -> validate_experiment_spec(...)
  -> prepare_external_experiment(...)
  -> lower_external_experiment_spec(...)
  -> run_external_experiment_spec_file(...)
  -> injected fmu_runner or om_runner
  -> ExternalSimulationOutcome
  -> external dataset bridge
  -> table-only PKNCA/NONMEM exports, when declared and dose_tables are supplied
```

This path is separate from the internal scenario path. `run_experiment_spec_file(...)`
and `lower_experiment_spec(...)` are invalid for external `EXTERNAL_*` specs.
The internal lowering guard must remain in place because external declarations
must not be converted to internal scenario runtime objects.

## 2. Runner Injection Meaning

A runner is the function that executes the external model and returns an
`ExternalSimulationOutcome`.

For FMU declarations, `run_external_experiment_spec_file(...)` lowers the
declaration and calls an FMU runner with the FMU path, requested external
variables, time grid, scalar parameter/start overrides, backend options, label,
and provenance. The default production-capable runner is:

```python
core.models_mo.external_runner.run_fmu_external
```

For direct OpenModelica declarations, the external execution layer builds an
`OMSimulationRequest` and calls an OM runner with that request. The default
production-capable runner is:

```python
core.models_mo.om_runtime.run_om_external
```

Fake runners have the same role in tests and tutorials, but they synthesize an
`ExternalSimulationOutcome` without opening a real FMU or OpenModelica session.
They are useful for deterministic tutorial and tooling coverage. Real runners
must only be used with specs whose model artifact/class and variable names
match the real backend.

## 3. Meaning of dose_tables

`dose_tables` are explicit dose/event tables for downstream table-only export
construction. They are consumed after an external runner has already produced
an `ExternalSimulationOutcome`.

Current meaning:

- `dose_tables` support table-only PKNCA/NONMEM exports declared through
  `EXTERNAL_EXPORTS`;
- `EXTERNAL_DOSE_SOURCES` describes how an export resolves a named table or
  file source;
- the table rows may have pharmacometric columns such as `ID`, `TIME`, `AMT`,
  `CMT`, `EVID`, or `RATE` when an export contract needs them;
- those columns are external export data, not internal scenario dose events.

Current non-meaning:

- `dose_tables` are not converted into direct OM input trajectories;
- `dose_tables` are not converted into FMU input trajectories;
- `dose_tables` are not internal `DoseEvent` objects;
- `dose_tables` do not invoke `UFunctionEvent`, `InputOptions`, or
  `compile_inputs`;
- `dose_tables` do not imply internal `CMT`/`EVID`/`AMT`/`RATE` scenario
  semantics.

The important execution boundary is:

```text
runner output -> ExternalSimulationOutcome -> bridge/export uses dose_tables
```

not:

```text
dose_tables -> solver input
```

## 4. Model Configuration Versus Dynamic Inputs

The current external `.experimentspec` runtime block supports scalar
configuration through:

- `parameters`, lowered to scalar parameter overrides;
- `start_values`, lowered to scalar start-value overrides;
- selected backend options already accepted by the external runtime path.

These are model configuration values. They can represent a dose only when the
external model itself already encodes dosing through a parameter or start
value. That is a model-specific approximation or model contract, not a general
dynamic input mechanism.

Dynamic model inputs are different. A time-varying dose, infusion, forcing
function, or table signal needs an explicit backend input contract. For direct
OpenModelica, the vNext Phase 1 design recommends a future trajectory subset
based on named Modelica bindings, explicit time/value tables, interpolation and
extrapolation policies, units, file ownership, and provenance. That future
input trajectory mechanism, not current `dose_tables`, is the planned route for
dynamic solver inputs.

FMU `input_trajectories` are also not a supported production path in the
current external `.experimentspec` execution route. The current FMPy runtime
keeps input trajectory normalization reserved for a later FMU runtime phase.

## 5. Current Tutorial Semantics

The current fake-first tutorial consists of:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`.

The spec declares a placeholder FMU path and one observable variable. The demo
uses `fake_fmu_runner` to synthesize backend output and
`build_tutorial_dose_tables()` to provide explicit dose data for the PKNCA
table-only export.

The tutorial demonstrates the current declarative execution shape. It does not
demonstrate a real FMU run, a real direct OM run, or dynamic dose/input
delivery to a solver.

## 6. Real FMU Runner Example Strategy

A real external `.experimentspec` FMU example should use:

```python
from core.models_mo.external_runner import run_fmu_external
```

as the injected `fmu_runner`. The repository currently contains a candidate
Ryu2022 FMU artifact:

```text
core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu
```

The associated info file lists actual model variables such as:

```text
AUCperip12h.ys
AUCsys12h.ys
Adipose.m[lvchems.ALFNIL]
Arterial.m[lvchems.ALFNIL]
```

A future guarded real FMU example should be a separate optional script/spec
pair, for example:

```text
experiments/tutorial/external_experimentspec_real_fmu_example.experimentspec
experiments/tutorial/external_experimentspec_real_fmu_demo.py
```

Guard requirements:

- skip clearly if the FMU file is missing;
- skip clearly if FMPy or the FMU runtime preflight is unavailable;
- inspect or pin variable names against actual FMU metadata;
- avoid placeholder variable names in the real-runner example;
- keep the example out of normal sandbox tests unless it is import-only and
  skip-safe;
- state that any supplied `dose_tables` are for exports only, not solver input.

This Phase 1B does not create that script because the current task is semantic
planning and the existing fake-first tutorial already covers the external
declarative route without requiring real backend resources.

## 7. Real Direct OM Runner Example Strategy

A real direct OM `.experimentspec` example should use:

```python
from core.models_mo.om_runtime import run_om_external
```

as the injected `om_runner`. A useful target from existing tutorial material is:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

with a candidate requested variable:

```text
central.c[lvchems.MD]
```

A future guarded real OM example should be a separate optional script/spec
pair, for example:

```text
experiments/tutorial/external_experimentspec_real_om_example.experimentspec
experiments/tutorial/external_experimentspec_real_om_demo.py
```

Guard requirements:

- skip clearly if OpenModelica is missing;
- skip clearly if OMPython is missing;
- skip clearly if the CybSim `package.mo` source tree is missing;
- skip clearly if the target Modelica class cannot be loaded;
- skip clearly if the requested variable cannot be read;
- use per-run working directories and deterministic result file stems;
- keep the example out of normal sandbox tests unless it is import-only and
  skip-safe;
- state that `dose_tables` are for exports only, not solver input.

The current repository contains tutorial material for guarded real direct OM
execution. In the PyxCybSim development layout, the CybSim source package is
expected at the sibling project path:

```text
C:/DESARROLLOYDATOS/Areas/ProyectosNoFinanciados/CybSim/lib/CybSim/package.mo
```

Because that source tree is expected but not workspace-bundled under the
PyxCybSim repository itself, a real external `.experimentspec` OM demo should
still remain guarded and skip-safe in normal tests.

## 8. Limitations and Non-Goals

Current limitations:

- external `.experimentspec` execution is single-run oriented;
- no external `.experimentspec` input trajectory syntax exists;
- Phase 2 direct OM input trajectory support is a prepared-table prototype
  under `core.models_mo`; it is not exposed through `.experimentspec` and does
  not make `dose_tables` solver inputs;
- Phase 2A designs the future direct OM wrapper bridge for real table-file
  consumption, but does not add `.experimentspec` syntax or runtime
  consumption;
- no current `dose_tables` to solver-input conversion exists;
- no FMU input trajectory production path is supported;
- no real stochastic execution, R/PKNCA execution bridge, or NONMEM execution
  workflow is supported;
- PyFMI may be available in the environment, but it is not a production
  backend.

Non-goals for Phase 1B:

- direct OM input trajectory implementation;
- new `.experimentspec` syntax;
- parser/IR/validator/lowering behavior changes;
- runtime behavior changes;
- real backend script execution as part of normal tests.

## 9. Roadmap Decision

Dose-table semantics are now explicit, real-runner examples are sufficiently
defined at the planning level, and the current fake-first tutorial remains
accurate. Complete real-backend `.experimentspec` examples would be useful, but
they are not required before the direct OM input trajectory prototype because
Phase 2 can use fake tests and optional marked real OM smoke.

Decision: continue to External Layer vNext Phase 2 rather than inserting a
Phase 1C real-backend example implementation phase.

Recommended next phase: External Layer vNext Phase 2 - Direct OM Input
Trajectory Prototype.
