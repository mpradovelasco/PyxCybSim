# PyxCybSim active design notes

Status: consolidated design document created on 2026-06-28 before Phase 5 of
`doc/book_doc_llm_metrics_roadmap.md`.

This is the single active design document for the former root-level
`doc/pyxcybsim_*.md` design, roadmap, and reference files. It preserves the
complete source content of those documents below, with headings demoted so the
combined file is navigable. The former standalone files are archived under
`doc/archive/consolidated_design_sources/2026-06-28/`.

Use the book for reader-facing exposition. Use this document for detailed design
traceability, implementation boundaries, deferred work, and source history.

## Consolidation map

Current-source correction (2026-09-26): the active biCmpPK identity is now
`CybSim.Test.PKmetricsOne.biCmpPK`, from `CybSim/Test/PKmetricsOne.mo`.
Occurrences of the former `UseCases.Papers.PBPK` location below are retained
as consolidated historical evidence, not current executable configuration.
See [the bounded synchronization and compiler investigation](../bicmpk_direct_om_maintenance_2026-09-26.md)
for source hashes, historical failures and the successful post-promotion
validation against CybSim `3e67bbb3` without evaluation workaround flags.

| Original document | Archived source | Top-level title |
|---|---|---|
| `pyxcybsim_cybsim_openmodelica_access_roadmap.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_cybsim_openmodelica_access_roadmap.md` | Roadmap for CybSim/OpenModelica Access in PyxCybSim |
| `pyxcybsim_cybsim_openmodelica_model_knowledge_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md` | PyxCybSim CybSim/OpenModelica Model Knowledge Design |
| `pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md` | Comparacion del wrapper Direct OM para `biCmpPK` |
| `pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md` | PyxCybSim Direct OpenModelica Execution Options, Inputs, and Batch Design |
| `pyxcybsim_direct_openmodelica_input_trajectory_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_input_trajectory_design.md` | PyxCybSim Direct OpenModelica Input Trajectory Design |
| `pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md` | PyxCybSim Direct OpenModelica Metadata and Result Extraction Design |
| `pyxcybsim_direct_openmodelica_parallel_safety_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_parallel_safety_design.md` | PyxCybSim Direct OpenModelica Parallel-Safety Design |
| `pyxcybsim_direct_openmodelica_real_input_wrapper_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md` | PyxCybSim Direct OpenModelica Real Input Wrapper Design |
| `pyxcybsim_direct_openmodelica_runtime_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_runtime_design.md` | PyxCybSim Direct OpenModelica Runtime Design |
| `pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` | Phase 15W - Explicit Modelica Wrapper Authoring Guide |
| `pyxcybsim_external_dataset_bridge_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_dataset_bridge_design.md` | PyxCybSim External Dataset Bridge Design |
| `pyxcybsim_external_experimentspec_expansion_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_expansion_design.md` | PyxCybSim External .experimentspec Expansion Design |
| `pyxcybsim_external_experimentspec_integration_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_integration_design.md` | Phase 27 - External .experimentspec Integration Design |
| `pyxcybsim_external_experimentspec_runner_semantics.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_runner_semantics.md` | PyxCybSim External .experimentspec Runner Semantics |
| `pyxcybsim_external_layer_documentation_index.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_documentation_index.md` | PyxCybSim External Layer Documentation Map |
| `pyxcybsim_external_layer_future_technical_debt.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_future_technical_debt.md` | PyxCybSim External Layer Future Technical Debt |
| `pyxcybsim_external_layer_vnext_expression_inputs_plan.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_vnext_expression_inputs_plan.md` | PyxCybSim External Layer vNext Expression Inputs Plan |
| `pyxcybsim_external_layer_vnext_roadmap.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_vnext_roadmap.md` | PyxCybSim External Layer vNext Roadmap |
| `pyxcybsim_external_model_api_status.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_api_status.md` | PyxCybSim External Model API Status |
| `pyxcybsim_external_model_expression_inputs_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_expression_inputs_design.md` | PyxCybSim External Model Expression Inputs Design |
| `pyxcybsim_external_model_scenario_adapter_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_scenario_adapter_design.md` | PyxCybSim External Model Scenario Adapter Design |
| `pyxcybsim_external_model_standalone_workflow_roadmap.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_standalone_workflow_roadmap.md` | PyxCybSim External Model Standalone Workflow Roadmap |
| `pyxcybsim_external_pknca_nonmem_export_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_pknca_nonmem_export_design.md` | Phase 25 - External PKNCA/NONMEM Export Design |
| `pyxcybsim_external_population_ensemble_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_population_ensemble_design.md` | PyxCybSim External Population and Ensemble Design |
| `pyxcybsim_external_stochastic_population_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_stochastic_population_design.md` | PyxCybSim External Stochastic Population Design |
| `pyxcybsim_external_timeseries_analysis_design.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_timeseries_analysis_design.md` | PyxCybSim External Time-Series Analysis Design |
| `pyxcybsim_modelica_input_wrappers.md` | `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_modelica_input_wrappers.md` | PyxCybSim y OpenModelica: trayectorias de entrada, tablas externas y wrappers Modelica |

## Active reading guide

- External Modelica/FMU architecture, runtime boundaries, wrapper contracts,
  Direct OpenModelica, FMU support, external outcomes, exports, and optional
  real-runtime evidence are consolidated in the external-model sections below.
- External `.experimentspec` V1.1/V1.2 parser, validation, lowering, runner
  injection, table export, expression-input, and wrapper-binding semantics are
  consolidated in the experiment-spec sections below.
- Open technical debt and future work are consolidated from the former future
  debt and vNext roadmap documents. Future implementation should start from a
  new explicit roadmap, not by reopening closed phase sequences.
- Historical details are retained because they encode design rationale and
  validation strategy; current code and tests remain the executable authority.

## Consolidated source material

## Source 1: Roadmap for CybSim/OpenModelica Access in PyxCybSim

- Original path before consolidation: `doc/pyxcybsim_cybsim_openmodelica_access_roadmap.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_cybsim_openmodelica_access_roadmap.md`

### Roadmap for CybSim/OpenModelica Access in PyxCybSim

#### Purpose

The suggested final objective is not to embed Modelica directly into PyxCybSim, but to build a **controlled access layer for CybSim/OpenModelica models**. This layer should allow models implemented in Modelica to be used from PyxCybSim without breaking the current architecture.

The central idea is:

> **CybSim/OpenModelica remains an external model source; PyxCybSim provides a stable Python layer to discover, inspect, export, execute, and convert results from those models into PyxCybSim contracts.**

This should be developed in phases, because several conceptual levels are involved and should not be mixed prematurely.

---

#### Phase 1 — Minimal Infrastructure Hardening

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

#### Phase 2 — Controlled and Mockable OMPython Layer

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

#### Phase 3 — Robust FMU Contract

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

##### Phase 3.1 — Pure FMU Inspection

PyxCybSim should be able to read `modelDescription.xml` from an `.fmu` without requiring simulation. This is useful for pure tests, documentation, fixture validation, and metadata control.

##### Phase 3.2 — FMU Execution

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

#### Phase 4 — Common Modelica/FMU Metadata Contracts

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

#### Phase 5 — Adapter Toward PyxCybSim Scenarios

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

#### Phase 6 — Integration with `.experimentspec`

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

#### Phase 7 — Documentation, Examples, and Fixture Policy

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

#### Final Objective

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

#### Strategic Priority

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


## Source 2: PyxCybSim CybSim/OpenModelica Model Knowledge Design

- Original path before consolidation: `doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md`

### PyxCybSim CybSim/OpenModelica Model Knowledge Design

Status: External Layer vNext Phase 12 design, updated after the Phase 13
fixture-first prototype. Phase 13 adds an inert import-safe catalog module and
sandbox tests; it does not add runtime execution, parser changes, or
`.experimentspec` syntax.

#### 1. Current Context And Assumptions

PyxCybSim already has explicit external execution contracts for FMU/FMPy and
Direct OpenModelica workflows. Direct OM case and batch execution live under
`core.models_mo` and remain separate from internal scenario execution,
datasets, exports, and metrics.

The current Modelica-specific knowledge is distributed across:

- the external `CybSim/` Modelica source repository in this checkout;
- direct OM runtime/case contracts;
- wrapper specs in `core.models_mo.om_wrapper_registry`;
- tutorial scripts and optional smoke reports;
- design documents for input trajectories, wrappers, generated wrapper
  artifacts, reviewed bindings, expression-input tables, and process-isolated
  Direct OM execution.

That distributed knowledge is useful but not yet a model catalog. Before
broader `.experimentspec` exposure names model-specific targets, PyxCybSim
needs an inert way to record what is known, what is only believed through
limited evidence, what is unsupported, and which reviewed route may execute.

This design assumes:

- `CybSim/` is the key source repository to inspect and extract curated model
  knowledge from when it is present;
- OpenModelica metadata can be incomplete, environment-dependent, or
  unavailable;
- manual/fixture descriptors must remain valid without OpenModelica;
- wrapper specs are capability/binding records, not a complete model catalog;
- generated wrapper artifacts are reviewable evidence, not automatic runtime
  bindings;
- optional real smoke evidence improves confidence but must not become normal
  sandbox validation.

In this checkout, `CybSim/package.mo` and
`CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo` are present. Phase 12 uses that
fact only to ground the design; it does not implement extraction.

#### 2. Target Capability

Design an inert CybSim/OpenModelica model knowledge and capability layer.

The target layer should let future code answer questions such as:

- what model/class is being referenced?
- where did this knowledge come from?
- which parameters, start values, variables, inputs/connectors, and outputs are
  known?
- which units are known, request-supplied, OpenModelica-derived, inferred, or
  unknown?
- which scalar override targets are supported?
- which dynamic input targets require explicit wrappers?
- which targets are known unsupported, and why?
- which wrapper specs or generated-wrapper review bundles may be considered
  for future binding?
- which optional smoke evidence exists for a route?

The target is knowledge and capability description only. It does not select a
runtime route by itself.

#### 3. Non-Goals

Phase 12 does not implement:

- Python dataclasses or catalog loaders;
- JSON schema files or golden fixtures;
- parser, validator, lowering, or `.experimentspec` syntax changes;
- OpenModelica metadata probes;
- runtime execution;
- generated wrapper registration;
- generated wrapper binding;
- model source generation;
- CybSim source modification;
- metrics, dataset/export, R/PKNCA, NONMEM, FMU, stochastic, solver, ZOH,
  state-jump, time, or event behavior changes.

Phase 12 also does not claim that OpenModelica metadata is authoritative. It
defines how evidence should be recorded when available.

#### 4. Affected Layers And Files

Primary future layer:

- external Modelica/OpenModelica knowledge under `core.models_mo`.

Related but separate layers:

- Direct OM runtime and batch execution under `core.models_mo`;
- wrapper registry/spec IR under `core.models_mo.om_wrapper_registry`;
- external `.experimentspec` parser/IR/validation/lowering under
  `core.scenarios.experiment_specs`;
- external datasets/exports/metrics downstream of `ExternalSimulationOutcome`.

Phase 12 editable files are documentation only:

```text
doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md
doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md
```

Likely Phase 13 implementation files, if this design is accepted:

```text
core/models_mo/om_model_knowledge.py
tests/test_om_model_knowledge.py
tests/fixtures/om_model_knowledge/*.json
MARKED_TESTS_MANIFEST.md only if optional modelica probes are added
```

Read-only primary source for Phase 13 extraction:

```text
CybSim/
CybSim/package.mo
CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo
```

Phase 13 may inspect these sources and derive fixture descriptors from them,
but must not edit them.

#### 5. Architectural Contract

##### 5.1 Three Separate Concepts

Model knowledge, wrapper capability, and wrapper binding must remain distinct.

Model knowledge records facts or evidence about a model:

```text
model identity
source/provenance
known parameters/start values/variables/inputs/outputs
units and metadata origin
unsupported targets
confidence and evidence
```

Wrapper capability records possible routes:

```text
known scalar override target
known explicit table-file wrapper target
generated-wrapper eligibility
unsupported target diagnostic
optional smoke/review evidence
```

Wrapper binding records an actual execution decision:

```text
simulate original class with scalar overrides
simulate explicit wrapper class with table files
simulate caller-reviewed generated wrapper bundle
```

Future `.experimentspec` validation may use model knowledge and capabilities to
accept or reject declarations. It must not treat knowledge records as automatic
runtime binding instructions.

##### 5.2 Inert Descriptor Principle

Phase 13 descriptors should be inert:

- import-safe without OMPython, OpenModelica, FMPy, R, PKNCA, or NONMEM;
- serializable to JSON-like dictionaries;
- stable under fixture tests;
- explicit about unknown values;
- explicit about evidence source and confidence;
- incapable of executing a model or mutating source.

Recommended descriptor families:

```text
OMModelIdentity
OMModelKnowledgeDescriptor
OMModelVariableDescriptor
OMModelParameterDescriptor
OMModelStartValueDescriptor
OMModelTargetCapability
OMWrapperCapabilityRef
OMUnsupportedTargetDiagnostic
OMEvidenceRecord
OMModelKnowledgeCatalog
```

These names are design placeholders. Phase 13 may choose slightly different
names if it preserves the contracts.

##### 5.3 Source And Evidence Policy

Every non-trivial claim should carry evidence metadata. Suggested evidence
sources:

| Evidence source | Meaning |
| --- | --- |
| `manual_fixture` | Curated project fixture or descriptor. |
| `cybsim_source` | Extracted or curated from the checked-out `CybSim/` source repository. |
| `wrapper_registry` | Derived from a current `OMWrapperSpec`. |
| `tutorial_report` | Recorded from an existing tutorial/report artifact. |
| `runtime_smoke` | Optional marked real runtime evidence. |
| `openmodelica_metadata_probe` | Optional metadata query from OpenModelica. |
| `generated_wrapper_review` | X9/X10/X11/X12 review/evidence bundle. |
| `user_asserted` | Caller-supplied knowledge that must remain untrusted until validated. |

Suggested confidence levels:

| Confidence | Meaning |
| --- | --- |
| `declared` | Known because a descriptor declares it. |
| `fixture_tested` | Covered by sandbox fixture/golden tests. |
| `runtime_observed` | Observed through optional runtime smoke/probe. |
| `unsupported_observed` | Observed to fail or documented as unsupported. |
| `unknown` | Explicitly unknown; callers must not infer. |

Phase 13 should not hide unknowns behind defaults. Unknown units, variables,
or target capabilities should remain explicit.

##### 5.4 Model Identity

A model identity record should include:

- `modelica_class`;
- optional display label;
- source family: `cybsim_source`, `repo_wrapper`, `generated_artifact`,
  `external_package`, or `unknown`;
- source path when repository-local and stable;
- source hash/checksum when descriptor fixtures depend on source content;
- source ownership: repository source, external CybSim checkout, generated
  caller artifact, or external/caller-owned package;
- schema version;
- provenance and evidence records.

The descriptor should not read or modify CybSim source at import time.

##### 5.4.1 CybSim Source Extraction Policy

`CybSim/` is the primary source repository for CybSim/OpenModelica model
knowledge. Phase 13 should treat it as a read-only external source and extract
knowledge into PyxCybSim-owned fixtures or descriptors.

Recommended extraction rules:

- resolve `CybSim/package.mo` from the repository root when present;
- record the relative CybSim source path for every descriptor;
- record a source hash or file timestamp/checksum in generated fixtures when
  practical;
- preserve fully qualified Modelica class names;
- preserve raw Modelica target references such as `desk.Dose.oV`,
  `desk.Dose.m`, `desk.Dose.miV`, `central.so_c`, and `central.c` exactly in
  descriptor evidence;
- distinguish source-observed structure from runtime-observed override
  behavior;
- keep extracted descriptors under PyxCybSim fixtures or docs, not inside
  `CybSim/`;
- never modify `CybSim/` as part of knowledge extraction, validation, or tests.

If `CybSim/` is absent, Phase 13 sandbox tests should still pass using checked
in PyxCybSim fixtures. Optional extraction/probe commands may skip or report a
missing-source diagnostic.

##### 5.5 Variables, Parameters, Inputs, And Outputs

Descriptor entries should distinguish:

- parameters configurable through OpenModelica `-override`;
- start values configurable at simulation start;
- internal variables observed only through `val(...)`;
- input/connectors that may not be overrideable in an existing class;
- outputs/result variables requested by PyxCybSim;
- aliases and PyxCybSim-facing names;
- units and unit source;
- role: parameter, start value, input, connector, state, output, local, unknown;
- required status and diagnostic policy.

Unit sources should preserve the existing external-layer vocabulary where
possible:

```text
request
openmodelica
modelica_si_default
fixture
unknown
```

No unit conversion is implied by a model knowledge descriptor.

##### 5.6 Capability Records

A capability record answers what is known to be possible or impossible for a
target.

Recommended capability kinds:

```text
scalar_parameter_override
start_value_override
explicit_table_file_wrapper
reviewed_generated_wrapper_candidate
unsupported_dynamic_target
unknown
```

Each capability should include:

- target modelica reference;
- original modelica class;
- required wrapper spec id, if any;
- required generated/reviewed artifact id, if any;
- expected binding family;
- runtime readiness: yes, no, or unknown;
- smoke/review evidence;
- diagnostics for unsupported or unknown targets.

`reviewed_generated_wrapper_candidate` must not mean automatic binding. It
only means enough artifact/review evidence exists for a later explicit binding
phase to consider it.

##### 5.7 Relationship To The Wrapper Registry

The wrapper registry remains an internal registry of explicit wrapper or
unsupported target specs. It is not replaced by model knowledge.

Phase 13 should:

- reference wrapper specs by `spec_id`;
- derive wrapper capability summaries from registry metadata where useful;
- check consistency between descriptor capability records and the default
  registry;
- keep generated wrappers outside the default registry unless a later approved
  phase explicitly promotes them;
- keep unsupported wrapper specs as diagnostics, not execution routes.

Model knowledge may say:

```text
target "table.y[1]" has capability "explicit_table_file_wrapper"
via wrapper_spec_id "combitimetable_smoke.table_signal"
```

It must not silently create an `OMExternalCaseSpec` or call
`run_om_external(...)`.

##### 5.8 Relationship To Generated Wrappers

Generated wrappers are caller-owned or controlled-output artifacts with
manifest/checksum/review evidence. Model knowledge may record:

- generated wrapper eligibility;
- artifact manifest path/checksum;
- review report status;
- optional runtime smoke status;
- unsupported diagnostics;
- promotion status.

It must not:

- auto-register generated wrappers;
- auto-bind them from `.experimentspec`;
- generate source during validation;
- prefer analytic generated wrappers over the table-first path by default.

##### 5.9 Relationship To `.experimentspec`

Phase 12 adds no `.experimentspec` syntax.

Future Phase 14/15 may use model knowledge to validate declarative external
targets. The intended relationship is:

```text
.experimentspec declaration
  -> parser/IR
  -> model-bound validation against model knowledge and wrapper capabilities
  -> inert lowering or explicit external request preparation
```

Validation must reject unsupported targets with diagnostics. It must not
compensate at runtime, infer wrappers from output names, or route into internal
scenario execution.

#### 6. Candidate Initial Descriptors For Phase 13

##### 6.1 biCmpPK

`CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` is a realistic CybSim model
with existing scalar override smoke evidence.

Initial fixture knowledge should record:

- model identity and external CybSim source ownership, including
  `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo`;
- source-observed desk/operating input structure from `deskClass`, including
  `Dose`, `Weight`, `Vc`, `Vp`, `kcp`, `kpc`, and `kc0` as candidate
  knowledge records rather than automatic override promises;
- scalar override target `desk.Dose.m` with runtime-observed evidence;
- unsupported dynamic target `desk.Dose.miV` with the existing diagnostic;
- source-observed dose use through `desk.Dose.oV` in `IVadm(... mDose =
  {{desk.Dose.oV}})`, recorded as source evidence rather than a direct
  PyxCybSim binding;
- requested/observed central output variables from the tutorial evidence;
- known uncertainty around OpenModelica metadata and output naming.

This descriptor must not claim that arbitrary inputs/connectors are dynamic
solver inputs.

##### 6.2 CombiTimeTableSmoke.TableSignal

`CombiTimeTableSmoke.TableSignal` is a repository wrapper fixture with a known
explicit table-file wrapper spec.

Initial fixture knowledge should record:

- repository wrapper source path;
- wrapper spec id `combitimetable_smoke.table_signal`;
- target input `table.y[1]`;
- file/table parameter names;
- table source type `combitimetable`;
- interpolation/extrapolation intent;
- output alias `y`;
- optional real runtime smoke evidence from Phase 2C, W7, or Phase 11O where
  relevant.

This descriptor should not imply that arbitrary user Modelica classes support
the same table-file contract.

#### 7. Phase 13 Prototype Scope

Recommended Phase 13 implementation should be fixture-first and small.

Minimum accepted scope:

- implement inert descriptor dataclasses or equivalent immutable structures;
- implement JSON-like serialization and validation diagnostics;
- provide a default catalog with fixture descriptors for `biCmpPK` and
  `CombiTimeTableSmoke.TableSignal`;
- link wrapper capability records to the existing default wrapper registry by
  `spec_id`;
- prove import safety without optional runtime imports;
- reject or diagnose unknown and unsupported targets;
- keep generated-wrapper eligibility as metadata only;
- keep `.experimentspec` integration deferred.

Optional Phase 13 scope:

- add a marked `modelica` metadata-probe smoke that compares selected
  OpenModelica metadata to fixture descriptors and skips cleanly when runtime
  support is unavailable.

Out of scope for Phase 13:

- executing models as normal validation;
- adding `.experimentspec` syntax;
- adding runtime binding from descriptors;
- registering generated wrappers;
- modifying CybSim or wrapper Modelica source.

#### 8. Validation Strategy

Mandatory Phase 13 sandbox tests should cover:

- import safety without OMPython/FMPy;
- descriptor construction and validation;
- golden JSON/manifest shape;
- default catalog lookup by modelica class and descriptor id;
- wrapper-registry consistency for `combitimetable_smoke.table_signal`;
- scalar override capability for `desk.Dose.m`;
- unsupported diagnostic for `desk.Dose.miV`;
- explicit unknown-unit and unknown-target behavior;
- generated-wrapper eligibility remaining non-binding;
- no `.experimentspec` parser/lowering changes.

Optional marked runtime tests, if added, should cover:

- runtime availability preflight through `tools/agent/preflight_runtime.py`;
- skip-friendly OpenModelica metadata probe;
- comparison of observed metadata to fixture records without requiring a match
  for every variable;
- clear diagnostics when metadata is absent or incomplete.

Suggested validation commands after Phase 13:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_model_knowledge.py tests/test_om_wrapper_registry.py tests/test_om_external_runner.py
git diff --check
git status --short
```

If an optional metadata probe is added:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths <optional-model-knowledge-metadata-probe-test>
```

#### 9. Risks And Mitigations

| Risk | Mitigation |
| --- | --- |
| Descriptors overclaim runtime support | Require evidence records, confidence levels, and explicit unknown/unsupported states. |
| Generated-wrapper eligibility is mistaken for binding | Keep eligibility separate from wrapper binding and keep generated wrappers outside the default registry. |
| OpenModelica metadata drift creates false certainty | Treat runtime metadata probes as optional evidence, not mandatory authority. |
| `.experimentspec` syntax promises unsupported targets | Require Phase 14/15 validation against accepted model knowledge and capability descriptors. |
| Wrapper registry and model knowledge diverge | Phase 13 should include consistency tests against the default wrapper registry. |
| Unit metadata is incomplete | Preserve unit source and unknown-unit status; do not infer conversions. |

#### 10. Acceptance Criteria For Phase 13

Phase 13 is acceptable when:

- model knowledge descriptors are inert, import-safe, and serializable;
- fixture descriptors exist for the accepted initial candidates;
- wrapper capability references are consistent with the default wrapper
  registry;
- unsupported targets produce explicit diagnostics;
- generated-wrapper eligibility cannot be used as execution binding;
- optional runtime metadata is skip-friendly and non-authoritative;
- no `.experimentspec`, dataset/export, metrics, PKNCA/NONMEM, stochastic,
  FMU, solver, ZOH, state-jump, time, or event semantics are changed.

#### 11. Phase 13 Implementation Result

Phase 13 implements the accepted fixture-first subset:

- `core/models_mo/om_model_knowledge.py` defines frozen, JSON-like descriptors
  for model identity, evidence, variables, target capabilities, wrapper
  capability references, unsupported-target diagnostics, and immutable catalog
  lookup;
- the default catalog includes `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`
  with source evidence from `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo`, plus
  `CombiTimeTableSmoke.TableSignal` with evidence from the repository wrapper
  source and the default wrapper registry;
- the `biCmpPK` descriptor records source-observed operating inputs, scalar
  override capability for `desk.Dose.m`, source-observed use of
  `desk.Dose.oV`, and an unsupported diagnostic for `desk.Dose.miV`;
- the `CombiTimeTableSmoke.TableSignal` descriptor records the
  `combitimetable_smoke.table_signal` wrapper spec, target `table.y[1]`, table
  parameters, interpolation/extrapolation intent, and output alias `y`;
- `tests/test_om_model_knowledge.py` covers import safety, descriptor shape,
  source hashes, JSON-like metadata, catalog lookup, unknown/unsupported target
  diagnostics, wrapper-registry consistency, and generated-wrapper eligibility
  remaining non-binding.

No optional OpenModelica metadata probe was added. The prototype does not
execute OpenModelica, generate wrappers, modify `CybSim/`, expose
`.experimentspec` syntax, or change dataset/export/metrics behavior.

#### 12. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 14 - External .experimentspec Expansion Design
```

Phase 14 should design only the declarative expansion boundary. It should use
the Phase 13 catalog as validation evidence without adding parser, lowering, or
runtime changes in the design phase.


## Source 3: Comparacion del wrapper Direct OM para `biCmpPK`

- Original path before consolidation: `doc/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md`

### Comparacion del wrapper Direct OM para `biCmpPK`

Este documento resume el wrapper de conexion usado por el tutorial
`experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` antes y despues
de corregir el fallo producido al intentar sobrescribir `desk.Dose.miV`.

El objetivo es documentar el caso para el libro: el notebook es solo una capa
fina de llamada y visualizacion; el contrato real se construye en el script
Python mediante `OMExternalCaseSpec` y se ejecuta a traves del backend Direct
OpenModelica.

#### Diagnostico

La version fallida trataba `desk.Dose.miV` como si fuera un parametro
sobrescribible por OpenModelica:

```text
-override desk.Dose.miV=375
-override desk.Dose.miV=750
```

Sin embargo, en el modelo externo CybSim, `desk.Dose.miV` es un `input Real`
del bloque `CybSim.ModelBuilding.Operation.operatingInp`, no un parametro
modificable. El codigo generado por OpenModelica incluye la ecuacion:

```modelica
desk.Dose.miV = 5.0 * desk.Weight.oV
```

Y el log de OpenModelica para la version fallida indicaba:

```text
It is not possible to override the following quantity: desk.Dose.miV
It seems to be structural, final, protected or evaluated or has a non-constant binding.
```

Por tanto, los dos casos tenian entradas declarativas distintas en PyxCybSim,
pero OpenModelica no aplicaba esas asignaciones a la simulacion efectiva. El
resultado visual eran curvas superpuestas.

#### Se uso un wrapper Modelica explicito?

No. En este caso no se uso ni se genero un wrapper Modelica explicito.

La palabra "wrapper" en este documento se refiere al wrapper de conexion del
lado Python: el codigo que construye `OMExternalCaseSpec`, lo baja a una
peticion Direct OM y finalmente llama a OpenModelica con `simulate(...)`.

El modelo simulado en ambas versiones es directamente:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

Es decir, el script no simula una clase intermedia como:

```text
SomeWrapper.biCmpPKDoseInput
```

ni carga un paquete Modelica especifico bajo `core/models_mo/wrappers/biCmpPK/`.
Tampoco modifica fuentes bajo `CybSim/`.

La version corregida sigue usando el modelo CybSim original. La correccion
consiste en cambiar el contrato de override desde un input no modificable
(`desk.Dose.miV`) a un parametro changeable del mismo bloque de operacion
(`desk.Dose.m`).

#### Que es un wrapper Modelica en este contexto?

Un wrapper Modelica explicito es una clase Modelica adicional que instancia el
modelo externo real y declara como se conectan fuentes externas, tablas,
parametros auxiliares o adaptadores a sus conectores.

Un ejemplo conceptual seria:

```modelica
model biCmpPKDoseInputWrapper
  parameter String inputFileName;
  parameter String inputTableName = "dose_table";

  Modelica.Blocks.Sources.CombiTimeTable dose(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName
  );

  CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK model(
    desk.Dose.inFlow = true
  );
equation
  connect(dose.y[1], model.desk.Dose.si);
end biCmpPKDoseInputWrapper;
```

Este ejemplo ilustra la idea, no es una clase existente ni validada en el
repositorio. La clase wrapper pasaria a ser el `modelica_class` simulado por
OpenModelica. PyxCybSim no estaria asignando directamente `desk.Dose.miV` por
`-override`; estaria seleccionando ficheros/parametros del wrapper y el wrapper
conectaria una fuente Modelica al conector adecuado.

#### Cuando se usa o se genera un wrapper Modelica?

En el contrato actual del repositorio hay que distinguir tres niveles:

1. Sin wrapper Modelica.

   Es el caso de `direct_om_bicmpk_dose_override_demo.py`. PyxCybSim simula una
   clase Modelica ya existente y usa `parameter_overrides` para pasar
   `simflags="-override ..."`. Esto solo sirve para parametros o start values
   que OpenModelica pueda modificar.

2. Wrapper Modelica explicito y versionado.

   Es el caso del smoke `direct_om_combitimetable_wrapper_demo.py`, que usa:

   ```text
   core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
   CombiTimeTableSmoke.TableSignal
   ```

   Ese wrapper es fuente Modelica explicita, revisable y estable. No se genera
   automaticamente durante la ejecucion. El script prepara tablas
   `modelica_text`, construye overrides para parametros String del wrapper
   (`inputFileName`, `inputTableName`) y simula la clase wrapper.

3. Preparacion de tablas de entrada.

   `core/models_mo/om_input_trajectories.py` puede preparar ficheros de tabla y
   construir overrides para parametros del wrapper mediante:

   ```python
   prepare_om_input_trajectory_files(...)
   build_om_input_trajectory_parameter_overrides(...)
   ```

   Pero esa capa no genera por si sola una nueva clase Modelica arbitraria. Solo
   prepara artefactos que un wrapper explicito debe declarar y consumir.

Por tanto, el contrato implementado hoy no es "PyxCybSim genera wrappers
Modelica para cualquier modelo". El contrato probado es mas estrecho:

- si se necesita alimentar una trayectoria externa, debe existir un wrapper
  Modelica explicito que declare los parametros de fichero/tabla y conecte la
  fuente al modelo;
- PyxCybSim puede preparar la tabla y pasar los nombres de fichero/tabla como
  overrides;
- la simulacion se hace sobre la clase wrapper, no sobre la clase original sin
  modificar.

#### Por que hace falta un wrapper Modelica?

OpenModelica no convierte automaticamente una variable interna o un input local
en un parametro modificable por `-override`.

`-override` es adecuado para valores declarados como parametros o start values
modificables. En cambio, una entrada Modelica necesita una ecuacion que la
alimente:

- una constante;
- una fuente `Modelica.Blocks.Sources.*`;
- una tabla `CombiTimeTable`;
- una conexion desde otro componente;
- o una modificacion estructural explicita en una clase wrapper.

El wrapper Modelica es el lugar donde esa conexion se vuelve declarativa,
visible y revisable. Evita que PyxCybSim reescriba fuentes externos de forma
oculta o intente compensar en runtime una declaracion que OpenModelica no puede
sobrescribir.

#### Habria resuelto el caso fallido sin cambiar la variable de conexion?

Depende de que se entienda por "cambiar la variable de conexion".

Un wrapper Modelica podria haber resuelto el problema si se hubiera creado un
wrapper especifico para `biCmpPK` que alimentara explicitamente la entrada de
dosis del bloque `desk.Dose`, por ejemplo mediante una fuente constante o una
`CombiTimeTable`. En ese escenario, el concepto cientifico seguiria siendo
"alimentar la dosis por la entrada de dosis", y el valor podria seguir
representando 375 frente a 750.

Pero eso no habria hecho valido el comando antiguo:

```text
-override desk.Dose.miV=375
```

`desk.Dose.miV` seguiria sin ser un parametro overridable de la clase original.
La solucion con wrapper cambiaria el contrato de ejecucion:

- se simularia una clase wrapper, no directamente `biCmpPK`;
- el wrapper declararia como se alimenta la senal de dosis;
- los overrides pasarian a parametros del wrapper, por ejemplo `inputFileName`,
  `inputTableName` o un parametro escalar propio del wrapper;
- el modelo original quedaria instanciado dentro del wrapper.

Eso podria ser correcto para una demostracion de trayectoria de entrada o de
conexion Modelica explicita. Para este tutorial concreto, que pretende ser un
smoke de override escalar Direct OM y no una prueba de consumo de trayectoria,
era una solucion mas invasiva que la necesaria.

La correccion aplicada conserva el camino directo:

```text
PyxCybSim case -> OMExternalCaseSpec -> simulate(biCmpPK, simflags="-override ...")
```

y cambia solo el simbolo sobrescrito para que apunte a un parametro changeable:

```text
desk.Dose.m
```

Asi se evita ocultar el fallo original y se mantiene clara la distincion:

- `desk.Dose.miV`: variable/input del modelo, documentada como contexto;
- `desk.Dose.m`: parametro del bloque de operacion, usado como override
  efectivo;
- wrapper Modelica explicito: no usado en este demo, necesario solo si se quiere
  conectar una fuente externa a una entrada del modelo.

#### Wrapper fallido

La version fallida usaba una unica constante de override:

```python
MODEL_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
DOSE_PARAMETER = "desk.Dose.miV"
REQUESTED_OUTPUT_VARIABLE = "central.c[chemicals.MD]"
LEGACY_OUTPUT_VARIABLE = "central.c[lvchems.MD]"
OUTPUT_ALIAS = "central_MD"
START_TIME = 0.0
STOP_TIME = 86400.0
NUMBER_OF_INTERVALS = 100
DOSE_CASES: tuple[tuple[str, float], ...] = (
    ("dose_5x75", 5.0 * 75.0),
    ("dose_10x75", 10.0 * 75.0),
)
```

El wrapper de conexion construia los casos externos asi:

```python
def build_cases(
    *,
    cybsim_package: Path,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    output_variable: str = REQUESTED_OUTPUT_VARIABLE,
    requested_output_available: bool = True,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build the two explicit direct OM scalar override cases."""

    variable = OMVariableRequest(
        name=output_variable,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "requested_name": REQUESTED_OUTPUT_VARIABLE,
            "actual_name": output_variable,
            "legacy_name": LEGACY_OUTPUT_VARIABLE,
            "requested_output_available": requested_output_available,
        },
    )
    return tuple(
        OMExternalCaseSpec(
            case_id=case_id,
            modelica_class=MODEL_CLASS,
            variables=(variable,),
            start_time=START_TIME,
            stop_time=stop_time,
            number_of_intervals=number_of_intervals,
            time_unit="s",
            parameter_overrides={DOSE_PARAMETER: dose_value},
            cybsim_package=cybsim_package,
            load_cybsim=True,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=True,
            label=case_id,
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "dose_parameter": DOSE_PARAMETER,
                "dose_value": dose_value,
                "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                "output_variable": output_variable,
                "legacy_output_variable": LEGACY_OUTPUT_VARIABLE,
                "requested_output_available": requested_output_available,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "scalar_override": True,
                "input_trajectory_consumption": False,
                "table_file_consumption": False,
                "modelica_source_modified": False,
            },
        )
        for case_id, dose_value in DOSE_CASES
    )
```

El problema esta en esta linea:

```python
parameter_overrides={DOSE_PARAMETER: dose_value}
```

porque `DOSE_PARAMETER` apuntaba a `desk.Dose.miV`, que no era un parametro
changeable para OpenModelica.

#### Wrapper corregido

La version actual separa la variable de entrada del parametro que se
sobrescribe:

```python
MODEL_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
DOSE_INPUT_VARIABLE = "desk.Dose.miV"
DOSE_OVERRIDE_PARAMETER = "desk.Dose.m"
REQUESTED_OUTPUT_VARIABLE = "central.c[chemicals.MD]"
LEGACY_OUTPUT_VARIABLE = "central.c[lvchems.MD]"
OUTPUT_ALIAS = "central_MD"
START_TIME = 0.0
STOP_TIME = 86400.0
NUMBER_OF_INTERVALS = 100
DOSE_CASES: tuple[tuple[str, float, float], ...] = (
    ("dose_5x75", 5.0 * 75.0, 1.0),
    ("dose_10x75", 10.0 * 75.0, 0.5),
)
```

El contrato cientifico sigue siendo comparar dosis efectivas `5*75` y
`10*75`. La diferencia es que se usa `desk.Dose.m`, un parametro modificable
del bloque `operatingInp`. Con la configuracion unitaria por defecto del bloque,
`desk.Dose.m` escala la salida efectiva de la operacion como `miV / m`. Por eso:

```text
dose_5x75:  desk.Dose.m = 1.0  -> dosis efectiva 375
dose_10x75: desk.Dose.m = 0.5  -> dosis efectiva 750
```

El wrapper de conexion actual construye los casos externos asi:

```python
def build_cases(
    *,
    cybsim_package: Path,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    output_variable: str = REQUESTED_OUTPUT_VARIABLE,
    requested_output_available: bool = True,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build the two explicit direct OM scalar override cases."""

    variable = OMVariableRequest(
        name=output_variable,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "requested_name": REQUESTED_OUTPUT_VARIABLE,
            "actual_name": output_variable,
            "legacy_name": LEGACY_OUTPUT_VARIABLE,
            "requested_output_available": requested_output_available,
        },
    )
    return tuple(
        OMExternalCaseSpec(
            case_id=case_id,
            modelica_class=MODEL_CLASS,
            variables=(variable,),
            start_time=START_TIME,
            stop_time=stop_time,
            number_of_intervals=number_of_intervals,
            time_unit="s",
            parameter_overrides={DOSE_OVERRIDE_PARAMETER: override_value},
            cybsim_package=cybsim_package,
            load_cybsim=True,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=True,
            label=case_id,
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "dose_override_parameter": DOSE_OVERRIDE_PARAMETER,
                "dose_value": dose_value,
                "dose_override_value": override_value,
                "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                "output_variable": output_variable,
                "legacy_output_variable": LEGACY_OUTPUT_VARIABLE,
                "requested_output_available": requested_output_available,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "scalar_override": True,
                "scalar_override_target": DOSE_OVERRIDE_PARAMETER,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "input_trajectory_consumption": False,
                "table_file_consumption": False,
                "modelica_source_modified": False,
            },
        )
        for case_id, dose_value, override_value in DOSE_CASES
    )
```

La linea causal queda corregida:

```python
parameter_overrides={DOSE_OVERRIDE_PARAMETER: override_value}
```

#### Comandos OpenModelica esperados

La version corregida genera comandos Direct OM con overrides distintos y
aplicables:

```text
simulate(
    CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK,
    startTime=0,
    stopTime=86400,
    numberOfIntervals=100,
    fileNamePrefix="0001_dose_5x75",
    simflags="-override desk.Dose.m=1"
)
```

```text
simulate(
    CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK,
    startTime=0,
    stopTime=86400,
    numberOfIntervals=100,
    fileNamePrefix="0002_dose_10x75",
    simflags="-override desk.Dose.m=0.5"
)
```

Cada caso conserva tambien un directorio y un fichero de resultados separado:

```text
om_work/0001_dose_5x75/0001_dose_5x75_res.mat
om_work/0002_dose_10x75/0002_dose_10x75_res.mat
```

#### Resultado numerico observado

Tras la correccion, las trayectorias ya no son identicas antes de graficar:

```text
output_variable=central.c[lvchems.MD]
same_time_grid=true
max_abs_difference=0.0184759620786

dose_5x75:
  override=desk.Dose.m=1
  max=0.0184759557261
  final=0.00139006686372

dose_10x75:
  override=desk.Dose.m=0.5
  max=0.0369519178047
  final=0.00278011376259
```

`central.c[lvchems.MD]` se usa como salida de diagnostico porque el nombre
solicitado originalmente, `central.c[chemicals.MD]`, no esta disponible en
esta variante del modelo OpenModelica.

#### Leccion para el libro

La capa externa debe distinguir siempre entre:

- variable de entrada del modelo externo;
- parametro modificable por `-override`;
- parametro calculado o protegido;
- trayectoria de entrada gestionada por tabla o conector.

Un wrapper Direct OM puede construir correctamente un `parameter_overrides`,
pero eso no garantiza que OpenModelica pueda aplicar el override. La evidencia
minima que debe guardarse en ejemplos de este tipo es:

- nombre externo que se intenta sobrescribir;
- comando `simulate(...)` generado;
- log de OpenModelica;
- fichero de resultados por caso;
- comparacion numerica de trayectorias antes de graficar.

En este caso, la solucion no fue cambiar el notebook ni alterar el modelo
Modelica, sino corregir el contrato del wrapper: `desk.Dose.miV` queda como
variable de entrada documentada, y `desk.Dose.m` es el parametro externo
efectivamente sobrescrito.


## Source 4: PyxCybSim Direct OpenModelica Execution Options, Inputs, and Batch Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`

### PyxCybSim Direct OpenModelica Execution Options, Inputs, and Batch Design

Phase 22I is a design-only phase for the direct OpenModelica runtime. It closes
the remaining execution-option, external-input, and batch-design questions from
Phases 22F through 22H without implementing those features.

The architectural rule remains unchanged:

```text
External execution remains external.
```

Direct OpenModelica execution must remain separate from the FMU/FMPy path and
must not be converted into internal `core.scenarios` execution objects.

#### 1. Current Direct OM Runtime Baseline

After Phase 22H, the public direct OM runtime surface is:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

The lower-level explicit path remains:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Current capabilities:

- `OMVariableRequest` declares requested variables, aliases, roles,
  descriptions, required flags, units, and normalized `unit_source`
  provenance.
- `OMSimulationRequest` describes one model run, including time bounds, output
  grid, requested variables, parameter overrides, start-value overrides,
  optional working directory, result prefix, provenance, and
  `query_variable_metadata=False` by default.
- `OMDirectRuntimeBackend` performs one OpenModelica `simulate(...)` call and
  extracts requested values through repeated `val(...)`.
- `OMSimulationResult` preserves values, diagnostics, request provenance,
  result-file provenance, cleanup diagnostics, and optional metadata-query
  diagnostics.
- `run_om_external(...)` returns `ExternalSimulationOutcome` directly.
- `run_om_external_case(...)` remains an OM-request convenience path, not an
  `ExternalCaseSpec` runner.

Phase 22H added private helpers:

- `core.models_mo._om_metadata` for normalized metadata/unit-source
  provenance and optional best-effort OpenModelica metadata probing.
- `core.models_mo._om_result_files` for result-file path normalization,
  ownership, format annotation, and cleanup diagnostics.

The baseline is single-run oriented. It is not yet a robust direct OM batch
runtime, input-trajectory runtime, or parallel execution layer.

#### 2. Richer Simulation Options

Direct OM simulation options should be extended conservatively. Options that
can change scientific interpretation must be explicit, typed, validated, and
recorded in provenance.

Recommended first-class fields:

- `start_time` and `stop_time`, already present;
- `number_of_intervals`, `output_interval`, and `output_times`, already
  present in single-run form;
- `tolerance`;
- `solver` or `method`;
- `result_prefix` and eventual result-file naming policy;
- `result_format`, only after OpenModelica behavior and parser support are
  designed and tested;
- requested output variables / variable filter;
- `working_directory`;
- timeout policy;
- cleanup policy;
- logging or diagnostic verbosity.

Recommended `backend_options` role:

- reserved for narrow, documented backend-specific switches that do not
  silently alter solver semantics, tolerance, result interpolation, units, or
  extraction semantics;
- must be allowlisted before execution;
- must be copied into provenance exactly as interpreted;
- must not accept arbitrary OpenModelica command strings.

Options that affect solver, tolerances, output grid, result interpolation,
units, variable extraction, or result-file format must never change silently.
If a default differs from OpenModelica's default, the runtime should make that
explicit in the request, diagnostics, or provenance.

Initial implementation should keep the public API small. A future prototype can
add optional fields to `OMSimulationRequest` rather than exposing raw
`simulate(...)` text assembly to callers.

#### 3. Input Trajectories and External Inputs

Direct OM input trajectories are not equivalent to PyxCybSim internal scenario
inputs. They are Modelica-model dependent and may require one or more of:

- `Modelica.Blocks.Sources.CombiTimeTable`;
- external table files;
- parameterized file paths;
- redeclare/replaceable source blocks;
- model modifications;
- start-value overrides only;
- parameter sweeps only;
- precompiled model variants;
- CSV/table resources;
- custom model wrappers.

The design must distinguish:

- parameter overrides: scalar or constant values applied before simulation;
- start-value overrides: initial values for states or variables where
  OpenModelica accepts them;
- time-varying inputs: trajectories supplied through Modelica-compatible input
  mechanisms;
- external table files: caller- or runtime-owned files referenced by model
  parameters;
- event-like discontinuities: discontinuous input profiles that require
  explicit Modelica handling;
- model structural changes: wrapper models, redeclarations, or replacement
  source components.

PyxCybSim must not pretend that direct OM input trajectories are the same as
internal compiled inputs or scenario events. Direct OM input design must not
reuse internal dose/event/regimen semantics, internal input compilation, or
compartment-event vocabulary.

Phase 22I recommendation:

- parameter overrides and start-value overrides are the only safe direct OM
  input-like mechanisms for a first prototype;
- time-varying inputs require a separate Modelica-specific design or an
  explicit wrapper-model contract;
- external table resources must include path ownership, cleanup, provenance,
  unit policy, interpolation policy, and discontinuity semantics before
  implementation.

#### 4. Direct OM Case Execution

The existing external case abstractions are useful but currently FMU-shaped.
`ExternalCaseSpec` owns an `fmu_path`, and `external_case_to_fmu_request(...)`
lowers that case into `FMUSimulationRequest`.

Direct OM should not overload `ExternalCaseSpec.fmu_path` to mean a Modelica
class or package. That would blur the FMU and direct OM execution paths.

Recommended mapping for a future direct OM case adapter:

```text
DirectOMCaseSpec or OMExternalCaseSpec
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

The OM-specific case wrapper, if added later, should carry:

- `case_id` and label;
- `model_class`;
- requested `OMVariableRequest` values;
- start/stop/grid options;
- parameter overrides;
- start-value overrides;
- optional metadata/query policy;
- case metadata and provenance;
- working-directory policy;
- result-prefix policy;
- cleanup policy;
- safe backend options.

Relationship to existing abstractions:

- `ExternalCaseSpec` should remain FMU-oriented unless it is generalized by a
  deliberate future design.
- `ExternalSimulationOutcome` remains the shared downstream contract.
- Dataset bridge, metrics, and export should continue consuming outcomes
  without knowing whether they came from FMU/FMPy or direct OM.
- A backend-neutral population or study design can produce abstract external
  case definitions, then lower them through explicit FMU or direct OM adapters.

#### 5. Direct OM Batch Execution

A direct OM batch prototype should start sequentially.

Required design properties:

- deterministic case ordering;
- one run request per case;
- per-case diagnostics and provenance;
- failure isolation;
- partial results when policy allows continuing after failures;
- clear fail-fast versus continue-on-error policy;
- unique result filenames;
- per-case working directories or equivalent collision-safe subdirectories;
- preservation of result-file path and cleanup status in provenance;
- no deletion of caller-owned directories;
- best-effort cleanup for runtime-owned directories;
- non-fatal cleanup failures for successful simulations;
- explicit timeout policy before enabling long-running batches;
- retry policy omitted initially unless a specific retryable failure is
  designed and tested.

Reuse guidance:

- `ExternalBatchResult` and `ExternalFailedCase` are good downstream shapes for
  external-only successes and failures.
- `ExternalExecutionPolicy` may be reused only for semantics that already map
  cleanly to direct OM, such as fail-fast/continue and deterministic order.
- `max_workers` should be fixed to `1` for a first direct OM batch prototype.
- `ExternalBatchSpec` should not be reused directly while it requires FMU case
  specs. Use an explicit OM-specific batch spec or an adapter from a future
  backend-neutral case definition.

The first direct OM batch implementation, if added later, should be a thin
adapter around `OMSimulationRequest` and `run_om_external(...)`, not a new
simulation stack.

#### 6. Parallel Execution Safety

Parallel direct OM execution is risky until proven otherwise.

Known or likely hazards:

- OMPython session thread-safety is uncertain;
- OpenModelica compiler/server state may be shared inside a session;
- class loading and package loading may mutate session state;
- `simulate(...)` can write fixed result filenames such as `*_res.mat`;
- working-directory collisions can corrupt or overwrite results;
- Windows file locks can delay cleanup, as observed with
  `PermissionError [WinError 32] ... biCmpPK_res.mat`;
- concurrent commands against one session may interleave;
- package loading cost may encourage unsafe session sharing.

Conservative recommendation:

- first direct OM batch prototype must be sequential;
- no thread-based direct OM parallelism initially;
- future parallel execution, if needed, should use process-based workers with
  independent OM sessions, independent working directories, unique result
  filenames, and strict cleanup/provenance rules;
- parallel safety should be validated with fake tests first, then optional
  marked real-OM smoke tests.

#### 7. Relationship with Stochastic Populations

Phase 23 can start after Phase 22I without implementing direct OM batch
execution, provided Phase 23 remains backend-neutral and design-only.

Limits for Phase 23:

- design stochastic external population abstractions without requiring direct
  OM batch execution;
- keep runtime execution out of scope;
- do not require direct OM input trajectories;
- do not require parallel OM execution;
- do not convert external cases into internal scenario execution objects;
- do not integrate with `.experimentspec` execution.

Phase 23 can use the existing external layer as evidence that the shared
downstream contract is `ExternalSimulationOutcome`, while acknowledging that
current `ExternalCaseSpec`, `ExternalBatchSpec`, `ExternalStudyDefinition`, and
`ExternalPopulationSpec` are FMU-oriented in implementation.

Blocking debt before Phase 23:

- none of the direct OM options/input/batch implementation debt blocks a
  backend-neutral stochastic population design.

Non-blocking debt to track:

- direct OM safe simulation-option fields;
- direct OM input/table/wrapper model design;
- direct OM case wrapper;
- direct OM sequential batch runner;
- direct OM working-directory and result-file collision policy;
- direct OM timeout policy;
- direct OM parallel execution safety.

#### 8. Mandatory Roadmap Decision After Phase 22I

Recommendation A: Continue directly to Phase 23 — External Stochastic
Population Design.

Justification:

- stochastic external populations can be designed around backend-neutral case
  expansion and provenance without requiring direct OM batch execution;
- the existing external abstractions already demonstrate deterministic
  population/ensemble expansion and external-only downstream outcomes;
- direct OM batch execution is useful, but not required before any meaningful
  population design can proceed;
- input trajectories are Modelica-specific and can remain deferred because the
  next phase is population design, not direct OM input execution;
- current single-run `run_om_external(...)` plus shared
  `ExternalSimulationOutcome` is enough to keep direct OM represented in the
  design without prematurely coupling OM-specific working-directory,
  result-file, and input-table policies into population abstractions.

Decision table:

| Topic | Phase 23 requirement classification | Rationale |
| --- | --- | --- |
| richer simulation options | can be deferred to Phase 22J or later | important for execution fidelity, but not required for backend-neutral population design |
| input trajectories | should remain design-only for now | Modelica-specific mechanisms are not safe to prototype before a separate input contract |
| direct OM sequential batch | can be deferred to Phase 22J or later | useful prototype, but Phase 23 can design population expansion without executing OM batches |
| direct OM parallel execution | should remain design-only for now | OMPython/OpenModelica session safety and Windows locks are unresolved |
| per-case working directories | can be deferred to Phase 22J or later | needed for OM batch implementation, not for population design |
| result-file naming/collision policy | can be deferred to Phase 22J or later | batch implementation detail already identified, not a Phase 23 blocker |
| `ExternalBatchSpec` relationship | should remain design-only for now | current spec is FMU-shaped; premature reuse would couple OM to FMU fields |
| `ExternalExecutionPolicy` relationship | should remain design-only for now | fail-fast semantics may be reusable, but parallel/max-worker semantics need OM-specific limits |
| stochastic population design dependency | not required before Phase 23 | Phase 23 can stay backend-neutral and execution-free |

Phase 23 guardrails:

- keep stochastic population design backend-neutral;
- do not require direct OM batch implementation;
- do not require direct OM input trajectories;
- do not require parallel OM execution;
- do not integrate `.experimentspec` execution;
- do not convert to internal `core.scenarios` execution objects;
- preserve explicit backend lowering decisions for FMU/FMPy and direct OM.

Recommended next phase: Phase 23 — External Stochastic Population Design.

#### 9. Non-Goals

Phase 22I does not implement:

- production runtime changes;
- direct OM batch code;
- direct OM input trajectory code;
- external table/input-resource code;
- parallel OM execution;
- `ExternalBatchSpec` integration;
- `ExternalExecutionPolicy` integration;
- PKNCA/NONMEM integration;
- `.experimentspec` integration;
- `core.scenarios` integration;
- PyFMI support;
- direct edits under `CybSim/`.

#### 10. Validation Strategy for Future Implementation

Future prototypes should validate with fake tests before optional real runtime
smoke.

Recommended fake tests:

- safe simulation-option allowlist and provenance tests;
- rejection tests for unsupported arbitrary backend options;
- parameter/start override mapping tests;
- OM case-to-request mapping tests;
- sequential batch deterministic ordering tests;
- partial-failure and fail-fast tests;
- cleanup diagnostics tests;
- result-file naming and collision-avoidance tests;
- caller-owned versus runtime-owned working-directory tests;
- import-safety tests without OMPython/FMPy installed;
- no PyFMI reference checks.

Recommended optional marked real-OM smoke:

- simple MSL scalar simulation with one requested variable;
- optional CybSim `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`
  simulation if OpenModelica, OMPython, `CybSim/package.mo`, the class, and
  `central.c[lvchems.MD]` are available;
- explicit skip behavior for runtime absence, class absence, simulation
  failure, requested-variable failure, timeout, parser unavailability, and
  Windows result-file cleanup locks.

Normal CI should not require real OpenModelica.

#### 11. Phase 30A Prototype Implementation Note

Phase 30A implemented the conservative direct OM sequential options/case/batch
prototype described by this design in `core.models_mo.om_external_runner`.

Implemented contracts:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`.

Implemented behavior:

- direct OM cases remain Modelica-class oriented and do not reuse the
  FMU-shaped `ExternalCaseSpec`;
- each case maps explicitly to `OMSimulationRequest`;
- requested `OMVariableRequest` fields, aliases, roles, required flags, units,
  descriptions, and provenance are preserved through the request;
- scalar parameter overrides and start-value overrides are passed through the
  existing `OMSimulationRequest` path;
- overlapping parameter/start override names are rejected by the existing OM
  request validation;
- a small safe `backend_options` allowlist is supported:
  `load_cybsim`, `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported options, including solver/tolerance shortcuts, timeout options,
  input trajectories, external input tables, and parallel execution switches,
  are rejected explicitly;
- batch execution is sequential only (`max_workers=1`);
- batch execution preserves case order, supports `fail_fast=True/False`,
  collects partial successful `ExternalSimulationOutcome` values, and records
  failed cases with structured diagnostics;
- optional caller-owned batch working-directory roots produce deterministic
  per-case subdirectories such as `0001_case_id`;
- each case receives a deterministic result-file stem, or a caller-supplied
  stem when provided;
- caller-owned directories are preserved;
- runtime-owned temporary cleanup remains delegated to `om_runtime`;
- cleanup warnings from the underlying runtime, including Windows
  `PermissionError` / `WinError 32`-style failures, are propagated as
  diagnostics without turning successful outcomes into failed cases.

Phase 30A tests are fake-first in `tests/test_om_external_runner.py`; normal CI
does not require OpenModelica, OMPython, CybSim resources, FMU execution,
notebook execution, R/PKNCA, NONMEM, or PyFMI.

Still deferred after Phase 30A:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OpenModelica sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- broader external orchestration/export hardening;
- optional marked real-OM smoke.

Mandatory roadmap decision after Phase 30A:

Recommendation A: Continue to Phase 31 — Book Documentation Integration.

Recommended next phase: Phase 31 — Book Documentation Integration.

#### 12. External Layer vNext Phase 3/4 Parallel-Safety Note

External Layer vNext Phase 3 refines the parallel-safety section of this
document in:

```text
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
```

Phase 3 keeps Direct OM sequential as the stable supported policy and rejects
thread-based or shared-session real OpenModelica parallelism. Any future Phase
4 prototype must be process-isolated, fake-first, and explicit about per-case
working directories, result prefixes, runtime-active table files, W2 wrapper
metadata, timeout boundaries, and best-effort Windows cleanup diagnostics.

Phase 4 implements only the fake-first hardening subset: stable execution
remains `max_workers=1`, `parallel_mode="process_isolated_prototype"` is
validation-only, shared real OM backend/session objects are rejected in that
mode, and duplicate working-directory/result-prefix/table-ownership
diagnostics are covered in sandbox tests. Phase 4 still does not execute real
OpenModelica in parallel.

No runtime parallel execution, `.experimentspec` syntax, generated wrappers,
PyFMI support, FMU input trajectories, R/PKNCA execution, NONMEM execution, or
internal scenario input compilation is added by the Phase 3/4 path.


## Source 5: PyxCybSim Direct OpenModelica Input Trajectory Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_input_trajectory_design.md`

### PyxCybSim Direct OpenModelica Input Trajectory Design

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

#### Phase 3 Parallel-Safety Design Update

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

#### Phase 2C CombiTimeTable Wrapper Smoke Update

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
experiments/generated_outputs/direct_om/direct_om_combitimetable_wrapper_demo/combitimetable_wrapper_y.png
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

#### Phase 2R Scalar Override Hardening Update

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
experiments/generated_outputs/direct_om/direct_om_bicmpk_dose_override_demo/central_MD_dose_override.png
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

#### Phase 2B Real Wrapper Prototype Update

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

#### Phase 2A Real Wrapper Design Update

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

#### Phase 2 Prototype Update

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

#### 1. Current Direct OM Baseline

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

#### 2. Problem Statement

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

#### 3. Candidate Input Mechanisms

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

#### 4. Minimal Supported Trajectory Class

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

#### 5. Model Requirements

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

#### 6. File and Working-Directory Policy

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

#### 7. Units and Time Policy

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

#### 8. Batch Interaction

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

#### 9. Validation and Diagnostics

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

#### 10. Prototype Recommendation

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

#### 11. Relationship with Future .experimentspec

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

#### 12. Non-Goals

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

#### 13. Phase 1 Decision

Proceed to a fake-first Phase 2 prototype with scalar, explicit, table-backed
direct OM input trajectories, keeping implementation under `core.models_mo`
and preserving the external execution boundary.


## Source 6: PyxCybSim Direct OpenModelica Metadata and Result Extraction Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`

### PyxCybSim Direct OpenModelica Metadata and Result Extraction Design

Phase 22G design note.

This document designs the next direct OpenModelica metadata and result
extraction layer. It does not implement metadata queries, result-file parsing,
simulation option expansion, input trajectories, direct OM batch execution, or
any production runtime behavior.

The architectural rule remains:

```text
External execution remains external.
```

Direct OpenModelica execution stays under `core.models_mo` and remains separate
from `core.scenarios`, scenario datasets, `run_cases`, `run_plan`, `run_study`,
`StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, and
`.experimentspec` execution.

#### Current Direct OM Runtime Contract

Phase 22E introduced `core.models_mo.om_runtime`; Phase 22F made it the primary
direct OM tutorial path.

Primary public path:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

Lower-level explicit path:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The current backend:

- uses `OMSessionController.send(...)` as the low-level OMPython/OpenModelica
  control primitive;
- optionally loads `CybSim/package.mo`;
- optionally checks `existClass(...)`;
- runs `simulate(...)`;
- extracts requested trajectories with repeated `val(variable, time)` calls;
- records the returned result file path when OpenModelica reports one;
- returns direct OM outcomes that can be consumed by
  `external_dataset_bridge`, `external_timeseries_metrics`, and
  `external_exports`.

The current runtime capability declaration has `supports_val_extraction=True`
and `supports_result_file_extraction=False`.

#### Current Extraction Limitations

The current extraction layer is intentionally conservative:

- variable values are extracted with `val(...)`, not by parsing result files;
- OpenModelica unit, display unit, quantity, causality, variability, and
  description metadata are not queried;
- result-file format is not normalized beyond the returned file path;
- time unit metadata is request/fallback based, not OpenModelica-derived;
- temporary working-directory cleanup can fail on Windows when OpenModelica
  still holds the result file;
- no direct OM batch execution or parallel working-directory policy exists.

Phase 22F observed this real CybSim smoke failure after simulating
`CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`:

```text
PermissionError [WinError 32] ... biCmpPK_res.mat
```

A Phase 22G exploratory probe on a simple Modelica Standard Library model
confirmed the same lifecycle class: simulation and `val(y, 0.05)` succeeded,
but recursive deletion of the temporary directory failed while
`Modelica.Blocks.Sources.Sine_res.mat` was still locked. That makes result-file
lifecycle and delayed/best-effort cleanup part of the metadata/result
extraction design, not a cosmetic cleanup concern.

#### Metadata Requirements

For each requested direct OM variable, future metadata extraction should try to
preserve the following fields when available:

- Modelica variable name, exactly as requested for OpenModelica extraction;
- PyxCybSim alias, if supplied by `OMVariableRequest`;
- unit;
- display unit;
- quantity;
- description/comment;
- variability, if accessible;
- causality, if accessible;
- runtime role from the direct OM request contract;
- required flag;
- request-level metadata/provenance;
- source of each metadata field;
- extraction policy used for values;
- per-variable diagnostics when metadata is missing or conflicting.

For the run and result file, future metadata/provenance should preserve:

- model class name;
- backend name and OpenModelica version when available;
- simulation command or normalized simulation options;
- output grid semantics;
- time unit and `time_unit_source`;
- working directory path and ownership;
- result file path;
- result file format, such as `mat` or `csv`;
- result file path provenance, including whether OpenModelica returned it or
  PyxCybSim derived it;
- cleanup policy and cleanup status;
- cleanup diagnostics, especially Windows file-lock errors.

#### Unit-Source Policy

Units must never be inferred from variable names such as
`central.c[lvchems.MD]`.

Phase 22H should normalize toward this stable conceptual vocabulary:

| `unit_source` | Meaning |
| --- | --- |
| `request` | The unit was explicitly declared by `OMVariableRequest`. |
| `openmodelica_metadata` | The unit was obtained from a reliable OpenModelica metadata query. |
| `result_file_metadata` | The unit was obtained from parsed result-file metadata. |
| `modelica_si_fallback` | The unit is an explicit Modelica/SI default fallback selected by request policy. |
| `unknown` | No trusted unit is available. |

The current runtime uses `user`, `openmodelica`, `modelica_si_default`, and
`unknown`. Phase 22H must preserve backward compatibility if it changes public
values. A safe migration is to add normalized metadata fields while accepting or
mapping the existing values:

- existing `user` corresponds to conceptual `request`;
- existing `openmodelica` corresponds to conceptual
  `openmodelica_metadata`;
- existing `modelica_si_default` corresponds to conceptual
  `modelica_si_fallback`.

Recommended precedence for the unit used in the public outcome:

1. explicit request unit, because it is the user-declared downstream contract;
2. reliable OpenModelica metadata, if no request unit is supplied;
3. reliable result-file metadata, if no request or OpenModelica metadata is
   supplied;
4. explicit Modelica/SI fallback, only when requested by policy;
5. `None` with `unit_source="unknown"`.

If a request unit conflicts with discovered metadata, the runtime should not
silently override either value. It should keep the request unit as the outcome
contract, preserve discovered metadata separately, and emit a warning
diagnostic describing the conflict.

#### OpenModelica Metadata Feasibility

OpenModelica scripting provides many reflection-like commands, but Phase 22G
does not find a reliable production-ready path from an arbitrary flattened
simulation variable to complete unit/displayUnit/quantity metadata.

Observed limitations from code inspection and a small manual probe:

- existing repository code uses commands such as `existClass`, `checkModel`,
  `list`, `getClassNames`, `isModel`, `isPartial`, `buildModelFMU`, `cd`,
  `simulate`, and `val`;
- `getVersion()` is easy to query and should be useful provenance;
- class/component commands can be available but are sensitive to load state,
  inherited declarations, flattened variables, generated names, and array or
  indexed expressions;
- in the probe, simple commands such as `getComponents` did not yield usable
  metadata for `Modelica.Blocks.Sources.Sine.y`, and some plausible component
  annotation/modifier commands were unavailable or returned empty values;
- mapping `central.c[lvchems.MD]` back to a declaration is likely harder than a
  scalar top-level variable because it involves nested components and indexing.

Conclusion: OpenModelica metadata querying is feasible to investigate but
uncertain for robust Phase 22H behavior. Phase 22H should start with fake OM
responses and conservative optional real-OM smoke, not mandatory real metadata
tests.

#### Result-File Format Options

OpenModelica commonly writes MAT result files by default. CSV may be selectable
through simulation options, but changing output format is itself a simulation
option behavior and must be handled carefully.

Design comparison:

| Option | Strengths | Risks |
| --- | --- | --- |
| `val(...)` | Already implemented, no parser dependency, works with fake tests, preserves current API behavior. | Many calls for dense grids or many variables, limited metadata, depends on OpenModelica session/result state, weaker provenance. |
| MAT result parsing | Potentially faster bulk extraction and closer to canonical OM results. | Parser availability and format variants are uncertain; may need optional dependencies; Windows locks must be handled; metadata availability must be proven. |
| CSV result parsing | Easier to inspect and parse with stdlib/csv or pandas if already available. | Requires changing output format policy; may lose metadata; may not match default OM behavior; still has lifecycle/cleanup concerns. |
| Hybrid | Use result-file parsing when robust, fall back to `val(...)`. | More branches and diagnostics; must keep reproducibility and unit_source clear. |

#### `val(...)` Versus Result-File Parsing

For Phase 22H, `val(...)` should remain the primary/default extraction path.
Result-file parsing should be secondary and experimental unless a dependency-
safe, cross-platform parser wrapper is proven.

Reasons:

- `val(...)` is the current tested behavior;
- it does not add production dependencies;
- it keeps optional OpenModelica absence skip-friendly;
- it can preserve current `ExternalSimulationOutcome` behavior;
- result-file parsing still has unresolved parser, metadata, and Windows
  lifecycle questions.

Longer term, result-file parsing may become the primary value extraction path
for larger grids or many variables, but only after Phase 22H proves:

- parser reliability for the selected OpenModelica result formats;
- deterministic file provenance;
- closed-file behavior on Windows;
- exact fallback behavior when parsing fails;
- equivalent or better diagnostics than `val(...)`.

#### Result-File Lifecycle and Windows Lock Policy

Future code needs an explicit lifecycle policy for result files and working
directories.

Recommended policy:

- every run gets a unique result prefix or unique working directory unless the
  caller explicitly owns the directory and collision policy;
- the result file path returned by OpenModelica is preserved in provenance;
- result file format is detected from the response/options/path and recorded;
- runtime-created temporary directories are PyxCybSim-owned;
- caller-supplied working directories are caller-owned and must not be deleted
  by the runtime;
- cleanup failures must be diagnostics, not silent failures;
- successful simulation should not become a failed simulation solely because
  best-effort cleanup hit a Windows file lock;
- strict cleanup can be a future explicit option, but should not be the default;
- Windows `PermissionError [WinError 32]` should be recorded with the locked
  path, cleanup phase, and planned retention/delayed cleanup behavior;
- result-file parser code must close every file handle before cleanup;
- optional delayed cleanup or preserved artifacts should be book-friendly and
  reproducible through provenance.

Suggested design-only cleanup statuses:

- `not_attempted`;
- `success`;
- `preserved_caller_owned`;
- `preserved_for_provenance`;
- `failed_best_effort`;
- `failed_strict`.

Suggested design-only working-directory ownership values:

- `runtime_temporary`;
- `caller_supplied`;
- `test_fixture`;
- `unknown`.

The Phase 22F and Phase 22G Windows lock observations imply that Phase 22H
should prioritize cleanup diagnostics and non-strict behavior before any broad
result-file parser rollout.

#### Proposed Internal Module and API Boundaries

Keep the public API small. `core.models_mo.om_runtime` should remain the public
entry point for direct OM requests, results, backend execution, and conversion
to `ExternalSimulationOutcome`.

Recommended future internals:

- `core.models_mo._om_metadata`: private helpers for OpenModelica metadata
  command construction, response normalization, source tagging, and conflict
  diagnostics;
- `core.models_mo._om_result_files`: private helpers for result-file path
  normalization, format detection, parser wrappers, lifecycle diagnostics, and
  cleanup policy;
- tests-only utilities: fake OM controller/session responses for metadata,
  result-file, and cleanup edge cases.

Do not put result-file parsing in `external_dataset_bridge`,
`external_timeseries_metrics`, or `external_exports`. Those layers should
continue to consume normalized `ExternalSimulationOutcome` objects and remain
independent of OpenModelica.

Do not hide direct OM execution inside `run_fmu_external(...)` or the FMU/FMPy
runtime. The direct OM and FMU paths remain parallel and explicit.

#### Proposed Diagnostics and Provenance Fields

Future diagnostics/provenance should be JSON-friendly and export-safe.

Recommended run-level provenance fields:

- `backend`;
- `openmodelica_version`;
- `model`;
- `simulate_command` or normalized command/options;
- `extraction_policy`;
- `metadata_policy`;
- `working_directory`;
- `working_directory_owner`;
- `result_prefix`;
- `result_file`;
- `result_file_format`;
- `result_file_source`;
- `cleanup_policy`;
- `cleanup_status`;
- `cleanup_error`;
- `temporary_working_directory`;
- `cybsim_package`;
- `load_cybsim`;
- `require_class_exists`.

Recommended variable-level metadata/provenance fields:

- `requested_name`;
- `alias`;
- `unit`;
- `unit_source`;
- `display_unit`;
- `quantity`;
- `description`;
- `variability`;
- `causality`;
- `role`;
- `required`;
- `metadata_source`;
- `metadata_status`;
- `metadata_query`;
- `metadata_conflicts`;
- `value_extraction_source`.

#### Proposed Fake-Test Strategy

Phase 22H should be driven primarily by fake OM responses.

Recommended tests:

- metadata query success with unit/displayUnit/quantity/comment;
- missing metadata produces `unit_source="unknown"` without failure for optional
  variables;
- required variable metadata missing does not imply required values are missing;
- request unit wins over discovered unit and emits a conflict warning;
- result-file path normalization preserves absolute paths and format;
- result-file parser unavailable falls back to `val(...)`;
- cleanup `PermissionError` becomes a warning diagnostic in non-strict cleanup;
- caller-owned working directories are not deleted;
- fake `getVersion()` provenance is preserved;
- downstream bridge/metrics behavior is unchanged.

No test should require real OpenModelica for the core Phase 22H behavior.

#### Optional Real-OM Smoke Strategy

Optional real-OM smoke tests may be marked and skipped unless OMPython,
OpenModelica, and any model resources are available. They should be used only to
observe integration behavior, not to define mandatory unit metadata correctness.

Recommended optional smoke variants:

- Modelica Standard Library scalar variable smoke for result-file path,
  `val(...)`, and cleanup diagnostics;
- real CybSim `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` smoke for
  `central.c[lvchems.MD]` only when `CybSim/package.mo` and the target class are
  available;
- explicit skip reasons for missing OMPython, missing OpenModelica, missing
  package, missing class, simulation failure, requested variable failure, parser
  unavailability, or cleanup lock.

The optional real CybSim smoke must keep the conservative unit policy:
`central.c[lvchems.MD]` has no inferred unit. If no reliable metadata is
available, use `unit=None` and `unit_source="unknown"` or an explicit
user-declared request unit.

#### Phase 22H Implementation Plan

Phase 22H should implement only the accepted subset of this design.

Safe first scope:

- normalize metadata/unit-source provenance without changing external layer
  boundaries;
- query OpenModelica version for run provenance if available;
- add private metadata normalization helpers backed by fake OM tests;
- add result-file path/format/provenance normalization;
- add cleanup diagnostics and non-strict Windows lock handling;
- preserve the current `val(...)` extraction path as default;
- add a parser wrapper only if it is robust without new production
  dependencies;
- preserve `unit_source` and metadata conflict diagnostics;
- add optional marked real-OM smoke that skips cleanly.

Phase 22H must not implement:

- richer simulation options;
- input trajectories or external inputs;
- direct OM batch execution;
- relationship to `ExternalBatchSpec`;
- `.experimentspec` execution;
- scenario runner integration;
- PyFMI/pyfmi support;
- PKNCA/NONMEM exports.

#### Phase 22I Deferrals

The following remain Phase 22I design topics:

- richer simulation options;
- input trajectories and external inputs;
- external input tables;
- direct OM batch execution;
- working directories per case;
- parallel execution safety;
- relationship with `ExternalBatchSpec`;
- reuse or non-reuse of `ExternalExecutionPolicy`;
- failure handling across multiple direct OM cases.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They must not be
prototyped before the Phase 22I design is accepted.

Phase 22I accepted this deferral boundary in
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It recommends continuing directly to Phase 23 while keeping direct OM
execution options, input trajectories, batch execution, per-case working
directories, and parallel execution as non-blocking implementation debt.

#### Phase 22H Implementation Note

Phase 22H implemented the conservative prototype described by this design.

Implemented:

- private `core.models_mo._om_metadata` scaffolding for normalized
  `unit_source` values, optional best-effort OpenModelica metadata queries,
  fake-testable metadata payloads, and non-fatal metadata diagnostics;
- private `core.models_mo._om_result_files` helpers for result-file path
  normalization, result-file format/source provenance, working-directory
  ownership, and best-effort cleanup diagnostics;
- backward-compatible unit-source input handling for legacy values such as
  `user`, `openmodelica`, and `modelica_si_default`, normalized in new
  results/provenance to `request`, `openmodelica_metadata`,
  `modelica_si_fallback`, or `unknown`;
- an optional `query_variable_metadata` flag on `OMSimulationRequest` and
  `run_om_external(...)`; it defaults to `False` and does not make metadata
  querying mandatory for successful simulation;
- preservation of request units over conflicting OpenModelica metadata, with a
  warning diagnostic;
- result-file provenance fields including `result_file_format`,
  `result_file_source`, `working_directory_owner`,
  `result_file_extraction_policy`, `cleanup_policy`, and `cleanup_status`;
- non-strict cleanup behavior for runtime-owned temporary directories, where
  `PermissionError [WinError 32]` cleanup failures become warning diagnostics
  instead of masking successful `val(...)` extraction;
- fake tests in `tests/test_om_runtime.py`.

Still secondary/deferred:

- MAT/CSV result-file parsing;
- making result-file parsing the primary extraction path;
- reliable OpenModelica metadata for arbitrary flattened variables;
- mandatory real OpenModelica tests;
- optional marked real-OM smoke beyond the guarded tutorial behavior.

The primary Phase 22H value extraction path remains repeated `val(...)`.

#### Explicit Non-Goals

Phase 22G did not add or change production runtime behavior. Phase 22H adds
only the conservative prototype described above.

Non-goals:

- mandatory runtime metadata querying;
- result-file parser implementation;
- richer simulation option implementation;
- input trajectory support;
- direct OM batch execution;
- hidden direct OM dispatch inside FMU helpers;
- internal `core.scenarios` execution objects;
- `.experimentspec` parser, IR, validation, or execution;
- PKNCA or NONMEM support;
- dose/event/regimen/CMT/EVID/AMT/RATE semantics;
- PyFMI/pyfmi support;
- changes under `CybSim/`;
- new production dependencies.


## Source 7: PyxCybSim Direct OpenModelica Parallel-Safety Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_parallel_safety_design.md`

### PyxCybSim Direct OpenModelica Parallel-Safety Design

Status: External Layer vNext Phase 3 design, Phase 4 fake-first prototype,
and Phase 11O optional real process-isolated Direct OM runtime path.

#### 1. Current Context And Assumptions

The stable direct OpenModelica external layer remains explicit and sequential:

```text
OMExternalCaseSpec
  -> om_external_case_to_request(...)
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

`run_om_external_batch(...)` preserves deterministic case order by default.
`OMExternalExecutionPolicy(max_workers=1, parallel_mode="sequential")` is the
stable default. Phase 11O adds an explicit optional
`parallel_mode="process_isolated"` path for real Direct OM runtime execution;
it does not make parallel execution automatic or default. Phase W2 also makes
explicit Modelica wrappers first-class Direct OM targets:

```text
OMExternalCaseSpec.wrapper_spec / wrapper_spec_id
  -> wrapper metadata/provenance
  -> OMSimulationRequest.model_class = simulated wrapper class
```

The proven runtime-active input trajectory path is still narrow:

```text
OMInputTrajectory
  -> modelica_text table file
  -> inputFileName / inputTableName parameter overrides
  -> CombiTimeTableSmoke.TableSignal
```

This design assumes that:

- OMPython session thread-safety is not proven;
- OpenModelica compiler/session state may be mutable and shared;
- `simulate(...)` writes result files and temporary compilation artifacts into
  the active OpenModelica working directory;
- Windows file locks can delay cleanup of result files;
- table files and wrapper package loading are runtime-active artifacts and
  must be isolated per case before concurrency is allowed.

#### 2. Target Capability

Define the safe boundary for Direct OM parallel execution.

Phase 11O implements the first guarded real path:

- `parallel_mode="sequential"` remains the stable default;
- `parallel_mode="process_isolated"` is explicit opt-in;
- each concurrent case runs in a separate worker process;
- each worker creates and owns its own Direct OM backend/session;
- thread-based and shared-session Direct OM parallelism remain rejected;
- process-mode results are returned in declared case order with structured
  per-case failures.

#### 3. Non-Goals

Phase 3 did not implement Direct OM parallel execution. Phase 11O still does
not implement:

- unrestricted `max_workers > 1` runtime behavior outside the explicit
  `parallel_mode="process_isolated"` contract;
- thread-based OpenModelica execution;
- shared-session concurrent OpenModelica commands;
- timeout or cancellation mechanics;
- generated Modelica wrappers;
- `.experimentspec` input-trajectory syntax;
- expression parsing, sampling, or lowering;
- FMU input trajectories or PyFMI support;
- R/PKNCA or NONMEM execution;
- internal scenario input compilation.

#### 4. Affected Layers And Files

Primary layer:

- external Direct OM execution under `core/models_mo/`.

Documentation authorities:

- `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`;
- `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`;
- `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`;
- `doc/pyxcybsim_external_layer_vnext_roadmap.md`;
- `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`;
- `doc/pyxcybsim_external_layer_documentation_index.md`;
- `MARKED_TESTS_MANIFEST.md`.

Future implementation files, if Phase 4 is accepted:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/_om_result_files.py
core/models_mo/om_session.py
tests/test_om_external_runner.py
tests/test_om_input_trajectories.py
tests/test_om_wrapper_registry.py
```

#### 5. Parallel-Safety Contract

##### 5.1 Supported Baseline

The supported Direct OM batch policy remains:

```text
max_workers = 1
execution_scope = direct_om_sequential_batch
```

Sequential behavior is not a fallback failure. It is the current supported
production policy.

##### 5.2 Thread Policy

Direct OM must not use thread-based parallelism for real OpenModelica
execution.

Reasons:

- OMPython session thread-safety is not established;
- concurrent `sendExpression(...)` calls could interleave;
- OpenModelica session state includes loaded classes, active directory,
  compiler state, and error strings;
- cleanup and result-file discovery depend on mutable session and filesystem
  state.

##### 5.3 Process Isolation Policy

Any future true parallel prototype must use process isolation:

- one worker process per concurrent case;
- one OpenModelica session per worker process;
- no shared `OMSessionController` across workers;
- no shared `OMDirectRuntimeBackend` across workers;
- no shared current OpenModelica working directory;
- no cross-process mutation of prepared input trajectory files.

Injected fake runners may be used for sandbox concurrency tests, but fake
parallelism must not imply real OpenModelica parallel support.

##### 5.4 Working Directory Policy

Every concurrently executable case must have a resolved per-case working
directory before the worker starts.

Required directory shape:

```text
<batch_working_directory_root>/
  0001_case_id/
  0002_case_id/
```

The per-case directory owns:

- generated `modelica_text` input trajectory table files;
- any case-local copied or generated artifact files, if a later phase allows
  them;
- OpenModelica result files such as `<result_prefix>_res.mat`;
- OpenModelica logs or captured command transcripts, if implemented;
- case-local cleanup diagnostics.

Caller-supplied per-case directories are allowed only when each case resolves
to a distinct absolute directory. A future Phase 4 prototype must reject
duplicate resolved directories.

##### 5.5 Result File Policy

Every case must have a deterministic unique result prefix within its working
directory:

```text
0001_case_id
0002_case_id
```

If a caller supplies `result_file_stem`, Phase 4 must validate uniqueness
within the resolved per-case directory. Duplicate stems are acceptable only
when the directories differ.

`_om_result_files.py` remains the authority for result-file normalization and
cleanup provenance. Phase 4 should not bypass it.

##### 5.6 Runtime-Active Table Artifact Policy

Input trajectory files are runtime-active when:

```text
input_trajectory_table_format = "modelica_text"
wrapper_spec.binding_kind = "explicit_table_file_wrapper"
```

For concurrency, each case must write its own table file under its own
working directory. Table paths passed through `inputFileName` must be absolute
or normalized paths with Windows-safe separators, as provided by the existing
parameter-override builder.

Shared caller-owned table files are out of scope for the first parallel
prototype. They need an explicit read-only ownership contract before use.

##### 5.7 Wrapper Binding Policy

Phase W2 wrapper binding remains mandatory for table-file trajectories.

Parallel execution must preserve:

- `wrapper_spec_id`;
- original model class;
- simulated wrapper class;
- wrapper source path;
- target input;
- file/table parameter names;
- table source type;
- interpolation/extrapolation;
- result mappings.

Wrapper source packages under `core/models_mo/wrappers/...` are read-only
source. They may be loaded by each worker session, but they must not be copied
or modified unless a later wrapper artifact policy explicitly allows it.

##### 5.8 Session And Package Loading Policy

Each real OpenModelica worker must:

- create its own OMPython/OpenModelica session;
- load Modelica Standard Library as needed;
- load CybSim only when requested;
- load explicit wrapper packages before simulating wrapper classes, if Phase 4
  adds explicit wrapper package loading to the runtime path;
- close or quit its session best-effort after completion.

Shared preload caches are out of scope for the first prototype.

##### 5.9 Timeout And Cancellation Policy

Phase 3 does not implement timeout enforcement. Phase 4 may add a design-local
prototype only if it uses process boundaries:

- worker process timeout can terminate the worker process;
- timeout diagnostics must preserve case id, worker id, model class, wrapper
  metadata, working directory, and any partial logs;
- timeout cleanup is best-effort and must not delete caller-owned directories.

Thread cancellation is out of scope.

##### 5.10 Cleanup Policy

Cleanup remains best-effort:

- caller-owned directories are preserved;
- runtime-owned temporary directories may be deleted after successful result
  extraction;
- Windows lock failures remain warnings with preserved paths;
- cleanup failure must not convert a successful simulation into a failed case;
- cleanup diagnostics must include owner, attempted status, result file, and
  Windows lock classification when available.

#### 6. Diagnostics Contract

Future parallel diagnostics must distinguish:

- unsupported `max_workers > 1` when parallel execution is disabled;
- duplicate case ids;
- duplicate resolved working directories;
- duplicate result stems inside one directory;
- input trajectory table write failures;
- wrapper binding failures;
- wrapper package load failures;
- OpenModelica session creation failures;
- class existence failures;
- simulation failures;
- output extraction failures;
- timeout/cancellation failures;
- result-file discovery failures;
- cleanup warnings and cleanup failures.

Every diagnostic should include:

- case id and case index;
- batch id when present;
- execution mode: sequential, fake-parallel, or process-isolated;
- worker id or process id when available;
- model class actually simulated;
- original model class and wrapper class when a wrapper is involved;
- working directory and result prefix;
- generated input table paths and table names when present;
- preserved OpenModelica command text or normalized request fields.

#### 7. Fake-Test Strategy For Phase 4

Phase 4 should stay fake-first. Sandbox tests should not require
OpenModelica.

Required fake tests:

- `max_workers=1` retains existing sequential behavior;
- unsupported parallel mode remains rejected when not explicitly enabled;
- accepted experimental process-parallel policy requires per-case working
  directories;
- duplicate resolved working directories are rejected;
- result prefixes are unique within each resolved directory;
- modelica_text table files are written under per-case directories;
- wrapper-bound requests preserve W2 metadata/provenance;
- fake worker results preserve declared case order when requested;
- failure isolation works when one fake worker fails;
- fail-fast semantics are deterministic;
- cleanup warnings remain non-fatal;
- no shared backend/session object is passed into worker processes;
- diagnostics include case id, worker mode, directory, result prefix, and
  wrapper metadata where applicable.

#### 8. Optional Real-OM Smoke Strategy

Real OpenModelica parallel smoke must be optional and marked `modelica` and
`integration`.

Phase 11O implements the first real smoke:

- use the tiny `CombiTimeTableSmoke.TableSignal` wrapper;
- run two short cases in isolated worker processes;
- use separate per-case working directories and generated `modelica_text`
  tables;
- verify each case produces output and output changes according to its table;
- preserve logs and result-file provenance;
- skip clearly when OMPython/OpenModelica is unavailable.

Do not use CybSim `biCmpPK` as the first parallel smoke. It is useful scalar
override coverage but slower, model-specific, and not a table-consumption
parallel-safety proof.

#### 9. Relationship To Expression Inputs

Expression inputs remain deferred.

Phase 3 matters for expression-input work because W3/X6 will eventually
materialize expression-generated tables and bind them to explicit wrappers. If
those cases run in batches, every expression table artifact must be isolated
under the same per-case directory and provenance rules defined here.

No `VERSION: 1.2`, `EXTERNAL_INPUT_TRAJECTORIES`, `EXTERNAL_INPUTS`, or
`DYNAMIC_INPUT` syntax is added in Phase 3.

#### 10. Risks And Mitigations

| Risk | Mitigation |
| --- | --- |
| Shared OpenModelica state corrupts concurrent runs | Use process-isolated sessions only; reject thread/shared-session parallelism. |
| Result files collide | Require per-case directories and unique result prefixes. |
| Generated table files collide or are overwritten | Write one table per case under the case working directory; reject duplicate path resolution. |
| Windows file locks break cleanup | Preserve caller-owned directories and report best-effort cleanup warnings. |
| Fake tests overclaim real OM safety | Classify fake parallel tests as request/artifact isolation only; keep real smoke optional and marked. |
| Wrapper metadata is lost in worker boundaries | Serialize wrapper metadata into request provenance before dispatch. |
| Future expression input work bypasses wrapper checks | Keep W2 wrapper binding mandatory for table-file trajectories. |

#### 11. Recommended Phase 4 Scope

Recommended next phase:

```text
External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype
```

Phase 4 should implement only the conservative prototype accepted here:

- fake-first process-isolation contract tests;
- no thread-based real OpenModelica execution;
- no shared session parallelism;
- no public claim that real OpenModelica parallel execution is supported unless
  an optional marked real smoke passes;
- preserve sequential execution as the stable default;
- keep `.experimentspec` and expression-input parser work deferred.

Acceptance criteria for Phase 4:

- existing sequential batch behavior remains unchanged for `max_workers=1`;
- any experimental parallel mode is explicit and process-isolated;
- per-case directories, result prefixes, table artifacts, wrapper provenance,
  and cleanup diagnostics are validated in sandbox fake tests;
- optional real OpenModelica smoke passes or skips cleanly;
- no internal scenario input compilation, PyFMI, FMU trajectories, R/PKNCA,
  NONMEM, generated wrappers, or `.experimentspec` syntax is added.

#### 12. Phase 4 Prototype Result

Phase 4 implemented the conservative fake-first subset:

- `OMExternalExecutionPolicy.parallel_mode` keeps `sequential` as the stable
  default;
- `parallel_mode="process_isolated_prototype"` is opt-in and validation-only;
- `max_workers > 1` remains rejected for stable sequential execution;
- process-isolated prototype dispatch raises before OpenModelica is run;
- injected shared `OMDirectRuntimeBackend` objects are rejected in prototype
  mode;
- `validate_om_external_parallel_safety(...)` reports duplicate resolved
  working directories, duplicate result prefixes inside one working directory,
  and input-trajectory cases without deterministic table ownership;
- normal sandbox tests use fake runners only;
- no thread-based, shared-session, or real process-parallel OpenModelica
  execution is implemented or claimed.

Recommended next phase:

```text
External Layer vNext Phase X1 - External Expression Inputs Design Contract
```

Rationale: the Direct OM wrapper/table and artifact-isolation contracts are now
clear enough for a design-only expression-input contract. Parser/runtime work
should still wait until X1 records the VERSION: 1.2 source, validation,
lowering, wrapper-binding, diagnostics, provenance, and testing contracts.

#### 13. Phase 11O Runtime Result

Phase 11O implements the optional real process-isolated runtime path:

- `OMExternalExecutionPolicy.parallel_mode` now accepts
  `process_isolated` in addition to the stable `sequential` default and the
  historical validation-only `process_isolated_prototype`;
- sequential batches still reject `max_workers > 1` and keep their existing
  execution scope/provenance;
- process-isolated batches reject `runner=` and shared
  `OMDirectRuntimeBackend` objects because those are in-process/shared-session
  hooks;
- process-isolated batches use `ProcessPoolExecutor`, request payload
  serialization, one backend/session per worker process, deterministic
  declared-case output ordering, and structured partial failures;
- process-mode provenance records `process_worker_mode`,
  `real_parallel_openmodelica_execution`, `worker_pid`,
  `request_provenance`, and explicit `thread_parallel_execution=False` and
  `shared_om_session_parallel_execution=False`;
- sandbox tests use a picklable process-runner hook to prove process-boundary
  ordering and partial failures without requiring OpenModelica;
- `tests/test_om_external_runner_process_isolated_real_smoke.py` is optional,
  marked `integration` and `modelica`, preflighted, and proves the tiny
  `CombiTimeTableSmoke.TableSignal` wrapper path with per-case table files and
  separate worker-owned Direct OM sessions when OpenModelica/OMPython are
  available.

Phase 11O does not add `.experimentspec` syntax, does not make OpenModelica
mandatory for sandbox validation, does not change FMU/R/PKNCA/NONMEM behavior,
and does not make Direct OM parallel execution the default.

Recommended next phase:

```text
External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge Design
```


## Source 8: PyxCybSim Direct OpenModelica Real Input Wrapper Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`

### PyxCybSim Direct OpenModelica Real Input Wrapper Design

Status: External Layer vNext Phase 2A design with Phase 2B prototype,
Phase 2R/2C hardening updates, Phase W0 wrapper/table contract audit, and
Phase W1/W2 wrapper registry and first-class Direct OM binding, Phase W4
deterministic generated-wrapper artifacts, Phase X8 optional analytic wrapper
generation, Phase X9 fake-first analytic wrapper equivalence review, Phase X10
guarded analytic wrapper runtime smoke, Phase X11 reviewed analytic wrapper
binding contract, Phase X12 guarded reviewed binding runtime smoke, Phase W5
tutorial/book-ready wrapper example consolidation, Phase W6 optional
`.experimentspec` integration gate, Phase W7 optional `.experimentspec`
table-first runtime smoke, plus Phase 3
parallel-safety design and Phase 4 fake-first parallel-safety prototype.
Phase 2B implements the fake-tested table-file/parameter bridge pieces but
does not claim real OpenModelica solver consumption without an explicit
wrapper model. Phase 2C adds that guarded real backend smoke for a tiny generic
`CombiTimeTable` wrapper. Phase 2R adds a guarded real direct OM scalar
override smoke for CybSim `biCmpPK`; it remains separate from trajectory
consumption.

#### Phase W0 Wrapper/Table Contract Audit Result

Phase W0 resolves the current Direct OM dynamic-input boundary before parser or
runtime work:

1. Scalar parameter/start override path.

   PyxCybSim simulates the original `modelica_class` and passes
   `OMSimulationRequest.parameter_overrides` and `start_value_overrides` through
   OpenModelica `simflags="-override ..."`. This is valid only for quantities
   OpenModelica can actually override. It is not a dynamic input trajectory
   path.

2. Explicit Modelica wrapper/table path.

   PyxCybSim simulates a wrapper class, not the original model class. The
   current proven wrapper is `CombiTimeTableSmoke.TableSignal`, loaded from
   `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`. The generated
   `modelica_text` table path and table name are passed to wrapper String
   parameters `inputFileName` and `inputTableName`.

3. Table preparation path.

   `core.models_mo.om_input_trajectories` prepares deterministic CSV or
   Modelica text artifacts and can build wrapper parameter overrides. It does
   not generate arbitrary Modelica wrapper classes, infer connectors, or prove
   that an arbitrary model consumed the table.

4. Unsupported dynamic/expression input path.

   If no safe scalar override, explicit wrapper, connector, or future wrapper
   registry entry exists, the request must fail with clear diagnostics. It must
   not fall back to `parameter_overrides`, raw Modelica fragments, hidden source
   rewriting, or internal scenario input compilation.

The `biCmpPK` investigation is the concrete scalar-override boundary example.
An attempted `desk.Dose.miV` override was rejected by OpenModelica because that
name is an input/equation-side value, not an overridable parameter of the
original class. The corrected scalar smoke keeps `desk.Dose.miV` as documented
context and applies the effective override to `desk.Dose.m`.

##### Decisions Resolved For Future Expression Inputs

These W0 decisions should be treated as the starting contract for W1 and for
the later X1/W6 `.experimentspec` design:

- Canonical external section name: `EXTERNAL_INPUT_TRAJECTORIES`.
  `EXTERNAL_INPUTS` remains reserved as a possible broader alias but should not
  be implemented first.
- Sampling policy: the first version requires an explicit
  `sample = simulation_grid` declaration and writes samples on the simulation
  grid. Refined or separate input grids are deferred.
- Interpolation policy: the first runtime path is piecewise constant,
  matching the current `CombiTimeTable` wrapper's `ConstantSegments` setting.
  Linear interpolation is reserved but rejected until the wrapper and writer
  contracts support it explicitly.
- Time-unit policy: Direct OM table files write numeric time in simulation
  seconds after any declared unit conversion. Provenance must retain the source
  time unit and conversion policy.
- Expression symbol policy: the first expression subset depends only on
  `time`, `pi`, numeric literals, units, and approved pure math functions.
  Case parameters, covariates, Python functions, and raw Modelica expressions
  are deferred.
- Multi-input policy: one table file per driven scalar input for the first
  implementation. Multi-column shared tables are deferred.
- Discontinuity policy: helpers such as `ifelse`, `heaviside`, and
  `pulse_train` are deferred until event/discontinuity semantics are designed.
- Wrapper registry policy: W1 should introduce an internal module,
  `core.models_mo.om_wrapper_registry`, with inert data objects first. It
  should not be treated as public API until a later stabilization phase.
- Scalar override proof policy: fake tests can prove request construction, but
  the first reliable proof that a scalar target is overridable remains
  OpenModelica runtime acceptance and preserved logs. Metadata probing can be a
  later hardening feature.
- Generated wrapper policy: W4 adds opt-in generated wrapper artifacts under a
  caller-supplied controlled output root with a manifest/checksum. Generated
  wrappers are review artifacts only until a later explicit binding/runtime
  phase registers and exercises them; they are not hidden temp-only source and
  are not committed repository source unless explicitly promoted.
- Analytic generated wrapper policy: X8 adds opt-in analytic wrapper artifacts
  rendered from trusted inert expression ASTs, with explicit unit normalization
  and time-conversion metadata. These artifacts are still review artifacts:
  X9 can produce fake-first analytic-vs-table review reports for approved
  smooth cases, X10 can produce optional guarded runtime-smoke evidence for one
  reviewed artifact, and X11 can prepare explicit reviewed Direct OM
  case/request metadata. These artifacts, reports, smoke results, and reviewed
  bindings still do not register themselves, bind `.experimentspec`
  declarations, or authorize automatic production execution.
- Model-specific wrapper policy: each wrapper spec must record target
  `modelica_class`, wrapper class, source path/version, expected connector or
  input contract, wrapper parameters, table semantics, result mappings, and
  smoke-test status.

#### Phase W4 Deterministic Wrapper Generation Result

Phase W4 adds:

```text
core/models_mo/wrapper_generation.py
tests/test_om_wrapper_generation.py
```

The W4 helper renders one approved `CombiTimeTable`-style wrapper package from
structured data, writes `package.mo` plus `package.manifest.json` only below a
caller-supplied output root, and records generator version, source-spec
metadata, generated files, checksum, and generated-wrapper flags.

W4 intentionally does not:

- translate analytic expressions to Modelica;
- register generated wrappers in `om_wrapper_registry`;
- bind generated wrappers to Direct OM cases automatically;
- execute OpenModelica;
- modify CybSim or user Modelica packages.

#### Phase X8 Analytic Wrapper Generation Result

Phase X8 adds:

```text
core/models_mo/expression_wrapper_generation.py
tests/test_om_expression_wrapper_generation.py
```

The X8 helper accepts trusted inert expression AST data, explicit unit
normalization factors, and explicit source-to-Modelica time conversion
metadata. It renders only a narrow Modelica expression subset into a generated
wrapper package and writes the package through the W4 controlled artifact
policy.

X8 intentionally does not:

- parse raw expression strings in the generator;
- accept raw Modelica fragments or Python callables;
- support discontinuity helpers as analytic wrappers;
- register or bind generated wrappers automatically;
- execute OpenModelica;
- modify CybSim or user Modelica packages.

#### Phase X9 Analytic Wrapper Equivalence Review Result

Phase X9 adds:

```text
core/models_mo/expression_wrapper_equivalence.py
tests/test_om_expression_wrapper_equivalence.py
```

The X9 helper compares an X8 analytic wrapper generation spec against the X5
trusted expression evaluator on explicit deterministic sample grids. It records
source expression metadata, rendered expression metadata, time conversion,
unit-normalization factors, output units, sample bounds/count, tolerances,
table/evaluator values, analytic-normalization values, max absolute/relative
differences, pass/fail status, and validation-only provenance.

X9 intentionally does not:

- parse raw expression strings or raw Modelica source;
- write generated wrapper artifacts;
- register or bind generated wrappers automatically;
- execute OpenModelica;
- change X5 table materialization, X6 binding, or `.experimentspec` runtime
  rejection;
- claim equivalence for discontinuous, eventful, ZOH, or unit-ambiguous
  expressions.

#### Phase X10 Guarded Analytic Wrapper Runtime Smoke Result

Phase X10 adds:

```text
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py
tests/test_om_expression_wrapper_real_smoke.py
```

The X10 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, and then
uses the existing Direct OM runtime helpers to load and simulate
`GeneratedExpressionWrappers.AnalyticSignal` only when OpenModelica/OMPython
resources are available. Runtime output for `y` is compared against the X9
deterministic table-materialization samples, with runtime tolerances,
max absolute/relative differences, artifact paths, manifest/checksum
provenance, result-file provenance, diagnostics, and OpenModelica version
recorded in `x10_runtime_smoke_report.json`.

X10 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 binding, Direct OM sequential execution,
  or `.experimentspec` runtime rejection for expression inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

#### Phase X11 Reviewed Analytic Wrapper Binding Contract Result

Phase X11 adds:

```text
core/models_mo/expression_wrapper_binding.py
tests/test_om_expression_wrapper_binding.py
```

The X11 helper validates a caller-owned reviewed analytic wrapper bundle before
preparing Direct OM metadata. The bundle must include X8 generated artifact
metadata, a passing X9 equivalence-review report, and may include X10
runtime-smoke evidence. X11 checks wrapper class, output variable, source and
Modelica time units, output unit, unit-normalization factors, manifest/checksum
paths, generated-source flags, X9 validation-only flags, and optional X10
pass/skip consistency. When valid, it prepares an `OMExternalCaseSpec` and
`OMSimulationRequest` that load the generated wrapper package explicitly and
carry the full reviewed-binding provenance in metadata.

X11 intentionally does not:

- execute OpenModelica;
- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs.

#### Phase X12 Guarded Reviewed Binding Runtime Smoke Result

Phase X12 adds:

```text
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py
tests/test_om_expression_wrapper_binding_real_smoke.py
```

The X12 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, prepares
an X11 reviewed analytic wrapper binding, and optionally simulates the
resulting X11-prepared `OMSimulationRequest` when OpenModelica/OMPython
resources are available. Runtime output for `y` is compared against the X9
deterministic table-materialization samples, with runtime tolerances,
pass/fail/skip status, X8 artifact provenance, X9 review metadata, X11 binding
metadata, result-file provenance, diagnostics, and OpenModelica version
recorded in `x12_reviewed_binding_runtime_smoke_report.json`.

X12 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- make X11 reviewed bindings sufficient authorization for automatic
  production execution.

#### Phase W5 Tutorial And Book-Ready Wrapper Examples Result

Phase W5 updates tutorial-facing output fields and book-oriented
documentation so readers can distinguish the implemented paths without reading
the full test suite:

| Path | Example | Runtime meaning |
|---|---|---|
| Scalar override | `direct_om_bicmpk_dose_override_demo.py` | Simulates the original class and changes scalar parameters only. |
| Explicit wrapper/table input | `direct_om_combitimetable_wrapper_demo.py` | Simulates an explicit wrapper class and binds table-file parameters. |
| Table-first expression input | `external_expression_input_trajectory_wrapper_demo.py` | Materializes expression-input tables, prepares explicit wrapper binding, after W6 exercises `run_external_experiment_spec(...)` through the fake-first X5/X6 gate with explicit artifact ownership, and after W7 optionally records real OpenModelica evidence for that same W6 path. |
| Generated analytic wrapper | `direct_om_analytic_expression_wrapper_demo.py` | Writes X8/X9 artifacts and optional X10 runtime evidence for one smooth reviewed path. |
| Reviewed analytic wrapper binding | `direct_om_reviewed_expression_wrapper_binding_demo.py` | Prepares X11 binding and optional X12 runtime evidence for one reviewed request. |

The examples now print stable fields such as `TUTORIAL_PATH`,
`ORIGINAL_MODELICA_CLASS`, `SIMULATED_MODELICA_CLASS`, wrapper or generated
package path, output variable, report path where relevant, and
`RUNTIME_EVIDENCE_STATUS`. W5 intentionally does not add backend semantics or
register generated wrappers. W6 adds only the narrow fake-first
`.experimentspec` table-first integration gate, and W7 adds only optional
real-runtime evidence for that same gate; generated analytic wrappers remain
separate and unregistered.

#### Phase W6 `.experimentspec` Table-First Integration Result

Phase W6 updates `run_external_experiment_spec(...)` so a validated/lowered
`VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES` spec can execute through the
existing X5/X6 materialize-then-bind path when the caller supplies
`external_input_output_dir` or the spec declares `EXTERNAL_RUNTIME
working_directory`. The branch writes caller/runtime-owned `modelica_text`
tables, binds them to `CombiTimeTableSmoke.TableSignal`, and invokes the
existing Direct OM runner abstraction or an injected fake runner.

W6 does not change parser grammar, add `EXTERNAL_INPUTS`, enable external
`DYNAMIC_INPUT`, register generated wrappers, make analytic wrappers the
default path, or require OpenModelica in sandbox validation.

#### Phase W7 `.experimentspec` Table-First Runtime Smoke Result

Phase W7 adds a guarded, skip-friendly runtime-smoke mode to
`external_expression_input_trajectory_wrapper_demo.py`. The smoke uses
`CombiTimeTableSmoke.TableSignal`, calls `run_external_experiment_spec(...)`
with an explicit `external_input_output_dir`, and therefore still executes only
through W6, X5 table materialization, and X6 explicit wrapper binding. It
compares real Direct OM `y` output against the deterministic
piecewise-constant runtime values derived from the X5 `modelica_text` table
and records
`w7_experimentspec_table_first_runtime_smoke_report.json` with artifact paths,
wrapper metadata, table provenance, parameter overrides, diagnostics,
result-file provenance, raw sampled values, deterministic piecewise-constant
runtime expected values, runtime values, tolerances, and pass/fail/skip status.

W7 does not add mandatory OpenModelica validation, broaden `.experimentspec`
runtime semantics, register or bind generated analytic wrappers, or claim
general behavior for discontinuous, eventful, ZOH, solver-dependent,
unit-ambiguous, or arbitrary Modelica model inputs.

#### Phase W1 Wrapper Registry IR Result

Phase W1 adds an internal, inert registry module:

```text
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_registry.py
```

The registry is not exported from `core.models_mo` and is not yet a public API.
It defines frozen spec objects for:

- `scalar_parameter_override`, where Direct OM simulates the original
  `modelica_class`;
- `explicit_table_file_wrapper`, where Direct OM must simulate the wrapper
  class and record any original class separately;
- `unsupported`, where a target is documented with diagnostics and no runtime
  binding.

The built-in registry entry is:

```text
spec_id: combitimetable_smoke.table_signal
wrapper_class/simulated_modelica_class: CombiTimeTableSmoke.TableSignal
wrapper_source_path: core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
file_parameter_name: inputFileName
table_name_parameter_name: inputTableName
table_name: u_in
columns: (2,)
interpolation: piecewise_constant
extrapolation: hold
result mapping: y -> y
```

W1 remains inert: it does not execute OpenModelica, generate Modelica source,
rewrite models, add `.experimentspec` syntax, or call internal scenario input
compilation.

Recommended next phase after W1: External Layer vNext Phase W2 - Explicit
Wrappers As First-Class Direct OM Targets.

#### Phase W2 First-Class Direct OM Wrapper Target Result

Phase W2 uses the W1 registry/spec metadata during Direct OM case/request
preparation:

```text
OMExternalCaseSpec.wrapper_spec
OMExternalCaseSpec.wrapper_spec_id
```

The built-in `combitimetable_smoke.table_signal` registry entry can now be
referenced by case specs. For explicit table-file wrapper cases, Direct OM
request preparation:

- resolves the wrapper spec before table-file parameter overrides are merged;
- requires `modelica_text` input trajectories to have an explicit
  `explicit_table_file_wrapper` spec;
- rejects missing registry ids, unsupported specs, scalar-only specs,
  wrapper/case class mismatches, and wrapper parameter mismatches;
- uses the wrapper class as `OMSimulationRequest.model_class`;
- preserves the conceptual original class separately when one is present;
- records wrapper metadata/provenance including wrapper spec id, wrapper class,
  simulated class, source path, target input, table source type, file/table
  parameter names, columns, interpolation, extrapolation, and result mappings.

W2 remains fake-first. It does not generate wrappers, modify Modelica source,
add `.experimentspec` syntax, introduce expression parsing/lowering, run
OpenModelica in normal sandbox tests, or call internal scenario input
compilation.

Recommended next phase after W2: External Layer vNext Phase 3 - Direct OM
Parallel-Safety Design.

#### Phase 3 Parallel-Safety Design Result

Phase 3 adds:

```text
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
```

The design treats wrapper/table cases as runtime-active filesystem users.
Direct OM remains sequential as the stable supported policy. Thread-based or
shared-session real OpenModelica parallelism is rejected. A future Phase 4
prototype, if implemented, must use process-isolated workers, independent
OpenModelica sessions, per-case working directories, unique result prefixes,
per-case generated table files, W2 wrapper metadata propagation, and
best-effort cleanup diagnostics.

Phase 4 adds `OMExternalExecutionPolicy.parallel_mode` and a validation-only
`process_isolated_prototype` mode. The prototype preserves sequential Direct
OM as the stable runtime path, rejects shared real OM backend/session objects,
raises before real process-parallel dispatch, and fake-tests diagnostics for
duplicate working directories, duplicate result prefixes, and missing
deterministic table ownership.

Recommended next phase after Phase 4: External Layer vNext Phase X1 -
External Expression Inputs Design Contract.

#### Phase 2C CombiTimeTable Wrapper Smoke Result

Phase 2C adds:

```text
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Wrapper source now follows this repository policy:

```text
core/models_mo/wrappers/<model_or_demo_name>/
```

Generic smoke wrappers use a generic subfolder such as
`CombiTimeTableSmoke`. Model-specific wrappers, if ever approved, must use a
model-specific subfolder such as `core/models_mo/wrappers/biCmpPK/`. No wrapper
source is placed inside `CybSim/`, and this phase does not generate wrappers
for arbitrary user models.

The Phase 2C wrapper class is:

```text
CombiTimeTableSmoke.TableSignal
```

with:

```modelica
parameter String inputFileName = "";
parameter String inputTableName = "u_in";
Modelica.Blocks.Sources.CombiTimeTable table(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2});
output Real y;
equation
  y = table.y[1];
```

The demo builds two generated `modelica_text` tables and passes:

```text
inputFileName=<generated table path>
inputTableName=u_in
```

through `OMExternalCaseSpec` / `run_om_external_batch(...)`. The local
Phase 2C smoke result was:

```text
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

This proves real OpenModelica consumption of a generated direct OM input
trajectory table for the explicit generic wrapper path. It does not prove that
arbitrary OpenModelica or CybSim models consume prepared trajectory files.

#### Phase 2R Scalar Override Smoke Result

Phase 2R adds:

```text
experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
tests/test_direct_om_bicmpk_real_smoke.py
```

The script is a skip-friendly real-runtime demo. It uses the existing
`OMExternalCaseSpec` and `run_om_external_batch(...)` path to run the original
Modelica class:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
context input name:       desk.Dose.miV
effective override target: desk.Dose.m
central.c[chemicals.MD]
0..86400 s, 100 intervals
```

The failed investigation proved that `desk.Dose.miV` cannot be safely treated
as an OpenModelica `-override` target for the original class. The corrected
script uses:

```text
dose_5x75:  desk.Dose.m = 1.0
dose_10x75: desk.Dose.m = 0.5
```

which represents effective dose values 375 and 750 for this model's operation
block. Successful runs plot both `central_MD` curves under:

```text
experiments/generated_outputs/direct_om/direct_om_bicmpk_dose_override_demo/
```

This is deliberately classified as `real direct OM scalar override smoke`.
`desk.Dose.miV` is documented as the attempted input-side name, not as the
effective override. The demo does not rewrite CybSim source, does not generate
a wrapper for `biCmpPK`, does not use `dose_tables`, and does not silently
rename the requested output from `central.c[chemicals.MD]` to
`central.c[lvchems.MD]`. After Phase 2C, if the requested output is not
returned and `central.c[lvchems.MD]` is available, the demo plots
`central.c[lvchems.MD]` as the actual output with an explicit printed note
recording the name mismatch.

Therefore the Phase 2B table-file path remains:

```text
prepared table file + explicit wrapper parameter overrides + explicit wrapper
```

and Phase 2C proves that path for `CombiTimeTableSmoke.TableSignal`. It is
still not:

```text
hidden trajectory consumption by arbitrary Modelica models
```

#### Phase 2B Prototype Result

Implemented in Phase 2B:

- preserved the Phase 2 CSV audit/debug writer;
- added a Modelica-compatible text table writer selected with
  `table_format="modelica_text"`;
- added deterministic table names, `file_parameter_name`, and
  `table_name_parameter_name` binding metadata to `OMInputTrajectory`;
- added `build_om_input_trajectory_parameter_overrides(...)`;
- added `OMExternalCaseSpec.input_trajectory_table_format`;
- maps Modelica text table files into `OMSimulationRequest.parameter_overrides`
  using only explicit wrapper parameter names;
- records table path, table name, table format, interpolation/extrapolation
  intent, units, binding mode, and runtime-override readiness in provenance;
- keeps `.experimentspec`, FMU input trajectories, PyFMI, internal scenario
  input compilation, and direct OM parallel execution untouched.

The exact Modelica text table format implemented is:

```text
#1
double u_in(n,2)
t0 v0
t1 v1
...
```

For a three-point trajectory this becomes:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

The intended wrapper contract remains:

```modelica
parameter String inputFileName;
parameter String inputTableName = "u_in";
Modelica.Blocks.Sources.CombiTimeTable u(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2});
```

Phase 2B fake tests prove that the generated file path and table name reach
the direct OM request as `parameter_overrides`. They do not prove that a real
OpenModelica run consumed the file. Phase 2R adds a real-runtime scalar
override smoke, which confirms the direct OM override path when resources are
available, but it still does not consume a generated input-trajectory table.
Phase 2C closes that specific proof gap for
`CombiTimeTableSmoke.TableSignal`.

#### 1. Current Prepared-Only Trajectory State

Phase 2 implemented direct OM input trajectory preparation, not dynamic solver
input execution. Phase 2B extends that state with an explicit
wrapper-parameter bridge for Modelica text tables.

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

Current real runtime boundary after Phase 2B:

- `OMSimulationRequest` still has no dedicated `input_trajectories` execution
  field.
- `OMExternalCaseSpec` can opt into `modelica_text` table files and map those
  files into `parameter_overrides`.
- `_simulate_expression(...)` emits `simulate(...)` arguments for model class,
  time bounds, interval count, result prefix, and scalar `-override` values.
- `simulation_options` remains empty for direct OM case mapping and is rejected
  by the runtime if arbitrary values are supplied.

Therefore CSV files remain prepared artifacts only. Modelica text files are
runtime-override-ready only when a case opts into the wrapper binding path.
OpenModelica consumption still requires the wrapper model to declare and use
the supplied parameters.

#### 2. Required Modelica-Side Structure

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

#### 3. Candidate Mechanisms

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

#### 4. Minimal Safe Mechanism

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

#### 5. File Format Compatibility

Phase 2 CSV format:

```text
time,value
0,10
1,20
```

This is good for Python-side preparation and inspection, but it may not be the
best direct `CombiTimeTable` file format.

Phase 2B chose this approach:

Add a Modelica-compatible writer mode while preserving the Phase 2 CSV writer
for audit/debug use.

Implemented Modelica text table shape:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

Compatibility items still requiring real-backend validation:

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

#### 6. Runtime Mapping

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

The implemented `parameter_overrides` route is:

```text
OMExternalCaseSpec.input_trajectories
  -> write Modelica-compatible table file
  -> add parameter_overrides[inputFileName] = <path>
  -> add parameter_overrides[inputTableName] = <table name> when declared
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

#### 7. Validation Policy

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

#### 8. Test Strategy for Phase 2B

Fake tests:

- validate Modelica-specific table writer output;
- validate wrapper parameter mapping into `parameter_overrides`;
- validate absolute/relative path normalization and Windows path escaping;
- validate failure when the wrapper mapping is missing;
- validate that current CSV writer remains available or that provenance
  records the selected writer format;
- validate sequential batch per-case path uniqueness;
- validate no `.experimentspec` syntax is introduced.

Optional real-OM smoke for true table consumption:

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

CybSim-based scalar override smoke now exists as Phase 2R guarded tutorial
coverage. It is useful real-runtime evidence for scalar `-override` behavior,
but it must remain documented separately from dynamic table-file input
trajectory consumption.

#### 9. Interaction with Batch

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

#### 10. Relationship With FMU

This design is direct OpenModelica only.

The FMU runtime has not gained input trajectory support. The current
`FMUSimulationRequest.input_trajectories` field is conceptual; the FMPy runtime
rejects non-empty input trajectories with `NotImplementedError`.

Phase 2B does not change FMU/FMPy behavior.

#### 11. Relationship With `.experimentspec`

External `.experimentspec` input-trajectory syntax remains deferred.

Future syntax should bind only to stable external contracts after direct OM
real consumption is proven. It should not expose trajectory declarations while
the runtime can only prepare files.

When syntax is eventually added, it should distinguish:

- post-simulation `dose_tables` for PKNCA/NONMEM table-only exports;
- scalar parameter/start overrides;
- dynamic direct OM input trajectories consumed by an explicit wrapper.

#### 12. Non-Goals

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

#### 13. Recommended Phase 2B Scope

Recommendation: insert External Layer vNext Phase 2B - Direct OM Real Input
Wrapper Prototype before Phase 3.

Phase 2B implemented this minimal scope except the optional real
`CombiTimeTable` smoke, which Phase 2C later added:

- add a Modelica-compatible table writer or writer mode;
- keep the Phase 2 CSV writer stable for audit/debug use unless a migration is
  explicitly accepted;
- define a small wrapper binding contract for `table_file_parameter`;
- map trajectory file path and table name into `parameter_overrides`;
- add fake tests proving the generated `OMSimulationRequest` would pass the
  required wrapper parameters through `-override`;
- defer a tiny Modelica wrapper fixture for optional marked real
  `CombiTimeTable` smoke to a follow-up, now closed by Phase 2C;
- run no real OpenModelica in normal sandbox tests;
- add no direct OM parallel execution;
- add no `.experimentspec` expansion.

Recommended next phase after Phase W2: External Layer vNext Phase 3 - Direct OM Parallel-Safety Design.


## Source 9: PyxCybSim Direct OpenModelica Runtime Design

- Original path before consolidation: `doc/pyxcybsim_direct_openmodelica_runtime_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_direct_openmodelica_runtime_design.md`

### PyxCybSim Direct OpenModelica Runtime Design

Phase 22D audit and design note for a future direct OpenModelica execution
path in the external CybSim/OpenModelica/FMU layer.

#### Scope

This document designs a first-class direct OpenModelica runtime path under
`core.models_mo`. It does not implement the runtime. It does not add
`core.scenarios`, `.experimentspec`, `run_cases`, `run_study`, `StudyPlan`,
`SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, PyFMI, PKNCA/NONMEM,
notebook compatibility shims, or changes inside `CybSim/`.

The future direct OpenModelica path should be parallel to the current FMU path:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

It should not be hidden inside the FMU runner. The preferred future public
entry points are explicit:

```text
run_om_external(...)
run_om_external_case(...)
```

parallel to:

```text
run_fmu_external(...)
run_fmu_external_case(...)
```

#### Audit Findings

##### Current `OMSessionController`

`core.models_mo.om_session` already provides the right control-layer base for a
future direct runtime:

- import-safe package import with lazy `OMPython` import only when a real
  session is requested;
- injected session object support for pure tests;
- `OMCommandResult` and `OMDiagnostic` for structured command responses;
- `OMSessionConfig` with configured CybSim `package.mo` and FMU output root;
- `load_modelica_standard_library()`;
- `load_cybsim()`;
- `class_exists()`;
- `list_classes()` and `list_candidate_models()`;
- `export_fmu()` through `buildModelFMU`;
- `close()` for sessions exposing `close` or `quit`.

Phase 22C proved that direct simulation can be performed today as notebook-local
control commands:

```text
load CybSim package.mo
existClass(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK)
simulate(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK, ...)
val(time, ...)
val(central.c[lvchems.MD], ...)
```

This is enough for a tutorial demonstration, but it is not yet a robust runtime
contract. The missing pieces are request typing, output variable declarations,
result extraction, diagnostics, unit provenance, temporary-directory policy,
and conversion to `ExternalSimulationOutcome`.

##### Current FMU Path

The existing FMU path is stable and should not be generalized or broken:

```text
FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
```

The direct OM path should reuse the downstream external contracts only after it
has produced an `OMSimulationResult`. It should not call FMPy, parse FMU
metadata, or depend on FMU artifacts.

##### Downstream External Contracts

`ExternalSimulationOutcome` is already sufficient as the common normalized
outcome:

- `t`: finite non-decreasing time vector;
- `values`: mapping from PyxCybSim-facing variable names to aligned samples;
- `variables`: `ExternalVariableRef` records with external names, aliases,
  roles, units, descriptions, and provenance;
- `model`: `ExternalModelRef`;
- `backend_name`;
- diagnostics;
- provenance;
- success flag;
- optional spec/metadata.

Existing downstream modules consume this outcome without needing backend raw
objects:

- `external_dataset_bridge`;
- `external_timeseries_metrics`;
- `external_exports`.

Therefore the direct OM runtime should normalize into
`ExternalSimulationOutcome`, not into internal scenario result objects.

#### Proposed Contracts

The first implementation prototype should add a new module, likely:

```text
core/models_mo/om_runtime.py
```

or, if the team prefers a more explicit name:

```text
core/models_mo/openmodelica_runtime.py
```

Recommended contracts:

```text
OMVariableRequest
OMSimulationRequest
OMSimulationResult
OMSimulationDiagnostic
OMRuntimeCapabilities
OMRuntimeBackend
OMDirectRuntimeBackend
OMRuntimeError
```

These should be small frozen dataclasses or protocols, import-safe without
OMPython, and testable with fake `OMSessionController` or fake session objects.

##### `OMVariableRequest`

One requested OpenModelica variable, with no semantic inference from its name.

Recommended fields:

- `name`: exact OpenModelica variable expression, e.g.
  `central.c[lvchems.MD]`;
- `alias`: optional PyxCybSim-facing output name;
- `role`: external role such as `state`, `output`, `input`, `parameter`,
  `local`, or `unknown`;
- `unit`: optional user-declared output unit;
- `description`;
- `required`;
- `unit_source`: optional predeclared value, normally filled by the runtime;
- `metadata`: mapping;
- `provenance`: mapping.

Example:

```python
OMVariableRequest(
    name="central.c[lvchems.MD]",
    alias="central_concentration",
    unit="mol/m3",
)
```

##### `OMSimulationRequest`

One direct OpenModelica simulation request.

Recommended fields:

- `model_name`: exact Modelica class path;
- `start_time`;
- `stop_time`;
- `number_of_intervals` or `output_interval`;
- optional explicit `output_times`;
- `time_unit`;
- `variables`: tuple of `OMVariableRequest`;
- `parameter_overrides`: mapping;
- `start_value_overrides`: mapping;
- `simulation_options`: mapping for non-scientific OMC/simulation settings;
- `working_dir`: optional directory for generated result files;
- `cybsim_package`: optional `package.mo` override;
- `load_cybsim`: bool;
- `require_class_exists`: bool;
- `backend_options`: explicit OMC/runtime options;
- `label`;
- `provenance`.

The request should validate:

- non-empty model name;
- `stop_time >= start_time`;
- exactly one supported time-grid declaration where applicable;
- no overlapping parameter/start keys unless explicitly allowed;
- requested variable names are non-empty;
- no simulation execution at construction time.

##### `OMSimulationResult`

Backend-neutral direct OM result before external adaptation.

Recommended fields:

- `time`: tuple of floats;
- `variables`: mapping from OM variable name to tuples of values;
- `variable_requests`: tuple of `OMVariableRequest`;
- `backend_name`: e.g. `openmodelica-direct`;
- `model_name`;
- `request`;
- `result_file`: optional path returned by `simulate`;
- `working_dir`;
- `diagnostics`;
- `success`;
- `provenance`.

It should not expose raw OMPython objects as the public result.

##### `OMSimulationDiagnostic`

Structured diagnostic for direct OM commands.

Recommended fields:

- `message`;
- `severity`;
- `expression`;
- `raw_response`;
- `exception_type`;
- `exception_message`;
- `result_file`;
- `source`: e.g. `simulate`, `val`, `getErrorString`, `metadata`;
- `provenance`.

It may wrap or reference `OMDiagnostic` from `om_session`, but the runtime
result should own the final diagnostics tuple.

##### `OMRuntimeCapabilities`

Recommended fields:

- `backend_name`;
- `can_create_session`;
- `can_load_cybsim`;
- `can_simulate`;
- `can_extract_values`;
- `supports_result_file_extraction`;
- `supports_val_extraction`;
- `supports_parameter_overrides`;
- `supports_start_value_overrides`;
- `dependency_available`;
- diagnostics.

##### `OMDirectRuntimeBackend`

Thin backend around an injected or lazily created `OMSessionController`.

Recommended methods:

- `capabilities`;
- `simulate(request: OMSimulationRequest) -> OMSimulationResult`;
- `close()`.

The backend should accept an injected controller for pure tests and create a
real controller lazily only when requested.

#### Command Strategy

##### Simulation Command

The future backend should invoke OpenModelica with a structured command built
from `OMSimulationRequest`, for example:

```text
simulate(
  Modelica.Class.Name,
  startTime=...,
  stopTime=...,
  numberOfIntervals=...,
  simflags="-override a=b,c=d"
)
```

The initial prototype should keep command generation small and conservative:

- support `startTime`, `stopTime`, and `numberOfIntervals`;
- derive `numberOfIntervals` from `output_interval` only when the interval
  divides the duration cleanly enough for a deterministic grid;
- reserve arbitrary solver flags for explicit `simulation_options`;
- quote paths with the existing `quote_om_string()` helper;
- record the final expression in diagnostics/provenance.

##### Parameter and Start-Value Overrides

OpenModelica can accept overrides through simulation flags such as:

```text
simflags="-override a=b,c=d"
```

The future API must keep these categories distinct:

- model parameters;
- start values;
- simulation options;
- output variable requests.

Do not assume that every `ExternalCaseSpec` override is a valid Modelica
override. Future `external_case_to_om_request(...)` should require explicit
mapping from external case override names to Modelica override names, or should
only pass already-Modelica-named overrides.

Recommended first policy:

- merge `parameter_overrides` and `start_value_overrides` into a single OMC
  override string only after checking duplicate keys;
- preserve the original categories in request/result provenance;
- quote or reject values that cannot be represented safely in
  `-override`;
- reject complex structured values until a typed input-trajectory policy exists.

#### Result Extraction Strategy

Three extraction strategies are possible.

##### Repeated `val(variable, time)` Calls

This matches the historical notebook and Phase 22C tutorial.

Pros:

- simple;
- easy to mock;
- no additional parser;
- works through `OMSessionController.send(...)`;
- lets the caller define an explicit output grid.

Cons:

- many OMC round-trips for large grids or many variables;
- relies on the active simulation result context unless the result file is
  selected explicitly;
- may hide interpolation behavior performed by OpenModelica.

Recommended for Phase 22E prototype.

##### Result File Extraction

OpenModelica writes result files, often `.mat`. Reading them directly can be
faster and less chatty.

Pros:

- better for many variables and large grids;
- can preserve the result artifact path;
- avoids repeated OMC value calls after simulation.

Cons:

- requires a stable parser/tooling decision;
- may introduce extra optional dependencies or file-format assumptions;
- needs more tests across OpenModelica versions.

Recommended future hardening after the `val(...)` prototype.

##### Hybrid Approach

The backend can simulate into a controlled working directory, keep the result
file path, and initially extract requested variables through `val(...)`.
Later, a result-file extractor can be added behind an explicit extraction
policy.

Recommended long-term policy:

```text
extraction_policy = "val" | "result_file"
```

Phase 22E should implement only `"val"`.

#### Working Directory and Result Files

Direct OM simulation writes artifacts. The runtime must not spray generated
files into the repository root.

Recommended policy:

- `OMSimulationRequest.working_dir` may be supplied by the caller;
- if absent, create a temporary directory for the run;
- use `OpenModelica.Scripting.cd(...)` to enter the working directory;
- restore the previous OMC working directory after simulation;
- preserve `working_dir`, returned result file, and whether the directory was
  caller-owned in provenance;
- never delete caller-owned directories;
- for temporary directories, either keep for debugging only when requested or
  clean after extracting values.

The first implementation should prefer temporary directories for API calls and
tutorial-chosen directories for book demonstrations.

#### Diagnostics Policy

Every command should produce or contribute to structured diagnostics:

- `loadModel(Modelica)`;
- `loadFile(package.mo)`;
- `existClass(...)` or class validation;
- working directory changes;
- `simulate(...)`;
- every failed `val(...)`;
- `getErrorString()` when an expression returns `false`.

The result should preserve:

- expression string;
- raw response;
- severity;
- exception type/message;
- result file when known;
- model name and variable name context.

Missing required output variables should fail clearly. Optional variables may
produce warnings and be absent from the normalized result.

#### Unit Policy

Direct OM unit extraction is less reliable than FMU XML metadata unless tested
against specific OpenModelica APIs. The first robust API must therefore support
user-declared units on `OMVariableRequest`.

Required precedence:

```text
known OM unit
  > user-declared unit
  > explicit SI/default Modelica fallback
  > None
```

Policy details:

- do not infer units from variable names;
- preserve OM-provided units only if the implementation can obtain them through
  a tested OpenModelica command;
- allow `OMVariableRequest.unit` as the main reliable Phase 22E unit source;
- record `unit_source` for each normalized external variable:
  - `openmodelica`;
  - `user`;
  - `modelica_si_default`;
  - `unknown`;
- apply the Modelica default/SI fallback only when the request explicitly
  enables it, for example `use_modelica_default_units=True`;
- if no reliable unit is available and no explicit fallback is enabled, store
  `unit=None` and `unit_source="unknown"`;
- leave unit conversion to `external_dataset_bridge`.

The direct OM runtime should extract values and unit metadata. It should not
convert units silently.

#### Time Policy

`OMSimulationRequest` should define the time domain explicitly:

- `start_time`;
- `stop_time`;
- `number_of_intervals` or `output_interval`;
- optional future `output_times`;
- `time_unit`.

Recommended initial policy:

- require finite `start_time` and `stop_time`;
- require `stop_time >= start_time`;
- support `number_of_intervals` directly;
- support `output_interval` by deriving a deterministic grid and
  `number_of_intervals` when possible;
- keep arbitrary `output_times` future unless implemented as repeated
  `val(...)` extraction over caller-supplied times after a simulation with an
  adequate interval;
- return a finite non-decreasing time vector;
- do not interpolate in PyxCybSim;
- document that OpenModelica may interpolate `val(...)` internally;
- use request `time_unit` if provided;
- if absent, record the explicit Modelica default assumption: time is seconds.

The result provenance should include the time-unit source:

```text
time_unit_source = "user" | "modelica_default"
```

#### Output Variable Policy

Output variables must be explicit. The future API should not run all variables
by default for normalized external workflows.

Recommended behavior:

- require at least one `OMVariableRequest` for `run_om_external(...)`;
- each request has exact OM variable name plus optional alias;
- normalize values under `alias` if supplied, otherwise under exact name;
- preserve exact OM name in `ExternalVariableRef.external_name`;
- preserve alias in `ExternalVariableRef.name`;
- reject missing required variables;
- preserve optional missing variables as warning diagnostics.

#### External Case Relationship

The implementation should prefer a parallel OM case runner:

```text
run_om_external_case(...)
```

not hidden dispatch inside `run_fmu_external_case(...)`.

Two options exist:

##### Option A: Reuse `ExternalCaseSpec` with OM Mapping

Pros:

- reuses case metadata, time, requested outputs, backend options, provenance;
- aligns with batch/study/population builders eventually.

Cons:

- `ExternalCaseSpec` currently requires an `fmu_path`;
- FMU-specific field names would be awkward for direct Modelica classes.

##### Option B: Add `OMExternalCaseSpec`

Pros:

- exact fields for Modelica class name, package loading, and OM working dirs;
- avoids weakening or overloading the FMU case API;
- keeps the parallel path explicit.

Cons:

- duplicates some case metadata/time/override concepts.

Recommendation for Phase 22E:

- add `OMSimulationRequest` and `run_om_external(...)` first;
- add `OMExternalCaseSpec` or equivalent only if a case-level API is included;
- do not mutate `ExternalCaseSpec` in the first OM runtime prototype;
- later evaluate a shared abstract external case-definition builder if OM and
  FMU case APIs need common construction.

#### Batch Execution Strategy

Initial direct OM batch execution should not alter `run_external_batch(...)`.

Two safe approaches:

1. Use the existing external batch runner with an injected compatible OM case
   runner only after an OM case spec is stable.
2. Add a separate `run_om_external_batch(...)` later, if OM case objects differ
   too much from FMU case objects.

For Phase 22E, keep batch execution out of scope unless the single-case OM
runner lands cleanly. The existing `run_external_batch(...)` should remain
FMU-oriented by default.

#### Result Normalization

A pure adapter helper should convert direct OM results to the existing external
outcome:

```text
om_result_to_external_outcome(...)
```

Recommended normalized fields:

- `ExternalModelRef`:
  - `name=request.model_name`;
  - `backend_family="openmodelica"`;
  - no artifact path unless a result file is treated as artifact provenance;
  - provenance with package path, result file, working directory, and backend.
- `ExternalVariableRef` for each requested variable:
  - `external_name=requested.name`;
  - `name=requested.alias or requested.name`;
  - `role=requested.role or "unknown"`;
  - `unit` from the unit precedence policy;
  - `description`;
  - provenance with `unit_source` and extraction method.
- `ExternalSimulationSpec`:
  - backend name `openmodelica-direct`;
  - parameter and start-value overrides preserved separately;
  - requested outputs preserved.
- `ExternalSimulationOutcome`:
  - `t=result.time`;
  - `values` keyed by aliases or exact names;
  - `backend_name="openmodelica-direct"`;
  - diagnostics from commands and extraction;
  - provenance with command expressions, result file, working directory, and
    time-unit source.

The adapter should be pure and should not call OpenModelica.

#### Relationship With the FMU Path

The direct OM path and FMU path should remain separate at execution time:

```text
Direct OM:
  Modelica class
    -> OMSimulationRequest
    -> OMDirectRuntimeBackend
    -> OMSimulationResult
    -> ExternalSimulationOutcome

FMU:
  FMU artifact
    -> FMUSimulationRequest
    -> FMPyRuntimeBackend
    -> FMUSimulationResult
    -> ExternalSimulationOutcome
```

Shared downstream infrastructure begins only at `ExternalSimulationOutcome`.

Do not introduce hidden backend dispatch in `run_fmu_external(...)` or
`run_fmu_external_case(...)`. If a future common function is useful, it should
be named generically and accept already-normalized backend-specific request
objects, not infer execution mode from ambiguous fields.

#### Import Safety

All new OM runtime modules must import safely without:

- OMPython;
- OpenModelica;
- FMPy;
- PyFMI;
- local FMUs;
- local `CybSim/` contents.

Real OMPython session creation must remain lazy and localized. Missing
OMPython/OpenModelica should raise a clear error only when a real direct OM run
is requested.

#### Tutorial and Book Updates

After implementation, update the tutorial notebooks to replace direct
notebook-local `controller.send("simulate(...)")` snippets with the stable API
where appropriate:

```text
run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

The tutorials should still show the distinction between:

- direct OM execution of a Modelica class;
- FMU execution of an artifact through FMPy.

The direct OM tutorial should keep a small advanced cell showing raw
`OMSessionController.send(...)` only as a control-layer diagnostic, not as the
main runtime workflow.

#### Recommended Phase 22E Prototype

Phase 22E should implement the smallest useful direct OM runtime:

1. Add `core.models_mo.om_runtime` or `core.models_mo.openmodelica_runtime`.
2. Define:
   - `OMVariableRequest`;
   - `OMSimulationRequest`;
   - `OMSimulationResult`;
   - `OMSimulationDiagnostic`;
   - `OMRuntimeCapabilities`;
   - `OMDirectRuntimeBackend`;
   - `OMRuntimeError`.
3. Implement `OMDirectRuntimeBackend` with injected `OMSessionController`.
4. Support:
   - optional CybSim loading;
   - class existence validation;
   - controlled working directory;
   - `simulate(...)`;
   - repeated `val(variable, time)` extraction over a deterministic grid;
   - parameter/start-value overrides through conservative `-override`;
   - user-declared units and explicit default time unit provenance.
5. Add pure adapter:
   - `om_result_to_external_outcome(...)`.
6. Add explicit runner:
   - `run_om_external(...)`.
7. Defer:
   - `run_om_external_case(...)`;
   - OM batch execution;
   - result-file parsing;
   - metadata-driven unit extraction;
   - input trajectories;
   - notebooks, until the later Phase 22F tutorial migration.

Phase 22E/22F status notes below supersede this original recommendation where
implementation has already occurred.

#### Recommended Tests for Phase 22E

Pure tests with fake sessions:

- module imports without OMPython/OpenModelica/FMPy/PyFMI;
- `OMSimulationRequest` validates model name, time interval, variables, and
  override collisions;
- simulate command formation;
- working directory change and restore;
- `load_cybsim` and `class_exists` calls when requested;
- `val(...)` extraction command formation and result normalization;
- missing required variable diagnostic/error;
- optional missing variable warning;
- parameter/start-value override string construction;
- user-declared unit propagation;
- explicit Modelica default time unit provenance;
- `om_result_to_external_outcome(...)` creates an
  `ExternalSimulationOutcome`;
- no raw OMPython objects exposed;
- no import or use of `core.scenarios`;
- no PyFMI references.

Gated integration tests:

- `preflight_runtime.py modelica fmu`;
- load configured CybSim package when available;
- run
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` for a short interval;
- extract `central.c[lvchems.MD]`;
- normalize to `ExternalSimulationOutcome`;
- bridge to long table and compute one generic metric.

Integration tests must be marked/gated and skipped when OMPython,
OpenModelica, or configured `CybSim/package.mo` is unavailable.

#### Non-Goals Preserved

- No internal `core.scenarios` runner.
- No `run_cases`, `run_plan`, or `run_study` integration.
- No `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`
  conversion.
- No `.experimentspec` execution or external engine declaration.
- No PKNCA/NONMEM export/import.
- No PyFMI backend, dependency, optional extra, import, or tests.
- No multi-FMU co-simulation or master algorithm.
- No changes inside `CybSim/`.
- No production code in Phase 22D.

#### Phase 22E Implementation Note

Phase 22E implemented the minimal direct OpenModelica runtime prototype in
`core.models_mo.om_runtime`.

Implemented contracts:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`.

Implemented helpers:

- `om_result_to_external_outcome(...)`;
- `run_om_external(...)`;
- `run_om_external_case(...)`.

The direct OM execution flow is now:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The backend uses `OMSessionController` as its low-level boundary. It can use an
injected controller for tests or lazily create a real controller only when a
real simulation is requested. It can optionally load CybSim, optionally verify
class existence, enter a controlled working directory, execute `simulate(...)`,
and extract explicitly requested variables through repeated `val(variable,
time)` calls.

The prototype supports one explicit time-grid declaration per request:

- `output_times`;
- `number_of_intervals`;
- or `output_interval` when it divides the duration deterministically.

It returns finite non-decreasing time vectors. It does not interpolate inside
PyxCybSim; values are whatever OpenModelica returns through `val(...)` at the
requested times.

Unit handling is intentionally conservative. Phase 22E does not query
OpenModelica unit metadata. It supports user-declared variable units and the
explicit Modelica/SI default fallback flag. Per-variable `unit_source` is
preserved as:

- `openmodelica`, reserved for future reliable metadata extraction;
- `user`;
- `modelica_si_default`;
- `unknown`.

Time unit provenance is preserved as `user`, `modelica_si_default`, or
`unknown`. Unit conversion remains in `external_dataset_bridge`.

Parameter and start-value overrides are supported through a conservative
`simflags="-override ..."` string for scalar finite numeric, boolean, and
simple string values. Duplicate parameter/start keys are rejected. Complex
override values are rejected with `OMRuntimeError`; they are not ignored.

`run_om_external_case(...)` is explicit and OM-request based. It does not
consume or overload the FMU-specific `ExternalCaseSpec`. It only merges
case-level metadata/provenance into an `OMSimulationRequest` before calling the
direct OM runner.

Phase 22G completed the metadata/result extraction design in
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

Still deferred:

- Phase 22I: design richer simulation options, input trajectories/external
  inputs, direct OM batch execution, relationship to `ExternalBatchSpec`,
  reuse or non-reuse of `ExternalExecutionPolicy`, failure handling,
  per-case working directories, and parallel execution safety;
- declarative external OM specs;
- optional marked real-CybSim integration tests for the direct OM runtime
  after the metadata/result extraction design is accepted.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They remain a
Phase 22I design topic and must not be prototyped before that design.

#### Phase 22F Tutorial Migration and Gated CybSim Smoke Note

Phase 22F migrated
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` from
notebook-local direct `OMSessionController.send("simulate(...)")` /
`send("val(...)")` calls to the public `core.models_mo.om_runtime` API.

The primary notebook path is now:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> matplotlib plot
```

The inspected `run_om_external(...)` helper returns an
`ExternalSimulationOutcome` directly. The notebook therefore does not perform a
duplicate conversion. The lower-level backend path remains available and
documented as:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Manual `OMSessionController.send(...)` examples remain only in the low-level
diagnostic/control subsection.

The real CybSim smoke attempts the class:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

with:

```python
OMVariableRequest(
    name="central.c[lvchems.MD]",
    alias="central_concentration",
    unit=None,
    unit_source="unknown",
    required=True,
    role="output",
    description="Central concentration of MD from the historical CybSim notebook",
)
```

The smoke is explicitly optional and skips if OMPython, OpenModelica,
`CybSim/package.mo`, the target Modelica class, simulation execution, or the
requested variable is unavailable. When skipped, the notebook uses a clearly
labelled synthetic `ExternalSimulationOutcome` only for the downstream
bridge/metrics/plot demonstration.

Unit policy remains conservative:

- units are not inferred from `central.c[lvchems.MD]`;
- Phase 22F does not add unit metadata querying;
- the tutorial uses `unit=None` and `unit_source="unknown"` for the requested
  central concentration;
- the current `OMVariableRequest.role` contract does not include
  `"observable"`, so the runtime request uses `role="output"` and the dataset
  bridge maps the variable to `role="observable"`;
- future reliable metadata or a user-declared unit can be preserved through the
  same request and bridge path.

The Ryu2022 FMU tutorial section remains a separate FMU/FMPy path and continues
to use the recursive FMU search root `models/models_mo` plus the
bundled-family convention `models/models_mo/fmu/<model_family>/`.

#### Phase 22G Metadata and Result Extraction Design Note

Phase 22G added the focused design document
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

The design keeps the current direct OM API contract intact and recommends that
Phase 22H preserve `val(...)` as the default extraction path while introducing
metadata/result-file provenance and cleanup diagnostics behind private helper
boundaries. Result-file parsing remains secondary until parser reliability,
metadata availability, and Windows result-file lifecycle behavior are proven.

The recommended conceptual `unit_source` vocabulary is:

- `request`;
- `openmodelica_metadata`;
- `result_file_metadata`;
- `modelica_si_fallback`;
- `unknown`.

The current implementation values (`user`, `openmodelica`,
`modelica_si_default`, and `unknown`) must remain backward-compatible if Phase
22H normalizes or extends this vocabulary.

The design explicitly incorporates the Phase 22F/22G Windows result-file lock
observation:

```text
PermissionError [WinError 32] ... *_res.mat
```

Future cleanup failures should be surfaced as diagnostics and should not make a
successful non-strict simulation fail solely because OpenModelica still holds a
result-file handle. Phase 22G did not implement this behavior; it only designs
it for Phase 22H.

#### Phase 22H Metadata and Result Extraction Prototype Note

Phase 22H implemented the conservative metadata/provenance and result-file
lifecycle prototype while preserving the direct OM public execution paths:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

and:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

The primary result extraction mechanism remains repeated `val(...)`. Phase 22H
does not parse MAT or CSV result files and does not make result-file parsing
primary.

Implemented runtime scaffolding:

- private `core.models_mo._om_metadata` helpers for normalized unit-source
  provenance and optional, failure-tolerant metadata queries;
- private `core.models_mo._om_result_files` helpers for result-file path,
  format, source, ownership, and cleanup provenance;
- optional `query_variable_metadata=False` on `OMSimulationRequest` and
  `run_om_external(...)`;
- normalized new unit-source values: `request`, `openmodelica_metadata`,
  `result_file_metadata`, `modelica_si_fallback`, and `unknown`;
- backward-compatible acceptance of legacy `user`, `openmodelica`, and
  `modelica_si_default` request values;
- best-effort cleanup diagnostics for runtime-owned temporary directories,
  including non-fatal `PermissionError [WinError 32]` result-file locks.

Caller-supplied working directories are recorded as caller-owned and are not
deleted by the runtime. Runtime-owned cleanup failure is reported through
diagnostics/provenance and does not turn successful `val(...)` extraction into
a failed simulation.

Still deferred after Phase 22H:

- result-file parsing;
- making result-file parsing primary;
- richer simulation options;
- input trajectories or external input tables;
- direct OM batch execution;
- `ExternalBatchSpec` / `ExternalExecutionPolicy` integration;
- parallel OM execution;
- `.experimentspec` integration.

#### Phase 22I Execution Options, Inputs, and Batch Design Note

Phase 22I added
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It is a design-only phase and does not change production runtime behavior.

The design keeps the post-22H baseline intact:

- `run_om_external(...)` remains the primary direct OM API path for one run;
- `OMDirectRuntimeBackend.simulate(...)` remains the lower-level explicit path;
- repeated OpenModelica `val(...)` remains the primary extraction mechanism;
- result-file parsing remains secondary/deferred;
- optional metadata querying remains failure-tolerant;
- direct OM and FMU/FMPy execution remain separate paths.

Phase 22I recommends that future direct OM simulation options be explicit,
allowlisted, provenance-recorded fields rather than arbitrary OpenModelica
command strings. It also concludes that direct OM input trajectories require
Modelica-specific design because they may depend on tables,
`CombiTimeTable`, external files, wrapper models, redeclarations, or model
changes.

The roadmap recommendation from Phase 22I is to continue directly to Phase 23:
External Stochastic Population Design. Direct OM batch execution, per-case
working directories, result-file collision policy, timeout policy, and parallel
execution safety remain non-blocking implementation debt for a later prototype.


## Source 10: Phase 15W - Explicit Modelica Wrapper Authoring Guide

- Original path before consolidation: `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md`

### Phase 15W - Explicit Modelica Wrapper Authoring Guide

Status: expert-facing documentation source for authoring explicit Modelica
wrappers for PyxCybSim Direct OM / OpenModelica workflows. This is a
documentation-only guide. It defines no runtime behavior, parser grammar,
wrapper generation, generated-wrapper registration, or automatic binding.

This guide is intended for expert Modelica and CybSim users who want to provide
explicit wrapper classes that PyxCybSim can simulate safely when an external
workflow needs dynamic input trajectories, table-first expression inputs, or
future `.experimentspec` integration. It is also structured as source material
for later conversion into a LaTeX or book chapter.

#### 1. Why Explicit Wrappers Are Needed

OpenModelica parameter overrides and Modelica input wiring solve different
problems.

A scalar parameter override changes a true overridable Modelica parameter, or
in selected cases a start value accepted by the OpenModelica override path. It
does not add equations, connect source blocks, drive protected variables, drive
equation-assigned values, or turn arbitrary variables into inputs.

A dynamic input trajectory is a time-varying signal. It requires a Modelica-side
source, connector, equation, or wrapper contract that the simulated class
already exposes. A table file on disk is only data until a Modelica class reads
it and routes it into an assignable input.

Observed result variables are outputs read after simulation. Observability is
not controllability. A result variable may be visible in an `.mat` result file
while remaining non-overridable and non-assignable during simulation.

Source-observed but non-overridable values are values PyxCybSim or a model
knowledge descriptor can see in source or metadata, but cannot safely control.
Examples include protected variables, internal variables, variables assigned by
equations, or values that are only derived from state and parameters.

Unsupported dynamic targets are targets for which no scalar override and no
explicit wrapper capability exists. They must produce diagnostics. PyxCybSim
must not silently rewrite CybSim source, inject `CombiTimeTable` into arbitrary
models, or generate hidden wrapper source as a fallback.

Explicit wrapper capabilities are user- or repository-supplied Modelica classes
whose behavior is known enough for PyxCybSim to bind data and provenance. The
wrapper class may instantiate the original model internally, expose table-file
parameters, route connector signals, and map result variables.

Future generated-wrapper capabilities may create deterministic Modelica source
artifacts under a controlled policy. In the current block, generated wrappers
remain explicit, reviewable, provenance-tracked artifacts. They are not
automatically registered, automatically selected, or used as default production
bindings unless a later phase designs that policy.

#### 2. Control Routes

##### A. Scalar Parameter Override

The user declares a scalar value for a true Modelica parameter or accepted start
value. PyxCybSim can validate the declared model class, parameter name, unit
metadata when available, and generated OpenModelica override request. The
simulated class is the original Modelica class. Artifacts are limited to request
metadata, logs, and result files. Provenance must record the original class,
parameter name, override value, units, command/request metadata, and result
location. This route is not allowed for dynamic trajectories or arbitrary
variables.

##### B. Existing Explicit Wrapper

The user provides or references a known wrapper capability. PyxCybSim can
validate the wrapper spec, wrapper source path, simulated wrapper class, target
input, file/table parameter names, table columns, result mappings, and
diagnostics. The simulated class is the wrapper class, which may differ from the
conceptual original model class. Artifacts include deterministic table files,
request metadata, logs, result files, and provenance records. This route is not
allowed to mutate arbitrary CybSim source or infer that an observed output is an
input.

##### C. Reviewed Generated-Wrapper Artifact Explicitly Supplied By The Caller

The user supplies a generated wrapper artifact as an explicit Modelica source
bundle, together with its manifest, checksum, review metadata, and optional
runtime-smoke evidence. PyxCybSim can validate that the supplied metadata is
self-consistent, review-passed, checksum-matched, and caller-authorized. The
simulated class is the generated wrapper class named by the artifact. Artifacts
include the wrapper source, manifest, review report, optional smoke report,
request metadata, logs, and result files. This route is not automatic generated
wrapper binding; the caller has explicitly provided the artifact.

##### D. Unsupported Target With Diagnostics

The user declares a target for which PyxCybSim has neither a scalar override
route nor an explicit wrapper capability. PyxCybSim can validate enough context
to produce a diagnostic: model class, target, source evidence when available,
and why the target is unsupported. No Modelica class should be simulated for
that target. Artifacts are diagnostic records only. This route is not allowed to
fall through to source rewriting, generated wrapper registration, or broad
runtime guesses.

##### E. Future Automatic Generated-Wrapper Binding

This route is explicitly out of scope for the current block. A future phase
would need to define eligibility, authorization, deterministic artifact
generation, review policy, manifest/checksum rules, smoke policy, registry
interaction, and diagnostics before PyxCybSim could create and bind generated
wrappers automatically. Until that exists, automatic generated-wrapper binding
remains future-only.

#### 3. Explicit Wrapper Concept

In an explicit wrapper route, the conceptual model and simulated Modelica class
may differ.

The original or conceptual model class is the CybSim/OpenModelica model the user
intends to study. The simulated class is the wrapper class that Direct OM loads
and simulates. The wrapper may instantiate the original CybSim model internally,
connect external source blocks, expose input connectors, or map result variables
to stable names. A table-first wrapper commonly exposes string parameters such
as `inputFileName` and `inputTableName`.

PyxCybSim supplies deterministic table artifacts and scalar parameter overrides
for the wrapper parameters. PyxCybSim does not modify arbitrary CybSim source,
inject `CombiTimeTable` into arbitrary models, or change solver, zero-order
hold, event, or state-jump semantics.

Conceptual flow:

```text
.experimentspec external input trajectory
  -> validated safe expression
  -> sampled values
  -> deterministic Modelica text table
  -> explicit wrapper parameters
  -> Direct OM simulation of wrapper class
  -> ExternalSimulationOutcome / diagnostics / provenance
```

#### 4. Wrapper Types

##### Table-Driven `CombiTimeTable` Wrapper

Use this when the input is naturally represented by a deterministic time/value
table and the wrapper can route `table.y[k]` into an exposed connector or
assignable input. The Modelica assumption is that the wrapper owns a
`Modelica.Blocks.Sources.CombiTimeTable` or equivalent source and that its
interpolation/extrapolation settings match the scientific intent. PyxCybSim
needs metadata for wrapper class, source path, table source type, file/table
parameter names, table name, columns, units, interpolation, extrapolation, and
result mappings. Limitations include table semantics, event semantics,
multi-column schema ambiguity, and target-specific routing. Diagnostics should
cover missing files, table name mismatch, bad columns, unit mismatch, and
unavailable result variables.

##### Connector-Input Wrapper

Use this when the original model exposes a connector compatible with a source
block. The wrapper instantiates the original model and connects the source to
the connector. PyxCybSim needs the target connector path, connector dimensions,
input units, source contract, wrapper source path, and result mappings.
Limitations include connector causality, dimensions, and unit compatibility.
Diagnostics should report connector mismatch, non-loadable wrapper class, and
result extraction failures.

##### Equation-Input Wrapper For Assignable Inputs

Use this only when the target is a valid assignable input variable and the
wrapper can define an equation such as `model.u = source.y[1]`. The Modelica
assumption is that the variable is an input or otherwise assignable by the
wrapper context. PyxCybSim needs target path, binding kind, source dimensions,
and unit metadata. This is not valid for protected, internal, or
equation-assigned variables.

##### Scalar-Override Or Parameterized Wrapper

Use this when the wrapper needs scalar parameters as configuration rather than
time-varying inputs. PyxCybSim can use normal parameter overrides against the
wrapper class. Metadata should identify the original class, simulated wrapper
class, parameter names, units, defaults, result mappings, and provenance.
Limitations are the same as any scalar override: no dynamic signal can be
created by `-override` alone.

##### Multi-Input Table Wrapper

Use this when a single table contains time plus multiple value columns, or when
several table sources are routed to several inputs. PyxCybSim needs stable
column metadata, target-to-column mapping, units for each value column, and
result mappings. Diagnostics should reject missing columns, ambiguous units,
inconsistent sample grids, and duplicate parameter ownership.

##### Result-Mapping Wrapper

Use this when the wrapper maps model-specific result variables into stable
aliases that PyxCybSim can extract. The wrapper may expose `output Real y` or
similar aliases. PyxCybSim needs Modelica result variable paths, aliases, roles,
units, and required/optional status. Limitations include result-file extraction
support and OpenModelica naming. Diagnostics should preserve both the original
Modelica variable and the PyxCybSim-facing alias.

##### Model-Specific Wrapper Around A CybSim Model

Use this for a real CybSim model whose source cannot or should not be changed.
The wrapper instantiates the model, connects explicit sources, and exposes the
desired outputs. PyxCybSim needs both `wrapped_model_class` and
`wrapper_class`, plus source path, target inputs, units, result mappings, and
provenance. Limitations are model-specific and should be documented with the
wrapper.

##### Generic Smoke/Test Wrapper

Use this to prove a narrow runtime mechanism without claiming general CybSim
support. The checked-in `CombiTimeTableSmoke.TableSignal` wrapper is such a
path: it reads a table file and exposes `y = table.y[1]`. PyxCybSim can use it
for tests, tutorials, and optional runtime evidence, but it does not prove that
arbitrary CybSim variables are controllable.

##### Reviewed Generated Wrapper Treated As An Explicit Artifact

Use this when deterministic wrapper source has been generated, reviewed, and
explicitly supplied by the caller with manifest/checksum metadata. The generated
source is treated like any other explicit wrapper artifact for that call. It is
not registered or selected automatically by the current wrapper registry.

#### 5. Minimal Modelica Wrapper Structure

The repository contains this real smoke-wrapper shape, simplified here from
`core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`:

```modelica
within;

package CombiTimeTableSmoke
  model TableSignal
    parameter String inputFileName = "";
    parameter String inputTableName = "u_in";

    Modelica.Blocks.Sources.CombiTimeTable table(
      tableOnFile=true,
      table=[0, 0; 1, 0],
      fileName=inputFileName,
      tableName=inputTableName,
      columns={2},
      smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,
      extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint,
      verboseRead=false);

    output Real y;
  equation
    y = table.y[1];
  end TableSignal;
end CombiTimeTableSmoke;
```

A conceptual wrapper around a CybSim model with an exposed connector/input might
look like this. Treat it as a pattern, not a guaranteed compilable class:

```modelica
within UserWrappers;

model MyModelWithInputTable
  parameter String inputFileName = "";
  parameter String inputTableName = "u_in";

  Modelica.Blocks.Sources.CombiTimeTable inputTable(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2},
    smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,
    extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint);

  CybSim.SomePackage.SomeModel model;
  output Real central_concentration;
equation
  connect(inputTable.y[1], model.u);
  central_concentration = model.central_concentration;
end MyModelWithInputTable;
```

For an assignable `input Real u`, the routing may be an equation rather than a
connector:

```modelica
within UserWrappers;

model MyModelWithAssignableInput
  parameter String inputFileName = "";
  parameter String inputTableName = "u_in";

  Modelica.Blocks.Sources.CombiTimeTable inputTable(
    tableOnFile=true,
    fileName=inputFileName,
    tableName=inputTableName,
    columns={2});

  CybSim.SomePackage.ModelWithInput model;
  output Real observed_y;
equation
  model.u = inputTable.y[1];
  observed_y = model.y;
end MyModelWithAssignableInput;
```

For a multi-column table, metadata must say which columns feed which targets:

```modelica
parameter String inputFileName = "";
parameter String inputTableName = "case_inputs";

Modelica.Blocks.Sources.CombiTimeTable table(
  tableOnFile=true,
  fileName=inputFileName,
  tableName=inputTableName,
  columns={2, 3});

// Conceptual mapping:
// column 1: time, unit s
// column 2: infusion_rate, unit mg/h, target model.infusion_rate
// column 3: covariate_signal, unit kg, target model.weight_signal
```

Do not try to control protected, internal, or equation-assigned variables:

```modelica
model InvalidWrapper
  CybSim.SomePackage.SomeModel model;
equation
  // Anti-pattern: this is invalid unless model.internal_rate is exposed as a
  // valid connector/input/assignable target by the model contract.
  model.internal_rate = 1.0;
end InvalidWrapper;
```

Table semantics that must be documented:

- Table file path: absolute or resolved path passed to the wrapper parameter.
- Table name: Modelica text table name, for example `u_in`.
- Time column: first column by convention for `CombiTimeTable`.
- Value columns: one or more 1-based columns listed in wrapper metadata.
- Interpolation intent: for example piecewise constant / constant segments.
- Extrapolation intent: for example hold last point or error.
- Time units: source time unit and Modelica table time unit must be explicit.
- Value units: each input column needs unit metadata or a documented unitless
  policy.
- Deterministic per-case ownership: each runtime case owns its table artifacts.

#### 6. Wrapper Registry And Capability Metadata

PyxCybSim needs enough metadata to distinguish model knowledge, wrapper
capability, and runtime binding.

Model knowledge describes what is known about an original model: classes,
parameters, observed variables, units, source evidence, and known unsupported
targets. It can improve diagnostics and future planning. It does not by itself
authorize runtime binding.

Wrapper capability describes what an explicit wrapper can do: which class is
simulated, which original class it represents, which target it can drive, what
table or scalar parameters it exposes, and which results it maps.

Runtime binding is a concrete case request: table files, parameter overrides,
working directory, result stem, command metadata, logs, diagnostics, and
provenance for one run or batch.

Metadata should include at least:

```text
original_modelica_class
simulated_modelica_class
wrapper_class
wrapper_source_path
wrapped_model_class
target_input
binding_kind
table_source_type
file_parameter_name
table_name_parameter_name
table_name
columns
interpolation
extrapolation
input units
time unit
result variable mappings
source hash/checksum, if available
wrapper version/provenance
OpenModelica load/simulate diagnostics
known unsupported targets
```

The current inert wrapper registry shape includes scalar parameter overrides,
explicit table-file wrapper specs, and unsupported-target diagnostics. It
rejects generated wrapper registration in the W1 registry path. Model knowledge
and capability metadata may support diagnostics and later planning, but they
must not automatically authorize generated-wrapper binding in the current
block.

#### 7. Relationship To `.experimentspec`

External `.experimentspec` declarations can control an external Modelica model
only through explicit capabilities. A declaration such as
`EXTERNAL_INPUT_TRAJECTORIES` describes a safe expression and target intent. It
does not directly rewrite Modelica source or turn an arbitrary target into an
input.

Conceptually, table-first declarations bind this way:

```text
EXTERNAL_INPUT_TRAJECTORIES target
  -> static and model-bound validation
  -> safe expression lowering
  -> deterministic table materialization
  -> scalar override or explicit wrapper capability
  -> prepared Direct OM case/request
```

Current W6/W7 behavior should be described narrowly. The implemented
`.experimentspec` table-first route is for the X5/X6 explicit-wrapper path with
explicit artifact ownership, fake-first runner behavior, and optional guarded
real OpenModelica evidence for that same narrow path. It does not make
OpenModelica mandatory and does not broaden runtime behavior to arbitrary
targets.

External `DYNAMIC_INPUT` is not reused. `EXTERNAL_INPUTS` remains reserved
unless a later design enables it. Table-first external input trajectories must
bind to a scalar override or explicit wrapper capability. Targets without
capabilities are rejected. Generated-wrapper auto-binding is future-only.

#### 8. Diagnostics

Expected diagnostic categories include:

- unknown model class;
- unknown target input;
- source-observed but non-overridable target;
- scalar override target not accepted by OpenModelica;
- no explicit wrapper capability;
- wrapper source missing;
- wrapper class not loadable;
- table file missing;
- table name mismatch;
- parameter override collision;
- unit mismatch;
- result variable unavailable;
- runtime failure after valid binding.

Diagnostics should preserve:

```text
original model class
simulated class
wrapper class
wrapper source path
target input
binding kind
table file path
table name
generated parameter overrides
OpenModelica command/request metadata
logs/result-file provenance
```

The diagnostic goal is to explain why a route is safe, unsupported, or failed.
It is not to hide the unsupported case behind automatic source editing.

#### 9. Validation Checklist For Wrapper Authors

- Expose the target as a connector/input or valid assignable variable.
- Avoid protected, internal, or equation-assigned targets.
- Use explicit table-file parameters such as `inputFileName`.
- Use explicit table-name parameters such as `inputTableName`.
- Keep table names deterministic.
- Declare result variables and stable aliases.
- Document time units and value units.
- Document interpolation and extrapolation intent.
- Test the wrapper independently in OpenModelica.
- Provide wrapper source path, wrapper class, and wrapper version.
- Provide source hash/checksum when available.
- Provide result mappings.
- Confirm whether the wrapper simulates the original model directly or a
  wrapper class.
- Confirm expected output variables and result-file names.
- Preserve provenance for table files, parameter overrides, logs, and results.

#### 10. Anti-Patterns

- Relying on `-override` for arbitrary variables.
- Assuming observed result variables are controllable inputs.
- Modifying CybSim source silently.
- Embedding Python callables in Modelica or `.experimentspec` runtime paths.
- Using raw Modelica expression strings from `.experimentspec`.
- Generating hidden temporary Modelica source without manifest/provenance.
- Using generated wrappers as default production bindings.
- Sharing table files across cases in parallel execution.
- Assuming OpenModelica parallelism is thread-safe.
- Changing time grids in wrapper code without preserving the declared output
  time semantics.
- Hiding unit conversions.
- Treating optional runtime smoke evidence as mandatory production support.

#### 11. Parallel Execution Considerations

Direct OM process-isolated parallel execution is opt-in. It is not the default
route. Wrappers and table artifacts must behave correctly when separate worker
processes simulate separate cases.

Required practices:

- no shared mutable table files;
- deterministic per-case working directories;
- deterministic result stems;
- one table artifact owner per case;
- no hidden global Modelica state;
- no reliance on shared OpenModelica sessions;
- preserve resolved output times;
- preserve case order and provenance;
- record cleanup and diagnostics.

The wrapper should be deterministic from its parameter overrides and table
artifacts. Parallel execution must not depend on shared sessions, global mutable
files, or uncontrolled result-file names.

#### 12. Future Automatic Generated-Wrapper Binding

Before automatic generated-wrapper binding could be enabled, a later phase
would need at least:

- stable model knowledge descriptors;
- explicit wrapper capability metadata;
- generated-wrapper eligibility policy;
- deterministic artifact generation;
- manifest/checksum records;
- equivalence review;
- optional or required runtime smoke policy;
- user authorization in `.experimentspec`;
- prohibition of arbitrary source rewriting;
- diagnostics for unsupported targets.

The current block prepares substrate through model knowledge, wrapper
capability, generated artifact, review, and explicit reviewed-binding phases.
It does not enable automatic generated-wrapper binding. Generated wrappers
remain explicit, reviewable, provenance-tracked artifacts unless a future phase
designs automatic binding.

#### 13. Book/Source Suitability Notes

For book conversion, preserve these distinctions:

- scalar parameter override versus dynamic input trajectory;
- original conceptual model class versus simulated wrapper class;
- observed result variable versus controllable input;
- model knowledge versus wrapper capability versus runtime binding;
- explicit wrapper artifact versus automatic generated-wrapper binding;
- fake-first or optional runtime evidence versus mandatory production support.

The narrative should emphasize that PyxCybSim can safely control Direct OM
external inputs only when the Modelica side exposes a valid control route. A
wrapper is a contract, not a license to rewrite arbitrary models.


## Source 11: PyxCybSim External Dataset Bridge Design

- Original path before consolidation: `doc/pyxcybsim_external_dataset_bridge_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_dataset_bridge_design.md`

### PyxCybSim External Dataset Bridge Design

Phase 18 design note for the CybSim/OpenModelica/FMU external model roadmap.

#### Decision

PyxCybSim should add an explicit dataset/table bridge for external
Modelica/FMU/CybSim outcomes in a later phase. The bridge should transform
normalized external results into PyxCybSim-compatible tabular time-series
artifacts without pretending that those results were executed by
`core.scenarios`.

Allowed future flow:

```text
ExternalSimulationOutcome / ExternalBatchResult
  -> ExternalDatasetBridgeSpec
  -> ExternalBridgedDatasetArtifact
  -> long time-series table
  -> downstream analysis or metrics functions
```

Forbidden flows remain forbidden:

```text
ExternalCaseSpec -> core.scenarios.Case
ExternalFailedCase -> core.scenarios.FailedCase
ExternalBatchResult -> RunOutcome
ExternalSimulationOutcome -> SimResult
ExternalPopulationSpec -> StudyPlan
ExternalStudyDefinition -> StudyPlan
```

The bridge is a table adapter, not a scenario adapter. It should live under
`core.models_mo`, most likely in a future
`core/models_mo/external_dataset_bridge.py` module.

#### Boundary With `external_datasets`

`core.models_mo.external_datasets` is the raw external outcome table extraction
layer. It is intentionally permissive:

- it consumes `ExternalSimulationOutcome`;
- it can export all selected variables exactly as they appear in the external
  outcome;
- it preserves external variable names, units, roles, descriptions, metadata,
  diagnostics, provenance, backend, model, and case identity;
- it does not assign PyxCybSim analysis semantics to variables.

The future dataset bridge should sit above that layer. Its responsibility is
stricter semantic binding:

- require explicit external-to-target variable mappings;
- validate time and case identity policy;
- validate units and optional unit conversion requests;
- control which metadata columns propagate;
- produce a PyxCybSim-compatible tabular artifact with stable columns;
- preserve diagnostics and provenance without converting to scenario result
  objects.

The bridge may reuse pure table-building logic from `external_datasets`, but
it should expose its own mapping contract rather than treating every external
variable as semantically usable by default.

#### Proposed Module

Recommended future module:

```text
core/models_mo/external_dataset_bridge.py
```

The module should be pure and import-safe. It must not import or call FMPy,
PyFMI, OMPython, OpenModelica, `omc`, `core.scenarios` runners, or
`.experimentspec` infrastructure.

#### Proposed Contracts

Names may be refined in Phase 19, but the following concepts should remain
explicit and small.

##### `ExternalVariableBridgeSpec`

Maps one external outcome variable to one target table variable.

Suggested fields:

- `external_name`: exact variable name in `ExternalSimulationOutcome.values`;
- `target_name`: target variable name for the bridged dataset, stored in `VAR`;
- `role`: caller-declared role such as `observable`, `state_like`,
  `signal`, `controller_output`, `sensor`, `physiology`, or `unknown`;
- `source_unit`: expected source unit, if known;
- `target_unit`: requested target unit, if conversion is requested;
- `label`: target label for human-facing tables;
- `description`: optional description;
- `required`: whether a missing external variable is an error;
- `metadata`: mapping of variable-level provenance or annotations;
- `unit_policy`: `preserve`, `require_exact`, or future `convert`.

No external variable is semantically usable by PyxCybSim-style datasets unless
it appears in one of these mappings.

##### `ExternalTimeBridgeSpec`

Defines how external time is mapped to the target `TIME` column.

Suggested fields:

- `source`: default `outcome.t`;
- `target_column`: default `TIME`;
- `source_unit`: optional source time unit if declared;
- `target_unit`: optional target time unit if conversion is requested;
- `require_finite`: default true;
- `require_non_decreasing`: default true;
- `allow_repeated_times`: default true, because FMI event handling may repeat
  time points.

The default bridge may use `ExternalSimulationOutcome.t` as the `TIME` source,
but it must document and validate that choice.

##### `ExternalIdentityBridgeSpec`

Defines how external case identity is mapped to the target `ID` column.

Suggested fields:

- `source`: one of explicit case id, outcome metadata key, outcome provenance
  key, batch case order, or `CASE_IDX` fallback;
- `target_column`: default `ID`;
- `require_unique`: whether identities must be unique across outcomes;
- `allow_case_idx_fallback`: whether numeric case order may be used when no
  explicit identity is available;
- `metadata_source_keys`: optional metadata/provenance keys to search.

Ambiguous or missing identity must be diagnosed. The bridge should not silently
invent scientific subject IDs.

##### `ExternalDatasetBridgeSpec`

Defines a complete mapping from external outcomes or batches to one target
dataset artifact.

Suggested fields:

- `variables`: tuple of `ExternalVariableBridgeSpec`;
- `time`: `ExternalTimeBridgeSpec`;
- `identity`: `ExternalIdentityBridgeSpec`;
- `metadata_columns`: explicit case metadata keys to propagate;
- `required_metadata_columns`: metadata keys that must exist on every included
  outcome;
- `failure_policy`: `error`, `exclude`, or `include_diagnostics`;
- `table_shape`: primary `long`, optional future `wide`;
- `include_backend_columns`: default true;
- `include_model_columns`: default true;
- `provenance`: bridge-level provenance;
- `diagnostic_policy`: how bridge warnings/errors are reported.

##### `ExternalBridgedDatasetArtifact`

Represents the bridge output without becoming a scenario result.

Suggested fields:

- `long_table`: primary pandas DataFrame;
- `wide_table`: optional pandas DataFrame;
- `spec`: bridge spec used to build the artifact;
- `source_outcome_count`;
- `source_failure_count`;
- `diagnostics`: bridge and backend diagnostics;
- `provenance`: source and bridge provenance;
- `failures_table`: optional non-numeric table describing external failures.

##### `ExternalDatasetBridgeError`

Raised for unsafe, ambiguous, or unsupported bridge mappings.

Examples:

- missing required external variable;
- duplicate target variable name;
- missing time vector;
- non-finite or non-monotone time vector;
- unknown unit when conversion is requested;
- incompatible source and target units;
- heterogeneous source units without an explicit policy;
- missing required metadata column;
- ambiguous case identity;
- existing failure with `failure_policy="error"`;
- reserved target column collision.

#### Target Table Semantics

The primary target should be a long time-series table compatible with the
general conventions used by PyxCybSim dataset helpers:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
DESCRIPTION
ROLE
BACKEND
MODEL
<explicit metadata columns>
```

Required columns for Phase 19 should be:

- `CASE_IDX`;
- `ID`;
- `TIME`;
- `VAR`;
- `VALUE`;
- `UNIT`;
- `LABEL`.

`DESCRIPTION`, `ROLE`, `BACKEND`, `MODEL`, diagnostics references, and
metadata columns should be included when requested or when already available
without inventing meaning.

A wide table can be designed as a secondary artifact:

```text
CASE_IDX
ID
TIME
<one column per target variable>
<explicit metadata columns>
```

Wide output is convenient for plotting and some numerical functions, but long
output is the canonical bridge target because it preserves per-variable unit,
label, role, and provenance information more naturally.

#### Variable Mapping Policy

The bridge must enforce this rule:

```text
No external variable is semantically usable by PyxCybSim-style datasets unless
it is explicitly mapped.
```

For each variable, the caller must declare:

- external variable name;
- target variable name;
- role;
- source unit, if available;
- target unit, if conversion is requested;
- label or description;
- required or optional behavior;
- metadata propagation policy.

External FMI/OpenModelica metadata may suggest causality, variability, or unit,
but the bridge should treat those as evidence, not as a semantic decision.
Target names and roles come from the explicit bridge spec.

#### Time Handling

The default source for `TIME` is `ExternalSimulationOutcome.t`.

Validation rules:

- time vector must exist;
- it must be one-dimensional and finite;
- every included variable trajectory must have the same length;
- default monotonic policy is non-decreasing, not strictly increasing, because
  event handling may repeat time points;
- non-monotone time vectors should fail unless a future explicit policy allows
  a specific backend behavior;
- time unit conversion should be explicit and should fail when the source unit
  is unknown.

#### Identity Handling

The bridge should produce a stable `CASE_IDX` for row ordering and a stable
`ID` for case identity.

Recommended priority for `ID`:

1. explicit identity supplied to the bridge function;
2. case label from `ExternalSimulationOutcome.spec`;
3. configured metadata key, such as `case_id`;
4. configured provenance key;
5. `CASE_IDX` fallback only when the spec explicitly allows it.

Ambiguous identity is an error. External identities are not internal
`core.scenarios` case IDs and should not be treated as subjects, dosing arms,
or StudyPlan cases without a later domain-specific bridge.

#### Unit Handling

Unit policy must be conservative:

- preserve source unit strings exactly when no target conversion is requested;
- if `source_unit` is declared, compare it with outcome variable metadata and
  fail on mismatch unless the policy explicitly allows missing source metadata;
- if `target_unit` is declared, require a known source unit and a validated
  conversion path;
- reject incompatible source and target units;
- reject heterogeneous source units for the same target variable unless a
  target conversion policy resolves them;
- never invent units for missing metadata;
- do not hard-code PK-specific units or dimensions.

Phase 19 can start with `preserve` and `require_exact` policies. General unit
conversion should only be implemented if an existing project unit helper can be
used without coupling to scenario execution semantics.

#### Metadata, Diagnostics, and Provenance

Metadata propagation should be explicit:

- only requested metadata columns appear in the table;
- required metadata columns must exist on every included outcome;
- bridge-level provenance records the spec version, module, and mapping;
- outcome provenance remains available in the artifact metadata;
- backend diagnostics and external failures are preserved as diagnostics or a
  separate failure table, not as fake numeric observations.

Reserved table columns such as `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`,
`UNIT`, `LABEL`, `DESCRIPTION`, `ROLE`, `BACKEND`, and `MODEL` must not be
overwritten by metadata columns.

#### Handling `ExternalBatchResult`

For `ExternalBatchResult`, the bridge should consume successful outcomes and
handle failures by explicit policy.

Recommended failure policies:

- `error`: default for metric-ready datasets. Any failed external case raises
  `ExternalDatasetBridgeError`.
- `exclude`: successful outcomes are bridged; failures are preserved in
  artifact diagnostics/provenance.
- `include_diagnostics`: successful outcomes are bridged, and failures are
  emitted in a separate non-numeric failure diagnostics table.

Failures must not become internal `core.scenarios.FailedCase` objects. They
must not be represented as numeric rows with invented time or variable values.

#### Relationship to Downstream Metrics

The bridge enables downstream analysis by producing an explicit, validated
time-series table. Metrics should consume the resulting table through declared
columns such as `ID`, `TIME`, `VAR`, `VALUE`, and `UNIT`, or through a future
table artifact contract.

Phase 18 does not implement metrics and does not assume PK semantics. The same
bridge must be suitable for:

- observable trajectories;
- state-like trajectories;
- signal trajectories;
- controller outputs;
- sensor values;
- physiological variables;
- algebraic or event-driven outputs when represented as aligned trajectories.

PK-specific metrics, PKNCA/NONMEM exports, dose events, regimens, `CMT`, `EVID`,
`AMT`, and `RATE` are deliberately outside this bridge. A later pharmacometric
adapter would need a separate explicit mapping from external variables and
events to those domain concepts.

#### Non-Goals

Phase 18 does not add or design automatic conversion into:

- `core.scenarios.Case`;
- `core.scenarios.ResultCase`;
- `core.scenarios.FailedCase`;
- `core.scenarios.RunOutcome`;
- `core.scenarios.SimResult`;
- `core.scenarios.StudyPlan`;
- `.experimentspec` execution.

The bridge must not integrate with:

- `run_cases`;
- `run_plan`;
- `run_study`;
- `SimulationManager`;
- metrics execution;
- PKNCA;
- NONMEM;
- dose events or regimens;
- PyFMI;
- notebooks.

It must not inspect or modify `CybSim/`, and it must not call FMPy, OMPython,
OpenModelica, PyFMI, `omc`, or FMU runtime execution.

#### Phase 19 Implementation Proposal

Phase 19 should implement a minimal pure prototype under:

```text
core/models_mo/external_dataset_bridge.py
```

Recommended first contracts:

- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalDatasetBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- `ExternalDatasetBridgeError`.

Recommended first functions:

- `external_outcome_to_bridged_long_dataframe(...)`;
- `external_outcomes_to_bridged_long_dataframe(...)`;
- `external_batch_to_bridged_long_dataframe(...)`.

Minimal Phase 19 behavior:

1. Consume `ExternalSimulationOutcome` and `ExternalBatchResult` only.
2. Require explicit variable mappings.
3. Produce the canonical long table.
4. Validate missing variables, duplicate target names, trajectory lengths,
   time vector presence, non-decreasing time, case identity, reserved metadata
   columns, and required metadata columns.
5. Preserve explicit variable order from the bridge spec.
6. Preserve source units and labels.
7. Implement `preserve` and `require_exact` unit policies.
8. Reject requested unit conversion with a clear error unless a safe existing
   conversion helper is deliberately selected.
9. Preserve failures through `error`, `exclude`, or `include_diagnostics`
   policy without converting them to internal scenario failures.
10. Add pure tests using synthetic external outcomes and batch results.

Phase 19 should not modify `core.scenarios`, `.experimentspec`, notebooks,
metrics, PyFMI dependencies, or runtime backends.

#### Phase 19 Implementation Note

Phase 19 implemented the minimal pure prototype in
`core.models_mo.external_dataset_bridge`.

Implemented contracts:

- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalDatasetBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- `ExternalDatasetBridgeError`.

Implemented helpers:

- `external_outcome_to_bridged_long_dataframe`;
- `external_outcomes_to_bridged_long_dataframe`;
- `external_batch_to_bridged_long_dataframe`;
- `external_outcomes_to_bridged_dataset_artifact`;
- `external_batch_to_bridged_dataset_artifact`.

The prototype consumes `ExternalSimulationOutcome` and `ExternalBatchResult`
only. It emits the canonical long table, requires explicit variable mappings,
validates time vectors and identity policy, preserves explicit metadata
columns, and supports unit preservation or exact unit matching. General unit
conversion remains deferred because Phase 19 does not introduce a unit
conversion dependency or couple the bridge to scenario semantics.

Failures in `ExternalBatchResult` remain external. With `failure_policy="error"`
they stop bridging; with `failure_policy="exclude"` successful outcomes are
bridged while failures remain available on the original batch result. No
internal `core.scenarios.FailedCase`, `RunOutcome`, `SimResult`, `StudyPlan`,
or `.experimentspec` integration was added.

#### Phase 20 Hardening Note

Phase 20 hardened `core.models_mo.external_dataset_bridge` while preserving the
same external-only boundary.

Implemented hardening:

- safe explicit scalar unit conversion through the existing
  `core.ownSetting.units.convert_scalar_unit` helper;
- exact unit preservation when no target unit is requested;
- rejection of missing source units, incompatible units, and failed
  conversions;
- wide bridged tables from outcomes and external batch results;
- deterministic wide unit columns named `<TARGET_VAR>_UNIT`;
- external-only failure diagnostics tables for `ExternalBatchResult` failures;
- `ExternalBridgedDatasetArtifact` support for long, wide, failure, metadata,
  diagnostics, and provenance payloads.

The bridge still requires explicit variable mappings and still rejects
duplicate target variables, reserved metadata column collisions, invalid time
vectors, missing required metadata, and missing identity unless `CASE_IDX`
fallback is explicitly enabled.

Failure policy is:

- `error`: reject batches with failed external cases;
- `exclude`: bridge successful outcomes only;
- `diagnostics`: bridge successful outcomes and expose failed cases through a
  separate external diagnostics table.

No Phase 20 behavior converts external failures into internal
`core.scenarios.FailedCase`, and no Phase 20 helper calls FMPy, OMPython,
OpenModelica, PyFMI, `omc`, `.experimentspec`, or scenario execution code.

Remaining debt:

- no interpolation;
- no wide-table export/reload specialization beyond the existing table/export
  layers;
- no metrics execution;
- no domain-specific PK, NONMEM, PKNCA, dose-event, regimen, `CMT`, `EVID`,
  `AMT`, or `RATE` mapping.

#### Phase 21 Analysis Design Note

Phase 21 added `doc/pyxcybsim_external_timeseries_analysis_design.md` as the
downstream analysis design for bridged external tables.

The dataset bridge remains the required semantic boundary. Future external
metrics must consume `ExternalBridgedDatasetArtifact`, bridged long DataFrames,
or bridged wide DataFrames. They must not consume raw
`ExternalSimulationOutcome` or `ExternalBatchResult` objects directly unless
those objects are first routed through this bridge.

The planned analysis layer should preserve the bridge's explicit variable,
time, identity, unit, metadata, diagnostics, and failure policies. It should
support generic time-series metrics only at first, such as final value,
extrema, time of extrema, and trapezoidal AUC. PK-specific metrics,
PKNCA/NONMEM exports, dose/regimen semantics, scenario result conversion,
`.experimentspec`, PyFMI, notebooks, and runtime execution remain non-goals.

#### Phase 22B Tutorial Note

Phase 22B added notebook coverage for the explicit dataset bridge in:

- `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The notebook demonstrates caller-supplied external variable mappings, bridged
long and wide tables, external-only failure diagnostics, and downstream
generic metrics. It uses deterministic synthetic external outcomes for the
main workflow and does not depend on real FMU artifacts, FMPy, OpenModelica,
OMPython, PyFMI, internal scenario execution objects, or `CybSim/` contents.


## Source 12: PyxCybSim External .experimentspec Expansion Design

- Original path before consolidation: `doc/pyxcybsim_external_experimentspec_expansion_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_expansion_design.md`

### PyxCybSim External .experimentspec Expansion Design

Status: External Layer vNext Phase 14 design authority.

This document designs the next external `.experimentspec` expansion after the
Phase 13 CybSim/OpenModelica model-knowledge prototype. It is documentation
only. It does not implement parser, IR, validator, lowering, runner, dataset,
export, metrics, catalog, wrapper, tutorial, or Modelica-source changes.

#### 1. Scope

Phase 14 defines what a future Phase 15 fake-first prototype may expose
declaratively. The design is bounded by contracts that already exist in the
repository:

- external `.experimentspec` V1.1 single-run declarations;
- external `.experimentspec` V1.2 expression-input declarations through
  `EXTERNAL_INPUT_TRAJECTORIES`;
- direct OpenModelica wrapper specs in
  `core.models_mo.om_wrapper_registry`;
- table-first expression-input materialization and explicit wrapper binding;
- table-only PKNCA/NONMEM export declarations;
- optional real-runtime smoke evidence that remains outside ordinary sandbox
  validation;
- inert model-knowledge and capability descriptors in
  `core.models_mo.om_model_knowledge`.

The expansion must keep the external branch external:

```text
inputs -> compilation -> simulation -> datasets -> metrics
```

External declarations may be parsed, validated, lowered, prepared, and run
through explicit external entry points. They must not be silently converted to
internal scenario lowering, internal dynamic-input declarations, internal
dataset semantics, or metrics orchestration.

#### 2. Current Baseline

The implemented external baseline is:

- `VERSION: 1.1` with `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
  `EXTERNAL_VARIABLES`, optional `EXTERNAL_DOSE_SOURCES`, and optional
  `EXTERNAL_EXPORTS`;
- `VERSION: 1.2` as the gate for `EXTERNAL_INPUT_TRAJECTORIES`;
- `EXTERNAL_INPUTS` reserved and rejected;
- external specs rejected from internal `lower_experiment_spec(...)` and
  `run_experiment_spec(...)`;
- current direct OM input-trajectory support restricted to the table-first
  explicit-wrapper path;
- `dose_tables` used only for post-simulation table-only PKNCA/NONMEM exports,
  not solver inputs;
- Direct OM process-isolated parallel execution available only as an explicit
  Python API option, not declarative `.experimentspec` syntax;
- generated analytic wrappers available only as controlled, reviewable,
  opt-in artifacts, not automatic bindings.

The Phase 13 model-knowledge catalog adds validation evidence, not execution
authority. Its initial source-backed descriptors cover:

- `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, grounded in read-only
  `CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo`;
- `CombiTimeTableSmoke.TableSignal`, grounded in the checked-in explicit
  wrapper source and the default wrapper registry.

`CybSim/` remains a read-only source repository for future extraction. Phase 15
should consume the PyxCybSim-owned catalog descriptors; it should not inspect
or mutate `CybSim/` at runtime.

#### 3. Non-Goals

Phase 14 and the recommended Phase 15 subset do not authorize:

- raw `EXTERNAL_INPUTS` umbrella syntax;
- external use of internal `DYNAMIC_INPUT`;
- raw Modelica expressions or Python callables in specs;
- automatic generated-wrapper registration or binding;
- runtime Modelica source generation from `.experimentspec`;
- `CybSim/` source edits;
- OpenModelica metadata probes as mandatory validation;
- mandatory real FMU, OpenModelica, R/PKNCA, NONMEM, or PyFMI execution;
- Direct OM parallel syntax;
- PKNCA/NONMEM executable workflow syntax;
- stochastic execution declarations;
- conversion of external exports into internal dataset or metrics contracts.

#### 4. Affected Layers

Phase 14 changes documentation only.

The future Phase 15 implementation would be limited to the input/compilation
side of the external `.experimentspec` branch:

- parser and IR for accepted declarative fields;
- static validation of version gates and declaration shapes;
- model-bound validation against inert model knowledge and wrapper specs;
- external lowering metadata and fake-first request-preparation contracts;
- focused sandbox tests for parser, validator, model binding, lowering, and
  non-conversion guardrails.

Phase 15 should not change solver semantics, ZOH semantics, state-jump
semantics, time/event semantics, route-dependent PK interpretation, dataset
export semantics, or metrics logic.

#### 5. Proposed Declarative Surfaces

##### 5.1 Keep Current V1.1 Stable

`VERSION: 1.1` should keep its current behavior:

- `EXTERNAL_MODEL` identifies FMU or OpenModelica/direct OM models;
- `EXTERNAL_RUNTIME` defines a single-run grid plus scalar parameters, start
  values, safe backend options, and metadata;
- `EXTERNAL_VARIABLES` declares requested outputs;
- `EXTERNAL_DOSE_SOURCES` declares table/file/inline post-simulation dose
  sources for export use;
- `EXTERNAL_EXPORTS` declares table-only PKNCA/NONMEM export artifacts.

Phase 15 should not reinterpret V1.1 `dose_tables` as dynamic model inputs.

##### 5.2 Keep V1.2 As The External Expression-Input Gate

`VERSION: 1.2` should remain the gate for expression-input declarations:

- `EXTERNAL_INPUT_TRAJECTORIES`;
- `kind = expression`;
- `sample = simulation_grid`;
- `interpolation = piecewise_constant`;
- `extrapolation = hold`;
- explicit `wrapper_spec_id`;
- deterministic table materialization and explicit wrapper binding.

Phase 15 may strengthen validation and diagnostics for V1.2 expression inputs
by consulting model knowledge and wrapper capabilities. It should not broaden
the expression language, add discontinuity helpers, add linear interpolation,
or add generated-wrapper execution.

##### 5.3 Add Optional Model-Knowledge References

Phase 15 should add the smallest inert references needed for model-bound
diagnostics. The recommended first surface is an optional field under
`EXTERNAL_MODEL`:

```text
model_knowledge_id = cybsim.pbpk.pkmetricsone.bicmpk
```

This field is a validation hint and descriptor selector. It is not a runtime
backend selector and does not override `model_class`, `fmu_path`, or
`package_path`.

Validation rules:

- if present, the id must exist in `default_om_model_knowledge_catalog()`;
- when the descriptor has a `modelica_class`, it must match
  `EXTERNAL_MODEL.model_class` for OpenModelica/direct OM specs;
- if omitted, Phase 15 may attempt lookup by model class only when a unique
  descriptor exists;
- unknown ids produce model-bound diagnostics, not runtime fallback behavior;
- catalog metadata remains inert and JSON-like.

##### 5.4 Strengthen External Variable Diagnostics

For OpenModelica/direct OM specs with a resolved model descriptor, Phase 15
should validate `EXTERNAL_VARIABLES.source` against known descriptor variables
when available.

The validator should distinguish:

- known requested result/output variables;
- source-observed values that are not runtime binding capabilities;
- unsupported observed or dynamic targets;
- unknown variables not described by the descriptor.

Unknown variables should remain diagnosable. Phase 15 should not infer units or
output roles from names when the descriptor lacks evidence.

##### 5.5 Strengthen Parameter And Start-Value Diagnostics

`EXTERNAL_RUNTIME.parameters` and `EXTERNAL_RUNTIME.start_values` already lower
as scalar external runtime configuration. Phase 15 may validate them against
model knowledge when the descriptor records supported scalar override targets.

Recommended policy:

- known scalar override capabilities are accepted;
- known unsupported dynamic targets are errors with descriptor diagnostics;
- generated-wrapper-eligible targets are not accepted as scalar overrides;
- unknown targets are errors when `model_knowledge_id` is explicit;
- unknown targets may remain warnings or existing static behavior when no
  descriptor is selected, to preserve current external compatibility.

Phase 15 should not alter OpenModelica override semantics or claim that source
observations are parameters.

##### 5.6 Keep Wrapper Specs Explicit

`wrapper_spec_id` remains the concrete reviewed binding route for expression
inputs. Phase 15 should keep wrapper specs separate from model knowledge:

- model knowledge can say which target is supported or unsupported;
- wrapper capability can reference a wrapper spec id;
- wrapper binding resolves the concrete `OMWrapperSpec` before request
  preparation.

Generated-wrapper eligibility must be represented only as non-binding
diagnostic metadata. A future syntax such as `generated_wrapper_binding` should
remain reserved and rejected until a later design authorizes promotion rules,
artifact review requirements, and explicit binding semantics.

##### 5.7 Keep Export Descriptors Table-Only

`EXTERNAL_EXPORTS` and `EXTERNAL_DOSE_SOURCES` already represent table-only
PKNCA/NONMEM export declarations. Phase 15 may improve diagnostics by checking
that observation variables refer to declared external variables and that dose
sources remain table/file/inline post-simulation data.

Phase 15 should not add executable PKNCA/NONMEM syntax. Any future optional
runtime execution must consume the existing table-only artifacts through
separate execution descriptors/results, not mutate export metadata.

##### 5.8 Reserve Direct OM Backend Policy Syntax

Direct OM process-isolated parallel execution is implemented as an explicit
Python API option. Phase 15 should not expose it declaratively. A future
syntax such as:

```text
backend_policy:
  parallel_mode = process_isolated
```

should remain reserved until a later phase designs artifact ownership,
worker/process diagnostics, real-runtime preflight, and failure semantics for
external specs. Sequential remains the stable default.

#### 6. Parser And IR Plan For Phase 15

Recommended parser/IR additions:

- add optional `model_knowledge_id` to `ExternalModelRefDecl`;
- preserve current `VERSION: 1.1` and `VERSION: 1.2` gates;
- keep `EXTERNAL_INPUTS` reserved;
- keep internal sections rejected in external specs;
- do not add new top-level blocks unless a Phase 15 implementation proves a
  strong need after adding the optional model-knowledge reference.

The first Phase 15 slice should prefer fields on existing external blocks over
new blocks. This limits grammar drift while allowing stronger model-bound
diagnostics.

#### 7. Validation Plan

Static validation should continue to cover shape and version policy:

- required external sections;
- backend-specific required fields;
- safe runtime option allowlist;
- expression-input policy values;
- table-only export shape;
- reserved/forbidden syntax.

Model-bound validation should run after static validation succeeds and should
use only inert registries:

- `default_om_model_knowledge_catalog()`;
- `default_om_wrapper_registry()`.

The validator should report stable diagnostics for:

- unknown `model_knowledge_id`;
- mismatched descriptor model class;
- unknown or unsupported variable references;
- unsupported scalar override targets;
- source-observed values used as runtime binding targets;
- missing, unknown, unsupported, or class-mismatched wrapper specs;
- generated-wrapper eligibility being non-binding;
- attempts to use reserved generated-wrapper binding syntax.

The validation result should not import optional runtime backends and should
not execute OpenModelica, FMU tools, R, PKNCA, or NONMEM.

#### 8. Lowering And Fake-First Strategy

Phase 15 lowering should remain explicit and external:

- preserve lowered model, runtime, variables, dose sources, exports, and
  input trajectories;
- attach resolved model-knowledge metadata as inert provenance when available;
- attach resolved wrapper metadata only through explicit wrapper specs;
- prepare request-visible metadata for fake runners without requiring a real
  backend;
- keep generated-wrapper eligibility as diagnostic/provenance fields only.

Runtime behavior should stay unchanged unless Phase 15 adds tests proving a
metadata-only compatibility path. The safest acceptance slice is parser/IR,
validation, and lowered provenance for model-knowledge references, with no new
real execution route.

#### 9. Diagnostics

Diagnostics should use the same language throughout parser, validator,
model-bound validation, and lowering:

- "model knowledge" means inert descriptor evidence;
- "wrapper capability" means a known possible route, often referencing a
  wrapper spec id;
- "wrapper binding" means the concrete reviewed wrapper spec used for request
  preparation;
- "generated-wrapper eligible" means future-review metadata, not executable
  authority.

Recommended high-signal examples:

- unknown model descriptor id;
- descriptor class mismatch with `EXTERNAL_MODEL.model_class`;
- `desk.Dose.miV` is unsupported as a direct dynamic target and points to the
  known scalar `desk.Dose.m` diagnostic where applicable;
- `desk.Dose.oV` is source-observed and not runtime-ready;
- `combitimetable_smoke.table_signal` is the explicit table-wrapper binding
  route for `CombiTimeTableSmoke.TableSignal`;
- generated-wrapper candidates require explicit review and are not accepted by
  `.experimentspec` binding.

#### 10. Phase 15 Acceptance Criteria

Phase 15 is acceptable if it:

- adds optional model-knowledge references without changing existing V1.1
  behavior;
- keeps `VERSION: 1.2` expression-input behavior compatible with the existing
  X2-X6/W6 path;
- validates model-knowledge ids and class matches without optional runtimes;
- emits model-bound diagnostics for known, unknown, unsupported, and
  non-binding targets;
- preserves wrapper registry checks and explicit wrapper binding;
- records inert model-knowledge provenance in lowered external descriptors;
- keeps generated wrappers reserved/non-binding;
- proves external specs still cannot enter internal lowering/execution;
- proves `EXTERNAL_INPUTS`, internal `DYNAMIC_INPUT`, raw Modelica markers,
  Python callables, Direct OM parallel syntax, and executable PKNCA/NONMEM
  syntax remain rejected or unsupported.

Focused tests should extend, not replace:

- `tests/test_experiment_spec_external_parser.py`;
- `tests/test_experiment_spec_external_validator.py`;
- `tests/test_experiment_spec_model_binding.py`;
- `tests/test_experiment_spec_external_execution.py`;
- `tests/test_experiment_spec_external_input_trajectories.py`;
- `tests/test_om_model_knowledge.py`;
- `tests/test_om_wrapper_registry.py`.

#### 11. Explicit Exclusions For Phase 15

Phase 15 should not:

- edit `CybSim/` or Modelica wrapper source;
- execute OpenModelica in ordinary validation;
- introduce mandatory FMU/FMPy, R/PKNCA, NONMEM, or PyFMI dependencies;
- expose process-isolated Direct OM parallelism declaratively;
- auto-register or auto-bind generated wrappers;
- route PKNCA/NONMEM execution from `.experimentspec`;
- change dataset/export/metrics semantics;
- alter solver, ZOH, state-jump, time, event, or route-dependent PK
  interpretation.

#### 12. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 15 - External .experimentspec Expansion Prototype
```

Phase 15 should implement the minimal fake-first subset described here:
optional `EXTERNAL_MODEL.model_knowledge_id`, model-bound validation against
the inert catalog and wrapper registry, lowered provenance/request metadata,
and focused sandbox tests proving that current behavior and reserved future
routes remain guarded.


## Source 13: Phase 27 - External .experimentspec Integration Design

- Original path before consolidation: `doc/pyxcybsim_external_experimentspec_integration_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_integration_design.md`

### Phase 27 - External .experimentspec Integration Design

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

#### 1. Current .experimentspec Baseline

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

#### 2. Current External-Layer Baseline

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

#### 3. Design Goals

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

#### 4. Non-Goals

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

#### 5. Proposed External .experimentspec Syntax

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
  fmu_path: models/models_mo/fmu/ryu2022/Ryu2022.fmu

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

#### 6. IR Design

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

#### 7. Parser Design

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

#### 8. Validation Design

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

#### 9. Model Binding / External Binding Design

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

#### 10. Lowering Design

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

#### 11. Execution Design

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

#### 12. Dataset, Metrics, and Export Design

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

#### 13. Population Design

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

#### 14. Dose/Event Source Design for Exports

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

#### 15. Versioning and Compatibility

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

#### 16. Error and Diagnostic Policy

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

#### 17. Test Strategy for Phase 28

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

#### 18. Phase 28 Prototype Scope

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

#### 19. Debt Tracking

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

#### Mandatory Roadmap Decision After Phase 27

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

#### Phase 28 Prototype Implementation Note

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

#### Phase 29 Prototype Implementation Note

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

#### Phase 30 Tutorial Implementation Note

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


## Source 14: PyxCybSim External .experimentspec Runner Semantics

- Original path before consolidation: `doc/pyxcybsim_external_experimentspec_runner_semantics.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_experimentspec_runner_semantics.md`

### PyxCybSim External .experimentspec Runner Semantics

Status: External Layer vNext Phase 1B semantic and planning note. This
document clarifies current `VERSION: 1.1` external `.experimentspec`
execution without changing parser, IR, validation, lowering, runtime, or
backend behavior.

#### 1. Current Execution Route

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

#### 2. Runner Injection Meaning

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

#### 3. Meaning of dose_tables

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

#### 4. Model Configuration Versus Dynamic Inputs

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

#### 5. Current Tutorial Semantics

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

#### 6. Real FMU Runner Example Strategy

A real external `.experimentspec` FMU example should use:

```python
from core.models_mo.external_runner import run_fmu_external
```

as the injected `fmu_runner`. The repository currently contains a candidate
Ryu2022 FMU artifact:

```text
models/models_mo/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu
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

#### 7. Real Direct OM Runner Example Strategy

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

#### 8. Limitations and Non-Goals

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

#### 9. Roadmap Decision

Dose-table semantics are now explicit, real-runner examples are sufficiently
defined at the planning level, and the current fake-first tutorial remains
accurate. Complete real-backend `.experimentspec` examples would be useful, but
they are not required before the direct OM input trajectory prototype because
Phase 2 can use fake tests and optional marked real OM smoke.

Decision: continue to External Layer vNext Phase 2 rather than inserting a
Phase 1C real-backend example implementation phase.

Recommended next phase: External Layer vNext Phase 2 - Direct OM Input
Trajectory Prototype.


## Source 15: PyxCybSim External Layer Documentation Map

- Original path before consolidation: `doc/pyxcybsim_external_layer_documentation_index.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_documentation_index.md`

### PyxCybSim External Layer Documentation Map

Status: current navigation map after External Layer vNext Phase 16 final
closure audit and handoff.

This file is the first document to read when deciding which external-layer
document is authoritative. It does not replace the design documents; it
classifies them so the closed historical cycle, closed vNext planning,
technical traceability, implementation anchors, and pending work are not
confused. The compact active cross-topic summary lives in
`doc/design/pyxcybsim_active_design_notes.md`.

#### Current Status Snapshot

- Closed historical cycle: Phases 22F-32.
- Closed vNext planning authorities:
  `doc/pyxcybsim_external_layer_vnext_roadmap.md`,
  `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`,
  `doc/pyxcybsim_external_layer_future_technical_debt.md`, and this index.
- Current recommended next phase: none inside the closed expanded External
  Layer vNext block.
- Current expanded remaining roadmap: closed by Phase 16 final closure audit
  and handoff.
- Current out-of-scope items for this block: PyFMI productive backend support,
  automatic generated-wrapper binding, mandatory R/PKNCA, mandatory NONMEM
  real execution, Direct OM parallel as the default route, broad
  `EXTERNAL_INPUTS` syntax, and eventful/discontinuous expression helpers.
- Generated wrappers remain explicit, reviewable, provenance-tracked
  artifacts. They are not automatically registered, automatically selected, or
  used as default production bindings in this block.

#### Status Vocabulary

| Term | Meaning |
| --- | --- |
| `fake-first prototype` | Mandatory sandbox path uses fake/injected runners or fixture artifacts. It proves contracts without external runtimes. |
| `optional real smoke` | Marked, preflighted, skip-friendly evidence when R, PKNCA, OpenModelica, FMU tooling, or other external runtimes are available. It is not normal CI. |
| `opt-in productive route` | A real route can be used only when explicitly requested/configured. It must preserve the documented default behavior. |
| `mandatory route` | Required for ordinary validation or default behavior. The current external-layer runtime integrations avoid making real R/PKNCA, NONMEM, FMU, OpenModelica, or PyFMI mandatory. |

#### Inspected Scope

The current map covers the external-layer status, roadmap, design, tutorial,
and marker files under `doc/`, plus `MARKED_TESTS_MANIFEST.md`. The
2026-06-28 documentation cleanup archived closed reports and implemented
source roadmaps under `doc/archive/implemented_designs/2026-06-28/` and kept
active design notes under `doc/design/`.

#### Closed-Cycle Authorities

These files describe the closed Phases 22F-32 cycle or implementation/API
state that came out of it. They remain useful, but they are not the active
planning authority for the current vNext block.

| Document | Classification | Use now |
| --- | --- | --- |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md` | archived final handoff/status reference | Closure report for Phases 22F-32, implemented surfaces, validation history, and closed-cycle limitations. Its future sequence is superseded for active planning by the current vNext roadmap. |
| `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md` | historical traceability plus broad implementation roadmap | Long-form history from early external-model phases through Phase 32 and vNext kickoff notes. Use for why APIs were shaped this way, not as the current next-phase source. |
| `doc/pyxcybsim_external_model_api_status.md` | implementation/status reference | Intended-public external API inventory and dependency policy. It is a status reference, not the current roadmap. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md` | archived tutorial/book synthesis source | User-facing synthesis of implemented architecture, examples, limitations, and future-book placement. Current reader-facing text is in `book/chapters/10_modelica_integration.tex` and `book/chapters/11_experimentspec_dsl.tex`. |
| `MARKED_TESTS_MANIFEST.md` | test marker/status reference | Marker and optional-runtime boundary record. It distinguishes sandbox validation from optional runtime smoke coverage. |

#### Closed vNext Authorities

| Document | Classification | Use now |
| --- | --- | --- |
| `doc/pyxcybsim_external_layer_vnext_roadmap.md` | closed vNext planning authority | Canonical phase ordering and Phase 16 closure classification for the expanded external-layer block. |
| `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md` | closed vNext planning authority for W/X expression-input work | Canonical W0-W7 and X1-X12 status, Phase 16 post-closure handoff, and no-following-phase guard. |
| `doc/pyxcybsim_external_layer_future_technical_debt.md` | current future-debt authority | Canonical open-work register after Phase 16 closure; future work requires a new explicit roadmap or task. |
| `doc/pyxcybsim_external_layer_documentation_index.md` | current navigation authority | This file. It classifies which documents to read for closed-cycle status, vNext planning, implementation traceability, and pending work. |

#### Current Technical Design Authorities

These documents are implementation/design authorities for their specific
contracts. They can contain historical phase notes, but their contract sections
remain useful traceability.

| Area | Document | Classification | Current reading rule |
| --- | --- | --- | --- |
| Direct OpenModelica runtime | `doc/pyxcybsim_direct_openmodelica_runtime_design.md` | implementation/technical design authority | Direct OM execution remains explicit and external. Result extraction is conservative. |
| Direct OM metadata/result files | `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md` | implementation/technical design authority | Metadata/result-file extraction remains conservative and fake-tested first. |
| Direct OM options/case/batch | `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md` | implementation/technical design authority | Sequential case/batch behavior is implemented and remains the stable default; Phase 11O adds explicit optional process-isolated real parallel execution. |
| Direct OM input trajectories | `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md` | current vNext technical design authority | Table/input trajectories require explicit wrappers and do not imply arbitrary model input support. |
| Direct OM wrappers and generated wrapper evidence | `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md` | current technical design and proof record | W0-W7/X8-X12 wrapper, generated-artifact, review, and smoke evidence. Generated wrappers are not auto-registered or auto-bound. |
| Explicit Modelica wrapper authoring | `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` | expert-facing documentation and book-source guide | Phase 15W guide for safe explicit wrapper control routes, wrapper capability metadata, diagnostics, anti-patterns, process-isolated Direct OM considerations, `.experimentspec` relationship, and future-only automatic generated-wrapper binding prerequisites. |
| Direct OM parallel safety | `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md` | current technical design authority | Sequential default is stable. The implemented real parallel route is opt-in and process-isolated; thread/shared-session parallelism remains rejected. |
| CybSim/OpenModelica model knowledge | `doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md` | current vNext technical design authority | Phase 12 design plus Phase 13 implementation status for inert model knowledge/capability descriptors. `CybSim/` is the primary read-only source repository; model knowledge, wrapper capability, and wrapper binding remain separate. |
| External `.experimentspec` expansion | `doc/pyxcybsim_external_experimentspec_expansion_design.md` | current vNext technical design authority | Phase 14 design for optional model-knowledge references, model-bound diagnostics, explicit wrapper-spec use, table-only export preservation, and reserved generated-wrapper binding routes. It authorizes no parser/runtime behavior by itself. |
| External expression inputs | `doc/pyxcybsim_external_model_expression_inputs_design.md` | current design contract | `VERSION: 1.2`, `EXTERNAL_INPUT_TRAJECTORIES`, no external `DYNAMIC_INPUT`, no raw Modelica, no Python callables. |
| External dataset bridge | `doc/pyxcybsim_external_dataset_bridge_design.md` | implementation/technical design authority | External outcomes become explicit bridged tables; they are not internal scenario results. |
| External time-series metrics | `doc/pyxcybsim_external_timeseries_analysis_design.md` | implementation/technical design authority | Generic metrics consume bridged tables. PK-specific PKNCA/NONMEM metrics remain separate. |
| External stochastic populations | `doc/pyxcybsim_external_stochastic_population_design.md` | current technical design authority | Materialization-first contracts plus vNext fake-first execution prototype. |
| External PKNCA/NONMEM export and R/PKNCA bridge | `doc/pyxcybsim_external_pknca_nonmem_export_design.md` | current technical design authority | Table-only exports, Phase 9 fake-first R/PKNCA bridge, Phase 10 NONMEM workflow design, and Phase 11 fake-first NONMEM prototype. Real NONMEM execution remains pending. |
| External `.experimentspec` V1.1 | `doc/pyxcybsim_external_experimentspec_integration_design.md` | implementation/technical design authority | Current V1.1 external branch, parser/IR/validation/lowering/execution boundary. It is not the future Phase 14/15 expansion design. |
| External `.experimentspec` runner semantics | `doc/pyxcybsim_external_experimentspec_runner_semantics.md` | current semantic planning note | Clarifies runner injection, `dose_tables`, and why dose tables are exports, not solver inputs. |
| External population/ensemble | `doc/pyxcybsim_external_population_ensemble_design.md` | historical design, implemented traceability | Earlier deterministic external population/ensemble design. |
| External scenario adapter boundary | `doc/pyxcybsim_external_model_scenario_adapter_design.md` | historical traceability | Useful for why external workflows remain standalone by default. |
| Early CybSim/OpenModelica access | `doc/pyxcybsim_cybsim_openmodelica_access_roadmap.md` | historical traceability | Early access roadmap, superseded for current sequencing by the vNext roadmap. |

#### Implementation Anchors

The following code/test paths are listed only to orient readers. This index
does not authorize edits to runtime code.

| Capability | Anchors |
| --- | --- |
| Direct OM runtime, sequential case/batch, and opt-in process-isolated batch | `core/models_mo/om_runtime.py`, `core/models_mo/om_external_runner.py`, `tests/test_om_runtime.py`, `tests/test_om_external_runner.py`, `tests/test_om_external_runner_process_isolated_real_smoke.py` |
| Direct OM input trajectories and wrapper specs | `core/models_mo/om_input_trajectories.py`, `core/models_mo/om_wrapper_registry.py`, `tests/test_om_input_trajectories.py`, `tests/test_om_wrapper_registry.py` |
| CybSim/OpenModelica model knowledge catalog | `core/models_mo/om_model_knowledge.py`, `tests/test_om_model_knowledge.py` |
| Generated wrapper artifacts and review/evidence helpers | `core/models_mo/wrapper_generation.py`, `core/models_mo/expression_wrapper_generation.py`, `core/models_mo/expression_wrapper_equivalence.py`, `core/models_mo/expression_wrapper_binding.py` |
| External outcomes, datasets, exports, and metrics | `core/models_mo/external_adapter.py`, `core/models_mo/external_dataset_bridge.py`, `core/models_mo/external_exports.py`, `core/models_mo/external_timeseries_metrics.py` |
| External stochastic execution prototype | `core/models_mo/external_stochastic_population.py`, `tests/test_external_stochastic_population.py` |
| Table-only PK exports and optional PKNCA/NONMEM execution bridges | `core/models_mo/external_pk_exports.py`, `core/models_mo/external_pknca_execution.py`, `core/models_mo/external_nonmem_execution.py`, `tests/test_external_pk_exports.py`, `tests/test_external_pknca_execution.py`, `tests/test_external_pknca_execution_real_smoke.py`, `tests/test_external_nonmem_execution.py` |
| External `.experimentspec` V1.1 and W6/W7 expression-input path | `core/scenarios/experiment_specs/external_execution.py`, `core/scenarios/experiment_specs/external_input_trajectories.py`, `tests/test_experiment_spec_external_execution.py`, `tests/test_experiment_spec_external_input_trajectories.py` |

#### Tutorial And Book Sources

| Source | Classification | Use now |
| --- | --- | --- |
| `experiments/tutorial/external_experimentspec_single_run_example.experimentspec` and `experiments/tutorial/external_experimentspec_single_run_demo.py` | tutorial/book synthesis source | Minimal fake-first external V1.1 example. |
| `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py` and `.ipynb` | tutorial/book synthesis source | W6 table-first expression-input `.experimentspec` path, with W7 optional runtime smoke. |
| `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` and `.ipynb` | optional real smoke/tutorial source | Scalar override smoke, not table-file input trajectory proof. |
| `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py` and `.ipynb` | optional real smoke/tutorial source | Explicit `CombiTimeTable` wrapper proof when real OpenModelica is available. |
| `experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py` | optional real smoke/tutorial source | X10 generated analytic wrapper runtime evidence. |
| `experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py` | optional real smoke/tutorial source | X12 reviewed-binding runtime evidence. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md` | archived tutorial/book synthesis source | Coherent user-facing source for the book/manual integration pass. Current reader-facing text is in the book chapters. |
| `doc/pyxcybsim_explicit_modelica_wrapper_authoring_guide.md` | expert/book synthesis source | Phase 15W source material for a future explicit Modelica wrapper authoring chapter. |

#### Historical Or Superseded Documents

| Document set | Classification | Current reading rule |
| --- | --- | --- |
| `doc/archive/experimentspec_dev_notes/*.md` | archived historical traceability or superseded | Internal DSL development notes. Not external V1.1 or vNext authority. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_handoff_report.md` | archived final/status reference for internal `.experimentspec` V1.0 | Useful to distinguish internal V1.0 from external V1.1. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md` | archived historical traceability | Version-discipline background only. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md` and `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md` | archived book compilation traceability | Not external-layer roadmap authorities. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_sources_bundle_repo_wide_audit.md` | archived unrelated status/audit reference | Mentions categories such as Modelica, PKNCA, and NONMEM, but is not an external-layer design authority. |

#### Current Deferred Debt Snapshot

Pending inside the expanded current block:

- None. Phase 16 closed the expanded External Layer vNext block.

Intentionally outside the current block unless a later roadmap approves them:

- PyFMI productive backend support.
- Automatic generated-wrapper binding.
- Mandatory R/PKNCA execution.
- Mandatory or default NONMEM real execution.
- Direct OM parallel execution as the default route.
- `EXTERNAL_INPUTS` umbrella syntax.
- Eventful/discontinuous expression helpers.
- Silent unit conversion or treating export dose tables as solver inputs.

#### Clarified Current Claims

- The Phases 22F-32 external-layer cycle is closed.
- Phase 10 NONMEM workflow design is complete as documentation-only design.
- Phase 11 NONMEM workflow prototype is complete as a fake-first Python API.
- Phase 11R optional real R/PKNCA smoke is complete as marked, preflighted
  runtime evidence over the guarded Phase 9 `PKNCAClient` backend.
- Phase 11O optional real Direct OM process-isolated parallel execution is
  complete as an explicit opt-in API plus marked, preflighted runtime smoke.
- Phase 12 CybSim/OpenModelica model knowledge design is complete as
  documentation-only design.
- Phase 13 CybSim/OpenModelica model knowledge prototype is complete as an
  import-safe inert descriptor/catalog module plus sandbox tests.
- Phase 14 external `.experimentspec` expansion design is complete as a
  documentation-only design.
- Phase 15 external `.experimentspec` expansion prototype is complete as a
  fake-first parser/IR/model-bound validation/lowering provenance slice.
- Phase 15W explicit Modelica wrapper authoring guide is complete as
  documentation/book-source material.
- Phase 16 final closure audit and handoff is complete. No further phase is
  currently recommended inside this expanded vNext block.
- W6/W7 do not make OpenModelica mandatory and do not broaden runtime
  behavior beyond the narrow table-first expression-input path.
- Direct OM real parallel execution is implemented only as an opt-in
  process-isolated route. Sequential execution remains the stable default.
- PyFMI is out of the current block as a productive backend.
- Automatic generated-wrapper binding is not implemented. Phase 13 records
  generated-wrapper eligibility as non-binding metadata only.
- R/PKNCA real execution is optional smoke evidence, not mandatory validation.
- NONMEM has a fake-first workflow prototype. Real execution and licensing
  constraints remain future-only.
- External `.experimentspec` V1.1 exists. Phase 14 designs broader external
  expansion, and Phase 15 prototypes only the accepted fake-first subset
  using model knowledge/capability evidence without turning it into automatic
  runtime binding.

#### Recommended Future Documentation Consolidation

No files were archived, moved, or deleted in this cleanup. Future cleanup could
reduce fragmentation safely by:

- keeping this index as the single navigation entry point;
- adding short supersession notices to any old phase document with a stale
  "recommended next phase" section;
- moving only clearly obsolete planning notes into `doc/archive/` after all
  references are updated;
- consolidating repeated active roadmap prose into
  `doc/pyxcybsim_external_layer_vnext_roadmap.md` and linking to it instead of
  repeating the same phase order in multiple documents;
- leaving detailed technical design documents in place as traceability records,
  because they contain implementation rationale that should not be flattened
  into the roadmap.


## Source 16: PyxCybSim External Layer Future Technical Debt

- Original path before consolidation: `doc/pyxcybsim_external_layer_future_technical_debt.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_future_technical_debt.md`

### PyxCybSim External Layer Future Technical Debt

Status: current future-version debt register after External Layer vNext
Phase 16 final closure audit and handoff.

This document records external-layer work that remains intentionally deferred.
None of the items below were implemented in Phase 31. The current book
documentation can proceed with these limitations because they are explicit,
tested guardrails rather than hidden behavior.

Current sequencing note: Phase 15, Phase 15W, and Phase 16 are complete. The
expanded External Layer vNext block is closed. Future work should start from a
new explicit roadmap or implementation request.

#### Debt Register

| Debt item | Current status | Why deferred | Blocking for current book docs? | Likely future phase/version | Technical risks | Suggested validation strategy |
| --- | --- | --- | --- | --- | --- | --- |
| Direct OM input trajectories | Phase 2 implements explicit scalar trajectory contracts, deterministic CSV table writing, and prepared-only case/request provenance. Phase 2B adds a Modelica text table writer and explicit wrapper parameter override mapping. Phase 2C proves real table-file consumption for `CombiTimeTableSmoke.TableSignal`. Phase W0 audits the scalar override versus wrapper boundary. Phase W1 adds the internal wrapper registry/spec IR. Phase W2 makes explicit table-file wrapper specs first-class Direct OM case/request targets. Phase 3 defines the parallel-safety policy for runtime-active table artifacts. Phase 4 adds fake-first artifact-isolation diagnostics while preserving sequential execution. Phase X1 records the expression-input table-first contract. Phase X2 adds parser/IR support for inert `VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`. Phase X3 adds static/model-bound validation for expression input policies, dimensions, source units, and wrapper specs. Phase X4 adds inert backend-neutral lowering metadata and runtime guardrails. Phase X5 evaluates trusted expression ASTs and materializes deterministic `modelica_text` table artifacts. Phase X6 binds those materialized artifacts to explicit Direct OM wrapper requests through caller-owned `OMInputTrajectoryFile` objects and wrapper file/table parameter overrides. Phase X7 adds fake-first tutorial/notebook visibility for that materialize-then-bind path. Phase W4 adds optional deterministic wrapper artifact generation under controlled output roots. Phase X8 adds optional deterministic analytic expression wrapper artifacts for trusted inert ASTs under controlled output roots. Phase X9 adds fake-first analytic-vs-table equivalence review reports for approved smooth expressions. Phase X10 adds an optional guarded real-runtime smoke for one reviewed generated analytic wrapper artifact. Phase X11 adds a fake-first reviewed-binding contract that prepares inspectable Direct OM case/request metadata for caller-owned X8/X9/X10 analytic wrapper bundles. Phase X12 adds optional guarded real-runtime evidence for one X11-prepared reviewed binding request path. Phase W5 consolidates the tutorial/book-ready classification of scalar override, explicit wrapper/table input, table-first expression input, generated wrapper, review, binding, and runtime-evidence paths. Phase W6 opens the fake-first `.experimentspec` execution gate for the table-first X5/X6 explicit-wrapper path with explicit artifact ownership. Phase W7 adds optional guarded real-runtime evidence for that same W6/X5/X6 explicit-wrapper path. | Time-varying inputs remain Modelica-model specific. Phase 2C proves one explicit generic wrapper path, not arbitrary model consumption. W2/X6/W6 bind explicit wrapper specs; W4/X8-generated wrappers, X9 reports, X10 smoke reports, and X11 reviewed bindings are optional review/evidence/binding artifacts and are not automatically registered, bound through `.experimentspec`, or executed. Phase 4 does not implement real Direct OM parallel execution. X6/X7/W4/X8/X9/X10/X11/X12/W5/W6/W7 do not make OpenModelica execution mandatory. | No. Tutorial visibility, deterministic wrapper artifact generation, optional analytic wrapper generation, fake-first equivalence review, optional real-runtime smoke evidence, explicit reviewed-binding request preparation, optional reviewed-binding runtime evidence, tutorial/book-ready classification, the W6 fake-first `.experimentspec` integration gate, and W7 guarded `.experimentspec` table-first runtime evidence are implemented. | Later Direct OM input/table hardening only if broader model-specific needs justify it. | Silent interpolation, unit, event, or ZOH semantic changes if table artifacts are mistaken for active inputs in arbitrary models; future concurrency could corrupt active table/result artifacts if isolation diagnostics are bypassed. | Keep fake table-writer, registry, wrapper-binding, wrapper-generation, equivalence-review, mapping, validation, tutorial, reviewed-binding, W6 runner, W7 optional runtime-smoke, and parallel-safety tests; keep optional marked real OM wrapper smokes; require explicit wrapper/model contracts and per-case artifact isolation for any broader trajectory binding. |
| External input tables | Partially covered by Phase 2/2B/2C direct OM trajectory artifacts: CSV audit/debug files, Modelica text wrapper files, one explicit `CombiTimeTable` wrapper smoke, and the X6 caller-owned table binding path for materialized expression inputs. General external table workflows are not implemented. | Needs cleanup policy, multi-column schemas, broader caller-owned file reuse, and backend-specific consumption contracts beyond the current Direct OM wrapper path. | No. Current support is one direct OM scalar trajectory wrapper path plus explicit expression-table wrapper request binding. | Broader table workflows later. | Caller-owned file deletion, stale file references, inconsistent table schemas. | File-ownership tests, cleanup diagnostics, Windows lock tests, schema validation tests, Modelica table-format fixture tests. |
| `CombiTimeTable` workflows | Phase 2C adds `CombiTimeTableSmoke.TableSignal`, a guarded real OpenModelica smoke, and string `-override` hardening for `inputFileName`/`inputTableName`. Phase W1 registers that wrapper as `combitimetable_smoke.table_signal`. Phase W2 allows Direct OM case/request preparation to target that wrapper spec explicitly. Phase 3 requires any future concurrent execution to isolate generated table files per case. Phase 4 fake-tests that policy through validation diagnostics. Phase X1 records the expression-input contract that will later lower to this table/wrapper path. Phase X2 adds inert parser/IR declarations that can name a wrapper spec id. Phase X3 validates wrapper spec ids and the built-in `combitimetable_smoke.table_signal` target without binding or executing it. Phase X4 lowers wrapper metadata into inert external expression-input descriptors. Phase X5 materializes deterministic expression-input table artifacts that retain wrapper metadata. Phase X6 binds those artifacts to the explicit wrapper request path without mandatory backend execution. Phase X7 documents the path through a fake-first script/notebook. Phase W4 adds optional deterministic `CombiTimeTable`-style wrapper artifact generation. Phase X8 adds separate optional analytic expression wrapper artifact generation. Phase X9 adds fake-first review reports for analytic-vs-table equivalence on approved smooth grids. Phase X10 adds a guarded real OM smoke for one reviewed analytic wrapper artifact. Phase X11 adds fake-first reviewed binding for caller-owned analytic wrapper bundles. Phase X12 adds optional guarded real-runtime evidence for one reviewed binding request path. Phase W5 adds book-ready example classification. Phase W6 executes the table-first `.experimentspec` path through the same explicit wrapper contract with fake runner coverage. Phase W7 adds optional guarded real-runtime evidence for that same `.experimentspec` wrapper path. Phase 2R's `biCmpPK` smoke remains scalar override coverage, not a `CombiTimeTable` proof. | Broader workflows require explicit Modelica wrapper or component contracts and interpolation/event semantics. W4/X8 artifacts, X9 reports, X10 smoke reports, and X11 reviewed bindings still require explicit review and opt-in binding/execution decisions before production use. | No. The generic proof gap is closed, W2 binding is fake-tested, Phase 4 covers artifact-isolation diagnostics, X4 lowers the source/wrapper contract inertly, X5 materializes table artifacts, X6 binds them to request-visible wrapper parameters, X7 exposes the path in tutorial form, W4/X8 cover deterministic wrapper artifacts, X9 covers fake-first equivalence reports, X10 covers one optional real-runtime analytic wrapper smoke, X11 covers fake-first reviewed request preparation, X12 covers optional reviewed-binding runtime evidence, W5 covers tutorial/book-ready classification, and W6 covers fake-first `.experimentspec` execution through the explicit wrapper path, with W7 optional real-runtime evidence for that same path. | Phase 5 external export hardening. | Hidden Modelica structural assumptions, discontinuity behavior, generated-source review gaps, and concurrent artifact collisions. | Optional marked real OM smokes with the generic wrapper and reviewed analytic wrapper, plus fake registry/mapping/request, wrapper-generation, equivalence-review, reviewed-binding, validation, tutorial, W6 runner, and parallel-safety tests that remain in sandbox. |
| Wrapper registry/spec IR | Implemented in Phase W1 as `core.models_mo.om_wrapper_registry` with specs for scalar parameter overrides, explicit table-file wrappers, unsupported dynamic targets, result mappings, and a default registry entry for `CombiTimeTableSmoke.TableSignal`. Phase W2 uses those specs in Direct OM case/request preparation. Phase 3 requires wrapper metadata to cross any future worker boundary. Phase 4 preserves W2 wrapper metadata while adding process-isolated prototype diagnostics. Phase X1 records how expression inputs must bind through wrapper specs in later phases. Phase X2 can preserve a `wrapper_spec_id` in inert external input trajectory declarations. Phase X3 resolves wrapper ids during model-bound validation and rejects missing, unknown, unsupported, mismatched, or target-incompatible wrapper specs. Phase X4 records resolved wrapper metadata during inert external expression-input lowering. Phase X5 carries that metadata into materialized table artifacts. Phase X6 requires the registry spec again when binding materialized tables to Direct OM wrapper cases. Phase X7 exposes the registry-bound path in a tutorial without making it public API. Phase W4 keeps generated-wrapper artifacts separate from the registry. Phase X8 keeps generated analytic wrapper artifacts separate from the registry as well. Phase X9 keeps analytic equivalence reports separate from the registry. Phase X10 keeps analytic runtime smoke reports separate from the registry. Phase X11 keeps reviewed analytic wrapper bindings separate from automatic registry insertion. Phase X12 keeps reviewed-binding runtime evidence separate from automatic registry insertion. Phase W5 keeps tutorial classification separate from registry stabilization. Phase W6 uses the internal registry through X6 binding and Phase W7 uses that same path for optional runtime evidence, but the registry still is not stabilized as public API. | The registry remains internal and is not exported as public API. It does not generate wrappers; W4/X8 generation, X9 review, X10 smoke, and X11 reviewed binding are separate opt-in artifact/review/evidence/binding helpers. Phase X6/W6 creates fake-tested request bindings but does not execute OpenModelica as a mandatory path. Phase 4 is fake-first and does not execute real parallel OpenModelica. | No for current demos; tutorial visibility, W4/X8 artifact generation, X9 review, X10 optional smoke evidence, X11 reviewed-binding request preparation, X12 optional reviewed-binding runtime evidence, W5 classification, W6 fake-first `.experimentspec` runner integration, and W7 optional runtime evidence are implemented. | Phase 5 external export hardening. | Ambiguous diagnostics if future runtime code bypasses registry provenance; accidental treatment of arbitrary variables as overridable if future expression phases skip wrapper binding checks; accidental auto-registration of generated wrappers without review. | Pure sandbox tests for registry specs plus W2/X6/W6 fake runner tests proving wrapper class selection, original-versus-wrapper provenance, unsupported target diagnostics, X2 parser/IR tests, X3 model-binding tests, Phase 4 parallel-safety diagnostics, X7 tutorial helper tests, W4/X8 wrapper-generation tests, X9 equivalence-review tests, X10 optional runtime smoke tests, X11 reviewed-binding tests, and X12 and W7 optional runtime smoke tests. |
| CybSim/OpenModelica model knowledge and capabilities | Phase 12 adds `doc/pyxcybsim_cybsim_openmodelica_model_knowledge_design.md`. Phase 13 adds `core/models_mo/om_model_knowledge.py` and `tests/test_om_model_knowledge.py`, with import-safe inert descriptors, source-backed fixture catalog entries for `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` and `CombiTimeTableSmoke.TableSignal`, evidence/confidence metadata, wrapper capability references, unsupported-target diagnostics, source hashes, and generated-wrapper eligibility kept non-binding. Phase 14 adds `doc/pyxcybsim_external_experimentspec_expansion_design.md`, which defines how broader external `.experimentspec` expansion should use the inert catalog and wrapper registry as validation evidence only. Phase 15 wires that catalog into fake-first external `.experimentspec` parser/IR/model-bound validation/lowering provenance through optional `EXTERNAL_MODEL.model_knowledge_id`. Phase 16 audits that the catalog remains internal, inert, and separate from concrete wrapper binding. | Broader productive use still requires explicit future design for any new runtime binding. | No. Existing explicit APIs, wrapper specs, the inert catalog, and the Phase 15 fake-first declarative validation path are usable without broader runtime syntax. | Post-vNext follow-up only if broader model-specific runtime binding is requested. | Declarative syntax could promise unsupported targets; generated-wrapper eligibility could be confused with automatic binding; OpenModelica metadata drift could create false certainty; future source extraction from `CybSim/` could accidentally mutate or overinterpret source. | Keep fixture-first descriptor tests, JSON-like metadata tests, wrapper-registry consistency tests, unsupported-target diagnostics, read-only `CybSim/` source inspection, model-bound `.experimentspec` diagnostics, and optional marked OpenModelica metadata probes only when explicitly designed. |
| External expression inputs | Phase X1 adds `doc/pyxcybsim_external_model_expression_inputs_design.md` and records the future `VERSION: 1.2` source gate, canonical `EXTERNAL_INPUT_TRAJECTORIES` section, reserved `EXTERNAL_INPUTS` name, external `DYNAMIC_INPUT` rejection, inert expression AST boundary, table-first lowering policy, explicit wrapper requirement, provenance, diagnostics, and X2-X6 test matrix. Phase X2 implements parser/IR support for inert `ExternalInputTrajectoryDecl` declarations and keeps reserved/forbidden syntax rejected. Phase X3 validates policies, expression symbols/functions, dimensional arguments, source-unit compatibility, and Direct OM wrapper-spec/model-bound contracts. Phase X4 lowers validated expression-input declarations to inert backend-neutral descriptors. Phase X5 evaluates the trusted inert AST on the declared simulation grid and materializes deterministic `modelica_text` table artifacts. Phase X6 binds materialized artifacts to explicit Direct OM wrapper cases/requests with fake runner coverage. Phase X7 adds guarded tutorial/notebook visibility. Phase W4 adds deterministic generated-wrapper artifacts but no automatic binding or runtime execution. Phase X8 adds deterministic analytic expression wrapper artifacts for trusted inert ASTs, still without automatic binding or runtime execution. Phase X9 adds deterministic fake-first review reports comparing approved analytic wrapper semantics against table-materialization semantics. Phase X10 adds optional real-runtime smoke evidence for one reviewed analytic wrapper. Phase X11 adds explicit fake-first reviewed binding metadata and Direct OM case/request preparation for caller-owned X8/X9/X10 bundles. Phase X12 adds optional guarded runtime evidence for one X11-prepared reviewed binding request path. Phase W5 adds book-ready tutorial classification and report-shape clarity. Phase W6 adds the fake-first `.experimentspec` execution gate for the table-first X5/X6 explicit-wrapper path. Phase W7 adds optional guarded real-runtime evidence for that same table-first path. | OpenModelica mandatory execution, automatic generated-wrapper binding, and production/default runtime use of analytic generated wrappers remain intentionally deferred. | No. The source, IR, static validation, model-bound validation, lowering, evaluator, table materialization, explicit wrapper request binding, tutorial visibility, W4/X8 artifact generation, X9 equivalence-review gate, X10 optional smoke gate, X11 reviewed-binding gate, X12 reviewed-binding runtime evidence gate, W5 tutorial classification, W6 fake-first runner integration, and W7 optional real-runtime evidence are implemented. | Phase 5 external export hardening. | Grammar drift, accidental reuse of internal `DYNAMIC_INPUT`, hidden callable execution, premature runtime promises, treating generated wrappers as automatically executable, or bypassing explicit review/binding before analytic-wrapper use. | Parser/IR tests cover `VERSION: 1.2`, `EXTERNAL_INPUT_TRAJECTORIES`, reserved `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT`, Python callable markers, and raw Modelica markers; validator/model-binding/materialization/binding/tutorial/W6 runner tests cover approved policies, dimensional checks, unit compatibility, wrapper-spec diagnostics, deterministic table writing, non-finite rejection, request-visible file/table overrides, explicit artifact ownership, and fake-first execution provenance; W4/X8 tests cover deterministic generated wrapper artifacts; X9 tests cover deterministic equivalence reports; X10 tests cover optional runtime pass/skip behavior; X11 tests cover reviewed binding metadata validation and request preparation; X12 tests cover optional reviewed-binding runtime pass/skip report shape. |
| Direct OM parallel execution | Phase 11O implements an explicit optional `parallel_mode="process_isolated"` Direct OM batch path. Sequential execution remains the stable default. Thread/shared-session OpenModelica parallelism is still rejected. The historical `process_isolated_prototype` mode remains validation-only. The real path uses one worker process and one backend/session per concurrent case, deterministic declared-case ordering, structured partial failures, per-case working directories/result prefixes, provenance-visible runtime-active table files, and an optional marked real OpenModelica smoke. | Broader production hardening such as timeout/cancellation policy, shared read-only artifact contracts, performance tuning, and declarative exposure remain deferred. | No. The opt-in API and optional smoke are enough evidence for the current block; ordinary validation remains sandbox/fake-first. | Later operations hardening only if user workflows need broader parallel throughput or declarative orchestration. | Session races if callers bypass process isolation, result-file collisions if per-case directories are not used, compiler state mutation, Windows cleanup locks, and slow or environment-dependent real runtime tests. | Keep sequential default tests, fake process-boundary tests, duplicate directory/result-prefix diagnostics, shared-backend rejection tests, optional marked process-isolated Direct OM smoke, and no `.experimentspec` parallel syntax until a later approved design. |
| Timeout enforcement around real OM sessions | Not hardened. Phase 30A records policy shape but does not provide robust real-session enforcement. | OMPython/session cancellation behavior is fragile and platform dependent. | No. Current docs can describe timeout as future hardening. | Phase 30R or future operations hardening. | Hung external processes, orphaned sessions, partial result corruption. | Fake timeout tests, subprocess/session lifecycle tests, optional marked real timeout smoke. |
| Real stochastic execution | Phase 7 implements the fake-first Python API prototype over already materialized stochastic populations. It lowers cases to FMU or Direct OM runner primitives, preserves case order and seed provenance, reports partial failures as `ExternalStochasticFailedCase`, and feeds successful `ExternalSimulationOutcome` values into the existing dataset bridge. Mandatory real FMU/OpenModelica validation is still deferred. | Real backend smoke coverage, declarative `.experimentspec` exposure, and broader runtime hardening still need separate design or marked optional validation. | No. The fake-first explicit Python API prototype is implemented and the remaining real-runtime/declarative work is documented. | Optional marked backend smoke or later external `.experimentspec` expansion, after explicit design. | Seed drift, mixed backend semantics, partial failure reporting, accidental dataset/export/metrics coupling, environment-dependent real runtime failures. | Deterministic materialization tests, fake execution batches, failure-isolation tests, bridge propagation tests, reproducibility tests across platforms, optional marked FMU/Direct OM smoke after fake coverage. |
| R/PKNCA execution | Phase 9 implements the optional fake-first execution bridge over existing table-only `ExternalPKNCAExportArtifact` inputs in `core.models_mo.external_pknca_execution`. Phase 11R adds a marked, preflighted optional real smoke in `tests/test_external_pknca_execution_real_smoke.py` that exercises the guarded `PKNCAClient` backend when R, rpy2, and PKNCA are available. | Broader unit conversion, BLQ/BLOQ execution policy, Rscript subprocess execution, automatic metrics-layer integration, mandatory runtime validation, and declarative `.experimentspec` PKNCA execution remain deferred. | No. Table-only exports, fake-first bridge tests, and optional real smoke evidence are useful without making R mandatory. | Later R/PKNCA hardening only if user workflows require broader real-runtime policy beyond the current guarded `PKNCAClient` smoke. | Environment coupling, package version drift, runtime failures, statistical output interpretation, accidental mutation of table-only artifact metadata, accidental metrics/scenario coupling. | Keep fake-first descriptor/result/failure tests, table-contract validation tests, fixture raw-result parsing, no-R default tests, and the optional marked real R/PKNCA smoke behind preflight. |
| NONMEM execution/control stream/result parsing | Phase 10 designs the optional NONMEM workflow over existing table-only `ExternalNONMEMExportArtifact` inputs. Phase 11 implements the accepted fake-first prototype in `core.models_mo.external_nonmem_execution`: runtime/spec/request/result/failure/diagnostic artifacts, written-export loading, request preparation, fake/custom runner injection, deterministic metadata/diagnostics/raw-result/manifest artifacts, table fingerprints, and fixture-first result/listing parser helpers. No real NONMEM execution, executable discovery, licensing preflight, production control-stream generation, shell/process dispatch, live-run parser, or executable `.experimentspec` syntax is implemented. | Real execution remains license/environment dependent and needs a later explicit design/implementation phase. Production control-stream generation and live output parsing remain deferred until fixture-first contracts mature. | No. Table-only scope is clear and the fake-first prototype makes the execution boundary explicit without external runtime requirements. | Later explicit NONMEM real-runtime design/prototype only if user workflows require it. The immediate roadmap next step is optional Phase 11R real R/PKNCA smoke, separate from NONMEM. | License-dependent failures, unsafe command execution, brittle output parsing, accidental mutation of table-only artifact metadata, accidental treatment of NONMEM event tables as solver inputs. | Keep fake descriptor/request/result/failure artifact tests, fixture parser tests, no-process/no-shell sandbox tests, and add optional marked NONMEM smoke only after a later real-runtime design approval. |
| Broader orchestration/export hardening | Partially implemented through explicit external APIs and table writers; broader orchestration remains deferred. | Cross-backend orchestration needs more policy decisions than a single tutorial/book phase should make. | No. Current docs describe explicit per-feature APIs. | Future external workflow hardening phase. | Ambiguous ownership, inconsistent diagnostics, export collision policy. | End-to-end fake workflow tests, artifact manifest golden tests, collision-policy tests. |
| Optional real backend smoke coverage | Existing guarded paths plus Phase 2R's `direct_om_bicmpk_dose_override_demo.py` scalar override smoke, Phase 2C's `direct_om_combitimetable_wrapper_demo.py` table-file wrapper smoke, Phase X10's `direct_om_analytic_expression_wrapper_demo.py` reviewed analytic wrapper smoke, and Phase X12's `direct_om_reviewed_expression_wrapper_binding_demo.py` reviewed-binding request smoke. Normal tests remain fake-first. | Real FMU/OpenModelica resources are environment dependent and should not fail ordinary CI. | No. Fake-first coverage plus guarded optional smokes are enough for current book docs. | Broader future marked smoke coverage later. | False negatives in CI, slow tests, platform-specific failures. | Strict markers, availability probes, skip diagnostics, short scalar smoke cases, one tiny table-file wrapper smoke, one reviewed analytic wrapper smoke, and one X11-prepared reviewed binding smoke. |
| Guarded real external `.experimentspec` examples | Not implemented. Phase 1B defines example strategy only. Candidate FMU resource is the bundled/local Ryu2022 FMU; candidate direct OM resource is `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` with the expected sibling `CybSim/package.mo` development-layout path. | Real examples need backend preflight, actual metadata variable names, configurable expected source paths, and skip-safe behavior for clones or CI environments where optional external runtimes are unavailable. They are useful but not required before direct OM input trajectory prototyping. | No. Current fake-first tutorial is semantically accurate after Phase 1B. | Optional future Phase 1C or later tutorial hardening phase. | Fragile demos, stale variable names, environment-dependent failures, misleading implication that `dose_tables` feed the solver. | Import-only sandbox tests, explicit skip diagnostics, optional marked FMU/OM smoke, metadata-based variable verification. |
| Export hardening | Phase 5 adds explicit table-only schema metadata, no-execution/no-conversion flags, generated table column metadata, collision diagnostics for generated and metadata columns, duplicate lowered export artifact rejection, ambiguous dose table alias rejection, and explicit NONMEM observation value-column preservation. Advanced policies remain deferred. | BLQ/BLOQ representation, richer multi-analyte conventions, broader missing-data policy, and any executable PKNCA/NONMEM workflow require separate design. | No. Current docs describe the hardened conservative table-only subset. | Optional R/PKNCA and NONMEM workflow design phases, or later export policy hardening. | Scientific mislabeling, incompatible downstream tool assumptions, invalid executable NONMEM rows if table-only artifacts are mistaken for runnable workflows. | Keep schema/collision/unit diagnostics tests; add BLQ/BLOQ and downstream fixture tests only when those policies are designed. |
| Future `.experimentspec` expansion beyond VERSION 1.1 subset | Phase 14 designs the accepted expansion boundary in `doc/pyxcybsim_external_experimentspec_expansion_design.md`. Phase 15 implements the accepted fake-first subset: optional model-knowledge references, parser/IR preservation, static shape validation, model-bound diagnostics, lowered provenance, and non-conversion guardrails. Current implemented support remains `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`, `EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, `EXTERNAL_EXPORTS`, `VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`, and inert `EXTERNAL_MODEL.model_knowledge_id`. Phase 16 audits docs, prompts, and validation evidence for closure. | Broader declarative runtime binding remains deferred and needs a new explicit roadmap. | No. Current subset is tutorial-ready and documented. | Post-vNext follow-up only if broader declarative runtime binding is requested. | Silent conversion to internal scenario semantics, grammar drift, unsupported backend assumptions, declarative targets without model capability evidence, or generated-wrapper eligibility becoming accidental binding. | Parser/validator/lowering tests for each new field, explicit non-conversion tests, model-knowledge binding diagnostics, wrapper-registry checks, fake-first request-preparation tests, and reserved-syntax rejection tests. |
| `.experimentspec` tooling follow-up after vNext syntax changes | Phase 1A aligns current scripts/tasks with internal VERSION 1.0 and external VERSION 1.1. Future syntax is not implemented. | New external input-trajectory or real-execution syntax will need matching scaffolds and tasks after runtime support exists. | No. Current tooling can route existing V1.0/V1.1 specs safely. | After any newer external `.experimentspec` version or expanded VERSION 1.1+ phase. | Stale scripts could generate runners that omit required fake/real backend injections or dose/input tables. | Tooling tests for each new external block; VS Code task JSON validation; dry-run checks for generated scaffolds. |
| Internal VERSION 1.0 generator fallback hardening | Not hardened. Phase 1A intentionally preserves legacy incomplete internal VERSION 1.0 scaffolding behavior for old skeletal tests/templates while correctly rejecting external VERSION 1.1 misuse. | Some legacy internal fixtures are not complete parseable production specs. Tightening the fallback now would broaden Phase 1A beyond external tooling alignment. | No. External V1.1 detection is already parse-first and guarded. | Future internal `.experimentspec` tooling cleanup after old skeletal fixtures/templates are migrated or removed. | Generator may continue to accept incomplete internal sources that should eventually fail with clearer diagnostics. | Migrate/remove skeletal fixtures, require fully parseable internal specs, add CLI diagnostic tests for invalid internal sources. |

Note: any older row text that names Phase 5, Phase 6, Phase 7, Phase 8,
Phase 9, Phase 10, or Phase 11 as a likely future phase is historical context
from before the export hardening, stochastic execution, R/PKNCA bridge design,
fake-first R/PKNCA bridge prototype, NONMEM workflow design, fake-first NONMEM
workflow prototype, optional real R/PKNCA smoke, optional real process-isolated
Direct OM parallel, model knowledge design, and model knowledge prototype
passes. Phase 15, Phase 15W, and Phase 16 are now complete; the expanded vNext
block is closed.

#### Blocking Assessment After Phase 16 Closure

Blocking debt inside the closed expanded vNext block: none.

Phase 2C adds the tiny explicit `CombiTimeTable(tableOnFile=true)` wrapper
smoke and proves generated `modelica_text` input-trajectory table files can be
consumed by a real OpenModelica model when an explicit wrapper declares the
file and table-name parameters. Phase 2R's CybSim `biCmpPK` demo remains a
separate scalar override smoke; W0 records that the failed `desk.Dose.miV`
override is diagnostic context and the effective override target is
`desk.Dose.m`. Phase W1 adds the wrapper registry/spec layer and Phase W2 makes
explicit table-file wrapper specs active Direct OM case targets in fake-tested
request preparation. Phase 3 defines the conservative parallel-safety contract:
sequential execution remains stable, real OpenModelica thread/shared-session
parallelism is rejected, and any future true parallel prototype must use
process-isolated workers with per-case directories, unique result prefixes,
runtime-active table isolation, wrapper metadata propagation, and best-effort
Windows cleanup diagnostics. Phase 4 adds fake-tested diagnostics for those
artifact contracts but still rejects real process-parallel dispatch. Phase X1
records the external expression-input design contract, Phase X2 implements
the narrow `VERSION: 1.2` parser/IR source gate, Phase X3 implements
static/model-bound validation, Phase X4 implements inert backend-neutral
lowering, and Phase X5 implements safe AST evaluation plus deterministic
Modelica text table materialization. Phase X6 binds those materialized table
artifacts to explicit Direct OM wrapper cases and fake-tested request
construction, preserving original-versus-wrapper provenance and request-visible
file/table parameter overrides. Phase X7 adds fake-first tutorial/notebook
visibility for that materialize-then-bind path. Phase W6 adds the fake-first
`.experimentspec` runtime integration gate for expression-input specs through
that same X5/X6 path. Richer binding modes, FMU trajectory support, real
parallel execution, mandatory backend execution, automatic generated-wrapper
binding, and analytic wrapper production defaults remain deferred. Phase W4 adds deterministic opt-in wrapper artifacts
under controlled output roots with manifest/checksum provenance. Phase X8 adds
optional analytic Modelica wrapper generation from trusted expression ASTs,
explicit unit normalization, explicit time-conversion metadata, and the same
controlled artifact policy. Phase X9 adds deterministic fake-first
analytic-vs-table review reports for approved smooth expressions. Phase X10
adds optional guarded real OpenModelica smoke evidence for one reviewed smooth
generated analytic wrapper artifact, while keeping generated wrappers
unregistered, unbound, and separate from `.experimentspec` automatic runtime
execution. Phase X11 adds explicit fake-first reviewed binding metadata and
Direct OM case/request preparation for caller-owned X8 artifact, X9 review,
and optional X10 evidence bundles, still without executing OpenModelica,
registering generated wrappers, or changing `.experimentspec` runtime
behavior. Phase X12 adds optional, marked, skip-friendly runtime evidence for
the X11-prepared request path, not default production execution. Phase W5 adds
tutorial/book-ready example classification and report-shape clarity. Phase W6
opens only the fake-first table-first `.experimentspec` gate with explicit
artifact ownership. Phase W7 adds optional guarded real OpenModelica evidence
for that same W6/X5/X6 path. Phase 5 hardens table-only PKNCA/NONMEM export
artifacts with explicit schema metadata, column-collision diagnostics,
duplicate export artifact rejection, and ambiguous dose table alias rejection.
Phase 6 then records the materialized stochastic execution design without
changing materialization, runtime, dataset, export, or metrics code. Phase 7
implements the fake-first explicit Python API prototype for FMU and Direct OM
runner injection while preserving downstream dataset/export/metrics boundaries.
Phase 8 designs the optional R/PKNCA execution bridge over the existing
table-only PKNCA export artifacts. Phase 9 implements the fake-first bridge,
including separate execution artifacts, runner injection, input-table
fingerprints, optional wide metrics, structured failed/skipped executions, and
an explicitly guarded `PKNCAClient` path. It does not make real R/PKNCA
mandatory and does not execute NONMEM. Phase 10 then designs the optional
NONMEM workflow around table-only `ExternalNONMEMExportArtifact` inputs,
separate future execution artifacts, control-stream ownership, licensing and
preflight policy, shell-free command-construction guardrails, fixture-first
result parsing, and Phase 11 acceptance criteria. Phase 11 implements the
fake-first NONMEM prototype with separate descriptor/request/result/failure
artifacts, deterministic artifact writing, and fixture-first parsers, while
still not executing NONMEM. Phase 11R adds optional real R/PKNCA smoke evidence
over the guarded Phase 9 `PKNCAClient` backend without making R mandatory.
Phase 11O adds optional real process-isolated Direct OM parallel execution
without changing the sequential default. Phase 12 designs the inert
CybSim/OpenModelica model knowledge layer and names `CybSim/` as the primary
read-only source repository for extraction. Phase 13 implements the fixture-
first inert model knowledge catalog, including source-backed descriptors for
`biCmpPK` and `CombiTimeTableSmoke.TableSignal`. Phase 14 designs the external
`.experimentspec` expansion boundary around optional model-knowledge
references, model-bound diagnostics, explicit wrapper specs, table-only export
preservation, and reserved generated-wrapper binding routes. Phase 15 then
implements that accepted fake-first parser/IR/validation/lowering subset.
Phase 15W adds explicit Modelica wrapper authoring documentation. Phase 16 then
closes the roadmap/status handoff. No further phase is currently recommended
inside this expanded block.

The expanded roadmap intentionally places CybSim/OpenModelica model knowledge
before broader `.experimentspec` expansion. Phase 14 designs how additional
declarative model-specific targets should use the implemented catalog and
capability layer, and Phase 15 prototypes those parser/validator/lowering
changes.
Automatic generated-wrapper binding
remains future-ready only: generated-wrapper eligibility, manifest/checksum
policy, review reports, runtime-smoke evidence, unsupported diagnostics, and
promotion rules can be documented and validated, but auto-registration,
auto-binding from `.experimentspec`, runtime source generation, raw Modelica
fragments, and CybSim source modification remain outside this block.


## Source 17: PyxCybSim External Layer vNext Expression Inputs Plan

- Original path before consolidation: `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`

### PyxCybSim External Layer vNext Expression Inputs Plan

Status: planning document after the proper close of External Layer vNext
Phase 2C, the guarded Phase 2R biCmpPK scalar override smoke, Phase W2
explicit wrapper case/request binding, Phase 3 parallel-safety design, and
Phase 4 fake-first parallel-safety prototype, Phase X1 external
expression-input design contract, Phase X2 parser/inert IR, Phase X3
static/model-bound validation, Phase X4 backend-neutral lowering, Phase X5
expression evaluator/table materialization, Phase X6 explicit Direct OM wrapper
binding, Phase X7 tutorial/notebook visibility, and Phase W4 optional
deterministic wrapper generation, and Phase X8 optional analytic Modelica
wrapper generation, and Phase X9 fake-first analytic wrapper equivalence
review, Phase X10 guarded analytic wrapper runtime smoke, Phase X11 reviewed
analytic wrapper binding contract, Phase X12 guarded reviewed binding runtime
smoke, Phase W5 tutorial/book-ready wrapper example consolidation, Phase W6
optional `.experimentspec` integration gate, and Phase W7 guarded
`.experimentspec` table-first runtime smoke, Phase 5 external export
hardening, Phase 6 real stochastic execution design, Phase 7 real stochastic
execution prototype, Phase 8 optional R/PKNCA execution bridge design, Phase 9
optional R/PKNCA execution bridge prototype, Phase 10 optional NONMEM workflow
design, Phase 11 optional NONMEM workflow prototype, and Phase 11R optional
real R/PKNCA smoke, Phase 11O Direct OM real process-isolated parallel
execution, Phase 12 CybSim/OpenModelica model knowledge design, Phase 13
fixture-first model knowledge prototype, Phase 14 external `.experimentspec`
expansion design, Phase 15 external `.experimentspec` expansion prototype,
Phase 15W explicit Modelica wrapper authoring guide, and Phase 16 final closure
audit and handoff. The expanded vNext block is now closed.

This plan integrates the external model expression-input proposal into the
external layer vNext roadmap. It records the required boundary decisions for
future phases, the implemented parser/IR source gate from Phase X2, the
implemented validation/model-bound gate from Phase X3, the implemented inert
lowering gate from Phase X4, the Phase X5 evaluator and inert Modelica table
materialization gate, the Phase X6 explicit wrapper request-binding gate, and
the Phase X7 tutorial visibility gate, and the Phase W4 generated-wrapper
artifact policy, and the Phase X8 optional analytic wrapper renderer/artifact
gate, the Phase X9 analytic-vs-table review harness gate, the Phase X10
optional real-runtime smoke gate, the Phase X11 reviewed-binding metadata
gate, the Phase X12 reviewed-binding runtime evidence gate, the Phase W5
tutorial/book-readiness boundary, the Phase W6 fake-first `.experimentspec`
table-first integration gate, and the Phase W7 optional real-runtime evidence
for that same table-first gate, plus the Phase 6 materialized stochastic
execution design boundary, the Phase 7 fake-first stochastic execution
prototype boundary, the Phase 8/9 R/PKNCA execution bridge boundary, the Phase
10 NONMEM workflow design boundary, and the Phase 11 fake-first NONMEM
workflow prototype boundary, plus Phase 11R real R/PKNCA smoke evidence,
Phase 11O real process-isolated Direct OM opt-in execution, Phase 12/13 model
knowledge design/prototype boundaries, Phase 14 external `.experimentspec`
expansion design boundary, and Phase 15 fake-first external `.experimentspec`
expansion prototype boundary.

#### 1. Current Context And Assumptions

Phase 2C closed the direct OpenModelica table-consumption proof gap for one
explicit generic wrapper path:

```text
OMInputTrajectory
  -> modelica_text table file
  -> explicit wrapper parameters inputFileName/inputTableName
  -> CombiTimeTableSmoke.TableSignal
  -> Modelica.Blocks.Sources.CombiTimeTable(tableOnFile=true)
  -> real OpenModelica output y
```

The Phase 2C smoke passed with:

```text
RESULT=PASSED
INPUT_TRAJECTORY_CONSUMPTION=true
OUTPUT_CHANGED=true
```

Phase 2R also added a guarded real direct OM scalar override smoke for:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
attempted input-side name: desk.Dose.miV
effective scalar override: desk.Dose.m
```

That smoke remains classified as:

```text
real direct OM scalar override smoke
```

It is not a proof of input trajectory consumption.

The follow-up `biCmpPK` dose-override investigation sharpened the boundary:
the direct OM scalar override path can simulate the original Modelica class and
pass `simflags="-override ..."`, but OpenModelica only applies those overrides
to quantities that are actually overridable parameters or start values. It
cannot turn an internal input, protected value, structural value, or
equation-assigned variable into a modifiable parameter by command-line
override. In that investigation, `desk.Dose.miV` was documented as a model
input/equation-side quantity rather than a general safe override target; the
effective scalar smoke uses `desk.Dose.m` and must therefore be treated
separately from any dynamic input or table-consumption proof.

The current external `.experimentspec` VERSION: 1.1 path is intentionally
external-only and currently rejects internal sections such as `DYNAMIC_INPUT`.
Therefore expression inputs must not be added by simply enabling
`DYNAMIC_INPUT` in external specs.

#### 2. Target Capability

Add safe, declarative expression-defined dynamic inputs for external model
control:

```text
.experimentspec VERSION: 1.2
  EXTERNAL_INPUT_TRAJECTORIES
        -> inert expression source
        -> PyxCybSim-owned expression AST
        -> static validation
        -> model-bound validation
        -> backend-neutral lowered expression input
        -> sampled table artifact
        -> explicit Modelica wrapper/table parameters
        -> OpenModelica simulation
        -> ExternalSimulationOutcome
```

The first executable backend policy is table-first:

```text
validated expression
  -> sampled finite values
  -> Modelica-compatible table artifact
  -> explicit wrapper with CombiTimeTable(tableOnFile=true)
```

Analytic Modelica wrapper generation is a later optional optimization, not the
initial execution path.

#### 3. Non-Goals

Do not implement in the expression-input mini-track:

- direct OM parallel execution;
- direct addition of `DYNAMIC_INPUT` to external `.experimentspec`;
- reuse of internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or
  `compile_inputs` semantics;
- raw Modelica expression strings;
- Python callables, `lambda`, `ufun`, or user-defined Python functions;
- hidden Modelica source rewriting;
- arbitrary wrapper generation for user models;
- `.modelspec` changes;
- FMU input trajectories;
- PyFMI production support;
- R/PKNCA execution;
- NONMEM execution;
- compact formula export to PKNCA/NONMEM;
- guaranteed analytic equivalence between table-lowered and analytic-wrapper
  paths before an explicit comparison phase.

#### 4. Affected Layers And Files

Primary layers:

- declarative experiment specs:
  - parser;
  - source IR;
  - diagnostics;
  - validator;
  - model binding;
  - lowering.
- external OpenModelica/direct OM layer:
  - input trajectory table artifacts;
  - wrapper parameter mapping;
  - explicit Modelica wrapper source locations;
  - future wrapper registry/spec objects;
  - direct OM request preparation;
  - optional real smoke scripts/tests.
- documentation, tests, and tutorial tooling.

Read-only or downstream layers:

- internal scenario dose events and input compilation;
- model specs and generated model modules;
- datasets/export;
- metrics/R/PKNCA;
- NONMEM export/execution;
- FMU/PyFMI runtime paths.

Current source context to inspect before implementation:

```text
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/lowering.py
core/models_mo/om_input_trajectories.py
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
doc/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md
tests/test_experiment_spec_parser.py
tests/test_experiment_spec_validator.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_external_validator.py
tests/test_om_input_trajectories.py
tests/test_om_external_runner.py
```

#### 5. Architectural Contract

Expression inputs are declarative data. They are not executable user code.

Required source contract:

- add a new external spec version, `VERSION: 1.2`;
- add a new external section, `EXTERNAL_INPUT_TRAJECTORIES`;
- reserve `EXTERNAL_INPUTS` as a possible later umbrella alias, not the first
  implementation name;
- do not enable internal `DYNAMIC_INPUT` in external specs;
- preserve VERSION: 1.1 external behavior unchanged;
- keep `EXTERNAL_DOSE_SOURCES` as table-only export data, not solver input.

Required expression contract:

- parse expression text into a PyxCybSim-owned inert AST;
- preserve source text and referenced symbols;
- allow only an approved symbol/function/operator set;
- reserve `time` as the independent variable;
- validate unit and dimensional compatibility before lowering;
- reject unknown symbols unless a later phase defines an explicit symbol
  environment;
- reject non-finite sampled values.

Required backend contract:

- lower external expression inputs to table artifacts first;
- use explicit wrapper parameters for file path/table name mapping;
- use the Phase 2B/2C Modelica text table path unless a later design changes
  table format;
- do not inject `CombiTimeTable` into arbitrary models;
- do not rewrite user or CybSim Modelica source;
- do not use arbitrary `simulation_options` passthrough for input binding.

##### 5.1 Problem Statement: Overrides Are Not Dynamic Inputs

Expression inputs for external Modelica models must not be treated as direct
overrides of arbitrary Modelica variables.

OpenModelica `-override` is suitable for true parameters and selected start
values that the compiler reports as modifiable. It is not a mechanism for
adding equations, connecting sources, changing protected or structural values,
or feeding an internal input signal. A dynamic or expression-defined input
requires a Modelica-side equation source, connector, or wrapper class.

Therefore every future external expression input must lower through exactly one
explicit path:

```text
A. scalar parameter override path
B. existing explicit wrapper path
C. planned wrapper-spec / wrapper-generation / wrapper-registry path
D. unsupported with clear diagnostics
```

Path A simulates the original `modelica_class` and uses
`parameter_overrides`. It is valid only for quantities OpenModelica can
actually override, and it is not dynamic input-trajectory consumption.

Path B simulates an explicit wrapper class, not the original model class. The
current proven example is:

```text
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
CombiTimeTableSmoke.TableSignal
inputFileName / inputTableName
```

Path C is a planned capability. It may introduce wrapper specs, a registry, and
eventually deterministic wrapper generation, but only after the hand-written
wrapper contract is documented and tested. Generated wrappers must be
reviewable artifacts under controlled paths, not hidden temporary runtime
source.

Path D is required when no overridable parameter, connector, or wrapper
contract exists. The system must reject the request with diagnostics instead
of silently substituting a variable name, generating untracked Modelica source,
or treating raw Modelica strings as user input.

##### 5.2 Modelica Wrapper Architecture

The roadmap distinguishes two meanings of "wrapper":

- Python-side connection wrapper: Python code that builds `OMExternalCaseSpec`,
  `OMSimulationRequest`, parameter overrides, metadata, and provenance.
- Modelica wrapper class: a real Modelica class that instantiates or exposes
  a model and declares equations, sources, connectors, and parameters used by
  OpenModelica.

Dynamic/expression inputs require the second kind when they are not scalar
parameter overrides.

Initial source policy:

- hand-written, versioned generic or model-specific wrapper packages live under
  `core/models_mo/wrappers/<wrapper_or_model_name>/`;
- generic smoke wrappers use a clearly named generic subfolder;
- model-specific wrappers use a model-specific subfolder, for example
  `core/models_mo/wrappers/biCmpPK/`;
- wrappers are loaded as Modelica source and the wrapper class becomes the
  `modelica_class` simulated by Direct OM;
- PyxCybSim prepares table artifacts and passes wrapper parameters such as
  `inputFileName` and `inputTableName`;
- PyxCybSim does not modify CybSim source and does not inject
  `CombiTimeTable` into arbitrary user models.

Wrapper generation is not part of the first executable expression-input path.
If added later, it must be deterministic, reviewable, versioned, provenance
tracked, and written under explicit repository or artifact paths selected by a
wrapper artifact policy.

##### 5.3 Wrapper Contract

Future wrapper specs or registry entries should record at least:

- `original_modelica_class`: the external model the user conceptually targets;
- `simulated_modelica_class`: the actual class passed to Direct OM;
- `wrapper_class`: the Modelica wrapper class, if different from the original;
- `wrapper_source_path`: the controlled wrapper package path;
- `wrapped_model_class`: the class instantiated inside the wrapper, if any;
- `target_input`: the external connector/input/parameter being driven;
- `binding_kind`: scalar override, table file parameter, generated wrapper, or
  unsupported;
- `table_source_type`: initially `CombiTimeTable`;
- `file_parameter_name`: for example `inputFileName`;
- `table_name_parameter_name`: for example `inputTableName`;
- `columns`: time column and value column mapping, initially column 1 time and
  column 2 scalar value;
- `table_name`: deterministic table name such as `u_in`;
- `scaling`: optional explicit scale/offset metadata, never implicit unit
  invention;
- `interpolation` and `extrapolation` intent;
- result variable mapping, aliases, units, and provenance;
- metadata proving whether Direct OM simulated the original model class or a
  wrapper class;
- OpenModelica load/simulate diagnostics and result-file provenance.

The wrapper contract is the boundary where expression inputs become external
Modelica execution. It must remain inspectable before simulation.

##### 5.4 Safe Expression Input Lowering

Safe expression syntax stays in the PyxCybSim declarative layer. Expression
inputs must be lowered as follows:

```text
source expression
  -> inert AST
  -> static symbol/function/unit validation
  -> model-bound target validation
  -> explicit time grid
  -> sampled finite trajectory
  -> Modelica text table artifact
  -> wrapper parameter overrides
  -> Direct OM simulation of wrapper class
```

The first backend must not execute Python callables, `eval`, `exec`, imported
functions, raw Modelica expression strings, or arbitrary user-provided Modelica
fragments. Raw Modelica expression strings remain out of scope unless a later
design adds a separate, explicit, audited source-language contract.

##### 5.5 Diagnostics Contract

Diagnostics must distinguish:

- scalar override validation failure;
- OpenModelica override rejection for a non-overridable value;
- table artifact preparation failure;
- wrapper registry/spec binding failure;
- wrapper package load failure;
- wrapper class not found;
- wrapper parameter override collision;
- simulation failure after a valid wrapper binding.

For dynamic/expression input failures, diagnostics should report:

- original model class;
- simulated model class;
- wrapper class and wrapper source path, if any;
- target connector/input/parameter;
- table file path and table name, if prepared;
- generated parameter overrides;
- generated `simulate(...)` command or normalized request fields;
- preserved OpenModelica logs and result-file provenance.

Attempts to drive non-overridable variables by `parameter_overrides` should be
rejected or classified as failed scalar override attempts, not reinterpreted as
dynamic expression inputs.

#### 6. Proposed External Syntax Direction

Preferred first external syntax:

```text
VERSION: 1.2

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

Reserved later umbrella section name, not the first implementation target:

```text
VERSION: 1.2

EXTERNAL_INPUTS:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
values:
  u_c = 10 mg/h * (1 + 0.5*sin(2*pi*time/(24 h)))
```

The first implementation should use `EXTERNAL_INPUT_TRAJECTORIES`. The
reserved `EXTERNAL_INPUTS` spelling should remain invalid until a later design
chooses a broader input namespace. The expression target, `u_c`, must bind to a
known external model input or a known wrapper input contract. It must not be
inferred from output variable names.

Initial allowed symbols:

```text
time
pi
```

Initial allowed operators:

```text
+  -  *  /  **  ^
unary +
unary -
parentheses
```

Initial allowed functions:

```text
sin
cos
exp
log
sqrt
min
max
clip
```

Phase X3 validates the listed function set. `abs`, per-case parameters,
covariates, logical piecewise expressions, pulses, and event-producing
functions remain out of scope until a later evaluator/source-language phase
explicitly adds them.

#### 7. Phased Roadmap

Recommended high-level order after the Phase 2C wrapper smoke is:

```text
W0 -> W1 -> W2 -> Phase 3 -> Phase 4 -> X1 -> X2 -> X3 -> X4 -> X5
   -> W3/X6 -> optional Phase 4R -> optional W4 -> W5 -> optional W6
```

The W-track makes Modelica wrapper support explicit before expression inputs
are connected to runtime execution. Phase 3/4 parallel-safety work remains
valuable, but wrapper contracts should be audited first so parallel isolation
can account for wrapper source, wrapper package loading, and table artifacts.
W3/W6 were not removed or skipped permanently; they are intentionally deferred
until X1-X5 provide a reviewed expression source, validation, lowering,
evaluator, and table-materialization contract. W4/W5/W6 are documented with
the wrapper track for coherence, but they remain later phases in the
recommended order.

Real Direct OM parallel execution is also intentionally deferred. Phase 4 is a
fake-first artifact-isolation prototype only. A separate optional Phase 4R
should be inserted only after W3/X6 has a concrete table/wrapper runtime path
to exercise, or earlier only if a user explicitly asks for real Direct OM
parallel execution as the dominant objective. Phase 4R must not block the
sequential expression-input MVP.

After Phase 9, the remaining external-layer block is expanded before broad
`.experimentspec` exposure:

```text
Phase 10   NONMEM workflow design
Phase 11   NONMEM workflow prototype
Phase 11R  Optional real R/PKNCA smoke
Phase 11O  Direct OM real process-isolated parallel execution
Phase 12   CybSim/OpenModelica model knowledge design
Phase 13   CybSim/OpenModelica model knowledge prototype
Phase 14   External .experimentspec expansion design
Phase 15   External .experimentspec expansion prototype
Phase 15W  Explicit Modelica wrapper authoring guide
Phase 16   Final closure audit and handoff
```

The ordering intentionally places model knowledge and capability descriptors
before declarative expansion. External `.experimentspec` syntax should not
promise model-specific parameters, input targets, outputs, units, wrappers, or
generated-wrapper eligibility until those facts can be validated against a
stable catalog and wrapper capability layer. Automatic generated-wrapper
binding remains future-ready only and outside this block.

##### Phase Completion And Roadmap Update Guard

Every future phase in this plan must be executed one phase at a time.

Required closeout after each implemented phase:

1. Stop after the requested phase is complete.
2. Write the final report for that phase.
3. Record the implemented phase status in this roadmap.
4. Update the recommended next phase and the ready-to-use prompt in section 9
   if the roadmap changed.
5. Do not begin the next phase in the same turn unless the user explicitly
   asks for that exact next phase in a new message.

This guard applies after context compaction too. If a resume/compaction occurs,
the agent must re-read the newest user request and this section before acting.
If the previous phase has already been closed, the agent must not execute the
next section 9 prompt automatically; it may only report the current status or
perform the single phase explicitly requested by the user.

##### External Layer vNext Phase W0 - Direct OM Wrapper/Table Contract Audit

Objective:

Audit the current Direct OM scalar override, table writer, explicit wrapper,
and result provenance contracts after Phase 2C and the `biCmpPK` investigation.

Status:

Closed by this audit. W0 adds documentation/design updates only; it does not
implement parser, runtime, wrapper registry, or generated-wrapper behavior.

Scope:

- inspect `OMInputTrajectory` table preparation;
- inspect `build_om_input_trajectory_parameter_overrides(...)`;
- inspect `OMExternalCaseSpec.modelica_class` and `parameter_overrides`;
- inspect `CombiTimeTableSmoke.TableSignal`;
- inspect `biCmpPK` scalar override diagnostics;
- document what is proven, unsupported, and wrapper-dependent.

Contracts:

- no code changes;
- no new `.experimentspec` syntax;
- no new wrapper generation;
- scalar override and wrapper/table consumption remain separately classified.

Validation:

```powershell
git diff --check
rg -n "CombiTimeTable|tableOnFile|inputFileName|inputTableName|parameter_overrides|modelica_class" core/models_mo tests experiments/tutorial doc
```

Acceptance criteria:

- current wrapper/table behavior is documented as an explicit execution
  contract;
- the plan states that `om_input_trajectories.py` prepares tables but does not
  generate arbitrary wrappers;
- `biCmpPK` scalar override is documented as separate from dynamic input
  consumption.

Risks and mitigations:

- risk: future expression phases assume `-override` can drive arbitrary values;
  mitigation: W0 records the failure mode and required wrapper path.

Explicit exclusions:

- no parser, validator, runtime, or test implementation.

Dependencies:

- Phase 2C and the `biCmpPK` comparison note.

##### External Layer vNext Phase W1 - Wrapper Contract And Registry IR

Status: implemented as an inert internal registry/spec layer.

Objective:

Define inert wrapper-spec and wrapper-registry objects for Direct OM without
executing or generating wrappers.

Scope:

- define wrapper source location policy;
- define the registry fields listed in the wrapper contract;
- define provenance for original class versus simulated wrapper class;
- define table source binding metadata;
- define diagnostics for unsupported connector/wrapper contracts.

Implemented files:

```text
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_registry.py
```

Contracts:

- registry/spec objects are inert data;
- the module remains internal and is not exported from `core.models_mo`;
- `scalar_parameter_override` specs simulate the original class directly;
- `explicit_table_file_wrapper` specs simulate the wrapper class and record the
  original class separately when present;
- `unsupported` specs record diagnostics without declaring runtime targets;
- the built-in registry includes `CombiTimeTableSmoke.TableSignal`;
- no OpenModelica execution;
- no wrapper generation;
- no `.experimentspec` integration;
- no raw Modelica strings.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_wrapper_registry.py
conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
git diff --check
```

Acceptance criteria:

- unit tests prove valid and invalid registry entries;
- registry entries distinguish original and simulated classes;
- unsupported targets produce structured diagnostics.
- generated wrappers and invalid wrapper parameter names are rejected.

Explicit exclusions:

- no runtime binding;
- no generated Modelica source;
- no expression parser.

Dependencies:

- W0.

##### External Layer vNext Phase W2 - Explicit Wrappers As First-Class Direct OM Targets

Status: implemented as fake-tested Direct OM case/request binding.

Objective:

Allow existing explicit wrappers to be referenced as first-class Direct OM
targets through registry/spec metadata.

Implemented scope:

- bind a registry entry to `CombiTimeTableSmoke.TableSignal`;
- add `OMExternalCaseSpec.wrapper_spec` / `wrapper_spec_id`;
- resolve wrapper specs from the internal default registry during Direct OM
  case/request preparation;
- keep wrapper package sources explicit in metadata/provenance;
- prepare `modelica_text` table files;
- pass wrapper parameters through `parameter_overrides`;
- simulate the wrapper class rather than the conceptual original class for
  explicit table-file wrapper cases;
- preserve original-versus-wrapper provenance;
- reject missing, scalar-only, unsupported, mismatched, or parameter-incompatible
  wrapper bindings before runtime.

Implemented files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
tests/test_om_input_trajectories.py
```

Contracts:

- wrapper class, not original model class, is simulated for table-driven
  wrapper cases;
- `om_input_trajectories.py` still prepares artifacts only;
- wrapper parameter names are explicit and collision-checked;
- no automatic wrapper generation.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py tests/test_om_input_trajectories.py tests/test_om_wrapper_registry.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake tests verify wrapper class provenance and parameter overrides;
- optional real smoke passes or skips cleanly;
- attempts to bind a table trajectory without a wrapper contract are rejected.

Explicit exclusions:

- no `.experimentspec` parser or lowering changes;
- no internal dose/input compilation.

Dependencies:

- W1.

##### External Layer vNext Phase W3 - Expression Lowering To Tables And Explicit Wrappers

Objective:

Connect validated expression-input lowering to table preparation and explicit
wrapper registry bindings.

Planned position:

After X1-X5. W3 is the first phase that should connect expression-input
artifacts to Direct OM wrapper execution. It should not start until the design
contract, VERSION: 1.2 parser/IR, static/model-bound validation,
backend-neutral lowering, evaluator, and table materialization have been
implemented and reviewed. W3 may be merged with or supersede X6 if the roadmap
decides that one combined wrapper-integration phase is clearer.

Scope:

- consume backend-neutral expression-input lowering from X4/X5;
- materialize table files through `OMInputTrajectory`;
- resolve wrapper registry entries;
- bind table file and table name parameters;
- simulate the wrapper class through Direct OM;
- collect numeric pre-plot comparisons and provenance.

Likely editable files:

```text
core/scenarios/experiment_specs/external_input_trajectories.py
core/scenarios/experiment_specs/lowering.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experiment_spec_external_execution.py
tests/test_om_external_runner.py
```

Contracts:

- safe expression syntax lowers to sampled table artifacts first;
- wrappers consume tables through explicit parameters;
- raw Modelica strings and Python callables remain invalid;
- provenance records expression source, table file, wrapper class, and
  simulated class.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py tests/test_experiment_spec_external_execution.py tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake execution proves generated expression tables become wrapper parameter
  overrides;
- optional real wrapper smoke confirms table consumption;
- no unsupported target is silently downgraded to scalar override.

Explicit exclusions:

- no wrapper generation;
- no direct OM parallel execution;
- no FMU input trajectories.

Dependencies:

- W2, X4, X5, and the Phase 3/4 artifact-isolation policy if expression
  execution can create per-case runtime files.

##### External Layer vNext Phase W4 - Optional Deterministic Wrapper Generation

Objective:

Add wrapper generation only after explicit wrapper specs and runtime binding are
stable.

Implementation status:

Implemented after W3/X6 and X7 as an optional artifact-generation prototype.
W4 is still not required for the first expression-input MVP, because the
current runtime path continues to use existing explicit wrappers.

Implemented files:

```text
core/models_mo/wrapper_generation.py
tests/test_om_wrapper_generation.py
```

Implemented scope:

- renders one small approved `CombiTimeTable`-style package from structured
  generation data;
- writes `package.mo` plus `package.manifest.json` only below a
  caller-supplied output root;
- records generator version, source-spec metadata, checksum, generated files,
  generated-wrapper flags, and provenance;
- rejects invalid names, table metadata, unsupported interpolation/
  extrapolation, invalid result mappings, path escapes, and conflicting
  existing artifacts before rewriting source;
- does not register generated wrappers automatically and does not change
  Direct OM runtime binding.

Original planned position:

Optional after W3/X6. W4 is not required for the first expression-input MVP,
because the first runtime path should use existing explicit wrappers. Insert W4
only if real model-specific wrapper coverage requires deterministic generated
wrapper artifacts.

Scope:

- generate small Modelica wrapper packages from approved wrapper specs;
- write generated source under controlled artifact paths;
- record wrapper source path, checksum, generator version, and provenance;
- keep generated wrappers reviewable and reproducible.

Likely editable files:

```text
core/models_mo/wrapper_generation.py
core/models_mo/om_wrapper_registry.py
tests/test_om_wrapper_generation.py
doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md
```

Contracts:

- generation is explicit and opt-in;
- no hidden temp-only source;
- no raw user Modelica fragments;
- generated source does not modify CybSim or user packages.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_wrapper_generation.py tests/test_om_wrapper_registry.py
git diff --check
```

Acceptance criteria:

- generated wrappers are deterministic byte-for-byte for a fixed spec;
- output paths are controlled and provenance tracked;
- invalid specs are rejected before source is written.

Explicit exclusions:

- no arbitrary wrapper generation for unknown models;
- no analytic expression-to-Modelica backend unless separately designed.

Dependencies:

- W1 through W3.

##### External Layer vNext Phase W5 - Tutorial And Book-Ready Wrapper Examples

Objective:

Provide clear examples that distinguish scalar overrides from wrapper/table
dynamic inputs, table-first expression-input materialization, generated wrapper
artifacts, review artifacts, reviewed bindings, and optional runtime evidence.

Status:

Implemented as a tutorial/book-readiness phase. W5 does not change parser,
lowering, runner, registry, or OpenModelica runtime semantics.

Planned position:

After W3/X6 for expression-input examples. Existing scalar and generic
CombiTimeTable demos may be documented earlier, but a book-ready external
expression-input tutorial should wait until the lower parser/validation/
lowering/evaluator/wrapper path exists. Since W4/X8 wrapper generation is now
available as an optional artifact helper and X9/X10/X11/X12 provide review,
smoke, binding, and reviewed-binding smoke evidence, W5 classifies all current
example paths without promoting generated analytic wrappers to production or
default use.

Scope:

- scalar override example: `direct_om_bicmpk_dose_override_demo.py`;
- explicit wrapper/table dynamic input example:
  `direct_om_combitimetable_wrapper_demo.py`;
- table-first expression-input materialize-and-bind example:
  `external_expression_input_trajectory_wrapper_demo.py`;
- generated analytic wrapper runtime evidence example:
  `direct_om_analytic_expression_wrapper_demo.py`;
- reviewed analytic wrapper binding runtime evidence example:
  `direct_om_reviewed_expression_wrapper_binding_demo.py`;
- notebooks remain thin wrappers around scripts or reusable modules; W5 does
  not require notebook output churn;
- examples print stable classification fields such as `TUTORIAL_PATH`,
  original/simulated class, wrapper/generated package path when relevant,
  output variable, report path when relevant, and runtime-evidence status.

Contracts:

- scalar override smoke remains classified separately;
- wrapper/table smoke proves input trajectory consumption only for an explicit
  wrapper contract;
- table-first expression-input materialization remains fake-first and
  `run_external_experiment_spec(...)` remains blocked for
  `EXTERNAL_INPUT_TRAJECTORIES`;
- X8 generated wrappers remain opt-in artifacts;
- X9 reports remain validation artifacts;
- X10 and X12 runtime reports remain optional pass/skip/fail evidence for one
  smooth reviewed path;
- X11 reviewed bindings remain explicit request/case preparation, not
  automatic `.experimentspec` execution;
- no duplicated notebook simulation logic;
- optional real runtime skips cleanly.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_equivalence.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_generation.py
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_bicmpk_real_smoke.py tests/test_direct_om_combitimetable_wrapper_smoke.py tests/test_om_expression_wrapper_real_smoke.py tests/test_om_expression_wrapper_binding_real_smoke.py
```

Acceptance criteria:

- examples show the original class, simulated class, wrapper class or generated
  package path if any, output variable, report path when relevant, and runtime
  evidence status;
- documentation classifies scalar override, explicit wrapper/table input,
  table-first expression input, X8 artifact generation, X9 review, X10
  runtime smoke, X11 reviewed binding, and X12 runtime evidence;
- notebooks, if touched in a later pass, remain import-safe and contain no
  large outputs.

Explicit exclusions:

- no new backend semantics;
- no `.experimentspec` syntax beyond what lower phases have stabilized.

Dependencies:

- W3 and X6 for expression-input examples; existing scalar and wrapper demos
  may be documented earlier.

##### External Layer vNext Phase W6 - Optional `.experimentspec` Integration Gate

Objective:

Open a narrow `.experimentspec` integration gate for `VERSION: 1.2`
`EXTERNAL_INPUT_TRAJECTORIES` only through the already implemented X5
table-materialization and X6 explicit-wrapper binding path.

Status:

Implemented as a fake-first, injectable runner integration. W6 does not change
parser grammar and does not add a new input language. It changes the external
execution branch so a validated/lowered external spec with
`EXTERNAL_INPUT_TRAJECTORIES` can execute only when table artifacts have an
explicit caller/runtime-owned output root.

Implemented scope:

- `run_external_experiment_spec(...)` now accepts optional
  `external_input_output_dir`;
- when a lowered external spec contains `EXTERNAL_INPUT_TRAJECTORIES`, W6
  requires `external_input_output_dir` or `EXTERNAL_RUNTIME working_directory`
  before any table artifact is written;
- W6 materializes expression-input tables with
  `materialize_external_input_trajectory_tables(...)` under an explicit
  `tables/` directory;
- W6 binds those tables with
  `bind_materialized_external_input_trajectory_tables_to_om_case(...)`;
- W6 executes the resulting explicit Direct OM wrapper case through
  `run_om_external_case_spec(...)`, using either the injected fake runner or
  the existing Direct OM runtime abstraction;
- request-visible `inputFileName` and `inputTableName` overrides are preserved
  in the `OMSimulationRequest`;
- run-result provenance records W6 integration, X5 materialization, X6
  binding, table paths, parameter overrides, and the fact that generated
  wrapper auto-binding remains disabled.

Contracts:

- do not add `DYNAMIC_INPUT` directly to external specs;
- VERSION: 1.2 is the gate for external expression inputs;
- expression inputs lower to table artifacts first;
- unsupported targets receive diagnostics rather than runtime improvisation;
- generated analytic wrappers remain caller-owned review/evidence artifacts,
  not automatic/default `.experimentspec` execution targets.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
```

Acceptance criteria:

- VERSION: 1.1 behavior remains unchanged;
- VERSION: 1.2 accepts only explicit external input declarations that already
  pass parser, validation, model binding, lowering, materialization, and
  wrapper-binding checks;
- parser rejects internal `DYNAMIC_INPUT` in external specs;
- lowering records wrapper classification;
- runner-facing fake tests prove that `run_external_experiment_spec(...)`
  reaches a fake OM runner only through X5/X6 and explicit artifact ownership.

Explicit exclusions:

- no new internal scenario input compilation;
- no dose-table-to-solver-input conversion;
- no raw Modelica strings;
- no mandatory sandbox OpenModelica execution;
- no generated analytic wrapper auto-registration, auto-binding, or default
  runtime selection.

Dependencies:

- W1 through W3 and X1 through X6.

##### External Layer vNext Phase W7 - Guarded `.experimentspec` Table-First Runtime Smoke

Objective:

Add optional real OpenModelica runtime evidence for the narrow W6
`run_external_experiment_spec(...)` table-first `.experimentspec` path without
making OpenModelica part of mandatory sandbox validation.

Status:

Implemented as a guarded, skip-friendly `modelica` smoke and tutorial mode.

Implemented scope:

- `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`
  now exposes `run_runtime_smoke(...)` and `--runtime-smoke`;
- the smoke uses a `VERSION: 1.2 EXTERNAL_INPUT_TRAJECTORIES` spec targeting
  `CombiTimeTableSmoke.TableSignal`;
- it calls `run_external_experiment_spec(...)` with explicit
  `external_input_output_dir`, so execution still flows through W6, X5 table
  materialization, and X6 explicit wrapper binding;
- it compares real Direct OM `y` output against the deterministic
  piecewise-constant runtime values derived from the X5 `modelica_text` table
  artifact and preserves the raw samples in the report;
- it writes
  `w7_experimentspec_table_first_runtime_smoke_report.json` under the
  caller/test output root with artifact paths, wrapper metadata, table
  provenance, parameter overrides, OpenModelica version when available,
  diagnostics, result-file provenance, raw sampled values, deterministic
  piecewise-constant runtime expected values, runtime values, tolerances, and
  pass/fail/skip status;
- `tests/test_experiment_spec_external_input_runtime_smoke.py` owns the
  optional `modelica` coverage.

Contracts:

- W7 does not change parser grammar, add `EXTERNAL_INPUTS`, add external
  `DYNAMIC_INPUT`, or add Python callables/raw Modelica expression execution;
- W7 does not register generated analytic wrappers, make analytic wrappers the
  default path, or change W4/X8/X9/X10/X11/X12 artifact/review/evidence
  boundaries;
- W7 proves one smooth, sampled, table-first `.experimentspec` path through an
  explicit wrapper. It is not a broad guarantee for discontinuous, branch-like,
  eventful, ZOH, solver-dependent, unit-ambiguous, or arbitrary Modelica
  model input behavior;
- fake/sandbox W6 tests remain the mandatory authority.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_experiment_spec_external_input_runtime_smoke.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no broad `.experimentspec` runtime expansion beyond the W6 table-first gate;
- no production/default generated analytic wrapper execution;
- no Direct OM parallel-runtime change.

##### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

Status: implemented as documentation/design.

Objective:

Define direct OM concurrency boundaries after Phase 2C, including future
expression-generated table artifacts.

Rationale:

Expression inputs will produce additional runtime-owned table files. Parallel
safety should define session, working-directory, table-file, result-file, and
cleanup isolation before new external syntax starts generating those artifacts.

Implemented scope:

- direct OM sequential execution remains the stable supported policy;
- thread-based and shared-session real OpenModelica parallelism are rejected;
- any future true parallel prototype must use process-isolated workers and one
  OpenModelica session per worker;
- per-case working directories, result prefixes, runtime-active table files,
  W2 wrapper metadata, timeout boundaries, Windows cleanup, and diagnostics
  are specified;
- optional real smoke remains marked `modelica` / `integration` and
  skip-friendly.

Editable files:

```text
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md
doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md
doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md
MARKED_TESTS_MANIFEST.md
```

Contracts:

- no implementation of parallel execution;
- no expression-input syntax;
- design must account for future table artifacts from expression inputs.
- generated wrapper source remains out of scope;
- external execution remains external.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
git diff --check
git status --short
```

Acceptance criteria:

- design explicitly covers runtime-owned table files;
- design keeps current sequential direct OM behavior supported;
- design records how future expression-generated artifacts should be isolated.
- design recommends the next implementation phase.

Risks and mitigations:

- risk: future expression tables collide under parallel execution;
  mitigation: require deterministic per-case directories and table filenames.
- risk: OpenModelica session state leaks between cases;
  mitigation: design process/session isolation policy before prototype.

Explicit exclusions:

- no direct OM parallel prototype;
- no `.experimentspec` parser changes;
- no expression evaluator.

Dependencies:

- Phase 2C, W0, W1, and W2.

##### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

Objective:

Prototype the conservative isolation policy accepted in Phase 3.

Status:

Implemented as a fake-first prototype. Stable Direct OM execution remains
sequential.

Scope:

- per-case working directory enforcement;
- result prefix/file isolation;
- runtime-owned table file isolation;
- fake-first batch tests;
- optional marked real OM smoke only if Phase 3 allows it.

Implemented scope:

- added explicit `OMExternalExecutionPolicy.parallel_mode`;
- kept `parallel_mode="sequential"` and `max_workers=1` as the stable default;
- added `parallel_mode="process_isolated_prototype"` as an opt-in
  validation-only mode;
- added `validate_om_external_parallel_safety(...)` for fake-first artifact
  collision diagnostics;
- reject process-isolated prototype dispatch before OpenModelica is run;
- reject injected shared `OMDirectRuntimeBackend` objects in the prototype
  mode;
- diagnose duplicate resolved working directories;
- diagnose duplicate result prefixes inside a resolved working directory;
- diagnose input trajectory cases without deterministic per-case table
  ownership;
- preserve sequential case ordering, fail-fast behavior, cleanup diagnostics,
  W2 wrapper metadata, and existing table-file behavior.

Contracts:

- expression-generated tables are not implemented, but the artifact policy
  must be compatible with them;
- current `OMInputTrajectory` table behavior remains backward compatible.
- no real Direct OM parallel execution is implemented or claimed;
- fake tests prove request/artifact isolation only.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_runtime.py
```

Acceptance criteria:

- fake tests prove table/result path isolation;
- no regression to Phase 2C wrapper smoke behavior;
- direct OM remains sequential unless Phase 3 explicitly authorizes a
  conservative parallel path.
- process-isolated prototype mode never shares a real OM backend/session and
  never starts real parallel OpenModelica execution.

Explicit exclusions:

- no VERSION: 1.2 parser work;
- no expression input syntax;
- no internal scenario input compilation.

##### External Layer vNext Phase 4R - Optional Real Direct OM Process-Isolated Parallel Execution

Objective:

Implement real Direct OM process-isolated parallel execution only after the
fake-first Phase 4 isolation checks and a concrete wrapper/table runtime path
are stable.

Planning status:

Deferred. Phase 4R is not the next recommended phase. It should normally come
after W3/X6, because real parallel testing should exercise the same
runtime-active table files, wrapper specs, per-case working directories, and
result-file provenance that expression inputs will use. It may be inserted
earlier only if a user explicitly prioritizes real Direct OM parallel execution
over the expression-input MVP.

Scope:

- one worker process per concurrent case;
- one OpenModelica/OMPython session per worker process;
- no shared `OMDirectRuntimeBackend`, `OMSessionController`, or OMPython
  session across workers;
- deterministic per-case working directories;
- unique result prefixes;
- case-local `modelica_text` table files;
- preserved W2 wrapper metadata and Phase 4 artifact diagnostics;
- optional marked real smoke using the tiny `CombiTimeTableSmoke.TableSignal`
  wrapper before any claim of real parallel support.

Likely editable files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
tests/test_om_external_runner.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md
MARKED_TESTS_MANIFEST.md
```

Contracts:

- stable default remains sequential;
- real parallel execution is opt-in;
- no thread-based real OpenModelica execution;
- no shared-session real OpenModelica execution;
- fake tests must prove worker request construction before real smoke;
- optional real smoke must be marked `modelica` and `integration`;
- failures must preserve per-case diagnostics and logs.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
git diff --check
```

Acceptance criteria:

- sequential behavior remains unchanged;
- real parallel path is explicitly opt-in;
- shared backend/session injection is rejected;
- concurrent cases use independent processes and independent OM sessions;
- output order and partial failure semantics are deterministic;
- optional real smoke passes or skips cleanly.

Explicit exclusions:

- no `.experimentspec` syntax;
- no expression parser/evaluator changes;
- no wrapper generation;
- no PyFMI, R/PKNCA, NONMEM, or internal scenario input compilation.

Dependencies:

- Phase 4;
- preferably W3/X6, unless real parallel execution is explicitly prioritized
  as its own objective.

##### External Layer vNext Phase X1 - External Expression Inputs Design Contract

Objective:

Convert the attached expression-input plan into a repository design document.

Status:

Closed as a design/documentation phase. X1 created
`doc/pyxcybsim_external_model_expression_inputs_design.md`, recorded the
source/AST/validation/lowering/wrapper/provenance contracts, and did not add
parser, runtime, evaluator, wrapper-generation, or OpenModelica execution
behavior.

Scope:

- use section name `EXTERNAL_INPUT_TRAJECTORIES`;
- keep `EXTERNAL_INPUTS` reserved but invalid in the first parser phase;
- define `VERSION: 1.2`;
- define source grammar, AST, units, model binding, lowering, sampling,
  interpolation, provenance, and table-first backend policy.

Editable files:

```text
doc/pyxcybsim_external_model_expression_inputs_design.md
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_documentation_index.md
```

Contracts:

- do not add `DYNAMIC_INPUT` to external `.experimentspec`;
- do not implement parser/runtime behavior;
- do not accept raw Modelica strings or Python callables;
- table materialization is the first execution target.
- depend on W0/W1 wrapper-contract decisions and W2 first-class wrapper
  binding before parser work begins.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
git diff --check
```

Acceptance criteria:

- design resolves the VERSION: 1.2 gate;
- design states that VERSION: 1.1 remains unchanged;
- design lists exact non-goals and validation phases.

Risks:

- pressure to implement reserved `EXTERNAL_INPUTS` before its broader
  namespace semantics are designed;
- mismatch between internal `DYNAMIC_INPUT` and external input trajectories.

Mitigations:

- keep `EXTERNAL_INPUT_TRAJECTORIES` as the first parser target;
- reject reserved `EXTERNAL_INPUTS` until a later design approves it;
- document that internal `DYNAMIC_INPUT` is not reused.

##### External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR

Objective:

Parse external expression input declarations into inert source IR only.

Status: implemented. Phase X2 added `ExternalInputTrajectoryDecl`,
`ExternalExperimentDecl.input_trajectories`, parser support for external
`VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`, parser-level rejection for
reserved `EXTERNAL_INPUTS`, continued rejection of external `DYNAMIC_INPUT`,
and parser-level rejection for callable/import/eval/raw-Modelica markers. It
did not add validation, lowering, expression evaluation, table materialization,
wrapper binding, Direct OM request construction, or OpenModelica execution.

Likely editable files:

```text
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/diagnostics.py
core/scenarios/experiment_specs/__init__.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_ir.py
```

Contracts:

- add `VERSION: 1.2`;
- add `EXTERNAL_INPUT_TRAJECTORIES`;
- keep `EXTERNAL_INPUTS` rejected until explicitly designed;
- do not permit internal `DYNAMIC_INPUT` in VERSION: 1.2 external specs;
- parse expression text into inert declarations;
- preserve source text and referenced names;
- preserve target names as declarations only until model/wrapper binding;
- no lowering or execution.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_ir.py
```

Acceptance criteria:

- parser accepts a minimal VERSION: 1.2 expression input spec;
- parser rejects VERSION: 1.1 expression input sections;
- parser rejects `DYNAMIC_INPUT` in external specs;
- parser rejects `lambda`, `ufun`, `callable`, `import`, `eval`, `exec`, and
  raw Modelica-string markers.

Explicit exclusions:

- no unit validation;
- no model binding;
- no table writing;
- no OpenModelica execution.

##### External Layer vNext Phase X3 - Static And Model-Bound Validation

Objective:

Validate expression input declarations before lowering.

Status:

Implemented as static validation plus inert model-bound wrapper-contract
validation. X3 added VERSION: 1.2 external validation, approved policy checks,
safe expression source validation, dimensional checks for time-dependent
functions, declared source-unit compatibility checks, and wrapper-spec/target
checks against the existing Direct OM wrapper registry. It did not add
expression evaluation, sampling, backend-neutral lowering, table
materialization, wrapper binding, Direct OM request construction, or
OpenModelica execution.

Likely editable files:

```text
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/expressions.py
tests/test_experiment_spec_external_validator.py
tests/test_experiment_spec_model_binding.py
```

Contracts:

- only approved symbols, operators, and functions;
- `time` has experiment time units;
- trigonometric/log/exp arguments must be dimensionless;
- expression result must be compatible with the bound input unit;
- target input names must be known after model binding.
- Direct OM external input trajectories require an OpenModelica wrapper spec
  before model-bound validation can accept dynamic input targets.
- The built-in `combitimetable_smoke.table_signal` wrapper spec validates
  `CombiTimeTableSmoke.TableSignal` with target/table name `u_in`.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_validator.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_model_binding.py
```

Acceptance criteria:

- `sin(time)` is rejected when `time` is dimensional;
- `sin(time / 1 h)` is accepted when dimensionless;
- unknown functions and symbols are rejected;
- unit-incompatible final expressions are rejected;
- missing, unknown, mismatched, or unsupported wrapper specs are rejected at
  model-bound validation;
- existing VERSION: 1.1 external specs remain unchanged.

Explicit exclusions:

- no sampled values;
- no table materialization;
- no callables;
- no raw Modelica.

##### External Layer vNext Phase X4 - Backend-Neutral Lowering

Status: implemented as inert external execution lowering.

Objective:

Lower validated expression inputs to a backend-neutral runtime specification.

Implemented editable files:

```text
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/__init__.py
tests/test_experiment_spec_external_execution.py
```

Implemented scope:

- added `LoweredExternalInputTrajectorySpec`;
- added `LoweredExternalExperiment.input_trajectories`;
- preserved target input, expression source, referenced names, source unit,
  kind, sample policy, interpolation, extrapolation, wrapper spec id, metadata,
  binding metadata, and provenance;
- records table-first/wrapper-required status, table materialization deferred,
  Direct OM parameter override preparation deferred, and runtime binding
  deferred;
- records declared model class and resolved wrapper metadata when the existing
  wrapper registry can resolve `wrapper_spec_id`;
- `run_external_experiment_spec(...)` now refuses runtime execution for lowered
  expression-input declarations until evaluator/table/runtime binding phases
  exist;
- specs without `EXTERNAL_INPUT_TRAJECTORIES` keep existing external runner
  behavior.

Contracts:

- lowering remains inert;
- expression source and unit policy are preserved;
- sample policy and interpolation policy are explicit;
- provenance records the expression-input feature gate.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
```

Acceptance criteria:

- lowered object contains expression source, target input, units, sample
  policy, interpolation policy, and backend-neutral provenance;
- existing external runner injection paths remain unchanged for specs without
  expression inputs.

Explicit exclusions:

- no expression evaluation;
- no table writing;
- no Direct OM wrapper parameter binding;
- no OpenModelica execution.

##### External Layer vNext Phase X5 - Expression Evaluator And Table Materialization

Objective:

Evaluate lowered expression inputs on a declared grid and write deterministic
table artifacts.

Status: implemented. Phase X5 adds inert materialization only. It samples the
validated expression AST on the declared `EXTERNAL_RUNTIME` simulation grid and
writes one deterministic `modelica_text` table per external expression input.
It does not bind wrapper parameters into Direct OM runtime requests and does
not execute OpenModelica.

Likely editable files:

```text
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/external_input_trajectories.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/__init__.py
core/models_mo/om_input_trajectories.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experiment_spec_external_execution.py
tests/test_experiment_spec_ir.py
tests/test_om_input_trajectories.py
```

Implemented scope:

- added `MaterializedExternalInputTrajectory`;
- added `materialize_external_input_trajectory_tables(...)`;
- evaluates only the PyxCybSim-owned expression AST through
  `evaluate_scalar_expr(...)`;
- adds `sin`, `cos`, and `tan` to the trusted AST evaluator because those
  functions were already part of the external expression-input validation
  contract;
- samples `sample = simulation_grid` from `EXTERNAL_RUNTIME` using
  `number_of_intervals` or `output_interval`;
- evaluates `time` in the declared runtime time unit;
- writes table time in seconds for the first Direct OM table backend;
- converts sampled values to the declared `unit` when present;
- writes deterministic Phase 2B/2C `modelica_text` files through
  `prepare_om_input_trajectory_files(...)`;
- records source expression, source/grid/table units, sampled source times,
  table times, table path, table name, wrapper spec id, and wrapper metadata in
  provenance;
- preserves `runtime_binding_prepared = False`,
  `parameter_overrides_prepared = False`, and
  `backend_runtime_invoked = False`;
- `run_external_experiment_spec(...)` still refuses expression-input specs
  before runtime.

Contracts:

- expression evaluator uses trusted AST only;
- no Python source evaluation;
- all sampled values must be finite;
- units must be enforced before numeric table output;
- table format is Phase 2B/2C `modelica_text` unless explicitly revised.
- materialized artifacts are inert until X6/W3 binds them to explicit wrapper
  parameters.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_input_trajectories.py
```

Acceptance criteria:

- smooth periodic expression samples deterministically;
- unit conversion is deterministic;
- non-finite values are rejected;
- table metadata records expression source, sampled times, units,
  interpolation, extrapolation, file path, and table name.
- specs without `EXTERNAL_INPUT_TRAJECTORIES` keep existing behavior.

Explicit exclusions:

- no OpenModelica execution required;
- no Direct OM wrapper parameter binding;
- no Direct OM runtime request construction for expression inputs;
- no analytic Modelica wrapper generation;
- no discontinuity/event insertion.

##### External Layer vNext Phase X6 - Direct OM Wrapper Integration Through Tables

Objective:

Connect expression-generated table artifacts to explicit direct OM wrapper
execution.

Status: implemented.

Implemented scope:

- added a caller-owned `input_trajectory_files` path on `OMExternalCaseSpec`
  for already materialized `OMInputTrajectoryFile` artifacts;
- added `BoundExternalInputTrajectoryOMCase`;
- added
  `bind_materialized_external_input_trajectory_tables_to_om_case(...)`;
- binds Phase X5 `MaterializedExternalInputTrajectory` artifacts only through
  explicit `explicit_table_file_wrapper` registry specs;
- creates a Direct OM case that simulates the wrapper class rather than the
  declared original class;
- preserves original model class, declared model class, simulated wrapper
  class, wrapper source path, wrapper spec id, table path, table name, units,
  expression source, sampled grid, and cleanup policy provenance;
- maps table file path and table name through existing
  `build_om_input_trajectory_parameter_overrides(...)`;
- lets fake Direct OM runners observe `inputFileName` and `inputTableName` on
  `OMSimulationRequest.parameter_overrides`;
- keeps `run_external_experiment_spec(...)` blocked for specs with
  `EXTERNAL_INPUT_TRAJECTORIES` until callers explicitly materialize and bind
  tables;
- does not generate Modelica wrappers, rewrite Modelica source, run
  OpenModelica in mandatory tests, add direct OM parallel execution, add
  external `EXTERNAL_INPUTS`, add external `DYNAMIC_INPUT`, add PyFMI/FMU
  trajectory support, or couple to internal input compilation.

Likely editable files:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/om_wrapper_registry.py
tests/test_om_external_runner.py
tests/test_experiment_spec_external_execution.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Contracts:

- fake backend verifies file path/table name overrides;
- wrapper registry/spec metadata identifies original class versus simulated
  wrapper class;
- per-case artifacts are isolated by Phase 3/4 policy;
- optional real OM smoke remains marked `modelica`;
- table artifacts require an explicit wrapper/table-file binding;
- no arbitrary wrapper generation;
- no source rewriting.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

Acceptance criteria:

- fake external execution receives generated expression table overrides;
- provenance records original model class, simulated wrapper class, wrapper
  source path, table file path, and table name;
- attempts to execute a table artifact without a wrapper contract are rejected;
- optional real wrapper smoke passes or skips cleanly;
- specs without expression inputs keep prior behavior.

Explicit exclusions:

- no direct OM parallel implementation;
- no PyFMI or FMU input trajectories.
- no automatic conversion of scalar override declarations into dynamic inputs.

##### External Layer vNext Phase X7 - Tutorial And Notebook Visibility

Objective:

Add guarded tutorial material only after the table path is stable.

Status:

Implemented as a fake-first tutorial visibility phase.

Implemented files:

```text
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
tests/test_experiment_spec_external_input_trajectories.py
doc/pyxcybsim_external_layer_documentation_index.md
doc/pyxcybsim_external_layer_future_technical_debt.md
doc/pyxcybsim_external_layer_vnext_roadmap.md
doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md
```

Contracts:

- tutorial calls reusable Python functions;
- notebook contains no duplicated simulation logic;
- ordinary tutorial execution uses request inspection and a fake Direct OM
  runner, so OpenModelica is not required;
- no large saved outputs;
- `run_external_experiment_spec(...)` remains blocked for specs with
  `EXTERNAL_INPUT_TRAJECTORIES` until callers explicitly materialize and bind
  tables.

Implemented scope:

- adds a minimal external `VERSION: 1.2` `EXTERNAL_INPUT_TRAJECTORIES`
  tutorial source in the script;
- validates, prepares/lowers, materializes deterministic `modelica_text` table
  artifacts through the X5 helper, and binds them to
  `CombiTimeTableSmoke.TableSignal` through the X6 helper;
- prints table path, table name, wrapper spec id, declared/original/simulated
  Modelica class metadata, wrapper source path, and generated
  `inputFileName`/`inputTableName` overrides;
- uses a fake Direct OM runner for sandbox-safe request visibility;
- the thin notebook imports and calls the script helper and previews the table
  artifact;
- no optional real OpenModelica mode or marked runtime test was added in X7.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py
conda run --no-capture-output -n om_env python experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs --cells
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --clear-first --inplace
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

Acceptance criteria:

- script/notebook are import-safe;
- ordinary execution has no OpenModelica dependency;
- no ordinary CI dependency on OpenModelica;
- tutorial stays distinct from the `biCmpPK` scalar override smoke.

##### External Layer vNext Phase X8 - Optional Analytic Modelica Wrapper Generation

Status:

Implemented as an opt-in generated-artifact helper. Phase X8 adds
`core.models_mo.expression_wrapper_generation` plus shared W4 artifact-writing
composition in `core.models_mo.wrapper_generation`. It renders a narrow,
trusted expression AST subset to deterministic generated Modelica wrapper
source, writes `package.mo` plus `package.manifest.json` below a
caller-supplied output root, and records generator, time-conversion, unit
normalization, checksum, and provenance metadata. It does not register, bind,
execute, or promote generated wrappers automatically.

Objective:

Add a second backend policy only after the table path and W4 wrapper-generation
artifact policy are stable.

Contracts:

- AST-to-Modelica translation only;
- generated source follows the W4 deterministic wrapper artifact contract;
- no raw user Modelica strings;
- generated wrapper source is deterministic;
- time-unit conversion is explicit;
- analytic-vs-table equivalence is not claimed by generation and is deferred
  to a separate approved smooth-case review phase.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_generation.py
```

Optional:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_real_smoke.py
```

Explicit exclusions:

- no arbitrary Modelica fragments;
- no source rewriting;
- no parser grammar, `.experimentspec`, runtime, registry, or binding changes;
- no mandatory OpenModelica validation;
- no guarantee for discontinuous, branch-like, or unit-ambiguous expressions.

##### External Layer vNext Phase X9 - Analytic Wrapper Equivalence Review Harness

Objective:

Add a fake-first review/equivalence harness for the approved smooth expression
subset rendered by X8, comparing the analytic Modelica expression metadata
against the X5 table-materialization path on deterministic time grids before
any future runtime smoke or binding phase.

Contracts:

- generated analytic wrappers remain optional review artifacts;
- equivalence reports are validation artifacts, not runtime requests;
- only smooth, dimensionally explicit expressions may be compared;
- discontinuity helpers, branch-like expressions, unsupported functions, and
  missing unit/time metadata remain rejected;
- table-first X5/X6 execution and `run_external_experiment_spec(...)`
  rejection for `EXTERNAL_INPUT_TRAJECTORIES` remain unchanged;
- no mandatory OpenModelica execution and no automatic registry/binding.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_equivalence.py
```

Explicit exclusions:

- no runtime execution of analytic wrappers;
- no real OpenModelica smoke by default;
- no claim of equivalence for discontinuous, eventful, ZOH, or
  unit-ambiguous expressions;
- no changes to parser grammar, external `.experimentspec` execution, or Direct
  OM parallel policy.

Implementation result:

Phase X9 adds:

```text
core/models_mo/expression_wrapper_equivalence.py
tests/test_om_expression_wrapper_equivalence.py
```

The X9 helper accepts an X8 analytic wrapper generation spec and explicit
sampling metadata, checks time/unit metadata, evaluates the trusted AST through
the table-materialization evaluator, evaluates the same AST through the X8
numeric normalization semantics, and emits a deterministic report with sample
grid, tolerances, max absolute/relative differences, pass/fail status, and
validation-only provenance.

X9 intentionally does not:

- parse raw Modelica or raw expression strings;
- write, register, bind, or execute generated wrappers;
- change X5 materialization, X6 binding, or `.experimentspec` runtime
  rejection;
- claim equivalence for discontinuous, eventful, ZOH, or unit-ambiguous
  expressions.

##### External Layer vNext Phase X10 - Guarded Analytic Wrapper Runtime Smoke

Objective:

Add an optional, marked real OpenModelica smoke for one already-reviewed X8/X9
analytic wrapper artifact, comparing runtime output against the X9 review
samples without making analytic wrappers a default execution path.

Contracts:

- X10 may run only behind explicit optional Modelica/runtime availability
  checks;
- generated analytic wrappers remain caller-controlled artifacts, not
  repository Modelica source;
- runtime smoke coverage is evidence for one approved wrapper class, not a
  general proof for arbitrary analytic wrappers;
- X10 must not auto-register generated wrappers, bind `.experimentspec`
  declarations, or change table-first X5/X6 execution.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_real_smoke.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim for discontinuous, eventful, ZOH, or unit-ambiguous expressions.

Implementation result:

Phase X10 adds:

```text
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py
tests/test_om_expression_wrapper_real_smoke.py
```

The X10 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 deterministic equivalence
report, and then runs a real Direct OM smoke only when OpenModelica/OMPython
resources are available. The runtime smoke loads the generated
`GeneratedExpressionWrappers.AnalyticSignal` package, simulates the generated
`y` output on the same deterministic sample grid, compares those values against
the X9 trusted table-materialization samples, and writes
`x10_runtime_smoke_report.json` with artifact paths, manifest/checksum
provenance, generator/review versions, tolerances, max absolute/relative
runtime differences, pass/fail/skip status, runtime diagnostics, result-file
provenance, and OpenModelica version when available.

X10 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

##### External Layer vNext Phase X11 - Reviewed Analytic Wrapper Binding Contract

Objective:

Add the smallest explicit, fake-first binding contract needed to prepare a
Direct OM case/request target for a caller-owned analytic wrapper artifact that
has X8 generation provenance, a passing X9 review report, and optional X10
runtime-smoke evidence.

Contracts:

- X11 validates caller-owned artifact metadata, manifest/checksum files, X9
  pass status, and optional X10 pass/skip status before preparing a request;
- X11 carries X8/X9/X10 provenance into case/request metadata so the prepared
  Direct OM target is inspectable before any runtime action;
- generated analytic wrappers remain caller-controlled artifacts loaded through
  explicit request metadata, not automatically registered repository packages;
- X11 must not execute OpenModelica, change parser grammar, or make
  `.experimentspec` expression inputs execute automatically.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim that X10 evidence authorizes automatic production execution.

Implementation result:

Phase X11 adds:

```text
core/models_mo/expression_wrapper_binding.py
tests/test_om_expression_wrapper_binding.py
```

The X11 helper defines an internal reviewed analytic wrapper binding spec and
prepared-binding report. It accepts caller-owned X8 artifact metadata, a
passing X9 equivalence-review report, and optional X10 runtime-smoke metadata;
checks wrapper class, output variable, time/output units, unit-normalization
metadata, manifest/checksum consistency, review flags, and runtime-smoke
pass/skip consistency; then prepares an `OMExternalCaseSpec` plus
`OMSimulationRequest` that load the generated wrapper package through explicit
request metadata.

X11 intentionally does not:

- run OpenModelica;
- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs.

##### External Layer vNext Phase X12 - Guarded Reviewed Binding Runtime Smoke

Objective:

Add optional real OpenModelica runtime evidence for one X11-prepared reviewed
analytic wrapper binding, while keeping generated wrappers caller-controlled,
unregistered, and outside automatic `.experimentspec` execution.

Contracts:

- X12 constructs one X8 analytic wrapper artifact under a caller/test-owned
  output root, obtains a passing X9 review report, prepares an X11 reviewed
  binding, and only then attempts Direct OM runtime execution;
- runtime execution uses the `OMSimulationRequest` prepared by the X11 binding
  path and compares output values against the X9 deterministic samples;
- the smoke is optional, marked `modelica`, skip-friendly, and outside normal
  sandbox validation;
- X12 records pass/fail/skip evidence without making analytic wrappers the
  default runtime path, auto-registering generated wrappers, or changing
  `.experimentspec` runtime behavior.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_om_expression_wrapper_binding_real_smoke.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_expression_wrapper_binding.py
```

Explicit exclusions:

- no mandatory sandbox OpenModelica execution;
- no parser grammar or external `.experimentspec` runtime change;
- no registry stabilization or automatic generated-wrapper binding;
- no claim that an X11 reviewed binding authorizes automatic production use.

Implementation result:

Phase X12 adds:

```text
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py
tests/test_om_expression_wrapper_binding_real_smoke.py
```

The X12 demo/test path generates one X8 analytic wrapper package under a
caller/test-controlled output root, writes the X9 equivalence report, prepares
an X11 reviewed analytic wrapper binding, and optionally simulates the
resulting X11-prepared `OMSimulationRequest` when OpenModelica/OMPython
resources are available. The deterministic X12 report is written as
`x12_reviewed_binding_runtime_smoke_report.json` and includes artifact paths,
manifest/checksum provenance, X9 review metadata, X11 binding/request
metadata, runtime diagnostics, result-file provenance, tolerances, runtime
values, and OpenModelica version when available.

X12 intentionally does not:

- register generated analytic wrappers;
- bind generated analytic wrappers to `.experimentspec` declarations;
- make analytic wrappers the default execution path;
- change X5 table materialization, X6 table-wrapper binding, Direct OM
  sequential execution, or `.experimentspec` runtime rejection for expression
  inputs;
- claim coverage for discontinuous, eventful, ZOH, branch-like, or
  unit-ambiguous expressions.

#### 8. Recommended Next Phase

Recommended next phase:

```text
No further External Layer vNext phase is currently recommended in this expanded
block.
```

Reason:

Phase 16 completed the closure audit and handoff for the expanded vNext block.
Future external-layer work should start from a new explicit roadmap or
implementation request, with the relevant prompt files read again for that new
scope.

#### 9. Ready-To-Use Prompt For Recommended Following Phase

No ready-to-use following-phase prompt is active. The expanded External Layer
vNext block is closed after Phase 16.

For future work, start a new task from the relevant current design document and
read:

- `.github/copilot-instructions.md`;
- `.github/prompts/flow-sim-modelica.prompt.md` when the task touches
  Modelica/OpenModelica/FMU/external-model behavior;
- `.github/prompts/action-plan-roadmap.prompt.md` when the task is a roadmap or
  planning phase.

Do not continue this closed roadmap implicitly. Do not treat model knowledge,
wrapper capability, generated-wrapper eligibility, or reviewed wrapper artifacts
as automatic runtime binding unless a later approved phase explicitly designs
and implements that behavior.
#### 10. Resolved Decisions For Phase X1/W6

W0 resolves these decisions before parser/runtime work:

1. Use `EXTERNAL_INPUT_TRAJECTORIES` as the canonical first section name.
   Reserve `EXTERNAL_INPUTS` as a possible future umbrella alias.
2. Require explicit `sample = simulation_grid` for the first VERSION: 1.2
   design. Separate input grids and refined grids are deferred.
3. Use piecewise-constant interpolation first, matching the current
   `CombiTimeTableSmoke.TableSignal` `ConstantSegments` setting. Linear
   interpolation is reserved but rejected until wrapper/writer support exists.
4. Write Direct OM table time as numeric seconds in simulation time. Preserve
   source units and conversion policy in provenance.
5. Allow first expressions to depend only on `time`, `pi`, numeric literals,
   units, and approved pure math functions. Case parameters, covariates, Python
   functions, and raw Modelica expressions are deferred.
6. Use one table file per scalar input for the first implementation.
   Multi-column shared tables are deferred.
7. Defer `ifelse`, `heaviside`, `pulse_train`, and similar discontinuous
   helpers until an explicit event/discontinuity policy exists.
8. Use an internal module named `core.models_mo.om_wrapper_registry` for W1.
   Do not treat it as public API until a later stabilization phase.
9. Treat scalar override proof as runtime/log based in the first version:
   fake tests prove request construction, while OpenModelica acceptance and
   preserved logs prove target overridability. Metadata probing is future
   hardening.
10. After W4, generated wrappers remain user-approved generated artifacts under
    a caller-supplied controlled output root with a manifest/checksum. They are
    not hidden temp-only source, not automatically registered or executed, and
    not committed repository source unless explicitly promoted.
11. Model-specific wrapper specs must record target `modelica_class`, wrapper
    class, source path/version, expected connector/input contract, parameter
    names, table semantics, result mappings, and smoke-test status.


## Source 18: PyxCybSim External Layer vNext Roadmap

- Original path before consolidation: `doc/pyxcybsim_external_layer_vnext_roadmap.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_vnext_roadmap.md`

### PyxCybSim External Layer vNext Roadmap

Status: vNext roadmap after External Layer vNext Phase 16 final closure audit
and handoff.

This document refines the future-version sequence from
`doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md` and
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

#### Scope and Boundary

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

#### Debt Classification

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

#### Recommended vNext Phases

##### External Layer vNext Phase 1 - Direct OM Input Trajectory Design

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

##### External Layer vNext Phase 1A - External .experimentspec Tooling and VS Code Task Alignment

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

##### External Layer vNext Phase 1B - External .experimentspec Runner Semantics and Real-Backend Example Planning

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

##### External Layer vNext Phase 2 - Direct OM Input Trajectory Prototype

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

##### External Layer vNext Phase 2A - Direct OM Real Input Wrapper Design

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

##### External Layer vNext Phase 2B - Direct OM Real Input Wrapper Prototype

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

##### External Layer vNext Phase 2R - Direct OM Input Trajectory / Wrapper Hardening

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
  `experiments/generated_outputs/direct_om/direct_om_bicmpk_dose_override_demo/`;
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

##### External Layer vNext Phase 2C - Direct OM CombiTimeTable Wrapper Smoke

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

##### External Layer vNext Phase W0 - Direct OM Wrapper/Table Contract Audit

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

##### External Layer vNext Phase W1 - Wrapper Contract And Registry IR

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

##### External Layer vNext Phase W2 - Explicit Wrappers As First-Class Direct OM Targets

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

##### External Layer vNext Phase 3 - Direct OM Parallel-Safety Design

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

##### External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype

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

##### External Layer vNext Phase X1 - External Expression Inputs Design Contract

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

##### External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR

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

##### External Layer vNext Phase X3 - Static And Model-Bound Validation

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

##### External Layer vNext Phase X4 - Backend-Neutral Lowering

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

##### External Layer vNext Phase X5 - Expression Evaluator And Table Materialization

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

##### External Layer vNext Phase X6 - Direct OM Wrapper Integration Through Tables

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

##### External Layer vNext Phase X7 - Tutorial And Notebook Visibility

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

##### External Layer vNext Phase W6 - Optional `.experimentspec` Integration Gate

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

##### External Layer vNext Phase W7 - Guarded `.experimentspec` Table-First Runtime Smoke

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

##### External Layer vNext Phase 5 - External Export Hardening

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

##### External Layer vNext Phase 6 - Real Stochastic Execution Design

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

##### External Layer vNext Phase 7 - Real Stochastic Execution Prototype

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

##### External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design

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

##### External Layer vNext Phase 9 - Optional R/PKNCA Execution Bridge Prototype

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

##### External Layer vNext Phase 10 - Optional NONMEM Workflow Design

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

##### External Layer vNext Phase 11 - Optional NONMEM Workflow Prototype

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

##### External Layer vNext Phase 11R - Optional Real R/PKNCA Smoke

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

##### External Layer vNext Phase 11O - Direct OM Real Process-Isolated Parallel Execution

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

##### External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge Design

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

##### External Layer vNext Phase 13 - CybSim/OpenModelica Model Knowledge Prototype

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

##### External Layer vNext Phase 14 - External .experimentspec Expansion Design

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

##### External Layer vNext Phase 15 - External .experimentspec Expansion Prototype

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

##### External Layer vNext Phase 15W - Explicit Modelica Wrapper Authoring Guide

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

##### External Layer vNext Phase 16 - Final Closure Audit And Handoff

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

#### Sequencing Rationale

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

#### PyFMI Policy

PyFMI may appear in environment or packaging files as optional availability.
vNext does not support PyFMI as a production backend unless a future approved
phase explicitly designs and implements that path. Until then, there should be
no PyFMI imports in core code, no PyFMI runtime path, no PyFMI tests, and no
PyFMI tutorial usage.

#### Immediate Recommendation

Decision: no further External Layer vNext phase is currently recommended in
this expanded block.

Rationale: Phase 16 closes the expanded vNext block by reconciling roadmap,
debt, documentation index, book-facing status, prompt handoff text, route
classification, and validation evidence. Future work should begin from a new
explicit roadmap or implementation request rather than continuing this closed
block implicitly.

Recommended post-closure action: start a new roadmap or implementation prompt
only when a future external-layer capability is explicitly requested.


## Source 19: PyxCybSim External Model API Status

- Original path before consolidation: `doc/pyxcybsim_external_model_api_status.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_api_status.md`

### PyxCybSim External Model API Status

Phase 12 documentation and stability review for the CybSim/OpenModelica access
roadmap.

Active-planning note: this document is an implementation/API status reference
for the external model layer. It is not the active vNext roadmap. Historical
"recommended next phase" lists in this file are preserved for traceability;
current planning is governed by
`doc/pyxcybsim_external_layer_documentation_index.md`,
`doc/pyxcybsim_external_layer_vnext_roadmap.md`,
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, and
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

#### Status

The external model layer is currently an explicit Python API under
`core.models_mo`. It supports:

- canonical CybSim and FMU path resolution;
- XML-only FMU metadata inspection;
- a thin, mockable OpenModelica/OMPython control layer;
- backend-neutral FMU runtime contracts;
- FMPy-backed single-FMU execution;
- conversion to `ExternalSimulationOutcome`;
- explicit external case execution APIs;
- pure long/wide dataset extraction;
- explicit export and reload helpers;
- generic external time-series metrics over bridged tables;
- direct OpenModelica single-run execution through explicit requests;
- direct OM metadata/provenance helpers and result-file lifecycle diagnostics;
- materialization-first external stochastic populations;
- table-only external PKNCA/NONMEM export builders and writers;
- explicit external `.experimentspec` V1.1 preparation/lowering/execution entry
  points;
- script and notebook tutorials for the external FMU/direct OM workflows.

It is not a PyxCybSim scenario engine. It is not wired into internal
`core.scenarios` execution routes such as `run_cases`, `run_plan`,
`run_study`, or `StudyPlan`. The external `.experimentspec` V1.1 path is a
separate explicit external branch under `core.scenarios.experiment_specs`; it
does not convert external runs into internal scenario lowering or internal
scenario result objects.
Phase 13 formalizes this as a long-lived boundary rather than a temporary gap:
external workflows are first-class external contracts by default.
Phase 16 adds the design-only population/ensemble boundary in
`doc/pyxcybsim_external_population_ensemble_design.md`.
Phase 18 accepts a narrow future dataset/table bridge, documented in
`doc/pyxcybsim_external_dataset_bridge_design.md`, from external outcomes or
external batch results to PyxCybSim-compatible tabular time-series artifacts.
It does not approve conversion into internal scenario execution objects.
Phase 21 designs the future external time-series analysis layer in
`doc/pyxcybsim_external_timeseries_analysis_design.md`. That analysis layer
must consume bridged tables or `ExternalBridgedDatasetArtifact`, not raw
external outcomes, batches, or internal scenario result objects.

#### Layer Flow

```text
OMPython control / FMU runtime
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> external datasets
  -> external export/reload
  -> tutorial script
```

For the implemented FMU execution path:

```text
FMU artifact
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
  -> external_outcome_to_long_dataframe / external_outcome_to_wide_dataframe
  -> export_external_outcomes
  -> load_external_export
```

#### Module Boundaries

| Module | Responsibility | Optional runtime use | Public status |
|---|---|---|---|
| `core.models_mo.config` | Project, CybSim, FMU search, and FMU output paths | None | Intended-public infrastructure |
| `core.models_mo.om_session` | Thin OMPython command/session control | OMPython/OpenModelica only when a real session is requested | Intended-public control layer |
| `core.models_mo.fmu_runtime` | Backend-neutral FMU contracts, XML inspection, FMPy backend | FMPy only when FMPy backend methods are invoked | Intended-public runtime layer |
| `core.models_mo.fmu_tools` | FMU discovery, XML inspection compatibility helpers, FMPy-oriented utilities | FMPy only for FMPy metadata/simulation helpers | Mixed compatibility/tooling surface |
| `core.models_mo.export_fmu` | CLI/tooling helper for OpenModelica FMU export | OMPython/OpenModelica when export is invoked | Tooling helper |
| `core.models_mo.om_runtime` | Direct OpenModelica runtime prototype for explicit Modelica class simulation and `val(...)` extraction | OMPython/OpenModelica only when a real backend run is invoked | Intended-public prototype runtime layer |
| `core.models_mo.external_adapter` | Pure external model contracts and FMU result normalization | None | Intended-public adapter contracts |
| `core.models_mo.external_runner` | Explicit Python FMU runner and external case runner | FMPy through injected/default runtime backend when execution is invoked | Intended-public Python API prototype |
| `core.models_mo.external_study` | Pure external study/case definitions that build external cases and batches | None | Intended-public external definition helpers |
| `core.models_mo.external_population` | Pure external population/ensemble declarations that lower to external case definitions, cases, and batches | None | Intended-public external definition helpers |
| `core.models_mo.external_datasets` | Pure long/wide DataFrame extraction from external outcomes | None beyond pandas | Intended-public data extraction helpers |
| `core.models_mo.external_dataset_bridge` | Explicit external variable/time/identity mapping to PyxCybSim-compatible time-series tables | None beyond pandas | Intended-public dataset bridge prototype |
| `core.models_mo.external_timeseries_metrics` | Generic metrics over bridged external time-series tables | None beyond pandas/numpy | Intended-public metric artifact prototype |
| `core.models_mo.external_stochastic_population` | Materialization-first stochastic population declarations and fake/request-level FMU/direct OM mappings | None beyond pandas/numpy | Intended-public materialization prototype |
| `core.models_mo.external_pk_exports` | Table-only PKNCA/NONMEM-compatible export builders and writers for explicit external tables and dose sources | None beyond pandas | Intended-public table export prototype |
| `core.models_mo.external_exports` | Pure export/reload helpers for external outcome artifacts | None beyond pandas and optional Parquet writer/reader | Intended-public artifact helpers |
| `core.scenarios.experiment_specs.external_execution` | Explicit V1.1 external `.experimentspec` preparation, lowering descriptors, and single-run execution entry points | Optional FMU/direct OM runtime only when real runners are invoked | Intended-public external declarative execution prototype |
| `experiments/tutorial/external_fmu_roundtrip_demo.py` | Script tutorial using the intended APIs | FMPy and local FMU only for real execution | Tutorial, not a stable library module |

The package import `import core.models_mo` should remain safe without OMPython,
FMPy, PyFMI, OpenModelica, `omc`, local FMU artifacts, or CybSim source
contents.

#### Intended-Public Python APIs

The following module-level APIs are suitable for examples and later tutorial
work, while still being pre-scenario-integration contracts:

- Path/configuration:
  - `project_root`
  - `cybsim_root`
  - `cybsim_package_mo`
  - `fmu_models_root`
  - `fmu_search_root`
  - `fmu_output_root`
- OMPython control:
  - `OMSessionController`
  - `OMSessionConfig`
  - `OMCommandResult`
  - `OMDiagnostic`
  - `OMModelRef`
  - `OMFMUExportRequest`
  - `OMFMUExportResult`
  - `create_ompython_session`
- Direct OpenModelica runtime:
  - `OMVariableRequest`
  - `OMSimulationRequest`
  - `OMSimulationResult`
  - `OMSimulationDiagnostic`
  - `OMRuntimeCapabilities`
  - `OMDirectRuntimeBackend`
  - `OMRuntimeError`
  - `om_result_to_external_outcome`
  - `run_om_external`
  - `run_om_external_case`
- FMU runtime:
  - `FMUDiagnostic`
  - `FMUVariableMetadata`
  - `FMUModelMetadata`
  - `FMURuntimeCapabilities`
  - `FMUSimulationRequest`
  - `FMUSimulationResult`
  - `FMURuntimeBackend`
  - `FMPyRuntimeBackend`
  - `inspect_fmu_xml`
  - `read_model_description_xml`
  - `simulate_fmu_with_fmpy`
- External outcome adapter:
  - `ExternalDiagnostic`
  - `ExternalModelRef`
  - `ExternalVariableRef`
  - `ExternalSimulationSpec`
  - `ExternalSimulationOutcome`
  - `DefaultExternalResultAdapter`
  - `ExternalAdapterError`
  - `external_model_ref_from_fmu_metadata`
  - `external_variable_ref_from_fmu_metadata`
  - `external_outcome_from_fmu_result`
- External runner:
  - `ExternalCaseSpec`
  - `ExternalExecutionPolicy`
  - `ExternalBatchSpec`
  - `ExternalFailedCase`
  - `ExternalBatchResult`
  - `ExternalBatchError`
  - `build_fmu_external_request`
  - `run_fmu_external`
  - `external_case_to_fmu_request`
  - `run_fmu_external_case`
  - `run_external_batch`
- External study/case definitions:
  - `ExternalParameterSet`
  - `ExternalStartValueSet`
  - `ExternalCaseDefinition`
  - `ExternalStudyDefinition`
  - `ExternalStudyBuildError`
  - `external_case_definition_to_case`
  - `external_study_to_cases`
  - `external_study_to_batch`
- External population/ensemble definitions:
  - `ExternalEnsembleMemberSpec`
  - `ExternalSubjectSpec`
  - `ExternalReplicateSpec`
  - `ExternalCovariateSpec`
  - `ExternalRandomVariableSpec`
  - `ExternalEnsembleSpec`
  - `ExternalPopulationSpec`
  - `ExternalPopulationBuildPolicy`
  - `ExternalPopulationBuildError`
  - `external_ensemble_to_case_definitions`
  - `external_population_to_case_definitions`
  - `external_ensemble_to_cases`
  - `external_population_to_cases`
  - `external_ensemble_to_batch`
  - `external_population_to_batch`
- External datasets:
  - `ExternalDatasetError`
  - `external_outcome_to_long_dataframe`
  - `external_outcomes_to_long_dataframe`
  - `external_outcome_to_wide_dataframe`
  - `external_outcomes_to_wide_dataframe`
- External dataset bridge:
  - `ExternalVariableBridgeSpec`
  - `ExternalTimeBridgeSpec`
  - `ExternalIdentityBridgeSpec`
  - `ExternalDatasetBridgeSpec`
  - `ExternalBridgedDatasetArtifact`
  - `ExternalDatasetBridgeError`
  - `external_outcome_to_bridged_long_dataframe`
  - `external_outcomes_to_bridged_long_dataframe`
  - `external_batch_to_bridged_long_dataframe`
  - `external_outcome_to_bridged_wide_dataframe`
  - `external_outcomes_to_bridged_wide_dataframe`
  - `external_batch_to_bridged_wide_dataframe`
  - `external_batch_failures_to_diagnostics_dataframe`
  - `external_outcomes_to_bridged_dataset_artifact`
  - `external_batch_to_bridged_dataset_artifact`
- External time-series metrics:
  - `ExternalTimeSeriesAnalysisSpec`
  - `ExternalMetricSpec`
  - `ExternalMetricVariableSpec`
  - `ExternalMetricResult`
  - `ExternalMetricArtifact`
  - `ExternalMetricDiagnostic`
  - `ExternalMetricError`
  - `SUPPORTED_EXTERNAL_METRICS`
  - `compute_external_metric_table`
  - `build_external_metric_artifact`
  - `compute_external_timeseries_metrics`
- External stochastic population:
  - `ExternalPopulationSamplingSpec`
  - `ExternalRandomVariable`
  - `ExternalParameterRule`
  - `ExternalStartValueRule`
  - `ExternalStochasticPopulationSpec`
  - `ExternalPopulationSubject`
  - `ExternalPopulationCase`
  - `ExternalPopulationMaterialization`
  - `ExternalStochasticPopulationError`
  - `materialize_external_stochastic_population`
  - `external_population_case_to_fmu_case`
  - `external_population_case_to_om_request`
- External PKNCA/NONMEM table-only exports:
  - `ExternalDoseTableSpec`
  - `ExternalObservationMapping`
  - `ExternalPKNCAExportSpec`
  - `ExternalNONMEMExportSpec`
  - `ExternalPKNCAExportArtifact`
  - `ExternalNONMEMExportArtifact`
  - `ExternalPKExportDiagnostic`
  - `ExternalPKExportError`
  - `build_external_pknca_tables`
  - `build_external_nonmem_dataset`
  - `external_pk_export_paths`
  - `write_external_pknca_export`
  - `write_external_nonmem_export`
- External export/reload:
  - `ExternalExportArtifact`
  - `ExternalExportManifest`
  - `ExternalLoadedExport`
  - `ExternalExportError`
  - `ExternalReloadError`
  - `external_export_paths`
  - `export_external_outcomes`
  - `export_external_outcome_tables`
  - `write_external_export_manifest`
  - `load_external_export_manifest`
  - `load_external_export_tables`
  - `load_external_export`
  - `validate_external_export`
- External `.experimentspec` V1.1 preparation/execution:
  - `ExternalBackendKind`
  - `ExternalModelRefDecl`
  - `ExternalRuntimeDecl`
  - `ExternalVariableDecl`
  - `ExternalDoseSourceDecl`
  - `ExternalPKExportDecl`
  - `ExternalExperimentDecl`
  - `LoweredExternalExperiment`
  - `LoweredExternalModelSpec`
  - `LoweredExternalRuntimeSpec`
  - `LoweredExternalVariableSpec`
  - `LoweredExternalDoseSourceSpec`
  - `LoweredExternalPKExportSpec`
  - `ExternalExperimentRunResult`
  - `ExternalExperimentDiagnostic`
  - `ExperimentSpecExternalExecutionError`
  - `prepare_external_experiment(...)`
  - `lower_external_experiment_spec(...)`
  - `run_external_experiment_spec(...)`
  - `run_external_experiment_spec_file(...)`

Internal helpers are the underscore-prefixed functions in these modules. They
should not be used by notebooks, examples, or future scenario code.

#### Dependency Policy

| Operation | Requires OMPython/OpenModelica | Requires FMPy | Requires PyFMI | Requires CybSim contents |
|---|---:|---:|---:|---:|
| Import `core.models_mo` | No | No | No | No |
| Resolve paths with `config` | No | No | No | No |
| XML-only FMU inspection | No | No | No | No |
| Real OMPython session creation | Yes | No | No | No |
| Load CybSim package through OMPython | Yes | No | No | Requires configured `package.mo` only at call time |
| Direct OpenModelica class simulation | Yes | No | No | Requires configured Modelica package only when requested |
| Export FMU through OpenModelica | Yes | No | No | Requires configured Modelica package at call time |
| FMPy metadata enrichment/simulation | No | Yes | No | No |
| External outcome normalization | No | No | No | No |
| External study/case definition building | No | No | No | No |
| External population/ensemble definition building | No | No | No | No |
| Long/wide dataset extraction | No | No | No | No |
| CSV/JSON export and reload | No | No | No | No |
| Parquet export/reload | No | No | No | No, but requires a pandas Parquet engine |
| Round-trip tutorial script with real FMU | No | Yes | No | No, but requires a local FMU artifact |

FMPy is the current production FMU runtime backend. XML inspection remains
backend-independent and pure. PyFMI was feasibility-tested in Phase 3.x but is
not a production dependency, optional extra, import path, backend, or test
target.

#### Contract Review

Current contract conventions are consistent enough to carry forward:

- primary request/result/metadata contracts use frozen dataclasses;
- provenance is explicit and mapping-shaped rather than hidden in backend raw
  objects;
- diagnostics are structured and propagated as data;
- backend names use stable lower-case strings such as `fmpy`;
- case metadata remains separate from backend provenance;
- external variables keep backend/model names unless an explicit normalized name
  is supplied;
- dataset columns are deterministic:
  - long: `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, `ROLE`,
    `DESCRIPTION`, `BACKEND`, `MODEL`, plus requested metadata/provenance
    columns;
  - wide: `CASE_IDX`, `ID`, `TIME`, `BACKEND`, `MODEL`, selected variable
    columns, plus optional unit columns and requested metadata/provenance
    columns;
- export artifact names are deterministic:
  - `external_long.csv`
  - `external_wide.csv`
  - `external_metadata.json`
  - `external_diagnostics.json`
  - `external_manifest.json`;
- reload returns `ExternalLoadedExport` and intentionally does not silently
  reconstruct `ExternalSimulationOutcome`.

No broad API renames are recommended in Phase 12. Potential naming refinements
should be handled as a separate compatibility-aware cleanup after scenario
integration requirements are clearer.

#### Notebook Policy

Existing notebooks are historical feasibility artifacts:

- `experiments/tests/JupyterOMTest1.ipynb`
- `experiments/tutorial/FMU_Inspect_and_Simulate_Demo.ipynb`

They are not compatibility targets for the external model API. Phase 12 does
not update them and does not preserve old helper names for their sake. Future
notebooks should be rebuilt from the stable Python APIs after the scenario
boundary is approved.

#### Deliberately Not Implemented

The external model layer still deliberately excludes:

- `core.scenarios` runner integration;
- `run_cases`, `run_plan`, `run_study`, or `StudyPlan` integration;
- broad internal `.experimentspec` support or new `engine = modelica`,
  `engine = fmu`, or `engine = external` routes beyond the explicit external
  V1.1 branch;
- conversion to `ResultCase`, `FailedCase`, `RunOutcome`, or `SimResult`;
- `core.scenarios.datasets` integration;
- PKNCA/NONMEM runtime execution or import; table-only export builders are
  implemented separately in `core.models_mo.external_pk_exports`;
- PyFMI production backend, dependency, optional extra, import, or tests;
- multi-FMU co-simulation or master algorithms;
- notebook compatibility shims;
- inspection or modification of external `CybSim/` contents.

#### Standalone Workflow Direction

Phase 13 adds the standalone workflow roadmap in
`doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`.

The key decision is that external Modelica/FMU/CybSim runs should grow their own
run-cases-like workflow under `core.models_mo` before any optional bridge to
internal scenario structures is considered. Future external batch and study
objects may reuse general ideas such as cases, parameter sets, metadata,
provenance, execution policy, and fail-fast/continue-on-error behavior. They
must not assume internal model categories such as `lin`, `nl`, or `hybrid`, and
they must not assume PK/PBPK/PD, amount-coordinate, mass-balance, compartment,
dose, or observable semantics.

The population/ensemble design extends this standalone direction. Future
external population builders should treat subjects, members, replicates,
covariates, random variables, and perturbations as neutral external-system
descriptors. They should materialize explicit `ExternalCaseDefinition` or
`ExternalCaseSpec` objects before execution, with deterministic ordering and
provenance, rather than sampling or executing implicitly.

Any bridge to `core.scenarios.datasets` or internal scenario outcomes must be
explicit, opt-in, and based on normalized external outcomes plus a validated
variable/unit mapping.

Phase 18 narrows the next approved bridge to dataset/table artifacts only:
`ExternalSimulationOutcome` or `ExternalBatchResult` may be mapped through an
explicit bridge specification into long time-series tables with columns such as
`CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, and `LABEL`. External
variables are not semantically usable by PyxCybSim-style datasets until they
are explicitly mapped. This remains separate from internal `SimResult`,
`ResultCase`, `FailedCase`, `RunOutcome`, `StudyPlan`, and `.experimentspec`
contracts.

#### Technical Debt and Open Decisions

- `fmu_tools.py` remains a mixed compatibility/tooling module. Its XML-only
  inspection overlaps with `fmu_runtime.py`; future cleanup should clarify
  which helpers remain public.
- `export_fmu.py` remains a CLI/tooling surface for OpenModelica export. It is
  intentionally separate from the OMPython controller, but future CLI cleanup
  may route more command construction through `om_session`.
- `ExternalSimulationOutcome` reload is intentionally incomplete. Reconstructing
  a full outcome from exported artifacts needs an explicit manifest version and
  tests that prove all required model/variable metadata is present.
- Variable roles come from available FMI metadata and conservative adapter rules.
  True scientific state/output semantics still require explicit user selection.
- Input trajectory support is not normalized for the FMPy runtime path.
- Dataset column names are stable for the explicit external helpers, but future
  `core.scenarios.datasets` integration should map them deliberately instead of
  treating them as existing scenario dataset columns.
- Parquet support depends on pandas optional engines and should stay
  dependency-safe.
- PyFMI can remain documented as a possible future backend only. It should not
  become a dependency or backend without a separate approval phase.
- Direct OpenModelica simulation now has a minimal external runtime prototype
  in `core.models_mo.om_runtime`. Metadata/result-file extraction remains
  intentionally conservative and is designed separately from FMU execution.

#### Recommended Next Phases

Historical note: this list records the standalone-external sequence from the
old cycle. Many entries are now implemented or superseded by vNext planning.
For the active current next phase, use
`doc/pyxcybsim_external_layer_documentation_index.md`.

The remaining roadmap is now standalone-external first:

1. Phase 14: explicit external batch runner. Implemented in
   `core.models_mo.external_runner`.
2. Phase 15: external study/case definition layer. Implemented in
   `core.models_mo.external_study`.
3. Phase 16: external population/ensemble design. Designed in
   `doc/pyxcybsim_external_population_ensemble_design.md`.
4. Phase 17: external population/ensemble prototype. Implemented in
   `core.models_mo.external_population`.
5. Phase 18: external dataset bridge design. Designed in
   `doc/pyxcybsim_external_dataset_bridge_design.md`.
6. Phase 19: minimal external dataset bridge prototype. Implemented in
   `core.models_mo.external_dataset_bridge`.
7. Phase 20: external dataset bridge hardening. Implemented in
   `core.models_mo.external_dataset_bridge`.
8. Phase 21: external time-series analysis/metrics design. Designed in
   `doc/pyxcybsim_external_timeseries_analysis_design.md`.
9. Phase 22A: minimal external time-series metrics prototype.
10. Phase 22B: rebuild OpenModelica/FMU tutorial notebooks after the prototype
    validates the public metric artifact shape.
11. Phase 22F: direct OM runtime tutorial migration and gated CybSim smoke.
12. Phase 22G: direct OM runtime metadata and result extraction design.
    Designed in
    `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.
13. Phase 22H: direct OM runtime metadata and result extraction prototype.
    Implemented in `core.models_mo.om_runtime`,
    `core.models_mo._om_metadata`, and `core.models_mo._om_result_files`.
14. Phase 22I: direct OM runtime execution options, inputs, and batch design.
    Designed in
    `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
15. Phase 23: external stochastic population design.
    Designed in `doc/pyxcybsim_external_stochastic_population_design.md`.
16. Phase 24: external stochastic population prototype. Implemented in
    `core.models_mo.external_stochastic_population`.
17. Optional Phase 24A: direct OM sequential options/case/batch prototype.
18. Optional Phase 24B: direct OM input trajectories / table-input design.
19. Optional Phase 24C: direct OM input trajectories prototype, only if needed.
20. Phase 25: external PKNCA/NONMEM export design. Designed in
    `doc/pyxcybsim_external_pknca_nonmem_export_design.md`.
21. Phase 26: external PKNCA/NONMEM export prototype. Implemented in
    `core.models_mo.external_pk_exports`.
22. Phase 27: external `.experimentspec` integration design.
23. Phase 28: external `.experimentspec` parser/IR/validation prototype.
24. Phase 29: external `.experimentspec` execution prototype.
25. Phase 30: tutorial refresh and external `.experimentspec` example.
26. Deferred Phase 30A: direct OM sequential options/case/batch prototype, if
    needed after the tutorial/example refresh. This is the current placement
    for the earlier optional Phase 24A direct OM debt.
27. Phase 31: book documentation integration.
28. Phase 32: final external layer audit and cleanup.

#### Phase 14 Implementation Note

Phase 14 added a serial external batch runner under `core.models_mo`:
`ExternalBatchSpec`, `ExternalExecutionPolicy`, `ExternalFailedCase`,
`ExternalBatchResult`, `ExternalBatchError`, and `run_external_batch`. The
runner executes `ExternalCaseSpec` objects in declaration order through an
injected compatible case runner or the default `run_fmu_external_case` path.
It returns external outcomes and external failures only; it does not create or
consume internal `core.scenarios` case/result types.

#### Phase 15 Implementation Note

Phase 15 added `core.models_mo.external_study` with pure programmatic
definitions for external parameter sets, start-value sets, case definitions,
and study definitions. The builders lower those definitions to
`ExternalCaseSpec` and `ExternalBatchSpec` without executing, importing external
runtimes, using internal `StudyPlan`, or assuming PK/PBPK/PD, dose, regimen,
compartment, mass-balance, linear, nonlinear, or hybrid semantics.

#### Phase 16 Design Note

Phase 16 added `doc/pyxcybsim_external_population_ensemble_design.md`. It
defines the future neutral external population/ensemble boundary for concepts
such as `ExternalPopulationSpec`, `ExternalSubjectSpec`,
`ExternalCovariateSpec`, `ExternalRandomVariableSpec`, `ExternalEnsembleSpec`,
`ExternalPopulationBuildPolicy`, and `ExternalPopulationBuildError`. No code,
runtime feature, optional dependency, scenario conversion, `.experimentspec`
integration, notebook update, or CybSim repository change was introduced.

#### Phase 17 Implementation Note

Phase 17 added `core.models_mo.external_population`, a pure deterministic
prototype for external population and ensemble expansion. It introduces neutral
member-first contracts for explicit ensemble members, population subjects,
replicates/provided samples, covariates, population/ensemble specs, and build
policy. The helpers lower those declarations to `ExternalCaseDefinition`,
`ExternalCaseSpec`, and `ExternalBatchSpec` without executing, importing
external runtimes, generating random samples, adding PyFMI, using internal
scenario types, or integrating with `.experimentspec`.

#### Phase 18 Design Note

Phase 18 added `doc/pyxcybsim_external_dataset_bridge_design.md`. The design
accepts a future explicit dataset/table bridge under `core.models_mo`, likely
`external_dataset_bridge.py`, for mapping `ExternalSimulationOutcome` and
`ExternalBatchResult` objects into PyxCybSim-compatible time-series tables. It
requires explicit external variable, time, identity, unit, metadata,
diagnostic, and failure policies. It does not add code, scenario conversion,
metrics execution, `.experimentspec` integration, PyFMI, notebook updates, or
CybSim repository changes.

#### Phase 19 Implementation Note

Phase 19 added `core.models_mo.external_dataset_bridge`, a pure minimal bridge
from `ExternalSimulationOutcome` and `ExternalBatchResult` to explicit
long-form time-series tables. The bridge requires caller-supplied variable
mappings, validates time vectors and case identity, preserves or exact-matches
units without conversion, propagates explicit metadata columns, and leaves
failed external cases as external diagnostics rather than internal scenario
failures. It does not execute simulations, import optional runtime backends,
add PyFMI, integrate with metrics, convert to scenario result objects, update
notebooks, or modify `CybSim/`.

#### Phase 20 Hardening Note

Phase 20 hardened `core.models_mo.external_dataset_bridge` without changing
the architectural boundary. The bridge now supports explicit scalar unit
conversion through existing PyxCybSim unit utilities, wide bridged tables with
deterministic `<VAR>_UNIT` columns, and external-only failure diagnostics
tables for batch failures. `ExternalBridgedDatasetArtifact` can carry long,
wide, failure, metadata, diagnostics, and provenance payloads. The bridge
still does not import optional runtime backends, call external simulators,
convert to internal scenario result types, integrate with `.experimentspec`,
run metrics, add PyFMI, update notebooks, or inspect `CybSim/`.

#### Phase 21 Design Note

Phase 21 added `doc/pyxcybsim_external_timeseries_analysis_design.md`. The
design keeps future external analysis downstream of `external_dataset_bridge`.
Allowed inputs are `ExternalBridgedDatasetArtifact`, bridged long DataFrames,
or bridged wide DataFrames with explicit unit and variable metadata. Proposed
contracts include `ExternalTimeSeriesAnalysisSpec`, `ExternalMetricSpec`,
`ExternalMetricVariableSpec`, `ExternalMetricArtifact`,
`ExternalMetricDiagnostic`, and `ExternalMetricError`.

The design deliberately excludes direct metrics on `ExternalSimulationOutcome`
or `ExternalBatchResult`, conversion to internal scenario result objects,
`.experimentspec` execution, notebooks, PyFMI, runtime calls, PKNCA/NONMEM, and
PK-specific metrics. It recommends Phase 22A, a small pure generic metrics
prototype, before rebuilding tutorial notebooks.

#### Phase 22A Implementation Note

Phase 22A added `core.models_mo.external_timeseries_metrics`, a pure generic
metrics prototype over bridged external time-series tables. It introduces
`ExternalMetricSpec`, `ExternalMetricVariableSpec`,
`ExternalTimeSeriesAnalysisSpec`, `ExternalMetricResult`,
`ExternalMetricArtifact`, `ExternalMetricDiagnostic`, and
`ExternalMetricError`.

The prototype accepts `ExternalBridgedDatasetArtifact` or bridged long
DataFrames. It computes `final_value`, `min_value`, `max_value`,
`time_of_min`, `time_of_max`, `range`, `mean_value`, and
`auc_trapezoidal` per case and variable. It preserves value units, applies a
deterministic AUC unit string policy, validates finite/non-decreasing time, and
handles non-finite values through an explicit missing-data policy. It does not
call external runtimes, import PyFMI, use internal scenario results, run
PK-specific metrics, update notebooks, or integrate with `.experimentspec`.

#### Phase 22B Tutorial Notebook Note

Phase 22B rebuilt the OpenModelica/FMU tutorial material as new notebooks under
`experiments/tutorial/`:

- `external_openmodelica_fmu_control_tutorial.ipynb`;
- `external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The first notebook demonstrates the low-level external control path:

```text
config
  -> OMSessionController
  -> optional OpenModelica load/check/export
  -> FMU XML metadata
  -> optional FMPyRuntimeBackend simulation
```

The second notebook demonstrates the standalone external workflow:

```text
ExternalCaseSpec / ExternalBatchSpec / external study and population builders
  -> ExternalSimulationOutcome / ExternalBatchResult
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports reload/validation
```

Both notebooks use stable external APIs and guarded optional runtime cells. The
workflow notebook uses deterministic synthetic external outcomes for the main
path so it remains executable without a real FMU, FMPy, OpenModelica,
OMPython, PyFMI, or `CybSim/` contents. No production code, scenario runner,
`.experimentspec` integration, PyFMI backend, legacy notebook compatibility
shim, or `CybSim/` change was introduced.

#### Phase 22C Tutorial Extension Note

Phase 22C extended the Phase 22B tutorial notebooks without adding production
code.

`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` now
separates two runtime paths:

```text
Direct OpenModelica path:
  CybSim/package.mo
    -> OMSessionController.send("simulate(...)")
    -> OMSessionController.send("val(...)")
    -> central.c[lvchems.MD] trajectory plot

FMU path:
  models/models_mo/fmu/Ryu2022/*.fmu
    -> FMPyRuntimeBackend
    -> FMUSimulationResult
    -> ExternalSimulationOutcome
    -> dataset bridge / metrics / trajectory plot
```

At Phase 22C, direct OpenModelica simulation was still notebook-local through
`OMSessionController.send(...)`; no `simulate_model(...)`, `evaluate_variable`
wrapper, scenario engine, or OpenModelica result abstraction was added. This
historical state is superseded by Phase 22E/22F: `core.models_mo.om_runtime`
now provides the direct OM runtime API, and the tutorial uses that API as its
primary direct OM path. The low-level `send(...)` examples remain only for
diagnostic/control use.

The FMU folder audit found the current default recursive FMU search root is
`models/models_mo`, while the default FMU export/output root is
`models/models_mo/fmu`. Bundled/local FMU families should live below:

```text
models/models_mo/fmu/<model_or_family_id>/
```

The Ryu2022 artifact is located at
`models/models_mo/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`.
It is discovered by the existing recursive search helpers and inspected as an
FMI 2.0 Model Exchange FMU. No FMU files were moved and no config defaults were
changed.

`experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`
now adds small matplotlib plots from the bridged long table for the synthetic
`OBS` and `SENSOR` trajectories by external `ID`. These plots consume only the
external dataset bridge output, not raw backend objects or internal scenario
results.

#### Phase 22D Direct OpenModelica Runtime Design Note

Phase 22D added `doc/pyxcybsim_direct_openmodelica_runtime_design.md` as an
audit and design document for a future direct OpenModelica runtime path. It
does not add production code.

The design keeps the direct OpenModelica path parallel to the FMU path:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> external_exports
```

The future direct OM runner should be explicit, likely `run_om_external(...)`
and later `run_om_external_case(...)`, rather than hidden dispatch inside
`run_fmu_external(...)` or `run_fmu_external_case(...)`. The audit confirms
that `OMSessionController.send(...)` is already sufficient as the low-level
mockable control primitive, but a robust runtime needs typed requests,
diagnostics, controlled working directories, explicit output-variable requests,
unit provenance, and pure normalization into `ExternalSimulationOutcome`.

Recommended future contracts include `OMVariableRequest`,
`OMSimulationRequest`, `OMSimulationResult`, `OMSimulationDiagnostic`,
`OMRuntimeCapabilities`, `OMDirectRuntimeBackend`, and `OMRuntimeError`.
Phase 22H normalizes unit provenance toward `request`,
`openmodelica_metadata`, `result_file_metadata`, `modelica_si_fallback`, and
`unknown`, with compatibility for older request names. Unit conversion remains
the responsibility of `external_dataset_bridge`, not the direct OM runtime.

No scenario runner, `.experimentspec` integration, PyFMI backend, notebook
compatibility shim, FMU API change, or `CybSim/` change was introduced.

#### Phase 22E Direct OpenModelica Runtime Prototype Note

Phase 22E added `core.models_mo.om_runtime`, a minimal direct OpenModelica
runtime path parallel to the FMU/FMPy path.

Implemented flow:

```text
OMSimulationRequest
  -> OMDirectRuntimeBackend
  -> OMSimulationResult
  -> ExternalSimulationOutcome
  -> external_dataset_bridge / external_timeseries_metrics / external_exports
```

The backend uses `OMSessionController.send(...)` for controlled
OpenModelica commands. It can load CybSim, check class existence, run
`simulate(...)`, and extract requested variable trajectories with repeated
`val(variable, time)` calls. It is mockable through injected controllers and
does not create a real OMPython session until a real backend run is invoked.

The prototype supports explicit user-declared variable units, explicit
Modelica/SI default fallback, and per-variable `unit_source` provenance. It
does not infer units from variable names and does not perform unit conversion;
conversion remains in `external_dataset_bridge`.

Parameter and start-value overrides are encoded only for conservative scalar
values through OpenModelica `-override` simulation flags. Complex values are
rejected with `OMRuntimeError`.

`run_om_external_case(...)` is an explicit OM-request-based helper. It does not
consume the FMU-specific `ExternalCaseSpec` and does not alter the stable FMU
runner APIs.

#### Phase 22F Direct OM Tutorial Migration and Gated Smoke Note

Phase 22F migrated
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb` so the
primary direct OpenModelica execution workflow uses the `core.models_mo`
`om_runtime` API instead of notebook-local `simulate(...)` and `val(...)`
commands.

The tutorial now presents the direct OM API path as:

```text
OMVariableRequest
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
  -> external_dataset_bridge
  -> external_timeseries_metrics
  -> matplotlib plot
```

The inspected `run_om_external(...)` contract returns an
`ExternalSimulationOutcome` directly, so the notebook does not call
`om_result_to_external_outcome(...)` a second time. The lower-level explicit
conversion path remains documented as:

```text
OMDirectRuntimeBackend.simulate(...)
  -> OMSimulationResult
  -> om_result_to_external_outcome(...)
  -> ExternalSimulationOutcome
```

Manual `OMSessionController.send(...)` remains only in the short
OpenModelica diagnostic/control section.

The real CybSim smoke targets:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

and requests:

```text
central.c[lvchems.MD] -> central_concentration
```

It skips cleanly if OMPython, OpenModelica, `CybSim/package.mo`, the target
class, simulation execution, or requested variable extraction is unavailable.
If the real smoke is skipped, the downstream bridge/metrics/plot section uses
an explicitly labelled synthetic `ExternalSimulationOutcome`, keeping the
book-friendly workflow executable.

Unit policy for `central.c[lvchems.MD]` remains conservative: Phase 22F does
not infer units from the variable name and does not add OpenModelica unit
metadata querying. The tutorial request uses `unit=None` and
`unit_source="unknown"` while preserving/exposing `unit_source` provenance when
available. Unit conversion remains in `external_dataset_bridge`.

The Ryu2022 FMU section remains a separate FMU/FMPy path:

```text
CybSim-derived Ryu2022 FMU
  -> FMU/FMPy runtime
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> dataset bridge
  -> metrics
  -> plot
```

Phase 22G designed direct OM metadata/result extraction, Phase 22H implemented
the conservative metadata/provenance prototype, and Phase 22I designed direct
OM execution options, input trajectories, and batch execution without
implementing runtime features.

Remaining direct OM implementation debt is still tracked separately:

- result-file parsing and making result-file parsing primary remain deferred;
- richer simulation options remain deferred until a safe allowlisted option
  policy is prototyped;
- input trajectories/external inputs remain deferred because they may require
  Modelica-specific tables, `CombiTimeTable`, external files, wrapper models,
  redeclarations, or model changes;
- direct OM batch execution, `ExternalBatchSpec` relationship,
  `ExternalExecutionPolicy` reuse/non-reuse, failure handling, per-case working
  directories, result-file collision policy, timeout policy, and parallel
  execution safety remain future prototype work.

#### Phase 22G Direct OM Metadata and Result Extraction Design Note

Phase 22G added
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.
It is a design-only phase and did not change production runtime code.

The design identifies the current direct OM limitations:

- values are extracted with repeated `val(...)` calls;
- unit/displayUnit/quantity/comment/causality/variability metadata are not
  reliably queried yet;
- result files are recorded as paths but not parsed;
- result-file lifecycle must handle Windows locks such as
  `PermissionError [WinError 32] ... *_res.mat`;
- direct OM batch execution and input trajectories remain out of scope.

The recommended Phase 22H path is conservative: keep `val(...)` as the default
extraction route, add metadata/provenance normalization and cleanup diagnostics
behind private helpers, and treat result-file parsing as secondary unless a
dependency-safe parser path proves robust. Direct OM and FMU/FMPy execution
remain separate public paths.

#### Phase 22H Direct OM Metadata and Result Extraction Prototype Note

Phase 22H implemented the accepted conservative subset of the Phase 22G design.

Implemented:

- `core.models_mo._om_metadata`, a private helper for normalized unit-source
  provenance and optional fake-testable OpenModelica metadata queries;
- `core.models_mo._om_result_files`, a private helper for result-file path,
  format, source, ownership, and cleanup provenance;
- optional `query_variable_metadata` support on direct OM requests and the
  `run_om_external(...)` convenience path;
- normalized new unit-source provenance values:
  `request`, `openmodelica_metadata`, `result_file_metadata`,
  `modelica_si_fallback`, and `unknown`;
- compatibility for legacy request values such as `user`, `openmodelica`, and
  `modelica_si_default`;
- non-fatal cleanup diagnostics for runtime-owned temporary directories,
  including Windows result-file locks reported as
  `PermissionError [WinError 32]`;
- fake tests covering request units, missing metadata, metadata query failure,
  metadata conflict, result-file provenance, cleanup diagnostics, and unchanged
  downstream bridge/metrics behavior.

The primary direct OM extraction path remains OpenModelica `val(...)`.
Result-file parsing remains deferred and secondary. Phase 22H does not add
richer simulation options, input trajectories, direct OM batch execution,
parallel execution, `ExternalBatchSpec` integration, `.experimentspec`
integration, PyFMI support, or changes under `CybSim/`.

#### Phase 22I Direct OM Execution Options, Inputs, and Batch Design Note

Phase 22I added
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.
It is a design-only phase and does not change production runtime behavior.

The design keeps direct OM execution single-run oriented after Phase 22H:
`OMSimulationRequest` and `run_om_external(...)` remain the explicit direct OM
API, values continue to come from `val(...)`, and result-file parsing remains
secondary/deferred. Future richer simulation options should be explicit,
allowlisted, provenance-recorded fields rather than arbitrary OpenModelica
command strings. Direct OM input trajectories remain Modelica-specific design
work because they may require `CombiTimeTable`, external table files, wrapper
models, redeclarations, or model changes.

Phase 22I recommends continuing directly to Phase 23, with guardrails: Phase 23
must remain backend-neutral and must not require direct OM batch execution,
direct OM input trajectories, parallel OM execution, `.experimentspec`
execution, or conversion into internal `core.scenarios` runtime objects.

#### Phase 23 External Stochastic Population Design Note

Phase 23 added `doc/pyxcybsim_external_stochastic_population_design.md`. It is
a design-only phase and does not change production runtime or population code.

The design keeps stochastic population support backend-neutral. It defines a
future materialization-first path for random variables, deterministic
covariates, parameter/start override rules, stable subject IDs, seed
provenance, subject/case tables, and fake/request-level backend mappings.
Execution remains separate from materialization.

The mandatory Phase 23 roadmap decision is to continue directly to Phase 24:
External Stochastic Population Prototype. Direct OM sequential batch execution,
direct OM input trajectories, direct OM parallel execution, PKNCA/NONMEM
export, and `.experimentspec` integration remain non-blocking debt and should
not be required by the Phase 24 prototype.

#### Phase 24 External Stochastic Population Prototype Note

Phase 24 implemented the conservative materialization-first stochastic
population prototype in `core.models_mo.external_stochastic_population`.

Implemented:

- backend-neutral stochastic population dataclasses;
- `fixed`, `normal`, `lognormal`, `uniform`, and `categorical` random
  variables;
- deterministic covariate materialization;
- fixed, direct, multiplicative, and affine parameter/start-value rules;
- stable subject IDs and case IDs;
- reproducible SHA-256-derived per-subject/per-variable streams;
- materialization records carrying population, subject, case, seed,
  covariate, random-variable, parameter, start-value, metadata, and provenance
  fields;
- request-level mapping helpers for FMU-shaped `ExternalCaseSpec` and single
  direct OM `OMSimulationRequest`.

The Phase 24 prototype does not execute simulations, add direct OM batch
execution, add direct OM input trajectories, add parallel OM execution,
implement PKNCA/NONMEM export, integrate `.experimentspec`, import
`core.scenarios`, add PyFMI support, or change `CybSim/`.

The mandatory Phase 24 roadmap decision is to continue to Phase 25: External
PKNCA/NONMEM Export Design. Direct OM execution debt remains non-blocking for
that export-design phase.

#### Phase 25 External PKNCA/NONMEM Export Design Note

Phase 25 designed table-only external PKNCA/NONMEM export support in
`doc/pyxcybsim_external_pknca_nonmem_export_design.md`.

The design recommends that Phase 26 consume bridged external long tables plus
explicit observation-variable mappings, explicit dose/event sources, optional
Phase 24 stochastic population materialization metadata, and conservative unit
policies. It proposes PKNCA concentration/dose table artifacts and
NONMEM-compatible event/observation datasets with CSV/JSON/manifest outputs
through the existing external export style.

The design does not add export implementation, R/PKNCA execution, NONMEM
execution, NONMEM control streams, direct OM batch execution, direct OM input
trajectories, real stochastic execution, `.experimentspec` integration,
`core.scenarios` coupling, PyFMI support, or direct CybSim edits.

The mandatory Phase 25 roadmap decision is to continue to Phase 26 — External
PKNCA/NONMEM Export Prototype. Remaining direct OM execution debt and real
stochastic execution debt are non-blocking for table-only export artifacts.

#### Phase 26 External PKNCA/NONMEM Export Prototype Note

Phase 26 implemented the table-only external PKNCA/NONMEM export prototype in
`core.models_mo.external_pk_exports`.

Implemented:

- `ExternalObservationMapping`;
- `ExternalDoseTableSpec`;
- `ExternalPKNCAExportSpec`;
- `ExternalNONMEMExportSpec`;
- `ExternalPKNCAExportArtifact`;
- `ExternalNONMEMExportArtifact`;
- `ExternalPKExportDiagnostic`;
- `ExternalPKExportError`;
- `build_external_pknca_tables(...)`;
- `build_external_nonmem_dataset(...)`;
- `write_external_pknca_export(...)`;
- `write_external_nonmem_export(...)`;
- `external_pk_export_paths(...)`.

The prototype consumes bridged external long tables and explicit dose tables.
It generates PKNCA-compatible concentration/dose tables and NONMEM-compatible
event/observation datasets. It preserves selected population/covariate
metadata, keeps dose/event inputs explicit, preserves units without broad unit
conversion, requires or diagnoses CMT mappings according to the export spec,
and writes deterministic CSV/JSON/manifest artifacts.

The prototype does not call R/PKNCA, does not call NONMEM, does not generate
NONMEM control streams, does not parse NONMEM results, does not implement
direct OM batch execution or input trajectories, does not integrate
`.experimentspec`, does not import `core.scenarios`, does not add PyFMI
support, and does not change `CybSim/`.

The mandatory Phase 26 roadmap decision is to continue to Phase 27 — External
`.experimentspec` Integration Design. Remaining direct OM execution debt, real
stochastic execution, R/PKNCA execution, NONMEM execution/control streams, and
export hardening are non-blocking for that design phase.

#### Phase 27 External .experimentspec Integration Design Note

Phase 27 designed external `.experimentspec` integration in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

The design keeps external execution explicit and separate from the current
internal `.experimentspec` scenario path. The current `.experimentspec`
implementation remains `VERSION: 1.0`, internal-engine oriented, and rejects
`engine = modelica` as a reserved future extension. Phase 27 recommends a
version-gated external branch, preferably `VERSION: 1.1`, with explicit blocks
such as:

- `EXTERNAL_MODEL`;
- `EXTERNAL_RUNTIME`;
- `EXTERNAL_VARIABLES`;
- `EXTERNAL_POPULATION`;
- `EXTERNAL_DATASETS`;
- `EXTERNAL_METRICS`;
- `EXTERNAL_EXPORTS`;
- `EXTERNAL_DOSE_SOURCES`, when dose/event sources need a separate block.

The proposed future IR should lower to external contracts such as
`FMUSimulationRequest`, `OMSimulationRequest`,
`ExternalStochasticPopulationSpec`, external dataset/metric descriptors,
`ExternalPKNCAExportSpec`, and `ExternalNONMEMExportSpec`. It should not lower
external declarations into internal `StudyPlan`, `SimResult`, `ResultCase`,
`FailedCase`, or `RunOutcome` objects.

Phase 27 did not modify parser, IR, validator, lowering, execution, notebooks,
runtime code, or tests. It did not add direct OM batch execution, direct OM
input trajectories, real stochastic execution, R/PKNCA execution, NONMEM
execution/control streams/result parsing, `.experimentspec` implementation, or
PyFMI support.

The mandatory Phase 27 roadmap decision is to continue to Phase 28 — External
`.experimentspec` Parser/IR/Validation Prototype. Blocking debt before Phase 28
is none. Remaining direct OM execution debt, real stochastic execution,
R/PKNCA/NONMEM execution, export hardening, and external execution remain
non-blocking for parser/IR/static validation.

#### Phase 28 External .experimentspec Parser/IR/Validation Prototype Note

Phase 28 implemented the first conservative external `.experimentspec`
parser/IR/validation prototype in `core.scenarios.experiment_specs`.

Implemented public declaration names:

- `ExternalBackendKind`;
- `ExternalModelRefDecl`;
- `ExternalRuntimeDecl`;
- `ExternalVariableDecl`;
- `ExternalDoseSourceDecl`;
- `ExternalPKExportDecl`;
- `ExternalExperimentDecl`.

Implemented parser subset:

- `VERSION: 1.1` external branch gate;
- `EXTERNAL_MODEL`;
- `EXTERNAL_RUNTIME`;
- `EXTERNAL_VARIABLES`;
- `EXTERNAL_DOSE_SOURCES`;
- `EXTERNAL_EXPORTS`.

The parser preserves requested variable order, aliases, roles, required flags,
units, unit-source strings, parameter overrides, start-value overrides,
selected backend options, explicit dose-source declarations, and table-only
PKNCA/NONMEM export declarations.

Implemented validation:

- external declarations require `VERSION: 1.1`;
- external blocks in V1.0 are rejected;
- unknown backend values are rejected;
- FMU declarations require `fmu_path`;
- direct OM/OpenModelica declarations require `model_class`;
- requested variables are required and aliases must be unique;
- variable roles and `unit_source` values are allowlisted;
- runtime time settings are checked for simple coherence;
- unsupported direct OM input-trajectory/batch/parallel backend options are
  rejected;
- PKNCA/NONMEM exports require explicit observation mappings;
- NONMEM exports with `require_cmt = true` require explicit `cmt`;
- export dose-source references must point at declared external dose sources.

Phase 28 did not add external execution or inert external lowering descriptors.
It added a defensive `lower_experiment_spec(...)` guard so external specs cannot
enter the internal lowering/model-binding path accidentally.

Phase 28 did not implement direct OM batch execution, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
support, or internal scenario runtime-object conversion.

The mandatory Phase 28 roadmap decision is to continue to Phase 29 — External
`.experimentspec` Execution Prototype. Blocking debt before Phase 29 is none
for a conservative single-run explicit external execution prototype. Remaining
direct OM batch/input/parallel debt, real stochastic execution, R/PKNCA/NONMEM
execution, and export hardening remain non-blocking.

#### Phase 29 External .experimentspec Execution Prototype Note

Phase 29 adds an explicit external `.experimentspec` execution prototype in
`core.scenarios.experiment_specs.external_execution`.

New public entry points:

- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

New prepared/result contracts:

- `LoweredExternalExperiment`;
- `LoweredExternalModelSpec`;
- `LoweredExternalRuntimeSpec`;
- `LoweredExternalVariableSpec`;
- `LoweredExternalDoseSourceSpec`;
- `LoweredExternalPKExportSpec`;
- `ExternalExperimentRunResult`;
- `ExternalExperimentDiagnostic`;
- `ExperimentSpecExternalExecutionError`.

The prototype is intentionally single-run only. FMU declarations map to the
existing external FMU runner (`run_fmu_external(...)`) or to an injected fake
runner in tests. Direct OM declarations map to `OMSimulationRequest` and
`run_om_external(...)` or to an injected fake runner in tests.

Variable declarations preserve source names, aliases, required flags, roles,
units, and `unit_source` provenance. A default external dataset bridge artifact
can be built from the `ExternalSimulationOutcome`, and table-only PKNCA/NONMEM
exports can be constructed when the `.experimentspec` declares an explicit
export and the caller supplies the referenced dose table.

The internal `lower_experiment_spec(...)` guard remains active. External specs
do not enter internal model binding, internal lowering, `run_study`,
`run_plan`, `run_cases`, `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`,
or `RunOutcome`.

Phase 29 does not implement direct OM batch execution, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
support, or direct CybSim edits.

The mandatory Phase 29 roadmap decision is to continue to Phase 30 — Tutorial
Refresh and External `.experimentspec` Example. Blocking debt before Phase 30
is none for a tutorial/example based on the explicit single-run path. Direct
OM batch/input/parallel debt, real stochastic execution, R/NONMEM runtime work,
and broader export hardening remain non-blocking.

#### Phase 30 Tutorial Refresh and External .experimentspec Example Note

Phase 30 adds a minimal fake-first tutorial/example for the external
`VERSION: 1.1` declarative path:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

The example uses the existing public Phase 29 entry points:

- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

The tutorial spec declares `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
`EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, and `EXTERNAL_EXPORTS`. The
script parses and validates the file, prepares/lowers it through the explicit
external path, runs it with an injected deterministic fake FMU runner, builds
the default external bridge artifact, and constructs an in-memory table-only
PKNCA concentration/dose artifact from an explicit dose table.

This is tutorial/status material only. Phase 30 does not add production PyFMI
support, direct OM batch execution, direct OM input trajectories, direct OM
parallel execution, real stochastic execution, R/PKNCA execution, NONMEM
execution/control streams/result parsing, or conversion into internal
scenario runtime objects.

The mandatory Phase 30 roadmap decision is to insert Phase 30A — Direct OM
Sequential Options/Case/Batch Prototype before Phase 31 book documentation
integration. Blocking debt before Phase 30A is none for a fake-tested direct OM
case/options/batch prototype. Direct OM input trajectories, direct OM parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution, and
broader export/orchestration hardening remain non-blocking.

#### Phase 30A Direct OM Sequential Options/Case/Batch Prototype Note

Phase 30A adds a direct OpenModelica external case and sequential batch layer
in `core.models_mo.om_external_runner`.

New public module-level contracts:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `OMExternalRunnerError`;
- `OMExternalBackendOptionError`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`.

The prototype is external-layer only. It maps direct OM cases into
`OMSimulationRequest`, executes cases sequentially through an injected runner
or `run_om_external(...)`, preserves `ExternalSimulationOutcome` as the shared
downstream result contract, and never converts direct OM outcomes into
internal scenario runtime objects.

Implemented policy:

- direct OM cases use `modelica_class`, requested `OMVariableRequest` values,
  scalar parameter overrides, scalar start-value overrides, explicit time grid,
  optional working directory, deterministic result-file stem, metadata, and
  provenance;
- accepted safe `backend_options` are `load_cybsim`,
  `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported options are rejected explicitly rather than passed to
  OpenModelica command strings;
- per-case working directories are deterministic when a caller-owned batch root
  is supplied, and caller-owned directories are preserved;
- sequential batch execution preserves order, supports fail-fast or
  continue-on-error behavior, collects partial successes, and records
  structured failures/diagnostics;
- cleanup warnings from `om_runtime`, including Windows file-lock style
  failures, remain diagnostics and do not turn successful outcomes into failed
  cases.

Phase 30A adds `tests/test_om_external_runner.py` with the standard `sandbox`
marker. The tests use fake runners and do not require real OpenModelica,
OMPython, CybSim resources, FMU execution, notebooks, R/PKNCA, NONMEM, or
PyFMI.

Phase 30A does not implement direct OM input trajectories, external input
tables, `CombiTimeTable` workflows, direct OM parallel execution,
`.experimentspec` parser/IR expansion, `.experimentspec` batch execution,
real stochastic execution, R/PKNCA execution, NONMEM execution/control
streams/result parsing, PyFMI support, or direct CybSim edits.

The mandatory Phase 30A roadmap decision is to continue to Phase 31 — Book
Documentation Integration. Blocking debt before Phase 31 is none. Remaining
input-trajectory, external-table, parallel direct OM, real-backend smoke,
stochastic execution, R/PKNCA, NONMEM, and broader export/orchestration debt is
tracked as non-blocking.

#### Phase 31 Book Documentation Integration Note

Phase 31 adds book/user-facing documentation sources and does not change the
public runtime API.

New current documentation:

- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`.

The book integration document is the current synthesis source for external
architecture, FMU/FMPy execution, direct OpenModelica single-run and sequential
batch support, external dataset bridge/metrics/exports, stochastic population
materialization, table-only PKNCA/NONMEM exports, external `.experimentspec`
`VERSION: 1.1`, and the fake-first tutorial workflow.

The future debt document is the current debt register for direct OM input
trajectories, external input tables, `CombiTimeTable` workflows, direct OM
parallel execution, real-session timeout hardening, real stochastic execution,
R/PKNCA execution, NONMEM execution/control/result parsing, export hardening,
optional real backend smoke coverage, broader orchestration, and future
external `.experimentspec` expansion.

Phase 31 does not add runtime/parser/IR/execution changes, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control streams/result parsing, PyFMI
production support, new `.experimentspec` features, or internal scenario
runtime-object conversion.

The mandatory Phase 31 roadmap decision is to continue to Phase 32 — Final
External Layer Audit and Cleanup. Blocking debt before Phase 32 is none.
Remaining future-version debt is tracked as non-blocking in
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

#### Phase 32 Final External Layer Audit and Cleanup Note

Phase 32 adds the final handoff/status report:

- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md`.

No public runtime API changes were made in Phase 32.

Confirmed current public surfaces:

- package-level external modules exported from `core.models_mo.__init__`,
  including `om_external_runner`;
- explicit external `.experimentspec` declarations and entry points exported
  from `core.scenarios.experiment_specs.__init__`;
- direct OM sequential case/options/batch contracts remain in
  `core.models_mo.om_external_runner`;
- external `.experimentspec` execution remains in
  `core.scenarios.experiment_specs.external_execution`.

Phase 32 confirms that external execution remains external. External outcomes
are not converted into internal scenario runtime objects, and external
`.experimentspec` execution does not route through internal `run_study`,
`run_plan`, or `run_cases`.

The current Phases 22F-32 external-layer development cycle is closed. Future
work should start from
`doc/pyxcybsim_external_layer_future_technical_debt.md` and
`doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md`.


## Source 20: PyxCybSim External Model Expression Inputs Design

- Original path before consolidation: `doc/pyxcybsim_external_model_expression_inputs_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_expression_inputs_design.md`

### PyxCybSim External Model Expression Inputs Design

Status: External Layer vNext Phase X1 design contract. This document does not
implement parser, runtime, evaluator, wrapper generation, or OpenModelica
execution behavior. It records the lower-level contract that later phases must
follow before any `VERSION: 1.2` external `.experimentspec` syntax becomes
active.

#### 1. Current Context

External `.experimentspec` support currently uses `VERSION: 1.1` with explicit
external sections:

```text
EXTERNAL_MODEL
EXTERNAL_RUNTIME
EXTERNAL_VARIABLES
EXTERNAL_DOSE_SOURCES
EXTERNAL_EXPORTS
```

That contract remains unchanged. `EXTERNAL_DOSE_SOURCES` and the current
`dose_tables` execution argument are table-only export inputs for downstream
PKNCA/NONMEM artifacts. They are not solver input trajectories.

Internal `DYNAMIC_INPUT` belongs to the internal `.experimentspec` execution
contract. It must not be enabled directly for external specs and must not be
used as the source of truth for Direct OM input trajectories.

The current Direct OM external layer has four separate paths:

1. Scalar parameter/start override path:
   - simulates the original Modelica class;
   - passes values through `parameter_overrides` or start-value overrides;
   - works only for quantities OpenModelica accepts as overridable.
2. Explicit wrapper path:
   - simulates a wrapper Modelica class, not the original target class;
   - passes file/table parameters such as `inputFileName` and
     `inputTableName`;
   - requires a real wrapper source, for example
     `CombiTimeTableSmoke.TableSignal`.
3. Input trajectory preparation:
   - prepares deterministic table artifacts;
   - records table path, table name, interpolation, extrapolation, units, and
     ownership;
   - does not generate arbitrary Modelica wrappers.
4. Unsupported dynamic target path:
   - rejects requests where no scalar override, connector, or wrapper contract
     exists;
   - preserves diagnostics instead of silently reinterpreting the target.

The `biCmpPK` dose-override investigation demonstrated the key boundary:
`desk.Dose.miV` is not safely driven by OpenModelica `-override`, while
`desk.Dose.m` can be used as a scalar override target in that smoke. That smoke
remains scalar override evidence, not dynamic input trajectory evidence.

Phase 2C proved real table consumption only for an explicit generic wrapper:

```text
OMInputTrajectory
  -> modelica_text table file
  -> inputFileName/inputTableName wrapper parameters
  -> CombiTimeTableSmoke.TableSignal
  -> CombiTimeTable(tableOnFile=true)
  -> OpenModelica output y
```

#### 2. Target Capability

The future expression-input feature should allow external users to declare
safe, deterministic, expression-defined trajectories for external model inputs.

The first executable policy is table-first:

```text
external expression declaration
  -> inert PyxCybSim expression AST
  -> static validation
  -> model/wrapper binding validation
  -> explicit simulation-grid sampling
  -> Modelica text table artifact
  -> explicit wrapper file/table parameters
  -> Direct OM simulation of wrapper class
```

The feature must not execute user Python, import callables, evaluate raw
Modelica strings, rewrite arbitrary Modelica sources, or reuse internal
scenario input compilation semantics.

#### 3. Source Syntax Contract

The future source version gate is:

```text
VERSION: 1.2
```

The canonical first section name is:

```text
EXTERNAL_INPUT_TRAJECTORIES
```

`EXTERNAL_INPUTS` remains reserved as a possible later umbrella namespace, but
it must be rejected in the first parser phase. External `DYNAMIC_INPUT` must
also remain rejected.

A representative future source shape is:

```text
VERSION: 1.2

EXTERNAL_MODEL:
backend = openmodelica
model_class = CombiTimeTableSmoke.TableSignal
package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
start_time = 0 s
stop_time = 86400 s
number_of_intervals = 200
time_unit = s

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(2*pi*time/(24 h)))
```

This example is design guidance only. X2 will decide the exact parser grammar
and error wording.

The first contract should support one scalar expression trajectory per target
input. Multi-column shared tables, separate input grids, refined grids,
case-parameter symbols, covariate symbols, stochastic expressions, and event
helpers are deferred.

#### 4. Expression AST Contract

Expression source text is declarative data. It must be parsed into a
PyxCybSim-owned inert AST.

The AST should preserve:

- original source text;
- target input name;
- source span or section context for diagnostics;
- referenced symbols;
- referenced units;
- function/operator names;
- normalized tree nodes for validation and later evaluation.

Initial node families:

- numeric literal;
- unit-bearing quantity;
- symbol reference;
- unary operator;
- binary operator;
- pure function call.

Initial allowed symbols:

```text
time
pi
```

Initial allowed operators:

```text
+  -  *  /  **  ^
unary +
unary -
parentheses
```

Initial allowed functions:

```text
sin
cos
exp
log
sqrt
min
max
clip
abs
```

Rejected in the first contract:

- Python `lambda`, callables, imports, `eval`, `exec`, comprehensions, or
  attribute access;
- raw Modelica expression strings;
- user-defined function names;
- boolean conditionals, `ifelse`, `heaviside`, `pulse_train`, and event-like
  helper functions;
- random or stochastic functions;
- implicit references to case parameters, covariates, subjects, arms, or
  internal scenario objects.

#### 5. Unit And Time Semantics

`time` is the independent variable. It has the experiment runtime time unit.

The first Direct OM table backend writes numeric table time in simulation
seconds. Source time units and conversion policy must be preserved in
provenance.

Unit validation must happen before numeric sampling is accepted:

- trigonometric, logarithmic, and exponential arguments must be dimensionless;
- `sqrt` must preserve dimensional consistency according to the existing unit
  policy chosen by the validator;
- addition/subtraction require compatible dimensions;
- multiplication/division propagate dimensions;
- the final expression unit must be compatible with the target wrapper input
  unit;
- unit conversions must be deterministic and recorded.

No phase may silently alter solver semantics, interpolation semantics, ZOH
semantics, state-jump semantics, or PK interpretation to make units pass.

#### 6. Validation Stages

Future phases should validate in this order:

1. Source version and section validation:
   - `VERSION: 1.2` is required for `EXTERNAL_INPUT_TRAJECTORIES`;
   - `VERSION: 1.1` remains unchanged and rejects expression-input sections;
   - `EXTERNAL_INPUTS` is reserved and rejected;
   - external `DYNAMIC_INPUT` is rejected.
2. Syntax validation:
   - expression text parses into inert AST;
   - duplicate target names are rejected;
   - missing `kind`, `sample`, `interpolation`, or values are rejected.
3. Static expression validation:
   - only approved symbols, operators, and functions are allowed;
   - referenced symbols are recorded;
   - forbidden Python/Modelica markers are rejected.
4. Unit validation:
   - time and value units are dimensionally valid;
   - expression result is compatible with the declared or bound target unit.
5. Model and wrapper binding validation:
   - scalar override declarations remain separate from dynamic trajectories;
   - expression trajectories require a known wrapper/input contract;
   - unsupported targets produce diagnostics rather than runtime fallbacks.
6. Sampling policy validation:
   - first policy is `sample = simulation_grid`;
   - the simulation grid is finite, monotonic, and bounded by runtime start/stop;
   - all sampled values must be finite.
7. Table artifact validation:
   - one scalar table per input in the first contract;
   - table format is `modelica_text`;
   - table path, table name, ownership, interpolation, and extrapolation are
     deterministic.
8. Runtime binding validation:
   - wrapper parameters for file path and table name are explicit;
   - wrapper class, not original class, is simulated for table-bound inputs;
   - Direct OM parallel-safety diagnostics own per-case artifact isolation.

#### 7. Lowering Contract

The lower-level representation may use new internal names in later phases, but
the semantic boundary should be:

```text
ExternalExpressionInputDecl
  -> ValidatedExternalExpressionInput
  -> LoweredExternalExpressionInputSpec
  -> SampledExternalInputTrajectory
  -> OMInputTrajectory
  -> OMInputTrajectoryFile
  -> explicit wrapper parameter overrides
```

Lowering remains backend-neutral until table artifacts are materialized.

The lowered spec must preserve:

- external spec version;
- target input name;
- source expression text;
- expression AST metadata;
- source and target units;
- sample policy;
- interpolation and extrapolation policy;
- model binding context;
- wrapper binding context, when available;
- provenance that this feature is external expression-input lowering, not
  internal `DYNAMIC_INPUT`.

Expression declarations do not automatically become scalar overrides. Even a
constant expression inside `EXTERNAL_INPUT_TRAJECTORIES` should follow the
trajectory/table contract unless a later phase defines an explicit conversion
rule.

#### 8. Modelica Table Artifact Contract

The first table materialization target is the Phase 2B/2C `modelica_text`
format:

```text
#1
double u_in(n,2)
t0 v0
t1 v1
...
```

Required artifact metadata:

- trajectory id;
- target input name;
- table file path;
- table format;
- table name;
- file ownership;
- time unit in source and table;
- value unit in source and table;
- interpolation intent, initially `piecewise_constant`;
- extrapolation intent, initially `hold`;
- source expression text;
- wrapper spec id;
- simulated wrapper class;
- original modelica class, if applicable;
- generated parameter overrides;
- per-case working directory and result prefix when execution occurs.

The CSV audit/debug writer remains separate and must not be treated as proof
that `CombiTimeTable(tableOnFile=true)` can consume the file.

#### 9. Wrapper Binding Contract

Dynamic expression inputs require a Modelica-side equation source, connector,
or wrapper. They must not be treated as `-override` assignments to arbitrary
variables.

The first supported runtime-active wrapper path uses an existing explicit
wrapper spec:

```text
binding_kind = explicit_table_file_wrapper
table_source_type = combitimetable
file_parameter_name = inputFileName
table_name_parameter_name = inputTableName
columns = (1, 2)
interpolation = piecewise_constant
extrapolation = hold
```

Wrapper metadata must distinguish:

- `original_modelica_class`: the conceptual external model target, when known;
- `simulated_modelica_class`: the class passed to Direct OM;
- `wrapper_class`: the Modelica wrapper class, if different;
- `wrapper_source_path`: controlled wrapper source;
- `wrapper_spec_id`: registry id;
- `target_input`: connector/input/parameter being driven;
- result variable mappings and aliases.

If no wrapper spec exists, the system must reject the expression input with
clear diagnostics. It must not generate a hidden wrapper, rewrite CybSim source,
or silently fall back to scalar override.

Generated wrappers remain deferred to W4/X8 and require a separate controlled
artifact policy.

#### 10. Provenance Contract

Future runtime requests and results should retain enough metadata to audit the
source-to-runtime chain:

- `.experimentspec` path and version;
- `EXTERNAL_INPUT_TRAJECTORIES` declaration source;
- expression source text;
- normalized AST summary;
- target input name;
- source time/value units;
- target time/value units;
- sample policy and concrete sample grid;
- interpolation and extrapolation policies;
- table format;
- table file path and table name;
- table file ownership and cleanup policy;
- wrapper spec id;
- wrapper class and wrapper source path;
- original versus simulated Modelica class;
- generated parameter overrides for wrapper file/table parameters;
- Direct OM working directory, result prefix, result file, logs, and
  diagnostics;
- proof status: prepared-only, fake-bound, real-wrapper-smoked, or failed.

#### 11. Diagnostics Contract

Diagnostics must be specific enough to prevent accidental semantic fallbacks.

Required diagnostic classes:

- unsupported external section/version;
- reserved `EXTERNAL_INPUTS` use;
- external `DYNAMIC_INPUT` use;
- invalid expression syntax;
- forbidden callable, Python marker, import marker, or raw Modelica marker;
- unknown symbol or function;
- unit incompatibility;
- missing simulation grid;
- non-finite sampled time or value;
- target input not found in model/wrapper contract;
- attempt to drive non-overridable value by scalar override;
- missing wrapper spec;
- wrapper binding kind mismatch;
- wrapper parameter collision;
- table write failure;
- Direct OM request preparation failure;
- wrapper package load or class-not-found failure;
- runtime simulation failure with preserved OpenModelica logs.

Every dynamic/expression-input failure should report:

- original model class;
- simulated model class, if known;
- wrapper class and source path, if known;
- target input;
- table file path and table name, if prepared;
- parameter overrides generated or attempted;
- OpenModelica command/request fields and logs when runtime has started.

#### 12. Future Phase Test Matrix

Phase X2 - parser and inert IR:

- accept minimal `VERSION: 1.2` with `EXTERNAL_INPUT_TRAJECTORIES`;
- reject expression-input sections in `VERSION: 1.1`;
- reject external `DYNAMIC_INPUT`;
- reject reserved `EXTERNAL_INPUTS`;
- preserve source text and target names without lowering.

Phase X3 - static and model-bound validation:

- reject unknown symbols/functions;
- reject forbidden Python/Modelica markers;
- enforce unit/dimension checks;
- reject unknown target inputs;
- reject missing wrapper specs for dynamic targets.

Phase X4 - backend-neutral lowering:

- create inert lowered expression-input specs;
- preserve source, units, sample policy, interpolation, and provenance;
- keep specs without expression inputs behavior-compatible with `VERSION: 1.1`.

Phase X5 - evaluator and table materialization:

- evaluate trusted AST only;
- sample deterministically on the simulation grid;
- reject non-finite values;
- write deterministic `modelica_text` tables;
- record table and expression provenance.

Phase X6/W3 - Direct OM wrapper integration:

- fake runner observes wrapper file/table parameter overrides;
- requests record original class versus wrapper class;
- table artifacts require explicit wrapper contracts;
- optional real CombiTimeTable smoke passes or skips cleanly.

Phase W4/X8 - optional wrapper generation:

- generated source is deterministic, reviewable, and manifest-tracked;
- no raw user Modelica fragments;
- generated artifacts live under controlled output paths, not hidden runtime
  temp directories.

#### 13. Migration Notes From VERSION: 1.1

`VERSION: 1.1` remains the current external `.experimentspec` runtime
contract. It must continue to parse and validate existing external files
without expression-input sections.

No current `EXTERNAL_DOSE_SOURCES` or `dose_tables` behavior changes. Those
artifacts remain export-only.

No existing external runner injection path should require expression-input
objects when a spec omits `EXTERNAL_INPUT_TRAJECTORIES`.

`EXTERNAL_INPUT_TRAJECTORIES` belongs to `VERSION: 1.2` only. Parser support is
deferred to X2.

#### 14. Explicit Exclusions

X1 does not add:

- parser support for `VERSION: 1.2`;
- `EXTERNAL_INPUT_TRAJECTORIES` runtime behavior;
- `EXTERNAL_INPUTS` behavior;
- direct external `DYNAMIC_INPUT`;
- Python callables;
- raw Modelica expression strings;
- internal `DoseEvent`, `UFunctionEvent`, `InputOptions`, or `compile_inputs`
  coupling;
- automatic `dose_tables` to solver-input conversion;
- hidden Modelica source rewriting;
- arbitrary wrapper generation;
- Direct OM real parallel execution;
- FMU input trajectories;
- PyFMI production support;
- R/PKNCA execution;
- NONMEM execution.

#### 15. Recommended Following Phase

Recommended next phase:

```text
External Layer vNext Phase X2 - VERSION 1.2 Parser And Inert IR
```

Reason:

The source contract, reserved names, expression AST boundary, validation
sequence, table-first lowering policy, wrapper binding boundary, provenance
requirements, and future test matrix are now recorded. The next safe step is
to implement parser and inert IR support only, with no validation/lowering/
runtime/evaluator behavior beyond preserving declarations and rejecting
reserved or forbidden sections.


## Source 21: PyxCybSim External Model Scenario Adapter Design

- Original path before consolidation: `doc/pyxcybsim_external_model_scenario_adapter_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_scenario_adapter_design.md`

### PyxCybSim External Model Scenario Adapter Design

Phase 4 design note for CybSim/OpenModelica access.

> Phase 13 boundary update: this document records the earlier adapter design,
> but the active roadmap now treats external Modelica/FMU/CybSim workflows as
> first-class standalone external workflows under `core.models_mo` by default.
> External outcomes should not be converted to internal `SimResult`,
> `ResultCase`, `FailedCase`, `RunOutcome`, `StudyPlan`, or `.experimentspec`
> semantics unless a later explicit bridge is designed and approved. See
> `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`.
>
> Phase 18 update: the approved next bridge is a dataset/table bridge only,
> documented in `doc/pyxcybsim_external_dataset_bridge_design.md`. It maps
> external outcomes and external batch results to explicit time-series tables;
> it does not convert external runs into internal scenario execution objects.

#### Scope

This document designs the adapter boundary between external Modelica/FMU
runtime results and PyxCybSim scenario-style outcomes. It does not implement
scenario execution, `.experimentspec` support, a new `SimulationManager`, PyFMI,
multi-FMU co-simulation, or notebook compatibility.

The design builds on:

- Phase 1: `core.models_mo.config` path policy, FMU discovery, XML-only inspection,
  and import safety.
- Phase 2: `core.models_mo.om_session` controlled OpenModelica access.
- Phase 3: `core.models_mo.fmu_runtime` backend-neutral FMU metadata/runtime
  contracts with FMPy as the first optional backend.
- Phase 3.x: PyFMI feasibility only; PyFMI remains a possible future backend,
  not a production dependency.

#### Boundary

External Modelica/FMU execution should enter PyxCybSim through an explicit
adapter module, not through datasets, metrics, parsers, notebooks, or existing
Python model managers.

Recommended future module:

```text
core/models_mo/
  config.py              # paths and external library locations
  om_session.py          # OpenModelica control/session commands
  fmu_runtime.py         # backend-neutral FMU metadata/runtime contracts
  external_adapter.py    # future inert adapter contracts and normalization

core/scenarios/
  engines/
    external_model.py    # future runner/engine entrypoint, after approval
```

`core.models_mo` owns external model infrastructure and raw backend normalization.
`core.scenarios` should only receive PyxCybSim-owned request/result objects.
Datasets and metrics must consume normalized outcomes only.

#### Text Flow

```text
FMU artifact path
  -> inspect_fmu_xml / FMPyRuntimeBackend.inspect_metadata
  -> FMUModelMetadata
  -> ExternalModelRef + ExternalVariableRef selection
  -> ExternalSimulationSpec
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> ExternalSimulationOutcome
  -> ResultCase / FailedCase later
  -> datasets/metrics later
```

Future direct OpenModelica execution should use the same output side:

```text
ExternalSimulationSpec
  -> OMPython/OpenModelica executor
  -> backend-owned raw result
  -> ExternalSimulationOutcome
  -> ResultCase / FailedCase later
```

#### Proposed Contracts

These are proposed for Phase 5. They should remain small, immutable, and
backend-neutral.

##### `ExternalModelRef`

Identifies one external model artifact or class without interpreting its
scientific meaning.

Fields:

- `kind`: `"fmu"` or `"modelica_class"`.
- `name`: model display/class name.
- `artifact_path`: optional FMU path.
- `modelica_class`: optional Modelica class path.
- `metadata`: optional `FMUModelMetadata` or future OpenModelica metadata.
- `provenance`: mapping with artifact path, export command, backend, timestamps,
  and source identifiers when available.

##### `ExternalVariableRef`

Names one external variable after metadata inspection.

Fields:

- `name`: backend/model variable name.
- `role`: `"state"`, `"output"`, `"parameter"`, `"input"`, `"local"`, or `"unknown"`.
- `unit`: textual unit if available.
- `value_reference`: FMI value reference if available.
- `description`: backend description if available.
- `source_backend`: `"xml"`, `"fmpy"`, `"openmodelica"`, etc.
- `required`: whether a requested output must be present before execution.

##### `ExternalSimulationSpec`

Minimal request shape before lowering to `FMUSimulationRequest` or another
backend-specific request.

Fields:

- `model`: `ExternalModelRef`.
- `time`: ordered output grid or `start_time`, `stop_time`, `output_interval`.
- `parameters`: mapping from external variable name to value.
- `initial_values`: mapping from external state/variable name to value.
- `inputs`: input trajectories or backend-supported input declarations.
- `requested_outputs`: tuple of `ExternalVariableRef` or names.
- `backend`: `"fmpy"` initially; future values may include `"openmodelica"` or
  `"pyfmi"` after separate approval.
- `backend_options`: explicit mapping.
- `case_metadata`: scenario case metadata to preserve through the run.

##### `ExternalSimulationOutcome`

Normalized successful or failed external execution result.

Fields:

- `spec`: `ExternalSimulationSpec`.
- `t`: normalized 1D time vector.
- `values`: mapping from variable name to 1D values aligned with `t`.
- `variables`: tuple of `ExternalVariableRef` with resolved roles/units.
- `units`: mapping from variable name to textual unit or `None`.
- `backend_name`: backend that executed the model.
- `metadata`: model metadata, e.g. `FMUModelMetadata`.
- `diagnostics`: structured diagnostics from runtime and adapter.
- `provenance`: artifact/backend/export/runtime provenance.
- `success`: boolean.

For compatibility with current dataset helpers, the outcome should expose `t`.
It should not pretend that external variables are Python-model state matrix `A`
unless a future adapter explicitly builds a state-like view.

##### `ExternalResultAdapter`

Pure conversion object/function from backend result contracts to
`ExternalSimulationOutcome`.

Initial adapters:

- `from_fmu_result(result: FMUSimulationResult, spec: ExternalSimulationSpec)`.
- Later, `from_openmodelica_result(...)` once a direct OpenModelica execution
  result contract exists.

The adapter consumes PyxCybSim-owned contracts only, not raw FMPy, raw PyFMI, or
raw OMPython objects.

#### Mapping Table

| FMU runtime concept | External adapter concept | PyxCybSim scenario concept later |
|---|---|---|
| `FMUSimulationRequest.fmu_path` | `ExternalModelRef.artifact_path` | Case/model provenance |
| `FMUModelMetadata.model_name` | `ExternalModelRef.name` | Model label only |
| `FMUVariableMetadata.name` | `ExternalVariableRef.name` | Dataset extractor reference |
| `causality=input` | `ExternalVariableRef.role=input` | Future input binding target |
| `causality=parameter` | `ExternalVariableRef.role=parameter` | Future parameter override target |
| `causality=output` | `ExternalVariableRef.role=output` | Declared output variable |
| `variability=continuous` with local/output | possible state/output role | Requires explicit user selection |
| `FMUSimulationResult.time` | `ExternalSimulationOutcome.t` | Dataset TIME column |
| `FMUSimulationResult.variables` | `ExternalSimulationOutcome.values` | Dataset VALUE via extractors |
| `FMUDiagnostic` | adapter diagnostics | `FailedCase.error_msg` or result diagnostics |
| backend provenance | outcome provenance | Dataset metadata/trace columns later |

#### Units

FMU units are partial metadata, not a complete PyxCybSim unit context.

Rules:

- Preserve textual FMU units exactly in `ExternalVariableRef.unit`.
- Do not infer dimensions from missing units.
- Do not convert values unless a caller supplies an explicit target unit and a
  validated conversion path.
- Missing units remain `None` and should be visible in datasets if unit columns
  are requested.
- Unit mismatches should fail during adapter/dataset extraction, not during
  metadata inspection.

#### Requested Outputs

Requested outputs should be resolved before execution:

1. Inspect metadata.
2. Match requested variable names exactly.
3. Validate role when the user requires a role, e.g. output-only.
4. Reject missing required variables.
5. Allow optional variables to produce warnings and absent result columns.

No adapter should parse Modelica source to infer observables. For FMUs, variable
metadata comes from `modelDescription.xml` or backend metadata.

#### Diagnostics and Failures

Backend diagnostics must be preserved, not flattened away.

Future runner mapping:

- Adapter construction/validation error before execution:
  `FailedCase(error_type="ExternalAdapterValidationError", ...)`.
- Backend runtime exception:
  `FailedCase(error_type=<backend exception type>, error_msg=<message + diagnostics>)`.
- Backend returned structured failure result:
  `ResultCase` only if `success=True`; otherwise `FailedCase`.

The adapter may keep successful-run warnings in `ExternalSimulationOutcome.diagnostics`.

#### Future Integration Points

No Phase 4 code should modify these modules. Phase 5 should target them
deliberately:

- `core.scenarios.runners`
  - Add an explicit external branch only after an external manager contract
    exists.
  - Preserve `ResultCase` / `FailedCase` ordering and fallback semantics.
- `core.scenarios.engines.external_model`
  - New future module for external case execution.
  - Should consume `ExternalSimulationSpec` and return
    `ExternalSimulationOutcome`.
- `core.scenarios.datasets`
  - Should consume external outcomes through extractors or a small adapter that
    exposes `t` and named variable access.
  - Must not import FMPy, PyFMI, OMPython, or OpenModelica.
- `core.scenarios.experiment_specs.ir`
  - Keep `ExperimentEngine` unchanged in Phase 4.
  - Future `engine="fmu"` / `"modelica"` should be a separate schema/version
    decision.
- `core.scenarios.experiment_specs.validator`
  - Continue rejecting reserved external engines until Phase 5+ explicitly
    introduces them.
- `core.scenarios.experiment_specs.lowering` and `execution`
  - Must not simulate during parse/validation/lowering.
  - Future lowering may create inert external execution plans only.

#### Required Invariants

- Importing `core.models_mo` and `core.scenarios` must not require optional
  external runtimes.
- External runtime code consumes paths and typed PyxCybSim contracts, not
  notebook state.
- External FMU/Modelica artifacts are runtime artifacts, not scientific source
  of truth.
- Time vectors are 1D, finite, and non-decreasing; strict monotonicity is not
  guaranteed because FMU event handling may repeat times.
- Every variable series in an outcome has length equal to `len(t)`.
- Variable names remain backend/model names unless an explicit alias mapping is
  supplied.
- Units are explicit strings or `None`; no silent conversion.
- Provenance records artifact path, metadata source, backend name, and relevant
  backend version when available.
- Datasets and metrics never call FMPy, PyFMI, OMPython, or `omc`.
- `.experimentspec` parsing, validation, and lowering remain non-executing.

#### Non-Goals

- No `engine = modelica`, `engine = fmu`, or `engine = external`.
- No external `SimulationManager` in Phase 4.
- No PyFMI backend or dependency.
- No multi-FMU co-simulation or master algorithm.
- No direct metrics/dataset calls into external backends.
- No notebook compatibility shims.
- No parsing of arbitrary Modelica source.
- No CybSim repository inspection.

#### Phase 5 Staged Implementation Plan

1. Add inert adapter contracts in `core.models_mo.external_adapter`.
2. Add pure conversion from `FMUSimulationResult` to
   `ExternalSimulationOutcome`.
3. Add pure output-resolution helpers using `FMUModelMetadata`.
4. Add dataset extractor helpers that read `ExternalSimulationOutcome.values`
   without importing external runtimes.
5. Add a minimal external engine prototype under
   `core.scenarios.engines.external_model` that runs one already-built
   `ExternalSimulationSpec` through the FMPy backend.
6. Add runner integration only for explicit Python API calls, not
   `.experimentspec`.
7. Defer `.experimentspec` syntax and validation changes to a later schema
   phase.

#### Recommended Phase 5 Pure Tests

- Import `core.models_mo.external_adapter` without FMPy, OMPython, PyFMI, or
  local FMU artifacts.
- Convert synthetic `FMUSimulationResult` into `ExternalSimulationOutcome`.
- Preserve variable order and units from `FMUModelMetadata`.
- Validate requested output success, optional missing output warning, and
  required missing output failure.
- Verify all value arrays align with the time vector.
- Verify diagnostics and provenance survive conversion.
- Verify dataset extractor helpers can create `VarSpec`-compatible extractors
  without importing FMPy.

#### Recommended Phase 5 Gated Integration Tests

- FMPy local FMU artifact -> `FMUSimulationResult` ->
  `ExternalSimulationOutcome`.
- Optional Python API runner prototype returns `ResultCase` for success.
- Backend exception maps to `FailedCase` with diagnostics.
- Dataset long export consumes an external outcome through pure extractors.
- OpenModelica/OMPython export remains separately gated and not required for
  FMPy runtime execution.

#### Risks and Open Decisions

- FMU metadata may not reliably distinguish true states from outputs/locals;
  user selection may be required.
- Input trajectory support differs across FMPy, future PyFMI, and direct
  OpenModelica execution.
- Current dataset helpers expect extractor functions and a result with `t`;
  this is compatible but needs careful public examples.
- Units in FMUs may be incomplete or textual; conversions require explicit
  policy.
- Failure mapping should avoid hiding backend diagnostics while still fitting
  `FailedCase`.
- `.experimentspec` support needs a separate schema decision: whether external
  models are model refs, artifacts, engines, or a new declaration family.

#### Recommendation

Phase 5 should implement the inert adapter contracts and pure
`FMUSimulationResult -> ExternalSimulationOutcome` conversion first. Only after
that should a narrow Python API runner prototype be considered. Declarative
`.experimentspec` support should remain disabled until external outcome
semantics, output binding, and dataset extraction are stable.

#### Phase 5 Implementation Note

Phase 5 added `core.models_mo.external_adapter` with inert external model
contracts and pure `FMUSimulationResult -> ExternalSimulationOutcome`
normalization. It intentionally does not add scenario execution, runner
integration, `.experimentspec` support, PyFMI, notebook compatibility shims, or
multi-FMU orchestration.

#### Phase 6 Implementation Note

Phase 6 added `core.models_mo.external_runner` as a minimal Python API that
builds one `FMUSimulationRequest`, executes it through an injected backend or
the default FMPy runtime backend, and normalizes the result to
`ExternalSimulationOutcome`. It remains outside `core.scenarios` and does not
add `.experimentspec`, study, runner, PyFMI, or multi-FMU integration.

#### Phase 7 Implementation Note

Phase 7 extended `core.models_mo.external_runner` with `ExternalCaseSpec`,
`external_case_to_fmu_request`, and `run_fmu_external_case` as an explicit
Python API for one external FMU case. The case runner preserves case labels,
metadata, overrides, requested outputs, diagnostics, and provenance while
delegating execution to the Phase 6 single-FMU runner. It remains outside
`core.scenarios` and does not add `.experimentspec`, study, runner, PyFMI, or
multi-FMU integration.

#### Phase 8 Implementation Note

Phase 8 added `core.models_mo.external_datasets` with pure long- and wide-form
pandas extraction helpers for `ExternalSimulationOutcome`. The helpers preserve
time, variable order, units, roles, descriptions, case metadata, diagnostics,
and provenance when requested. They consume only PyxCybSim-owned external
outcome contracts and do not integrate with `core.scenarios.datasets`, study
execution, `.experimentspec`, PyFMI, notebooks, or external runtime backends.

#### Phase 9 Implementation Note

Phase 9 added `core.models_mo.external_exports` with explicit CSV and optional
Parquet table export plus JSON sidecars for metadata, diagnostics, and a
deterministic manifest. The helpers export `ExternalSimulationOutcome` objects
or prebuilt external outcome DataFrames without simulating, calling optional
runtime backends, converting to internal scenario result types, or integrating
with `core.scenarios.datasets`, study execution, `.experimentspec`, PyFMI,
notebooks, or PKNCA/NONMEM export.

#### Phase 10 Implementation Note

Phase 10 extended `core.models_mo.external_exports` with explicit reload
helpers for Phase 9 artifacts. Reload returns `ExternalLoadedExport`, preserving
the manifest, long/wide DataFrames, metadata, diagnostics, provenance, artifact
paths, warnings, and reconstruction notes. It intentionally does not silently
reconstruct `ExternalSimulationOutcome`, convert loaded exports to internal
scenario result types, or integrate with `core.scenarios.datasets`, study
execution, `.experimentspec`, PyFMI, notebooks, or PKNCA/NONMEM import.

#### Phase 11 Implementation Note

Phase 11 added `experiments/tutorial/external_fmu_roundtrip_demo.py`, a
script-based tutorial for the explicit external FMU path:
`ExternalCaseSpec -> run_fmu_external_case -> ExternalSimulationOutcome ->
long/wide DataFrames -> export -> reload -> consistency checks`. The script
uses the stable Python APIs from Phases 7--10, writes generated artifacts under
`experiments/generated_outputs/fmu/external_fmu_roundtrip_demo`, and skips gracefully when
FMPy or a local FMU artifact is unavailable. It does not update notebooks,
preserve legacy notebook APIs, or integrate with `core.scenarios.datasets`,
study execution, `.experimentspec`, PyFMI, or PKNCA/NONMEM workflows.

#### Phase 12 Documentation Note

Phase 12 added `doc/pyxcybsim_external_model_api_status.md` as the current API
status and stability review for the external model layer. It documents the
intended-public `core.models_mo` APIs, optional dependency boundaries, notebook
policy, PyFMI policy, non-goals, and technical debt before any future
`core.scenarios` or `.experimentspec` integration. No runtime feature,
scenario runner, notebook update, PyFMI backend, or CybSim repository change was
introduced in Phase 12.

#### Phase 13 Boundary Note

Phase 13 added
`doc/pyxcybsim_external_model_standalone_workflow_roadmap.md` and reframed the
remaining roadmap around standalone external workflows. External Modelica, FMU,
and CybSim systems are treated as general external DAE/dynamic systems rather
than internal PK/PBPK/PD scenario results. Future external batch, study, and
population/ensemble APIs should live under `core.models_mo` unless a later
bridge is explicitly justified. No runtime feature, scenario conversion,
`.experimentspec` integration, PyFMI backend, notebook update, or CybSim
repository change was introduced in Phase 13.

#### Phase 14 Implementation Note

Phase 14 added `run_external_batch` and external batch result contracts under
`core.models_mo.external_runner`. The batch runner is serial, deterministic,
and external-only: successful cases remain `ExternalSimulationOutcome` objects,
failed cases are `ExternalFailedCase` objects, and no internal
`core.scenarios` runner/result type or `.experimentspec` integration is used.

#### Phase 15 Implementation Note

Phase 15 added `core.models_mo.external_study`, a pure external study/case
definition layer that constructs `ExternalCaseSpec` and `ExternalBatchSpec`
objects from external parameter sets, start-value sets, explicit case
definitions, and simple grids. It does not execute, import external runtimes,
reuse internal `StudyPlan`, add `.experimentspec`, or convert external outcomes
to internal scenario structures.

#### Phase 16 Design Note

Phase 16 added `doc/pyxcybsim_external_population_ensemble_design.md` as a
design-only boundary for future external population and ensemble declarations.
The design keeps population concepts under the standalone `core.models_mo`
workflow and treats subjects, members, replicates, covariates, random variables,
and perturbations as neutral external-system descriptors. Future builders should
materialize explicit `ExternalCaseDefinition` or `ExternalCaseSpec` objects
before any execution path. No population engine, runtime call, internal
scenario conversion, `.experimentspec` integration, PyFMI backend, notebook
update, or CybSim repository change was introduced.

#### Phase 17 Implementation Note

Phase 17 added `core.models_mo.external_population`, a pure prototype that
expands explicit external ensemble and population declarations to
`ExternalCaseDefinition`, `ExternalCaseSpec`, and `ExternalBatchSpec`. The
prototype uses `member` as the canonical neutral identity and reserves
`subject` for population-specific declarations. It supports deterministic
replicate/provided-sample rows but does not execute simulations, sample
distributions, import optional runtime backends, infer pharmacometric
semantics, convert to internal scenario result types, or integrate with
`.experimentspec`.

#### Phase 18 Design Note

Phase 18 added `doc/pyxcybsim_external_dataset_bridge_design.md`. The approved
bridge direction is a table bridge from `ExternalSimulationOutcome` or
`ExternalBatchResult` to explicit PyxCybSim-compatible time-series artifacts.
It requires caller-supplied mappings for variables, time, identity, units,
metadata, diagnostics, and failure handling. It does not convert external
outcomes into `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
`StudyPlan`, `.experimentspec`, or any internal scenario execution object.

#### Phase 22D Direct OpenModelica Note

Phase 22D adds `doc/pyxcybsim_direct_openmodelica_runtime_design.md` as the
current design for direct OpenModelica execution. The intended direct OM path is
parallel to the FMU path and normalizes into `ExternalSimulationOutcome` before
using the existing dataset bridge, metrics, and export layers. It is not a
scenario adapter, does not introduce `engine = modelica`, and does not convert
direct OM results into internal scenario result objects.


## Source 22: PyxCybSim External Model Standalone Workflow Roadmap

- Original path before consolidation: `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_model_standalone_workflow_roadmap.md`

### PyxCybSim External Model Standalone Workflow Roadmap

Phase 13 design note for the CybSim/OpenModelica access roadmap.

Active-planning note: this document is historical traceability plus broad
implementation roadmap for the closed external-layer cycle and vNext kickoff.
It is not the active current-next-phase authority. For current planning after
External Layer vNext Phase 11O, read
`doc/pyxcybsim_external_layer_documentation_index.md`,
`doc/pyxcybsim_external_layer_vnext_roadmap.md`,
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, and
`doc/pyxcybsim_external_layer_future_technical_debt.md`. The current
recommended next phase is Phase 12 - CybSim/OpenModelica Model Knowledge
Design.

#### Decision

External Modelica, FMU, and CybSim workflows remain structurally external by
default. They are first-class PyxCybSim external contracts under
`core.models_mo`, not temporary wrappers around the internal PyxCybSim scenario
system.

This is a deliberate boundary. CybSim/OpenModelica models can describe general
DAE and dynamic systems: physiology, cyber-physical systems, controls, sensors,
actuators, algebraic signals, events, artificial subsystems, or population
wrappers. They are not necessarily PK/PBPK/PD models, amount-coordinate systems,
mass-balance systems, or compartmental models. Their variables are not
necessarily doses, compartments, amounts, concentrations, observables, or
classical pharmacometric states.

Therefore `ExternalSimulationOutcome`, `ExternalCaseSpec`, external dataset
helpers, external export/reload helpers, and future external batch/study objects
should remain semantically external unless an explicit bridge is later designed,
approved, and tested.

Phase 18 accepts one narrow future bridge: an explicit external dataset/table
bridge from `ExternalSimulationOutcome` or `ExternalBatchResult` to
PyxCybSim-compatible tabular time-series artifacts. It does not approve
conversion to internal scenario execution objects.

#### Boundary Principles

- External Modelica/FMU/CybSim results remain external by default.
- External models are general DAE/dynamic systems, not internal PyxCybSim
  `linear`, `nonlinear`, or `hybrid` models.
- External variables preserve backend/model names and metadata. No layer should
  silently classify them as PK states, concentrations, compartments, doses, or
  observables.
- External population or ensemble wrappers may exist, including CybSim
  population wrappers, but they are not assumed to follow pharmacometric IIV/IOV
  semantics.
- `core.models_mo` owns external model path/configuration, backend control,
  runtime contracts, external outcomes, external case execution, external
  datasets, and external artifact export/reload.
- `core.scenarios` remains the internal PyxCybSim scenario/study system for
  internal Python model contracts unless a future explicit bridge is approved.
- External dataset/export helpers under `core.models_mo` are the default output
  path for external outcomes.
- Any future bridge to `core.scenarios.datasets` or scenario outcomes must be
  opt-in and must consume normalized external outcomes, not raw FMPy, PyFMI,
  OMPython, OpenModelica, or `omc` objects.
- No internal layer should call FMPy, PyFMI, OMPython, OpenModelica, or `omc`
  directly.
- Legacy notebooks remain historical feasibility prototypes, not compatibility
  targets.

#### Current External Workflow

```text
FMU path / external case settings
  -> ExternalCaseSpec
  -> FMUSimulationRequest
  -> FMPyRuntimeBackend
  -> FMUSimulationResult
  -> DefaultExternalResultAdapter
  -> ExternalSimulationOutcome
  -> external long/wide DataFrames
  -> external export/reload artifacts
```

This is already sufficient for explicit one-case Python workflows and tutorial
scripts. Phase 13 does not add runtime behavior.

#### Future External Run-Cases-Like API

The standalone external workflow may reuse general ideas from internal
PyxCybSim cases and studies: case metadata, parameter sets, start-value
overrides, provenance, batches, execution policy, fail-fast behavior, and
continue-on-error behavior. It must not reuse internal model categories or PK
semantics by default.

##### `ExternalCaseSpec`

Already implemented as the one-case execution request. It should remain the
canonical case-level object for one execution of one external artifact or model
with:

- FMU path or future external model reference;
- case identifier or label;
- start time, stop time, output interval or output times;
- parameter/start-value overrides;
- future input settings or input trajectories;
- requested output variables;
- backend name and backend options;
- case metadata;
- provenance.

One `ExternalCaseSpec` corresponds to one external parameter/start/input/output
configuration, not necessarily one subject, regimen, dosing arm, or PK scenario.

##### Proposed `ExternalBatchSpec`

`ExternalBatchSpec` should represent an explicitly enumerated collection of
external cases plus shared execution policy:

```text
ExternalBatchSpec
  cases: tuple[ExternalCaseSpec, ...]
  batch_id: str | None
  shared_backend_options: mapping
  shared_requested_outputs: tuple[str, ...] | None
  metadata: mapping
  provenance: mapping
  execution_policy: ExternalExecutionPolicy
```

It should support:

- one case per parameter/start-value set;
- explicitly enumerated cases;
- generated cases from a parameter grid only after a pure builder exists;
- shared requested outputs that individual cases may override;
- shared backend options that individual cases may override;
- case-level metadata and provenance;
- fail-fast or continue-on-error behavior;
- deterministic result ordering matching the input case order.

##### Proposed `ExternalExecutionPolicy`

`ExternalExecutionPolicy` should stay minimal:

```text
ExternalExecutionPolicy
  on_error: "fail_fast" | "continue"
  max_workers: int | None
  preserve_order: bool
  validate_before_run: bool
```

Parallel execution can be designed later. The initial implementation should be
serial and deterministic unless there is a clear need for concurrency.

##### Proposed `ExternalFailedCase`

Failures should be external objects, not `core.scenarios.FailedCase`:

```text
ExternalFailedCase
  case: ExternalCaseSpec
  error_type: str
  error_message: str
  diagnostics: tuple[ExternalDiagnostic, ...]
  provenance: mapping
```

This preserves backend diagnostics without implying that the failure came from
an internal PyxCybSim scenario runner.

##### Proposed `ExternalBatchResult`

The canonical external batch result should be:

```text
ExternalBatchResult
  batch: ExternalBatchSpec
  outcomes: tuple[ExternalSimulationOutcome, ...]
  failures: tuple[ExternalFailedCase, ...]
  success: bool
  metadata: mapping
  provenance: mapping
  diagnostics: tuple[ExternalDiagnostic, ...]
```

It should expose deterministic ordering metadata so callers can align outcomes
and failures with input cases. It should not contain `ResultCase`, `FailedCase`,
`RunOutcome`, `SimResult`, or `StudyPlan`.

##### Optional `ExternalStudySpec`

`ExternalStudySpec` can organize multiple batches, parameter grids, named
scenario families, system instances, or ensemble definitions:

```text
ExternalStudySpec
  study_id: str
  batches: tuple[ExternalBatchSpec, ...]
  metadata: mapping
  provenance: mapping
```

It should not imply a pharmacometric study. The word "study" here means a
human-readable organization of external dynamic-system runs.

##### External Population/Ensemble Concepts

Population and ensemble support should use neutral language:

- external ensemble member;
- system instance;
- parameter set;
- initial condition set;
- input setting;
- wrapper metadata;
- population source or generator provenance.

The minimal information for an external ensemble case is:

- base external model reference or artifact;
- member identifier;
- parameter/start/input overrides for that member;
- requested outputs;
- backend options;
- metadata/provenance describing how the member was generated.

Do not assume subjects, IIV, IOV, doses, covariates, PK compartments, or
population PK semantics unless a future bridge explicitly maps those meanings.

#### Internal Concept Reuse

Useful ideas to reuse:

- explicit case objects;
- deterministic case order;
- metadata and provenance maps;
- shared execution policy;
- fail-fast versus continue-on-error;
- parameter-grid builders;
- pure dataset extraction;
- structured export/reload artifacts.

Unsafe ideas to reuse implicitly:

- internal `lin`, `nl`, or `hybrid` model selection;
- `SimulationManager` selection;
- dose-event preprocessing and ZOH policy;
- `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`;
- `StudyPlan` lowering;
- `.experimentspec` engines;
- PK-specific dataset exports such as PKNCA/NONMEM;
- assumptions about central compartments, observables, amount units, or
  concentration units.

#### Bridge Policy

A future bridge to internal PyxCybSim scenario or dataset systems may be useful
only when all of the following are true:

- the external model variables have an explicit semantic mapping to the target
  internal concept;
- units and time semantics are validated rather than inferred;
- failure diagnostics can be preserved;
- the bridge consumes `ExternalSimulationOutcome` or external batch results,
  not raw backend objects;
- the bridge is opt-in and documented as a conversion layer;
- tests prove that unsupported variables or missing units fail clearly.

Potentially useful bridges:

- read-only conversion from external long/wide DataFrames into a downstream
  analysis table;
- explicit adapter from selected external variables to internal dataset
  extractors;
- tutorial examples showing how to compare an internal model output with an
  external FMU output after the user supplies an explicit variable mapping.

Unsafe bridges:

- automatic conversion of external outcomes to `SimResult`;
- automatic conversion of failed external cases to `core.scenarios.FailedCase`;
- treating every external time series as a PK observable;
- routing external execution through `run_cases`, `run_plan`, or `run_study`
  without a separate bridge contract;
- adding `engine = fmu`, `engine = modelica`, or `engine = external` to
  `.experimentspec` before an external declarative layer is designed.

#### External Declarative Layer

A future declarative external layer should probably be separate from current
`.experimentspec` at first. Reasons:

- `.experimentspec` currently expresses internal model/scenario/dataset/metric
  semantics.
- External systems may need artifact paths, backend selectors, Modelica class
  names, export policies, input trajectories, solver options, and variable
  bindings that do not fit the internal schema cleanly.
- A separate external declaration can mature without weakening existing
  `.experimentspec` validation.

A restricted `.experimentspec` extension should only be reconsidered after the
standalone external batch/study workflow is implemented and documented.

#### Roadmap

##### Phase 14: Explicit External Batch Runner

Objective: implement serial, deterministic batch execution for explicitly
enumerated `ExternalCaseSpec` objects.

Status: implemented. The API lives in `core.models_mo.external_runner` as
`ExternalBatchSpec`, `ExternalExecutionPolicy`, `ExternalFailedCase`,
`ExternalBatchResult`, `ExternalBatchError`, and `run_external_batch`.

May implement:

- `ExternalBatchSpec`;
- `ExternalExecutionPolicy`;
- `ExternalFailedCase`;
- `ExternalBatchResult`;
- `run_external_batch`;
- pure tests with injected fake case runners;
- gated FMPy integration test for a small local FMU batch.

Must not implement:

- `core.scenarios` integration;
- `run_cases`, `run_plan`, `run_study`, or `StudyPlan` integration;
- `.experimentspec` support;
- PyFMI backend;
- multi-FMU co-simulation or master algorithms.

Validation strategy:

- pure tests for ordering, metadata, shared settings, failure capture, and
  fail-fast/continue behavior;
- existing external adapter/runner/dataset/export/reload tests;
- optional gated FMPy smoke if artifacts are available.

Risks/open decisions:

- how much shared option merging belongs in the batch runner;
- whether parallelism should wait until after the serial contract is stable.

Implementation note:

- Phase 14 implements shared requested-output and backend-option defaults, with
  case-level settings taking precedence.
- `fail_fast=False` continues after failures and returns all collected
  `ExternalFailedCase` objects.
- `fail_fast=True` stops at the first failure and returns a partial
  `ExternalBatchResult` containing successes before the failure plus that
  failure.
- The runner remains separate from `core.scenarios.run_cases`.

##### Phase 15: External Study/Case Definition Layer

Objective: add pure builders for external cases and batches from parameter
sets, grids, and explicit lists.

Status: implemented. The API lives in `core.models_mo.external_study` as
`ExternalParameterSet`, `ExternalStartValueSet`, `ExternalCaseDefinition`,
`ExternalStudyDefinition`, `ExternalStudyBuildError`,
`external_case_definition_to_case`, `external_study_to_cases`, and
`external_study_to_batch`.

May implement:

- `ExternalStudySpec`;
- grid/list builders that emit `ExternalBatchSpec`;
- validation for duplicate case ids and inconsistent shared settings;
- metadata/provenance propagation rules.

Must not implement:

- internal `StudyPlan` lowering;
- `.experimentspec`;
- dose-event or PK-specific study semantics;
- scenario result conversion.

Validation strategy:

- pure builder tests for deterministic case generation;
- metadata/provenance tests;
- no external runtime required.

Risks/open decisions:

- naming of grids versus ensembles;
- whether builders should live in `external_runner.py` or a new
  `external_study.py` module.

Implementation note:

- Phase 15 uses `external_study.py`.
- Builders are pure and do not simulate.
- Explicit case definitions and simple Cartesian grids over parameter and
  start-value sets lower to deterministic `ExternalCaseSpec` order.
- Precedence is study defaults, then named parameter/start-value sets, then
  case-level overrides. Metadata/provenance use the same low-to-high precedence.

##### Phase 16: External Population/Ensemble Design

Objective: design neutral population/ensemble contracts for external dynamic
systems, including CybSim population wrappers, without pharmacometric
assumptions.

Status: designed in
`doc/pyxcybsim_external_population_ensemble_design.md`.

May implement:

- design documentation only;
- proposed contracts for ensemble sources, members, and generated cases.

Must not implement:

- runtime ensemble execution;
- IIV/IOV semantics;
- PK covariate assumptions;
- CybSim repository inspection.

Validation strategy:

- documentation review;
- no runtime tests unless inert contracts are added.

Risks/open decisions:

- how to represent generated versus enumerated ensemble members;
- how to preserve source-wrapper provenance.

Design note:

- Phase 16 keeps population and ensemble concepts external-first under
  `core.models_mo`.
- Proposed contracts include `ExternalPopulationSpec`, `ExternalSubjectSpec`,
  `ExternalCovariateSpec`, `ExternalRandomVariableSpec`,
  `ExternalEnsembleSpec`, `ExternalPopulationBuildPolicy`, and
  `ExternalPopulationBuildError`.
- Future population expansion should be explicit, deterministic, and pure. It
  should materialize `ExternalCaseDefinition` or `ExternalCaseSpec` objects
  before any call to `run_external_batch`.
- Merge precedence is study defaults, then named parameter/start-value sets,
  then population/ensemble defaults, then subject/member overrides, then
  replicate/sample overrides, then explicit case overrides.

##### Phase 17: External Population/Ensemble Prototype

Objective: implement the first inert or minimally executable ensemble prototype
after Phase 16 design approval.

Status: implemented. The API lives in `core.models_mo.external_population` as
explicit deterministic population/ensemble declarations and pure lowering
helpers.

May implement:

- external ensemble member specs;
- pure expansion from ensemble members to `ExternalCaseSpec`;
- optional serial execution through the Phase 14 batch runner.

Must not implement:

- pharmacometric population assumptions;
- internal scenario/study integration;
- multi-FMU master algorithms;
- PyFMI backend.

Validation strategy:

- pure expansion tests;
- fake-runner batch tests;
- optional gated FMPy test with a tiny enumerated ensemble.

Risks/open decisions:

- whether an ensemble is a batch subtype or a separate study organization.

Implementation note:

- Phase 17 implements `ExternalEnsembleMemberSpec`, `ExternalSubjectSpec`,
  `ExternalReplicateSpec`, `ExternalCovariateSpec`,
  `ExternalRandomVariableSpec`, `ExternalEnsembleSpec`,
  `ExternalPopulationSpec`, `ExternalPopulationBuildPolicy`, and
  `ExternalPopulationBuildError`.
- Helpers lower external ensemble/population specs to
  `ExternalCaseDefinition`, `ExternalCaseSpec`, and `ExternalBatchSpec`.
- The prototype supports explicit declarations and provided deterministic
  replicate/sample rows only. It does not sample distributions, infer
  pharmacometric IIV/IOV semantics, execute simulations, or call external
  runtimes.
- Implemented precedence is population/ensemble defaults, then member/subject
  overrides, then replicate/sample overrides, then explicit case-definition
  overrides. Study defaults and named parameter/start-value sets remain Phase
  15 composition points.

##### Phase 18: External Dataset Bridge Design

Objective: design an explicit dataset/table bridge from external outcomes and
external batch results to PyxCybSim-compatible tabular time-series artifacts.

Status: designed in `doc/pyxcybsim_external_dataset_bridge_design.md`.

May implement:

- design document;
- bridge invariants;
- mapping requirements for variables, units, time, identity, diagnostics,
  metadata, and failures.

Must not implement:

- production bridge code;
- `.experimentspec`;
- automatic `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
  `StudyPlan`, or `core.scenarios.Case` conversion;
- metrics execution;
- PK/NONMEM/PKNCA export.

Validation strategy:

- documentation review;
- no runtime tests unless inert mapping contracts are added.

Risks/open decisions:

- how much unit conversion can be supported without scenario coupling;
- how downstream metrics should consume bridged tables without assuming PK
  semantics.

Design note:

- Phase 18 defines the future bridge as a table adapter under `core.models_mo`,
  likely `external_dataset_bridge.py`.
- Existing `external_datasets` remains the permissive raw extraction layer.
  The future bridge must require explicit variable mappings before external
  variables become usable as PyxCybSim-style dataset variables.
- The canonical target is a long table with `CASE_IDX`, `ID`, `TIME`, `VAR`,
  `VALUE`, `UNIT`, `LABEL`, and explicit metadata columns.
- `ExternalBatchResult` failures remain external diagnostics or a separate
  failure table; they do not become internal `core.scenarios.FailedCase`
  objects.

##### Phase 19: Minimal External Dataset Bridge Prototype

Objective: implement the minimal pure external dataset bridge approved by
Phase 18.

Status: implemented in `core.models_mo.external_dataset_bridge`.

May implement:

- `ExternalDatasetBridgeSpec`;
- `ExternalVariableBridgeSpec`;
- `ExternalTimeBridgeSpec`;
- `ExternalIdentityBridgeSpec`;
- `ExternalBridgedDatasetArtifact`;
- pure long-table bridge functions for outcomes and batch results;
- tests for explicit variable mapping, time, identity, units, metadata, and
  failure policies.

Must not implement:

- hidden runtime execution;
- implicit scenario runner use;
- broad `.experimentspec` support;
- PK/NONMEM/PKNCA export from external outcomes;
- automatic scenario result conversion.

Validation strategy:

- pure tests for mapping, unit checks, failure diagnostics, and rejection paths;
- no external runtime required for core bridge tests.

Risks/open decisions:

- compatibility with existing dataset column conventions;
- how to communicate partial mappings.

Implementation note:

- Phase 19 implements `ExternalVariableBridgeSpec`,
  `ExternalTimeBridgeSpec`, `ExternalIdentityBridgeSpec`,
  `ExternalDatasetBridgeSpec`, `ExternalBridgedDatasetArtifact`, and
  `ExternalDatasetBridgeError`.
- The bridge emits canonical long tables from `ExternalSimulationOutcome`
  objects and successful outcomes in `ExternalBatchResult`.
- Variable mappings are mandatory; unmapped external variables are not
  implicitly included.
- Phase 19 supports unit preservation and exact unit matching only. Unit
  conversion remains deferred.
- Failed external cases remain external failures/diagnostics and do not become
  internal `core.scenarios.FailedCase` objects.

##### Phase 20: External Declarative Layer Design

Objective: after Phase 20 hardening, decide whether external workflows need a
separate declaration file family or a restricted `.experimentspec` extension.

Status: dataset bridge hardening implemented in
`core.models_mo.external_dataset_bridge`; declarative-layer design remains
future work.

May implement:

- grammar/schema design only;
- examples of external declarations;
- validation/lowering architecture notes.

Must not implement:

- parser;
- execution;
- `.experimentspec` engine changes.

Validation strategy:

- documentation review;
- optional parser spike only in a later phase.

Risks/open decisions:

- schema overlap with internal `.experimentspec`;
- artifact path portability and environment overrides.

Implementation note:

- Phase 20 hardened the external dataset bridge rather than adding a
  declarative layer.
- The bridge now supports explicit scalar unit conversion using existing
  PyxCybSim unit helpers, wide bridged tables, and external-only failure
  diagnostics tables.
- `.experimentspec` execution, scenario conversion, metrics execution, and
  notebook updates remain non-goals.

##### Phase 21: External Time-Series Analysis/Metrics Design

Objective: design a generic external time-series analysis layer that consumes
bridged external dataset artifacts without treating external runs as internal
scenario results.

Status: designed in `doc/pyxcybsim_external_timeseries_analysis_design.md`.

May implement:

- design documentation only;
- proposed metric specs, result artifacts, diagnostics, unit/time policy, and
  input table policy.

Must not implement:

- production metric execution;
- direct metrics on `ExternalSimulationOutcome` or `ExternalBatchResult`
  without routing through the dataset bridge;
- internal scenario result conversion;
- PK-specific metrics, PKNCA, NONMEM, dose-event, or regimen semantics;
- notebook updates.

Validation strategy:

- documentation review;
- focused external bridge/study/runner tests;
- import-safety and forbidden-dependency searches.

Risks/open decisions:

- how much unit algebra belongs in the first prototype;
- how repeated event times should be handled by each metric;
- how grouped metrics should represent cross-case summaries.

Design note:

- Phase 21 keeps analysis downstream of `external_dataset_bridge`.
- Allowed inputs are `ExternalBridgedDatasetArtifact`, bridged long tables, or
  bridged wide tables with explicit unit/variable metadata.
- Proposed generic metrics include final/min/max values, time of extrema,
  trapezoidal AUC, means, ranges, and threshold durations.
- Internal NCA and LTI PK metrics remain out of scope unless a later explicit
  domain bridge proves their assumptions.

##### Phase 22A: Minimal External Time-Series Metrics Prototype

Objective: implement the first pure generic external metrics prototype over
bridged dataset artifacts.

Status: implemented in `core.models_mo.external_timeseries_metrics`.

May implement:

- inert dataclasses and pure metric functions under `core.models_mo`;
- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- generic metrics such as `final_value`, `min_value`, `max_value`,
  `time_of_max`, `time_of_min`, and `auc_trapezoidal`;
- pure tests with synthetic bridged tables.

Must not implement:

- PK-specific metrics;
- metrics over raw external outcomes or batches;
- scenario or `.experimentspec` integration;
- runtime execution;
- notebooks.

Validation strategy:

- pure metric tests;
- existing external dataset bridge tests;
- import-safety checks;
- forbidden-dependency search.

Risks/open decisions:

- time-unit representation for AUC;
- repeated-time policy defaults;
- per-case diagnostic row semantics.

Implementation note:

- Phase 22A implements `ExternalMetricSpec`,
  `ExternalMetricVariableSpec`, `ExternalTimeSeriesAnalysisSpec`,
  `ExternalMetricResult`, `ExternalMetricArtifact`,
  `ExternalMetricDiagnostic`, and `ExternalMetricError`.
- Implemented helpers are `compute_external_metric_table`,
  `build_external_metric_artifact`, and
  `compute_external_timeseries_metrics`.
- Implemented metrics are `final_value`, `min_value`, `max_value`,
  `time_of_min`, `time_of_max`, `range`, `mean_value`, and
  `auc_trapezoidal`.
- The prototype accepts `ExternalBridgedDatasetArtifact` and bridged long
  DataFrames only. Wide-table metric input, grouped summaries, threshold
  metrics, notebooks, PK-specific adapters, scenario conversion, and
  `.experimentspec` integration remain deferred.

##### Phase 22B: Rebuild OpenModelica/FMU Tutorial Notebooks

Objective: rebuild tutorial notebooks from the stable external Python APIs
after the dataset bridge and first metric artifact shape are validated.

May implement:

- new clean tutorial notebooks under `experiments/tutorial/`;
- notebook tests using canonical notebook tooling;
- examples based on the script tutorial flow and optional bridged metrics.

Must not implement:

- legacy notebook compatibility shims;
- production code changes solely for notebook convenience;
- scenario or `.experimentspec` integration.

Validation strategy:

- `inspect_notebook.py`;
- `run_notebook.py` with relevant preflight;
- preserved output hygiene.

Risks/open decisions:

- choosing a small, portable FMU artifact;
- keeping notebooks useful when optional runtimes are missing.

Implementation note:

- Phase 22B added
  `experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`
  for path configuration, OMPython/OpenModelica control, optional FMU export,
  XML metadata inspection, and optional FMPy-backed runtime simulation.
- Phase 22B added
  `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`
  for the standalone external case, batch, study, population/ensemble, dataset
  bridge, generic metrics, export, reload, and validation workflow.
- Both notebooks use guarded optional runtime cells. The workflow notebook uses
  deterministic synthetic external outcomes for its main path, so it remains
  executable without real FMUs or external runtimes.
- No production code, scenario integration, `.experimentspec`, PyFMI, legacy
  notebook compatibility shim, or `CybSim/` change was added.

##### Phase 22C: Direct OpenModelica, Ryu2022 FMU, and Plotting Extension

Objective: extend the clean tutorial notebooks with the two execution paths
needed for book material: direct OpenModelica execution of a historical CybSim
class and FMU-based execution of the existing Ryu2022 artifact.

Implementation note:

- `external_openmodelica_fmu_control_tutorial.ipynb` now demonstrates direct
  `OMSessionController.send(...)` control for
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, including guarded
  `simulate(...)`, guarded `val(central.c[lvchems.MD], time)` extraction, and a
  compact matplotlib trajectory plot.
- The same notebook now demonstrates the Ryu2022 FMU path under
  `models/models_mo/fmu/Ryu2022/`, including metadata inspection,
  FMPy-backed short simulation, conversion to `ExternalSimulationOutcome`,
  dataset bridge, generic metrics, and a compact matplotlib trajectory plot.
- `external_fmu_workflow_dataset_metrics_tutorial.ipynb` now plots synthetic
  bridged `OBS` and `SENSOR` trajectories by external `ID`.
- The current default recursive FMU search root remains
  `models/models_mo`; the FMU family convention remains
  `models/models_mo/fmu/<family>/`; the default FMU output root remains
  `models/models_mo/fmu`.
- No production code, config default, FMU file movement, scenario integration,
  `.experimentspec`, PyFMI, legacy notebook compatibility shim, or `CybSim/`
  change was added.

##### Phase 22D: Direct OpenModelica Runtime Audit and Design

Objective: audit the notebook-local direct OpenModelica execution pattern and
design a first-class external runtime path for Modelica/CybSim classes that do
not yet have FMU artifacts.

Status: designed in `doc/pyxcybsim_direct_openmodelica_runtime_design.md`.

May implement in the next phase:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`;
- `om_result_to_external_outcome`;
- `run_om_external`.

Must not implement:

- hidden dispatch inside the FMU runner;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- result conversion to `SimResult`, `ResultCase`, `FailedCase`, or
  `RunOutcome`.

Validation strategy:

- pure fake-session tests for command formation, diagnostics, unit provenance,
  value extraction, and external outcome normalization;
- gated OpenModelica/CybSim integration tests only when the runtime and
  configured `CybSim/package.mo` are available.

Risks/open decisions:

- whether result extraction should stay with repeated `val(...)` calls or move
  to direct result-file parsing after the prototype;
- whether `run_om_external_case(...)` needs a separate OM-specific case spec or
  can safely reuse external case-building concepts without overloading
  `ExternalCaseSpec`;
- how much OpenModelica unit metadata is reliable enough to use before relying
  on user-declared units.

##### Phase 22E: Minimal Direct OpenModelica Runtime Prototype

Objective: implement the first explicit direct OpenModelica runtime path under
`core.models_mo`, parallel to the FMU runtime path.

Status: implemented in `core.models_mo.om_runtime`.

Implemented:

- `OMVariableRequest`;
- `OMSimulationRequest`;
- `OMSimulationResult`;
- `OMSimulationDiagnostic`;
- `OMRuntimeCapabilities`;
- `OMDirectRuntimeBackend`;
- `OMRuntimeError`;
- `om_result_to_external_outcome`;
- `run_om_external`;
- `run_om_external_case`.

The prototype:

- executes `simulate(...)` through `OMSessionController.send(...)`;
- extracts requested variables through repeated `val(variable, time)` calls;
- normalizes results to `OMSimulationResult`;
- converts direct OM results to `ExternalSimulationOutcome`;
- preserves variable unit provenance and time-unit provenance;
- supports conservative scalar parameter/start-value overrides via
  `simflags="-override ..."`;
- remains import-safe without OMPython/OpenModelica until real execution is
  requested.

Must still not implement:

- hidden dispatch inside the FMU runner;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- internal scenario result conversion.

Validation strategy:

- pure fake-controller tests in `tests/test_om_runtime.py`;
- existing OM session, FMU, external runner, bridge, metrics, and export tests;
- Modelica/FMU preflight for environment status.

Risks/open decisions:

- result-file parsing remains future work;
- OpenModelica unit metadata extraction remains future work;
- richer simulation options, input trajectories, and OM batch execution remain
  future work.

##### Phase 22F: Direct OM Runtime Tutorial Migration and Gated CybSim Smoke

Objective: migrate the direct OpenModelica tutorial path from notebook-local
`OMSessionController.send("simulate(...)")` / `send("val(...)")` calls to the
first-class `core.models_mo.om_runtime` API, and add a guarded real CybSim
smoke for `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`.

Status: implemented in
`experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`.

Implemented:

- the primary direct OM tutorial path now uses `OMVariableRequest`,
  `OMSimulationRequest`, and `run_om_external(...)`;
- `run_om_external(...)` is documented as returning
  `ExternalSimulationOutcome` directly, so the notebook does not duplicate
  `om_result_to_external_outcome(...)`;
- the low-level `OMSessionController.send(...)` pattern remains only in the
  diagnostic/control section;
- the real CybSim smoke is guarded for OMPython/OpenModelica availability,
  `CybSim/package.mo`, class existence, simulation execution, and requested
  variable extraction;
- if the real runtime is unavailable, the downstream bridge/metrics/plot
  demonstration uses an explicitly labelled synthetic
  `ExternalSimulationOutcome`;
- the direct OM result path demonstrates
  `ExternalSimulationOutcome -> external_dataset_bridge ->
  external_timeseries_metrics -> matplotlib plot`;
- the Ryu2022 FMU path remains a separate FMU/FMPy section using the recursive
  FMU search root `models/models_mo` and bundled-family convention
  `models/models_mo/fmu/<model_family>/`.

Unit policy:

- `central.c[lvchems.MD]` units are not inferred from the variable name;
- Phase 22F does not add OpenModelica unit metadata querying;
- the tutorial request uses `unit=None` and `unit_source="unknown"` for that
  variable, while preserving/exposing `unit_source` provenance when present;
- future reliable metadata or a user-declared unit can be carried through the
  same `OMVariableRequest` and dataset bridge path.

Must still not implement:

- OpenModelica unit metadata querying;
- result-file parsing;
- richer simulation options;
- input trajectories;
- direct OM batch execution;
- hidden dispatch inside `run_fmu_external(...)`;
- internal `core.scenarios` execution;
- `.experimentspec` support;
- PyFMI;
- CybSim source changes.

Validation strategy:

- notebook inspection before/after execution;
- clean execution of modified tutorial notebooks through
  `tools/agent/run_notebook.py`;
- focused external runtime and bridge/metrics tests;
- Modelica/FMU preflight for optional runtime status.

Risks/open decisions:

- real CybSim smoke remains optional and environment-dependent;
- direct OM units remain unknown unless supplied by the user or a future
  reliable metadata query;
- direct OM result extraction still uses OpenModelica `val(...)`.

##### Phase 22G: Direct OM Runtime Metadata and Result Extraction Design

Objective: design the next direct OM metadata/result-extraction layer before
any prototype.

Status: designed in
`doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`.

Design only. Cover:

- OpenModelica unit metadata querying;
- result-file parsing;
- variable metadata extraction;
- time unit metadata;
- result file location/provenance;
- fallback policy when metadata is unavailable;
- whether `val(...)` should remain the default extraction path or whether
  result-file parsing should become primary;
- whether result-file parsing belongs in `om_runtime` or an internal helper.

Must not implement:

- metadata querying code;
- result-file parsers;
- production API changes;
- real runtime tests beyond design notes.

Phase 22G design decisions:

- keep `val(...)` as the default Phase 22H extraction path;
- treat result-file parsing as secondary until parser reliability, metadata
  availability, and Windows result-file lifecycle behavior are proven;
- preserve a normalized unit-source policy without inferring units from
  variable names;
- keep public direct OM APIs small and place future metadata/result-file helpers
  behind private module boundaries;
- make Windows result-file locks such as
  `PermissionError [WinError 32] ... *_res.mat` explicit diagnostics in future
  non-strict cleanup policy.

##### Phase 22H: Direct OM Runtime Metadata and Result Extraction Prototype

Objective: implement the Phase 22G design only after the design is accepted.

Status: implemented in `core.models_mo.om_runtime`,
`core.models_mo._om_metadata`, and `core.models_mo._om_result_files`.

Intended scope:

- OM variable metadata query if reliable;
- result-file parsing if robust;
- fallback to `val(...)` if result-file parsing is unavailable;
- preserve `unit_source`;
- tests with fake OM responses;
- optional marked real OM smoke.

Implemented Phase 22H subset:

- normalized unit-source provenance with compatibility for legacy request
  values;
- optional, failure-tolerant metadata query scaffolding through existing
  `OMSessionController.send(...)` mechanisms;
- result-file path, format, source, and ownership provenance;
- best-effort cleanup diagnostics for runtime-owned temporary directories;
- non-fatal handling of Windows result-file cleanup locks;
- fake tests for metadata and cleanup behavior.

Deferred from Phase 22H:

- result-file parsing;
- making result-file parsing primary;
- mandatory real OpenModelica tests;
- optional marked real-OM smoke beyond the guarded tutorial section.

Must not implement:

- richer simulation options;
- input trajectories;
- direct OM batch execution;
- `.experimentspec` integration.

##### Phase 22I: Direct OM Runtime Execution Options, Inputs, and Batch Design

Objective: design the execution-option/input/batch extension for the direct OM
runtime before any prototype.

Design only. Cover:

- richer simulation options;
- input trajectories / external inputs;
- direct OM batch execution;
- relationship with `ExternalBatchSpec`;
- reuse or non-reuse of `ExternalExecutionPolicy`;
- failure handling;
- working directories per case;
- parallel execution safety.

Direct OM input trajectories may require Modelica-specific mechanisms such as
tables, `CombiTimeTable`, external files, or model changes. They must not be
prototyped before this design phase.

Status: designed in
`doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`.

Phase 22I recommends continuing directly to Phase 23 rather than inserting a
direct OM batch/input prototype before population design. The design concludes
that stochastic external populations can be designed safely around
backend-neutral case expansion and `ExternalSimulationOutcome` without
requiring direct OM batch execution, direct OM input trajectories, or parallel
OM execution. Direct OM execution-option, input-resource, working-directory,
result-file collision, and batch-runner implementation debt remains
non-blocking and should be tracked for a later prototype.

##### Phase 23: External Stochastic Population Design

Objective: design stochastic external population sampling on top of the
existing deterministic external population/ensemble builders.

May implement:

- design documentation for distributions, random seeds, reproducibility,
  provenance, deterministic expansion, validation, and failure semantics.

Must not implement:

- stochastic sampling code;
- runtime execution;
- scenario conversion;
- `.experimentspec` support.

Status: designed in `doc/pyxcybsim_external_stochastic_population_design.md`.

Phase 23 recommends continuing directly to Phase 24 rather than inserting a
direct OM batch/input prototype first. The design concludes that stochastic
population materialization can be prototyped with backend-neutral subject/case
tables and fake/request-level backend mappings, without requiring direct OM
batch execution, direct OM input trajectories, parallel OM execution,
PKNCA/NONMEM export, or `.experimentspec` integration.

##### Phase 24: External Stochastic Population Prototype

Objective: implement the accepted Phase 23 design.

May implement:

- deterministic seeded sample expansion;
- pure tests for reproducible generated external cases.

Must not implement:

- runtime execution;
- hidden coupling to internal scenario population machinery;
- PyFMI or new production dependencies.

Status: implemented in `core.models_mo.external_stochastic_population`.

Implemented:

- backend-neutral stochastic population contracts;
- fixed, normal, lognormal, uniform, and categorical random variables;
- deterministic covariates;
- parameter/start-value override materialization rules;
- stable subject IDs and case IDs;
- reproducible per-subject/per-variable random streams;
- materialized subject/case records with metadata/provenance;
- fake/request-level FMU and direct OM mapping helpers.

Still deferred:

- real stochastic execution;
- direct OM batch execution;
- direct OM input trajectories / external tables;
- parallel OM execution;
- PKNCA/NONMEM export;
- `.experimentspec` integration.

Roadmap decision: continue to Phase 25. Phase 24A/24B/24C remain optional,
non-blocking direct OM follow-up phases.

##### Optional Phase 24A: Direct OM Sequential Options/Case/Batch Prototype

Pre-Phase 30 audit note: this optional slot was not taken before Phases 25-30.
The same direct OM sequential options/case/batch debt is currently tracked as
deferred Phase 30A, after the Phase 30 tutorial/example refresh.

Objective: optionally prototype the minimum direct OM execution infrastructure
only if later work requires executing materialized stochastic populations
through direct OM before the planned export/declarative phases.

May implement only:

- direct OM case-to-request adapter;
- sequential direct OM batch runner;
- per-case working directory and result filename policy;
- safe backend-options subset;
- parameter/start overrides only;
- failure isolation and partial results;
- fake tests first;
- optional marked real OM smoke.

Must not implement:

- input trajectories;
- parallel execution;
- `core.scenarios` integration;
- `.experimentspec` integration;
- PKNCA/NONMEM;
- PyFMI;
- direct CybSim edits.

##### Optional Phase 24B: Direct OM Input Trajectories / Table-Input Design

Objective: design direct OM input trajectories only if a later direct OM
population workflow needs time-varying inputs.

Design only. Cover Modelica-specific mechanisms such as tables,
`CombiTimeTable`, external files, wrapper models, redeclarations, and model
changes.

##### Optional Phase 24C: Direct OM Input Trajectories Prototype

Objective: prototype the accepted Phase 24B input design only if it proves
safe and necessary.

Must not implement:

- parallel execution;
- internal scenario dose/event semantics;
- `.experimentspec` execution;
- PyFMI;
- direct CybSim edits.

##### Phase 25: External PKNCA/NONMEM Export Design

Objective: design optional external export shapes for PKNCA/NONMEM-facing
tables without implementing those integrations.

Status: designed in `doc/pyxcybsim_external_pknca_nonmem_export_design.md`.

Design note:

- future exports should consume bridged external long tables plus explicit
  observation-variable mappings, explicit dose/event sources, and optional
  Phase 24 population materialization metadata;
- Phase 26 should be table-only: PKNCA concentration/dose tables and
  NONMEM-compatible event/observation datasets, with CSV/JSON/manifest
  artifacts and validation diagnostics;
- dose/event data must be explicit. External outcomes alone are not an
  authoritative dose source;
- NONMEM `CMT` mappings must be user-declared or omitted with diagnostics,
  never invented silently;
- units must be preserved, explicit, and diagnosed when missing or unknown;
- internal `core.scenarios.datasets` PKNCA/NONMEM helpers are table-shape
  references only, not runtime dependencies.

Must not implement:

- PKNCA or NONMEM execution;
- dose/event semantics;
- scenario conversion;
- runtime calls.

Roadmap decision: continue to Phase 26. Phase 25R and Phase 24A are not needed
before a table-only export prototype.

##### Phase 26: External PKNCA/NONMEM Export Prototype

Objective: implement the accepted Phase 25 export design only.

Status: implemented in `core.models_mo.external_pk_exports`.

Expected initial scope:

- external PKNCA and NONMEM export spec dataclasses;
- explicit observation-variable mapping;
- explicit dose table or dose metadata input;
- table-only artifact builders;
- unit metadata preservation and conservative validation;
- population/covariate metadata propagation;
- CSV/JSON/manifest export using the existing external export style;
- fake table tests.

Implemented:

- table-only export specs/artifacts for PKNCA-compatible and
  NONMEM-compatible datasets;
- explicit observation mapping through `ExternalObservationMapping`;
- explicit dose table mapping through `ExternalDoseTableSpec`;
- PKNCA concentration and dose table builders from bridged external long
  tables plus explicit dose tables;
- NONMEM event/observation table builder from bridged external long tables
  plus explicit dose tables;
- conservative unit preservation and missing-unit diagnostics;
- selected population/covariate metadata propagation;
- deterministic CSV/JSON/manifest artifact writing;
- fake table tests in `tests/test_external_pk_exports.py`.

Must not implement:

- PKNCA or NONMEM execution;
- NONMEM control-stream generation;
- direct OM batch execution;
- direct OM input trajectories;
- real stochastic execution;
- `.experimentspec` integration;
- PK-specific metrics hidden in generic external metrics;
- internal scenario result conversion.

Roadmap decision: continue to Phase 27. Phase 24A and Phase 26R are not needed
before external `.experimentspec` integration design because Phase 27 can bind
to stable external contracts without direct OM batch execution or additional
export hardening.

##### Phase 27: External .experimentspec Integration Design

Objective: design how declarative experiment specifications may reference
external contracts while preserving the boundary that external execution
remains external.

Status: designed in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

Design outcome:

- external `.experimentspec` integration should use an explicit external branch
  rather than forcing FMU/OpenModelica through the current internal
  `MODEL`/`EXECUTION`/scenario lowering path;
- the recommended version gate is `VERSION: 1.1`, with current V1.0 behavior
  preserved unchanged;
- proposed external blocks include `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
  `EXTERNAL_VARIABLES`, `EXTERNAL_POPULATION`, `EXTERNAL_DATASETS`,
  `EXTERNAL_METRICS`, `EXTERNAL_EXPORTS`, and, when needed,
  `EXTERNAL_DOSE_SOURCES`;
- future IR should remain separate from internal `ModelRefDecl`,
  `ExecutionDecl`, `DatasetDecl`, and internal population declarations;
- external lowering should target `FMUSimulationRequest`,
  `OMSimulationRequest`, `ExternalStochasticPopulationSpec`,
  external dataset/metric descriptors, and `ExternalPKNCAExportSpec` /
  `ExternalNONMEMExportSpec` descriptors;
- Phase 28 should be fake-first and should not require real FMU,
  OpenModelica, R, NONMEM, or CybSim resources.

Must not implement:

- parser changes;
- lowering/execution changes;
- automatic conversion to internal scenario objects.

Roadmap decision: continue to Phase 28. Phase 24A, Phase 26R, and Phase 27R
are not needed before parser/IR/validation because the next phase can bind to
stable external contracts without direct OM batch execution, real stochastic
execution, R/PKNCA/NONMEM execution, or additional export hardening.

##### Phase 28: External .experimentspec Parser/IR/Validation Prototype

Objective: prototype parser/IR/validation changes accepted in Phase 27.

Status: implemented in `core.scenarios.experiment_specs`.

Implemented:

- `VERSION: 1.1` external branch gate;
- external IR declarations for model refs, runtime settings, requested
  variables, dose sources, and table-only PK exports;
- parser support for `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`,
  `EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, and `EXTERNAL_EXPORTS`;
- static validation for backend-specific required fields, variable aliases,
  roles, unit-source vocabulary, runtime-grid coherence, explicit export
  observation mappings, explicit dose-source references, and NONMEM CMT policy;
- defensive rejection if an external spec enters the internal lowering path;
- fake parser/validator tests with no real FMU, OpenModelica, R, NONMEM, or
  CybSim dependency.

Must not implement:

- execution;
- dataset export semantics beyond declarations;
- hidden runtime dispatch.

Roadmap decision: continue to Phase 29. The Phase 28 syntax and static
validation coverage are sufficient for a first explicit execution prototype.
Direct OM batch/input/parallel debt, real stochastic execution, R/PKNCA
execution, NONMEM control streams/execution/result parsing, and export
hardening remain non-blocking for Phase 29 as long as initial execution is
single-run and explicitly external.

##### Phase 29: External .experimentspec Execution Prototype

Objective: prototype explicit external `.experimentspec` execution only after
Phase 27 design and Phase 28 parser/IR/validation work are accepted.

Status: implemented in `core.scenarios.experiment_specs.external_execution`.

Implemented:

- explicit entry points:
  `prepare_external_experiment(...)`,
  `lower_external_experiment_spec(...)`,
  `run_external_experiment_spec(...)`, and
  `run_external_experiment_spec_file(...)`;
- immutable lowered external descriptors for model, runtime, variables, dose
  sources, table-only PK exports, diagnostics, and run results;
- single-run FMU execution mapping through `run_fmu_external(...)` or an
  injected fake runner;
- single-run direct OM execution mapping through `OMSimulationRequest` and
  `run_om_external(...)` or an injected fake runner;
- preservation of requested variable source names, aliases, roles, required
  flags, units, and `unit_source` provenance;
- default external bridge artifact construction from `ExternalSimulationOutcome`;
- in-memory table-only PKNCA/NONMEM export construction for declared exports
  when the caller supplies the explicit dose table referenced by the spec;
- fake-first tests with no real FMU, OpenModelica, R, NONMEM, CybSim, or
  notebook dependency.

Must not implement:

- silent conversion into `run_cases`, `run_plan`, `run_study`,
  `StudyPlan`, `SimResult`, `ResultCase`, `FailedCase`, or `RunOutcome`;
- PyFMI or new production dependencies.

Still deferred:

- real stochastic population execution;
- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- declarative external dataset/metric blocks.

Roadmap decision: continue to Phase 30. The Phase 29 path is sufficient for a
minimal tutorial refresh because it supports explicit single-run external
`.experimentspec` execution with fake-first tests and guarded real-backend
possibilities. Direct OM batch/input/parallel debt and R/NONMEM runtime debt
remain non-blocking for a tutorial/example phase.

##### Phase 30: Tutorial Refresh and External .experimentspec Example

Objective: refresh tutorials after the explicit external `.experimentspec`
path exists.

Status: implemented with a fake-first script tutorial and a minimal external
`.experimentspec` source.

Added tutorial/example material:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

The example demonstrates:

- `VERSION: 1.1`;
- `EXTERNAL_MODEL` with an FMU declaration and placeholder FMU path;
- `EXTERNAL_RUNTIME` single-run time grid plus parameter/start overrides;
- `EXTERNAL_VARIABLES` with source, alias, role, required flag, unit, and
  `unit_source`;
- `EXTERNAL_DOSE_SOURCES` with an explicit in-memory dose table reference;
- `EXTERNAL_EXPORTS` with a table-only PKNCA export declaration;
- parsing, validation, `prepare_external_experiment(...)`,
  `lower_external_experiment_spec(...)`, and
  `run_external_experiment_spec_file(...)`;
- injected fake FMU execution that never requires a real FMU or OpenModelica;
- default external bridge artifact construction;
- in-memory table-only PKNCA concentration/dose artifacts from the explicit
  dose table.

Must not implement:

- runtime features;
- parser or execution behavior hidden in notebooks.

Phase 30 intentionally does not add:

- direct OM batch execution;
- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI runtime, test, or tutorial support;
- internal scenario runtime-object conversion.

Roadmap decision after Phase 30:

Recommendation B: Insert Phase 30A — Direct OM Sequential Options/Case/Batch
Prototype before Phase 31.

Rationale:

- the external `.experimentspec` tutorial/example is stable enough for future
  book synthesis because it is fake-first, deterministic, single-run, and
  covered by sandbox tests;
- fake-first tutorial coverage is sufficient for the declarative path; optional
  real backend smoke remains useful but is not required before documentation;
- the example can remain single-run without direct OM batch support;
- table-only PKNCA export demonstration is stable enough when fed an explicit
  dose table; broader PKNCA/NONMEM runtime work remains deferred;
- the direct OM options/case/batch debt has now been intentionally deferred
  through Phases 22I-30 and should be addressed before long-form book
  integration depends on direct OM tutorial semantics.

Blocking debt before Phase 30A:

- none for a fake-tested direct OM case/options/batch prototype.

Non-blocking debt carried past Phase 30:

- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- broader external orchestration and export hardening;
- optional real backend smoke coverage.

##### Phase 30A: Direct OM Sequential Options/Case/Batch Prototype

Objective: prototype the minimum direct OM execution infrastructure after
Phase 30, without adding input trajectories, parallelism, parser changes, or
internal scenario integration.

Status: implemented in `core.models_mo.om_external_runner`.

Implemented:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`;
- focused fake-first tests in `tests/test_om_external_runner.py`.

Phase 30A behavior:

- direct OM cases remain Modelica-class oriented and do not reuse the
  FMU-shaped `ExternalCaseSpec`;
- each case maps explicitly to `OMSimulationRequest`;
- scalar parameter and start-value overrides are preserved through the
  existing direct OM request path;
- safe backend options are allowlisted to `load_cybsim`,
  `require_class_exists`, `query_variable_metadata`, and
  `use_modelica_default_units`;
- unsupported solver/tolerance shortcuts, timeout options, input trajectories,
  external input tables, and parallel switches are rejected explicitly;
- sequential batch execution preserves order, supports fail-fast or
  continue-on-error behavior, isolates failures, and returns partial successful
  `ExternalSimulationOutcome` values;
- caller-owned batch working-directory roots produce deterministic per-case
  subdirectories and deterministic result-file stems;
- caller-owned directories are preserved;
- cleanup warnings from the underlying runtime remain diagnostics and do not
  turn successful outcomes into failed cases.

Phase 30A intentionally does not add:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- `.experimentspec` parser/IR expansion;
- `.experimentspec` batch execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI support;
- direct CybSim edits.

Roadmap decision after Phase 30A:

Recommendation A: Continue to Phase 31 — Book Documentation Integration.

Rationale:

- direct OM sequential case/options/batch support is stable enough for
  documentation as a fake-tested external-layer prototype;
- remaining direct OM input-trajectory debt is important, but it is explicitly
  out of scope for the current external documentation and does not block book
  integration;
- remaining direct OM parallel debt does not block book integration because the
  documented batch behavior is sequential only;
- optional real backend smoke remains useful but is not required before book
  synthesis;
- fake-tested batch support is sufficient for the external-layer documentation
  boundary;
- table-only PKNCA/NONMEM exports remain stable enough for documentation and
  do not require Phase 26R before Phase 31;
- the Phase 30 external `.experimentspec` tutorial remains valid because
  Phase 30A did not change parser/IR or external `.experimentspec` execution.

Blocking debt before Phase 31:

- none.

Non-blocking debt carried past Phase 30A:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OM sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, and result parsing;
- broader external orchestration/export hardening;
- optional marked real backend smoke.

##### Phase 31: Book Documentation Integration

Objective: integrate the stable external model workflow into project book or
long-form documentation.

Status: implemented as a book-oriented handoff document and future-debt
register under `doc/`.

Added documentation:

- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`.

The book integration handoff covers:

- external-layer architecture and the external/internal scenario boundary;
- FMU/FMPy execution through `FMUSimulationRequest`,
  `FMPyRuntimeBackend`, `FMUSimulationResult`, and
  `ExternalSimulationOutcome`;
- direct OpenModelica execution through `OMSimulationRequest`,
  `run_om_external(...)`, `OMExternalCaseSpec`,
  `run_om_external_case_spec(...)`, and `run_om_external_batch(...)`;
- direct OM metadata/provenance, safe backend options, sequential batch
  behavior, and explicit limitations;
- external dataset bridge, time-series metrics, exports, stochastic
  population materialization, and table-only PKNCA/NONMEM exports;
- external `.experimentspec` `VERSION: 1.1` syntax and explicit execution
  entry points;
- the fake-first Phase 30 tutorial workflow;
- current limitations and future-book placement.

The future debt register records:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- timeout enforcement around real OM sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control-stream generation, and result parsing;
- broader orchestration/export hardening;
- optional real backend smoke coverage;
- export hardening;
- future `.experimentspec` expansion beyond the current `VERSION: 1.1`
  subset.

Must not implement:

- runtime features;
- notebooks as hidden source of truth;
- scenario integration.

Phase 31 intentionally does not add:

- runtime/parser/IR/execution changes;
- direct OM input trajectories;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI production support;
- new `.experimentspec` syntax;
- material notebook edits.

Validation:

- focused sandbox tests for the tutorial, direct OM external runner,
  external execution, table-only exports, and stochastic materialization;
- fake-first tutorial script execution;
- import checks;
- static searches for PyFMI, pharmacometric executor coupling, and internal
  scenario runtime-object coupling;
- `git diff --check`.

Roadmap decision after Phase 31:

Recommendation A: Continue to Phase 32 — Final External Layer Audit and
Cleanup.

Rationale:

- book/user-facing documentation is coherent enough for final audit because it
  has a single book handoff source and points back to authoritative API/status
  and roadmap documents;
- the future technical debt document is complete enough for final audit and
  records status, deferral rationale, blocking status, likely future phase,
  technical risks, and validation strategy for each remaining item;
- current limitations are documented explicitly, including direct OM
  input-trajectory, external-table, parallel direct OM, stochastic execution,
  R/PKNCA, NONMEM, PyFMI, and `.experimentspec` subset limits;
- remaining direct OM input-trajectory debt does not block final external-layer
  cleanup because current user-facing documentation names it as unsupported;
- table-only PKNCA/NONMEM export documentation is sufficient for final audit
  because it does not imply R/PKNCA or NONMEM execution;
- final audit can proceed without implementing future-version debt.

Blocking debt before Phase 32:

- none.

Non-blocking debt carried past Phase 31:

- all items listed in
  `doc/pyxcybsim_external_layer_future_technical_debt.md`.

##### Phase 32: Final External Layer Audit and Cleanup

Objective: audit the external model layer after standalone workflows and docs
are mature.

Status: implemented as the final external-layer audit and handoff.

Added:

- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md`.

May implement:

- deprecation notes for compatibility helpers;
- doc cleanup;
- test marker review;
- removal of stale experimental references after approval.

Must not implement:

- semantic behavior changes without separate approval;
- notebook compatibility shims;
- PyFMI production support unless a new roadmap approves it.

Validation strategy:

- focused external model test suite;
- import-safety checks;
- preflight checks;
- static search for forbidden dependencies and accidental scenario coupling.

Risks/open decisions:

- preserving useful compatibility helpers while tightening public API guidance.

Phase 32 audit findings:

- implemented external-layer modules, tests, tutorial files, documentation
  authorities, public package exports, and environment/config notes were
  verified;
- `core.models_mo` remains import-safe and does not depend on internal
  scenario runtime objects;
- external `.experimentspec` execution remains explicit and separated from
  internal `run_study`, `run_plan`, and `run_cases` paths;
- the Phase 30 tutorial remains fake-first and does not require real
  FMU/OpenModelica/R/NONMEM/PyFMI resources;
- the future technical debt register includes the required direct OM input,
  table, parallel, timeout, stochastic, R/PKNCA, NONMEM, export hardening,
  real-smoke, and future `.experimentspec` expansion items.

Phase 32 intentionally does not add:

- runtime/parser/IR/execution features;
- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution, control streams, or result parsing;
- PyFMI production support;
- new `.experimentspec` syntax.

Recommended future version sequence:

1. Direct OM input trajectories design.
2. Direct OM input trajectories prototype.
3. Direct OM parallel-safety design/prototype.
4. Table-only PKNCA/NONMEM export hardening.
5. Real stochastic external execution design/prototype.
6. Optional R/PKNCA execution integration.
7. Optional NONMEM control/execution/result parsing integration.
8. External `.experimentspec` expansion only after matching runtime support.

#### Immediate Recommendation

Close the current Phases 22F-32 external-layer development cycle.

Phase 32 added the final handoff report and verified the implemented external
surfaces, documentation authorities, tutorial state, future debt register, and
architecture boundaries without changing runtime/parser/IR/execution code,
direct OM input trajectory behavior, direct OM parallel execution, R/PKNCA,
NONMEM, PyFMI, or internal scenario integration.

Current cycle status: closed after Phase 32.

#### vNext Roadmap Kickoff

The next external-layer cycle starts after the closed Phases 22F-32 baseline.
The focused vNext roadmap is documented in
`doc/pyxcybsim_external_layer_vnext_roadmap.md`.

The recommended vNext order is:

1. External Layer vNext Phase 1 - Direct OM Input Trajectory Design.
1A. External Layer vNext Phase 1A - External .experimentspec Tooling and VS
    Code Task Alignment.
1B. External Layer vNext Phase 1B - External .experimentspec Runner Semantics
    and Real-Backend Example Planning.
2. External Layer vNext Phase 2 - Direct OM Input Trajectory Prototype.
3. External Layer vNext Phase 3 - Direct OM Parallel-Safety Design.
4. External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype.
5. External Layer vNext Phase 5 - External Export Hardening.
6. External Layer vNext Phase 6 - Real Stochastic Execution Design.
7. External Layer vNext Phase 7 - Real Stochastic Execution Prototype.
8. External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design.
9. External Layer vNext Phase 9 - Optional R/PKNCA Execution Bridge Prototype.
10. External Layer vNext Phase 10 - Optional NONMEM Workflow Design.
11. External Layer vNext Phase 11 - Optional NONMEM Workflow Prototype.
11R. External Layer vNext Phase 11R - Optional Real R/PKNCA Smoke.
11O. External Layer vNext Phase 11O - Direct OM Real Process-Isolated Parallel
     Execution.
12. External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge
    Design.
13. External Layer vNext Phase 13 - CybSim/OpenModelica Model Knowledge
    Prototype.
14. External Layer vNext Phase 14 - External .experimentspec Expansion Design.
15. External Layer vNext Phase 15 - External .experimentspec Expansion
    Prototype.
16. External Layer vNext Phase 16 - Final Closure Audit and Handoff.

Phase 6 completion update:

- `doc/pyxcybsim_external_stochastic_population_design.md` now records the
  real stochastic execution design for already materialized external
  populations;
- the design keeps materialization immutable and places execution after
  `ExternalPopulationMaterialization` and before external dataset bridging;
- the next implementation step is a fake-first Phase 7 prototype with explicit
  execution/result/failure artifacts, deterministic case order, preserved seed
  provenance, backend capability checks, and partial-failure diagnostics.

Phase 7 completion update:

- `core.models_mo.external_stochastic_population` now provides the fake-first
  stochastic execution prototype over immutable
  `ExternalPopulationMaterialization` objects;
- the prototype lowers materialized cases to FMU `ExternalBatchSpec` or Direct
  OM `OMExternalBatchSpec` values and executes only through explicit runner
  injection or existing explicit runner contracts;
- successes remain `ExternalSimulationOutcome` values, failures are recorded as
  `ExternalStochasticFailedCase`, and bridge propagation is covered without
  moving dataset/export/metrics concerns into execution.

Phase 8 completion update:

- `doc/pyxcybsim_external_pknca_nonmem_export_design.md` now records the
  optional R/PKNCA execution bridge design over existing table-only
  `ExternalPKNCAExportArtifact` inputs;
- the design keeps `pknca_concentration.csv`, `pknca_dose.csv`, metadata,
  diagnostics, and manifest artifacts as post-simulation table inputs, not
  solver inputs;
- future execution results must be separate artifacts that reference the input
  export manifest rather than mutating table-only export metadata;
- Phase 9 was scoped to be fake-first, validate table contracts without R, and
  use optional preflighted real PKNCA execution only through the existing
  `core.models_r.pknca_wrapper.PKNCAClient` boundary unless a later phase
  explicitly approves an `Rscript` subprocess backend.

Phase 9 completion update:

- `core.models_mo.external_pknca_execution` now implements a fake-first
  optional R/PKNCA bridge over table-only `ExternalPKNCAExportArtifact` inputs;
- the bridge validates the table-only export metadata contract, preserves input
  artifact metadata, records table fingerprints or manifest references, and
  writes separate execution-result or failed-execution artifacts;
- deterministic fake/custom runner injection is the mandatory validation path
  and requires no R runtime;
- the optional real path is limited to explicit `PKNCAClient` opt-in with lazy
  `rpy2` preflight;
- NONMEM workflow design is complete as Phase 10 and the fake-first NONMEM
  workflow prototype is complete as Phase 11.

Phase 11R completion update:

- `tests/test_external_pknca_execution_real_smoke.py` adds a marked optional
  real R/PKNCA smoke over the guarded Phase 9 `PKNCAClient` backend;
- the smoke builds a tiny table-only `ExternalPKNCAExportArtifact`, preserves
  the input export manifest, and writes separate execution artifacts;
- R, rpy2, and PKNCA remain optional and preflighted, and the smoke remains
  outside ordinary sandbox validation;
- NONMEM remains separate and fake-first unless a later explicit phase designs
  real NONMEM execution.

Blocking debt before vNext Phase 1: none. vNext Phase 1 is documentation and
design only.

Blocking debt before later prototype phases is feature-specific:

- Phase 2 requires the input trajectory schema, Modelica binding requirements,
  table-file ownership policy, unit/time policy, and diagnostics defined by
  Phase 1.
- Phase 1A requires tooling to detect VERSION 1.1 external specs and avoid the
  internal VERSION 1.0 runner/lowering path for `EXTERNAL_*` declarations.
- Phase 1B requires current runner and `dose_tables` semantics to be explicit:
  injected runners execute the model, while `dose_tables` are currently
  post-simulation export data and not solver inputs.
- Phase 4 requires stable per-case input/result file isolation and direct OM
  session-safety decisions from Phase 3.
- Phase 7 is implemented as a fake-first prototype; any real backend smoke or
  declarative exposure remains optional future work.
- Phase 9 implements the optional fake-first R/PKNCA bridge; any real R/PKNCA
  hardening remains optional, explicitly preflighted, and outside normal
  sandbox validation.
- Phase 11R adds optional real R/PKNCA smoke evidence over the existing
  guarded Phase 9 `PKNCAClient` boundary; it remains preflighted,
  marked/skip-friendly, outside sandbox validation, and separate from NONMEM.
- Optional Phase 11O may add real Direct OM process-isolated parallel execution
  only as an explicit opt-in path; sequential execution remains the default.
- External `.experimentspec` expansion must wait for matching explicit Python
  runtime contracts and the Phase 12/13 model-knowledge capability layer, so
  model-specific targets can be validated before they are exposed
  declaratively.

Non-blocking debt remains documented in
`doc/pyxcybsim_external_layer_future_technical_debt.md`: timeout hardening,
optional real backend smoke coverage, broader export/orchestration hardening,
and PyFMI environment availability as long as PyFMI remains non-production.

The Phase 1 design deliverable is
`doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`. It addresses
direct OM input trajectories without adding runtime code, direct OM parallel
execution, real stochastic execution, R/PKNCA execution, NONMEM execution,
PyFMI production support, or new `.experimentspec` syntax.

Phase 1A aligns `scripts/experimentspec_generate.py`,
`scripts/experimentspec_py_to_notebook.py`, and `.vscode/tasks.json` with the
current declarative split:

- internal `.experimentspec` VERSION 1.0 uses `run_experiment_spec_file(...)`
  and the internal lowering/materialization route;
- external `.experimentspec` VERSION 1.1 with `EXTERNAL_*` blocks uses
  `prepare_external_experiment(...)`, `lower_external_experiment_spec(...)`,
  and `run_external_experiment_spec_file(...)`;
- `run_experiment_spec_file(...)` and `lower_experiment_spec(...)` remain
  invalid for external specs.

The `.experimentspec` scripts and VS Code tasks must be revisited again after
the current vNext block introduces a newer external `.experimentspec` version
or expands VERSION 1.1+ syntax for input trajectories or real execution.

Phase 1B adds
`doc/pyxcybsim_external_experimentspec_runner_semantics.md`. It clarifies that
external VERSION 1.1 runner injection is the model execution hook, current
`dose_tables` are explicit dose/event data for downstream table-only
PKNCA/NONMEM exports, and future input trajectories are the planned mechanism
for dynamic solver inputs. It defines guarded real-backend example strategies
for the existing Ryu2022 FMU and for direct OM `biCmpPK`, but does not add
real-runner scripts, parser/IR changes, runtime behavior, input trajectories,
PyFMI support, or new `.experimentspec` syntax.

Phase 1B decision: continue to Phase 2. Do not insert a Phase 1C real-backend
example implementation phase before the direct OM input trajectory prototype.

Phase 2 implements the conservative direct OM input trajectory preparation
prototype:

- `core.models_mo.om_input_trajectories` defines scalar trajectory contracts,
  strict finite increasing time-grid validation, interpolation/extrapolation
  policy checks, explicit unit metadata, and deterministic CSV table writing;
- `OMExternalCaseSpec.input_trajectories` allows a direct OM case to prepare
  one or more trajectory table files under a deterministic per-case working
  directory;
- generated files use the `time,value` CSV schema and are attached to
  `OMSimulationRequest.metadata` and `OMSimulationRequest.provenance` as
  prepared-only artifacts;
- the implementation does not add `.experimentspec` input-trajectory syntax,
  does not convert `dose_tables` into solver inputs, does not modify Modelica
  source, does not add direct OM parallel execution, and does not add PyFMI
  production support.

Phase 2 decision: continue to Phase 3. The prototype is stable enough for
parallel-safety design because per-case input-file ownership and provenance now
exist. Real OM consumption and optional real-OM smoke remain deferred.

Recommended next phase: External Layer vNext Phase 3 - Direct OM
Parallel-Safety Design.


## Source 23: Phase 25 - External PKNCA/NONMEM Export Design

- Original path before consolidation: `doc/pyxcybsim_external_pknca_nonmem_export_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_pknca_nonmem_export_design.md`

### Phase 25 - External PKNCA/NONMEM Export Design

Phase 25 designs table-only PKNCA/NONMEM export support for the external
model layer. It does not implement export code, R execution, NONMEM execution,
control-stream generation, direct OpenModelica batch execution, direct
OpenModelica input trajectories, stochastic runtime execution,
`.experimentspec` integration, or internal `core.scenarios` integration.

The architectural rule remains:

```text
External execution remains external.
```

External FMU/OpenModelica outcomes may be mapped into explicit external export
tables, but they must not be silently converted into internal scenario
execution objects such as `SimResult`, `ResultCase`, `FailedCase`,
`RunOutcome`, or `StudyPlan`.

#### 1. Current External Export Baseline

The current external export baseline is made of implemented, external-layer
contracts:

- `ExternalSimulationOutcome` in `core.models_mo.external_adapter` stores one
  external simulation result with time values, variable values, variable
  metadata, model/backend names, diagnostics, metadata, and provenance.
- `external_dataset_bridge` maps `ExternalSimulationOutcome` or
  `ExternalBatchResult` into explicit long and wide tables. The canonical long
  columns are `CASE_IDX`, `ID`, `TIME`, `VAR`, `VALUE`, `UNIT`, `LABEL`,
  `ROLE`, and `DESCRIPTION`, plus explicitly requested metadata columns.
- `external_timeseries_metrics` computes metrics from bridged long tables and
  keeps metric logic separate from simulation execution.
- `external_exports` writes external long/wide tables plus JSON sidecars and a
  manifest. Current deterministic artifact names include
  `external_long.csv`, `external_wide.csv`, `external_metadata.json`,
  `external_diagnostics.json`, and `external_manifest.json`.
- `ExternalPopulationMaterialization` and `ExternalPopulationCase` in
  `external_stochastic_population` provide materialized population/case
  metadata, including population ID, subject ID, case ID, seed, covariates,
  sampled variables, parameter overrides, and start-value overrides.

No external-layer PKNCA or NONMEM export contracts exist yet. Existing
internal helpers such as `core.scenarios.datasets.to_pknca_tables` and
`to_nonmem_events` are scenario-bound and are conceptual references only.

#### 2. Design Goals

External PKNCA/NONMEM export support should provide:

- backend-neutral table generation for FMU/FMPy and direct OpenModelica
  external outcomes;
- a table-only first prototype with no R, PKNCA, NONMEM, or control-stream
  execution;
- deterministic output rows and filenames;
- explicit observation-variable and dose/event mappings;
- explicit unit handling and diagnostics for missing or unknown units;
- propagation of population, subject, case, covariate, sampled-variable, and
  backend/model metadata;
- clear validation diagnostics before any future runtime execution;
- compatibility with `external_dataset_bridge`, `external_timeseries_metrics`,
  `external_exports`, and Phase 24 stochastic population materializations;
- future compatibility with `.experimentspec` through stable external export
  contracts, not backend internals;
- no hidden conversion into internal scenario execution objects.

#### 3. Non-Goals

Phase 25 explicitly does not implement:

- production PKNCA/NONMEM export code;
- R or PKNCA execution;
- NONMEM execution;
- NONMEM control-stream generation, except as future design context;
- direct OpenModelica batch execution;
- direct OpenModelica input trajectories;
- real stochastic execution;
- `.experimentspec` parser, IR, validation, lowering, or execution changes;
- dependencies on internal `core.scenarios` execution objects;
- conversion to `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`, or
  `StudyPlan`;
- PyFMI support;
- direct edits to `CybSim/`.

#### 4. Source Data Model

Phase 26 should build export tables from a combination of:

- bridged long tables produced by `external_dataset_bridge`;
- explicit observation-variable mappings;
- explicit external dose/event declarations or user-supplied dose/event
  tables;
- optional `ExternalPopulationMaterialization` or `ExternalPopulationCase`
  metadata;
- external outcome metadata/provenance and diagnostics;
- explicit unit declarations and unit policies.

The recommended primary source is the bridged long table, not raw
`ExternalSimulationOutcome` objects. A raw-outcome convenience helper may be
added later, but it should first call the bridge using an explicit
`ExternalDatasetBridgeSpec`. This preserves the existing boundary:

```text
ExternalSimulationOutcome
  -> external_dataset_bridge
  -> bridged long table + metadata
  -> external PKNCA/NONMEM table builders
```

A new external export dataset object may be useful in Phase 26 as a structured
bundle of bridged observations, explicit dose/event data, metadata, and
diagnostics. It should remain external-layer data and should not reconstruct or
depend on internal scenario outcomes.

#### 5. PKNCA Table Design

The first external PKNCA export should produce table-only artifacts:

- a concentration table;
- a dose table;
- JSON metadata/provenance;
- JSON diagnostics;
- a manifest.

Recommended concentration columns:

- `ID`: external subject/case identity;
- `TIME`: observation time;
- `CONC`: concentration value, or a configurable concentration-value column;
- `ANALYTE` or `VAR`: required when exporting multiple observation variables;
- `TIME_UNIT`: optional but recommended;
- `CONC_UNIT`: optional but recommended;
- population/covariate columns selected by the export spec.

Recommended dose columns:

- `ID`;
- `TIME`;
- `DOSE` or `AMT`;
- optional `RATE`;
- optional `DUR`;
- optional `ROUTE`;
- optional `FORMULATION`;
- `TIME_UNIT`, `DOSE_UNIT`, `RATE_UNIT`, and `DUR_UNIT` when units are known;
- selected population/covariate columns.

The export spec must distinguish nominal and actual time. Phase 26 should
default to the `TIME` values present in the bridged table and allow a separate
nominal-time column only when supplied explicitly.

Multiple analytes or variables require explicit mapping. Missing observations
should be handled through a declared policy such as error, drop with
diagnostic, or preserve as missing. BLQ/BLOQ and noisy observation features are
deferred; early support may preserve supplied flags as metadata columns, but it
must not invent censoring semantics.

PKNCA interval specifications are also deferred. Phase 26 may include a simple
metadata placeholder for interval policy, but it should not execute PKNCA or
derive interval-dependent NCA results.

#### 6. NONMEM Table Design

The first external NONMEM export should produce a NONMEM-compatible dataset
table only. It should not generate control streams, execute NONMEM, or parse
NONMEM outputs.

Recommended columns:

- `ID`;
- `TIME`;
- `EVID`;
- `MDV`;
- `DV`;
- `AMT`;
- `RATE`;
- optional `DUR`;
- optional `CMT`;
- optional `ADDL`;
- optional `II`;
- optional `SS`;
- optional `ANALYTE` or `VAR` for multiple outputs;
- covariate and population metadata columns selected by the export spec;
- optional unit columns such as `TIME_UNIT`, `DV_UNIT`, `AMT_UNIT`,
  `RATE_UNIT`, and `DUR_UNIT`.

Observation rows should use `EVID=0`, `MDV=0`, and `DV` from an explicit
observation-variable mapping. Dose rows should come from an explicit external
dose/event source and should use `MDV=1`.

External FMU/OpenModelica models may not have native NONMEM compartments.
Therefore `CMT` must be user-declared or omitted with a diagnostic. The export
layer must never invent `CMT` values silently. Multiple outputs require
explicit observation-variable-to-column and, when applicable, variable-to-`CMT`
mapping.

Compact steady-state and repeated-dose fields (`SS`, `ADDL`, `II`) may be
preserved when explicitly supplied. Expansion policies should be explicit and
can remain deferred in Phase 26.

#### 7. Dose/Event Source Policy

External simulation outcomes alone generally do not contain enough dose/event
information for PKNCA or NONMEM exports. Future external export specs should
accept dose/event information from explicit external sources:

- a user-supplied dose table;
- an `ExternalDoseTableSpec`;
- metadata attached to `ExternalPopulationCase`;
- metadata attached to `ExternalSimulationOutcome`;
- a future external study specification;
- a future `.experimentspec` binding that targets stable external export
  contracts.

Internal `DoseEvent` or `core.scenarios` dose-event semantics must not be the
external source of truth in Phase 25 or Phase 26. If compatibility with
internal table shapes is useful, it should be treated as table-shape
compatibility only, not as a runtime dependency.

When a dose/event source is absent, Phase 26 should allow concentration-only
PKNCA-style table generation if explicitly requested, but it should diagnose
that dose-dependent calculations are not supported. NONMEM export without dose
rows may be valid for observation-only datasets if the user declares that
policy.

#### 8. Unit Policy

Units must be explicit and provenance-preserving:

- observation units come from `ExternalVariableRef.unit`, the bridged `UNIT`
  column, or explicit export mappings;
- direct OpenModelica `unit_source` provenance should be preserved when
  available;
- population random-variable and covariate units should propagate as metadata
  and optional table columns;
- dose, amount, rate, duration, and time units must be user-declared or
  supplied by the dose/event source;
- target units must be explicit when conversion is requested;
- units must not be inferred from variable names.

Phase 26 should be conservative. If safe conversion is not implemented in the
external export builders, the prototype should require same-unit validation and
preserve unit columns/metadata. If it reuses existing unit helpers, conversion
must be opt-in and must emit diagnostics for missing, unknown, or incompatible
units.

Unknown units are allowed only when the export spec explicitly permits them.
Otherwise missing or unknown units should produce structured diagnostics before
files are written.

#### 9. Population Metadata Propagation

Phase 24 materialized population metadata should flow into export artifacts in
a controlled way.

Default table columns should include:

- `population_id`;
- `subject_id` or `ID`;
- `case_id`;
- selected covariates declared by the export spec;
- selected arm/cohort labels when present;
- selected replicate labels if future phases add them.

Optional columns may include:

- seed and subject-seed values;
- sampled random variables;
- parameter overrides;
- start-value overrides;
- backend;
- model;
- requested variable names.

Bulky metadata, full provenance maps, backend raw responses, and large
override dictionaries should remain in JSON sidecars by default rather than
becoming repeated table columns. The export spec should make column inclusion
explicit so sensitive or noisy metadata does not leak into datasets.

#### 10. Validation and Diagnostics

Future export builders should validate and report actionable diagnostics for:

- missing `ID`;
- missing or non-finite `TIME`;
- missing observation variable mapping;
- observation variable not present in the bridged table;
- missing, unknown, or inconsistent units;
- missing or unknown dose/event source;
- inconsistent dose units within a table;
- multiple concentration variables without explicit mapping;
- missing `CMT` mapping for NONMEM when `CMT` is required;
- unknown route or formulation when required by the spec;
- duplicate observation or event rows;
- non-monotonic time within `ID`, when the chosen export policy requires
  monotonic time;
- missing required covariates;
- invalid `DV`, `AMT`, `RATE`, or `DUR` values;
- unsupported BLQ/BLOQ or noisy-observation features;
- unsupported steady-state or compact `ADDL` expansion policies.

Diagnostics should be structured, stable, and serializable. A future
`ExternalExportDiagnostic` should include at least severity, code, message,
source table, affected column, affected row or subject/case identity when
available, and provenance.

#### 11. Artifact Contracts

Phase 26 should introduce small external-layer contracts such as:

- `ExternalPKNCAExportSpec`: observation mapping, dose source, unit policy,
  metadata-column policy, output policy, and validation policy for PKNCA
  tables.
- `ExternalNONMEMExportSpec`: observation mapping, dose/event source,
  `CMT`/compartment mapping policy, unit policy, metadata-column policy, and
  validation policy for NONMEM datasets.
- `ExternalDoseTableSpec`: explicit dose/event table contract with column
  mappings, units, route/formulation metadata, and validation policy.
- `ExternalObservationTableSpec`: explicit observation table or bridged-table
  mapping contract.
- `ExternalColumnMapping`: small reusable mapping from source column or
  variable to target export column.
- `ExternalExportDiagnostic`: structured diagnostics for validation and export.
- `ExternalPKNCAExportArtifact` and `ExternalNONMEMExportArtifact`: structured
  in-memory results containing generated tables, diagnostics, metadata, and
  provenance.

File writing should integrate with the existing `ExternalExportArtifact` and
`ExternalExportManifest` style in `external_exports`. New artifact types may
wrap or reference those existing manifest contracts, but should avoid changing
the existing public APIs for outcome-table export.

#### 12. File/Export Policy

Phase 26 should write deterministic table artifacts only after in-memory table
builders are fake-tested.

Recommended file outputs:

- CSV concentration/dose tables for PKNCA;
- CSV event/observation dataset for NONMEM;
- JSON metadata sidecar;
- JSON diagnostics sidecar;
- JSON manifest;
- optional Parquet only if the existing pandas optional-engine behavior is
  reused safely.

Suggested deterministic filenames:

- `external_pknca_conc.csv`;
- `external_pknca_dose.csv`;
- `external_nonmem_dataset.csv`;
- `external_pknca_metadata.json`;
- `external_nonmem_metadata.json`;
- `external_export_diagnostics.json`;
- `external_export_manifest.json`.

No R execution, NONMEM execution, NONMEM control streams, or result parsing
belong in the first prototype.

#### 13. Relationship With Existing Internal Scenario Dataset Helpers

Internal helpers provide useful table-shape guidance:

- `to_pknca_tables` produces concentration and dose tables with `ID`, `TIME`,
  `CONC`, `DOSE`, `RATE`, `DUR`, and optional unit columns.
- `to_nonmem_events` produces NONMEM-style rows with `ID`, `TIME`, `EVID`,
  `AMT`, `DV`, `MDV`, `CMT`, `RATE`, `II`, `ADDL`, and `SS`.
- internal dose-unit helpers show useful validation patterns for homogeneous
  unit columns.

Those helpers are coupled to `RunOutcome`, `ResultCase`, `FailedCase`,
`DoseEvent`, and related internal scenario semantics. The external export
prototype must not import or require those execution objects.

If later refactoring finds pure table utilities that can be shared without
scenario-object coupling, that should be a separate compatibility-aware
cleanup. Phase 25 recommends table-shape alignment, not code reuse.

#### 14. Relationship With R/PKNCA Wrappers

`core.models_r.pknca_wrapper` already models concentration/dose table column
contracts, units, BLQ options, intervals, and R-side PKNCA execution. Phase 26
should not call it by default.

The external export layer should first produce table artifacts that a user or
later bridge can pass to an R/PKNCA runtime. Any direct R/PKNCA execution should
be a later phase with explicit runtime preflight, package availability
diagnostics, version provenance, and failure isolation.

#### 15. Relationship With NONMEM

NONMEM support should be staged:

1. NONMEM-compatible event/observation dataset.
2. Optional future control-stream design.
3. Optional future NONMEM execution.
4. Optional future NONMEM result parsing.

Phase 26 should target only the first item. It should not infer compartments,
control-stream sections, residual error models, estimation methods, or engine
commands from external simulation outcomes.

#### 16. Relationship With Future `.experimentspec`

Future `.experimentspec` integration should bind to stable external export
contracts such as `ExternalPKNCAExportSpec`, `ExternalNONMEMExportSpec`,
`ExternalDoseTableSpec`, and explicit observation mappings. It should not bind
directly to FMU metadata, OpenModelica result-file internals, or internal
scenario execution objects.

Phase 25 does not modify `.experimentspec` parser, IR, validator, lowering, or
execution behavior.

#### 17. Phase 26 Prototype Scope

Recommended minimal Phase 26 scope:

- external PKNCA table spec dataclasses;
- external NONMEM table spec dataclasses;
- explicit observation-variable mapping;
- explicit dose-table input or dose metadata input;
- table-only in-memory builders;
- unit metadata preservation and conservative same-unit validation;
- population/covariate metadata propagation;
- structured validation diagnostics;
- CSV and JSON artifact export through the existing `external_exports` style;
- fake table tests for PKNCA concentration/dose outputs;
- fake table tests for NONMEM event/observation outputs;
- no R execution;
- no NONMEM execution;
- no direct OpenModelica batch execution;
- no direct OpenModelica input trajectories;
- no `.experimentspec` integration.

Phase 26 should not require real stochastic execution. It can test population
metadata propagation using Phase 24 materialization records and synthetic
bridged tables.

#### 18. Debt Tracking

Phase 25 does not resolve:

- direct OpenModelica safe option prototype;
- direct OpenModelica case wrapper;
- sequential direct OpenModelica batch runner;
- direct OpenModelica result-file collision and timeout policy;
- direct OpenModelica input trajectories and external tables;
- direct OpenModelica parallel safety;
- real stochastic execution;
- `.experimentspec` integration.

This debt is non-blocking for Phase 26 because the recommended Phase 26 scope
is table-only and can operate on synthetic or already-bridged external tables.

#### Mandatory Roadmap Decision After Phase 25

Recommendation A: Continue to Phase 26 — External PKNCA/NONMEM Export
Prototype.

Justification:

- Phase 26 can implement table-only PKNCA/NONMEM export without direct
  OpenModelica batch execution.
- Phase 26 does not require real stochastic execution; it can use bridged
  tables and Phase 24 materialization metadata.
- Dose/event source policy is sufficiently clear: dose/event data must be
  explicit, and outcomes alone are not treated as authoritative dose sources.
- CMT mapping policy is sufficiently clear: user-declared or omitted with
  diagnostics, never invented silently.
- Unit policy is sufficiently clear for a conservative prototype: preserve
  units, require explicit target units for conversion, and diagnose unknown
  units.
- Population metadata propagation is sufficiently clear for selected columns
  plus JSON sidecars.
- Existing `external_exports` infrastructure is sufficient as the file-output
  style for CSV/JSON/manifest artifacts.
- Remaining direct OpenModelica debt is non-blocking for table-only export.

Blocking debt before Phase 26:

- none.

Non-blocking debt:

- direct OpenModelica options/case/batch implementation;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- `.experimentspec` integration.

Recommended next phase: Phase 26 — External PKNCA/NONMEM Export Prototype.

#### Phase 26 Prototype Implementation Note

Phase 26 implemented the conservative table-only prototype in
`core.models_mo.external_pk_exports`.

Implemented contracts:

- `ExternalObservationMapping`;
- `ExternalDoseTableSpec`;
- `ExternalPKNCAExportSpec`;
- `ExternalNONMEMExportSpec`;
- `ExternalPKNCAExportArtifact`;
- `ExternalNONMEMExportArtifact`;
- `ExternalPKExportDiagnostic`;
- `ExternalPKExportError`.

Implemented builders:

- `build_external_pknca_tables(...)` builds PKNCA-compatible concentration and
  dose tables from bridged external long tables plus an explicit dose table.
- `build_external_nonmem_dataset(...)` builds a NONMEM-compatible
  event/observation table from bridged external long tables plus an explicit
  dose table.
- `write_external_pknca_export(...)` writes deterministic CSV/JSON/manifest
  artifacts.
- `write_external_nonmem_export(...)` writes deterministic CSV/JSON/manifest
  artifacts.
- `external_pk_export_paths(...)` exposes deterministic file paths.

The Phase 26 implementation keeps bridged external long tables as the primary
source model. It does not require raw FMU/OpenModelica outcomes, real FMU
execution, real OpenModelica execution, or real stochastic execution.

PKNCA table behavior:

- one explicit observation mapping produces the concentration table;
- `ID`, `TIME`, `CONC`, `VAR`, optional unit columns, and selected metadata
  columns are deterministic;
- the dose table must come from an explicit external dose table unless
  `allow_missing_dose=True`;
- dose rows support `ID`, `TIME`, `DOSE`, optional `RATE`, `DUR`, `ROUTE`,
  `FORMULATION`, unit columns, and selected metadata.

NONMEM table behavior:

- one or more explicit observation mappings produce `EVID=0`, `MDV=0`, `DV`
  rows;
- explicit dose rows produce `EVID` dose rows with `MDV=1` and `AMT`;
- `CMT` is included only when supplied by observation mappings, a dose table
  column, or a fixed dose CMT. The prototype does not invent CMT values;
- `require_cmt=True` rejects missing observation or dose CMT mappings;
- optional `RATE`, `DUR`, `II`, `ADDL`, `SS`, `ROUTE`, `FORMULATION`, unit
  columns, and selected metadata columns are preserved when supplied.

Unit behavior:

- observation units come from explicit `ExternalObservationMapping.unit` or
  the bridged `UNIT` column;
- target units are validated conservatively; broad unit conversion is not
  implemented;
- `missing_unit_policy` controls whether missing/unknown units are allowed,
  emitted as diagnostics, or rejected;
- dose/event unit columns are preserved when supplied;
- units are never inferred from names.

Diagnostics and validation:

- missing required columns, missing observation variables, missing dose tables,
  missing CMT mappings when required, non-finite time/value/dose values, unit
  mismatches, and missing/unknown units under strict policy are reported with
  `ExternalPKExportDiagnostic` and `ExternalPKExportError`;
- diagnostics are serializable and included in file sidecars.

vNext Phase 5 hardening adds:

- `schema_id = pyxcybsim.external_pk_export`, `schema_version = 1.0`, and
  `table_contract = post_simulation_table_only` metadata on table-only
  artifacts;
- explicit metadata flags that no R/PKNCA/NONMEM execution, unit conversion,
  or dose-table-as-solver-input conversion occurred;
- table row-count and column-list metadata for generated PKNCA/NONMEM tables;
- rejection of generated-column and metadata-column collisions before table
  values can be overwritten;
- preservation of an explicitly declared NONMEM observation value column while
  retaining the historical direct-builder default `DV`;
- `.experimentspec` export artifact collision checks and ambiguous dose table
  alias rejection.

File artifacts:

- PKNCA: `pknca_concentration.csv`, `pknca_dose.csv`,
  `external_pk_export_metadata.json`, `external_pk_export_diagnostics.json`,
  and `external_pk_export_manifest.json`;
- NONMEM: `nonmem_events.csv`, `external_pk_export_metadata.json`,
  `external_pk_export_diagnostics.json`, and
  `external_pk_export_manifest.json`.

Still deferred:

- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- BLQ/noisy observation modeling;
- automatic dose/event inference from simulation outcomes;
- direct OpenModelica batch execution;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel execution;
- real stochastic simulation execution;
- `.experimentspec` integration.

#### Mandatory Roadmap Decision After Phase 26

Recommendation A: Continue to Phase 27 — External .experimentspec Integration
Design.

Justification:

- Phase 26 table-only exports are complete enough for Phase 27 design because
  they provide stable external contracts for PKNCA and NONMEM-facing tables,
  explicit observation mappings, explicit dose/event sources, unit policies,
  metadata propagation, diagnostics, and deterministic artifacts.
- `.experimentspec` integration design can now target stable external
  contracts without requiring direct OpenModelica batch execution.
- Remaining direct OpenModelica batch/input/parallel debt is non-blocking for
  Phase 27 because Phase 27 is declarative integration design, not direct OM
  execution implementation.
- The export prototype has focused fake-table tests for table generation,
  validation, metadata propagation, CMT policy, unit policy, and artifact
  writing.
- Dose/event source policy is explicit: dose rows come from explicit external
  dose tables or future explicit metadata/spec sources, not from simulation
  outcomes alone.
- CMT policy is explicit: user-declared, dose-table supplied, fixed in the dose
  spec, or rejected when required.
- Unit policy is explicit and conservative: preserve units, diagnose or reject
  missing units when requested, and do not convert broadly.

Blocking debt before Phase 27:

- none.

Non-blocking debt:

- direct OpenModelica safe option prototype;
- direct OpenModelica case wrapper;
- sequential direct OpenModelica batch runner;
- result-file collision policy;
- timeout policy;
- direct OpenModelica input trajectories;
- direct OpenModelica parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- external export hardening beyond the fake-tested table-only prototype.

Recommended next phase: Phase 27 — External .experimentspec Integration Design.

#### Phase 27 External .experimentspec Cross-Reference

Phase 27 designed future external `.experimentspec` binding in
`doc/pyxcybsim_external_experimentspec_integration_design.md`.

For PKNCA/NONMEM exports, the relevant Phase 27 decision is that declarative
external specs should bind to `ExternalPKNCAExportSpec` and
`ExternalNONMEMExportSpec` through explicit observation mappings, explicit
dose/event sources, explicit unit policy, and explicit CMT mapping for NONMEM
when CMT is required.

The external `.experimentspec` design does not route table-only exports through
internal `core.scenarios.datasets`, does not execute R/PKNCA or NONMEM, and
does not generate NONMEM control streams. Phase 28 should validate export
declarations statically and lower them only to inert external export
descriptors.

#### External Layer vNext Phase 8 - Optional R/PKNCA Execution Bridge Design

Phase 8 designs a future optional R/PKNCA execution bridge over the existing
external table-only PKNCA export artifacts. It does not implement a runner,
does not call R, does not call PKNCA, does not modify the export table
builders, and does not change NONMEM behavior.

##### Current Table-Only Contract

The current external PKNCA export contract is already explicit enough to be
the future bridge input:

- `ExternalPKNCAExportArtifact.concentration_table`;
- `ExternalPKNCAExportArtifact.dose_table`;
- `ExternalPKNCAExportArtifact.metadata`;
- `ExternalPKNCAExportArtifact.diagnostics`;
- `ExternalPKNCAExportArtifact.provenance`;
- optional `ExternalExportManifest` from `write_external_pknca_export(...)`.

The deterministic written files are:

- `pknca_concentration.csv`;
- `pknca_dose.csv`;
- `external_pk_export_metadata.json`;
- `external_pk_export_diagnostics.json`;
- `external_pk_export_manifest.json`.

The bridge must treat these artifacts as post-simulation tables. They are not
solver inputs, not dose-event runtime declarations, not internal scenario
objects, and not proof that R/PKNCA has been executed.

The current metadata flags remain authoritative for table-only artifacts:

```text
schema_id = pyxcybsim.external_pk_export
schema_version = 1.0
table_contract = post_simulation_table_only
external_tool_execution = False
r_execution_performed = False
nonmem_execution_performed = False
dose_tables_used_as_solver_inputs = False
```

A future R/PKNCA result artifact may record `r_execution_performed = True`,
but it must not mutate the input export artifact metadata. It should instead
create a separate execution-result metadata sidecar that references the input
manifest and input table checksums.

##### Future Bridge Placement

The future bridge should be explicit and optional. The recommended Phase 9
prototype shape is a small external PK execution bridge that consumes
`ExternalPKNCAExportArtifact` or the same deterministic files written by
`write_external_pknca_export(...)`.

The bridge should remain outside simulation orchestration:

```text
ExternalSimulationOutcome
  -> external_dataset_bridge
  -> ExternalPKNCAExportArtifact
  -> optional ExternalPKNCAExecutionSpec
  -> optional R/PKNCA runner
  -> ExternalPKNCAExecutionResult
```

It must not feed dose tables back into FMU, OpenModelica, input compilation,
internal scenarios, or metrics execution.

Implementation placement for Phase 9 should be conservative:

- descriptor/result/failure artifacts may live in a small external-layer
  module that depends only on table artifacts and runner injection;
- real PKNCA calls should delegate to the existing `core.models_r.pknca_wrapper`
  contract instead of duplicating PKNCA formulas or R-side result parsing;
- `core.models_mo.external_pk_exports` should remain table-only unless a very
  narrow adapter is needed;
- `core.models_r` remains the R/PKNCA runtime owner.

##### Runtime Boundary Decision

Two runtime boundaries are possible:

1. `rpy2` through `core.models_r.pknca_wrapper.PKNCAClient`.
2. `Rscript` subprocess execution through a clean system-R environment.

Phase 9 should prefer `rpy2` for the first real optional backend because the
existing `PKNCAClient`, `NCARequest`, `NCAResult`, `UnitsSpec`,
`IntervalSpec`, `PKNCAOptionsSpec`, and raw-result helper utilities already
encode the current PyxCybSim PKNCA contract. This avoids reimplementing R
formula construction and output normalization in a second path.

`Rscript` should remain a designed alternative for a later hardening phase,
especially when process isolation is more important than minimal integration.
The clean R detection utilities in `core.models_r.utils_r_system` and
`tools/agent/preflight_runtime.py` remain relevant for environment discovery,
diagnostics, and future subprocess execution design.

The Phase 9 prototype should still be fake-first. Real R/PKNCA execution must
be optional, guarded by preflight, and skipped with structured diagnostics when
R, rpy2, or the R package `PKNCA` is unavailable.

##### Proposed Future Artifacts

Phase 9 may introduce minimal explicit artifacts such as:

- `ExternalPKNCARuntimeSpec`
  - backend: `fake` or `rpy2`;
  - require_pknca: bool;
  - require_rpy2: bool;
  - prefer_system_r: bool;
  - timeout_seconds for future subprocess designs only;
  - package/version policy metadata.
- `ExternalPKNCAExecutionSpec`
  - input `ExternalPKNCAExportArtifact` or input artifact path;
  - concentration/dose table column mapping to `PKNCAClient.request_from_tables`;
  - group columns and analyte columns;
  - interval specs or interval preset reference;
  - units policy;
  - BLQ/BLOQ policy if explicitly supplied;
  - output artifact root and overwrite policy;
  - provenance.
- `ExternalPKNCAExecutionDiagnostic`
  - severity, code, message;
  - stage: preflight, input_validation, request_build, r_runtime,
    pknca_result, artifact_write;
  - table, column, row, ID/case_id when available;
  - exception type/message and runtime provenance.
- `ExternalPKNCAFailedExecution`
  - input artifact identity;
  - exception type/message;
  - diagnostics;
  - partial artifact paths if any.
- `ExternalPKNCAExecutionResult`
  - raw PKNCA result table;
  - optional normalized/wide metrics table from `pick_pknca_metrics(...)`;
  - intervals table when available;
  - diagnostics;
  - metadata;
  - provenance;
  - manifest.

Successful PKNCA execution should produce new artifacts such as:

- `pknca_raw_results.csv`;
- optional `pknca_metrics_wide.csv`;
- `external_pknca_execution_metadata.json`;
- `external_pknca_execution_diagnostics.json`;
- `external_pknca_execution_manifest.json`.

These files should reference, not overwrite, the table-only export manifest.

##### Input Validation Policy

Before any real PKNCA call, the bridge must validate:

- the input table metadata has `schema_id = pyxcybsim.external_pk_export`;
- the input table metadata has `kind = pknca`;
- the input table metadata has `table_contract = post_simulation_table_only`;
- concentration and dose tables exist either in memory or at manifest paths;
- concentration table columns include `ID`, `TIME`, `CONC`, and any requested
  grouping/analyte columns;
- dose table columns include `ID`, `TIME`, and `DOSE` or the mapped dose
  value column when dose-dependent calculations are requested;
- time, concentration, dose, rate, and duration values are finite where
  required;
- units are explicit enough for the requested PKNCA call;
- multiple analytes or grouping columns are explicitly represented in the
  formula/group-column policy;
- interval specifications are explicit and serializable;
- missing dose tables are allowed only for declared concentration-only runs.

The bridge must never infer route-dependent pharmacokinetic interpretation from
column names alone. For example, the interpretation of `cl.obs` and `vz.obs`
as true CL/Vz versus apparent CL/F/Vz/F remains a caller-facing route
assumption and must be preserved in metadata.

##### Unit Policy

The Phase 9 prototype should preserve the conservative external export unit
policy:

- no broad implicit unit conversion;
- concentration units from `CONC_UNIT` or explicit execution spec;
- time units from `TIME_UNIT` or explicit execution spec;
- dose/amount units from `DOSE_UNIT`/`AMT_UNIT` or explicit execution spec;
- contradictions between explicit execution units and export table units are
  errors;
- missing units are errors unless the execution spec explicitly allows a
  no-units run.

If `UnitsSpec` is passed to `PKNCAClient`, it must be recorded in execution
metadata. If no units are passed, the reason must be explicit.

##### Diagnostics, Partial Output, And Skip Policy

The future bridge should distinguish:

- skipped because R/rpy2/PKNCA is unavailable;
- invalid input table contract;
- invalid unit policy;
- invalid interval policy;
- PKNCA request construction failure;
- R runtime failure;
- PKNCA returned excluded rows;
- output artifact write failure.

Missing R/PKNCA should not be reported as a project-code failure in sandbox
validation. It should produce a skipped/diagnostic result for optional runtime
paths and leave fake-first tests as the mandatory validation authority.

Partial outputs are allowed only when they are explicitly represented:

- input tables may remain valid even if execution fails;
- raw PKNCA results may exist without a normalized metrics table;
- diagnostics and metadata sidecars should still be written when the output
  root was created successfully;
- failed executions must not be disguised as successful metric tables.

##### Phase 9 Prototype Scope

Phase 9 implements the accepted minimal subset:

- explicit execution descriptor/result/failure artifacts;
- fake-first runner injection that returns deterministic raw/wide metric
  tables without R;
- input validation against existing table-only PKNCA artifacts;
- artifact writing for execution results, diagnostics, metadata, and manifest;
- optional guarded `rpy2` execution through `PKNCAClient` only after preflight;
- no Rscript backend unless explicitly approved during implementation;
- focused sandbox tests that do not require R;
- optional marked R/PKNCA tests only when the runtime is available.

The implemented module is `core.models_mo.external_pknca_execution`. It adds:

- `ExternalPKNCARuntimeSpec`;
- `ExternalPKNCAExecutionSpec`;
- `ExternalPKNCAExecutionDiagnostic`;
- `ExternalPKNCAExecutionRequest`;
- `ExternalPKNCAExecutionResult`;
- `ExternalPKNCAFailedExecution`;
- `prepare_external_pknca_execution_request(...)`;
- `run_external_pknca_execution(...)`;
- `fake_external_pknca_runner(...)`;
- `write_external_pknca_execution(...)`;
- `external_pknca_execution_paths(...)`.

The successful execution artifact files are:

- `pknca_raw_results.csv`;
- optional `pknca_metrics_wide.csv`;
- `external_pknca_execution_metadata.json`;
- `external_pknca_execution_diagnostics.json`;
- `external_pknca_execution_manifest.json`.

The failed/skipped execution artifact family writes diagnostics, metadata, and
manifest sidecars without pretending that raw PKNCA results exist. The
mandatory sandbox path remains fake-first and does not call R, PKNCA, NONMEM,
FMU, or OpenModelica.

Still deferred after Phase 9 unless explicitly approved:

- Rscript subprocess execution;
- broad unit conversion;
- BLQ/BLOQ execution policy beyond explicit pass-through;
- NONMEM control streams, execution, and result parsing;
- `.experimentspec` syntax for executable PKNCA;
- automatic metrics-layer integration;
- routing PKNCA results back into simulation or internal scenario execution.

#### 17. Phase 10 NONMEM Workflow Design

Phase 10 defines the optional NONMEM workflow around existing table-only
`ExternalNONMEMExportArtifact` values. It is design-only: no runtime code,
control-stream writer, parser, subprocess dispatch, or executable discovery is
implemented in this phase.

##### NONMEM Input Contract

The future bridge must consume only one of these explicit inputs:

- an in-memory `ExternalNONMEMExportArtifact`; or
- a written table-only export directory containing `nonmem_events.csv`,
  `external_pk_export_metadata.json`, `external_pk_export_diagnostics.json`,
  and `external_pk_export_manifest.json`.

The input metadata must keep:

- `schema_id = pyxcybsim.external_pk_export`;
- `schema_version = 1.0`;
- `kind = nonmem`;
- `table_contract = post_simulation_table_only`;
- `table_only = True`;
- `unit_conversion_performed = False`.

The future execution bridge must reject PKNCA artifacts, generic CSV files,
or NONMEM tables without export metadata unless a later phase designs an
explicit import contract. It must not reinterpret `nonmem_events.csv` as a
solver input table, mutate export metadata to claim execution, or infer route,
compartment, BLQ/BLOQ, or unit semantics beyond the recorded export mapping.

##### Proposed Phase 11 Artifacts

The smallest accepted Phase 11 prototype should introduce a separate
artifact family, tentatively:

- `ExternalNONMEMRuntimeSpec`
  - backend: initially `fake`;
  - executable name/path fields reserved for later optional real execution;
  - allow-real-execution flag defaulting to false;
  - timeout, working-directory, and environment policy fields recorded as data
    only in the fake-first prototype.
- `ExternalNONMEMExecutionSpec`
  - input artifact identity or manifest path;
  - control-stream policy and optional caller-supplied template identity;
  - model/run name;
  - output root and overwrite policy;
  - required output tables or fixture names;
  - provenance.
- `ExternalNONMEMExecutionRequest`
  - normalized input artifact reference;
  - prepared control-stream artifact reference when present;
  - data-only argument vector for a future real execution path;
  - working-directory and expected-output metadata.
- `ExternalNONMEMExecutionDiagnostic`
  - severity, code, message, stage;
  - table/column/row context, ID/case/analyte context when available;
  - executable/preflight/result-file context for future real paths.
- `ExternalNONMEMExecutionResult`
  - parsed raw output tables from fixtures or fake runner output;
  - optional normalized parameter/objective/diagnostic tables;
  - metadata, diagnostics, provenance, and manifest.
- `ExternalNONMEMFailedExecution`
  - skipped/failed status, diagnostics, partial artifact paths, and input
    artifact identity.

Successful future artifact names should be deterministic and separate from the
input export:

- `nonmem_control_stream.ctl` only when Phase 11 explicitly designs/writes it;
- `nonmem_raw_results.csv` or fixture-backed raw table names;
- optional `nonmem_estimates.csv`;
- optional `nonmem_objective_history.csv`;
- `external_nonmem_execution_metadata.json`;
- `external_nonmem_execution_diagnostics.json`;
- `external_nonmem_execution_manifest.json`.

Failed or skipped executions should write metadata, diagnostics, and manifest
sidecars when possible, but no raw/estimate tables unless they actually exist
and are flagged as partial artifacts.

##### Control-Stream Ownership

Control-stream generation remains deferred to Phase 11. The first prototype
may choose either a deterministic minimal writer or a caller-owned template
copy path, but it must make ownership explicit:

- generated control streams are PyxCybSim artifacts under the execution output
  root, never hidden temporary source;
- caller-supplied templates remain caller-owned and should be copied or
  referenced with checksum/provenance;
- model assumptions, `$INPUT` columns, `$DATA` path, `$ERROR`, `$ESTIMATION`,
  and any `$TABLE` requests must be inspectable before execution;
- no control stream may silently introduce unit conversion, dosing semantics,
  route interpretation, BLQ/BLOQ policy, or compartment mapping beyond the
  execution spec and input export metadata.

Phase 10 intentionally does not choose a production control-stream grammar.
Phase 11 should implement only enough deterministic fixture/fake behavior to
test artifact ownership and diagnostics.

##### Environment, Licensing, And Preflight Policy

Real NONMEM execution is license- and installation-dependent. The ordinary
sandbox path must not invoke NONMEM, vendor wrappers, license servers, R,
OpenModelica, FMUs, shell scripts, or remote services.

Before any later real execution path, a preflight must classify:

- executable discovery failure;
- version/provenance discovery failure;
- license unavailable or license checkout failure;
- unsupported platform or shell/runtime wrapper;
- working-directory creation or cleanup failure;
- timeout policy unsupported;
- missing expected output files after execution.

Missing NONMEM must be an optional-runtime skip/diagnostic, not a project-code
failure. Real execution should remain outside ordinary sandbox validation and
must be guarded by an explicit `allow_real_execution=True`-style flag.

##### Command-Construction Safety

Phase 10 authorizes no command execution. Phase 11 may prepare only data
structures that can later become shell-free process invocations:

- no `subprocess` call in Phase 10;
- no `os.system`, `shell=True`, `Start-Process`, `Invoke-Expression`, command
  string concatenation, or PowerShell script generation;
- future real execution must use an explicit argument vector and a resolved
  executable path;
- paths must be absolute or execution-root-relative after validation;
- output roots must be caller-provided or explicitly created under a controlled
  artifact directory;
- overwrite behavior must be explicit.

##### Fixture-First Result Parsing

Result/listing parsing should be designed and tested before real NONMEM
execution. Phase 11 should begin with small fixture files that represent:

- successful parameter/estimate output;
- objective-function or run-summary output;
- warnings and recoverable diagnostics;
- failed minimization or missing table files;
- malformed or unsupported listing/table structures.

Parser helpers should return structured tables and diagnostics. They must not
make scientific interpretations that belong to a NONMEM model, control stream,
or caller-supplied analysis plan. Any normalized output table should preserve
source file names, parser version, column names, row counts, and unsupported
field diagnostics.

##### Phase 11 Acceptance Criteria

The recommended Phase 11 prototype is acceptable if it:

- validates table-only `ExternalNONMEMExportArtifact` inputs and rejects the
  wrong artifact family;
- prepares fake-first execution requests without resolving or executing a real
  NONMEM binary;
- writes deterministic result/failure metadata, diagnostics, and manifest
  artifacts;
- includes fixture-first parser helpers for at least one success fixture and
  one failure/diagnostic fixture;
- proves that no ordinary sandbox test imports optional runtime packages or
  dispatches shell/process commands;
- preserves the input export manifest or table fingerprints in execution
  metadata;
- leaves `.experimentspec` executable NONMEM syntax, real execution, licensing
  preflight implementation, and production control-stream generation deferred.

##### Phase 11 Prototype Result

Phase 11 implements the accepted fake-first subset in:

```text
core/models_mo/external_nonmem_execution.py
tests/test_external_nonmem_execution.py
tests/fixtures/nonmem_success_table.csv
tests/fixtures/nonmem_failure_listing.txt
```

The prototype adds:

- `ExternalNONMEMRuntimeSpec`;
- `ExternalNONMEMExecutionSpec`;
- `ExternalNONMEMExecutionDiagnostic`;
- `ExternalNONMEMExecutionRequest`;
- `ExternalNONMEMExecutionResult`;
- `ExternalNONMEMFailedExecution`;
- `load_external_nonmem_export_artifact(...)`;
- `prepare_external_nonmem_execution_request(...)`;
- `run_external_nonmem_execution(...)`;
- `fake_external_nonmem_runner(...)`;
- `parse_nonmem_results_fixture(...)`;
- `parse_nonmem_listing_diagnostics(...)`;
- `write_external_nonmem_execution(...)`;
- `external_nonmem_execution_paths(...)`.

The successful fake-first execution artifact files are:

- `nonmem_raw_results.csv`;
- `external_nonmem_execution_metadata.json`;
- `external_nonmem_execution_diagnostics.json`;
- `external_nonmem_execution_manifest.json`.

The failed/skipped execution artifact family writes diagnostics, metadata, and
manifest sidecars without pretending that raw NONMEM results exist. The
mandatory sandbox path remains fake-first and does not call R, PKNCA, NONMEM,
FMU, OpenModelica, shell/process APIs, license servers, or external services.

Still deferred after Phase 11 unless explicitly approved:

- real NONMEM execution;
- executable discovery and licensing preflight;
- production control-stream generation;
- live-run listing/result parsing;
- executable NONMEM `.experimentspec` syntax;
- Direct OM real process-isolated parallel execution;
- CybSim/OpenModelica model knowledge and broad declarative expansion.

##### Phase 11R Optional Real R/PKNCA Smoke Result

Phase 11R adds optional real-runtime evidence for the existing Phase 9
`PKNCAClient` backend without changing the fake-first bridge contract:

```text
tests/test_external_pknca_execution_real_smoke.py
```

The smoke test is marked `r`, remains outside ordinary sandbox validation,
builds its input with `build_external_pknca_tables(...)` and
`write_external_pknca_export(...)`, and calls:

```text
run_external_pknca_execution(
    artifact,
    ExternalPKNCAExecutionSpec(
        runtime=ExternalPKNCARuntimeSpec(
            backend="pknca_client",
            allow_real_execution=True,
            auto_install=False,
        )
    ),
)
```

The smoke is gated by canonical R/rpy2/PKNCA preflight and also skips directly
inside the test when optional runtime support is unavailable. When available,
it proves that successful real execution remains a separate
`ExternalPKNCAExecutionResult` artifact with:

- `execution_backend = "pknca_client"`;
- `external_tool_execution = true`;
- `r_execution_performed = true`;
- `fake_execution_performed = false`;
- `nonmem_execution_performed = false`;
- `input_artifact_mutated = false`;
- preserved input manifest references and table checksums;
- deterministic execution metadata, diagnostics, raw-result, and manifest
  files.

Phase 11R does not add Rscript execution, automatic package installation,
mandatory R/PKNCA validation, automatic metrics-layer integration, executable
PKNCA `.experimentspec` syntax, broad unit conversion, BLQ/BLOQ policy, or any
NONMEM behavior.

##### Roadmap Decision After Phase 14

Recommendation: continue to External Layer vNext Phase 15 - External
`.experimentspec` Expansion Prototype.

Justification:

- Phase 11 keeps NONMEM separate from the Phase 9 R/PKNCA bridge, and Phase
  11R keeps the optional real PKNCA smoke separate from NONMEM artifacts;
- `ExternalNONMEMExportArtifact` and `nonmem_events.csv` remain table-only
  export inputs, not executable runs or solver inputs;
- execution-result and failed-execution artifacts are separate and reference
  the input export manifest or table fingerprints;
- control-stream ownership remains provenance metadata only, with production
  generation deferred;
- fixture-first parsing exists for representative result/listing fixtures, but
  live-run parsing remains deferred;
- Phase 11O separately hardens Direct OM with optional real process-isolated
  parallel execution;
- Phase 12 separately designs the inert CybSim/OpenModelica model knowledge
  layer around read-only `CybSim/` source evidence;
- Phase 13 implements the fixture-first model knowledge prototype while keeping
  model knowledge separate from PKNCA/NONMEM workflow artifacts;
- Phase 14 designs broader external `.experimentspec` exposure while keeping
  PKNCA/NONMEM declarations table-only and separate from executable workflow
  artifacts;
- the next roadmap item is the fake-first external `.experimentspec`
  expansion prototype, not NONMEM real execution and not broader PKNCA
  integration.

Blocking debt before Phase 15: none, provided Phase 15 keeps model knowledge
and `.experimentspec` expansion separate from PKNCA/NONMEM workflow artifacts.

Expanded remaining-roadmap note:

- Phase 11O hardens real Direct OM process-isolated parallel execution as an
  explicit opt-in path, outside the PKNCA/NONMEM contracts;
- Phase 13 adds CybSim/OpenModelica model knowledge and capability descriptors
  before Phase 14/15 expose broader `.experimentspec` syntax;
- automatic generated-wrapper binding remains future-ready only and must not
  be merged into PKNCA/NONMEM workflow artifacts.


## Source 24: PyxCybSim External Population and Ensemble Design

- Original path before consolidation: `doc/pyxcybsim_external_population_ensemble_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_population_ensemble_design.md`

### PyxCybSim External Population and Ensemble Design

Phase 16 design note for the CybSim/OpenModelica/FMU external model roadmap.

#### Decision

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

#### Scope of the Population/Ensemble Layer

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

#### Boundary With `external_study`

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

#### Proposed Contracts

The exact class names may change in Phase 17, but the concepts should remain
small, immutable, import-safe, and pure.

##### `ExternalPopulationSpec`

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

##### `ExternalSubjectSpec`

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

##### `ExternalCovariateSpec`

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

##### `ExternalRandomVariableSpec`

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

##### `ExternalEnsembleSpec`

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

##### `ExternalPopulationBuildPolicy`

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

##### `ExternalPopulationBuildError`

Raised by pure builders when a population or ensemble declaration cannot be
materialized.

Examples:

- duplicate subject/member/case identifiers;
- missing required covariate values;
- unsupported random-variable source;
- missing base FMU path when no case-level path is supplied;
- invalid replicate count;
- conflicting target overrides.

#### Merge and Precedence Rules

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

#### Reproducibility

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

#### Subjects, Replicates, Members, and Perturbations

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

#### Avoiding Hidden Behavior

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

#### Phase 17 Prototype Shape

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

#### Phase 17 Implemented Prototype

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

#### Open Questions for Phase 17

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

#### Non-Goals Preserved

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


## Source 25: PyxCybSim External Stochastic Population Design

- Original path before consolidation: `doc/pyxcybsim_external_stochastic_population_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_stochastic_population_design.md`

### PyxCybSim External Stochastic Population Design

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

#### 1. Current External-Layer Baseline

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

#### 2. Design Goals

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

#### 3. Non-Goals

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

#### 4. Population Abstraction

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

#### 5. Random Variable Design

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

#### 6. Deterministic Covariates and Parameter Rules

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

#### 7. Reproducibility Policy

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

#### 8. Materialization Pipeline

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

#### 9. Relationship With Existing External Batch/Study Abstractions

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

#### 10. Backend-Specific Mapping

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

#### 11. Failure Handling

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

#### 12. Dataset, Metrics, and Export Compatibility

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

#### 13. Relationship With Future PKNCA/NONMEM Export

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

#### 14. Relationship With Future `.experimentspec` Integration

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

#### 15. Phase 24 Prototype Scope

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

#### 16. Mandatory Roadmap Decision After Phase 23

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

#### Phase 24 Prototype Implementation Note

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

#### Mandatory Roadmap Decision After Phase 24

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

#### Phase 25 Export Design Cross-Reference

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

#### Phase 27 External .experimentspec Cross-Reference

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

#### External Layer vNext Phase 6 Real Stochastic Execution Design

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

##### Future execution descriptors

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

##### Backend lowering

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

##### Deterministic ordering and seeds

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

##### Partial failures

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

##### Aggregation through datasets, exports, and metrics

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

##### Deferred behavior after Phase 6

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

#### External Layer vNext Phase 7 Real Stochastic Execution Prototype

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


## Source 26: PyxCybSim External Time-Series Analysis Design

- Original path before consolidation: `doc/pyxcybsim_external_timeseries_analysis_design.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_timeseries_analysis_design.md`

### PyxCybSim External Time-Series Analysis Design

Phase 21 design note for the CybSim/OpenModelica/FMU external model roadmap.

#### Decision

PyxCybSim should add a future external time-series analysis layer that consumes
only validated external dataset bridge artifacts or equivalent bridged tables.
The layer should live under `core.models_mo`, likely in a future module such as
`core/models_mo/external_timeseries_analysis.py`.

Accepted flow:

```text
ExternalSimulationOutcome / ExternalBatchResult
  -> external_dataset_bridge
  -> ExternalBridgedDatasetArtifact or bridged long/wide DataFrame
  -> external time-series analysis / metrics
  -> ExternalMetricArtifact
```

Forbidden flow:

```text
ExternalSimulationOutcome -> metrics directly
ExternalBatchResult -> metrics directly
ExternalSimulationOutcome -> SimResult
ExternalBatchResult -> RunOutcome
ExternalFailedCase -> core.scenarios.FailedCase
ExternalStudyDefinition -> StudyPlan
```

The analysis layer is a table analysis layer, not a scenario or execution
adapter. It must not imply that the external model was run by `core.scenarios`.

#### Boundary With Existing External Tables

`core.models_mo.external_datasets` remains a permissive extraction layer for
external outcomes. `core.models_mo.external_dataset_bridge` is the semantic
binding layer that maps external variables, time, identity, units, metadata,
and failures to PyxCybSim-compatible time-series tables.

The future analysis layer should start after the bridge:

- it may consume an `ExternalBridgedDatasetArtifact`;
- it may consume a bridged long DataFrame;
- it may consume a bridged wide DataFrame if enough unit and variable mapping
  metadata is supplied;
- it must not consume raw backend objects, raw FMPy/PyFMI/OMPython objects, or
  internal scenario result objects.

The preferred input is `ExternalBridgedDatasetArtifact` because it can carry
long and wide tables, failure diagnostics, bridge metadata, and provenance
together. A bare long DataFrame should be accepted only when it contains the
required bridge columns. A bare wide DataFrame should be normalized internally
to the same long-table view before metric calculation, using explicit variable
and unit declarations.

#### Proposed Contracts

Names can be refined in implementation, but these concepts should remain small
and explicit.

##### `ExternalTimeSeriesAnalysisSpec`

Defines one analysis run over a bridged table or artifact.

Suggested fields:

- `metrics`: tuple of `ExternalMetricSpec`;
- `variables`: optional tuple of `ExternalMetricVariableSpec`;
- `case_columns`: default `("CASE_IDX", "ID")`;
- `time_column`: default `"TIME"`;
- `var_column`: default `"VAR"` for long inputs;
- `value_column`: default `"VALUE"` for long inputs;
- `unit_column`: default `"UNIT"`;
- `metadata_columns`: explicit metadata columns to propagate;
- `group_by`: optional grouping columns for grouped summaries;
- `time_policy`: missing, non-finite, monotonic, repeated-time, and interpolation
  policy;
- `missing_data_policy`: error, drop, or diagnostic;
- `unit_policy`: require, preserve, or explicit conversion policy;
- `diagnostic_policy`: whether per-case invalid results become diagnostic rows
  or errors;
- `provenance`: analysis-level provenance.

##### `ExternalMetricSpec`

Defines one metric calculation.

Suggested fields:

- `name`: stable metric name such as `max_value` or `auc_trapezoidal`;
- `variables`: tuple of target variable names from the bridged table;
- `parameters`: explicit mapping for metric-specific parameters, such as
  thresholds or windows;
- `time_window`: optional inclusive/exclusive time range;
- `per_case`: default true;
- `group_by`: optional override of the analysis-level grouping columns;
- `required`: whether missing data is an error;
- `unit_policy`: expected unit behavior for this metric;
- `repeated_time_policy`: reject, allow, or metric-specific handling;
- `missing_data_policy`: error, drop, or diagnostic.

Metric specifications should refer to target variable names after the dataset
bridge, not raw external FMU/OpenModelica variable names.

##### `ExternalMetricVariableSpec`

Defines how a bridged variable may be used by metrics.

Suggested fields:

- `target_name`: variable name in `VAR` or a wide-table column;
- `role`: caller-declared role such as `observable`, `state_like`, `signal`,
  `controller_output`, `sensor`, `physiology`, or `unknown`;
- `required_unit`: optional unit required before analysis;
- `threshold_unit`: optional unit for threshold metrics;
- `required`: whether absence is a specification error;
- `label`: optional human label;
- `description`: optional description;
- `metadata`: additional variable-level provenance.

The analysis layer should never infer a metric variable's scientific meaning
from a name alone.

##### `ExternalMetricResult`

Represents one metric result row before or after DataFrame conversion.

Suggested fields:

- `case_idx`;
- `identity`;
- `metric`;
- `var`;
- `value`;
- `unit`;
- `status`;
- `message`;
- `metadata`;
- `provenance`.

Implementations may store results directly in a DataFrame, but the conceptual
contract should remain explicit.

##### `ExternalMetricArtifact`

Represents a complete analysis output.

Suggested fields:

- `results`: metric result DataFrame;
- `diagnostics`: tuple or DataFrame of `ExternalMetricDiagnostic`;
- `source`: source artifact or table provenance;
- `spec`: analysis spec used to produce the artifact;
- `metadata`: analysis metadata;
- `provenance`: source and analysis provenance.

##### `ExternalMetricDiagnostic`

Structured diagnostic data for invalid cases, missing variables, incomplete
series, unit failures, and bridge failure propagation.

Suggested fields:

- `severity`;
- `metric`;
- `var`;
- `case_idx`;
- `identity`;
- `message`;
- `source_column`;
- `source_row`;
- `exception_type`, if applicable;
- `provenance`.

##### `ExternalMetricError`

Raised for invalid analysis specifications or tables that cannot be interpreted
safely. Per-case invalid metric calculations may instead become diagnostic
result rows when the spec explicitly allows that behavior.

#### Input Artifact Policy

Allowed inputs:

- `ExternalBridgedDatasetArtifact`;
- bridged long DataFrame with at least `CASE_IDX`, `ID`, `TIME`, `VAR`,
  `VALUE`, and `UNIT`;
- bridged wide DataFrame with `CASE_IDX`, `ID`, `TIME`, target-variable
  columns, and either deterministic unit columns or explicit unit specs.

Disallowed inputs:

- `ExternalSimulationOutcome` directly;
- `ExternalBatchResult` directly;
- `core.scenarios.RunOutcome`;
- `core.scenarios.ResultCase`;
- `core.scenarios.SimResult`;
- `StudyPlan`;
- `.experimentspec` execution outputs.

When a caller has external outcomes or batch results, they must first call the
dataset bridge. This preserves explicit variable, unit, time, identity, and
failure policies before analysis.

#### Table Semantics

The canonical internal analysis view should be long-form:

```text
CASE_IDX
ID
TIME
VAR
VALUE
UNIT
LABEL
ROLE
DESCRIPTION
<explicit metadata columns>
```

Wide input can be convenient for numerical implementation, but it should be
normalized to the same conceptual long view before metric validation. Wide
unit columns such as `<VAR>_UNIT` may be used as input evidence, but missing or
heterogeneous units must be diagnosed according to the metric specification.

`CASE_IDX` and `ID` identify the external case. They do not become internal
scenario case identifiers. `VAR` is the bridged target variable name. `VALUE`
must be numeric for numerical metrics. Metadata columns are propagated only
when explicitly requested.

#### Unit Policy

The analysis layer should respect units already normalized by the dataset
bridge.

General rules:

- do not silently drop units;
- do not infer missing units;
- reject mixed units for the same variable within a metric group unless the
  analysis spec explicitly requests a safe conversion;
- require compatible units for threshold metrics;
- preserve result units where meaningful;
- produce diagnostics when a unit is absent, incompatible, or insufficient to
  form a meaningful result unit.

Expected result units:

| Metric type | Result unit policy |
|---|---|
| `final_value`, `min_value`, `max_value`, `mean_over_time`, `time_weighted_mean`, `range` | variable unit |
| `time_of_max`, `time_of_min` | time unit |
| `auc_trapezoidal` | variable unit times time unit |
| `duration_above_threshold`, `duration_below_threshold` | time unit |
| dimensionless metrics | explicit dimensionless marker |

The current bridge table does not require a `TIME_UNIT` column. A future
metrics prototype should therefore include an explicit `time_unit` field in
`ExternalTimeSeriesAnalysisSpec` or require a bridge artifact metadata entry
before computing unit-bearing time metrics such as AUC and duration.

#### Time Policy

Metric calculation should require finite time values and a per-case,
per-variable non-decreasing time vector.

Default policy for a future prototype:

- no hidden interpolation;
- no hidden resampling;
- no smoothing;
- reject non-finite `TIME`;
- reject non-monotone `TIME`;
- require an explicit repeated-time policy.

Repeated times may appear in FMI/OpenModelica outputs around events. The metric
layer should not erase that distinction silently. A future spec should support
policies such as:

- `reject`: repeated times are invalid for the metric;
- `allow`: repeated times are passed to metrics that explicitly support them;
- `last`: collapse repeated times by taking the last value at a time point;
- `first`: collapse repeated times by taking the first value at a time point.

Interpolation, event-aware calculations, and resampling should remain later
extensions.

#### Missing Data Policy

The analysis layer should distinguish invalid specifications from per-case
metric failures.

Examples of specification errors:

- requested metric name is unknown;
- metric references a variable that is absent from the bridge spec;
- duplicate metric output names collide;
- threshold metric lacks threshold units when units are required;
- required table columns are missing.

Examples of per-case metric diagnostics:

- variable is present globally but missing for one case;
- a case has fewer samples than required;
- a trajectory contains missing or non-finite `VALUE`;
- time vector for one case/variable violates the metric's repeated-time policy;
- bridge failure diagnostics exist for a case.

Recommended policies:

- `error`: raise `ExternalMetricError`;
- `diagnostic`: emit a result row with `STATUS="error"` or
  `STATUS="warning"`;
- `drop`: ignore missing values only when the metric spec explicitly allows it.

#### Result Table and Diagnostics

The canonical metric result table should be easy to inspect:

```text
CASE_IDX
ID
METRIC
VAR
VALUE
UNIT
STATUS
MESSAGE
<explicit metadata/grouping columns>
```

Optional implementation columns:

- `N_POINTS`;
- `TIME_START`;
- `TIME_STOP`;
- `GROUP`;
- `PARAMS`;
- `SOURCE_TABLE`;
- `SOURCE_FAILURE`.

`STATUS` should distinguish at least `ok`, `warning`, and `error`. Diagnostics
should not be hidden only in exceptions; invalid per-case results can be useful
as table rows when the analysis spec allows diagnostic output.

Grouped metrics should be represented as table rows with explicit grouping
columns. They should not overload `CASE_IDX` or `ID` to imply an internal
scenario result. Per-case metrics should be the first prototype target;
cross-case/group summaries can follow after result-row semantics are stable.

#### Minimal Generic Metrics for a Future Prototype

Reasonable generic metrics for a later small prototype:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_max`;
- `time_of_min`;
- `auc_trapezoidal`;
- `mean_over_time`;
- `time_weighted_mean`;
- `range`;
- `duration_above_threshold`;
- `duration_below_threshold`.

These metrics are general time-series operations. They do not assume PK,
compartments, doses, regimens, mass balance, amount coordinates, or internal
PyxCybSim model classes.

Suggested Phase 22A subset:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_max`;
- `time_of_min`;
- `auc_trapezoidal`.

Threshold-duration metrics should wait until threshold-unit policy is tested.

#### PK-Specific Metrics Remain Out of Scope

The following require additional domain semantics and must remain outside the
generic external analysis layer:

- clearance;
- `Vss`;
- `Vz`;
- `MRT`;
- `AUMC` as a pharmacometric moment;
- bioavailability;
- accumulation index;
- dose-normalized exposure;
- PKNCA interval tables;
- NONMEM event records;
- `CMT`;
- `EVID`;
- `AMT`;
- `RATE`;
- regimen-derived quantities.

A later pharmacometric adapter may be possible, but it would need explicit
mapping from external variables and events to PK concepts.

#### Relationship With Existing Internal Metrics

`core.metrics.moments` contains sampled NCA and semi-NCA utilities for
concentration-time profiles. It assumes concepts such as concentration, dose,
terminal tails, AUC/AUMC, clearance, MRT, Vss, and CLz.

`core.metrics.ltimetrics` contains LTI PK matrix metrics such as AUC/AUMC,
Vss, Vz, CL, CLz, flip-flop detection, and mammillary closed forms. It assumes
matrix structures, central observations, input directions, PK sign conventions,
and terminal modes.

Those modules are valuable internal metrics, but they should not be imported
by the generic external time-series analysis layer by default. A future adapter
may call them only after an explicit domain bridge proves that the external
data satisfy the required mathematical and scientific assumptions.

The external analysis layer may reuse broad conventions such as explicit unit
checks, finite-time validation, structured diagnostics, and tabular result
formats. It should not reuse PK/LTI semantics implicitly.

#### Non-Goals

Phase 21 does not add or design automatic conversion into:

- `core.scenarios.Case`;
- `core.scenarios.ResultCase`;
- `core.scenarios.FailedCase`;
- `core.scenarios.RunOutcome`;
- `core.scenarios.SimResult`;
- `core.scenarios.StudyPlan`;
- `.experimentspec` execution.

The analysis layer must not integrate with:

- `run_cases`;
- `run_plan`;
- `run_study`;
- `SimulationManager`;
- PKNCA;
- NONMEM;
- dose events or regimens;
- PyFMI;
- notebooks.

It must not inspect or modify `CybSim/`, and it must not call FMPy, OMPython,
OpenModelica, PyFMI, `omc`, or FMU runtime execution.

#### Phase 22 Recommendation

Recommend Phase 22A: Minimal External Time-Series Metrics Prototype.

Reasoning:

- the dataset bridge is already explicit, unit-aware, and failure-aware;
- a small generic prototype can validate the analysis contract before tutorial
  notebooks are rebuilt;
- notebooks should teach stable behavior, so they should wait until the first
  metric artifact shape and diagnostics policy are tested;
- the prototype can remain pure and import-safe, using synthetic bridged tables
  in unit tests.

Phase 22A should implement a minimal module under `core.models_mo` without
calling runtimes or internal scenario execution:

```text
ExternalBridgedDatasetArtifact / bridged long DataFrame
  -> ExternalTimeSeriesAnalysisSpec
  -> ExternalMetricArtifact
```

First implementation targets:

- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- `ExternalMetricError`;
- `external_metric_artifact_from_long_dataframe(...)`;
- optional `external_metric_artifact_from_bridged_dataset(...)`;
- metrics: `final_value`, `min_value`, `max_value`, `time_of_max`,
  `time_of_min`, and `auc_trapezoidal`.

Phase 22A should still exclude notebooks, PK-specific metrics, scenario
conversion, `.experimentspec`, PyFMI, and runtime execution.

#### Phase 22A Implementation Note

Phase 22A implemented the minimal pure prototype in
`core.models_mo.external_timeseries_metrics`.

Implemented contracts:

- `ExternalMetricSpec`;
- `ExternalMetricVariableSpec`;
- `ExternalTimeSeriesAnalysisSpec`;
- `ExternalMetricResult`;
- `ExternalMetricArtifact`;
- `ExternalMetricDiagnostic`;
- `ExternalMetricError`.

Implemented helpers:

- `compute_external_metric_table`;
- `build_external_metric_artifact`;
- `compute_external_timeseries_metrics`.

Implemented generic metrics:

- `final_value`;
- `min_value`;
- `max_value`;
- `time_of_min`;
- `time_of_max`;
- `range`;
- `mean_value`;
- `auc_trapezoidal`.

The prototype consumes `ExternalBridgedDatasetArtifact` or bridged long
DataFrames only. It does not consume raw `ExternalSimulationOutcome` or raw
`ExternalBatchResult` directly, and it does not normalize wide tables yet.

Result rows use:

```text
CASE_IDX
ID
METRIC
VAR
VALUE
UNIT
STATUS
MESSAGE
<explicit metadata columns>
```

Implemented time policy:

- `TIME` must be finite;
- `TIME` must be non-decreasing per `CASE_IDX`/`ID`/`VAR` group;
- repeated times are allowed;
- extrema use first occurrence after stable time/order sorting;
- `final_value` uses the last row after stable time/order sorting;
- no interpolation, resampling, smoothing, event correction, or extrapolation.

Implemented missing-data policy:

- `missing_policy="error"` emits per-case/per-variable metric rows with
  `STATUS="error"` for non-finite `VALUE`;
- `missing_policy="drop"` removes non-finite `VALUE` rows before metric
  calculation and emits an error row if no valid trajectory remains;
- non-finite `TIME` is always rejected.

Implemented unit policy:

- value metrics preserve the bridged variable unit;
- `time_of_min` and `time_of_max` use `ExternalTimeSeriesAnalysisSpec.time_unit`;
- `auc_trapezoidal` uses deterministic string units:
  `<value_unit>*<time_unit>`, `<value_unit>*time`, `value*<time_unit>`, or
  `None` when both units are absent;
- no hidden unit conversion is performed.

Deferred items:

- wide-table metric input normalization;
- grouped/cross-case metric summaries;
- threshold-duration metrics;
- richer derived-unit algebra;
- explicit export/reload helpers for metric artifacts;
- PK-specific adapters to NCA/LTI metrics.

#### Phase 22B Tutorial Note

Phase 22B added notebook coverage for the implemented external time-series
analysis prototype in:

- `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb`.

The notebook routes external outcomes and batch results through
`external_dataset_bridge` before computing metrics with
`core.models_mo.external_timeseries_metrics`. It demonstrates the generic
metrics implemented in Phase 22A and keeps the boundary explicit: no raw
`ExternalSimulationOutcome`, raw `ExternalBatchResult`, internal scenario
result object, `.experimentspec`, PyFMI, PKNCA/NONMEM, or PK-specific metric
path is used.


## Source 27: PyxCybSim y OpenModelica: trayectorias de entrada, tablas externas y wrappers Modelica

- Original path before consolidation: `doc/pyxcybsim_modelica_input_wrappers.md`
- Archived source: `doc/archive/consolidated_design_sources/2026-06-28/pyxcybsim_modelica_input_wrappers.md`

### PyxCybSim y OpenModelica: trayectorias de entrada, tablas externas y wrappers Modelica

**Fecha:** 2026-06-23  
**Contexto:** nota técnica de consulta sobre cómo una trayectoria de entrada generada en PyxCybSim puede conectarse a un modelo OpenModelica/Modelica mediante tablas externas y wrappers explícitos.

---

#### 1. Idea central

La idea principal es:

> PyxCybSim no pasa un objeto Python directamente a Modelica. PyxCybSim materializa una señal temporal $u(t)$ como una tabla externa que un bloque Modelica puede leer durante la simulación.

Por tanto, la cadena conceptual no es:

```text
Python callable -> OpenModelica
```

sino:

```text
regimen / trayectoria PyxCybSim
        ↓
representación compilada de entrada
        ↓
fichero de tabla externo
        ↓
CombiTimeTable en un wrapper Modelica
        ↓
modelo Modelica real
```

---

#### 2. Qué representa la entrada en PyxCybSim

En PyxCybSim, una entrada puede proceder de:

1. eventos de dosis clásicos: bolo, infusión, repeticiones;
2. una función de entrada $u(t)$;
3. una trayectoria por tramos ya compilada;
4. combinaciones de entradas continuas y saltos de estado.

La representación interna útil para simulación separa, conceptualmente:

```text
pw_times
pw_values
state_jumps
```

donde:

```text
pw_times
```

son los tiempos de cambio de una entrada por tramos;

```text
pw_values
```

son los valores de $u(t)$ en cada tramo;

```text
state_jumps
```

son saltos instantáneos de estado, por ejemplo un bolo administrado como incremento exacto de un compartimento.

Esta separación es importante porque no todo lo que PyxCybSim entiende como “regimen” se puede expresar como una única tabla de entrada continua. Un bolo exacto, por ejemplo, no es estrictamente una señal continua regular $u(t)$, sino un salto de estado. Para Modelica habría que decidir si se representa como:

1. salto/evento Modelica;
2. infusión muy corta;
3. condición inicial modificada;
4. lógica específica del wrapper.

Para la discusión actual, el caso más directo es una entrada continua o piecewise-constant que se puede escribir como tabla.

---

#### 3. Qué espera Modelica/OpenModelica

Modelica no conoce el objeto Python de PyxCybSim. Un modelo Modelica puede leer una tabla externa mediante:

```modelica
Modelica.Blocks.Sources.CombiTimeTable
```

Este bloque toma una tabla donde:

- la primera columna es el tiempo;
- las columnas siguientes son señales;
- el bloque produce una o varias salidas `y[:]`;
- las salidas se conectan a entradas del modelo real.

Ejemplo conceptual:

```text
time   u
0      10
1      20
2      20
```

Esto representa una señal tabulada $u(t)$.

---

#### 4. Por qué el CSV `time,value` puede no ser suficiente

Un CSV como:

```csv
time,value
0,10
1,20
2,20
```

es cómodo para Python, pandas o inspección humana. Sin embargo, no es necesariamente el formato más robusto para `CombiTimeTable(tableOnFile=true)`.

Para Modelica suele ser preferible el formato textual de tabla con cabecera Modelica, por ejemplo:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

Este formato tiene información que el CSV simple no contiene explícitamente:

- el identificador de versión/formato `#1`;
- el nombre de la tabla dentro del fichero;
- el tipo numérico;
- el número de filas y columnas.

Por eso conviene distinguir dos writers:

```text
writer CSV general de PyxCybSim
writer específico para Modelica/CombiTimeTable
```

El writer específico para Modelica no sustituye necesariamente al CSV general. Su función es serializar la entrada en el formato que el backend Modelica va a leer sin ambigüedad.

---

#### 5. Qué significa `double u_in(3,2)`

La línea:

```text
double u_in(3,2)
```

no es Python. Es una declaración de matriz dentro de un fichero de tabla leído por Modelica.

Se descompone así:

```text
double
```

tipo numérico de la matriz: números reales de doble precisión.

```text
u_in
```

nombre interno de la tabla dentro del fichero. Este nombre debe coincidir con el parámetro `tableName` del bloque `CombiTimeTable`.

```text
(3,2)
```

dimensiones de la matriz: 3 filas y 2 columnas.

Por tanto:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

declara la matriz:

```text
[ [0, 10],
  [1, 20],
  [2, 20] ]
```

donde la columna 1 es el tiempo y la columna 2 es la señal.

---

#### 6. Quién lee `double u_in(3,2)`

Lo lee el bloque Modelica `CombiTimeTable`, no PyxCybSim directamente.

Ejemplo conceptual:

```modelica
Modelica.Blocks.Sources.CombiTimeTable input_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = "u_in",
    columns = {2}
);
```

El bloque hace lo siguiente:

1. abre el fichero indicado por `fileName`;
2. busca una tabla llamada `u_in`;
3. lee la matriz declarada en la cabecera;
4. usa la primera columna como tiempo;
5. usa la columna 2 como señal;
6. expone esa señal como `input_table.y[1]`.

Después el wrapper conecta:

```modelica
input_table.y[1]
```

a una entrada del modelo real.

---

#### 7. Por qué hace falta un wrapper Modelica explícito

Normalmente no conviene modificar el modelo Modelica original. El modelo original puede ser un modelo científico complejo dentro de la librería CybSim, por ejemplo:

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod
```

Ese modelo debe permanecer como fuente científica. La conexión con PyxCybSim se hace en una capa externa.

Un wrapper Modelica explícito permite:

1. instanciar el modelo real;
2. instanciar uno o varios bloques `CombiTimeTable`;
3. conectar las salidas de las tablas a las entradas del modelo;
4. parametrizar `fileName` y `tableName`;
5. ejecutar muchos casos sin editar el modelo original.

Ejemplo esquemático:

```modelica
model WrappedFullModel
  parameter String inputFileName = "NoName";
  parameter String inputTableName = "u_in";

  CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod model;

  Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName,
    columns = {2},
    smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments);

equation
  connect(u_table.y[1], model.u_in);
end WrappedFullModel;
```

Este wrapper no cambia la semántica del modelo original. Solo define cómo se alimenta con señales externas.

---

#### 8. Papel de `fileName` y `tableName`

El wrapper puede declarar:

```modelica
parameter String inputFileName;
parameter String inputTableName;
```

y pasarlos desde OpenModelica mediante overrides de simulación.

Ejemplo conceptual:

```text
case_0001:
  inputFileName = ".../case_0001/inputs.txt"
  inputTableName = "u_in"

case_0002:
  inputFileName = ".../case_0002/inputs.txt"
  inputTableName = "u_in"
```

Esto evita regenerar el wrapper para cada caso. El wrapper es el mismo; lo que cambia es el fichero externo que contiene la trayectoria.

---

#### 9. Por qué puede haber varios ficheros

En un estudio batch hay muchos casos:

```text
case_0001
case_0002
case_0003
...
```

Cada caso puede tener:

- parámetros distintos;
- condiciones iniciales distintas;
- trayectorias de entrada distintas;
- tiempos de administración distintos;
- escalados de dosis distintos.

Por eso, lo más robusto suele ser tener una carpeta por caso:

```text
artifacts/modelica_inputs/
  case_0001/
    inputs.txt
  case_0002/
    inputs.txt
  case_0003/
    inputs.txt
```

El wrapper puede ser común a todos los casos, pero los ficheros de entrada son específicos de cada caso.

---

#### 10. Alternativas para organizar las tablas externas

##### 10.1 Un fichero por caso y por señal

Ejemplo:

```text
case_0001/u_c.txt
case_0001/u_dep.txt
```

Contenido de `u_c.txt`:

```text
#1
double u_c(3,2)
0 10
1 20
2 20
```

Contenido de `u_dep.txt`:

```text
#1
double u_dep(3,2)
0 0
1 5
2 0
```

Ventajas:

- muy explícito;
- cada señal está separada;
- fácil de depurar.

Inconvenientes:

- muchos ficheros;
- más rutas que pasar al wrapper;
- más probabilidad de errores de sincronización.

---

##### 10.2 Un fichero por caso con varias tablas

Ejemplo:

```text
#1
double u_c(3,2)
0 10
1 20
2 20

double u_dep(3,2)
0 0
1 5
2 0
```

Aquí el mismo fichero contiene dos tablas: `u_c` y `u_dep`.

Ventajas:

- menos ficheros;
- cada tabla conserva nombre propio;
- varias señales pueden compartir carpeta de caso.

Inconvenientes:

- requiere varios bloques `CombiTimeTable` si se leen como tablas separadas;
- hay que asegurar que cada `tableName` sea único.

---

##### 10.3 Un fichero por caso con una tabla multicolumna

Ejemplo:

```text
#1
double u_inputs(3,3)
0 10 0
1 20 5
2 20 0
```

Interpretación:

```text
columna 1 = time
columna 2 = u_c
columna 3 = u_dep
```

El wrapper puede declarar:

```modelica
Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = "u_inputs",
    columns = {2, 3});
```

Entonces:

```modelica
u_table.y[1] = u_c
u_table.y[2] = u_dep
```

Ventajas:

- un solo fichero por caso;
- una sola tabla;
- una sola base temporal común;
- buen encaje para entradas vectoriales $u(t)$.

Inconvenientes:

- todas las señales deben estar representadas sobre una malla temporal común;
- si cada señal tiene discontinuidades distintas, hay que construir la unión de todos los tiempos de cambio.

Esta suele ser la opción más recomendable para PyxCybSim cuando las entradas pertenecen al mismo modelo y al mismo caso.

---

#### 11. Interpolación y discontinuidades

Una cuestión crítica es cómo se interpreta la tabla entre dos puntos.

Para reproducir una entrada piecewise-constant generada por PyxCybSim, debe evitarse que Modelica interpole linealmente si la semántica real es de orden cero.

Hay dos estrategias:

##### Estrategia A: usar `ConstantSegments`

En el wrapper:

```modelica
smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments
```

Esto indica que la señal debe tratarse como constante por tramos.

##### Estrategia B: duplicar puntos alrededor de discontinuidades

Para una señal que cambia de 10 a 20 en `t = 1`, se puede escribir:

```text
0.0 10
1.0 10
1.0 20
2.0 20
```

Esta estrategia es más explícita, pero puede ser delicada por tiempos repetidos y tolerancias del solver.

Para PyxCybSim, la estrategia preferible suele ser:

```text
CombiTimeTable con smoothness = ConstantSegments
```

junto con una tabla construida a partir de los tiempos de cambio de `CompiledInputs`.

---

#### 12. Relación con bolos y saltos de estado

No todos los eventos de PyxCybSim se deben convertir directamente en `CombiTimeTable`.

Un bolo representado como salto de estado:

```text
A_c(t0+) = A_c(t0-) + D
```

no es exactamente una entrada continua ordinaria. Si se quiere trasladar a Modelica, hay varias opciones:

1. convertir el bolo en una infusión muy corta;
2. introducir una ecuación/evento en el wrapper;
3. modificar condiciones iniciales si el bolo ocurre en `t = 0`;
4. soportar explícitamente eventos de salto en una futura capa Modelica.

La conversión a infusión corta puede ser útil para ejecución práctica, pero cambia la semántica exacta. Debe estar declarada, no escondida.

---

#### 13. Cadena completa recomendada

La cadena conceptual completa sería:

```text
PyxCybSim regimen / trajectory
        ↓
CompiledInputs
  pw_times, pw_values, state_jumps
        ↓
Modelica input writer
  case_0001/inputs.txt
        ↓
Wrapper Modelica
  CombiTimeTable(
      tableOnFile = true,
      fileName = inputFileName,
      tableName = inputTableName
  )
        ↓
OpenModelica simulation
        ↓
result .mat / dataframe / ExternalSimulationOutcome
        ↓
PyxCybSim datasets / metrics
```

La regla de separación es:

- PyxCybSim define el estudio, las entradas y la orquestación.
- Modelica ejecuta el modelo físico/científico.
- El wrapper adapta el mundo de tablas externas al modelo Modelica.
- Los resultados vuelven a PyxCybSim como trayectorias y metadatos.

---

#### 14. Qué artefactos hay en esta integración

| Artefacto | Propietario | Función | Cambia por caso |
|---|---|---|---|
| Modelo Modelica original `.mo` | CybSim / usuario | Modelo científico | No |
| Wrapper Modelica `.mo` | PyxCybSim o plantilla manual | Adaptar entradas externas al modelo | Normalmente no |
| Tabla externa `.txt` / `.mat` | PyxCybSim | Materializar $u(t)$ | Sí |
| Parámetros `fileName` / `tableName` | PyxCybSim/OpenModelica | Seleccionar tabla para el caso | Sí |
| Resultado `.mat` / tabla de salida | OpenModelica | Resultado de simulación | Sí |
| Outcome PyxCybSim | PyxCybSim | Resultado normalizado para datasets/métricas | Sí |

---

#### 15. Sobre dónde se guarda el wrapper

Con los fuentes disponibles en el bundle actual no puedo afirmar que exista ya un contrato implementado y estable para guardar wrappers `.mo` generados automáticamente.

Lo que sí aparece en los fuentes disponibles es la capa `core/models_mo`, centrada todavía en FMU/exportación y herramientas de inspección. En esa capa, los FMUs se ubican bajo:

```text
models_mo/models/
```

y, para exportación FMU, aparece como destino por defecto:

```text
models_mo/models/fmu
```

o, en la organización más reciente del paquete, conceptualmente:

```text
models/models_mo/fmu
```

según cómo se resuelva la raíz del proyecto en la versión concreta.

Para wrappers `.mo`, mi recomendación de contrato sería distinguir dos tipos de artefacto:

##### 15.1 Wrappers fuente, versionables

Wrappers escritos o mantenidos como plantillas estables:

```text
core/models_mo/wrappers/
  wrapped_fullMod_combitimetable.mo
  wrapped_<model>_<interface>.mo
```

Ventajas:

- versionables en Git;
- revisables;
- apropiados cuando el wrapper es parte del contrato estable de integración.

##### 15.2 Wrappers generados por ejecución, no necesariamente versionables

Wrappers creados automáticamente para una corrida o estudio concreto:

```text
artifacts/modelica_wrappers/
  <study_id>/
    Wrapped_<model>_<hash>.mo
```

o bien:

```text
artifacts/modelica_runs/
  case_0001/
    wrapper.mo
    inputs.txt
    result.mat
```

Ventajas:

- máxima trazabilidad por ejecución;
- no ensucia el árbol fuente;
- permite que cada caso tenga wrapper/input/result autocontenidos.

##### 15.3 Recomendación práctica

Para PyxCybSim, propondría este criterio:

```text
core/models_mo/wrappers/
```

para wrappers genéricos, revisables y estables;

```text
artifacts/modelica_runs/<study_or_case>/
```

para wrappers materializados automáticamente durante una ejecución.

Esto mantiene la separación entre:

- código fuente reutilizable;
- artefactos derivados;
- datos específicos de simulación.

---

#### 16. Recomendación concreta de diseño

La recomendación más limpia para el diseño actual es:

1. Representar las entradas PyxCybSim como `CompiledInputs`.
2. Escribir un writer específico para Modelica/CombiTimeTable.
3. Preferir un fichero por caso con una tabla multicolumna cuando las entradas compartan tiempo.
4. Usar `smoothness = ConstantSegments` para entradas piecewise-constant.
5. Pasar `fileName` y `tableName` por override.
6. Mantener el modelo Modelica original sin modificar.
7. Usar un wrapper Modelica explícito como adaptador.
8. Guardar wrappers fuente estables bajo `core/models_mo/wrappers/`.
9. Guardar wrappers generados y tablas de caso bajo `artifacts/modelica_runs/`.

---

#### 17. Ejemplo mínimo completo

##### Fichero de entrada

```text
#1
double u_inputs(3,3)
0 10 0
1 20 5
2 20 0
```

##### Wrapper conceptual

```modelica
model WrappedModelWithInputs
  parameter String inputFileName = "inputs.txt";
  parameter String inputTableName = "u_inputs";

  MyLibrary.MyModel model;

  Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName,
    columns = {2, 3},
    smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments);

equation
  connect(u_table.y[1], model.u_c);
  connect(u_table.y[2], model.u_dep);
end WrappedModelWithInputs;
```

##### Ejecución conceptual

```text
simulate(
  WrappedModelWithInputs,
  override = {
    inputFileName = ".../case_0001/inputs.txt",
    inputTableName = "u_inputs"
  }
)
```

---

#### 18. Resumen final

La frase:

```text
PyxCybSim trajectory object
    -> tabla externa por caso
    -> wrapper Modelica explícito
    -> CombiTimeTable(tableOnFile=true)
    -> parámetro fileName/tableName pasado por -override
    -> señal conectada por el wrapper al modelo
```

significa:

> PyxCybSim calcula o compila una señal de entrada $u(t)$, la escribe a disco como una tabla que Modelica puede leer, ejecuta un wrapper que contiene `CombiTimeTable`, selecciona la tabla concreta mediante parámetros de simulación y conecta la salida del bloque de tabla a la entrada del modelo Modelica real.

El objeto primario en PyxCybSim es la trayectoria. El objeto primario para Modelica es la tabla. El wrapper es el adaptador explícito entre ambos mundos.
