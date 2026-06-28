# Roadmap for CybSim/OpenModelica Access in PyxCybSim

## Purpose

The suggested final objective is not to embed Modelica directly into PyxCybSim, but to build a **controlled access layer for CybSim/OpenModelica models**. This layer should allow models implemented in Modelica to be used from PyxCybSim without breaking the current architecture.

The central idea is:

> **CybSim/OpenModelica remains an external model source; PyxCybSim provides a stable Python layer to discover, inspect, export, execute, and convert results from those models into PyxCybSim contracts.**

This should be developed in phases, because several conceptual levels are involved and should not be mixed prematurely.

---

## Phase 1 — Minimal Infrastructure Hardening

This is the prerequisite phase before any broader design or implementation.

The objective is to correct and stabilize what already exists:

1. resolve canonically where `CybSim/` is located;
2. resolve canonically where FMUs are located;
3. prevent `core.models_mo` from depending on `OMPython` at package import time;
4. align tests and helpers with a single path policy;
5. separate pure tests from environment-dependent tests.

This phase must not introduce new scientific semantics or new simulation workflows. It is a boundary-cleaning phase.

Expected result:

```python
import core.models_mo
```

should work even if `OMPython`, `omc`, or `fmpy` are unavailable, provided no functionality that actually requires them is invoked.

It should also be clear that:

```text
PROJECT_ROOT / "CybSim"
```

is the expected external location of the CybSim library, but PyxCybSim does not inspect or modify that repository as part of its internal logic.

---

## Phase 2 — Controlled and Mockable OMPython Layer

Once paths and optional dependencies are stabilized, the next phase should design a minimal wrapper around OMPython.

The objective is not to wrap the entire OpenModelica API, but to define a small, verifiable contract for PyxCybSim:

```text
open OMC session
load Modelica Standard Library if needed
load CybSim/package.mo
list available models
validate that a model exists
query basic information
execute controlled commands
collect errors structurally
close session
```

This layer should be **mockable**, so that most tests do not require OpenModelica to be installed.

Conceptually, OMPython should serve two purposes:

1. **source-level/control workflow**, for example listing models, checking library loading, launching `simulate(...)`, and querying `val(...)`;
2. **FMU export/control workflow**, for example calling `buildModelFMU(...)`.

It should not yet become a general PyxCybSim scenario engine.

---

## Phase 3 — Robust FMU Contract

The FMU route should be treated as the most stable path for reproducible execution.

This phase should formalize:

```text
FMU discovery
FMU XML inspection
variable metadata
inputs/outputs/states/parameters
units when available
causality/variability
capability flags
simulation via FMPy
conversion of results into clean tables
```

Two sublayers should be distinguished.

### Phase 3.1 — Pure FMU Inspection

PyxCybSim should be able to read `modelDescription.xml` from an `.fmu` without requiring simulation. This is useful for pure tests, documentation, fixture validation, and metadata control.

### Phase 3.2 — FMU Execution

FMU execution should use FMPy or another FMI backend, but this must remain optional and well encapsulated. If FMPy is unavailable, XML inspection should still work.

Expected result:

```text
FMU -> common metadata -> optional simulation -> normalized result tables
```

Not yet:

```text
FMU -> ExperimentSpec
```

That belongs to a later phase.

---

## Phase 4 — Common Modelica/FMU Metadata Contracts

Before integrating with scenarios, an intermediate common contract should be defined.

Possible dataclasses or equivalent structures include:

```python
ModelicaModelRef
CybSimLibraryRef
FMUModelRef
ExternalVariableMetadata
ExternalModelMetadata
ExternalSimulationRequest
ExternalSimulationResult
```

The purpose is to prevent PyxCybSim internals from depending directly on raw OMPython or FMPy details.

This phase is important because two different routes:

```text
CybSim source model via OMPython
exported FMU
```

should produce comparable information:

```text
model name
parameters
input variables
output variables
units
simulation time
numerical result
diagnostics
provenance
```

Without this phase, later scenario integration risks becoming coupled to OMPython-specific or FMPy-specific implementation details.

---

## Phase 5 — Adapter Toward PyxCybSim Scenarios

Once metadata and result contracts exist, a layer can be created to convert an external simulation into something compatible with PyxCybSim.

The objective is for a Modelica/FMU result to enter the general pipeline as a controlled outcome:

```text
ExternalSimulationResult
        ↓
PyxCybSim-compatible outcome
        ↓
datasets
        ↓
metrics if applicable
        ↓
export
```

This phase should live in `core.scenarios` or in an explicit adapter, not in notebooks or metrics.

Important decisions appear here:

1. how to map a Modelica variable to a PyxCybSim variable;
2. how to represent states, outputs, parameters, and inputs;
3. how to preserve units;
4. how to handle simulation errors;
5. how to record provenance;
6. how to distinguish FMU runtime from OMPython runtime.

A prudent first design should support simple execution:

```text
external model + parameters + start/stop/dt + requested outputs
```

More complex features such as regimens, discrete events, populations, or IOV should be deferred.

---

## Phase 6 — Integration with `.experimentspec`

Only after the scenario adapter is stable should PyxCybSim activate a declarative execution path such as:

```text
EXECUTION:
engine = modelica
```

or a more explicit variant:

```text
engine = fmu
```

or:

```text
engine = external_model
backend = fmu
```

A careful naming decision is needed. `modelica` could mean:

1. execution through OpenModelica/OMPython;
2. execution through FMU;
3. a broader family of external model backends.

A conceptually safer final contract may be:

```text
engine = external
backend = fmu
```

versus:

```text
engine = external
backend = openmodelica
```

or an equivalent design.

At this phase, the connection would be:

```text
.experimentspec
  → external model binding
  → lowering to external simulation request
  → execution
  → datasets
  → metrics/export if applicable
```

This should not be enabled before the lower-level contracts are stable.

---

## Phase 7 — Documentation, Examples, and Fixture Policy

The final phase should close the layer with controlled documentation and examples.

This includes:

1. a minimal FMU inspection tutorial;
2. a minimal CybSim export tutorial through OMPython;
3. a minimal FMU execution tutorial;
4. a future `.experimentspec` example using an external model;
5. an explicit policy for versioned FMUs in the repository;
6. an explicit policy for generated artifacts such as logs, makefiles, binaries, large JSON files, and generated information dumps.

This phase is especially important because FMUs are binary/generated artifacts. If they are versioned, they must be treated as fixtures with clear provenance, not as the primary scientific source.

---

## Final Objective

The final objective is for PyxCybSim to use CybSim/OpenModelica models as **controlled external models**, through two complementary routes:

```text
CybSim Modelica source
        │
        ├── OMPython backend
        │       ├── load library
        │       ├── list/validate models
        │       ├── simulate in OpenModelica
        │       └── export FMU
        │
        └── FMU backend
                ├── inspect metadata
                ├── validate variables
                ├── simulate with FMPy/FMI
                └── return normalized results
```

From the PyxCybSim perspective:

```text
external model
    → common metadata
    → normalized simulation request
    → normalized result
    → scenario outcome
    → datasets
    → metrics/export
    → experiment specs
```

A safe formulation of the final objective is:

> Implement a mature `core.models_mo` layer that acts as the boundary between PyxCybSim and CybSim/OpenModelica, supporting inspection, FMU export, FMU/OMPython execution, and conversion of results into PyxCybSim contracts, without contaminating declarative layers, metrics, datasets, or notebooks.

---

## Strategic Priority

The recommended priority is:

```text
1. paths/dependencies/import safety
2. FMU metadata
3. FMU execution
4. OMPython session/control
5. common external model contract
6. scenario adapter
7. experimentspec integration
```

Although OMPython may appear more direct for working with CybSim, FMU should probably be the primary route for reproducible execution. OMPython should remain the control, introspection, direct-development simulation, and export backend.

In other words:

```text
OMPython = control/source-level/tooling backend
FMU      = portable/reproducible runtime backend
```

This separation avoids excessive dependence on a live OpenModelica session for reproducible PyxCybSim studies.
