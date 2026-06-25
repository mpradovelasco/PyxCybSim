# PyxCybSim CybSim/OpenModelica Model Knowledge Design

Status: External Layer vNext Phase 12 design, updated after the Phase 13
fixture-first prototype. Phase 13 adds an inert import-safe catalog module and
sandbox tests; it does not add runtime execution, parser changes, or
`.experimentspec` syntax.

## 1. Current Context And Assumptions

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

## 2. Target Capability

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

## 3. Non-Goals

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

## 4. Affected Layers And Files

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
doc/pyxcybsim_external_layer_book_integration.md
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

## 5. Architectural Contract

### 5.1 Three Separate Concepts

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

### 5.2 Inert Descriptor Principle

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

### 5.3 Source And Evidence Policy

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

### 5.4 Model Identity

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

### 5.4.1 CybSim Source Extraction Policy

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

### 5.5 Variables, Parameters, Inputs, And Outputs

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

### 5.6 Capability Records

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

### 5.7 Relationship To The Wrapper Registry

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

### 5.8 Relationship To Generated Wrappers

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

### 5.9 Relationship To `.experimentspec`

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

## 6. Candidate Initial Descriptors For Phase 13

### 6.1 biCmpPK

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

### 6.2 CombiTimeTableSmoke.TableSignal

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

## 7. Phase 13 Prototype Scope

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

## 8. Validation Strategy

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

## 9. Risks And Mitigations

| Risk | Mitigation |
| --- | --- |
| Descriptors overclaim runtime support | Require evidence records, confidence levels, and explicit unknown/unsupported states. |
| Generated-wrapper eligibility is mistaken for binding | Keep eligibility separate from wrapper binding and keep generated wrappers outside the default registry. |
| OpenModelica metadata drift creates false certainty | Treat runtime metadata probes as optional evidence, not mandatory authority. |
| `.experimentspec` syntax promises unsupported targets | Require Phase 14/15 validation against accepted model knowledge and capability descriptors. |
| Wrapper registry and model knowledge diverge | Phase 13 should include consistency tests against the default wrapper registry. |
| Unit metadata is incomplete | Preserve unit source and unknown-unit status; do not infer conversions. |

## 10. Acceptance Criteria For Phase 13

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

## 11. Phase 13 Implementation Result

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

## 12. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 14 - External .experimentspec Expansion Design
```

Phase 14 should design only the declarative expansion boundary. It should use
the Phase 13 catalog as validation evidence without adding parser, lowering, or
runtime changes in the design phase.
