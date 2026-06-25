# PyxCybSim External .experimentspec Expansion Design

Status: External Layer vNext Phase 14 design authority.

This document designs the next external `.experimentspec` expansion after the
Phase 13 CybSim/OpenModelica model-knowledge prototype. It is documentation
only. It does not implement parser, IR, validator, lowering, runner, dataset,
export, metrics, catalog, wrapper, tutorial, or Modelica-source changes.

## 1. Scope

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

## 2. Current Baseline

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

## 3. Non-Goals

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

## 4. Affected Layers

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

## 5. Proposed Declarative Surfaces

### 5.1 Keep Current V1.1 Stable

`VERSION: 1.1` should keep its current behavior:

- `EXTERNAL_MODEL` identifies FMU or OpenModelica/direct OM models;
- `EXTERNAL_RUNTIME` defines a single-run grid plus scalar parameters, start
  values, safe backend options, and metadata;
- `EXTERNAL_VARIABLES` declares requested outputs;
- `EXTERNAL_DOSE_SOURCES` declares table/file/inline post-simulation dose
  sources for export use;
- `EXTERNAL_EXPORTS` declares table-only PKNCA/NONMEM export artifacts.

Phase 15 should not reinterpret V1.1 `dose_tables` as dynamic model inputs.

### 5.2 Keep V1.2 As The External Expression-Input Gate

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

### 5.3 Add Optional Model-Knowledge References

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

### 5.4 Strengthen External Variable Diagnostics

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

### 5.5 Strengthen Parameter And Start-Value Diagnostics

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

### 5.6 Keep Wrapper Specs Explicit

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

### 5.7 Keep Export Descriptors Table-Only

`EXTERNAL_EXPORTS` and `EXTERNAL_DOSE_SOURCES` already represent table-only
PKNCA/NONMEM export declarations. Phase 15 may improve diagnostics by checking
that observation variables refer to declared external variables and that dose
sources remain table/file/inline post-simulation data.

Phase 15 should not add executable PKNCA/NONMEM syntax. Any future optional
runtime execution must consume the existing table-only artifacts through
separate execution descriptors/results, not mutate export metadata.

### 5.8 Reserve Direct OM Backend Policy Syntax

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

## 6. Parser And IR Plan For Phase 15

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

## 7. Validation Plan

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

## 8. Lowering And Fake-First Strategy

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

## 9. Diagnostics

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

## 10. Phase 15 Acceptance Criteria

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

## 11. Explicit Exclusions For Phase 15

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

## 12. Recommended Next Phase

Recommended next phase:

```text
External Layer vNext Phase 15 - External .experimentspec Expansion Prototype
```

Phase 15 should implement the minimal fake-first subset described here:
optional `EXTERNAL_MODEL.model_knowledge_id`, model-bound validation against
the inert catalog and wrapper registry, lowered provenance/request metadata,
and focused sandbox tests proving that current behavior and reserved future
routes remain guarded.
